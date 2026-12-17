#!/usr/bin/env python3
"""
One-time honesty patch for the shipped minified build (no source in repo).

Kept in the repo for audit/reproducibility: it documents exactly which
strings in assets/index-BV1rm2xC.js were changed and why. It asserts every
critical replacement before writing anything, so a mismatch aborts cleanly
instead of half-patching the bundle. After it has been applied once it will
( correctly ) refuse to run again on the patched bundle.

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
def add(label, old, new, mode="one"):
    R.append((label, old, new, mode))

# --- Pool endpoint honesty -------------------------------------------------
add("connect: drop invented publicpool wss mapping",
    'else this.config.url.includes("publicpool.io")?(this.isBridgeMode=!1,this.tryWebSocket("wss://publicpool.io:21496")):this.tryTcpStratumBridge()',
    'else this.tryTcpStratumBridge()')
add("tryWebSocket: guard stored fake publicpool config",
    'tryWebSocket(o){try{this.isBridgeMode=!1,',
    'tryWebSocket(o){if(String(o).includes("publicpool.io")){this.log("SYS","Public Pool has no browser WebSocket endpoint (its stratum is TCP/TLS at public-pool.io:21496/4333); a browser cannot open raw TCP. Starting labelled simulation - no pool connection, shares not submitted, no payout.");this.startLiveBitcoinStream();return}try{this.isBridgeMode=!1,')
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
               "Switching to Live Mainnet Stream.", "Switching to Live Mainnet stream."]:
    add("bridge fallback wording: " + phrase, phrase,
        "Starting labelled simulation (offline, no pool connection, shares not submitted, no payout).", "opt")
add("bridge: not connected until pool authorizes",
    'this.isConnected=!0,(C=this.onStatusChange)==null||C.call(this,!0,"Stratum Connected via Bridge")',
    'this.isConnected=!1,(C=this.onStatusChange)==null||C.call(this,!1,"Bridge link open - awaiting pool subscribe/authorize...")', "opt")
add("websocket: not connected until pool authorizes",
    'this.ws.onopen=()=>{var d;this.isConnected=!0,this.isSimulated=!1,(d=this.onStatusChange)==null||d.call(this,!0,`Connected to ${o}`)',
    'this.ws.onopen=()=>{var d;this.isConnected=!1,this.isSimulated=!1,(d=this.onStatusChange)==null||d.call(this,!1,`Socket open to ${o} - awaiting pool subscribe/authorize...`)')
add("authorize: only now connected",
    'o.id===this.authorizeMsgId&&o.result===!0&&this.log("SYS","\u26a1 Stratum Worker authorized successfully!")',
    'o.id===this.authorizeMsgId&&o.result===!0&&(this.isConnected=!0,this.isSimulated=!1,this.log("SYS","Stratum worker authorized by pool - real pool connection."),this.onStatusChange&&this.onStatusChange(!0,"Pool connected - worker authorized"))')
add("authorize error: status not connected",
    'o.error&&o.id!==void 0&&!this.shareMsgIds.has(o.id)&&this.log("SYS",`Stratum error: ${JSON.stringify(o.error)}`)',
    'o.error&&o.id!==void 0&&!this.shareMsgIds.has(o.id)&&(this.log("SYS",`Stratum error: ${JSON.stringify(o.error)}`),o.id===this.authorizeMsgId&&(this.isConnected=!1,this.onStatusChange&&this.onStatusChange(!1,"Pool rejected worker authorization - not connected")))')
add("ping: only real ping replies count",
    'this.lastPingSentTime>0&&(this.pingMs=Math.max(1,Math.round(performance.now()-this.lastPingSentTime)),this.lastPingSentTime=0)',
    'o.id!==void 0&&this.pingMsgIds.has(o.id)&&this.lastPingSentTime>0&&(this.pingMsgIds.delete(o.id),this.pingMs=Math.max(1,Math.round(performance.now()-this.lastPingSentTime)),this.lastPingSentTime=0)', "opt")
add("ping: no invented initial ping", 'this.pingMs=24', 'this.pingMs=0', "opt")
add("ping telemetry: none while simulated/offline",
    'startPingTelemetry(){this.pingInterval&&clearInterval(this.pingInterval);const o=async()=>{var c;const d=performance.now();try{',
    'startPingTelemetry(){this.pingInterval&&clearInterval(this.pingInterval);const o=async()=>{var c;if(this.isSimulated||!this.isConnected){this.pingMs=0;return}const d=performance.now();try{', "opt")

# --- Simulation labelling --------------------------------------------------
add("simulation status: offline, not connected",
    'this.isSimulated=!0,this.isConnected=!0,(d=this.onStatusChange)==null||d.call(this,!0,"Solo Mining (Live Mempool Stream)")',
    'this.isSimulated=!0,this.isConnected=!1,(d=this.onStatusChange)==null||d.call(this,!1,"Simulation - offline, no pool connection (shares not submitted, no payout)")')
add("simulation template log labelled",
    'this.log("JOB",`New Mainnet Block Candidate #${h.toLocaleString()} | PrevHash: ${u.substring(0,16)}... | Target nBits: ${x}`)',
    'this.log("JOB",`[SIMULATION] Local template for block #${h.toLocaleString()} (zero-address coinbase, not a pool job, cannot pay out) | PrevHash: ${u.substring(0,16)}... | nBits: ${x}`)', "opt")
add("disconnect resets simulation flag",
    'this.isConnected=!1,this.configureMsgId=null',
    'this.isConnected=!1,this.isSimulated=!1,this.configureMsgId=null')
add("spv template log labelled",
    '[SPV] Speculative empty block template injected for height ${X+1} (target 3.125 BTC)! Mining instantly while pool syncs.',
    '[SIMULATION] Speculative local template for height ${X+1} injected. Its coinbase does not pay your wallet and it is not a pool job: shares on it are not submitted and cannot pay out.', "opt")
add("coinbase signature template log labelled",
    '[COINBASE] Successfully injected signature "${ue}" into coinbase scriptSig! Template rebuilt.',
    '[LOCAL TEMPLATE] Signature "${ue}" inserted into a local template (not a pool job; shares on it are not submitted).', "opt")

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
    'const isFullBlock = diff >= 1000000000 || (p2Out[7] === 0 && p2Out[6] === 0 && p2Out[5] === 0);',
    'const nbBits = parseInt((currentJob && currentJob.nBits) || "17034219", 16); const nbExp = nbBits >>> 24; const nbMant = nbBits & 16777215; const networkDiff = nbMant > 0 ? (65535 * Math.pow(2, 8 * (29 - nbExp))) / nbMant : Infinity; const isLocalTemplate = /^(spv_|boot_|sig_)/.test(String((currentJob && currentJob.jobId) || "")); const isFullBlock = !isLocalTemplate && diff >= networkDiff;')
add("app: block counted only on real pool connection",
    'H.onBlockFound=({hashHex:X})=>{var Ce,Ue;if(!st.current)return;',
    'H.onBlockFound=({hashHex:X,jobId:_jid})=>{var Ce,Ue;if(!st.current)return;if(H.isSimulated||!H.isConnected||/^(spv_|boot_|sig_)/.test(String(_jid||""))){He({id:Date.now().toString(),timestamp:Date.now(),direction:"BLOCK",text:"[SIMULATION] Hash met the template target locally - not a pool block, not counted, no payout (no pool connection or local template)."});return}')
add("jackpot simulator: no stats increment",
    'k(Et=>({...Et,blocksFound:Et.blocksFound+1,bestDifficulty:Math.max(Et.bestDifficulty,10845e10)})),', '')
add("jackpot simulator: log labelled",
    '[JACKPOT] Block found! Hash: ${X.substring(0,32)}... Reward: 3.125 BTC',
    '[SIMULATION PREVIEW] Jackpot modal preview only - not a real block, stats unchanged, no reward. Hash: ${X.substring(0,32)}...', "opt")
add("jackpot simulator: no fake webhook",
    ',ls("block_found",`\U0001f389 JACKPOT! NerdMiner v2 found a Bitcoin block! Hash: ${X} Reward: 3.125 BTC`)', '', "opt")

# --- Relay panel: latency probes, not mining relays ------------------------
add("relay eu honest",
    '{id:"eu-fra",name:"Frankfurt Ultra-Relay (EU)",region:"EU-Central",endpoint:"eu-fra.relay.nerdminer.io",pingMs:14,jitterMs:2,successRate:99.9,status:"active"}',
    '{id:"eu-fra",name:"Latency probe: mempool.space",region:"Probe",endpoint:"mempool.space/api/blocks/tip/height",pingMs:0,jitterMs:0,successRate:0,status:"standby"}', "opt")
add("relay us honest",
    '{id:"us-nyc",name:"New York Backbone (US)",region:"US-East",endpoint:"us-nyc.relay.nerdminer.io",pingMs:38,jitterMs:4,successRate:99.8,status:"standby"}',
    '{id:"us-nyc",name:"Latency probe: blockstream.info",region:"Probe",endpoint:"blockstream.info/api/blocks/tip/height",pingMs:0,jitterMs:0,successRate:0,status:"standby"}', "opt")
add("relay ap honest",
    '{id:"ap-sin",name:"Singapore Node (APAC)",region:"AP-Southeast",endpoint:"ap-sin.relay.nerdminer.io",pingMs:142,jitterMs:9,successRate:99.5,status:"standby"}',
    '{id:"ap-sin",name:"Latency probe: mempool.space (2)",region:"Probe",endpoint:"mempool.space/api/blocks/tip/height",pingMs:0,jitterMs:0,successRate:0,status:"standby"}', "opt")
add("relay p2p honest",
    '{id:"p2p-mesh",name:"Decentralized P2P Mesh",region:"Global Mesh",endpoint:"p2p-mesh.nerdminer.io",pingMs:22,jitterMs:3,successRate:99.9,status:"standby"}',
    '{id:"p2p-mesh",name:"Latency probe: mempool fees",region:"Probe",endpoint:"mempool.space/api/v1/fees/recommended",pingMs:0,jitterMs:0,successRate:0,status:"standby"}', "opt")
add("relay jitter not fabricated",
    'jitterMs:Math.max(1,Math.round(Math.abs(u-o.pingMs)*.3))', 'jitterMs:0', "opt")
add("relay auto-routing log honest",
    'Predictive Auto-Routing enabled. Monitoring relay latency jitter...',
    'Latency-probe ordering enabled. Probes measure public API latency only; they do not route mining traffic or connect to a relay.', "opt")
add("relay auto-selected log honest",
    'Relay auto-selected: ${o.name} (${o.region})',
    'Fastest latency probe: ${o.name} (${o.region}) - probe only, no mining relay connection', "opt")

# --- /api honesty in bundle messages ---------------------------------------
add("vault: verify success before masking credentials",
    'h.provider!=="webpush"&&(await fetch("/api/webhook/vault",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({vaultId:"default",provider:h.provider,webhookUrl:h.webhookUrl,telegramBotToken:h.telegramBotToken,telegramChatId:h.telegramChatId})}),g(!0));',
    'if(h.provider!=="webpush"){const _vr=await fetch("/api/webhook/vault",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({vaultId:"default",provider:h.provider,webhookUrl:h.webhookUrl,telegramBotToken:h.telegramBotToken,telegramChatId:h.telegramChatId})});let _vj=null;try{_vj=await _vr.json()}catch{}if(!_vr.ok||!_vj||!_vj.success){c(h),S({ok:!1,text:o==="ar"?"\u0644\u0627 \u062a\u0648\u062c\u062f \u062e\u0632\u0646\u0629 \u062e\u0627\u062f\u0645 \u0639\u0644\u0649 \u0647\u0630\u0647 \u0627\u0644\u0627\u0633\u062a\u0636\u0627\u0641\u0629 \u0627\u0644\u062b\u0627\u0628\u062a\u0629 - \u062a\u0628\u0642\u0649 \u0628\u064a\u0627\u0646\u0627\u062a \u0627\u0644\u0627\u0639\u062a\u0645\u0627\u062f \u0641\u064a \u0647\u0630\u0627 \u0627\u0644\u0645\u062a\u0635\u0641\u062d \u0641\u0642\u0637\u060c \u0648\u0644\u0645 \u062a\u064f\u062d\u0641\u0638 \u0639\u0644\u0649 \u062e\u0627\u062f\u0645 \u0648\u0644\u0645 \u062a\u064f\u0645\u0633\u062d.":"No server vault on this static hosting - credentials are kept only in this browser, NOT vaulted on a server and not scrubbed."});return}g(!0)}')
add("notify success wording honest",
    'Test alert delivered via Server Vault!',
    'Test alert delivered (directly from this browser on static hosting; via server vault where a server exists)!', "opt")
add("hall of fame success wording honest",
    'Server-side 80-Byte SHA-256d PoW verified (${(Me==null?void 0:Me.signature)||"VERIFIED"}) and permanently anchored to Firestore!',
    '80-Byte SHA-256d PoW verified (${(Me==null?void 0:Me.signature)||"VERIFIED"}; in-browser on static hosting, server-side where a server exists) and saved to Firestore if signed in!', "opt")
add("hall of fame failure no longer silent",
    'setTimeout(()=>M(null),7e3)}}}catch{}finally{E(!1)}},Ne=',
    'setTimeout(()=>M(null),7e3)}else M(u==="ar"?"\u0644\u0645 \u064a\u062a\u0645 \u0625\u0631\u0633\u0627\u0644 \u0627\u0644\u0625\u062f\u062e\u0627\u0644: \u0641\u0634\u0644 \u0627\u0644\u062a\u062d\u0642\u0642 \u0645\u0646 \u0625\u062b\u0628\u0627\u062a \u0627\u0644\u0639\u0645\u0644.":"Entry not submitted: PoW verification failed.")}else M(u==="ar"?"\u0644\u0645 \u064a\u062a\u0645 \u0625\u0631\u0633\u0627\u0644 \u0627\u0644\u0625\u062f\u062e\u0627\u0644: \u0644\u0627 \u062a\u0648\u062c\u062f \u062e\u062f\u0645\u0629 \u062a\u062d\u0642\u0642 \u0645\u062a\u0627\u062d\u0629 \u0639\u0644\u0649 \u0647\u0630\u0647 \u0627\u0644\u0627\u0633\u062a\u0636\u0627\u0641\u0629.":"Entry not submitted: no verification service is available on this hosting.")}catch{M(u==="ar"?"\u0644\u0645 \u064a\u062a\u0645 \u0625\u0631\u0633\u0627\u0644 \u0627\u0644\u0625\u062f\u062e\u0627\u0644: \u062a\u0639\u0630\u0631 \u0627\u0644\u0627\u062a\u0635\u0627\u0644 \u0628\u062e\u062f\u0645\u0629 \u0627\u0644\u062a\u062d\u0642\u0642.":"Entry not submitted: verification service unreachable.")}finally{E(!1)}},Ne=', "opt")

README_SECTION = '''

## Honesty / pool-connection status (static GitHub Pages build)

This repository ships a minified build without application source, so the
fixes below were applied as audited string patches to the bundle
(see `honesty-patch.py`) plus `static-api.js`. No layout, CSS, design or
language was changed; only status/log/message text inside existing UI state.

- **Shares:** a share is counted accepted/rejected only from a real pool
  `mining.submit` response. Simulation, offline and local-template
  (boot/SPV/signature) shares are logged `[LOCAL ONLY]`, are not submitted,
  and never increment Valid Shares.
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
    if errors:
        print("ABORT, nothing written. Failed:", errors)
        return 1
    # index.html + 404.html: load static-api.js before the bundle.
    pages = {}
    for name in ("index.html", "404.html"):
        path = ROOT / name
        if not path.exists():
            continue
        html = path.read_text(encoding="utf-8")
        if "static-api.js" not in html:
            anchor = '<script type="module" crossorigin src="./assets/index-BV1rm2xC.js"></script>'
            if html.count(anchor) != 1:
                print("ABORT, bundle script tag not found exactly once in", name)
                return 1
            html = html.replace(anchor, '<script src="./static-api.js"></script>' + chr(10) + "    " + anchor)
        pages[name] = html
    # Service worker precache revisions so returning users get the fix.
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
