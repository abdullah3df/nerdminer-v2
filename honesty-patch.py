#!/usr/bin/env python3
"""
One-time honesty patch for the shipped minified build (no source in repo).

Kept in the repo for audit/reproducibility: it documents exactly which
strings in assets/index-BV1rm2xC.js were changed and why. It asserts every
critical replacement before writing anything, so a mismatch aborts cleanly
instead of half-patching the bundle. After it has been applied once it will
(correctly) refuse to run again on the patched bundle.

Goals, with no layout/CSS/design change:
  * No share is ever counted accepted without a real pool response.
  * Simulation/offline/local templates are labelled as such in the existing
    status and log state, and are never submitted to a pool.
  * A "block found" requires meeting the job nBits network target, not a
    fixed 1e9 difficulty, and never fires for local templates or simulation.
  * Public Pool is TCP/TLS only; the invented wss://publicpool.io endpoint
    is removed and browsers honestly fall back to labelled simulation.
  * Dead /api calls on static hosting no longer fake success (see
    static-api.js, loaded before the bundle from index.html/404.html).
"""
import hashlib
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent
BUNDLE = ROOT / "assets" / "index-BV1rm2xC.js"

# (label, old, new, mode)  mode: "one" = exactly 1, "any" = at least 1,
# "opt" = replace if present, warn if absent (non-critical wording).
R = []
RX = []  # (label, regex, new, mode)
def add(label, old, new, mode="one"):
    R.append((label, old, new, mode))
def addrx(label, pattern, new, mode="one"):
    RX.append((label, pattern, new, mode))

# --- Pool endpoint honesty -------------------------------------------------
add("connect: drop invented publicpool wss mapping",
    'else this.config.url.includes("publicpool.io")?(this.isBridgeMode=!1,this.tryWebSocket("wss://publicpool.io:21496")):this.tryTcpStratumBridge()',
    'else this.tryTcpStratumBridge()')
add("tryWebSocket: guard stored fake publicpool config",
    'tryWebSocket(o){try{this.log("SYS",`Connecting to WebSocket Stratum at ${o}...`),',
    'tryWebSocket(o){if(String(o).includes("publicpool.io")){this.log("SYS","Public Pool has no browser WebSocket endpoint (its stratum is TCP/TLS at public-pool.io:21496/4333); a browser cannot open raw TCP. Starting labelled simulation - no pool connection, shares not submitted, no payout.");this.startLiveBitcoinStream();return}try{this.log("SYS",`Connecting to WebSocket Stratum at ${o}...`),')
add("preset url: fake wss -> real tcp",
    'wss://publicpool.io:21496', 'stratum+tcp://public-pool.io:21496', "any")
add("preset name: websocket claim removed",
    'PublicPool.io (WebSocket Solo)',
    'Public Pool (TCP solo - simulation in browser without a bridge)', "any")
add("preset name: solo toggle",
    'PublicPool.io (Solo)', 'Public Pool (TCP solo)', "opt")
add("boot template labelled",
    'const o=wl(884200);if(this.lastJob=o,',
    'const o=wl(884200);if(this.lastJob=o,this.log("SYS","[SIMULATION] Local boot template loaded while connecting (zero-address coinbase, not a pool job; shares on it are not submitted and cannot pay out)."),')
for phrase in ["Engaging Live Mainnet stream.", "Engaging Live Mainnet Stream.",
               "Switching to Live Mainnet Stream.", "Switching to Live Mainnet stream.",
               "Falling back to Live Mainnet Stream.", "Switching to Live Mainnet Template mode.",
               "Engaging Live Mainnet Template mode.", "Falling back to Live Mainnet Template mode."]:
    add("fallback wording: " + phrase, phrase,
        "Starting labelled simulation (offline, no pool connection, shares not submitted, no payout).", "opt")
add("bridge: not connected until pool authorizes",
    'm.type==="STRATUM_CONNECTED"?(this.isConnected=!0,this.isSimulated=!1,(p=this.onStatusChange)==null||p.call(this,!0,`Stratum Connected (${o}:${d})`)',
    'm.type==="STRATUM_CONNECTED"?(this.isConnected=!1,this.isSimulated=!1,(p=this.onStatusChange)==null||p.call(this,!1,`Bridge link open to ${o}:${d} - awaiting pool subscribe/authorize...`)')
