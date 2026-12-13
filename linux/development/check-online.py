"""Loopback integration test using a trusted local CA, private host, two game lanes and real services."""
import asyncio as aio
from pathlib import Path
import tempfile
import sys
import os
import socket
import subprocess
import struct
import threading
import ssl

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'online'))
import directory
from network import Network


async def check(root,url):
    host=Network(root,root)
    guest=Network(root,root)
    client=aio.Future()
    async def connected(r,w):
        client.set_result((r,w))
    listener=await aio.start_unix_server(connected,str(root/'game.sock'))
    with socket.socket() as test:
        test.bind(('127.0.0.1',0))
        port=test.getsockname()[1]
    try:
        state=await host.host('Blue Coast',port,'access',True,url)
        for _ in range(60):
            if host.listed:
                break
            await aio.sleep(.1)
        rooms=await guest.refresh(url)
        assert len(rooms)==1 and rooms[0]['name']=='Blue Coast' and rooms[0]['locked']
        assert rooms[0]['ping'] is not None
        addr='127.0.0.1'
        assert (await guest.join(addr,port,''))['verify']==state['pin']
        for pin,code,why in [('0'*64,'access','identity'),(state['pin'],'','code')]:
            try:
                await guest.join(addr,port,code,pin)
            except ValueError as e:
                assert why in str(e)
            else:
                raise AssertionError('Expected rejection')
        assert (await guest.join(addr,port,'access',state['pin']))['name']=='Blue Coast'
        r,w=await aio.wait_for(client,2)
        for lane in (0,1):
            payload=os.urandom(4)+bytes.fromhex('00 ff 00 ff fe fe fe fe fd fd fd fd 78 56 34 12')
            w.write(struct.pack('!BH',lane,len(payload)+1)+b'\x01'+payload)
            await w.drain()
            index,n=struct.unpack('!BH',await aio.wait_for(r.readexactly(3),4))
            assert index==lane and (await r.readexactly(n)).startswith(b'\x1a'+payload)
        w.close()
        await host.stop()
        assert not await guest.refresh(url)
        await host.host('Unlisted',port,'',False,'')
        assert not await guest.refresh(url)
        assert (await guest.inspect(addr,port))['name']=='Unlisted'
        print('PASS: HTTPS publish, TLS identity, access codes, both game ports, unpublish and unlisted hosting.')
    finally:
        listener.close()
        await guest.close()
        await host.close()


if __name__=='__main__':
    os.umask(0o077)
    os.environ['LAST_MOON_BIND']='127.0.0.1'
    os.environ['no_proxy']='127.0.0.1,localhost'
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        cert,key=root/'cert.pem',root/'server.key'
        subprocess.run(['openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1',
                        '-nodes','-days','1','-subj','/CN=localhost','-addext','subjectAltName=IP:127.0.0.1',
                        '-keyout',key,'-out',cert],check=True)
        os.environ['SSL_CERT_FILE']=str(cert)
        with directory.Directory(('127.0.0.1',0),directory.Listing) as http:
            http.local=True
            http.rooms={}
            http.lock=threading.Lock()
            http.context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            http.context.load_cert_chain(cert,key)
            threading.Thread(target=http.serve_forever,daemon=True).start()
            try:
                aio.run(check(root,f'https://127.0.0.1:{http.server_port}'))
            finally:
                http.shutdown()
