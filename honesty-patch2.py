#!/usr/bin/env python3
"""Honesty patch 2 -- approved preview (Abdullah approved the mining preview).

Applies audited string replacements to the minified bundle
assets/index-BV1rm2xC.js. NOTHING is written unless EVERY assertion
passes (plain replaces assert an exact count; regex replaces assert an
exact substitution count; JSX deletions assert their anchor and a
matching close paren). Run from the repo root:

    python3 honesty-patch2.py
    node --check assets/index-BV1rm2xC.js

Scope (from the approved preview):
  * SIMULATION bar when no pool is connected
  * CPU temperature N/A instead of the invented 36 C
  * Remove Quantum / yield claims, SV2 claims, Stratum Zero-Latency
    <1ms claims, and the share certificate (Gw panel + HoF "Proof"
    wording); rename Relay to Latency probes
  * FAQ / odds explainer no longer promises a 3.125 BTC prize
Functions, general design and languages are preserved.
"""
import re
import sys

BUNDLE = "assets/index-BV1rm2xC.js"


def fail(msg):
    print("ABORT:", msg)
    sys.exit(1)


def match_paren(s, open_idx):
    """s[open_idx] == '('. Return the index just past the matching ')'.
    String-aware: single/double quotes, template literals with ${...}
    nesting, and // and /* */ comments."""
    stack = []
    i = open_idx
    n = len(s)
    while i < n:
        ch = s[i]
        top = stack[-1] if stack else None
        if top == "str1":
            if ch == "\\":
                i += 2
                continue
            if ch == "'":
                stack.pop()
            i += 1
            continue
        if top == "str2":
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                stack.pop()
            i += 1
            continue
        if top == "tpl":
            if ch == "\\":
                i += 2
                continue
            if ch == "`":
                stack.pop()
                i += 1
                continue
            if ch == "$" and i + 1 < n and s[i + 1] == "{":
                stack.append("tpl${")
                i += 2
                continue
            i += 1
            continue
        if ch == "'":
            stack.append("str1")
        elif ch == '"':
            stack.append("str2")
        elif ch == "`":
            stack.append("tpl")
        elif ch == "/" and i + 1 < n and s[i + 1] == "/":
            j = s.find("\n", i)
            i = n if j == -1 else j
            continue
        elif ch == "/" and i + 1 < n and s[i + 1] == "*":
            j = s.find("*/", i + 2)
            i = n if j == -1 else j + 2
            continue
        elif ch in "([{":
            stack.append(ch)
        elif ch in ")]}":
            if not stack:
                fail("match_paren: unbalanced close")
            stack.pop()
            if ch == ")" and not stack:
                return i + 1
        i += 1
    fail("match_paren: no matching close paren")


