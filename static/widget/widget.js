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
 *     enabled: true,                               // whether the app shows it to this person
 *     texts: { emptyTitle, emptyDesc, placeholder, hint, launcherTitle, ... }, // optional: the app's own wording
 *     actions: () => ({ order_comment: async (card) => {} }),    // optional: the changes this person may save from a card, by kind
 *   });
 * A card never saves by itself. The person's click on Save calls the app's function with exactly what the card shows; the app sends
 * it to its own backend (which checks the role again) and resolves, or throws an Error with the reason to show.
 * The widget reads the page address itself: on a record page the chat says which record it is about and suggests questions for it.
 * Everything else (features, notices, the Alt+Shift+P shortcut) is the widget's own and the same in every app.
 *   bot.open({ prompt }) / bot.close() / bot.setEnabled(bool) / bot.setDocked(bool) / bot.setPrompts([...]) / bot.destroy()
 */
(function () {
  "use strict";
  if (window.PreciAssistant && window.PreciAssistant.version) return;

  var VERSION = "1.3.0";
  var ICONS = {"bot":"<path d=\"M12 8V4H8\"/><rect width=\"16\" height=\"12\" x=\"4\" y=\"8\" rx=\"2\"/><path d=\"M2 14h2\"/><path d=\"M20 14h2\"/><path d=\"M15 13v2\"/><path d=\"M9 13v2\"/>","sparkles":"<path d=\"M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z\"/><path d=\"M20 2v4\"/><path d=\"M22 4h-4\"/><circle cx=\"4\" cy=\"20\" r=\"2\"/>","x":"<path d=\"M18 6 6 18\"/><path d=\"m6 6 12 12\"/>","maximize2":"<path d=\"M15 3h6v6\"/><path d=\"m21 3-7 7\"/><path d=\"m3 21 7-7\"/><path d=\"M9 21H3v-6\"/>","minimize2":"<path d=\"m14 10 7-7\"/><path d=\"M20 10h-6V4\"/><path d=\"m3 21 7-7\"/><path d=\"M4 14h6v6\"/>","plus":"<path d=\"M5 12h14\"/><path d=\"M12 5v14\"/>","message":"<path d=\"M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z\"/>","paperclip":"<path d=\"m16 6-8.414 8.586a2 2 0 0 0 2.829 2.829l8.414-8.586a4 4 0 1 0-5.657-5.657l-8.379 8.551a6 6 0 1 0 8.485 8.485l8.379-8.551\"/>","send":"<path d=\"M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z\"/><path d=\"m21.854 2.147-10.94 10.939\"/>","trash":"<path d=\"M10 11v6\"/><path d=\"M14 11v6\"/><path d=\"M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6\"/><path d=\"M3 6h18\"/><path d=\"M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2\"/>","edit":"<path d=\"M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z\"/>","check":"<path d=\"M20 6 9 17l-5-5\"/>","file":"<path d=\"M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z\"/><path d=\"M14 2v5a1 1 0 0 0 1 1h5\"/><path d=\"M10 9H8\"/><path d=\"M16 13H8\"/><path d=\"M16 17H8\"/>","refresh":"<path d=\"M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8\"/><path d=\"M21 3v5h-5\"/><path d=\"M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16\"/><path d=\"M8 16H3v5\"/>","cpu":"<path d=\"M12 20v2\"/><path d=\"M12 2v2\"/><path d=\"M17 20v2\"/><path d=\"M17 2v2\"/><path d=\"M2 12h2\"/><path d=\"M2 17h2\"/><path d=\"M2 7h2\"/><path d=\"M20 12h2\"/><path d=\"M20 17h2\"/><path d=\"M20 7h2\"/><path d=\"M7 20v2\"/><path d=\"M7 2v2\"/><rect x=\"4\" y=\"4\" width=\"16\" height=\"16\" rx=\"2\"/><rect x=\"8\" y=\"8\" width=\"8\" height=\"8\" rx=\"1\"/>","copy":"<rect width=\"14\" height=\"14\" x=\"8\" y=\"8\" rx=\"2\" ry=\"2\"/><path d=\"M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2\"/>","square":"<rect width=\"18\" height=\"18\" x=\"3\" y=\"3\" rx=\"2\"/>","sheet":"<path d=\"M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z\"/><path d=\"M14 2v5a1 1 0 0 0 1 1h5\"/><path d=\"M8 13h2\"/><path d=\"M14 13h2\"/><path d=\"M8 17h2\"/><path d=\"M14 17h2\"/>"};
  Object.assign(ICONS, {
    "minus": '<path d="M5 12h14"/>',
    "panelLeft": '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18"/>',
    "panelRight": '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M15 3v18"/>',
    "layout": '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M3 9h18"/><path d="M9 21V9"/>',
    "eye": '<path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/><circle cx="12" cy="12" r="3"/>',
  });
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
    working: "Working…",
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

  function renderFormatted(text) {
    if (!text) return "";
    if (!window.marked || !window.DOMPurify) return '<div class="pai-rendered-plain">' + escapeHtml(text) + "</div>";
    try {
      var math = [];
      var p = normalizePseudoMath(text);
      var useMath = window.katex;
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
      safe = safe.replace(/<table/g, '<div class="pai-table-wrap"><table').replace(/<\/table>/g, "</table></div>");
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

  /* ───────── an email draft in an answer: its subject and body, without the notes around it ───────── */
  function emailDraft(text) {
    var m = /^[ \t>*_#]*subject[ \t*_]*:[ \t*_]*(.+)$/im.exec(text || "");
    if (!m) return null;
    var plain = function (t) { return t.replace(/\*\*|`/g, "").replace(/^#+[ \t]*/gm, "").replace(/[ \t]+$/gm, "").trim(); };
    var body = text.slice(m.index + m[0].length).split(/\n[ \t]*(?:-{3,}|\*{3,}|_{3,})[ \t]*(?=\n|$)/).map(plain).filter(Boolean)[0];
    return body ? { subject: plain(m[1]), body: body } : null;
  }
  var MAILTO_LIMIT = 1900; // longer addresses are cut off or refused by some email apps

  /* ───────── cards: a change the person can save (services/action_cards.py) ───────── */
  var CARD_TITLES = { quotation_outcome: "Change quotation outcome", quotation_comment: "Add admin comment", order_comment: "Add admin comment", invoice_comment: "Add admin comment" };
  var FIELD_NAMES = { outcome: "Outcome", reason: "Reason", remarks: "Remarks" };
  function isComment(card) { return card.kind !== "quotation_outcome"; }
  function cardMissing(c) {
    if (isComment(c.card)) return !c.values.comment.trim();
    return !c.values.outcome || (c.card.reasons[c.values.outcome].length > 0 && !c.values.reason);
  }

  /* ───────── the widget ───────── */
  function mount(options) {
    var o = options || {};
    var T = Object.assign({}, TEXTS, o.texts || {});
    var base = String(o.serviceUrl || "").replace(/\/+$/, "");
    var storageKey = "precibot_pos";
    var S = {
      enabled: o.enabled !== false, open: false, expanded: false, sidebar: false, docked: false, loadedConvs: false,
      convs: [], activeId: null, messages: [], input: "", streaming: false, streamText: "", status: "",
      pending: [], uploads: [], uploading: false, dragOver: false, estimate: false, editingId: null, editTitle: "", copied: null,
      geo: null, dock: null, min: false, opacity: 1, peek: false, menu: false, abort: null, libsReady: false, prompts: null,
    };
    var root = h("div", { class: "pai-assistant-root" });
    var win = null, scroller = null, streamBody = null, inputEl = null, toastEl = null, chipsEl = null, pageEl = null, filesEl = null, statusEl = null, menuEl = null, ro = null;
    document.body.appendChild(root);

    function userId() { return typeof o.userId === "function" ? o.userId() : o.userId || "me"; }
    function notify(msg, kind) {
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

    /* layout: floating anywhere, docked left/right (pushes the page), bottom sheet on phones */
    var MIN_W = 320, MIN_H = 300, SHEET_BP = 640, DRAWER_W = 540;
    var html = document.documentElement, pushed = null;
    function bound(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
    function isSheet() { return window.innerWidth < SHEET_BP; }
    function maxW() { return Math.max(MIN_W, Math.min(1200, window.innerWidth - 16)); }
    function defaultGeo() { var w = 440, hh = 620; return { w: w, h: hh, x: window.innerWidth - w - 40, y: window.innerHeight - hh - 30 }; }
    // Keep the header reachable: at least 160px of it on screen sideways, and never below the last 44px of the screen.
    function clampGeo(g) {
      var W = window.innerWidth, H = window.innerHeight;
      var w = Math.round(bound(isFinite(g.w) ? g.w : 440, MIN_W, maxW())), hh = Math.round(bound(isFinite(g.h) ? g.h : 620, Math.min(MIN_H, H - 16), Math.max(MIN_H, H - 16)));
      return { w: w, h: hh, x: Math.round(bound(isFinite(g.x) ? g.x : 0, 160 - w, W - 160)), y: Math.round(bound(isFinite(g.y) ? g.y : 0, 0, H - 44)) };
    }
    function loadState() {
      var p = {};
      try { var raw = localStorage.getItem(storageKey); if (raw) p = JSON.parse(raw) || {}; } catch (e) { p = {}; }
      S.geo = clampGeo(Object.assign(defaultGeo(), isFinite(p.x) && isFinite(p.y) ? p : {}));
      S.dock = p.dock === "left" || p.dock === "right" ? p.dock : null;
      S.opacity = isFinite(p.opacity) ? bound(p.opacity, 0.35, 1) : 1;
    }
    function saveState() {
      try { localStorage.setItem(storageKey, JSON.stringify(Object.assign({}, S.geo, { dock: S.dock, opacity: S.opacity }))); } catch (e) { /* storage unavailable */ }
    }
    // Docked: make room by narrowing the page (best effort: only layout that follows the document width moves over).
    function setPush(side, px) {
      if (!pushed && !side) return;
      if (!pushed) pushed = { ml: html.style.marginLeft, mr: html.style.marginRight, tr: html.style.transition };
      if (!side) { html.style.marginLeft = pushed.ml; html.style.marginRight = pushed.mr; html.style.transition = pushed.tr; pushed = null; return; }
      html.style.transition = "margin 0.2s ease";
      html.style.marginLeft = side === "left" ? px + "px" : pushed.ml;
      html.style.marginRight = side === "right" ? px + "px" : pushed.mr;
    }
    function applyLayout() {
      var st = root.style, g = S.geo, sheet = isSheet(), dock = !sheet && S.dock, side = dock || null;
      var drawerOff = S.docked && dock === "right" ? DRAWER_W : 0;
      if (!S.open) {
        st.left = st.top = st.width = st.height = ""; st.right = S.docked ? "556px" : "28px"; st.bottom = "26px";
        setPush(null); return;
      }
      root.classList.toggle("pai-sheet", sheet);
      root.classList.toggle("pai-dock-left", dock === "left");
      root.classList.toggle("pai-dock-right", dock === "right");
      root.classList.toggle("pai-collapsed", S.min);
      root.classList.toggle("pai-peek", S.peek);
      root.classList.toggle("pai-full", sheet && S.expanded);
      if (win) win.style.opacity = S.peek ? "" : (S.opacity < 1 ? String(S.opacity) : "");
      st.left = st.top = st.right = st.bottom = st.width = st.height = "";
      if (sheet) { setPush(null); return; }
      var barW = Math.min(g.w, 320);
      if (dock) {
        var dw = Math.min(g.w, Math.round(window.innerWidth * 0.6)); // the page keeps at least 40%
        st.width = (S.min ? barW : dw) + "px";
        if (S.min) st.bottom = "16px"; else { st.top = "0"; st.bottom = "0"; }
        st[dock] = S.min ? "16px" : (dock === "right" ? drawerOff + "px" : "0");
        if (S.min) setPush(null); else setPush(dock, dw + drawerOff);
        return;
      }
      setPush(null);
      st.left = g.x + "px"; st.top = g.y + "px"; st.width = (S.min ? barW : g.w) + "px";
      if (!S.min) st.height = g.h + "px";
    }
    function fitToViewport() {
      if (!S.open) return;
      S.geo = clampGeo(S.geo); avoidDrawer(); applyLayout();
    }
    // The order comments drawer sits at the right edge: keep a floating window clear of it.
    function avoidDrawer() {
      if (S.docked && !S.dock && S.geo) S.geo = clampGeo(Object.assign({}, S.geo, { x: Math.min(S.geo.x, window.innerWidth - DRAWER_W - S.geo.w - 16) }));
    }
    function setGeo(patch, save) { S.geo = clampGeo(Object.assign({}, S.geo, patch)); applyLayout(); if (save !== false) saveState(); }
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

    /* uploads: any number of files at once (picker, drop, paste), each with its own progress */
    var thumbs = {}; // preview image per uploaded file, kept apart from what is sent to the service
    function uploadFiles(files) {
      return Promise.all(Array.from(files || []).filter(Boolean).map(uploadOne));
    }
    function uploadOne(file) {
      var item = { id: "up-" + Date.now() + "-" + Math.random().toString(36).slice(2, 7), name: file.name, pct: 0, error: null, xhr: null,
        thumb: file.type && file.type.indexOf("image/") === 0 && window.URL ? URL.createObjectURL(file) : null };
      S.uploads.push(item); S.uploading = true; renderInput();
      function finish() { S.uploads = S.uploads.filter(function (u) { return u !== item; }); S.uploading = S.uploads.some(function (u) { return !u.error; }); renderInput(); }
      function fail(msg) { item.error = msg; item.xhr = null; S.uploading = S.uploads.some(function (u) { return !u.error; }); renderFiles(); renderInput(); notify("File upload failed: " + msg); }
      return new Promise(function (resolve) {
        (async function attempt(retried) {
          var tok = typeof o.getToken === "function" ? await o.getToken(retried) : "";
          var xhr = new XMLHttpRequest(); item.xhr = xhr;
          xhr.open("POST", base + "/api/v1/ai/conversations/upload");
          if (tok) xhr.setRequestHeader("Authorization", "Bearer " + tok);
          xhr.upload.onprogress = function (e) { if (e.lengthComputable) { item.pct = Math.round(e.loaded / e.total * 100); paintProgress(item); } };
          xhr.onerror = function () { fail("network error"); resolve(); };
          xhr.onabort = function () { finish(); resolve(); };
          xhr.onload = function () {
            if (xhr.status === 401 && !retried && typeof o.getToken === "function") return attempt(true);
            var d = {}; try { d = JSON.parse(xhr.responseText); } catch (e) { /* not json */ }
            if (xhr.status < 200 || xhr.status >= 300) { fail((d && d.detail) || "Upload failed (" + xhr.status + ")"); return resolve(); }
            var rec = { name: d.original_name, url: d.url, s3_key: d.s3_key, s3_bucket: d.s3_bucket, size: d.size, type: d.content_type };
            if (item.thumb) thumbs[rec.s3_key || rec.url] = item.thumb;
            S.pending.push(rec); finish(); resolve();
          };
          var fd = new FormData(); fd.append("file", file); xhr.send(fd);
        })(false);
      });
    }

    /* the page behind the chat: its open record and the questions that fit it */
    var page = { path: null, label: null, prompts: [], skip: false };
    async function syncPage() {
      var path = window.location.pathname;
      if (!S.open || !S.enabled || path === page.path) return;
      page = { path: path, label: null, prompts: [], skip: false };
      paintPage();
      try {
        var res = await api("/api/v1/ai/page-context?path=" + encodeURIComponent(path));
        var d = res.ok ? await res.json() : null;
        if (!d || page.path !== path) return; // the person has moved on
        page.label = d.label; page.prompts = d.prompts;
        paintPage();
      } catch (e) { /* the chat works without it */ }
    }
    function paintPage() {
      if (S.messages.length || S.streaming) renderChips(); else renderMessages();
      if (!pageEl) return;
      pageEl.innerHTML = "";
      var show = Boolean(page.label && !page.skip && !S.estimate);
      pageEl.style.display = show ? "" : "none";
      if (!show) return;
      pageEl.appendChild(h("span", { class: "pai-page-label", title: "Questions here are about " + page.label, text: "About " + page.label }));
      pageEl.appendChild(h("button", { type: "button", class: "pai-page-clear", title: "Ask the next question without this record", "aria-label": "Ask the next question without " + page.label, onclick: function () { page.skip = true; paintPage(); if (inputEl) inputEl.focus(); } }, [icon("x", 12)]));
    }
    var pageTimer = setInterval(syncPage, 1000); // the apps change page without a page load, and no event tells the widget

    /* cards */
    function savable() { return (typeof o.actions === "function" ? o.actions() : o.actions) || {}; }
    function newCard(card) {
      var c = { card: card, values: Object.assign({}, card.values), editing: false, state: "open", error: "", node: null };
      c.editing = cardMissing(c); // the reason was not given: the person picks it
      return c;
    }
    async function saveCard(ev, c) {
      if (!ev.isTrusted || c.state !== "open" || cardMissing(c)) return; // only a real click, once
      var save = savable()[c.card.kind];
      if (!save) { c.error = "Your role does not allow this change."; paintCard(c); return; }
      c.state = "saving"; c.error = ""; paintCard(c);
      try { await save({ record: c.card.record, values: Object.assign({}, c.values) }); c.state = "saved"; }
      catch (e) { c.state = "open"; c.error = (e && e.message) || "It could not be saved. Please try again."; }
      paintCard(c);
    }
    function paintCard(c) {
      if (!c.node) return;
      var old = c.node; cardNode(c); old.replaceWith(c.node);
    }
    function cardField(c, name) {
      var value = c.values[name];
      if (!c.editing || c.state !== "open") {
        var was = c.card.current ? c.card.current[name] : "";
        var kids = [h("span", { class: "pai-card-new", text: value || "(empty)" })];
        if (was && was !== value) kids.unshift(h("span", { class: "pai-card-old", text: was }), h("span", { "aria-label": "changes to", text: " → " }));
        return h("div", { class: "pai-card-value" }, kids);
      }
      var saveBtn = function () { return c.node.querySelector(".pai-card-save"); };
      if (name === "comment" || name === "remarks") {
        var area = h("textarea", { class: "pai-card-input", rows: "3", "aria-label": name === "comment" ? "Comment" : FIELD_NAMES[name] });
        area.value = value;
        area.addEventListener("input", function () { c.values[name] = area.value; saveBtn().disabled = cardMissing(c); });
        return area;
      }
      var choices = name === "outcome" ? Object.keys(c.card.reasons) : c.card.reasons[c.values.outcome];
      var select = h("select", { class: "pai-card-input", "aria-label": FIELD_NAMES[name] },
        (value ? [] : [h("option", { value: "", text: "Select " + FIELD_NAMES[name].toLowerCase() })]).concat(choices.map(function (x) { return h("option", { value: x, text: x }); })));
      select.value = value;
      select.addEventListener("change", function () {
        c.values[name] = select.value;
        if (name === "outcome") c.values.reason = "";
        paintCard(c);
      });
      return select;
    }
    function cardNode(c) {
      var card = c.card, rec = card.record, open = c.state === "open", rows;
      if (isComment(card)) rows = [cardField(c, "comment")];
      else rows = Object.keys(FIELD_NAMES).filter(function (f) {
        if (f === "reason" && !card.reasons[c.values.outcome].length) return Boolean(card.current.reason) && !(c.editing && open);
        return (c.editing && open) || c.values[f] || card.current[f];
      }).map(function (f) { return h("div", { class: "pai-card-row" }, [h("span", { class: "pai-card-label", text: FIELD_NAMES[f] }), cardField(c, f)]); });
      var foot;
      if (c.state === "saved") foot = [h("div", { class: "pai-card-done", role: "status" }, [icon("check", 14), h("span", { text: "Saved on " + rec.label })])];
      else if (c.state === "cancelled") foot = [h("div", { class: "pai-card-note", role: "status", text: "Cancelled. Nothing was saved." })];
      else foot = [
        c.error ? h("div", { class: "pai-card-error", role: "alert", text: c.error }) : null,
        h("div", { class: "pai-card-note", text: "Nothing is saved until you click Save." }),
        h("div", { class: "pai-card-btns" }, [
          h("button", { type: "button", class: "pai-card-save", disabled: !open || cardMissing(c), onclick: function (e) { saveCard(e, c); },
            text: !open ? "Saving…" : isComment(card) ? "Save comment" : "Save as " + c.values.outcome }),
          c.editing ? null : h("button", { type: "button", class: "pai-card-btn", text: "Edit", disabled: !open, onclick: function () { c.editing = true; paintCard(c); c.node.querySelector(".pai-card-input").focus(); c.node.scrollIntoView({ block: "nearest" }); } }),
          h("button", { type: "button", class: "pai-card-btn", text: "Cancel", disabled: !open, onclick: function () { c.state = "cancelled"; paintCard(c); } }),
        ]),
      ];
      c.node = h("div", { class: "pai-card" + (open || c.state === "saving" ? "" : " closed"), role: "group", "aria-label": CARD_TITLES[card.kind] + ", " + rec.label }, [
        h("div", { class: "pai-card-title", text: CARD_TITLES[card.kind] }),
        h("div", { class: "pai-card-record", text: rec.label + (rec.name ? " · " + rec.name : "") }),
      ].concat(rows, foot));
      return c.node;
    }
    function emailButton(draft) {
      var mailto = function (body) { return "mailto:?subject=" + encodeURIComponent(draft.subject) + (body ? "&body=" + encodeURIComponent(body.replace(/\r?\n/g, "\r\n")) : ""); };
      var full = mailto(draft.body), fits = full.length <= MAILTO_LIMIT;
      return h("a", { class: "pai-followup-btn", href: fits ? full : mailto(""), target: "_blank", rel: "noopener", text: "Open in email app", title: "Opens a new email with this draft. You add the recipient and send it.", onclick: function () {
        if (fits) return;
        navigator.clipboard.writeText(draft.body).then(function () { notify("This draft is long, so its text was copied. Paste it into the email.", "success"); }, function () { notify("This draft is long. Copy its text into the email."); });
      } });
    }

    /* sending */
    async function send(textToSend) {
      var content = String(textToSend != null ? textToSend : S.input).trim();
      if ((!content && !S.pending.length) || S.streaming || S.uploading) return;
      if (!S.activeId) {
        try {
          var cr = await api("/api/v1/ai/conversations", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title: content.slice(0, 30) || "New Conversation" }) });
          if (!cr.ok) throw new Error(await failText(cr, "Server returned"));
          var made = await cr.json();
          S.activeId = made.id; S.convs = [made].concat(S.convs);
        } catch (e) { notify("Failed to start chat session: " + e.message); return; }
      }
      var convId = S.activeId, files = S.pending.slice();
      var pagePath = page.skip ? null : window.location.pathname;
      page.skip = false;
      S.input = ""; S.pending = [];
      if (inputEl) { inputEl.value = ""; autosize(); }
      S.messages.push({ id: "user-" + Date.now(), role: "user", content: content, files: files, created_at: new Date().toISOString() });
      S.streaming = true; S.streamText = ""; S.status = "";
      var ctl = new AbortController(); S.abort = ctl;
      var full = "", truncated = false, cards = [];
      renderMessages(true); renderInput(); paintPage();

      var line = function (raw) {
        var t = raw.trim();
        if (t.indexOf("data: ") !== 0) return;
        try {
          var p = JSON.parse(t.slice(6));
          if (p.status) { S.status = p.status; paintStream(); paintStatus(); }
          if (p.truncated) truncated = true;
          if (p.card && CARD_TITLES[p.card.kind]) cards.push(newCard(p.card));
          if (p.text) { full += p.text; S.streamText = full; paintStream(); }
          if (p.error) { full += "\n\n*[Error: " + p.error + "]*"; S.streamText = full; paintStream(); }
        } catch (e) { /* heartbeat or partial line */ }
      };
      try {
        var res = await api("/api/v1/ai/conversations/" + convId + "/messages", {
          method: "POST", headers: { "Content-Type": "application/json" }, signal: ctl.signal,
          body: JSON.stringify({ content: content, files: files, ai_estimate: S.estimate, page_path: pagePath, actions: o.actions ? Object.keys(savable()) : undefined }),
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
        S.messages.push({ id: "model-" + Date.now(), role: "model", content: full, files: [], cards: cards, truncated: truncated, created_at: new Date().toISOString() });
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
      if (page.prompts.length && !page.skip && !S.estimate) return page.prompts;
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

    // Table cells that hold a figure copy on click (unless the person is selecting text).
    function markFigures(node) {
      node.querySelectorAll("td").forEach(function (td) {
        var t = td.textContent.trim();
        if (t && t.length <= 28 && /\d/.test(t) && !/[a-z]{4,}/i.test(t)) { td.classList.add("pai-num-cell"); td.title = "Click to copy"; }
      });
    }
    function copyFigure(e) {
      var td = e.target.closest && e.target.closest("td.pai-num-cell");
      if (!td || String(window.getSelection && window.getSelection()).length) return;
      try { navigator.clipboard.writeText(td.textContent.trim()); } catch (err) { return; }
      td.classList.add("pai-copied");
      setTimeout(function () { td.classList.remove("pai-copied"); }, 900);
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
      else { content.innerHTML = renderFormatted(m.content); markFigures(content); }
      bubble.appendChild(content);
      (m.cards || []).forEach(function (c) { bubble.appendChild(cardNode(c)); });
      var last = isLast && !S.streaming, draft = m.role === "model" ? emailDraft(m.content) : null;
      if (draft || (m.role === "model" && last && (m.truncated || m.retryText))) {
        var fu = h("div", { class: "pai-msg-followup" });
        if (draft) fu.appendChild(emailButton(draft));
        if (last && m.truncated) fu.appendChild(h("button", { type: "button", class: "pai-followup-btn", text: "Continue", onclick: function () { send("Continue"); } }));
        if (last && m.retryText) fu.appendChild(h("button", { type: "button", class: "pai-followup-btn", text: "Retry", onclick: function () { send(m.retryText); } }));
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

    function renderChips() {
      if (!chipsEl) return;
      chipsEl.innerHTML = "";
      var list = promptsList();
      chipsEl.style.display = S.messages.length && !S.streaming && list.length ? "" : "none";
      list.forEach(function (qp) { chipsEl.appendChild(h("button", { type: "button", class: "pai-chip-mini", title: qp.prompt, text: qp.label, onclick: function () { send(qp.prompt); } })); });
    }
    function paintStatus() { if (statusEl) statusEl.textContent = S.streaming ? (S.status || T.working) : T.status; }

    function renderMessages(forceScroll) {
      renderChips(); paintStatus();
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
          renderFormatted(S.streamText) + '<span class="pai-cursor"></span>';
        markFigures(streamBody);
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

    // The box grows with the text up to about a third of the window, then scrolls inside itself.
    function autosize() {
      if (!inputEl) return;
      var max = Math.max(72, Math.min(isSheet() ? 140 : 220, Math.round((win ? win.clientHeight : 600) * 0.35)));
      inputEl.style.height = "auto";
      inputEl.style.height = Math.min(inputEl.scrollHeight, max) + "px";
      inputEl.style.overflowY = inputEl.scrollHeight > max ? "auto" : "hidden";
    }
    function paintProgress(item) {
      var bar = filesEl && filesEl.querySelector('[data-up="' + item.id + '"] .pai-up-bar');
      if (bar) bar.style.width = item.pct + "%";
    }
    function fileChip(name, thumb, extra, remove, cls) {
      var lead = thumb ? h("img", { class: "pai-pending-thumb", src: thumb, alt: "" }) : icon("file", 14);
      var chip = h("span", { class: "pai-pending-chip " + (cls || ""), title: name }, [lead, h("span", { class: "pai-pending-name", text: name })]);
      if (extra) chip.appendChild(extra);
      chip.appendChild(h("button", { type: "button", class: "pai-pending-chip-remove", title: "Remove", "aria-label": "Remove " + name, onclick: remove }, [icon("x", 12)]));
      return chip;
    }
    function renderFiles() {
      if (!filesEl) return;
      filesEl.innerHTML = "";
      S.pending.forEach(function (f, i) {
        filesEl.appendChild(fileChip(f.name, thumbs[f.s3_key || f.url], null, function () { S.pending.splice(i, 1); renderFiles(); renderInput(); }));
      });
      S.uploads.forEach(function (u) {
        var extra = u.error ? h("span", { class: "pai-up-err", text: u.error }) : h("span", { class: "pai-up-track" }, [h("span", { class: "pai-up-bar", style: { width: u.pct + "%" } })]);
        var chip = fileChip(u.name, u.thumb, extra, function () { if (u.xhr) u.xhr.abort(); else { S.uploads = S.uploads.filter(function (x) { return x !== u; }); renderFiles(); } }, u.error ? "error" : "uploading");
        chip.setAttribute("data-up", u.id);
        filesEl.appendChild(chip);
      });
      filesEl.style.display = filesEl.childNodes.length ? "" : "none";
    }

    var inputWrap = null, fileInput = null;
    function renderInput() {
      if (!inputWrap) return;
      inputWrap.innerHTML = "";
      filesEl = h("div", { class: "pai-pending-files" });
      inputWrap.appendChild(filesEl); renderFiles();
      inputEl = h("textarea", { class: "pai-textarea", placeholder: S.uploading ? T.uploading : T.placeholder, rows: "1" });
      inputEl.value = S.input; inputEl.disabled = S.streaming;
      inputEl.addEventListener("input", function () {
        S.input = inputEl.value; autosize();
        if (sendBtn) sendBtn.disabled = (!S.input.trim() && !S.pending.length) || S.uploading;
      });
      inputEl.addEventListener("keydown", function (e) { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); } });
      inputEl.addEventListener("paste", function (e) {
        var fs = Array.from((e.clipboardData && e.clipboardData.items) || []).filter(function (i) { return i.kind === "file"; }).map(function (i) { return i.getAsFile(); }).filter(Boolean);
        if (!fs.length) return;
        e.preventDefault();
        if (S.streaming) return;
        uploadFiles(fs.map(function (f, k) {
          if (f.name && f.name !== "image.png") return f;
          var ext = ((f.type || "image/png").split("/")[1] || "png").replace("jpeg", "jpg");
          return new File([f], "pasted-" + Date.now() + (k ? "-" + k : "") + "." + ext, { type: f.type });
        }));
      });
      var btns = h("div", { class: "pai-input-btns" });
      fileInput = h("input", { type: "file", multiple: true, style: { display: "none" }, accept: ".pdf,.step,.stp,.nc,.gcode,.png,.jpg,.jpeg,.webp" });
      fileInput.addEventListener("change", function () { var fs = Array.from(fileInput.files || []); fileInput.value = ""; uploadFiles(fs); });
      btns.appendChild(fileInput);
      btns.appendChild(h("button", { class: "pai-attach-btn", title: T.attachTitle, disabled: S.streaming, onclick: function () { fileInput.click(); } }, [icon("paperclip", 16)]));
      var sendBtn = null;
      if (S.streaming) btns.appendChild(h("button", { class: "pai-stop-btn", title: "Stop Generating", onclick: function () { if (S.abort) S.abort.abort(); } }, [icon("square", 14)]));
      else { sendBtn = h("button", { class: "pai-send-btn", title: S.uploading ? "Waiting for uploads" : "Send Message", disabled: (!S.input.trim() && !S.pending.length) || S.uploading, onclick: function () { send(); } }, [icon("send", 15)]); btns.appendChild(sendBtn); }
      inputWrap.appendChild(h("div", { class: "pai-input-box" }, [inputEl, btns]));
      autosize();
      var hint = h("div", { class: "pai-input-hint", style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: "8px" } }, [h("span", { text: T.hint })]);
      var tg = h("button", { type: "button", class: "pai-mode-toggle" + (S.estimate ? " active" : ""), title: T.estimateTitle, text: "AI Estimate: " + (S.estimate ? "ON" : "OFF") });
      tg.addEventListener("click", function () { S.estimate = !S.estimate; tg.className = "pai-mode-toggle" + (S.estimate ? " active" : ""); tg.textContent = "AI Estimate: " + (S.estimate ? "ON" : "OFF"); paintPage(); });
      hint.appendChild(tg);
      inputWrap.appendChild(hint);
    }

    function buildWindow() {
      var keep = S.input;
      if (ro) { ro.disconnect(); ro = null; }
      root.innerHTML = "";
      root.className = "pai-assistant-root" + (S.docked ? " with-drawer-docked" : "");
      menuEl = null;
      if (!S.enabled) { root.style.display = "none"; setPush(null); return; }
      root.style.display = "";
      if (!S.open) {
        var lb = h("div", {
          class: "pai-launcher-btn" + (S.docked ? " docked-to-drawer" : ""), title: (S.docked ? T.dockedLauncherTitle : T.launcherTitle) + " (" + shortcutLabel + ")",
          onclick: function () { open(); },
        }, [icon("bot", 28), h("span", { class: "pai-launcher-badge", text: "AI" }), h("span", { class: "pai-launcher-sparkle" }, [icon("sparkles", 14)])]);
        if (S.docked) lb.appendChild(h("div", { class: "pai-drawer-dock-tab" }, [icon("sparkles", 12, "#60a5fa"), h("span", { text: T.dockTab })]));
        root.appendChild(lb);
        applyLayout();
        return;
      }
      win = h("div", { class: "pai-chat-window" + (S.dragOver ? " drag-over" : "") });
      win.addEventListener("dragover", function (e) { e.preventDefault(); e.stopPropagation(); if (!S.dragOver) { S.dragOver = true; win.classList.add("drag-over"); dropOverlay(true); } });
      win.addEventListener("dragleave", function (e) { e.preventDefault(); e.stopPropagation(); if (!win.contains(e.relatedTarget)) { S.dragOver = false; win.classList.remove("drag-over"); dropOverlay(false); } });
      win.addEventListener("drop", async function (e) {
        e.preventDefault(); e.stopPropagation(); S.dragOver = false; win.classList.remove("drag-over"); dropOverlay(false);
        if (S.streaming) return;
        await uploadFiles((e.dataTransfer && e.dataTransfer.files) || []);
      });
      statusEl = h("span", { text: S.streaming ? (S.status || T.working) : T.status });
      var header = h("div", { class: "pai-header", title: "Drag to move · double-click to collapse" }, [
        h("div", { class: "pai-header-left" }, [
          h("div", { class: "pai-avatar" }, [icon("bot", 20)]),
          h("div", { class: "pai-title-wrap" }, [h("div", { class: "pai-title" }, [h("span", { text: T.name })]), h("div", { class: "pai-status" }, [h("span", { class: "pai-status-dot" }), statusEl])]),
        ]),
      ]);
      var menuBtn = h("button", { class: "pai-hdr-btn" + (S.menu ? " active" : ""), title: "Layout, size and see-through", "aria-label": "Layout and view options", onclick: function (e) { e.stopPropagation(); toggleMenu(); } }, [icon("layout", 15)]);
      var actions = h("div", { class: "pai-header-actions" }, [
        h("button", { class: "pai-hdr-btn pai-btn-history" + (S.sidebar ? " active" : ""), title: "Chat History", onclick: function () { S.sidebar = !S.sidebar; buildWindow(); } }, [icon("message", 16)]),
        h("button", { class: "pai-hdr-btn", title: "New Conversation", onclick: newChat }, [icon("plus", 16)]),
        menuBtn,
        h("button", { class: "pai-hdr-btn", title: S.min ? "Restore" : "Collapse to a bar", onclick: toggleMin }, [icon(S.min ? "maximize2" : "minus", 15)]),
        h("button", { class: "pai-hdr-btn", title: "Close to the launcher", onclick: close }, [icon("x", 16)]),
      ]);
      header.addEventListener("pointerdown", startDrag);
      header.addEventListener("dblclick", function (e) { if (!e.target.closest("button")) toggleMin(); });
      header.appendChild(actions);
      win.appendChild(header);

      var body = h("div", { class: "pai-body-wrapper" });
      if (S.sidebar) { sidebarEl = h("div", { class: "pai-history-sidebar" }); body.appendChild(sidebarEl); renderSidebar(); } else sidebarEl = null;
      scroller = h("div", { class: "pai-messages-scroll" });
      scroller.addEventListener("click", copyFigure);
      chipsEl = h("div", { class: "pai-chip-strip" });
      pageEl = h("div", { class: "pai-page-chip" });
      inputWrap = h("div", { class: "pai-input-area" });
      body.appendChild(h("div", { class: "pai-chat-main" }, [scroller, chipsEl, pageEl, inputWrap]));
      win.appendChild(body);
      ["n", "s", "e", "w", "ne", "nw", "se", "sw"].forEach(function (d) {
        var hd = h("div", { class: "pai-rz " + d });
        hd.addEventListener("pointerdown", function (e) { startResize(e, d); });
        win.appendChild(hd);
      });
      root.appendChild(win);
      if (window.ResizeObserver) {
        ro = new ResizeObserver(function () { win.classList.toggle("pai-narrow", win.clientWidth < 520); autosize(); });
        ro.observe(win);
      }
      S.input = keep;
      renderInput(); renderMessages(true); paintPage();
      if (S.menu) showMenu();
      applyLayout();
    }
    function dropOverlay(on) {
      var ex = win && win.querySelector(".pai-drop-overlay");
      if (on && !ex && win) win.insertBefore(h("div", { class: "pai-drop-overlay" }, [h("div", { text: T.dropText })]), win.firstChild);
      if (!on && ex) ex.remove();
    }

    /* layout menu: position, size presets, see-through */
    function toggleMenu() { S.menu = !S.menu; if (S.menu) showMenu(); else hideMenu(); }
    function hideMenu() {
      S.menu = false;
      if (menuEl) { menuEl.remove(); menuEl = null; }
      document.removeEventListener("pointerdown", outsideMenu, true);
      var b = win && win.querySelector(".pai-hdr-btn.active:not(.pai-btn-history)"); if (b) b.classList.remove("active");
    }
    function outsideMenu(e) { if (menuEl && !menuEl.contains(e.target) && !e.target.closest(".pai-header-actions")) hideMenu(); }
    function seg(label, ic, active, fn) {
      return h("button", { type: "button", class: "pai-seg" + (active ? " active" : ""), onclick: function () { fn(); showMenu(); } }, [icon(ic, 14), h("span", { text: label })]);
    }
    function showMenu() {
      if (!win) return;
      if (menuEl) menuEl.remove();
      S.menu = true;
      var vh = window.innerHeight;
      var slider = h("input", { type: "range", min: "35", max: "100", step: "5", value: String(Math.round(S.opacity * 100)), "aria-label": "Window opacity" });
      var pct = h("span", { class: "pai-menu-pct", text: Math.round(S.opacity * 100) + "%" });
      slider.addEventListener("input", function () { S.opacity = slider.value / 100; pct.textContent = slider.value + "%"; applyLayout(); });
      slider.addEventListener("change", saveState);
      menuEl = h("div", { class: "pai-menu", role: "dialog", "aria-label": "Layout options" }, [
        h("div", { class: "pai-menu-layout" }, [
          h("div", { class: "pai-menu-title", text: "Position" }),
          h("div", { class: "pai-menu-row" }, [
            seg("Float", "layout", !S.dock, function () { undock(); }),
            seg("Dock left", "panelLeft", S.dock === "left", function () { dockTo("left"); }),
            seg("Dock right", "panelRight", S.dock === "right", function () { dockTo("right"); }),
          ]),
          h("div", { class: "pai-menu-title", text: "Size" }),
          h("div", { class: "pai-menu-row" }, [
            seg("Compact", "minimize2", false, function () { preset(360, 520); }),
            seg("Wide", "maximize2", false, function () { preset(Math.min(760, window.innerWidth - 32), Math.min(720, vh - 32)); }),
            seg("Side panel", "panelRight", false, function () { S.geo = clampGeo(Object.assign({}, S.geo, { w: 440 })); dockTo("right"); }),
          ]),
        ]),
        h("div", { class: "pai-menu-sheet" }, [seg(S.expanded ? "Bottom sheet" : "Full screen", S.expanded ? "minimize2" : "maximize2", false, function () { S.expanded = !S.expanded; applyLayout(); })]),
        h("div", { class: "pai-menu-title", text: "See-through" }),
        h("div", { class: "pai-menu-opacity" }, [icon("eye", 14), slider, pct]),
        h("button", { type: "button", class: "pai-seg wide" + (S.peek ? " active" : ""), title: "Make the window faint and click-through so you can work on the page behind it; the header stays usable", onclick: function () { S.peek = !S.peek; applyLayout(); showMenu(); } }, [icon("eye", 14), h("span", { text: S.peek ? "Peek on: click to turn off" : "Peek: faint and click-through" })]),
        h("button", { type: "button", class: "pai-seg wide", onclick: function () { S.dock = null; S.geo = clampGeo(defaultGeo()); S.opacity = 1; S.peek = false; S.min = false; applyLayout(); saveState(); showMenu(); } }, [icon("refresh", 14), h("span", { text: "Reset layout" })]),
        h("div", { class: "pai-menu-hint", text: "Show or hide: " + shortcutLabel }),
      ]);
      win.appendChild(menuEl);
      document.addEventListener("pointerdown", outsideMenu, true);
      var b = win.querySelector(".pai-header-actions .pai-hdr-btn:nth-child(3)"); if (b) b.classList.add("active");
    }
    function undock() { S.dock = null; applyLayout(); saveState(); }
    function dockTo(side) { S.dock = side; S.min = false; applyLayout(); saveState(); }
    function preset(w, hh) {
      S.dock = null; S.min = false;
      var g = S.geo;
      S.geo = clampGeo({ w: w, h: hh, x: Math.min(g.x, window.innerWidth - w - 16), y: Math.min(g.y, window.innerHeight - hh - 16) });
      avoidDrawer(); applyLayout(); saveState();
    }
    function toggleMin() { S.min = !S.min; hideMenu(); buildWindow(); }

    /* dragging: free movement; a docked panel is lifted out when you pull its header */
    function startDrag(e) {
      if (isSheet() || (e.button != null && e.button !== 0)) return;
      if (e.target.closest("button") || e.target.closest("input") || e.target.closest("textarea")) return;
      var el = e.currentTarget, d = { mx: e.clientX, my: e.clientY, sx: S.geo.x, sy: S.geo.y, moved: false };
      try { el.setPointerCapture(e.pointerId); } catch (err) { /* older browsers */ }
      function move(ev) {
        var dx = ev.clientX - d.mx, dy = ev.clientY - d.my;
        if (!d.moved) {
          if (Math.hypot(dx, dy) < 5) return;
          d.moved = true;
          if (S.dock) { // pulled out of the dock: float it with the pointer on its header
            S.dock = null; d.sx = ev.clientX - S.geo.w / 2; d.sy = ev.clientY - 22; d.mx = ev.clientX; d.my = ev.clientY; dx = dy = 0;
            root.classList.add("pai-dragging");
          }
          root.classList.add("pai-dragging");
        }
        S.geo = clampGeo(Object.assign({}, S.geo, { x: d.sx + dx, y: d.sy + dy }));
        applyLayout();
      }
      function up() {
        el.removeEventListener("pointermove", move); el.removeEventListener("pointerup", up); el.removeEventListener("pointercancel", up);
        root.classList.remove("pai-dragging");
        if (d.moved) saveState();
      }
      el.addEventListener("pointermove", move); el.addEventListener("pointerup", up); el.addEventListener("pointercancel", up);
    }
    /* resizing from every edge and corner (a docked panel only from its inner edge) */
    function startResize(e, dir) {
      if (isSheet() || S.min) return;
      e.preventDefault(); e.stopPropagation();
      var el = e.currentTarget, g0 = Object.assign({}, S.geo), dock = S.dock, mx = e.clientX, my = e.clientY;
      try { el.setPointerCapture(e.pointerId); } catch (err) { /* older browsers */ }
      root.classList.add("pai-dragging");
      function move(ev) {
        var dx = ev.clientX - mx, dy = ev.clientY - my, g = Object.assign({}, g0), H = window.innerHeight;
        if (dir.indexOf("e") >= 0) g.w = g0.w + dx;
        if (dir.indexOf("w") >= 0) g.w = g0.w - dx;
        if (dir.indexOf("s") >= 0) g.h = g0.h + dy;
        if (dir.indexOf("n") >= 0) g.h = g0.h - dy;
        g.w = bound(g.w, MIN_W, maxW()); g.h = bound(g.h, Math.min(MIN_H, H - 16), Math.max(MIN_H, H - 16));
        if (dock) { S.geo = Object.assign({}, g0, { w: g.w }); applyLayout(); return; }
        if (dir.indexOf("w") >= 0) g.x = g0.x + g0.w - g.w;
        if (dir.indexOf("n") >= 0) g.y = g0.y + g0.h - g.h;
        S.geo = clampGeo(g); applyLayout();
      }
      function up() {
        el.removeEventListener("pointermove", move); el.removeEventListener("pointerup", up); el.removeEventListener("pointercancel", up);
        root.classList.remove("pai-dragging"); saveState();
      }
      el.addEventListener("pointermove", move); el.addEventListener("pointerup", up); el.addEventListener("pointercancel", up);
    }

    /* public controls */
    async function open(opts) {
      if (!S.enabled) return;
      S.open = true; S.min = false;
      avoidDrawer();
      if (opts && opts.prompt) S.input = opts.prompt;
      buildWindow();
      syncPage();
      try { await ensureLibs(); S.libsReady = true; } catch (e) { console.warn(e.message); }
      renderMessages(true);
      if (!S.loadedConvs) await loadConversations();
      if (inputEl && opts && opts.prompt) { autosize(); inputEl.focus(); }
    }
    function close() { hideMenu(); S.open = false; buildWindow(); }
    function setEnabled(v) { S.enabled = Boolean(v); if (!S.enabled) S.open = false; buildWindow(); }
    function setDocked(v) {
      v = Boolean(v);
      if (v === S.docked) return;
      S.docked = v;
      avoidDrawer();
      var keepScroll = scroller ? scroller.scrollTop : 0;
      buildWindow();
      if (scroller) scroller.scrollTop = keepScroll;
    }
    /* keyboard: show or hide from anywhere on the page */
    var shortcutLabel = "Alt+Shift+P";
    function onKey(e) {
      if (!S.enabled || !e.altKey || !e.shiftKey || e.ctrlKey || e.metaKey) return;
      if (e.code !== "KeyP" && String(e.key).toLowerCase() !== "p") return;
      e.preventDefault();
      if (S.open) close(); else open();
    }
    document.addEventListener("keydown", onKey);
    function destroy() {
      if (S.abort) S.abort.abort();
      clearInterval(pageTimer);
      window.removeEventListener("resize", fitToViewport); document.removeEventListener("keydown", onKey);
      document.removeEventListener("pointerdown", outsideMenu, true);
      if (ro) ro.disconnect();
      setPush(null);
      root.remove();
    }

    ensureLibs().then(function () { S.libsReady = true; }).catch(function (e) { console.warn(e.message); });
    loadState();
    buildWindow();
    return {
      open: open, close: close, toggle: function () { return S.open ? close() : open(); },
      setEnabled: setEnabled, setDocked: setDocked, setPrompts: function (p) { S.prompts = p; if (S.open) renderMessages(); },
      isOpen: function () { return S.open; }, destroy: destroy,
    };
  }

  window.PreciAssistant = { version: VERSION, mount: mount };
})();