add("websocket: not connected until pool authorizes",
    'this.ws.onopen=()=>{var c;clearTimeout(d),this.isConnected=!0,this.isSimulated=!1,(c=this.onStatusChange)==null||c.call(this,!0,`Connected to ${this.config.name}`)',
    'this.ws.onopen=()=>{var c;clearTimeout(d),this.isConnected=!1,this.isSimulated=!1,(c=this.onStatusChange)==null||c.call(this,!1,`Socket open to ${this.config.name} - awaiting pool subscribe/authorize...`)')
add("authorize: only now connected, failure labelled",
    'm.result===!0?this.log("SYS",`Worker authorized: ${this.config.btcAddress}.${this.config.workerName}`):this.log("SYS",`Worker authorization response: ${JSON.stringify(m.error||m.result)}`)',
    'm.result===!0?(this.isConnected=!0,this.isSimulated=!1,this.log("SYS",`Worker authorized by pool: ${this.config.btcAddress}.${this.config.workerName} - real pool connection.`),this.onStatusChange&&this.onStatusChange(!0,"Pool connected - worker authorized")):(this.isConnected=!1,this.log("SYS",`Worker authorization failed: ${JSON.stringify(m.error||m.result)}`),this.onStatusChange&&this.onStatusChange(!1,"Pool rejected worker authorization - not connected"))')
add("ping: no invented initial ping", 'this.pingMs=24', 'this.pingMs=0', "opt")
add("ping telemetry: none while simulated/offline",
    'startPingTelemetry(){this.pingInterval&&clearInterval(this.pingInterval);const o=async()=>{var c;const d=performance.now();try{',
    'startPingTelemetry(){this.pingInterval&&clearInterval(this.pingInterval);const o=async()=>{var c;if(this.isSimulated||!this.isConnected){this.pingMs=0;return}const d=performance.now();try{', "opt")

# --- Simulation labelling --------------------------------------------------
add("simulation status: offline, not connected",
    'this.isSimulated=!0,this.isConnected=!0,(d=this.onStatusChange)==null||d.call(this,!0,"Solo Mining (Live Mempool Stream)")',
    'this.isSimulated=!0,this.isConnected=!1,(d=this.onStatusChange)==null||d.call(this,!1,"Simulation - offline, no pool connection (shares not submitted, no payout)")')
add("simulation template log labelled",
    'New Mainnet Block Candidate #${h+1} | Job: ${b} | Prev: ${u.substring(0,12)}... (CleanJobs=True)',
    '[SIMULATION] Local template for block #${h+1} | Job: ${b} | Prev: ${u.substring(0,12)}... (zero-address coinbase, not a pool job, cannot pay out)', "opt")
add("disconnect resets simulation flag",
    'this.isConnected=!1,this.configureMsgId=null',
    'this.isConnected=!1,this.isSimulated=!1,this.configureMsgId=null')
add("spv template log labelled",
    '[0.08ms SPV Pre-Miner] Injected Speculative Empty-Block template for Block #${X} (1.5s head-start!)',
    '[SIMULATION] Speculative local template for height ${X+1} injected. Its coinbase does not pay your wallet and it is not a pool job: shares on it are not submitted and cannot pay out.', "opt")

# --- Shares: never fake acceptance ----------------------------------------
add("submitShare: local templates never submitted",
    'submitShare(o,d,c,u,h="00002000"){if(this.isSimulated||!this.isConnected){',
    'submitShare(o,d,c,u,h="00002000"){if(this.isSimulated||!this.isConnected||/^(spv_|boot_|sig_|live_)/.test(String(o))){')
add("submitShare: local share log honest",
    '[${E}] Nonce: 0x${d.toString(16).padStart(8,"0")}${j} | Diff: ${u.toFixed(4)} | Job: ${o.substring(0,8)}',
    '[LOCAL ONLY] Share found locally | Diff: ${u.toFixed(4)} | Job: ${o.substring(0,8)} - simulation/offline or local template: NOT submitted to any pool, NOT accepted, no payout.')
