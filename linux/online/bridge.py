"""One private pair of RakNet UDP endpoints per connected player."""
import asyncio as aio

from pathlib import Path
import socket
import struct
import os

PORTS=(40010,40000)
MAX_PACKET=4096


async def pair(a,b):
    tasks = [aio.create_task(f) for f in (a,b)]
    try:
        done,_=await aio.wait(tasks,return_when=aio.FIRST_COMPLETED)
        for t in done:
            t.result()
    finally:
        for t in tasks:
            t.cancel()
        await aio.gather(*tasks,return_exceptions=True)


async def splice(one,two):
    async def pump(reader,writer):
        while data:=await reader.read(16384):
            writer.write(data)
            await writer.drain()
    try:
        await pair(pump(one[0],two[1]), pump(two[0],one[1]))
    finally:
        one[1].close()
        two[1].close()


class Lane(aio.DatagramProtocol):
    def __init__(self,index,host,writer):
        self.index,self.host,self.writer=index,host,writer
        self.peer=None

    def connection_made(self,transport):
        self.transport=transport

    def datagram_received(self,data,addr):
        if not self.host:
            self.peer=addr
        if 0<len(data)<=MAX_PACKET and self.writer.transport.get_write_buffer_size()<262144:
            self.writer.write(struct.pack('!BH',self.index,len(data))+data)

    def send(self,data):
        if self.host:
            self.transport.sendto(data)
        elif self.peer:
            self.transport.sendto(data,self.peer)


async def population():
    magic=bytes.fromhex('00 ff 00 ff fe fe fe fe fd fd fd fd 78 56 34 12')
    while True:
        try:
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
                sock.setblocking(False)
                sock.connect(('127.0.0.1',40000))
                echo=os.urandom(4)+magic
                sock.send(b'\x01'+echo)
                answer=await aio.wait_for(aio.get_running_loop().sock_recv(sock,256),.7)
                if answer.startswith(b'\x1a'+echo+b'AZOPTAOS-POP/1\n'):
                    players,capacity=map(int,answer.split(b'\n')[-2:])
                    Path('/link/count.tmp').write_text(f'{players} {capacity}')
                    os.replace('/link/count.tmp','/link/count')
        except (OSError,ValueError,aio.TimeoutError):
            pass
        await aio.sleep(1)


async def gateway(host):
    active=None
    async def session(reader,writer):
        nonlocal active
        lanes=[]
        try:
            if not host:
                previous,active=active,aio.current_task()
                if previous and not previous.done():
                    previous.cancel()
                    await aio.gather(previous,return_exceptions=True)
            for i,port in enumerate(PORTS):
                addr=('127.0.0.1',port)
                _,lane=await aio.get_running_loop().create_datagram_endpoint(
                    lambda:Lane(i,host,writer),local_addr=('127.0.0.1',0) if host else addr,
                    remote_addr=addr if host else None)
                lanes.append(lane)
            while True:
                index,n=struct.unpack('!BH',await reader.readexactly(3))
                if index>1 or not 1<=n<=MAX_PACKET:
                    break
                lanes[index].send(await reader.readexactly(n))
        except (OSError,aio.IncompleteReadError):
            pass
        finally:
            for lane in lanes:
                lane.transport.close()
            writer.close()
    if host:
        counter=aio.create_task(population())
    server=await aio.start_unix_server(session,'/link/game.sock')
    async with server:
        await server.serve_forever()
