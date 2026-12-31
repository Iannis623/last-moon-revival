# Last Moon Revival

**[Windows server browser patch (24 KB)](https://github.com/Iannis623/last-moon-revival/releases/download/v0.1.1-playtest/Last-Moon-Windows-Browser-Fix.zip)** · **[Full Windows game with fix](https://github.com/Iannis623/last-moon-revival/releases/download/v0.1.1-playtest/Last-Moon-Windows-Browser-Fix-Full.zip)** · **[Full Linux game](https://github.com/Iannis623/last-moon-revival/releases/download/v0.1.0-playtest/Last-Moon-Linux-Public-Full.zip)**

[Windows release notes](https://github.com/Iannis623/last-moon-revival/releases/tag/v0.1.1-playtest) · [Source ZIP](https://github.com/Iannis623/last-moon-revival/releases/download/v0.1.1-playtest/Last-Moon-Windows-Browser-Fix-Source.zip) · [Windows checksums](https://github.com/Iannis623/last-moon-revival/releases/download/v0.1.1-playtest/Last-Moon-Windows-Browser-Fix-SHA256.txt) · [Screenshots](#screenshots) · [Build from source](#build-from-source)

Last Moon Revival is an unofficial revival of **Last Moon 0.4.2**. Windows and Linux players can host a world, browse published servers in **Play**, or join a friend directly.

## Windows fix for Play opening the Account screen

If you already have the **v0.1.0 Windows full game**, you only need the [small patch](https://github.com/Iannis623/last-moon-revival/releases/download/v0.1.1-playtest/Last-Moon-Windows-Browser-Fix.zip). New players can download the [full Windows ZIP](https://github.com/Iannis623/last-moon-revival/releases/download/v0.1.1-playtest/Last-Moon-Windows-Browser-Fix-Full.zip), which includes the fix.

1. Close Last Moon and the launcher. Make a copy of the extracted game folder.
2. Extract the patch into that copy so its `Play.cmd` replaces the existing `Play.cmd`. Merge the folders and replace matching files. Keep `.online` for saves and settings.
3. Double-click `Play.cmd` and leave the launcher open. Choose **Direct3D9** and set **Full Screen** to **No**. Use your preferred supported resolution and Windows display scale.
4. Click **Play**. If you only see **Account**, focus the game and press **F8** to open the server browser in a separate window. Join a world or start your own before choosing **New Account**.

The browser now reads the Account menu state from OGRE and scales to fit the game window. The Windows build was tested under Wine at several resolutions and simulated display scales from 100% to 200%. Native Windows 11 confirmation is still needed. If you try it, please report your resolution, Windows display scale, whether Play opened the browser, and whether F8 worked. Keep passwords and the `.online` folder private.

## Play

Extract the full game ZIP into a writable folder. Use **Direct3D9** in windowed mode. Open **Play** for multiplayer or **Play Offline** to explore three maps.

- **Windows 10 or 11 x64** - Double-click `Play.cmd`. Keep the launcher open. [Windows instructions](windows/START%20HERE.md)
- **Linux x86-64** - Run `bash 'Play Last Moon Online.sh'`. You need X11 or XWayland, Proton Experimental, Python 3.11+, PyQt6, Pillow, Bubblewrap, OpenSSL, libxcb and xwininfo. [Linux instructions](linux/START%20HERE.md)

Linux remains on v0.1.0. If you have an earlier Last Moon Online Linux bundle, close the game and merge the [Linux browser update](https://github.com/Iannis623/last-moon-revival/releases/download/v0.1.0-playtest/Last-Moon-Linux-Browser-Update.zip) into the extracted folder. [Linux checksums](https://github.com/Iannis623/last-moon-revival/releases/download/v0.1.0-playtest/Last-Moon-Public.sha256)

## Host and join

1. Open **Play → Host Server**, choose a world name and set an access code if desired. Choose **Publish in the server browser for everyone** to appear on the shared list. Publishing is optional and exposes your public IPv4 address, port and world details.
2. Select **Start Server**, then **Join Server**. Leave the game running while hosting. Internet guests need a reachable TCP port, by default **40120**. Forward that TCP port to the host if necessary. Leave the legacy UDP ports closed.
3. Guests choose **Play → Servers → Refresh → Join**. For an unlisted world, use **Direct Join** with the host's public or LAN IPv4 address and TCP port. Compare the fingerprint with the host before trusting a new address.
4. Use **New Account** on the first visit to each host. Each host stores its own accounts and characters. Use a unique game-only password and disposable recovery details. Keep your entire `.online` folder private.

The [public directory](https://last-moon-online-directory.alert-fig-5216.chatgpt.site) loads automatically. The list is empty when nobody is publishing. Listings expire after about 65 seconds without a heartbeat. The directory cannot relay gameplay or open router ports. **Refresh** contacts listed hosts directly to check latency. For a separate directory, set `LAST_MOON_DIRECTORY` to a trusted HTTPS origin before launching.

**Playtest build.** Use trusted hosts and players. The legacy game and server have not been audited for hostile participants. We verified two players, movement and chat with each platform hosting in turn on one Linux machine. The Windows package ran under Wine. Native Windows and gameplay across two internet connections remain unverified.

## Screenshots

| Server browser | Host Server |
| --- | --- |
| ![Public server list](screenshots/server-browser.png) | ![Host Server with optional publishing](screenshots/host-server.png) |

| Direct Join | Multiplayer playtest |
| --- | --- |
| ![Join by IPv4 and TCP port](screenshots/direct-join.png) | ![Two characters exchanging chat in one world](screenshots/multiplayer.png) |

## Build from source

Windows builds also require the 32-bit MinGW-w64 C compiler (`i686-w64-mingw32-gcc`) for the [menu plugin](windows/development/BUILD.md). Use `CC=i686-w64-mingw32-gcc-posix` if needed. The 64-bit server compiler is unchanged.

Use Linux with Git, Python 3.11+, GNU tar, patch, Bash, GNU build tools and g++. Install the MinGW-w64 x86-64 POSIX compiler for Windows builds. The build downloads a pinned KITO revision and applies the platform patch. Pass `--kito /path/to/KITO` to use an existing Git checkout containing that commit.

```bash
python3 tools/build.py linux --game /path/to/LastMoon/game
python3 -B .build/linux/development/check-online.py
bash '.build/linux/Play Last Moon Online.sh'
```

The game folder must contain the original 0.4.2 `game.exe` and media. You can omit `--game` to build just the launcher and server. For a playable Windows build, reuse the game and runtime folders from the extracted full Windows release.

```bash
python3 tools/build.py windows --bundle '/path/to/Last Moon Public - Windows'
```

Copy `.build/windows` to Windows and launch `Play.cmd`. The two launcher source trees live in [linux](linux) and [windows](windows). The [directory service](directory) uses a Worker and a D1 database bound as `DB`. Apply its schema in `directory/drizzle`. Run `cd directory && node scripts/check.mjs` with Node 24 to test the listing rules locally.

## Credits

Thanks to the original Last Moon creators, KovuLKD and the KITO contributors. Revival contributions use the [MIT license](LICENSE). See [third-party notices](NOTICE.md) for the original game and dependencies.
