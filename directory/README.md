# Last Moon Online directory

GET /last-moon/v1 returns live opt-in worlds for the in-game server browser. POST accepts heartbeats and removals, using the IPv4 source supplied by the edge. A random per-session token authorizes changes. Only its digest is stored. Each world expires from the list after 65 seconds without a heartbeat. Expired records are purged at the next write. The directory receives no gameplay traffic or account data.

Run node scripts/check.mjs with Node 24 to test the Worker and its migration against an in-memory SQLite database.
