"""Last Moon browser, embedded as a child of the Windows game window."""
import asyncio as aio

import msvcrt
import ctypes
from ctypes import wintypes as wt
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time

from PySide6.QtCore import Qt, QTimer, QSize
from PySide6.QtGui import QFontDatabase, QWindow, QPainter, QColor, QPixmap
from PySide6.QtWidgets import (QApplication,QWidget,QLabel,QLineEdit,QPushButton,QCheckBox,
                             QVBoxLayout,QHBoxLayout,QStackedWidget,QSizePolicy,QGraphicsScene,QGraphicsView,QFrame)
from network import Network,terminate
from sandbox import BASE,spawn
from stage import stage
from directory import default_url

STATE=BASE/os.environ.get('LAST_MOON_STATE','.online')
user32=ctypes.windll.user32
PLAIN=Qt.TextFormat.PlainText
CENTER=Qt.AlignmentFlag.AlignCenter


# Declare Win32 handles explicitly. Python is 64-bit, the game is 32-bit.
enumerator=ctypes.WINFUNCTYPE(wt.BOOL,wt.HWND,wt.LPARAM)
for fn,result,args in [
    ('EnumWindows',wt.BOOL,[enumerator,wt.LPARAM]),
    ('GetWindowThreadProcessId',wt.DWORD,[wt.HWND,ctypes.POINTER(wt.DWORD)]),
    ('GetWindowTextW',ctypes.c_int,[wt.HWND,wt.LPWSTR,ctypes.c_int]),
    ('GetClientRect',wt.BOOL,[wt.HWND,ctypes.POINTER(wt.RECT)]),
    ('GetPropW',wt.HANDLE,[wt.HWND,wt.LPCWSTR]),
    ('IsWindowVisible',wt.BOOL,[wt.HWND]),
    ('IsIconic',wt.BOOL,[wt.HWND]),
    ('GetAsyncKeyState',ctypes.c_short,[ctypes.c_int]),
    ('GetForegroundWindow',wt.HWND,[]),
    ('SetFocus',wt.HWND,[wt.HWND]),
    ('SetForegroundWindow',wt.BOOL,[wt.HWND]),
    ('AttachThreadInput',wt.BOOL,[wt.DWORD,wt.DWORD,wt.BOOL]),
]:
    func=getattr(user32,fn)
    func.restype=result
    func.argtypes=args


def game_window(pid):
    handles=[]
    @enumerator
    def visit(hwnd,_):
        owner=wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd,ctypes.byref(owner))
        if owner.value==pid and user32.IsWindowVisible(hwnd):
            title=ctypes.create_unicode_buffer(128)
            user32.GetWindowTextW(hwnd,title,len(title))
            if title.value=='Last Moon':
                handles.append(hwnd)
        return True
    user32.EnumWindows(visit,0)
    return handles[0] if handles else None


def label(text='',style='',width=None):
    item=QLabel(text)
    item.setTextFormat(PLAIN)
    if style:
        item.setObjectName(style)
    if width:
        item.setFixedWidth(width)
    return item


TEXTURES=BASE/'game/media/materials/textures'

