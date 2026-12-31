# Last Moon Online · Windows x64 test build

Extract the entire ZIP into a short writable folder such as C:\Games. Double-click **Play.cmd** and leave the launcher open. The first launch makes a separate game copy. Allow about 2 GB of disk space after extraction. In the rendering dialog, select **Direct3D9**, **800 × 600**, **Full Screen → No** and click **OK**.

Click **Play** to open the server browser, then choose **Host Server** or **Direct Join**. For the offline maps, use **Play Offline**. Use the launcher every time. Opening game.exe directly skips the browser and networking.

This package targets 64-bit Windows 10 and 11. It includes the game, two Windows server executables, Python, the browser, and the 32-bit runtime DLLs used by the game. Use one running copy per PC. Only the launcher (runtime/python.exe) needs incoming TCP on your chosen hosting port. The game and both server executables communicate locally.

## Windows server browser fix

The launcher now reads the Account menu state from a small 32-bit OGRE plugin in the staged game. The interface fits the game window at your current display scale. You can leave Windows display scaling as it is. Use Direct3D9 in windowed mode. Exclusive fullscreen is unsupported.

If you reach Account without seeing the browser, press **F8** with the game in focus. This opens a separate browser window for graphics drivers that cannot show the embedded panel. Choose a world or start your own, then choose **Join Server** before you create an account. F8 opens the separate browser again until you restart. If reporting trouble, share only the resolution, Windows scaling, and whether F8 worked. Keep credentials and the entire .online folder private.

## Start a world

1. Choose **Play → Host Server**. Give your world a name. For a friends-only session, set a long unique **Access code** and leave publication off. Anyone who can reach an open server can attempt to join it even when it is unlisted.
2. Keep the default **TCP 40120** or choose a free port above 1023. Click **Start Server**. For internet play, allow this TCP port on the host firewall and forward the same TCP port on the router to the hosting PC. The launcher makes no router or firewall changes. Leave the old game UDP ports closed.
3. For published worlds, friends can use Play → Servers → Join. For Direct Join, share your public IPv4 address, TCP port, host fingerprint and access code with friends privately. On the same LAN use your LAN address. The host can click **Join Server** directly.
4. Keep Last Moon open. In a world, **Escape → Restart** returns to the title. Choose **Play → Server Browser → Host Server → Stop Server** to shut down. Closing the game also stops hosting. Characters belong to this host.

## Join a friend

Choose **Play → Direct Join**. Enter the address and TCP port, then the access code if set. Click **Join Server**. On the first direct connection, compare the fingerprint with the one displayed on your friend's Host Server page before trusting it. If the identity later changes, verify the host and address before removing that saved entry in the local known-hosts.json file.

At the Account page, use **New Account** on the first visit to each host. The server stores its own accounts. Use a disposable game-only username, password and recovery details. A host controls the server and can read data you send. Avoid saving passwords when changing hosts. Sign in, create a character and click **Start**. The chat can show 127.0.0.1 because the game talks to its private local bridge.

If inbound connections are blocked by carrier-grade NAT or double NAT, the host may need a public IPv4 from the ISP or another player with a reachable port to host. A directory cannot fix connectivity. No VPN or invitation file is required.

## Publish and discover

Play → Servers automatically loads the shared Last Moon list. Click Join beside a world, or enter its code if prompted. Search, Has space and No code narrow the list. Refresh checks each listed server directly for ping and current player counts. A dash means ping has not been measured or the host did not respond. Contacting servers directly makes your network address visible to their operators. The player limit of 249 is the protocol limit. Only two simultaneous players have been tested.

To appear in the list, open Play → Host Server, check **Publish in the server browser for everyone**, then click Start Server. This opt-in shares your public IPv4 address, port, world name, player count, access-code requirement and public certificate fingerprint. Even a locked world is visible when published. The directory receives no access code, game password or character data. Hosts refresh their listing every 15 seconds. Stopping removes the listing. After an interruption it disappears within about 65 seconds, and the next write purges expired records.

The public service supports up to 64 current listings and four per IPv4 address. It only lists servers. You still need a reachable TCP port for internet guests. Direct Join and unlisted hosting work independently. Only play with people you trust.

Both packages use https://last-moon-online-directory.alert-fig-5216.chatgpt.site automatically. Earlier saved directory.url files are ignored. For a separate community, operators can still run online/directory.py and set LAST_MOON_DIRECTORY to their own HTTPS base URL before launching on each participating PC.

## Limits and saves

Use this experimental build with trusted friends. The host exposes a TLS 1.3 connection and passes the game's two UDP streams through it. On Windows, the legacy UDP bridge binds to loopback ports 40010 and 40000. The hosting services use loopback ports 41010 and 41000. Keep these ports free and closed to the network. The game and services run as ordinary Windows processes under your account. Legacy game data still reaches the game and server. They have not been audited for hostile players. Long-distance play may add latency. The browser is a child window inside the game and requires windowed mode. The original tutorial and incomplete maps remain excluded from the offline picker.

The supplied game folder stays unchanged. On the staged copy under .online/player the launcher changes the old fallback hostname to 127.0.0.1. No Windows hosts file changes are needed. Server saves live under .online/world/Data. Keep the entire .online folder private, including key.pem, saved credentials, host pins, logs and saves. Share a clean archive only. No test accounts are included.

The source is based on the earlier Last Moon local KITO adaptation. See development/LICENSE and development/LEGAL for the server notices. The local integration check runs with `runtime\python.exe -B development\check-online.py`. It uses a temporary HTTPS directory and binds to loopback only.

## Cross-platform playtest

Two accounts joined one world on a single Linux machine. The Windows build ran under Wine in a separate prefix. The Linux build used its usual Proton launcher and Linux server. The Linux player found the Windows host through a local test directory. In the reverse test the Windows player used Direct Join and verified the Linux host's fingerprint. Chat worked in both directions. The directory showed two players and the Linux player saw the Windows character move. See screenshots/together.png and the paired screenshots for each host. The address 127.0.0.1 in the screenshots is for same-PC testing only.

Native Windows hardware and a connection between two different internet providers remain untested.