class Patcher:
    def __init__(self, text):
        self.s = text
        self.n = 0

    def rep(self, old, new, count=1, label=None):
        c = self.s.count(old)
        if c != count:
            fail(f"{label or old[:70]!r}: expected {count}, found {c}")
        self.s = self.s.replace(old, new)
        self.n += 1

    def rep_re(self, pattern, repl, count=1, label=None):
        new_s, n = re.subn(pattern, repl, self.s, count=0)
        if n != count:
            fail(f"{label or pattern[:70]!r}: expected {count}, got {n}")
        self.s = new_s
        self.n += 1

    def ve(self, key, values):
        """Replace one Ve i18n key in all 5 languages (en, ar, es, de, fr).
        values: dict lang -> (old, new); the Arabic old value is found by
        its script range, so only the new Arabic text is needed."""
        for lang in ("en", "es", "de", "fr"):
            old, new = values[lang]
            self.rep(f'{key}:"{old}"', f'{key}:"{new}"', 1, f"{key}.{lang}")
        new_ar = values["ar"][1]
        pat = re.compile(key + r':"[^"]*[\u0600-\u06FF][^"]*"')
        found = pat.findall(self.s)
        if len(found) != 1:
            fail(f"{key}.ar: expected 1 Arabic value, found {len(found)}")
        print(f"  {key}.ar old: {found[0]}")
        self.s = pat.sub(f'{key}:"{new_ar}"', self.s, count=1)
        self.n += 1

    def _delete_call(self, idx, anchor, label, include_condition=False):
        paren = self.s.find("(", idx)
        end = match_paren(self.s, paren)
        start = idx
        if include_condition:
            j = idx - 1
            while j >= 0 and self.s[j] in " \t":
                j -= 1
            if not (j >= 1 and self.s[j - 1:j + 1] == "&&"):
                fail(f"{label}: expected && before call")
            j -= 2
            while j >= 0 and self.s[j] in " \t":
                j -= 1
            while j >= 0 and (self.s[j].isalnum() or self.s[j] in "_$"):
                j -= 1
            start = j + 1
        deleted = self.s[start:end]
        if anchor not in deleted:
            fail(f"{label}: anchor not inside deleted span")
        if len(deleted) > 4000:
            fail(f"{label}: deleted span too long ({len(deleted)})")
        after = end
        while after < len(self.s) and self.s[after] in " \t":
            after += 1
        if after < len(self.s) and self.s[after] == ",":
            end = after + 1
        else:
            before = start - 1
            while before >= 0 and self.s[before] in " \t":
                before -= 1
            if before >= 0 and self.s[before] == ",":
                start = before
            else:
                fail(f"{label}: no adjacent comma")
        self.s = self.s[:start] + self.s[end:]
        self.n += 1
        print(f"  deleted {label}: {len(deleted)} chars")

    def delete_jsx(self, call_prefix, anchor, label, include_condition=False):
        if self.s.count(call_prefix) != 1:
            fail(f"{label}: call prefix count != 1")
        self._delete_call(self.s.find(call_prefix), anchor, label, include_condition)

    def delete_jsx_by_anchor(self, anchor, call_text, label, include_condition=False):
        if self.s.count(anchor) != 1:
            fail(f"{label}: anchor count != 1")
        aidx = self.s.find(anchor)
        idx = self.s.rfind(call_text, 0, aidx)
        if idx == -1:
            fail(f"{label}: call not found before anchor")
        if "a.jsxs(" in self.s[idx + len(call_text):aidx]:
            fail(f"{label}: another a.jsxs( between call and anchor")
        self._delete_call(idx, anchor, label, include_condition)


def tern(p, en, ar, en_new, label):
    """Replace one lang ternary VAR==="ar"?"<ar>":"<en>" by its English text."""
    pat = (r'([A-Za-z_$][A-Za-z0-9_$]*)==="ar"\?"[^"]*":"'
           + re.escape(en) + r'"')
    p.rep_re(pat,
             lambda m: m.group(1) + '==="ar"?"' + ar + '":"' + en_new + '"',
             1, label)


