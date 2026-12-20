/*
 * Precibot chat widget: one chat screen for every app (MES, MAKE ERP, ...).
 * Served by the AI service at /api/v1/ai/widget/widget.js, so a UI change ships once and every app gets it.
 *
 *   <script src="https://<ai-service>/api/v1/ai/widget/widget.js"></script>
 *   const bot = PreciAssistant.mount({
 *     serviceUrl: "https://<ai-service>",        // host only
 *     getToken: async (forceRefresh) => "<token>", // each app supplies its own sign-in token
 *     userId: "<id>",                              // string or () => string
 *     prompts: [{ label, prompt }],                // starter chips (array or () => array)
 *     features: { upload: true, estimateToggle: false, math: true },
 *     texts: { ... },                              // optional wording overrides, see TEXTS
 *     storageKey: "precibot_pos",
 *     notify: (message, kind) => {},               // optional toast hook
 *   });
 *   bot.open({ prompt }) / bot.close() / bot.setEnabled(bool) / bot.setDocked(bool) / bot.setPrompts([...]) / bot.destroy()
 */
(function () {
  "use strict";
  if (window.PreciAssistant && window.PreciAssistant.version) return;

  var VERSION = "1.0.0";
  var ICONS = {"bot":"<path d=\"M12 8V4H8\"/><rect width=\"16\" height=\"12\" x=\"4\" y=\"8\" rx=\"2\"/><path d=\"M2 14h2\"/><path d=\"M20 14h2\"/><path d=\"M15 13v2\"/><path d=\"M9 13v2\"/>","sparkles":"<path d=\"M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z\"/><path d=\"M20 2v4\"/><path d=\"M22 4h-4\"/><circle cx=\"4\" cy=\"20\" r=\"2\"/>","x":"<path d=\"M18 6 6 18\"/><path d=\"m6 6 12 12\"/>","maximize2":"<path d=\"M15 3h6v6\"/><path d=\"m21 3-7 7\"/><path d=\"m3 21 7-7\"/><path d=\"M9 21H3v-6\"/>","minimize2":"<path d=\"m14 10 7-7\"/><path d=\"M20 10h-6V4\"/><path d=\"m3 21 7-7\"/><path d=\"M4 14h6v6\"/>","plus":"<path d=\"M5 12h14\"/><path d=\"M12 5v14\"/>","message":"<path d=\"M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z\"/>","paperclip":"<path d=\"m16 6-8.414 8.586a2 2 0 0 0 2.829 2.829l8.414-8.586a4 4 0 1 0-5.657-5.657l-8.379 8.551a6 6 0 1 0 8.485 8.485l8.379-8.551\"/>","send":"<path d=\"M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z\"/><path d=\"m21.854 2.147-10.94 10.939\"/>","trash":"<path d=\"M10 11v6\"/><path d=\"M14 11v6\"/><path d=\"M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6\"/><path d=\"M3 6h18\"/><path d=\"M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2\"/>","edit":"<path d=\"M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z\"/>","check":"<path d=\"M20 6 9 17l-5-5\"/>","file":"<path d=\"M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z\"/><path d=\"M14 2v5a1 1 0 0 0 1 1h5\"/><path d=\"M10 9H8\"/><path d=\"M16 13H8\"/><path d=\"M16 17H8\"/>","refresh":"<path d=\"M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8\"/><path d=\"M21 3v5h-5\"/><path d=\"M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16\"/><path d=\"M8 16H3v5\"/>","cpu":"<path d=\"M12 20v2\"/><path d=\"M12 2v2\"/><path d=\"M17 20v2\"/><path d=\"M17 2v2\"/><path d=\"M2 12h2\"/><path d=\"M2 17h2\"/><path d=\"M2 7h2\"/><path d=\"M20 12h2\"/><path d=\"M20 17h2\"/><path d=\"M20 7h2\"/><path d=\"M7 20v2\"/><path d=\"M7 2v2\"/><rect x=\"4\" y=\"4\" width=\"16\" height=\"16\" rx=\"2\"/><rect x=\"8\" y=\"8\" width=\"8\" height=\"8\" rx=\"1\"/>","copy":"<rect width=\"14\" height=\"14\" x=\"8\" y=\"8\" rx=\"2\" ry=\"2\"/><path d=\"M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2\"/>","square":"<rect width=\"18\" height=\"18\" x=\"3\" y=\"3\" rx=\"2\"/>","sheet":"<path d=\"M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z\"/><path d=\"M14 2v5a1 1 0 0 0 1 1h5\"/><path d=\"M8 13h2\"/><path d=\"M14 13h2\"/><path d=\"M8 17h2\"/><path d=\"M14 17h2\"/>"};
  var SCRIPT = document.currentScript;
  var BASE = SCRIPT && SCRIPT.src ? SCRIPT.src.replace(/[^\/]*(\?.*)?$/, "") : "";
  var TEXTS = {
    name: "Precibot",
    status: "AI Active",
    emptyTitle: "Manufacturing AI Intelligence",
    emptyDesc: "Ask technical quoting questions, analyze CNC machining cycle times, or check blueprint tolerances.",
    placeholder: "Ask AI or drag 3D CAD/PDF drawing...",
    uploading: "Uploading file...",
    hint: "Click Send to submit · STEP, PDF, .nc/.gcode",
    dropText: "Drop 3D CAD (.step/.stp), .nc/.gcode, PDF, or image files here",
    attachTitle: "Attach 2D Blueprint (.pdf), 3D CAD (.step), or CNC (.nc/.gcode)",
    launcherTitle: "Open AI Manufacturing Assistant",
    dockedLauncherTitle: "Open AI Copilot for this thread",
    dockTab: "Ask AI Copilot",
    estimateTitle: "Force Bedrock AI engineering costing instead of rigid CAD/ERP formulas",
    fetchError: "⚠️ I couldn't get an answer just now. Please check your connection and try again.",
  };

  /* ───────── helpers ───────── */
  function h(tag, attrs, kids) {
    var el = document.createElement(tag);
    if (attrs) for (var k in attrs) {
      var v = attrs[k];
      if (v === false || v == null) continue;
      if (k === "class") el.className = v;
      else if (k === "text") el.textContent = v;
      else if (k === "html") el.innerHTML = v;
      else if (k === "style" && typeof v === "object") Object.assign(el.style, v);
      else if (k.slice(0, 2) === "on" && typeof v === "function") el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v === true ? "" : v);
    }
    (kids || []).forEach(function (c) { if (c != null) el.appendChild(typeof c === "string" ? document.createTextNode(c) : c); });
    return el;
  }
  function icon(name, size, color) {
    var s = size || 16;
    return h("span", {
      class: "pai-ico",
      style: { display: "inline-flex", lineHeight: 0 },
      html: '<svg xmlns="http://www.w3.org/2000/svg" width="' + s + '" height="' + s + '" viewBox="0 0 24 24" fill="none" stroke="' + (color || "currentColor") +
        '" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + (ICONS[name] || "") + "</svg>",
    });
  }
  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      var s = document.createElement("script");
      s.src = src; s.async = true; s.onload = resolve; s.onerror = function () { reject(new Error("Could not load " + src)); };
      document.head.appendChild(s);
    });
  }
  function loadCss(href) {
    if (document.querySelector('link[data-pai="' + href + '"]')) return;
    var l = document.createElement("link");
    l.rel = "stylesheet"; l.href = href; l.setAttribute("data-pai", href);
    document.head.appendChild(l);
  }

  var libsPromise = null;
  function ensureLibs() {
    if (libsPromise) return libsPromise;
    loadCss(BASE + "widget.css");
    loadCss(BASE + "vendor/katex.min.css");
    var core = Promise.all([
      window.marked ? 0 : loadScript(BASE + "vendor/marked.umd.js"),
      window.DOMPurify ? 0 : loadScript(BASE + "vendor/purify.min.js"),
    ]);
    var math = window.katex ? Promise.resolve() : loadScript(BASE + "vendor/katex.min.js").catch(function () { return null; });
    libsPromise = Promise.all([core, math]).then(function () {
      if (window.DOMPurify && !window.DOMPurify.__paiHook) {
        window.DOMPurify.__paiHook = true;
        window.DOMPurify.addHook("afterSanitizeAttributes", function (node) {
          if (node.tagName === "A" && node.getAttribute("href")) { node.setAttribute("target", "_blank"); node.setAttribute("rel", "noopener noreferrer"); }
        });
      }
    });
    return libsPromise;
  }

  /* ───────── text rendering (markdown, KaTeX math, GD&T frames, CSV export) ───────── */
  function normalizePseudoMath(rawText) {
    if (!rawText) return "";
    var s = rawText
      .replace(/\\(?:approx|sim)\b/g, "≈")
      .replace(/\\times\b/g, "×")
      .replace(/\$([^$\n]*(?:minutes?|\bmin\b|sec(?:onds?)?|\bhours?\b|\bparts?\b|\bpcs\b|\bunits?\b|\bmm\b|\bcm\b|\bin\b|\binches\b|\bgrams?\b|\bg\b|\bkg\b|\bper\b)[^$\n]*)\$/gi, function (m, inner) {
        return inner.replace(/\\text\{\s*([^}]+)\s*\}/g, "$1").replace(/\btext\{\s*([^}]+)\s*\}/g, "$1")
          .replace(/\\(?:approx|sim)\b/g, "≈").replace(/\\times\b/g, "×").trim();
      })
      .replace(/\$\s*≈\s*([^$]+)\$/g, "≈ $1")
      .replace(/\$\s*\\approx\s*([^$]+)\$/g, "≈ $1")
      .replace(/\$?([\d.]+)\s*(?:\\?text\{|\btext\{)\s*([a-zA-Z%µ]+|\w+)\s*\}\$?([,.\s)]|$)/g, "$1 $2$3")
      .replace(/\$([\d.]+\s*(?:mm|cm|m|in|inch|inches|g|grams|kg|minutes|min|sec|seconds|hrs|hours|%))\$/gi, "$1")
      .replace(/\\text\{\s*([^}]+)\s*\}/g, "$1")
      .replace(/\$\s*$/g, "")
      .replace(/(\d+(?:\.\d+)?)\s*(mm|cm|m|in|g|grams|kg|minutes|minute|min|sec|seconds|hours|hrs|pcs)\b/gi, "$1 $2")
      .trim();
    while (/times/i.test(s)) {
      var next = s.replace(/(\d+(?:\.\d+)?(?:\s*[a-zA-Z]+)?)\s+times\s+(\d+(?:\.\d+)?)/gi, "$1 × $2");
      if (next === s) break;
      s = next;
    }
    return s;
  }
  function escapeHtml(t) { return String(t).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }

  function renderFormatted(text, mathOn) {
    if (!text) return "";
    if (!window.marked || !window.DOMPurify) return '<div class="pai-rendered-plain">' + escapeHtml(text) + "</div>";
    try {
      var math = [];
      var p = normalizePseudoMath(text);
      var useMath = mathOn !== false && window.katex;
      var tex = function (formula, display) {
        var clean = formula.trim().replace(/\\?\$/g, "\\$");
        return window.katex.renderToString(clean, { displayMode: display, throwOnError: false, strict: false });
      };
      if (useMath) {
        p = p.replace(/\$\$([\s\S]+?)\$\$/g, function (m, f) {
          var id = math.length;
          try { math.push('<div class="pai-math-block">' + tex(f, true) + "</div>"); }
          catch (e) { math.push('<div class="pai-math-block"><code>' + escapeHtml(f) + "</code></div>"); }
          return "%%%MATH_BLOCK_" + id + "%%%";
        });
        var cur = [];
        p = p.replace(/([$₹€£])(?=\d[\d,]*(?:\.\d+)?(?:\s*(?:\/|\b(?:hr|hour|part|pcs|unit|lb|kg|min))\b)?)/g, function (m, sym) {
          cur.push(sym); return "%%%CURRENCY_" + (cur.length - 1) + "%%%";
        });
        p = p.replace(/(^|[^\\])\$([^\s$](?:[^$\n]*?[^\s$])?)\$/g, function (m, prefix, f) {
          if (/^\s*\d+(?:[.,]\d+)?\s*$/.test(f)) return prefix + "$" + f;
          var id = math.length;
          try { math.push(tex(f, false)); } catch (e) { math.push("$" + escapeHtml(f) + "$"); }
          return prefix + "%%%MATH_BLOCK_" + id + "%%%";
        });
        p = p.replace(/%%%CURRENCY_(\d+)%%%/g, function (m, id) { return cur[parseInt(id, 10)] || "$"; });
      }
      p = p.replace(/`?(\[\s*[⏥⌖⌯⏤⏢⌭⌒⌓∠⟂⫽⌰○]\s*\|[^\]]+\])`?/g, '<span class="pai-gdt-frame">$1</span>');
      var html = window.marked.parse(p, { gfm: true, breaks: true });
      html = html.replace(/%%%MATH_BLOCK_(\d+)%%%/g, function (m, id) { return math[Number(id)] || ""; });
      var safe = window.DOMPurify.sanitize(html, {
        USE_PROFILES: { html: true, mathMl: true, svg: true },
        ADD_ATTR: ["target", "rel", "class", "style", "aria-hidden", "xmlns", "encoding"],
      });
      return '<div class="pai-rendered-markdown">' + safe + "</div>";
    } catch (e) {
      return '<div class="pai-rendered-plain">' + escapeHtml(text) + "</div>";
    }
  }

  function inlineText(tokens, fallback) {
    if (!Array.isArray(tokens) || !tokens.length) return fallback || "";
    return tokens.map(function (t) { return Array.isArray(t.tokens) ? inlineText(t.tokens, t.text || t.raw || "") : (t.text != null ? t.text : t.raw || ""); }).join("");
  }
  function tablesAsCsv(md) {
    if (!md || md.indexOf("|") < 0 || !window.marked) return "";
    try {
      var tabs = window.marked.lexer(md, { gfm: true }).filter(function (t) { return t.type === "table"; });
      if (!tabs.length) return "";
      var cell = function (v) { var s = String(v == null ? "" : v).replace(/\r?\n+/g, " ").trim(); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
      var row = function (cells) { return cells.map(function (c) { return cell(inlineText(c.tokens, c.text)); }).join(","); };
      return tabs.map(function (t) { return [row(t.header)].concat(t.rows.map(row)).join("\n"); }).join("\n\n");
    } catch (e) { return ""; }
  }

  /* ───────── the widget ───────── */
  function mount(options) {
    var o = options || {};
    var T = Object.assign({}, TEXTS, o.texts || {});
    var F = Object.assign({ upload: true, estimateToggle: false, math: true, drag: true }, o.features || {});
    var base = String(o.serviceUrl || "").replace(/\/+$/, "");
    var storageKey = o.storageKey || "precibot_pos";
    var S = {
      enabled: o.enabled !== false, open: false, expanded: false, sidebar: false, docked: false, loadedConvs: false,
      convs: [], activeId: null, messages: [], input: "", streaming: false, streamText: "", status: "",
      pending: [], uploading: false, dragOver: false, estimate: false, editingId: null, editTitle: "", copied: null,
      pos: null, abort: null, libsReady: false, prompts: null,
    };
    var root = h("div", { class: "pai-assistant-root" });
    var win = null, scroller = null, streamBody = null, inputEl = null, toastEl = null;
    document.body.appendChild(root);

    function userId() { return typeof o.userId === "function" ? o.userId() : o.userId || "me"; }
    function notify(msg, kind) {
      if (typeof o.notify === "function") { try { o.notify(msg, kind || "error"); return; } catch (e) { /* fall back to inline */ } }
      if (!win) return;
      if (toastEl) toastEl.remove();
      toastEl = h("div", { class: "pai-toast " + (kind || "error"), text: msg });
      win.appendChild(toastEl);
      setTimeout(function () { if (toastEl) { toastEl.remove(); toastEl = null; } }, 4500);
    }

    async function api(path, init, retried) {
      var tok = typeof o.getToken === "function" ? await o.getToken(Boolean(retried)) : "";
      var headers = Object.assign({}, (init && init.headers) || {});
      if (tok) headers.Authorization = "Bearer " + tok;
      var res = await fetch(base + path, Object.assign({}, init || {}, { headers: headers }));
      if (res.status === 401 && !retried && typeof o.getToken === "function") return api(path, init, true);
      return res;
    }
    async function failText(res, fallback) {
      var j = await res.json().catch(function () { return {}; });
      return (j && j.detail) || fallback + " (" + res.status + ")";
    }

    /* position */
    function chatW() { return S.expanded ? 720 : 450; }
    function defaultPos() { return { x: Math.max(16, window.innerWidth - 480), y: Math.max(16, window.innerHeight - 660) }; }
    function loadPos() {
      try { var s = localStorage.getItem(storageKey); if (s) { var p = JSON.parse(s); if (p && isFinite(p.x) && isFinite(p.y)) return p; } } catch (e) { /* ignore */ }
      return defaultPos();
    }
    function applyPos() {
      var st = root.style;
      if (S.open) { st.left = S.pos.x + "px"; st.top = S.pos.y + "px"; st.right = ""; st.bottom = ""; }
      else { st.left = ""; st.top = ""; st.right = S.docked ? "556px" : "28px"; st.bottom = "26px"; }
    }
    function fitToViewport() {
      if (!S.open) return;
      var vw = window.innerWidth, vh = window.innerHeight;
      var w = Math.min(S.expanded ? 760 : 440, vw - 32), hgt = Math.min(S.expanded ? 780 : 620, vh - 32);
      var narrow = vw <= w + 120;
      S.pos = {
        x: narrow ? Math.max(16, Math.round((vw - w) / 2)) : Math.max(16, Math.min(S.pos.x, vw - w - 16)),
        y: Math.max(16, Math.min(S.pos.y, vh - hgt - 16)),
      };
      applyPos();
    }
    function dockedPos() { return { x: Math.max(16, window.innerWidth - 540 - chatW() - 16), y: Math.max(16, window.innerHeight - 660) }; }
    window.addEventListener("resize", fitToViewport);

    /* conversations */
    async function loadConversations() {
      try {
        var res = await api("/api/v1/ai/conversations?user_id=" + encodeURIComponent(userId()));
        if (!res.ok) throw new Error("Failed to load conversations");
        S.convs = await res.json();
        S.loadedConvs = true;
        if (S.convs.length && !S.activeId) { S.activeId = S.convs[0].id; await loadHistory(); }
        renderSidebar(); renderMessages();
      } catch (e) { console.warn("AI Service not reachable:", e.message); }
    }
    async function loadHistory() {
      if (!S.activeId) return;
      var id = S.activeId;
      try {
        var res = await api("/api/v1/ai/conversations/" + id);
        if (!res.ok || id !== S.activeId) return;
        var d = await res.json();
        S.messages = d.messages || [];
        renderMessages(true);
      } catch (e) { console.warn("Failed fetching conversation messages:", e); }
    }
    async function newChat() {
      try {
        var res = await api("/api/v1/ai/conversations", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title: "New Conversation" }) });
        if (!res.ok) throw new Error(await failText(res, "Server returned status"));
        var c = await res.json();
        S.convs = [c].concat(S.convs.filter(function (x) { return x.id !== c.id; }));
        S.activeId = c.id; S.messages = []; S.input = ""; S.pending = []; S.sidebar = false;
        buildWindow();
      } catch (e) { notify("Failed to start new conversation: " + e.message); }
    }
    async function deleteConv(ev, id) {
      ev.stopPropagation();
      try {
        await api("/api/v1/ai/conversations/" + id, { method: "DELETE" });
        S.convs = S.convs.filter(function (c) { return c.id !== id; });
        if (S.activeId === id) {
          S.activeId = S.convs.length ? S.convs[0].id : null;
          S.messages = [];
          if (S.activeId) await loadHistory();
        }
        renderSidebar(); renderMessages();
      } catch (e) { notify("Failed deleting conversation"); }
    }
    async function saveRename(ev, id) {
      ev.stopPropagation();
      var title = S.editTitle.trim();
      if (!title) return;
      try {
        var res = await api("/api/v1/ai/conversations/" + id, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title: title }) });
        if (res.ok) S.convs = S.convs.map(function (c) { return c.id === id ? Object.assign({}, c, { title: title }) : c; });
      } catch (e) { notify("Failed renaming conversation"); }
      S.editingId = null; S.editTitle = "";
      renderSidebar();
    }

    /* uploads */
    async function uploadFile(file) {
      if (!file) return;
      var fd = new FormData();
      fd.append("file", file);
      try {
        S.uploading = true; renderInput();
        var res = await api("/api/v1/ai/conversations/upload", { method: "POST", body: fd });
        if (!res.ok) throw new Error(await failText(res, "Upload failed"));
        var d = await res.json();
        S.pending.push({ name: d.original_name, url: d.url, s3_key: d.s3_key, s3_bucket: d.s3_bucket, size: d.size, type: d.content_type });
      } catch (e) { notify("File upload failed: " + e.message); }
      finally { S.uploading = false; renderInput(); }
    }

    /* sending */
    async function send(textToSend) {
      var content = String(textToSend != null ? textToSend : S.input).trim();
      if ((!content && !S.pending.length) || S.streaming) return;
      if (!S.activeId) {
        try {
          var cr = await api("/api/v1/ai/conversations", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title: content.slice(0, 30) || "New Conversation" }) });
          if (!cr.ok) throw new Error(await failText(cr, "Server returned"));
          var made = await cr.json();
          S.activeId = made.id; S.convs = [made].concat(S.convs);
        } catch (e) { notify("Failed to start chat session: " + e.message); return; }
      }
      var convId = S.activeId, files = S.pending.slice();
      S.input = ""; S.pending = [];
      if (inputEl) { inputEl.value = ""; inputEl.style.height = "28px"; }
      S.messages.push({ id: "user-" + Date.now(), role: "user", content: content, files: files, created_at: new Date().toISOString() });
      S.streaming = true; S.streamText = ""; S.status = "";
      var ctl = new AbortController(); S.abort = ctl;
      var full = "", truncated = false;
      renderMessages(true); renderInput();

      var line = function (raw) {
        var t = raw.trim();
        if (t.indexOf("data: ") !== 0) return;
        try {
          var p = JSON.parse(t.slice(6));
          if (p.status) { S.status = p.status; paintStream(); }
          if (p.truncated) truncated = true;
          if (p.text) { full += p.text; S.streamText = full; paintStream(); }
          if (p.error) { full += "\n\n*[Error: " + p.error + "]*"; S.streamText = full; paintStream(); }
        } catch (e) { /* heartbeat or partial line */ }
      };
      try {
        var res = await api("/api/v1/ai/conversations/" + convId + "/messages", {
          method: "POST", headers: { "Content-Type": "application/json" }, signal: ctl.signal,
          body: JSON.stringify({ content: content, files: files, ai_estimate: F.estimateToggle ? S.estimate : false }),
        });
        if (!res.ok) throw new Error("Server returned status " + res.status);
        var reader = res.body.getReader(), dec = new TextDecoder("utf-8"), buf = "";
        for (;;) {
          var r = await reader.read();
          if (r.done) break;
          buf += dec.decode(r.value, { stream: true });
          var parts = buf.split("\n"); buf = parts.pop() || "";
          parts.forEach(line);
        }
        buf += dec.decode();
        if (buf) line(buf);
        S.messages.push({ id: "model-" + Date.now(), role: "model", content: full, files: [], truncated: truncated, created_at: new Date().toISOString() });
        S.streamText = "";
        refreshConvList();
      } catch (e) {
        if (e && e.name === "AbortError") {
          if (full) S.messages.push({ id: "model-" + Date.now(), role: "model", content: full + "\n\n*(Generation stopped)*", files: [], created_at: new Date().toISOString() });
        } else {
          console.error("Streaming error:", e);
          S.messages.push({ id: "err-" + Date.now(), role: "model", content: T.fetchError, retryText: content, files: [], created_at: new Date().toISOString() });
        }
      } finally {
        S.abort = null; S.streaming = false; S.streamText = ""; S.status = "";
        renderMessages(true); renderInput();
      }
    }
    async function refreshConvList() {
      try {
        var res = await api("/api/v1/ai/conversations?user_id=" + encodeURIComponent(userId()));
        if (res.ok) { S.convs = await res.json(); renderSidebar(); }
      } catch (e) { /* list refresh is best effort */ }
    }

    /* ───────── drawing ───────── */
    function promptsList() {
      var p = S.prompts || o.prompts || [];
      return typeof p === "function" ? p() || [] : p;
    }
    function nearBottom() { return scroller ? scroller.scrollHeight - scroller.scrollTop - scroller.clientHeight <= 100 : true; }
    function scrollDown(force) { if (scroller && (force || nearBottom())) scroller.scrollTop = scroller.scrollHeight; }

    function copyBtn(id, kind, title, getText, iconName) {
      var b = h("button", { type: "button", class: "pai-msg-copy-btn", title: title }, [icon(iconName, 13)]);
      b.addEventListener("click", function () {
        try { navigator.clipboard.writeText(getText()); } catch (e) { notify(kind === "csv" ? "Failed to copy CSV" : "Failed to copy text"); return; }
        b.innerHTML = ""; b.appendChild(icon("check", 13, "#16a34a")); b.title = kind === "csv" ? "CSV Copied!" : "Copied!";
        setTimeout(function () { b.innerHTML = ""; b.appendChild(icon(iconName, 13)); b.title = title; }, 2000);
      });
      return b;
    }

    function messageNode(m, isLast) {
      var bubble = h("div", { class: "pai-msg-bubble" });
      if (m.role === "model") {
        var csv = tablesAsCsv(normalizePseudoMath(m.content));
        var acts = h("div", { class: "pai-msg-actions" });
        if (csv) acts.appendChild(copyBtn(m.id, "csv", "Copy table as CSV", function () { return csv; }, "sheet"));
        acts.appendChild(copyBtn(m.id, "text", "Copy message", function () { return m.content; }, "copy"));
        bubble.appendChild(acts);
      }
      var content = h("div", { class: "pai-msg-content" });
      if (m.role === "user") content.appendChild(h("div", { class: "pai-user-text", text: m.content }));
      else content.innerHTML = renderFormatted(m.content, F.math);
      bubble.appendChild(content);
      if (m.role === "model" && isLast && !S.streaming && (m.truncated || m.retryText)) {
        var fu = h("div", { class: "pai-msg-followup" });
        if (m.truncated) fu.appendChild(h("button", { type: "button", class: "pai-followup-btn", text: "Continue", onclick: function () { send("Continue"); } }));
        if (m.retryText) fu.appendChild(h("button", { type: "button", class: "pai-followup-btn", text: "Retry", onclick: function () { send(m.retryText); } }));
        bubble.appendChild(fu);
      }
      if (m.stopped) bubble.appendChild(h("div", { class: "pai-status-line", text: "Generation stopped" }));
      if (m.files && m.files.length) {
        var fl = h("div", { style: { display: "flex", flexWrap: "wrap", gap: "6px", marginTop: "8px" } });
        m.files.forEach(function (f) {
          var href = f.url && /^https?:/.test(f.url) ? f.url : base + (f.url || "");
          fl.appendChild(h("a", { href: href, target: "_blank", rel: "noreferrer", class: "pai-file-badge" }, [icon("file", 12), h("span", { text: f.name })]));
        });
        bubble.appendChild(fl);
      }
      var node = h("div", { class: "pai-msg " + m.role }, []);
      if (m.role === "model") node.appendChild(h("div", { class: "pai-msg-avatar", title: T.name }, [icon("bot", 15)]));
      node.appendChild(bubble);
      return node;
    }

    function renderMessages(forceScroll) {
      if (!scroller) return;
      scroller.innerHTML = ""; streamBody = null;
      if (!S.messages.length && !S.streaming) {
        var grid = h("div", { class: "pai-suggestions-grid" });
        promptsList().forEach(function (qp) { grid.appendChild(h("div", { class: "pai-suggestion-chip", text: qp.label, onclick: function () { send(qp.prompt); } })); });
        scroller.appendChild(h("div", { class: "pai-empty-state" }, [
          h("div", { class: "pai-empty-icon" }, [icon("cpu", 26)]),
          h("div", { class: "pai-empty-title", text: T.emptyTitle }),
          h("div", { class: "pai-empty-desc", text: T.emptyDesc }),
          grid,
        ]));
        return;
      }
      S.messages.forEach(function (m, i) { scroller.appendChild(messageNode(m, i === S.messages.length - 1)); });
      if (S.streaming) {
        streamBody = h("div", { class: "pai-msg-content" });
        scroller.appendChild(h("div", { class: "pai-msg model" }, [
          h("div", { class: "pai-msg-avatar", title: T.name }, [icon("bot", 15)]),
          h("div", { class: "pai-msg-bubble" }, [streamBody]),
        ]));
        paintStream(true);
      }
      scrollDown(forceScroll);
    }
    var paintQueued = false;
    function paintStream(now) {
      if (!streamBody) return;
      var go = function () {
        paintQueued = false;
        if (!streamBody) return;
        var follow = nearBottom();
        streamBody.innerHTML = (!S.streamText && S.status ? '<div class="pai-status-line">' + escapeHtml(S.status) + "…</div>" : "") +
          renderFormatted(S.streamText, F.math) + '<span class="pai-cursor"></span>';
        if (follow) scrollDown(true);
      };
      if (now) return go();
      if (!paintQueued) { paintQueued = true; requestAnimationFrame(go); }
    }

    var sidebarEl = null;
    function renderSidebar() {
      if (!sidebarEl) return;
      sidebarEl.innerHTML = "";
      sidebarEl.appendChild(h("div", { class: "pai-history-hdr" }, [
        h("span", { text: "History (" + S.convs.length + ")" }),
        h("button", { class: "pai-icon-btn", title: "Refresh", onclick: refreshConvList }, [icon("refresh", 12)]),
      ]));
      sidebarEl.appendChild(h("button", { class: "pai-new-chat-btn", onclick: newChat }, [icon("plus", 14), " New Chat"]));
      var list = h("div", { class: "pai-history-list" });
      if (!S.convs.length) list.appendChild(h("div", { style: { padding: "12px", fontSize: "11px", color: "#94a3b8", textAlign: "center" }, text: "No chats yet." }));
      S.convs.forEach(function (c) {
        var item = h("div", { class: "pai-history-item" + (c.id === S.activeId ? " active" : ""), onclick: async function () { S.activeId = c.id; S.sidebar = false; S.messages = []; buildWindow(); await loadHistory(); } });
        if (S.editingId === c.id) {
          var inp = h("input", { type: "text", value: S.editTitle, style: { width: "100%", fontSize: "11px", padding: "2px 4px", borderRadius: "4px", border: "1px solid #3b82f6" } });
          inp.addEventListener("input", function () { S.editTitle = inp.value; });
          inp.addEventListener("keydown", function (e) { if (e.key === "Enter") saveRename(e, c.id); });
          item.appendChild(h("div", { style: { display: "flex", alignItems: "center", gap: "4px", width: "100%" }, onclick: function (e) { e.stopPropagation(); } }, [
            inp, h("button", { class: "pai-icon-btn", onclick: function (e) { saveRename(e, c.id); } }, [icon("check", 12)]),
          ]));
          setTimeout(function () { inp.focus(); }, 0);
        } else {
          item.appendChild(h("span", { class: "pai-history-title", title: c.title, text: c.title }));
          item.appendChild(h("div", { class: "pai-history-actions" }, [
            h("button", { class: "pai-icon-btn", title: "Rename", onclick: function (e) { e.stopPropagation(); S.editingId = c.id; S.editTitle = c.title; renderSidebar(); } }, [icon("edit", 12)]),
            h("button", { class: "pai-icon-btn delete", title: "Delete", onclick: function (e) { deleteConv(e, c.id); } }, [icon("trash", 12)]),
          ]));
        }
        list.appendChild(item);
      });
      sidebarEl.appendChild(list);
    }

    var inputWrap = null, fileInput = null;
    function renderInput() {
      if (!inputWrap) return;
      inputWrap.innerHTML = "";
      if (S.pending.length) {
        var pf = h("div", { class: "pai-pending-files" });
        S.pending.forEach(function (f, i) {
          pf.appendChild(h("span", { class: "pai-pending-chip" }, [icon("file", 12), h("span", { text: f.name }),
            h("button", { class: "pai-pending-chip-remove", onclick: function () { S.pending.splice(i, 1); renderInput(); } }, [icon("x", 12)])]));
        });
        inputWrap.appendChild(pf);
      }
      inputEl = h("textarea", { class: "pai-textarea", placeholder: S.uploading ? T.uploading : T.placeholder, rows: "1" });
      inputEl.value = S.input; inputEl.disabled = S.streaming;
      inputEl.style.height = S.input ? Math.min(inputEl.scrollHeight, 160) + "px" : "28px";
      inputEl.addEventListener("input", function () {
        S.input = inputEl.value; inputEl.style.height = "auto"; inputEl.style.height = Math.min(inputEl.scrollHeight, 160) + "px";
        if (sendBtn) sendBtn.disabled = !S.input.trim() && !S.pending.length;
      });
      inputEl.addEventListener("keydown", function (e) { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); } });
      if (F.upload) inputEl.addEventListener("paste", async function (e) {
        var imgs = Array.from((e.clipboardData && e.clipboardData.items) || []).filter(function (i) { return i.kind === "file" && i.type.indexOf("image/") === 0; }).map(function (i) { return i.getAsFile(); }).filter(Boolean);
        if (!imgs.length) return;
        e.preventDefault();
        if (S.streaming || S.uploading) return;
        for (var k = 0; k < imgs.length; k++) {
          var ext = (imgs[k].type.split("/")[1] || "png").replace("jpeg", "jpg");
          await uploadFile(new File([imgs[k]], "pasted-image-" + Date.now() + "." + ext, { type: imgs[k].type }));
        }
      });
      var btns = h("div", { class: "pai-input-btns" });
      if (F.upload) {
        fileInput = h("input", { type: "file", style: { display: "none" }, accept: ".pdf,.step,.stp,.nc,.gcode,.png,.jpg,.jpeg,.webp" });
        fileInput.addEventListener("change", async function () { var f = fileInput.files && fileInput.files[0]; await uploadFile(f); fileInput.value = ""; });
        btns.appendChild(fileInput);
        btns.appendChild(h("button", { class: "pai-attach-btn", title: T.attachTitle, disabled: S.streaming || S.uploading, onclick: function () { fileInput.click(); } }, [icon("paperclip", 16)]));
      }
      var sendBtn = null;
      if (S.streaming) btns.appendChild(h("button", { class: "pai-stop-btn", title: "Stop Generating", onclick: function () { if (S.abort) S.abort.abort(); } }, [icon("square", 14)]));
      else { sendBtn = h("button", { class: "pai-send-btn", title: "Send Message", disabled: !S.input.trim() && !S.pending.length, onclick: function () { send(); } }, [icon("send", 15)]); btns.appendChild(sendBtn); }
      inputWrap.appendChild(h("div", { class: "pai-input-box" }, [inputEl, btns]));
      var hint = h("div", { class: "pai-input-hint", style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: "8px" } }, [h("span", { text: T.hint })]);
      if (F.estimateToggle) {
        var tg = h("button", { type: "button", class: "pai-mode-toggle" + (S.estimate ? " active" : ""), title: T.estimateTitle, text: "AI Estimate: " + (S.estimate ? "ON" : "OFF") });
        tg.addEventListener("click", function () { S.estimate = !S.estimate; tg.className = "pai-mode-toggle" + (S.estimate ? " active" : ""); tg.textContent = "AI Estimate: " + (S.estimate ? "ON" : "OFF"); });
        hint.appendChild(tg);
      }
      inputWrap.appendChild(hint);
    }

    function buildWindow() {
      var keep = S.input;
      root.innerHTML = "";
      root.className = "pai-assistant-root" + (S.docked ? " with-drawer-docked" : "");
      if (!S.enabled) { root.style.display = "none"; return; }
      root.style.display = "";
      if (!S.open) {
        var lb = h("div", {
          class: "pai-launcher-btn" + (S.docked ? " docked-to-drawer" : ""), title: S.docked ? T.dockedLauncherTitle : T.launcherTitle,
          onclick: function () { open(); },
        }, [icon("bot", 28), h("span", { class: "pai-launcher-badge", text: "AI" }), h("span", { class: "pai-launcher-sparkle" }, [icon("sparkles", 14)])]);
        if (S.docked) lb.appendChild(h("div", { class: "pai-drawer-dock-tab" }, [icon("sparkles", 12, "#60a5fa"), h("span", { text: T.dockTab })]));
        root.appendChild(lb);
        applyPos();
        return;
      }
      win = h("div", { class: "pai-chat-window" + (S.expanded ? " expanded" : "") + (S.dragOver ? " drag-over" : "") });
      if (F.upload) {
        win.addEventListener("dragover", function (e) { e.preventDefault(); e.stopPropagation(); if (!S.dragOver) { S.dragOver = true; win.classList.add("drag-over"); dropOverlay(true); } });
        win.addEventListener("dragleave", function (e) { e.preventDefault(); e.stopPropagation(); if (!win.contains(e.relatedTarget)) { S.dragOver = false; win.classList.remove("drag-over"); dropOverlay(false); } });
        win.addEventListener("drop", async function (e) {
          e.preventDefault(); e.stopPropagation(); S.dragOver = false; win.classList.remove("drag-over"); dropOverlay(false);
          if (S.streaming || S.uploading) return;
          var fs = Array.from((e.dataTransfer && e.dataTransfer.files) || []);
          for (var i = 0; i < fs.length; i++) await uploadFile(fs[i]);
        });
      }
      var header = h("div", { class: "pai-header" }, [
        h("div", { class: "pai-header-left" }, [
          h("div", { class: "pai-avatar" }, [icon("bot", 20)]),
          h("div", { class: "pai-title-wrap" }, [h("div", { class: "pai-title" }, [h("span", { text: T.name })]), h("div", { class: "pai-status" }, [h("span", { class: "pai-status-dot" }), h("span", { text: T.status })])]),
        ]),
      ]);
      var actions = h("div", { class: "pai-header-actions" }, [
        h("button", { class: "pai-hdr-btn" + (S.sidebar ? " active" : ""), title: "Chat History", onclick: function () { S.sidebar = !S.sidebar; buildWindow(); } }, [icon("message", 16)]),
        h("button", { class: "pai-hdr-btn", title: "New Conversation", onclick: newChat }, [icon("plus", 16)]),
        h("button", { class: "pai-hdr-btn", title: S.expanded ? "Restore Size" : "Expand", onclick: function () { S.expanded = !S.expanded; buildWindow(); fitToViewport(); } }, [icon(S.expanded ? "minimize2" : "maximize2", 15)]),
        h("button", { class: "pai-hdr-btn", title: "Minimize", onclick: close }, [icon("x", 16)]),
      ]);
      actions.addEventListener("mousedown", function (e) { e.stopPropagation(); });
      header.appendChild(actions);
      if (F.drag) header.addEventListener("mousedown", startDrag);
      win.appendChild(header);

      var body = h("div", { class: "pai-body-wrapper" });
      if (S.sidebar) { sidebarEl = h("div", { class: "pai-history-sidebar" }); body.appendChild(sidebarEl); renderSidebar(); } else sidebarEl = null;
      scroller = h("div", { class: "pai-messages-scroll" });
      inputWrap = h("div", { class: "pai-input-area" });
      body.appendChild(h("div", { class: "pai-chat-main" }, [scroller, inputWrap]));
      win.appendChild(body);
      root.appendChild(win);
      S.input = keep;
      renderInput(); renderMessages(true);
      applyPos();
    }
    function dropOverlay(on) {
      var ex = win && win.querySelector(".pai-drop-overlay");
      if (on && !ex && win) win.insertBefore(h("div", { class: "pai-drop-overlay" }, [h("div", { text: T.dropText })]), win.firstChild);
      if (!on && ex) ex.remove();
    }

    /* dragging */
    var drag = null;
    function startDrag(e) {
      if (e.target.closest("button") || e.target.closest("input") || e.target.closest("textarea")) return;
      drag = { mx: e.clientX, my: e.clientY, sx: S.pos.x, sy: S.pos.y };
      window.addEventListener("mousemove", onMove); window.addEventListener("mouseup", onUp);
    }
    function onMove(e) {
      if (!drag) return;
      var maxX = S.docked ? window.innerWidth - 540 - chatW() - 16 : window.innerWidth - (S.expanded ? 700 : 460);
      var maxY = window.innerHeight - (S.expanded ? 800 : 640);
      S.pos = { x: Math.min(Math.max(10, drag.sx + e.clientX - drag.mx), Math.max(10, maxX)), y: Math.min(Math.max(10, drag.sy + e.clientY - drag.my), Math.max(10, maxY)) };
      applyPos();
    }
    function onUp() {
      if (!drag) return;
      drag = null;
      window.removeEventListener("mousemove", onMove); window.removeEventListener("mouseup", onUp);
      try { localStorage.setItem(storageKey, JSON.stringify(S.pos)); } catch (e) { /* storage unavailable */ }
    }

    /* public controls */
    async function open(opts) {
      if (!S.enabled) return;
      if (!S.pos) S.pos = loadPos();
      if (S.docked) S.pos = dockedPos();
      S.open = true;
      if (opts && opts.prompt) S.input = opts.prompt;
      buildWindow(); fitToViewport();
      try { await ensureLibs(); S.libsReady = true; } catch (e) { console.warn(e.message); }
      renderMessages(true);
      if (!S.loadedConvs) await loadConversations();
      if (inputEl && opts && opts.prompt) { inputEl.style.height = Math.min(inputEl.scrollHeight, 160) + "px"; inputEl.focus(); }
    }
    function close() { S.open = false; buildWindow(); }
    function setEnabled(v) { S.enabled = Boolean(v); if (!S.enabled) S.open = false; buildWindow(); }
    function setDocked(v) {
      v = Boolean(v);
      if (v === S.docked) return;
      S.docked = v;
      if (S.open && v && S.pos && S.pos.x > dockedPos().x) S.pos = Object.assign({}, S.pos, { x: Math.max(16, dockedPos().x) });
      var keepScroll = scroller ? scroller.scrollTop : 0;
      buildWindow();
      if (scroller) scroller.scrollTop = keepScroll;
    }
    function destroy() {
      if (S.abort) S.abort.abort();
      window.removeEventListener("resize", fitToViewport); onUp();
      root.remove();
    }

    ensureLibs().then(function () { S.libsReady = true; }).catch(function (e) { console.warn(e.message); });
    S.pos = loadPos();
    buildWindow();
    return {
      open: open, close: close, toggle: function () { return S.open ? close() : open(); },
      setEnabled: setEnabled, setDocked: setDocked, setPrompts: function (p) { S.prompts = p; if (S.open) renderMessages(); },
      isOpen: function () { return S.open; }, destroy: destroy,
    };
  }

  window.PreciAssistant = { version: VERSION, mount: mount };
})();
