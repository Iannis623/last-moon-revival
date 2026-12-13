"""The only interface exposed by the host is a TLS session for Last Moon."""
import asyncio as aio
from contextlib import suppress
from hashlib import sha256
import hmac
import ipaddress
import json
import os
from pathlib import Path
import secrets
import ssl
import subprocess
import tempfile
import time

from bridge import splice
from sandbox import spawn
import directory

VERSION='LastMoon/0.4.2/1'


def identity(state):
    cert,key=state/'host.pem',state/'key.pem'
    if not key.exists() or not cert.exists():
        subprocess.run(['openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1',
                        '-nodes','-days','3650','-subj','/CN=Last Moon player host',
                        '-keyout',key,'-out',cert],check=True,stderr=subprocess.DEVNULL)
        key.chmod(0o600)
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_3
    ctx.load_cert_chain(cert,key)
    return ctx,sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).hexdigest()


def endpoint(address,port):
    try:
        ip=ipaddress.IPv4Address(address.strip())
    except ValueError:
        raise ValueError('Enter the host IPv4 address, for example 192.168.1.10.') from None
    if ip.is_multicast or ip.is_unspecified or ip.is_reserved or ip.is_link_local:
        raise ValueError('Use a unicast IPv4 address.')
    if not str(port).isdecimal() or not 1024<=int(port)<=65535:
        raise ValueError('Choose a TCP port from 1024 to 65535.')
    return str(ip),int(port)


async def send(w,obj):
    w.write(json.dumps(obj).encode()+b'\n')
    await w.drain()


async def read(r):
    line=await aio.wait_for(r.readline(),6)
    if not line or len(line)>2048:
        raise ValueError('Invalid host response.')
    obj=json.loads(line)
    if not isinstance(obj,dict) or obj.get('protocol')!=VERSION:
        raise ValueError('Incompatible game server.')
    return obj


def terminate(proc):
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


