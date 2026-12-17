/*
 * static-api.js - honest /api behaviour for static GitHub Pages hosting.
 *
 * The shipped bundle calls same-origin /api/* endpoints that only exist on a
 * server deployment. On *.github.io there is no server, so those calls used
 * to 404 (and, for the webhook vault, the UI still claimed success and
 * scrubbed the user's credentials). This script is loaded before the bundle
 * and intercepts ONLY same-origin /api/* requests on *.github.io:
 *
 *   - Endpoints that genuinely need a server return an explicit 503
 *     {success:false,...}, which triggers the bundle's existing honest
 *     fallbacks (local heuristics, mempool.space, Firestore, offline state).
 *   - Discord/Telegram alerts are delivered directly from this browser
 *     using the credentials already entered in this browser. Success is
 *     reported only when the provider actually accepts the message.
 *   - Hall-of-Fame headers are verified with real in-browser SHA-256d and
 *     labelled BROWSER-SHA256D-VERIFIED (never "server-side").
 *
 * On any non-github.io host nothing is intercepted, so a real server
 * deployment keeps using its real /api.
 */
(function () {
  "use strict";
  if (!/\.github\.io$/i.test(window.location.hostname)) return;
  var originalFetch = window.fetch.bind(window);
  window.__nerdminerStaticApi = true;

  function json(status, body) {
    return new Response(JSON.stringify(body), {
      status: status,
      headers: { "Content-Type": "application/json" }
    });
  }
  function noServer(what) {
    return json(503, {
      success: false,
      error: what + " needs a server; this is static GitHub Pages hosting, so no server " +
        "performed this action. Nothing was vaulted, stored or verified server-side."
    });
  }
  function parseBody(init) {
    try {
      if (init && typeof init.body === "string") return JSON.parse(init.body);
    } catch (e) { /* fall through */ }
    return {};
  }
  function isMasked(value) {
    return !value || String(value).indexOf("\u2022") !== -1 || String(value).indexOf("VAULTED") !== -1;
  }

  async function notify(body) {
    var provider = body.provider || "";
    var message = String(body.message || "NerdMiner v2 alert").slice(0, 1900);
    if (provider === "discord") {
      var url = String(body.webhookUrl || "");
      if (isMasked(url) || !/^https:\/\/(discord\.com|discordapp\.com)\/api\/webhooks\//.test(url)) {
        return json(400, { success: false, error: "Discord webhook URL is missing or masked in this browser; re-enter it here. It was not vaulted on any server." });
      }
      var dres = await originalFetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content: message })
      });
      if (dres.ok || dres.status === 204) {
        return json(200, { success: true, deliveredVia: "browser-direct-discord" });
      }
      return json(502, { success: false, error: "Discord rejected the webhook delivery (HTTP " + dres.status + ")." });
    }
    if (provider === "telegram") {
      var token = String(body.telegramBotToken || "");
      var chatId = String(body.telegramChatId || "");
      if (isMasked(token) || !chatId) {
        return json(400, { success: false, error: "Telegram bot token/chat ID is missing or masked in this browser; re-enter it here. It was not vaulted on any server." });
      }
      var tres = await originalFetch("https://api.telegram.org/bot" + token + "/sendMessage", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ chat_id: chatId, text: message })
      });
      var tjson = null;
      try { tjson = await tres.json(); } catch (e) { /* ignore */ }
      if (tres.ok && tjson && tjson.ok) {
        return json(200, { success: true, deliveredVia: "browser-direct-telegram" });
      }
      return json(502, { success: false, error: "Telegram rejected the delivery (HTTP " + tres.status + ")" + (tjson && tjson.description ? ": " + tjson.description : "") + "." });
    }
    if (provider === "webpush") {
      return json(503, { success: false, error: "Web Push needs a server on static hosting; no push was sent." });
    }
    return json(400, { success: false, error: "Unknown notification provider; nothing was sent." });
  }

  function hexToBytes(hex) {
    var bytes = new Uint8Array(hex.length / 2);
    for (var i = 0; i < bytes.length; i++) bytes[i] = parseInt(hex.substr(i * 2, 2), 16);
    return bytes;
  }
  function bytesToHex(bytes) {
    return Array.from(bytes).map(function (b) { return b.toString(16).padStart(2, "0"); }).join("");
  }
  async function sha256(bytes) {
    return new Uint8Array(await window.crypto.subtle.digest("SHA-256", bytes));
  }

  async function hallOfFameSubmit(body) {
    var headerHex = String(body.headerHex || "").toLowerCase();
    if (!/^[0-9a-f]{160}$/.test(headerHex)) {
      return json(400, { success: false, error: "A valid 80-byte (160 hex char) block header is required; entry not submitted." });
    }
    if (!window.crypto || !window.crypto.subtle) {
      return json(503, { success: false, error: "WebCrypto is unavailable in this browser, so the header cannot be verified here; entry not submitted." });
    }
    var digest = await sha256(await sha256(hexToBytes(headerHex)));
    var displayHash = bytesToHex(Array.from(digest).reverse());
    var hashInt = BigInt("0x" + displayHash);
    var diff1Target = BigInt("0xffff") * (BigInt(2) ** BigInt(208));
    var verifiedDifficulty = hashInt === BigInt(0)
      ? Number.MAX_SAFE_INTEGER
      : Number((diff1Target * BigInt(1000000000)) / hashInt) / 1000000000;
    var leadingZeroBits = 0;
    for (var i = 0; i < displayHash.length; i++) {
      var nibble = parseInt(displayHash[i], 16);
      if (nibble === 0) { leadingZeroBits += 4; continue; }
      leadingZeroBits += Math.clz32(nibble) - 28;
      break;
    }
    var signature = "BROWSER-SHA256D-VERIFIED-" + displayHash.slice(0, 16);
    var entry = {
      id: "browser-" + Date.now(),
      minerName: String(body.minerName || "Anonymous Miner").slice(0, 64),
      coinbaseTag: String(body.coinbaseTag || "").slice(0, 64),
      hardwareCategory: String(body.hardwareCategory || "Browser").slice(0, 64),
      difficulty: verifiedDifficulty,
      leadingZeroBits: leadingZeroBits,
      nonceHex: String(body.nonceHex || headerHex.slice(-8)),
      hashPreview: displayHash.slice(0, 32),
      headerHex: headerHex,
      powSignature: signature,
      engine: String(body.engine || "").slice(0, 64),
      blockHeight: Number(body.blockHeight) || 0,
      timestamp: Date.now(),
      powVerifiedServer: false,
      verifiedInBrowser: true
    };
    return json(200, {
      success: true,
      entry: entry,
      powVerification: {
        signature: signature,
        computedHashHex: displayHash,
        headerHex: headerHex,
        leadingZeroBits: leadingZeroBits,
        verifiedDifficulty: verifiedDifficulty,
        verifiedInBrowser: true,
        serverSide: false
      }
    });
  }

  window.fetch = function (input, init) {
    var url;
    try {
      url = new URL(typeof input === "string" ? input : input.url, window.location.href);
    } catch (e) {
      return originalFetch(input, init);
    }
    if (url.origin !== window.location.origin || url.pathname.indexOf("/api/") === -1) {
      return originalFetch(input, init);
    }
    var path = url.pathname.slice(url.pathname.indexOf("/api/"));
    var method = String((init && init.method) || (typeof input !== "string" && input.method) || "GET").toUpperCase();
    var body = parseBody(init);
    if (path === "/api/webhook/notify" && method === "POST") return notify(body);
    if (path === "/api/hall-of-fame/submit" && method === "POST") return hallOfFameSubmit(body);
    if (path === "/api/webhook/vault") return Promise.resolve(noServer("Credential vaulting"));
    if (path === "/api/hall-of-fame") return Promise.resolve(noServer("Hall of Fame server list"));
    if (path.indexOf("/api/agent/") === 0) return Promise.resolve(noServer("AI agent optimization"));
    if (path.indexOf("/api/wallet/") === 0) return Promise.resolve(noServer("Wallet/pool server lookup"));
    if (path.indexOf("/api/hardware/") === 0) return Promise.resolve(noServer("Hardware LAN proxy"));
    return Promise.resolve(noServer("This API endpoint"));
  };
})();
