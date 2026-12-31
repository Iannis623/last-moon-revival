"""Stage Last Moon from the extracted game, preserving local profiles and saves."""
from pathlib import Path
import shutil

support = Path(__file__).resolve().parent
src = support.parent / 'game'
maps = ('Default', 'Hidden Valley', 'Portal Island')


def write(path, content):
    path.write_bytes(content.replace('\n', '\r\n').encode('ascii'))


def campaign(world):
    return f"""[Initialize]
World_Load={world}
Sky_DayTime=1100
Sky_FreezeTime=false
Unit_Create=PLAYER,Explorer,Body,Head3,Maneless,Tail1,Wingless,PS_RakkMat,Tuftless
IgnoreGameOver=true

[]
EventCondition=PROGRESS,0
Unit_Reset=PLAYER
Unit_SetHP=PLAYER,700
Unit_ClearAttackList=PLAYER
Unit_PushAttackList=PLAYER,Dash
Unit_PushAttackList=PLAYER,Slash
Unit_PushAttackList=PLAYER,Roundhouse
Unit_PushAttackList=PLAYER,Somersault
Player_AddSkill=Cure,10
FadeIn=2
"""


def stage(root):
    dst = root / 'game'
    (root / 'home').mkdir(exist_ok=True, parents=True)
    if not (dst / '.installed').exists():
        shutil.copytree(src, dst, dirs_exist_ok=True)
        (dst / '.installed').touch()
    if not (dst / 'ogre.cfg').exists():
        shutil.copyfile(support / 'ogre.cfg', dst / 'ogre.cfg')
    settings = dst / 'Settings.cfg'
    if not settings.exists():
        shutil.copyfile(support / "Settings.cfg", settings)
    # Old Direct3D grass shaders fail under Wine's software renderer.
    settings.write_bytes(settings.read_bytes().replace(b'Grass = true', b'Grass = false'))
    index = ''
    for i, world in enumerate(maps):
        name = f'Explore{i:02}.campaign'
        write(dst / name, campaign(world))
        index += f'[{world}]\n{name}\n'
    write(dst / 'Campaigns.cfg', index + '#')
    gui = Path('media/overlays/gui.overlay')
    overlay = (src / gui).read_bytes()
    for before, after in [(b'Testing', b'Play Offline'), (b'Multiplayer', b'Play'),
                          (b'Campaign\r\n', b'Explore\r\n')]:
        overlay = overlay.replace(b'caption ' + before, b'caption ' + after)
    overlay = overlay.replace(b'caption Play\r\n\t\t\talignment center',b'caption Account\r\n\t\t\talignment center')
    (dst/gui).write_bytes(overlay)
    # This optional plugin is built for the original 32-bit OGRE ABI only.
    import hashlib
    plugins=(src/'Plugins.cfg').read_bytes().rstrip()+b'\r\n'
    plugin=support/'LMMenu.dll'
    if (plugin.is_file() and hashlib.sha256((dst/'OgreMain.dll').read_bytes()).hexdigest()
            == 'c8cff5c83e1972bf6d58393a8ea11585995d29046d4694aaa0a8fc897df8ea63'):
        shutil.copyfile(plugin,dst/plugin.name)
        plugins+=b'Plugin=LMMenu\r\n'
    else:
        print('Menu plugin unavailable. Press F8 on the Account screen.',flush=True)
    (dst/'Plugins.cfg').write_bytes(plugins)
    write(dst / 'update.txt', """Last Moon 0.4.2

Play Offline
Pick a map to explore.
WASD to move, Space to jump.

Play
Browse or host a world.
F8 opens the browser.

Use a unique game password.""")
    (dst / 'localIP.txt').write_bytes(b'127.0.0.1'.ljust(32,b'\0'))

    # Keep the legacy fallback address on this PC even without a hosts file.
    original=(src/'game.exe').read_bytes()
    target=original.replace(b'it.myzpyz.nu',b'127.0.0.1'.ljust(12,b'\0'))
    if (dst/'game.exe').read_bytes()!=target:
        (dst/'game.exe').write_bytes(target)
    for dll in (support.parent/'redist').glob('*.dll'):
        if not (dst/dll.name).exists():
            shutil.copyfile(dll,dst/dll.name)