class MoonButton(QPushButton):
    art={}
    def sizeHint(self):
        return QSize(max(118,self.fontMetrics().horizontalAdvance(self.text())+40),34)

    def paintEvent(self,event):
        pressed=self.isChecked() or self.isDown()
        art='buttonDown' if pressed else 'buttonHighlight' if self.underMouse() else 'buttonUp'
        if art not in self.art:
            self.art[art]=QPixmap(str(TEXTURES/(art+'.png')))
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if not self.isEnabled():
            p.setOpacity(.48)
        p.drawPixmap(self.rect(),self.art[art])
        if pressed:
            p.setPen(QColor('#344c82'))
            p.drawLine(self.width()//2-20,self.height()-5,self.width()//2+20,self.height()-5)
        text=self.text().replace('&&','&')
        p.setPen(QColor(255,255,255,170))
        p.drawText(self.rect().translated(0,1),CENTER,text)
        p.setPen(QColor('#0a1a33'))
        p.drawText(self.rect(),CENTER,text)
        p.end()

def button(text,action,style=''):
    item=MoonButton(text)
    item.setCursor(Qt.CursorShape.PointingHandCursor)
    item.clicked.connect(lambda checked=False:action())
    if style:
        item.setObjectName(style)
    return item


def field(hint,length=50,value=''):
    item=QLineEdit(value)
    item.setPlaceholderText(hint)
    item.setMaxLength(length)
    return item


def line(*items):
    layout=QHBoxLayout()
    layout.setSpacing(10)
    for item in items:
        if item is None:
            layout.addStretch()
        else:
            layout.addWidget(item)
    return layout


def page():
    w=QWidget()
    v=QVBoxLayout(w)
    v.setContentsMargins(0,4,0,0)
    v.setSpacing(7)
    return w,v


def fingerprint(pin):
    return ' '.join(pin[i:i+4].upper() for i in range(0,32,4))


class Panel(QWidget):
    def __init__(self,parent,loop,net):
        super().__init__(None,Qt.WindowType.FramelessWindowHint)
        self.game,self.loop,self.net=parent,loop,net
        self.was_login=False
        self.f8_down=False
        self.manual=False
        self.separate=False
        self.compact=False
        self.pending=[]
        self.hoststate={}
        self.rows=[]
        self.offset=0
        self.verify=''
        self.busy=False
        self.bkg=QPixmap(str(BASE/'game/media/materials/textures/startscreen.png'))
        def family(file):
            index=QFontDatabase.addApplicationFont(str(BASE/'game/media/overlays'/file))
            return QFontDatabase.applicationFontFamilies(index)[0] if index>=0 else 'Serif'
        title,body,caption=map(family,['Boom.ttf','LMchat.ttf','Sanford.ttf'])
        self.setStyleSheet("""
        QWidget { color:#102842; font-family:"%s"; font-size:16px; }
        QLabel#title { font-family:"%s"; font-size:32px; color:#152e54; }
        QLabel#heading { font-size:19px; color:#102847; }
        QLabel#col { font-size:15px; color:#203965; }
        QLabel#note,QLabel#status { font-size:16px; color:#173451; }
        QPushButton { font-family:"%s"; font-size:16px; border:none; background:transparent; }
        QLineEdit { background:rgba(255,255,255,170); border:1px solid #fff;
            padding:5px 8px; selection-background-color:#376590; }
        QLineEdit:focus { border:1px solid #456596; background:rgba(255,255,255,216); }
        QCheckBox { spacing:6px; }
        QCheckBox::indicator { width:20px; height:20px; }
        QCheckBox::indicator:unchecked { image:url("%s/checkBoxFalse.png"); }
        QCheckBox::indicator:checked { image:url("%s/checkBoxTrue.png"); }
        QWidget#row { background:rgba(255,255,255,122); border-bottom:1px solid white; }
        """ % (body,title,caption,TEXTURES.as_posix(),TEXTURES.as_posix()))
        self.stack=QStackedWidget(self)
        self.stack.setGeometry(self.rect())
        self.full=QWidget()
        self.stack.addWidget(self.full)
        outer=QVBoxLayout(self.full)
        outer.setContentsMargins(25,15,25,16)
        outer.setSpacing(9)
        self.tabs=[]
        for i,name in enumerate(('Servers','Direct Join','Host Server')):
            tab=button(name,lambda i=i:self.select(i))
            tab.setCheckable(True)
            self.tabs.append(tab)
        outer.addLayout(line(label('Server Browser','title'),None,*self.tabs))
        self.pages=QStackedWidget()
        outer.addWidget(self.pages,1)
        self.status=label('','status')
        self.status.setWordWrap(True)
        self.status.setFixedHeight(39)
        self.status.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
        self.close_btn=button('Close',self.collapse)
        self.close_btn.setFixedWidth(106)
        outer.addLayout(line(self.status,self.close_btn))
        self.small=QWidget()
        self.stack.addWidget(self.small)
        sub=QVBoxLayout(self.small)
        sub.setContentsMargins(19,15,19,15)
        self.connected=label('','heading')
        self.connected.setWordWrap(True)
        self.connected.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        sub.addWidget(self.connected)
        hint=label('First visit? Choose New Account. Never reuse another server’s saved password.','note')
        hint.setWordWrap(True)
        sub.addWidget(hint)
        sub.addWidget(button('Server Browser',self.expand,'main'))
        self.list_page()
        self.direct_page()
        self.host_page()
        # Keep the layout in design units. The view scales the controls and
        # their hit targets together, even below the layout's minimum size.
        self.view=QGraphicsView()
        self.view.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.view.setFrameShape(QFrame.Shape.NoFrame)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.view.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.scene=QGraphicsScene(self.view)
        self.view.setScene(self.scene)
        self.proxy=self.scene.addWidget(self)
        self.view.winId()
        self.view.windowHandle().setParent(parent)
        self.previous=None
        self.last=0

    def paintEvent(self,event):
        p=QPainter(self)
        p.fillRect(self.rect(),QColor('#dceffa'))
        p.setOpacity(.57)
        p.drawPixmap(self.rect(),self.bkg)
        p.setOpacity(1)
        p.fillRect(self.rect().adjusted(13,10,-13,-10),QColor(246,250,255,96))
        p.setPen(QColor('#598db4'))
        p.drawRect(self.rect().adjusted(0,0,-1,-1))
        p.setPen(QColor('white'))
        p.drawRect(self.rect().adjusted(2,2,-3,-3))
        p.end()

    def resizeEvent(self,event):
        self.stack.setGeometry(self.rect())

    def position(self):
        rect=wt.RECT()
        if not user32.GetClientRect(int(self.game.winId()),ctypes.byref(rect)):
            return
        dpr=self.view.windowHandle().devicePixelRatio()
        w,h=int(rect.right/dpr),int(rect.bottom/dpr)
        if min(w,h)<50:
            return
        if self.separate:
            area=self.game.screen().availableGeometry()
            w,h=area.width(),area.height()
        if self.compact:
            width,height=284,202
            scale=min(1.5,w*.39/width,h*.65/height)
            x,y=int(w*.57),int(h*.18)
        else:
            width,height=750,554
            scale=min(1.6,w*.94/width,h*.93/height)
            x,y=(w-round(width*scale))//2,(h-round(height*scale))//2
        if self.separate:
            x,y=x+area.left(),y+area.top()
        geometry=(x,y,width,height,scale,dpr)
        if self.previous!=geometry:
            self.resize(width,height)
            self.scene.setSceneRect(0,0,width,height)
            self.view.resetTransform()
            self.view.scale(scale,scale)
            self.view.resize(round(width*scale),round(height*scale))
            self.view.windowHandle().setPosition(x,y)
            self.previous=geometry
            print(f"Browser {rect.right}x{rect.bottom}, Qt scale {dpr}, panel {self.view.width()}x{self.view.height()}",flush=True)

    def collapse(self):
        self.compact=True
        self.stack.setCurrentIndex(1)
        if self.separate or self.manual:
            self.view.hide()
            self.manual=False
            self.was_login=False
            user32.SetForegroundWindow(int(self.game.winId()))
        else:
            self.position()
        # The renderer and our child window have distinct input queues.
        # Release focus after the Qt mouse event has finished dispatching.
        QTimer.singleShot(60,self.focus_game)

    def focus_game(self):
        hwnd=int(self.game.winId())
        if not self.compact or user32.GetForegroundWindow()!=hwnd:
            return
        current=ctypes.windll.kernel32.GetCurrentThreadId()
        target=user32.GetWindowThreadProcessId(hwnd,None)
        if target and user32.AttachThreadInput(current,target,True):
            try:
                user32.SetFocus(hwnd)
            finally:
                user32.AttachThreadInput(current,target,False)

    def expand(self):
        self.compact=False
        self.stack.setCurrentIndex(0)
        self.position()
        self.view.show()
        self.view.raise_()
        self.view.windowHandle().requestActivate()
        self.select(0)

    def say(self,text,error=False):
        self.status.setText(text)
        self.status.setStyleSheet('color:#932f40;' if error else 'color:#173b57;')

    def select(self,i):
        for j,t in enumerate(self.tabs):
            t.setChecked(i==j)
        self.pages.setCurrentIndex(i)
        if i!=1:
            self.access.clear()
            self.clear_pin()
        self.say('')
        if i==0:
            self.refresh(probe=False)
        elif i==1:
            self.say('Check the host fingerprint with your friend on first join.')
            self.addr.setFocus()
        else:
            self.show_host()

    def job(self,coro,done,msg):
        if self.busy:
            coro.close()
            return
        self.say(msg)
        self.busy=True
        self.full.setEnabled(False)
        future=aio.run_coroutine_threadsafe(coro,self.loop)
        self.pending.append((future,done))

    def tick(self):
        if self.list_job is not None and self.list_job.done():
            result,self.list_job=self.list_job,None
            self.reload.setEnabled(True)
            if self.pages.currentIndex()==0 and not self.busy:
                try:
                    self.rows=sorted(result.result(),key=lambda x:x['name'].lower())
                    self.render()
                    self.say('Refresh to check player counts and ping.' if self.rows else 'No published worlds right now.')
                except Exception:
                    self.say('Server list unavailable. Try Refresh or use Direct Join.',True)
        for f,done in list(self.pending):
            if f.done():
                self.pending.remove((f,done))
                self.busy=False
                self.full.setEnabled(True)
                try:
                    done(f.result())
                except Exception as e:
                    self.say(str(e)[:145] or 'Connection timed out. Check the address and port.',True)
        if time.monotonic()-self.last>1:
            self.last=time.monotonic()
            self.hoststate=self.net.snapshot()
            self.connected.setText(self.hoststate.get('connected') or 'Choose a world first')
            if self.pages.currentIndex()==2 and not self.busy:
                self.show_host()
        hwnd=int(self.game.winId())
        if user32.IsIconic(hwnd):
            return
        state=user32.GetPropW(hwnd,'LastMoonRevival.LogonScreen.v1')
        # F8 is checked only while this game is in the foreground. In fallback
        # mode no external screen sampling or resolution assumptions are needed.
        key=bool(user32.GetForegroundWindow()==hwnd and user32.GetAsyncKeyState(0x77)&0x8000)
        pressed=key and not self.f8_down
        self.f8_down=key
        if pressed:
            # A separate desktop surface also works when a graphics
            # driver cannot composite a foreign child into a Direct3D window.
            if not self.separate:
                self.view.hide()
                self.view.windowHandle().setParent(None)
                self.view.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.MSWindowsFixedSizeDialogHint)
                self.view.setWindowTitle('Last Moon - Server Browser')
                self.separate=True
                self.previous=None
            self.manual=state!=2
            self.was_login=True
            self.expand()
            self.view.activateWindow()
        elif self.separate:
            if self.was_login and not self.manual and state==1:
                self.view.hide()
                self.was_login=False
        elif state==2 and not self.was_login:
            self.was_login=True
            if self.net.connected:
                self.collapse()
                self.view.show()
            else:
                self.expand()
        elif self.was_login and state!=2 and not self.manual:
            self.view.hide()
            self.was_login=False
        if self.was_login:
            self.position()

    def list_page(self):
        page1,v=page()
        self.pages.addWidget(page1)
        self.search=field('Search worlds')
        self.search.textChanged.connect(self.render)
        self.free=QCheckBox('Has space')
        self.unlocked=QCheckBox('No code')
        for c in (self.free,self.unlocked):
            c.toggled.connect(self.render)
        self.list_job=None
        self.reload=button('Refresh',self.refresh)
        v.addLayout(line(self.search,self.free,self.unlocked,self.reload))
        v.addLayout(line(label('   WORLD','col'),None,label('PLAYERS','col',87),label('PING','col',74),label('','col',102)))
        self.servers=[]
        for i in range(5):
            item=QWidget()
            item.setObjectName('row')
            row=QHBoxLayout(item)
            row.setContentsMargins(12,2,8,2)
            title=label()
            title.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
            pop,ping=label('','',90),label('','',70)
            join=button('Join',lambda i=i:self.choose(i),'main')
            join.setFixedWidth(96)
            for cell in (title,pop,ping,join):
                row.addWidget(cell)
            v.addWidget(item)
            self.servers.append((item,title,pop,ping,join))
        v.addStretch()
        self.prev=button('Previous',lambda:self.scroll(-5))
        self.next=button('Next',lambda:self.scroll(5))
        self.count=label('','note')
        v.addLayout(line(self.count,None,self.prev,self.next))
        self.render()

    def refresh(self,probe=True):
        self.rows=[]
        self.render()
        if self.list_job:
            self.list_job.cancel()
            self.list_job=None
        try:
            url=default_url()
        except ValueError as e:
            self.say(str(e),True)
            return
        self.reload.setEnabled(False)
        self.say('Looking for published worlds…')
        self.list_job=aio.run_coroutine_threadsafe(self.net.refresh(url,probe),self.loop)

    def scroll(self,n):
        self.offset=max(0,self.offset+n)
        self.render(reset=False)

    def render(self,*_,reset=True):
        if reset:
            self.offset=0
        query=self.search.text().lower()
        match=[r for r in self.rows if query in r['name'].lower()
               and (not self.free.isChecked() or r['players']<249)
               and (not self.unlocked.isChecked() or not r['locked'])]
        self.visible=match[self.offset:self.offset+5]
        for i,(box,title,pop,ping,join) in enumerate(self.servers):
            box.setVisible(i<len(self.visible))
            if i>=len(self.visible):
                continue
            r=self.visible[i]
            title.setText(r['name']+('  •  Code' if r['locked'] else ''))
            pop.setText(f"{r['players']} / 249")
            ping.setText('-' if r['ping'] is None else f"{r['ping']} ms")
            join.setEnabled(r['players']<249)
        self.count.setText(f'{len(match)} world'+('' if len(match)==1 else 's') + (f'   •   Page {self.offset//5+1} of {(len(match)+4)//5}' if len(match)>5 else ''))
        self.prev.setEnabled(self.offset>0)
        self.next.setEnabled(self.offset+5<len(match))

    def choose(self,i):
        r=self.visible[i]
        self.addr.setText(r['address'])
        self.port.setText(str(r['port']))
        self.access.clear()
        if r['locked']:
            self.select(1)
            self.verify=r['pin']
            self.say('Enter the access code for '+r['name'])
            self.access.setFocus()
        else:
            self.connect_to(r['address'],r['port'],'',r['pin'])

    def direct_page(self):
        direct,v=page()
        self.pages.addWidget(direct)
        v.addWidget(label('Join a player-hosted world','heading'))
        v.addWidget(label('Ask the host for their public IPv4 address and TCP port.','note'))
        self.addr=field('Host IPv4',15)
        self.addr.setInputMethodHints(Qt.InputMethodHint.ImhFormattedNumbersOnly)
        self.port=field('TCP port',5,'40120')
        
        self.access=field('Leave blank for open worlds',64)
        self.access.setEchoMode(QLineEdit.EchoMode.Password)
        for text,control in [('Address',self.addr),('TCP port',self.port),('Access code',self.access)]:
            v.addLayout(line(label(text,'',130),control))
            control.returnPressed.connect(self.direct)
        self.confirm=button('Join Server',self.direct,'main')
        for item in (self.addr,self.port):
            item.textChanged.connect(self.clear_pin)
        self.identity=label('','note')
        v.addWidget(self.identity)
        v.addStretch()
        v.addLayout(line(None,self.confirm))

    def clear_pin(self):
        self.verify=''
        self.identity.clear()
        self.confirm.setText('Join Server')

    def direct(self):
        self.connect_to(self.addr.text().strip(),self.port.text(),self.access.text(),self.verify)

    def connect_to(self,addr,port,code,pin=''):
        def complete(reply):
            if 'verify' in reply:
                self.verify=reply['verify']
                self.identity.setText('Host fingerprint    '+fingerprint(self.verify))
                self.confirm.setText('Trust && Join')
                self.say('Compare this fingerprint with the host. Join only if it matches.')
            else:
                self.clear_pin()
                self.access.clear()
                self.connected.setText(reply['name'])
                self.collapse()
        self.job(self.net.join(addr,port,code,pin),complete,'Connecting to the host…')

    def host_page(self):
        host,v=page()
        self.pages.addWidget(host)
        self.host_title=label('Host a world','heading')
        v.addWidget(self.host_title)
        self.world=field('World name',28,'Moonrise')
        self.listen=field('TCP port',5,'40120')
        self.secret=field('Optional • share only with friends',64)
        self.secret.setEchoMode(QLineEdit.EchoMode.Password)
        for text,control in [('World name',self.world),('TCP port',self.listen),('Access code',self.secret)]:
            v.addLayout(line(label(text,'',130),control))
        self.publish=QCheckBox('Publish in the server browser for everyone')
        v.addWidget(self.publish)
        self.host_info=label('','note')
        self.host_info.setWordWrap(True)
        v.addWidget(self.host_info)
        self.print_id=label('','note')
        v.addWidget(self.print_id)
        v.addStretch()
        self.start=button('Start Server',self.start_host,'main')
        self.stop=button('Stop Server',self.stop_host)
        self.enter=button('Join Server',lambda:self.connect_to('127.0.0.1',self.hoststate['port'],''),'main')
        v.addLayout(line(None,self.stop,self.start,self.enter))

    def show_host(self):
        state=self.hoststate
        running='name' in state
        self.start.setVisible(not running)
        self.stop.setVisible(running)
        self.enter.setVisible(running)
        for item in (self.world,self.listen,self.secret,self.publish):
            item.setEnabled(not running)
        if running:
            self.host_title.setText(f"Hosting • {state['players']} / 249 players")
            self.print_id.setText('Host fingerprint    '+fingerprint(state['pin']))
            self.host_info.setText(f"Friends use Direct Join with your public IPv4 and TCP port {state['port']}. Keep the game open while hosting.")
            self.say(state['message'] or ('Published in the server browser.' if state['listed'] else
                     'Publishing…' if state['publish'] else 'Unlisted • accessible by address.'),bool(state['message']))
        else:
            self.host_title.setText('Host a world')
            self.print_id.clear()
            self.host_info.setText('Starting opens a TCP listener. Forward this port on your router for internet play. Publishing shares your public IP, port and world details with everyone. Use a code to limit access to friends.')

    def start_host(self):
        try:
            url=default_url() if self.publish.isChecked() else ''
        except ValueError as e:
            self.say(str(e),True)
            return
        def running(state):
            self.hoststate=state
            self.show_host()
        self.job(self.net.host(self.world.text(),self.listen.text(),self.secret.text(),
                               self.publish.isChecked(),url),running,'Starting local services…')

    def stop_host(self):
        def stopped(_):
            self.hoststate={}
            self.show_host()
            self.say('Server stopped.')
        self.job(self.net.stop(),stopped,'Stopping host and removing the listing…')


