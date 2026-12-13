# Last Moon Revival

**[Download the full Windows game ZIP](https://github.com/Iannis623/last-moon-revival/releases/download/v0.1.0-playtest/Last-Moon-Windows-Public-Full.zip)** · **[Download the full Linux game ZIP](https://github.com/Iannis623/last-moon-revival/releases/download/v0.1.0-playtest/Last-Moon-Linux-Public-Full.zip)** · [Release notes](https://github.com/Iannis623/last-moon-revival/releases/tag/v0.1.0-playtest) · [Screenshots](#screenshots) · [Build from source](#build-from-source)

An unofficial revival of **Last Moon 0.4.2**. Host a world from the game, find published servers in **Play**, or join a friend directly. Windows and Linux players can share the same world.

## Play

Extract the full game ZIP into a writable folder. Choose **Direct3D9**, **800 × 600** and **Full Screen → No**. Open **Play** for multiplayer or **Play Offline** to explore three maps.

- **Windows 10 or 11 x64** · Double-click `Play.cmd`. Keep the launcher open. [Windows instructions](windows/START%20HERE.md)
- **Linux x86-64** · Run `bash 'Play Last Moon Online.sh'`. You need X11 or XWayland, Proton Experimental, Python 3.11+, PyQt6, Pillow, Bubblewrap, OpenSSL, libxcb and xwininfo. [Linux instructions](linux/START%20HERE.md)

Already using an earlier Last Moon Online full bundle? Close the game and merge the [Windows browser update](https://github.com/Iannis623/last-moon-revival/releases/download/v0.1.0-playtest/Last-Moon-Windows-Browser-Update.zip) or [Linux browser update](https://github.com/Iannis623/last-moon-revival/releases/download/v0.1.0-playtest/Last-Moon-Linux-Browser-Update.zip) into your existing folder. New players only need the full ZIP. [SHA-256 checksums](https://github.com/Iannis623/last-moon-revival/releases/download/v0.1.0-playtest/Last-Moon-Public.sha256)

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
