# Windows components

The launcher is Python source in online. Rebuild the services using development/build.sh on Linux with the MinGW-w64 x86_64 POSIX compiler and GNU build tools. Keep the 41000 and 41010 loopback ports separate from the client ports. The world address sent to clients uses the client bridge port 40000.

The original game and art belong to their creators. See game/CREDIT!.txt and the KITO notices here. Server code includes RakNet. The Windows build uses MinGW-w64 winpthreads (WINPTHREADS-LICENSE).

runtime contains CPython 3.13.17 embedded for AMD64 from python.org (LICENSE.txt). python313._pth adds ../online. Windows wheels are from PyPI, with metadata and notices in runtime/*.dist-info. Qt for Python uses dynamically loaded Qt, PySide6 Essentials and Shiboken 6.8.3, with LGPLv3 and GPLv3 texts here. Matching sources are available from https://download.qt.io/archive/qt/6.8/6.8.3/ and https://download.qt.io/archive/QtForPython/pyside6/6.8.3/ . Replace the corresponding files in runtime with a compatible build to change them.

The redist directory contains the game’s three x86 runtime libraries from Microsoft. Sources are [Visual C++ 2010 SP1 x86](https://www.microsoft.com/en-us/download/details.aspx?id=26999) and [DirectX June 2010](https://www.microsoft.com/en-us/download/details.aspx?id=8109). The launcher copies the DLLs beside the staged game without system installation.
