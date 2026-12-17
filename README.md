# nerdminer-v2
NerdMiner v2 | Solo Bitcoin Miner — moved from Netlify to GitHub Pages

## Honesty / pool-connection status (static GitHub Pages build)

This repository ships a minified build without application source, so the
fixes below were applied as audited string patches to the bundle
(see `honesty-patch.py`) plus `static-api.js`. No layout, CSS, design or
language was changed; only status/log/message text inside existing UI state.

- **Shares:** a share is counted accepted/rejected only from a real pool
  `mining.submit` response. Simulation, offline and local-template
  (boot/SPV) shares are logged `[LOCAL ONLY]`, are not submitted, and never
  increment Valid Shares.
- **Simulation:** when no pool is reachable the miner runs a clearly
  labelled simulation (`Simulation - offline, no pool connection`) on a
  zero-address coinbase template. It cannot pay out.
- **Pools from a browser:** browsers cannot open raw TCP/TLS stratum.
  Public Pool (`public-pool.io:21496` TCP, `:4333` TLS) therefore cannot be
  reached directly from this static page; the former invented
  `wss://publicpool.io:21496` endpoint was removed. A real pool connection
  needs either a pool that offers a genuine `wss://` stratum endpoint
  (enter it as a custom pool) or a server-side WebSocket-to-TCP bridge
  (`/ws/stratum`) on a non-static deployment. Until one exists, live pool
  share acceptance cannot be proven from GitHub Pages.
- **Block found:** requires meeting the job `nBits` network target
  (difficulty ~1e14), not the former fixed `1e9` threshold, and never
  counts for simulation/local templates. The jackpot simulator no longer
  increments Blocks Found / Best Difficulty or sends webhooks.
- **`/api` on static hosting:** `static-api.js` intercepts same-origin
  `/api/*` only on `*.github.io`. It honestly returns 503 for endpoints
  that need a server (agent, wallet, hardware, vault, hall-of-fame list),
  triggering the existing local/mempool/Firestore fallbacks; delivers
  Discord/Telegram alerts directly from the browser using the credentials
  already entered there; and verifies Hall-of-Fame headers with real
  in-browser SHA-256d. Credentials are never masked as "vaulted" unless a
  server actually confirms vaulting.
- **Still needs owner/designer decisions:** resetting
  historical local Valid Shares/Blocks counters that may include simulated
  shares, confirming `abdullah3df.github.io` in Firebase Auth authorized
  domains for Google sign-in, and choosing a WSS pool or bridge host for a
  provable live pool connection. A source rebuild is strongly recommended
  instead of further bundle patching.

### Phase 2 - approved mining preview (2026-12-17)

The approved mining preview was implemented (honesty-patch2.py, 108 audited bundle replacements): a SIMULATION bar when no pool is connected (no pool, no share submission, no payout); CPU temperature N/A instead of the invented 36 C; Quantum/yield, SV2, and Stratum Zero-Latency <1ms claims removed; the share certificate removed; Relay renamed Latency probes; the odds explainer no longer promises a 3.125 BTC prize. Functions, design, and languages preserved.

Limits of the minified-build patch: the certificate functions remain as unreachable dead code; the Hall of Fame card still shows a stored verification label; the SIMULATION bar is in the main view only, not mini mode.

Follow-up (live verification, 2026-12-17): the Stratum V2 Binary chip now reads Stratum JSON-RPC, and the Pre-Mine Empty Block button no longer claims (0ms) in English or Arabic.
