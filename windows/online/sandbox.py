"""Manage native Windows services, bound to loopback only."""
import os
from pathlib import Path
import subprocess
import time

BASE = Path(__file__).resolve().parent.parent

def spawn(mode, state, link):
    state.mkdir(exist_ok=True, parents=True)
    if mode=='client':
        with (state/'run.log').open('w') as log:
            return subprocess.Popen([str(state/'game/game.exe'),'-walrus'],cwd=state/'game',
                                    stdout=log,stderr=subprocess.STDOUT)
    return World(state)

class World:
    def __init__(self,state):
        self.services=[]
        for ch in '0ABCDEFGHIJKLMNOPQRSTUVWXYZ':
            (state/'Data'/ch).mkdir(parents=True,exist_ok=True)
        env=dict(os.environ,KITO_HOST_ADDRESS='127.0.0.1',KITO_MANAGED='1',KITO_PUBLISH_POPULATION='1')
        try:
            for name in ('LoginServer','GameServer'):
                with (state/(name+'.log')).open('wb') as log:
                    p=subprocess.Popen([str(BASE/'server'/(name+'.exe'))],cwd=state,env=env,
                        stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,
                        creationflags=subprocess.CREATE_NO_WINDOW)
                self.services.append(p)
                if name=='LoginServer':
                    time.sleep(.35)
        except BaseException:
            self.terminate()
            self.wait()
            raise

    def poll(self):
        return next((p.returncode for p in self.services if p.poll() is not None),None)

    def terminate(self):
        for p in reversed(self.services):
            p.stdin.close()

    def wait(self,timeout=None):
        for p in reversed(self.services):
            p.wait(timeout)

    def kill(self):
        for p in self.services:
            if p.poll() is None:
                p.kill()