def main():
    STATE.mkdir(exist_ok=True,parents=True)
    lock=(STATE/'lock').open('w')
    msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    # Let Qt select per-monitor DPI awareness before creating any windows.
    app=QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    stage(STATE/'player')
    loop=aio.SelectorEventLoop()
    thread=threading.Thread(target=loop.run_forever,daemon=True)
    thread.start()
    with tempfile.TemporaryDirectory(prefix='lm-client-') as link:
        net=Network(STATE,link)
        proc=spawn('client',STATE/'player',link)
        ui=None
        def poll():
            nonlocal ui
            if proc.poll() is not None:
                app.exit(proc.returncode)
                return
            if ui is None:
                fresh=game_window(proc.pid)
                if fresh:
                    ui=Panel(QWindow.fromWinId(fresh),loop,net)
                    timer.setInterval(45)
            if ui:
                ui.tick()
        timer=QTimer()
        timer.timeout.connect(poll)
        timer.start(500)
        try:
            return app.exec()
        finally:
            timer.stop()
            terminate(proc)
            if ui:
                if ui.list_job:
                    ui.list_job.cancel()
                for f,_ in ui.pending:
                    f.cancel()
            aio.run_coroutine_threadsafe(net.close(),loop).result(10)
            loop.call_soon_threadsafe(loop.stop)
            thread.join()
            loop.close()


if __name__=='__main__':
    sys.exit(main())
