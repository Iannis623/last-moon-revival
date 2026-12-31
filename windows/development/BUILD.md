# Windows components

The launcher is Python source in online. Rebuild the services using development/build.sh on Linux with the MinGW-w64 x86_64 POSIX compiler and GNU build tools. Keep the 41000 and 41010 loopback ports separate from the client ports. The world address sent to clients uses the client bridge port 40000.

The original game and art belong to their creators. See game/CREDIT!.txt and the KITO notices here. Server code includes RakNet. The Windows build uses MinGW-w64 winpthreads (WINPTHREADS-LICENSE).

runtime contains CPython 3.13.17 embedded for AMD64 from python.org (LICENSE.txt). python313._pth adds ../online. Windows wheels are from PyPI, with metadata and notices in runtime/*.dist-info. Qt for Python uses dynamically loaded Qt, PySide6 Essentials and Shiboken 6.8.3, with LGPLv3 and GPLv3 texts here. Matching sources are available from https://download.qt.io/archive/qt/6.8/6.8.3/ and https://download.qt.io/archive/QtForPython/pyside6/6.8.3/ . Replace the corresponding files in runtime with a compatible build to change them.

The redist directory contains the game’s three x86 runtime libraries from Microsoft. Sources are [Visual C++ 2010 SP1 x86](https://www.microsoft.com/en-us/download/details.aspx?id=26999) and [DirectX June 2010](https://www.microsoft.com/en-us/download/details.aspx?id=8109). The launcher copies the DLLs beside the staged game without system installation.

## Windows menu plugin

Build with `bash development/browser/build.sh` from the extracted Windows bundle on Linux with 32-bit MinGW-w64 GCC. Set `CC=i686-w64-mingw32-gcc-posix` if needed. The launcher stays 64-bit. The game loads the 32-bit `online/LMMenu.dll` through the staged Plugins.cfg.

The plugin queries the public OGRE OverlayManager and Overlay visibility methods on the game's message thread. It exposes the state through a property on the Last Moon window. Only the matching 0.4.2 OgreMain.dll uses this plugin. The launcher uses the game process ID to find the window. It does not sample the screen. The panel and controls scale together in a Qt graphics view.

For a smoke test, open Play in a window, confirm the Servers tab, then test Direct Join and Host Server. Leave Publish off and start a local world. Join Server should show Account with the smaller panel beside it. New Account should hide the panel. Go back to Account, press F8, and confirm the separate browser opens. Repeat with Windows scaling at 100%, 125%, 150%, 175% and 200% and both small and widescreen resolutions.
