"""Small self-hosted Last Moon directory. No accounts or game traffic."""
import argparse
import os
import http.client
import hmac
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import ipaddress
import json
import re
import ssl
import threading
import time
import urllib.request
from urllib.parse import urlsplit

PUBLIC_URL='https://last-moon-online-directory.alert-fig-5216.chatgpt.site'
PATH='/last-moon/v1'

def default_url():
    return valid_url(os.getenv('LAST_MOON_DIRECTORY','').strip() or PUBLIC_URL)

TTL=65
MAX_ROOMS=64


def valid_url(url):
    p=urlsplit(url)
    local=p.hostname in ('localhost','127.0.0.1')
    if not p.hostname or p.username or p.password or p.query or p.fragment or p.path not in ('','/'):
        raise ValueError('Enter the directory base URL, including https://')
    if p.scheme!='https' and not (local and p.scheme=='http'):
        raise ValueError('Use HTTPS for the shared directory.')
    return url.rstrip('/')


def clean(row,local=False):
    if not isinstance(row,dict):
        raise ValueError('Invalid listing')
    ip=ipaddress.IPv4Address(str(row['address']))
    if (not ip.is_global or ip.is_multicast or ip.is_reserved) and not (local and ip.is_loopback):
        raise ValueError('The directory needs a public host address.')
    name=str(row['name']).strip()
    port=int(row['port'])
    pin=str(row['pin'])
    players=int(row['players'])
    if (not 1<=len(name)<=28 or not name.isprintable() or not 1024<=port<=65535
        or not re.fullmatch('[a-f0-9]{64}',pin) or not 0<=players<=249):
        raise ValueError('Invalid world details.')
    return dict(address=str(ip),name=name,port=port,pin=pin,players=players,locked=bool(row['locked']))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None


def public_request(data):
    # Register over IPv4 so the edge sees the address the game can use.
    # Do not follow redirects or pass a listing token to other origins.
    host=urlsplit(PUBLIC_URL).hostname
    conn=http.client.HTTPSConnection(host,timeout=5,
            source_address=('0.0.0.0',0) if data is not None else None,
            context=ssl.create_default_context())
    try:
        conn.request('POST' if data is not None else 'GET',PATH,body=data,
                     headers={'Content-Type':'application/json'})
        response=conn.getresponse()
        if response.status!=200:
            raise ValueError(f'Directory refused request ({response.status})')
        return json.loads(response.read(65536))
    except http.client.HTTPException as e:
        raise ValueError('Directory unavailable') from e
    finally:
        conn.close()


def request(url,post=None):
    url=valid_url(url)
    data=None if post is None else json.dumps(post).encode()
    if url==PUBLIC_URL:
        result=public_request(data)
    else:
        req=urllib.request.Request(url+PATH,data=data,headers={'Content-Type':'application/json'})
        with urllib.request.build_opener(NoRedirect).open(req,timeout=4) as r:
            result=json.loads(r.read(65536))
    if post is not None:
        if result!={'ok':True}:
            raise ValueError('Directory refused listing')
        return
    if not isinstance(result,list) or len(result)>MAX_ROOMS:
        raise ValueError('Invalid directory response')
    return [clean(row,urlsplit(url).hostname in ('localhost','127.0.0.1')) for row in result]


class Listing(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(6)
        super().setup()

    def reply(self,status,data):
        body=json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(body)

    def serve(self,post):
        if self.path!=PATH:
            return self.reply(404,{})
        if post:
            try:
                length=int(self.headers.get('Content-Length',0))
                if not 0<length<=2048:
                    raise ValueError
                data=json.loads(self.rfile.read(length))
                addr=self.client_address[0]
                data['address']=addr
                row=clean(data,self.server.local)
                key=(addr,row['port'])
                token=data['token']
                if not re.fullmatch('[0-9a-f]{64}',token):
                    raise ValueError
            except (TypeError,KeyError,ValueError):
                return self.reply(400,{})
        now=time.monotonic()
        with self.server.lock:
            rooms=self.server.rooms
            for k,(_,_,expiry) in list(rooms.items()):
                if expiry<now:
                    del rooms[k]
            if not post:
                result=(200,[r[0] for r in rooms.values()])
            elif key in rooms and not hmac.compare_digest(token,rooms[key][1]):
                result=(409,{})
            elif data.get('remove'):
                rooms.pop(key,None)
                result=(200,{'ok':True})
            elif key not in rooms and (len(rooms)>=MAX_ROOMS or sum(k[0]==addr for k in rooms)>=4):
                result=(429,{})
            else:
                rooms[key]=(row,token,now+TTL)
                result=(200,{'ok':True})
        self.reply(*result)

    def do_GET(self):
        self.serve(False)

    def do_POST(self):
        self.serve(True)


class Directory(ThreadingHTTPServer):
    def process_request_thread(self,request,address):
        if self.context:
            request.settimeout(6)
            try:
                request=self.context.wrap_socket(request,server_side=True)
            except OSError:
                self.shutdown_request(request)
                return
        super().process_request_thread(request,address)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bind',default='127.0.0.1')
    parser.add_argument('--port',type=int,default=8443)
    parser.add_argument('--cert')
    parser.add_argument('--key')
    args=parser.parse_args()
    local=ipaddress.IPv4Address(args.bind).is_loopback
    if not local and not (args.cert and args.key):
        parser.error('Public directories require a TLS certificate and key.')
    with Directory((args.bind,args.port),Listing) as http:
        http.local=local
        http.rooms={}
        http.lock=threading.Lock()
        http.context=None
        if args.cert:
            http.context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            http.context.load_cert_chain(args.cert,args.key)
        http.serve_forever()
