"""One private pair of RakNet UDP endpoints per connected player."""
import asyncio as aio

from pathlib import Path
import socket
import struct
import os

PORTS=(40010,40000)
MAX_PACKET=4096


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


async def population(link):
    magic=bytes.fromhex('00 ff 00 ff fe fe fe fe fd fd fd fd 78 56 34 12')
    while True:
        try:
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
                sock.setblocking(False)
                sock.connect(('127.0.0.1',41000))
                echo=os.urandom(4)+magic
                sock.send(b'\x01'+echo)
                answer=await aio.wait_for(aio.get_running_loop().sock_recv(sock,256),.7)
                if answer.startswith(b'\x1a'+echo+b'AZOPTAOS-POP/1\n'):
                    players,capacity=map(int,answer.split(b'\n')[-2:])
                    (link/'count.tmp').write_text(f'{players} {capacity}')
                    os.replace(link/'count.tmp',link/'count')
        except (OSError,ValueError,aio.TimeoutError):
            pass
        await aio.sleep(1)


async def lanes_for(host,writer):
    lanes=[]
    try:
        for i,port in enumerate(PORTS):
            addr=('127.0.0.1',port)
            _,lane=await aio.get_running_loop().create_datagram_endpoint(
                lambda:Lane(i,host,writer),local_addr=('127.0.0.1',0) if host else addr,
                remote_addr=('127.0.0.1',port+1000) if host else None)
            lanes.append(lane)
        return lanes
    except BaseException:
        for lane in lanes:
            lane.transport.close()
        raise

async def stream(reader,writer,lanes):
    try:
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