def main():
    with open(BUNDLE, encoding="utf-8") as f:
        orig = f.read()
    p = Patcher(orig)

    # ---- SIMULATION bar (insert after the V4 auth banner call in W4) ----
    v4 = ('a.jsx(V4,{lang:m,authError:Ft,authSuccessMessage:ts,authLoading:xa,'
          'onRetry:Dl,onRedirectSignIn:Ze,onDismissError:()=>Bt(null),'
          'onDismissSuccess:()=>pa(null)})')
    bar = ('!de&&a.jsx("div",{className:"w-full max-w-7xl mx-auto mb-4 rounded-2xl '
           'border border-amber-500/40 bg-amber-500/15 px-4 py-2.5 text-center '
           'text-xs sm:text-sm font-bold font-tajawal text-amber-300",role:"status",'
           'children:m==="ar"?"محاكاة — دون اتصال بالمجمع · لا إرسال للحصص · لا دفع":'
           '"SIMULATION — Offline, no pool connection · Shares not submitted · No payout"})')
    p.rep(v4, v4 + "," + bar, 1, "SIMULATION bar")

    # ---- Temperature: N/A instead of the invented 36 C ----
    p.rep("temperatureC:36", "temperatureC:null", 1, "initial temp")
    p.rep("temperatureC:on", "temperatureC:null", 1, "interval temp")
    p.rep('children:[i.temperatureC,"°C"]', 'children:"N/A"', 4, "temp displays i")
    p.rep('children:[d.temperatureC,"°C"]', 'children:"N/A"', 1, "temp display d")
    p.rep('["Fan: ",Math.min(100,Math.max(35,i.temperatureC+15)),"% (",3200+i.temperatureC*25," RPM)"]',
          '"Fan: N/A"', 1, "fan line")
    p.rep('==="ar"?"حرارة تقديرية (محاكاة برمجية)":"Estimated Temp (Software Model)"',
          '==="ar"?"حرارة المعالج غير متاحة في المتصفح":"Core temperature is not available in the browser"',
          2, "temp title")
    p.rep('children:g?`${y.temperatureC}°C`:"OFF"', 'children:g?"N/A":"OFF"', 1, "core map temp")
    p.rep("Yn=Ms?Math.max(34,Math.round(on+$l+($n>90?3:-2))):32", "Yn=null", 1, "per-core temp Yn")
    p.rep("Oe=Ke?Math.round(i.temperatureC+(_e%3-1)):28", "Oe=null", 1, "per-core temp Oe")

    # ---- Quantum / yield claims ----
    p.rep('q="Quantum Node"', 'q="Ultra Node"', 1, "tier Quantum Node")
    p.rep("`/Quantum-φ-${Math.floor(Math.random()*99999)}/`",
          "`/NonceJump-${Math.floor(Math.random()*99999)}/`", 1, "coinbase tag")
    tern(p, "Quantum-Heuristic Nonce Attractor & BIP-320 AsicBoost Engine",
         "محرّك Nonce و AsicBoost", "Nonce Attractor & BIP-320 AsicBoost Engine", "Vw title")
    tern(p, "Weyl Golden-Ratio Dispersion + 4-Way BIP-320 AsicBoost + 0ms Speculative Empty-Block Pre-Miner + Geiger Sonar",
         "قفزات Weyl φ + دعم BIP-320 + قالب كتلة فارغة استباقية + سونار Geiger",
         "Weyl φ nonce steps + BIP-320 AsicBoost + speculative empty-block template + Geiger sonar", "Vw subtitle")
    p.rep('children:[Ne,"x EFFECTIVE YIELD"]', 'children:"Local heuristic"', 1, "yield badge")
    p.rep('M==="ar"?"محرك التقارب الكمومي":"Quantum Attractor"',
          'M==="ar"?"محرّك Nonce":"Nonce Attractor"', 1, "Me quantum label")
    p.rep('M==="ar"?"قفز Weyl φ + AsicBoost":"Weyl φ + 4X AsicBoost"',
          'M==="ar"?"قفزات Weyl φ + AsicBoost":"Weyl φ steps + AsicBoost"', 1, "Me quantum sublabel")
    p.rep('badge:"10x YIELD"', 'badge:"Local"', 1, "Me quantum badge")
    tern(p, "⚡ Execute Quantum Vector Jump", "⚡ تنفيذ قفزة Nonce", "⚡ Execute Nonce Jump", "quantum jump button")
    tern(p, "Inject 0.08ms Speculative Empty-Block Template", "حقن قالب كتلة فارغة استباقية",
         "Inject Speculative Empty-Block Template", "SPV title")
    tern(p, "SPV Empty Block Injected!", "حقن قالب كتلة فارغة SPV", "Inject SPV Empty Block", "SPV label")
    p.rep('children:"Closest Quantum Candidate:"', 'children:"Closest Candidate:"', 1, "radar label")
    p.rep_re(r'\(u==="ar"\?"[^"]*":"Quantum Solo Miner"\)',
             '(u==="ar"?"معدّن منفرد":"Solo Miner")', 1, "HoF alias")

    # ---- SV2 claims (browser client is Stratum v1 JSON-RPC) ----
    p.rep('this.protocolVersion="v2"', 'this.protocolVersion="v1"', 1, "protocol default")
    p.rep('this.protocolVersion==="v2"?"SV2-HEADER-CHANNEL":"STRATUM-V1"', '"STRATUM-V1"', 2, "SV2 channel label")
    p.rep('this.protocolVersion==="v2"?"NerdMiner_Pro/2.5.0-SV2-AsicBoost":"NerdMiner_Web/2.1.0"',
          '"NerdMiner_Web/2.1.0"', 1, "user agent")
    p.rep('stratumProtocol:"v2"', 'stratumProtocol:"v1"', 1, "stats protocol")
    p.rep('rs?"🔒 WAKE-LOCK · SV2":"⚡ SAB · SV2"', 'rs?"🔒 WAKE-LOCK":"⚡ SAB"', 1, "wake-lock badge")
    p.rep('⚡ Protocol switched to Stratum ${o.toUpperCase()} (${o==="v2"?"Binary Header-Only Channel · -72% Frame Overhead":"JSON-RPC Legacy"})',
          'Protocol mode set to Stratum ${o.toUpperCase()} (JSON-RPC framing; no Stratum v2 binary channel in this browser client)',
          1, "protocol switch log")
    p.rep('c==="ar"?"3. التعدين الاستباقي + Stratum V2":"3. 0ms Empty-Block + Stratum V2"',
          'c==="ar"?"3. التعدين الاستباقي + Stratum":"3. Empty-Block + Stratum"', 1, "Learn card title")
    p.rep('be?"SV2 Header-Only (0.08ms)":"SV2 Binary Ready (<0.1ms)"', '"Stratum JSON-RPC"', 1, "Learn channel")
    p.rep("Eliminates wasted stale hashing rounds via SharedArrayBuffer atomic abort (<0.001ms) and Stratum V2 header-only framing.",
          "Reduces wasted stale hashing rounds via SharedArrayBuffer atomic abort and Stratum framing.", 1, "Learn body EN")
    p.rep("يلغي الحصص التالفة (Stale Shares) عبر الإلغاء الذري في SharedArrayBuffer خلال 0.001ms فور صدور كتلة جديدة على الشبكة.",
          "يقلل الحصص التالفة (Stale Shares) عبر الإلغاء الذري في SharedArrayBuffer فور صدور كتلة جديدة على الشبكة.", 1, "Learn body AR")
    p.rep_re(r'"[^"]*":"Lock-Free Zero-Latency Job Switching"', '"استراتيجية التبديل (Atomic Clean Jobs)":"Lock-Free Job Switching"', 1, "Learn zero-latency title")
    p.rep('"< 0.5 ms Latency"', '"Job Switch"', 1, "Learn latency badge")
    p.rep('b?"تخطي القديم":"Zero-Lag"', 'b?"تبديل المهمة":"Job Switch"', 1, "Learn zero-lag tab")
    p.rep('"< 1 ms Route"', '"Fast Route"', 1, "relay route badge")
    p.rep("Zero-Latency Job Switch in ", "Job Switch in ", 1, "job switch log")
    p.rep(" in <1ms.", ".", 1, "job switch <1ms log")
    p.rep("<1ms SWITCH", "Job Switch", 1, "matrix <1ms badge")
    p.rep('"< 1ms Switch"', "i.cleanJobsCount", 1, "stat card value")
    p.ve("zeroLatencySync", {
        "en": ("Stratum Zero-Latency", "Clean Job Switches"),
        "ar": (None, "تبديلات مهام نظيفة"),
        "es": ("Sincronización Cero Latencia", "Cambios de trabajo limpios"),
        "de": ("Stratum Null-Latenz", "Saubere Jobwechsel"),
        "fr": ("Stratum Zéro Latence", "Changements de tâche propres"),
    })
    p.rep('"Zero-Lag Job Dispatch:"', '"Job Dispatch:"', 1, "Zero-Lag dispatch label")
    p.rep('"Zero-Lag CleanJob Dispatch"', '"CleanJob Dispatch"', 1, "Zero-Lag CleanJob")
    p.rep(" (Zero-Lag):", ":", 1, "Zero-Lag label suffix")
    p.rep("Predictive Auto-Route: Fast-path switched from ", "Latency probe: switched from ", 1, "relay switch log")
    p.rep("Global Multi-Relay Latency Matrix", "Global Latency Probe Matrix", 1, "relay matrix heading")
    p.rep("Manual Relay Mode Selected.", "Manual Latency Probe Mode Selected.", 1, "manual relay mode")
    p.rep('"Multi-Relay"', '"Latency Probes"', 1, "multi-relay label")
    p.rep("Relay Strategy:", "Probe Strategy:", 1, "relay strategy label")
    p.rep("Stratum Relay Rerouting Alert", "Stratum Latency Probe Rerouting Alert", 1, "relay rerouting alert")
    p.rep("Stratum Multi-Relay switched to ", "Latency probe switched to ", 1, "multi-relay switch log")

    # ---- Share certificate (Gw panel) ----
    p.rep('M==="ar"?"شهادة الصعوبة و Nonce":"Share Proof & Nonce Map"',
          'M==="ar"?"خريطة تغطية Nonce":"Nonce Coverage Map"', 1, "Me cert label")
    p.rep('M==="ar"?"بطاقة PNG وتوثيق Google":"PNG Card & 32-Bit Map"',
          'M==="ar"?"خريطة 32-بت":"32-Bit Map"', 1, "Me cert sublabel")
    p.rep('badge:"PNG Proof"', 'badge:"32-Bit"', 1, "Me cert badge")
    tern(p, "4. Cryptographic Share Proof PNG Generator & 32-Bit Nonce Coverage Map",
         "خريطة تغطية Nonce 32-بت", "32-Bit Nonce Coverage Map", "Gw heading")
    p.rep_re(r'"[^"]*":"Download a verifiable high-resolution PNG proof card or anchor your best share to your Google Cloud profile"', '"خريطة تغطية Nonce المحلية حسب أعلى صعوبة — عرض محلي فقط وليست إثباتاً لأي حصة.":"Live 32-bit nonce coverage by best difficulty — local display only, not proof of any share."', 1, "Gw subtitle")
    # delete the certificate button row, then the cloud-anchor success message
    p.delete_jsx('a.jsxs("div",{className:"flex flex-wrap items-center gap-2",children:[u&&a.jsxs("button",{type:"button",onClick:k',
                 "Save Proof to Cloud", "Gw cert button row")
    p.delete_jsx_by_anchor("Cryptographic share certificate anchored", 'a.jsxs("div"',
                           "Gw cert success message", include_condition=True)
    p.rep('"₿ NERDMINER PRO // CRYPTOGRAPHIC SHARE CERTIFICATE"',
          '"₿ NERDMINER PRO // NONCE COVERAGE MAP"', 1, "canvas title")
    p.rep("`nerdminer-share-certificate-${Date.now()}.png`",
          "`nerdminer-nonce-map-${Date.now()}.png`", 1, "canvas filename")
    p.rep("Sign in with Google to sync mining telemetry & share certificates",
          "Sign in with Google to sync mining telemetry", 1, "Google sign-in title")
    # Hall of Fame: drop "Proof" wording (its card renders stored entry data)
    tern(p, "Persistent Firestore PoW Hall of Fame + Shareable PNG Proof Cards",
         "لوحة الشرف الدائمة على Firestore", "Persistent Firestore PoW Hall of Fame", "HoF subtitle")
    p.rep("permanent Firestore persistence & PNG Proof Cards",
          "permanent Firestore persistence & shareable PNG cards", 1, "HoF description")
    p.rep("Generate Shareable PNG Proof Card", "Generate Shareable PNG Card", 1, "HoF PNG button title")

    # ---- Relay -> Latency probes ----
    p.rep('M==="ar"?"رادار شبكة الميمبول والمرحلات العالمية":"Mempool Radar & Global Stratum Relays"',
          'M==="ar"?"رادار شبكة الميمبول ومسابير زمن الاستجابة":"Mempool Radar & Latency Probes"', 1, "relay panel title")
    p.rep('M==="ar"?"توجيه ذكي لأقرب خادم ستراتم واقتناص الكتل ذات الرسوم الفائقة":"Zero-latency Stratum routing & fee-threshold block sniper"',
          'M==="ar"?"قياس زمن الاستجابة لأقرب الخوادم واقتناص الكتل ذات الرسوم الفائقة":"Latency probes to nearby servers & fee-threshold block sniper"', 1, "relay panel subtitle")
    p.ve("multiRelayTitle", {
        "en": ("Predictive Stratum Multi-Relay Network", "Latency Probe Network"),
        "ar": (None, "شبكة مسابير زمن الاستجابة"),
        "es": ("Red Multi-Relay Predictiva Stratum", "Red de sondas de latencia"),
        "de": ("Prädiktives Stratum Multi-Relay-Netzwerk", "Latenzsonden-Netzwerk"),
        "fr": ("Réseau Multi-Relais Prédictif Stratum", "Réseau de sondes de latence"),
    })
    p.ve("multiRelaySubtitle", {
        "en": ("Ultra-low latency fiber routing & zero-lag block dispatch across global relays",
               "Latency probes to nearby servers & block dispatch across global servers"),
        "ar": (None, "قياس زمن الاستجابة للخوادم القريبة وتوزيع الكتل عبر الخوادم العالمية"),
        "es": ("Enrutamiento por fibra de ultra baja latencia y despacho de bloques sin retardo",
               "Sondas de latencia a servidores cercanos y distribución de bloques"),
        "de": ("Ultra-niedrige Glasfaserlatenz und verzögerungsfreie Jobverteilung",
               "Latenzsonden zu nahen Servern und Blockverteilung über globale Server"),
        "fr": ("Routage fibre ultra-faible latence et distribution instantanée des tâches",
               "Sondes de latence vers les serveurs proches et distribution des blocs"),
    })
    p.ve("autoRouting", {
        "en": ("Predictive Fast-Path Auto-Routing", "Latency Probe Auto-Routing"),
        "ar": (None, "التوجيه التلقائي لمسابير زمن الاستجابة"),
        "es": ("Auto-Enrutamiento Rápido Predictivo", "Auto-enrutamiento por sondas de latencia"),
        "de": ("Automatisches Prädiktives Routing (Fastest RTT)", "Automatisches Latenzsonden-Routing"),
        "fr": ("Routage Intelligent Prédictif (Fastest RTT)", "Routage automatique par sondes de latence"),
    })
    p.ve("fastestRelay", {
        "en": ("Fastest Route", "Fastest Probe"),
        "ar": (None, "أسرع مسبار"),
        "es": ("Ruta Más Rápida", "Sonda Más Rápida"),
        "de": ("Schnellste Route", "Schnellste Sonde"),
        "fr": ("Chemin le Plus Rapide", "Sonde la Plus Rapide"),
    })
    p.ve("activeRelay", {
        "en": ("Active Relay", "Active Probe"),
        "ar": (None, "المسبار النشط"),
        "es": ("Relay Activo", "Sonda Activa"),
        "de": ("Aktives Relay", "Aktive Sonde"),
        "fr": ("Relais Actif", "Sonde Active"),
    })
    p.ve("standbyRelay", {
        "en": ("Standby Ready", "Standby Probe"),
        "ar": (None, "مسبار احتياطي"),
        "es": ("Respaldo Listo", "Sonda en Espera"),
        "de": ("Bereitschafts-Relay", "Bereitschafts-Sonde"),
        "fr": ("Relais en Veille", "Sonde en Veille"),
    })

    # ---- FAQ / 3.125 BTC: no promised prize ----
    p.rep("you win the entire block reward (", "a solo miner who finds a block receives the full block reward (", 1, "T4 EN promise")
    p.rep(") directly to your payout address.", ") at their payout address — finding a block at browser hashrate is extremely unlikely.", 1, "T4 EN payout")
    p.rep("فستحصل على مكافأة الكتلة بالكامل (", "فسيحصل المعدّن المنفرد الذي يجد كتلة على مكافأة الكتلة بالكامل (", 1, "T4 AR promise")
    p.rep(") مباشرة في محفظتك.", ") في محفظته — لكن العثور على كتلة بهذه القوة الحاسوبية غير مرجّح للغاية.", 1, "T4 AR payout")
    p.rep("Upon finding a block, the Coinbase transaction pays the full 3.125 BTC + tx fees directly to this target address without intermediaries.",
          "If a block is ever found, the Coinbase transaction would pay the block reward (currently 3.125 BTC + tx fees) directly to this target address without intermediaries. Finding a block is not guaranteed.", 1, "admin EN")
    p.rep("عند حل كتلة صالحة بنجاح، يقوم بروتوكول التعدين المنفرد ببناء معاملة Coinbase التي ترسل 3.125 BTC كاملة ورسوم المعاملات إلى هذا العنوان المحدد دون أي وساطة.",
          "إذا تم حل كتلة صالحة، يبني بروتوكول التعدين المنفرد معاملة Coinbase ترسل مكافأة الكتلة (حالياً 3.125 BTC ورسوم المعاملات) إلى هذا العنوان المحدد دون أي وساطة. حلّ كتلة ليس مضموناً.", 1, "admin AR")
    p.rep("🎯 Switched to [Solo Mining] mode - competing for the entire 3.125+ BTC block lottery.",
          "🎯 Switched to [Solo Mining] mode - solo lottery for the block reward (currently 3.125 BTC + fees).", 1, "mode switch log")

    # ---- post-checks: removed claims must be gone from user-facing strings ----
    print("post-checks (remaining counts):")
    for term, expect in [
        ("SV2", 0), ("Zero-Latency", 0), ("Zero-Lag", 0), ("zero-lag", 0),
        ("PNG Proof", 0), ("10x YIELD", 0), ("EFFECTIVE YIELD", 0),
        ("Quantum Attractor", 0), ("Quantum Node", 0), ("Quantum-Heuristic", 0),
        ("Save Proof to Cloud", 0), ("Download Proof Card (PNG)", 0),
        ("Cryptographic share certificate anchored", 0),
        ("< 1ms", 0), ("<1ms", 0), ("< 0.5 ms", 0),
        ("you win the entire block reward", 0),
        ("Upon finding a block, the Coinbase", 0),
    ]:
        c = p.s.count(term)
        print(f"  {term!r}: {c} (expect {expect})")
        if c != expect:
            fail(f"post-check failed for {term!r}: {c} != {expect}")
    # "Quantum" survives only in the internal prop name onTriggerQuantumJump
    print("  'Quantum' total:", p.s.count("Quantum"), "(expect 2: internal onTriggerQuantumJump only)")
    if p.s.count("Quantum") != 2:
        fail("unexpected Quantum count")
    if p.s == orig:
        fail("no changes made")
    with open(BUNDLE, "w", encoding="utf-8") as f:
        f.write(p.s)
    print(f"OK: {p.n} replacements/deletions applied to {BUNDLE}")


if __name__ == "__main__":
    main()