add("submitShare: no fake pool RECV",
    'this.log("RECV",`{"id": "share", "result": true, "protocol": "${j}", "asicBoost": ${this.asicBoostEnabled}} (Share Accepted)`)',
    'this.log("SYS","[LOCAL ONLY] No pool response exists for this share; it is not counted as accepted.")')
add("submitShare: no fake accepted count",
    '(E=this.onShareResult)==null||E.call(this,!0)', '0')

# --- Block threshold -------------------------------------------------------
add("worker: block only at nBits network target, never local template",
    'const isFullBlock = (p2Out[7] === 0 && p2Out[6] === 0 && p2Out[5] === 0) || diff >= 1000000000;',
    'const nbBits = parseInt((currentJob && currentJob.nBits) || "17034219", 16); const nbExp = nbBits >>> 24; const nbMant = nbBits & 16777215; const networkDiff = nbMant > 0 ? (65535 * Math.pow(2, 8 * (29 - nbExp))) / nbMant : Infinity; const isLocalTemplate = /^(spv_|boot_|sig_)/.test(String((currentJob && currentJob.jobId) || "")); const isFullBlock = !isLocalTemplate && diff >= networkDiff;')
add("app: block counted only on real pool connection",
    'H.onBlockFound=({hashHex:X})=>{var Ce,Ue;if(!st.current)return;',
    'H.onBlockFound=({hashHex:X,jobId:_jid})=>{var Ce,Ue;if(!st.current)return;if(H.isSimulated||!H.isConnected||/^(spv_|boot_|sig_)/.test(String(_jid||""))){He({id:Date.now().toString(),timestamp:Date.now(),direction:"BLOCK",text:"[SIMULATION] Hash met the template target locally - not a pool block, not counted, no payout (no pool connection or local template)."});return}')
addrx("jackpot simulator: no stats increment",
      r'[A-Za-z_$][\w$]*\(([A-Za-z_$][\w$]*)=>\(\{\.\.\.\1,blocksFound:\1\.blocksFound\+1,bestDifficulty:Math\.max\(\1\.bestDifficulty,[0-9eE.+]+\)\}\)\),',
      '')
add("jackpot simulator: log labelled",
    '[JACKPOT] Block found! Hash: ${k.substring(0,24)}... Reward: 3.125 BTC',
    '[SIMULATION PREVIEW] Jackpot modal preview only - not a real block, stats unchanged, no reward. Hash: ${k.substring(0,24)}...', "opt")
addrx("jackpot simulator: no fake webhook",
      r',ls\("block_found",`[^`]*JACKPOT[^`]*`\)', '', "opt")

# --- Relay panel: latency probes, not mining relays ------------------------
add("relay eu name honest", 'name:"Frankfurt Edge (EU)",region:"EU"',
    'name:"Latency probe: mempool.space",region:"Probe"', "opt")
add("relay eu endpoint honest",
    'endpoint:"wss://eu.publicpool.io:21496",pingMs:18,status:"fastest",jitterMs:1.2,successRate:99.9',
    'endpoint:"mempool.space/api/blocks/tip/height",pingMs:0,status:"standby",jitterMs:0,successRate:0', "opt")
add("relay us name honest", 'name:"Virginia Low-RTT Relay (US)",region:"US"',
    'name:"Latency probe: blockstream.info",region:"Probe"', "opt")
add("relay us endpoint honest",
    'endpoint:"wss://us.publicpool.io:21496",pingMs:38,status:"standby",jitterMs:2.1,successRate:99.8',
    'endpoint:"blockstream.info/api/blocks/tip/height",pingMs:0,status:"standby",jitterMs:0,successRate:0', "opt")
add("relay ap name honest", 'name:"Singapore Fast Gateway (AP)",region:"AP"',
    'name:"Latency probe: mempool.space (2)",region:"Probe"', "opt")
