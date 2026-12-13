# Credits and third-party notices

## Last Moon 0.4.2

Last Moon Revival is an unofficial community project. The original game client, artwork, fonts, sound, text, levels and other game content belong to their respective creators. See `game/CREDIT!.txt` in the game for the original credits. The screenshots illustrate the game and the new multiplayer interface. The MIT license covers the revival contributions only. The original game and third-party components keep their own terms.

## Server

These patches target [KITO at ac76835](https://github.com/kitogit/KITO/tree/ac76835dc85de7e7d0d811462860edbd61e1cceb), based on KovuLKD's Impressive Title. See the upstream [license](third-party/KITO-LICENSE) and [legal notice](third-party/KITO-LEGAL). The server uses RakNet 3.25 from that revision. See the notices in the upstream files for individual components. The Windows services use [winpthreads](third-party/WINPTHREADS-LICENSE).

## Launchers

Linux uses system Python, Qt through PyQt6, Pillow, XCB, OpenSSL, Bubblewrap and Steam Proton Experimental. Windows uses embedded Python, Qt for Python, cryptography and the game's Windows runtime dependencies. See the [Windows build notes](windows/development/BUILD.md) and [input hashes](windows/development/inputs.sha256). Each dependency remains subject to its own terms.
