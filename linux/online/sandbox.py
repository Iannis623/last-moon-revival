import os
from pathlib import Path
import subprocess
import sys
import time

BASE = Path(__file__).resolve().parent.parent


def spawn(mode, state, link):
    state.mkdir(exist_ok=True, parents=True)
    args = ['bwrap','--die-with-parent','--unshare-net','--unshare-pid','--unshare-ipc',
            '--clearenv','--ro-bind','/usr','/usr','--ro-bind','/etc','/etc',
            '--symlink','usr/bin','/bin','--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64',
            '--dev','/dev','--proc','/proc','--tmpfs','/tmp','--setenv','PATH','/usr/bin:/bin',
            '--setenv','LANG','C.UTF-8','--setenv','PYTHONDONTWRITEBYTECODE','1',
            '--ro-bind',str(BASE/'online'),'/online','--bind',str(state),'/data',
            '--bind',str(link),'/link','--chdir','/data']
    if mode == 'client':
        proton = Path(os.getenv('LAST_MOON_PROTON',Path.home()/'.local/share/Steam/steamapps/common/Proton - Experimental/files'))
        if not (proton/'bin/wine').is_file():
            raise ValueError('Set LAST_MOON_PROTON to the Proton Experimental files directory.')
        args += ['--ro-bind',str(proton),'/proton','--ro-bind','/sys','/sys',
                 '--ro-bind','/tmp/.X11-unix','/tmp/.X11-unix','--ro-bind',str(BASE/'online/hosts'),'/etc/hosts',
                 '--setenv','HOME','/data/home','--setenv','DISPLAY',os.environ['DISPLAY'],
                 '--setenv','WINEPREFIX','/data/prefix','--setenv','WINEDLLPATH','/proton/lib/vkd3d:/proton/lib/wine',
                 '--setenv','WINEDEBUG','fixme-all']
        auth = Path(os.getenv('XAUTHORITY',Path.home()/'.Xauthority'))
        if auth.is_file():
            args += ['--ro-bind',str(auth),'/tmp/xauth','--setenv','XAUTHORITY','/tmp/xauth']
    else:
        args += ['--ro-bind',str(BASE/'server'),'/server','--setenv','KITO_HOST_ADDRESS','127.0.0.1',
                 '--setenv','KITO_PUBLISH_POPULATION','1']
    with (state/'run.log').open('w') as log:
        return subprocess.Popen(args+['--','/usr/bin/python3','/online/sandbox.py',mode],
                                stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)


def run():
    from bridge import gateway
    import asyncio
    import threading
    mode = sys.argv[1]
    if mode == 'client':
        threading.Thread(target=lambda: asyncio.run(gateway(False)),daemon=True).start()
        return subprocess.call(['/proton/bin/wine','game.exe','-walrus'],cwd='game')
    for ch in '0ABCDEFGHIJKLMNOPQRSTUVWXYZ':
        (Path('Data')/ch).mkdir(parents=True,exist_ok=True)
    services = []
    for name,ready in [('LoginServer','Server started, waiting'),('GameServer','Connected to main server')]:
        path = Path(name+'.log')
        with path.open('w') as log:
            proc = subprocess.Popen(['stdbuf','-oL','/server/'+name],stdout=log,stderr=subprocess.STDOUT)
        services.append(proc)
        for i in range(100):
            if ready in path.read_text(errors='replace'):
                break
            if proc.poll() is not None:
                return 1
            time.sleep(.1)
        else:
            return 1
    threading.Thread(target=lambda: asyncio.run(gateway(True)),daemon=True).start()
    while all(p.poll() is None for p in services):
        time.sleep(.25)
    return 1


if __name__ == '__main__':
    sys.exit(run())