add("relay ap endpoint honest",
    'endpoint:"wss://ap.publicpool.io:21496",pingMs:65,status:"standby",jitterMs:3.4,successRate:99.6',
    'endpoint:"mempool.space/api/blocks/tip/height",pingMs:0,status:"standby",jitterMs:0,successRate:0', "opt")
add("relay p2p name honest", 'name:"Decentralized P2P Anycast",region:"LOCAL"',
    'name:"Latency probe: mempool fees",region:"Probe"', "opt")
add("relay p2p endpoint honest",
    'endpoint:"https://mempool.space/api",pingMs:12,status:"active",jitterMs:.8,successRate:100',
    'endpoint:"mempool.space/api/v1/fees/recommended",pingMs:0,status:"standby",jitterMs:0,successRate:0', "opt")
add("relay jitter not fabricated",
    'jitterMs:Math.max(1,Math.round(Math.abs(k-o.pingMs)*.3))', 'jitterMs:0', "opt")
add("relay auto-selected log honest",
    'Relay auto-selected: ${o.name} (Ping: ${o.pingMs}ms, Jitter: ${o.jitterMs}ms, Success: ${o.successRate}%)',
    'Fastest latency probe: ${o.name} (Ping: ${o.pingMs}ms) - probe only, no mining relay connection', "opt")
add("relay manual log honest",
    'Manual relay selected: ${o.name} (${o.endpoint}) | Latency: ${o.pingMs}ms',
    'Latency probe selected: ${o.name} (${o.endpoint}) | Latency: ${o.pingMs}ms - probe only, does not route mining traffic', "opt")
add("relay auto-routing wording honest", 'Predictive Auto-Routing',
    'Latency-probe ordering (does not route mining traffic)', "opt")

addrx("relay eu name honest rx", r'name:"[^"]*Frankfurt[^"]*"', 'name:"Latency probe: mempool.space"', "opt")
addrx("relay jitter honest rx", r'jitterMs:Math\.max\(1,Math\.round\(Math\.abs\([^)]*\)\*\.3\)\)', 'jitterMs:0', "opt")
addrx("relay auto log honest rx", r'Relay auto-selected:[^`]*', 'Fastest latency probe - probe only, no mining relay connection', "opt")
addrx("relay manual log honest rx", r'Manual relay selected:[^`]*', 'Latency probe selected - probe only, does not route mining traffic', "opt")
# --- /api honesty in bundle messages ---------------------------------------
add("vault: verify success before masking credentials",
    'h.provider!=="webpush"&&(await fetch("/api/webhook/vault",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({vaultId:"default",provider:h.provider,webhookUrl:h.webhookUrl,telegramBotToken:h.telegramBotToken,telegramChatId:h.telegramChatId})}),g(!0));',
    'if(h.provider!=="webpush"){const _vr=await fetch("/api/webhook/vault",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({vaultId:"default",provider:h.provider,webhookUrl:h.webhookUrl,telegramBotToken:h.telegramBotToken,telegramChatId:h.telegramChatId})});let _vj=null;try{_vj=await _vr.json()}catch{}if(!_vr.ok||!_vj||!_vj.success){c(h),S({ok:!1,text:o==="ar"?"No server vault on this static hosting - credentials are kept only in this browser, NOT vaulted on a server and not scrubbed.":"No server vault on this static hosting - credentials are kept only in this browser, NOT vaulted on a server and not scrubbed."});return}g(!0)}')
add("notify success wording honest",
    'Test alert delivered via Server Vault!',
    'Test alert delivered (directly from this browser on static hosting; via server vault where a server exists)!', "opt")
add("hall of fame success wording honest",
    'Server-side 80-Byte SHA-256d PoW verified (${(Me==null?void 0:Me.signature)||"VERIFIED"}) and permanently anchored to Firestore!',
    '80-Byte SHA-256d PoW verified (${(Me==null?void 0:Me.signature)||"VERIFIED"}; in-browser on static hosting, server-side where a server exists) and saved to Firestore if signed in!', "opt")
