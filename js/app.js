/* Personal site — language switching, menu, marquee, reveal.
   No third-party code. Translations live in /i18n/<lang>.json. */
(function () {
  "use strict";

  var SUPPORTED = ["kk", "ru", "en"];
  var STORE_KEY = "lang";
  var root = document.documentElement;
  root.classList.add("js");

  /* ---------- language ---------- */
  function readStored() {
    try { return window.localStorage.getItem(STORE_KEY); } catch (e) { return null; }
  }
  function writeStored(lang) {
    try { window.localStorage.setItem(STORE_KEY, lang); } catch (e) { /* storage may be blocked */ }
  }
  function pickInitialLang() {
    var fromUrl = new URLSearchParams(window.location.search).get("lang");
    if (SUPPORTED.indexOf(fromUrl) !== -1) return fromUrl;
    var stored = readStored();
    if (SUPPORTED.indexOf(stored) !== -1) return stored;
    var nav = (navigator.language || "en").slice(0, 2).toLowerCase();
    return SUPPORTED.indexOf(nav) !== -1 ? nav : "en";
  }

  var cache = {};
  var currentDict = {};
  function loadDict(lang) {
    if (cache[lang]) return Promise.resolve(cache[lang]);
    return fetch("i18n/" + lang + ".json", { credentials: "same-origin" })
      .then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      })
      .then(function (d) { cache[lang] = d; return d; });
  }

  function apply(dict, lang) {
    currentDict = dict;
    root.setAttribute("lang", lang);
    document.querySelectorAll("[data-i18n]").forEach(function (el) {
      var v = dict[el.getAttribute("data-i18n")];
      if (typeof v === "string") el.textContent = v;
    });
    document.querySelectorAll("[data-i18n-attr]").forEach(function (el) {
      el.getAttribute("data-i18n-attr").split(";").forEach(function (pair) {
        var p = pair.split(":");
        var v = dict[p[1]];
        if (p.length === 2 && typeof v === "string") el.setAttribute(p[0], v);
      });
    });
    var tk = root.getAttribute("data-title-key");
    if (tk && dict[tk]) document.title = dict[tk];
    var dk = root.getAttribute("data-desc-key");
    var meta = document.querySelector('meta[name="description"]');
    if (dk && meta && dict[dk]) meta.setAttribute("content", dict[dk]);
    document.querySelectorAll(".lang button").forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.getAttribute("data-lang") === lang));
    });
    document.querySelectorAll("a[data-keep-lang]").forEach(function (a) {
      var base = a.getAttribute("data-keep-lang");
      a.setAttribute("href", base + "?lang=" + lang);
    });
    buildMarquee(dict["hero.marquee"]);
  }

  function setLang(lang, persist) {
    if (SUPPORTED.indexOf(lang) === -1) lang = "en";
    return loadDict(lang)
      .then(function (d) {
        apply(d, lang);
        if (persist) {
          writeStored(lang);
          try {
            var u = new URL(window.location.href);
            u.searchParams.set("lang", lang);
            window.history.replaceState(null, "", u.pathname + u.search + u.hash);
          } catch (e) { /* ignore */ }
        }
      })
      .catch(function () {
        /* Graceful failure: the page keeps its built-in English text. */
        var note = document.getElementById("i18n-error");
        if (note) note.hidden = false;
      });
  }

  /* ---------- marquee ---------- */
  function buildMarquee(text) {
    var track = document.querySelector(".marquee-track");
    if (!track || !text) return;
    track.textContent = "";
    for (var i = 0; i < 8; i++) {
      var s = document.createElement("span");
      s.textContent = text;
      track.appendChild(s);
    }
  }

  /* ---------- menu ---------- */
  var btn = document.getElementById("menu-btn");
  var menu = document.getElementById("menu");
  var scrim = document.getElementById("scrim");
  function menuOpen(open) {
    if (!menu || !btn) return;
    root.classList.toggle("menu-open", open);
    btn.setAttribute("aria-expanded", String(open));
    if (open) { menu.removeAttribute("inert"); } else { menu.setAttribute("inert", ""); }
    document.body.style.overflow = open ? "hidden" : "";
    if (open) {
      var first = menu.querySelector("a, button");
      if (first) window.setTimeout(function () { first.focus(); }, 80);
    } else {
      btn.focus();
    }
  }
  if (btn && menu) {
    menu.setAttribute("inert", "");
    btn.addEventListener("click", function () { menuOpen(btn.getAttribute("aria-expanded") !== "true"); });
    if (scrim) scrim.addEventListener("click", function () { menuOpen(false); });
    var closeBtn = menu.querySelector(".close");
    if (closeBtn) closeBtn.addEventListener("click", function () { menuOpen(false); });
    menu.querySelectorAll("a").forEach(function (a) {
      a.addEventListener("click", function () {
        root.classList.remove("menu-open");
        btn.setAttribute("aria-expanded", "false");
        menu.setAttribute("inert", "");
        document.body.style.overflow = "";
      });
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && root.classList.contains("menu-open")) menuOpen(false);
    });
  }

  /* ---------- language buttons ---------- */
  document.querySelectorAll(".lang button").forEach(function (b) {
    b.addEventListener("click", function () { setLang(b.getAttribute("data-lang"), true); });
  });

  /* ---------- contact (the address is assembled on click, never printed in the HTML) ---------- */
  var mail = document.getElementById("mail-btn");
  if (mail) {
    mail.addEventListener("click", function () {
      var parts = ["magrupovalmas06", "gmail.com"];
      var addr = parts[0] + "@" + parts[1];
      var box = document.getElementById("mail-reveal");
      document.getElementById("mail-addr").textContent = addr;
      document.getElementById("mail-gmail").setAttribute("href", "https://mail.google.com/mail/?view=cm&fs=1&to=" + encodeURIComponent(addr));
      document.getElementById("mail-app").setAttribute("href", "mailto:" + addr);
      box.hidden = false;
      var copy = document.getElementById("mail-copy");
      copy.onclick = function () {
        var status = document.getElementById("mail-status");
        function done() { status.textContent = currentDict["contact.copied"] || ""; }
        try {
          navigator.clipboard.writeText(addr).then(done, function () { selectText(); });
        } catch (e) { selectText(); }
      };
      function selectText() {
        var r = document.createRange();
        r.selectNodeContents(document.getElementById("mail-addr"));
        var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r);
      }
      box.scrollIntoView({ block: "nearest" });
    });
  }

  /* ---------- reveal on scroll ---------- */
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var items = document.querySelectorAll(".reveal");
  if (reduce || !("IntersectionObserver" in window)) {
    items.forEach(function (el) { el.classList.add("in"); });
  } else {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.05 });
    items.forEach(function (el) { io.observe(el); });
  }

  setLang(pickInitialLang(), false);
})();
