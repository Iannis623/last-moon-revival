"""Reconstruct the server source from a pinned KITO commit and build a play folder."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess as sp
import tempfile

BASE = Path(__file__).resolve().parents[1]
BUILD = BASE/'.build'
REVISION = 'ac76835dc85de7e7d0d811462860edbd61e1cceb'
CLIENT = '2b49648409dc6f1078653a81a4daca6d960eb042e0811be55bca1e1c24c8e49d'


def run(*args, **kwargs):
    sp.run(args, check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('platform', choices=['linux','windows'])
    parser.add_argument('--kito', type=Path, help='Local Git checkout containing the pinned revision')
    parser.add_argument('--game', type=Path, help='Extracted game folder containing game.exe')
    parser.add_argument('--bundle', type=Path, help='Matching extracted full bundle for local game and runtime files')
    args = parser.parse_args()
    target = BUILD/args.platform
    game = args.game or (args.bundle/'game' if args.bundle else None)
    if game and sha256((game/'game.exe').read_bytes()).hexdigest() != CLIENT:
        parser.error('Expected an unmodified Last Moon 0.4.2 game folder.')
    if args.platform=='windows' and args.bundle:
        for folder in ('runtime','redist'):
            if not (args.bundle/folder).is_dir():
                parser.error('Use the full Windows bundle for Windows runtime files.')
    BUILD.mkdir(exist_ok=True)
    repo = args.kito or BUILD/'kito'
    if not repo.exists() and not args.kito:
        run('git','init','-q',repo)
    if not args.kito and sp.run(['git','-C',repo,'cat-file','-e',REVISION],stderr=sp.DEVNULL).returncode:
        run('git','-C',repo,'fetch','--depth=1','https://github.com/kitogit/KITO.git',REVISION)
    with tempfile.TemporaryDirectory(dir=BUILD) as temp:
        out = Path(temp)/args.platform
        shutil.copytree(BASE/args.platform,out,ignore=shutil.ignore_patterns(
            '.online','runtime','redist','game','server','__pycache__'))
        src = out/'development'
        (out/'server').mkdir()
        archive = Path(temp)/'source.tar'
        run('git','-C',repo,'archive','-o',archive,REVISION,'src/server','src/client/include',
            'config','deps/RakNet-3.25/Source','LICENSE','LEGAL')
        run('tar','-xf',archive,'-C',src)
        for file in src.rglob('*'):
            if file.suffix in ('.h','.cpp'):
                file.write_bytes(file.read_bytes().replace(b'\r\n',b'\n'))
        with (BASE/'server'/(args.platform+'.patch')).open('rb') as patch:
            run('patch','--batch','--fuzz=0','-p1','-d',src,stdin=patch)
        run('bash',src/'build.sh')
        if game:
            shutil.copytree(game,out/'game')
        if args.platform=='windows':
            shutil.copyfile(BASE/'third-party/WINPTHREADS-LICENSE',src/'WINPTHREADS-LICENSE')
            if args.bundle:
                for folder in ('runtime','redist'):
                    shutil.copytree(args.bundle/folder,out/folder)
                for name in ('LGPL-3','GPL-3'):
                    shutil.copyfile(args.bundle/'development'/name,src/name)
        shutil.copytree(out,target,dirs_exist_ok=True)
    print('Built',target)


if __name__=='__main__':
    main()