add("hall of fame failure no longer silent",
    'setTimeout(()=>M(null),7e3)}}}catch{}finally{E(!1)}},Ne=',
    'setTimeout(()=>M(null),7e3)}else M(u==="ar"?"Entry not submitted: PoW verification failed.":"Entry not submitted: PoW verification failed.")}else M(u==="ar"?"Entry not submitted: no verification service is available on this hosting.":"Entry not submitted: no verification service is available on this hosting.")}catch{M(u==="ar"?"Entry not submitted: verification service unreachable.":"Entry not submitted: verification service unreachable.")}finally{E(!1)}},Ne=', "opt")

README_SECTION = '''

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
- **Still needs owner/designer decisions:** relabelling or removing the
  remaining presentational claims (quantum/yield multipliers, Stratum V2
  badges, share-certificate proof hash, relay panel heading), resetting
  historical local Valid Shares/Blocks counters that may include simulated
  shares, confirming `abdullah3df.github.io` in Firebase Auth authorized
  domains for Google sign-in, and choosing a WSS pool or bridge host for a
  provable live pool connection. A source rebuild is strongly recommended
  instead of further bundle patching.
'''

def main():
    bundle = BUNDLE.read_text(encoding="utf-8")
    errors = []
    for label, old, new, mode in R:
        count = bundle.count(old)
        print(f"{label}: {count} match(es) [{mode}]")
        if mode == "one" and count != 1:
            errors.append(label)
        elif mode == "any" and count < 1:
            errors.append(label)
        elif mode == "opt" and count == 0:
            print("  WARNING: optional wording not found, skipped")
        if count:
            bundle = bundle.replace(old, new)
    for label, pattern, new, mode in RX:
        bundle, count = re.subn(pattern, new, bundle)
        print(f"{label}: {count} match(es) [{mode}]")
        if mode == "one" and count != 1:
            errors.append(label)
        elif mode == "opt" and count == 0:
            print("  WARNING: optional wording not found, skipped")
    if errors:
        print("ABORT, nothing written. Failed:", errors)
        return 1
    pages = {}
    for name in ("index.html", "404.html"):
        path = ROOT / name
        if not path.exists():
            continue
        html = path.read_text(encoding="utf-8")
        if "static-api.js" not in html:
            anchor = '<script type="module" crossorigin src="/nerdminer-v2/assets/index-BV1rm2xC.js"></script>'
            if html.count(anchor) != 1:
                print("ABORT, bundle script tag not found exactly once in", name)
                return 1
            html = html.replace(anchor, '<script src="/nerdminer-v2/static-api.js"></script>' + chr(10) + "    " + anchor)
        pages[name] = html
    sw_path = ROOT / "sw.js"
    sw = sw_path.read_text(encoding="utf-8") if sw_path.exists() else ""
    if sw:
        def md5(text):
            return hashlib.md5(text.encode("utf-8")).hexdigest()
        if "index.html" in pages:
            sw = re.sub(r'(\{url:"index\.html",revision:")[^"]+(")',
                        r"\g<1>" + md5(pages["index.html"]) + r"\g<2>", sw, count=1)
        sw = sw.replace('{url:"assets/index-BV1rm2xC.js",revision:null}',
                        '{url:"assets/index-BV1rm2xC.js",revision:"' + md5(bundle) + '"}')
        static_api = ROOT / "static-api.js"
        if static_api.exists() and "static-api.js" not in sw:
            entry = '{url:"static-api.js",revision:"' + md5(static_api.read_text(encoding="utf-8")) + '"},'
            sw = sw.replace('e.precacheAndRoute([', 'e.precacheAndRoute([' + entry, 1)
    readme_path = ROOT / "README.md"
    readme = readme_path.read_text(encoding="utf-8") if readme_path.exists() else ""
    if readme and "Honesty / pool-connection status" not in readme:
        readme = readme.rstrip() + README_SECTION
    BUNDLE.write_text(bundle, encoding="utf-8")
    for name, html in pages.items():
        (ROOT / name).write_text(html, encoding="utf-8")
    if sw:
        sw_path.write_text(sw, encoding="utf-8")
    if readme:
        readme_path.write_text(readme, encoding="utf-8")
    print("Patched OK. Bundle bytes:", len(bundle.encode('utf-8')))
    return 0

if __name__ == "__main__":
    sys.exit(main())