class Network:
    def __init__(self,state,link):
        self.state,self.link=state,Path(link)
        self.server=self.proc=self.session=self.heartbeat=None
        self.peers=set()
        self.listed=False
        self.list_error=''
        self.connected=''
        self.pins=state/'known-hosts.json'
        self.known=json.loads(self.pins.read_text()) if self.pins.exists() else {}

    def snapshot(self):
        if not self.server:
            return {'connected':self.connected}
        try:
            players,capacity=map(int,(self.host_link/'count').read_text().split())
        except (OSError,ValueError):
            players,capacity=0,249
        return dict(connected=self.connected,name=self.name,port=self.port,players=players,
                    capacity=capacity,pin=self.pin,locked=bool(self.code),listed=self.listed,
                    message=self.list_error,publish=self.publish)

    def room(self):
        return {k:v for k,v in self.snapshot().items() if k in ('name','port','players','pin','locked')}

    async def accept(self,r,w):
        task=aio.current_task()
        if len(self.peers)>=249 or not self.server:
            w.close()
            return
        self.peers.add(task)
        try:
            msg=await read(r)
            if msg.get('op')=='status':
                await send(w,dict(protocol=VERSION,**self.room()))
                return
            if msg.get('op')!='join' or not hmac.compare_digest(str(msg.get('code','')).encode(),self.code.encode()):
                await send(w,dict(protocol=VERSION,error='Incorrect server code.'))
                return
            local=await aio.open_unix_connection(str(self.host_link/'game.sock'))
            await send(w,dict(protocol=VERSION,ok=True,name=self.name))
            await splice((r,w),local)
        except (OSError,ValueError,aio.TimeoutError):
            pass
        finally:
            w.close()
            self.peers.discard(task)

    async def announce(self,remove=False):
        payload=dict(self.room(),remove=remove,token=self.token)
        await aio.to_thread(directory.request,self.url,payload)

    async def monitor(self):
        next_post=0
        while self.server:
            if self.proc.poll() is not None:
                await self.stop()
                return
            if self.publish and time.monotonic()>=next_post:
                try:
                    await self.announce()
                    self.listed=True
                    self.list_error=''
                except (OSError,ValueError,KeyError,TypeError):
                    self.listed=False
                    self.list_error='Listing failed. Direct Join is still available.'
                next_post=time.monotonic()+15
            await aio.sleep(.5)

    async def host(self,name,port,code,publish,url):
        if self.server or self.proc:
            raise ValueError('Stop the current host first.')
        if not name.strip() or not name.isprintable() or len(name)>28:
            raise ValueError('Enter a world name of 1 to 28 characters.')
        self.url=directory.valid_url(url) if publish else ''
        self.publish=publish
        self.name,self.port,self.code=name.strip(),endpoint('127.0.0.1',port)[1],code
        ctx,self.pin=await aio.to_thread(identity,self.state)
        self.token=secrets.token_hex(32)
        self.tmp=tempfile.TemporaryDirectory(prefix='lm-host-')
        self.host_link=Path(self.tmp.name)
        try:
            self.proc=spawn('server',self.state/'world',self.host_link)
            for _ in range(150):
                if self.proc.poll() is not None:
                    raise ValueError('World failed to start. See world/run.log.')
                if (self.host_link/'game.sock').exists():
                    break
                await aio.sleep(.1)
            else:
                raise ValueError('World startup timed out.')
            self.server=await aio.start_server(self.accept,os.getenv('LAST_MOON_BIND','0.0.0.0'),self.port,ssl=ctx,
                                               ssl_handshake_timeout=6,limit=8192,backlog=32)
            self.heartbeat=aio.create_task(self.monitor())
            return self.snapshot()
        except BaseException:
            await self.stop()
            raise

    async def stop(self):
        if self.heartbeat and self.heartbeat!=aio.current_task():
            self.heartbeat.cancel()
            await aio.gather(self.heartbeat,return_exceptions=True)
        self.heartbeat=None
        if self.server:
            self.server.close()
            if self.publish:
                with suppress(Exception):
                    await aio.wait_for(self.announce(True),5)
            self.server=None
        for t in list(self.peers):
            t.cancel()
        await aio.gather(*self.peers,return_exceptions=True)
        if self.proc:
            terminate(self.proc)
            self.proc=None
        if hasattr(self,'tmp'):
            self.tmp.cleanup()
        self.list_error=''
        self.listed=False

    async def open(self,addr,port,pin=''):
        addr,port=endpoint(addr,port)
        # Player hosts have self-signed identities. Verify the SHA256 pin
        # before forwarding a room code or any game traffic.
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.minimum_version=ssl.TLSVersion.TLSv1_3
        ctx.check_hostname=False
        ctx.verify_mode=ssl.CERT_NONE
        r,w=await aio.wait_for(aio.open_connection(addr,port,ssl=ctx,server_hostname=addr,limit=8192),5)
        digest=sha256(w.get_extra_info('ssl_object').getpeercert(binary_form=True)).hexdigest()
        if pin and digest!=pin:
            w.close()
            raise ValueError('Server identity changed. Check the fingerprint with the host.')
        return r,w,digest

    async def inspect(self,addr,port,pin=''):
        start=time.monotonic()
        r,w,digest=await self.open(addr,port,pin)
        try:
            await send(w,dict(protocol=VERSION,op='status'))
            row=await read(r)
            if row.get('pin')!=digest or row.get('port')!=int(port):
                raise ValueError('Server identity or port mismatch.')
            row['address']=addr
            row['ping']=round(1000*(time.monotonic()-start))
            return row
        finally:
            w.close()

    async def refresh(self,url,probe=True):
        rows=await aio.to_thread(directory.request,url) if url else []
        if self.server and self.listed:
            for row in rows:
                if row['pin']==self.pin and row['port']==self.port:
                    row['address']='127.0.0.1'
        if not probe:
            return [dict(row,ping=None) for row in rows]
        sem=aio.Semaphore(12)
        async def live(row):
            async with sem:
                try:
                    data=await aio.wait_for(self.inspect(row['address'],row['port'],row['pin']),2)
                    if not 0<=int(data['players'])<=249:
                        raise ValueError('Invalid player count')
                    row['players']=int(data['players'])
                    row['ping']=data['ping']
                except (OSError,ValueError,KeyError,TypeError):
                    row['ping']=None
                return row
        return await aio.gather(*(live(row) for row in rows))

    async def join(self,addr,port,code,pin=''):
        addr,port=endpoint(addr,port)
        local_host=addr=='127.0.0.1' and self.server and int(port)==self.port
        if local_host:
            code,pin=self.code,self.pin
        key=f'{addr}:{port}'
        known=self.known.get(key)
        if pin and known and pin!=known and not local_host:
            raise ValueError('The identity for this address changed. Confirm it before updating known-hosts.json.')
        if not pin and not known:
            row=await self.inspect(addr,port)
            return {'verify':row['pin']}
        r,w,digest=await self.open(addr,port,pin or known)
        try:
            await send(w,dict(protocol=VERSION,op='join',code=code))
            reply=await read(r)
            if reply.get('ok')!=True:
                raise ValueError('Check the server access code.')
            if self.session:
                self.session.cancel()
                await aio.gather(self.session,return_exceptions=True)
            if not local_host:
                self.known[key]=digest
                self.pins.write_text(json.dumps(self.known))
            game=await aio.open_unix_connection(str(self.link/'game.sock'))
            self.connected=str(reply['name'])[:28]
            async def stream():
                try:
                    await splice(game,(r,w))
                except OSError:
                    pass
                finally:
                    self.connected=''
            self.session=aio.create_task(stream())
            return {'name':self.connected}
        except BaseException:
            w.close()
            raise

    async def close(self):
        if self.session:
            self.session.cancel()
            await aio.gather(self.session,return_exceptions=True)
        await self.stop()
