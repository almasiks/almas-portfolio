#!/usr/bin/env python3
"""Automated checks for the personal site (Playwright + axe-core).
Usage: python3 -m http.server 8765 &   then   python3 tests/run_tests.py [BASE_URL] [path/to/axe.min.js]
Writes tests/results.json and prints a table. Exit code 1 if any test fails."""
import json, sys, re, pathlib
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8765"
AXE = sys.argv[2] if len(sys.argv) > 2 else None
ROOT = pathlib.Path(__file__).resolve().parent.parent
results = []

def rec(tid, name, ok, detail=""):
    results.append({"id": tid, "name": name, "result": "PASS" if ok else "FAIL", "detail": detail})

SECTIONS = ["education", "subjects", "projects", "achievements", "interests", "plans", "contact"]

with sync_playwright() as p:
    br = p.chromium.launch()
    page = br.new_page(viewport={"width": 1440, "height": 900})
    console = []
    page.on("console", lambda m: console.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: console.append(str(e)))
    failed_req = []
    page.on("requestfailed", lambda r: failed_req.append(r.url))
    page.on("response", lambda r: failed_req.append(r.url) if r.status >= 400 else None)

    # T01 navigation: every menu link points to an existing section and scrolls there
    page.goto(f"{BASE}/index.html?lang=en"); page.wait_for_timeout(800)
    bad = []
    for sid in SECTIONS:
        page.click("#menu-btn"); page.wait_for_timeout(700)
        page.click(f'#menu a[href="#{sid}"]'); page.wait_for_timeout(900)
        top = page.evaluate(f"document.getElementById('{sid}').getBoundingClientRect().top")
        if not (-50 < top < 400): bad.append((sid, top))
    rec("T01", "Menu navigation reaches all 7 sections", not bad, str(bad) if bad else "7/7 sections reached")

    # T02 language switching changes text, html lang and title
    exp = {"kk": "Алмас Магрупов", "ru": "Алмас Магрупов", "en": "Almas Magrupov"}
    out = []
    for lg in ("kk", "ru", "en"):
        page.click(f'.lang button[data-lang="{lg}"]'); page.wait_for_timeout(500)
        h = page.inner_text(".sr-only#hero-t") if False else page.evaluate("document.getElementById('hero-t').textContent")
        out.append((lg, page.evaluate("document.documentElement.lang") == lg, page.title() != "" and h == exp[lg]))
    rec("T02", "Three-language switching (text, <html lang>, title)", all(a and b for _, a, b in out), str(out))

    # T03 persistence across reload and across pages
    page.click('.lang button[data-lang="kk"]'); page.wait_for_timeout(400)
    page.goto(f"{BASE}/index.html"); page.wait_for_timeout(600)
    kept_reload = page.evaluate("document.documentElement.lang") == "kk"
    page.goto(f"{BASE}/privacy.html"); page.wait_for_timeout(600)
    kept_page = page.evaluate("document.documentElement.lang") == "kk"
    rec("T03", "Chosen language is remembered (reload + other page)", kept_reload and kept_page, f"reload={kept_reload}, privacy page={kept_page}")

    # T04 responsive: no horizontal scroll
    widths = {}
    for w in (360, 390, 768, 1024, 1440, 1920):
        pg = br.new_page(viewport={"width": w, "height": 800}); pg.goto(f"{BASE}/index.html?lang=ru"); pg.wait_for_timeout(500)
        widths[w] = pg.evaluate("document.documentElement.scrollWidth") <= w
        pg.close()
    rec("T04", "No horizontal scroll at 360–1920 px", all(widths.values()), str(widths))

    # T05 links
    page.goto(f"{BASE}/index.html?lang=en"); page.wait_for_timeout(500)
    anchors = page.evaluate("""[...document.querySelectorAll('a[href]')].map(a=>({h:a.getAttribute('href'),t:a.target,r:a.rel}))""")
    broken = [a["h"] for a in anchors if a["h"].startswith("#") and a["h"] != "#top" and not page.evaluate(f"!!document.querySelector('{a['h']}')")]
    ext_bad = [a["h"] for a in anchors if a["h"].startswith("http") and "noopener" not in a["r"]]
    local = [a["h"].split("?")[0] for a in anchors if a["h"].endswith(".html") or ".html?" in a["h"]]
    missing = [l for l in set(local) if not (ROOT / l).exists()]
    rec("T05", "Links: anchors resolve, external links use rel=noopener, local pages exist", not (broken or ext_bad or missing), f"{len(anchors)} links; broken={broken}, noopener-missing={ext_bad}, missing={missing}")

    # T06 images
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)"); page.wait_for_timeout(1200)
    imgs = page.evaluate("""[...document.images].map(i=>({s:i.getAttribute('src'),alt:i.getAttribute('alt'),w:i.naturalWidth}))""")
    bad_img = [i for i in imgs if not i["alt"] or i["w"] == 0]
    rec("T06", "All images load and have alt text", not bad_img, f"{len(imgs)} images; problems={bad_img}")

    # T07 privacy of contact data
    blob = "".join((ROOT / f).read_text(encoding="utf-8") for f in ["index.html", "privacy.html", "i18n/en.json", "i18n/ru.json", "i18n/kk.json"])
    phone = re.search(r"\+?\s?[78][\s(-]*7\d\d[\s)-]*\d{3}[\s-]*\d{2}[\s-]*\d{2}", blob)
    mail_plain = bool(re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", blob, re.I))
    page.goto(f"{BASE}/index.html?lang=en"); page.wait_for_timeout(500)
    dom_has_mail = page.evaluate("document.documentElement.outerHTML.includes('@') && /[\\w.]+@[\\w.]+\\.[a-z]{2,}/i.test(document.documentElement.outerHTML)")
    btn = page.locator("#mail-btn").count() == 1
    ok = not phone and not mail_plain and not dom_has_mail and btn
    rec("T07", "No phone number or plain-text email in HTML, JSON or rendered DOM; contact button present", ok, f"phone_match={bool(phone)}, email_in_source={mail_plain}, email_in_DOM={dom_has_mail}, button={btn}")

    # T08 accessibility structure + keyboard
    page.goto(f"{BASE}/index.html?lang=en"); page.wait_for_timeout(600)
    h1 = page.locator("h1").count(); landmarks = page.evaluate("[!!document.querySelector('header'),!!document.querySelector('main'),!!document.querySelector('footer'),!!document.querySelector('nav')]")
    page.keyboard.press("Tab"); first = page.evaluate("document.activeElement.className")
    page.focus("#menu-btn"); page.keyboard.press("Enter"); page.wait_for_timeout(700)
    opened = page.evaluate("document.getElementById('menu-btn').getAttribute('aria-expanded')") == "true"
    page.keyboard.press("Escape"); page.wait_for_timeout(700)
    closed = page.evaluate("document.getElementById('menu-btn').getAttribute('aria-expanded')") == "false"
    rec("T08", "Accessibility structure and keyboard: one h1, landmarks, skip link first, menu opens/closes with keyboard", h1 == 1 and all(landmarks) and first == "skip" and opened and closed, f"h1={h1}, landmarks={landmarks}, first tab stop='{first}', open={opened}, esc-close={closed}")

    # T09 axe-core automated accessibility audit (3 languages)
    if AXE:
        axe_src = open(AXE, encoding="utf-8").read(); viol = {}
        for lg in ("en", "ru", "kk"):
            page.goto(f"{BASE}/index.html?lang={lg}"); page.wait_for_timeout(600)
            page.evaluate("document.querySelectorAll('.reveal').forEach(e=>e.classList.add('in'))"); page.wait_for_timeout(1200)
            page.add_script_tag(content=axe_src)
            r = page.evaluate("axe.run(document,{runOnly:['wcag2a','wcag2aa','wcag21aa']}).then(r=>r.violations.map(v=>v.id+':'+v.nodes.length))")
            viol[lg] = r
        rec("T09", "axe-core WCAG 2.1 A/AA audit (EN, RU, KK)", all(not v for v in viol.values()), str(viol))

    # T10 translation completeness
    d = {l: json.load(open(ROOT / f"i18n/{l}.json", encoding="utf-8")) for l in ("en", "ru", "kk")}
    same = set(d["en"]) == set(d["ru"]) == set(d["kk"])
    allowed_same = {"nav.github", "p1.n", "p2.n", "hero.h1"}
    untranslated = [k for k in d["en"] if k not in allowed_same and (d["kk"][k] == d["en"][k] or d["ru"][k] == d["en"][k]) and re.search("[A-Za-z]{4}", d["en"][k]) and not k.startswith(("sub.", "nav.github"))]
    empty = [(l, k) for l in d for k, v in d[l].items() if not v.strip()]
    rec("T10", "Translation files: same keys, none empty, none left in English", same and not empty and not untranslated, f"keys={len(d['en'])}, same_keys={same}, empty={empty}, identical_to_EN={untranslated}")

    # T11 Kazakh and Cyrillic glyphs rendered by the self-hosted font
    page.goto(f"{BASE}/index.html?lang=kk"); page.wait_for_timeout(1500)
    glyph = page.evaluate("""async()=>{await document.fonts.ready;const L='әғқңөұүһіӘҒҚҢӨҰҮҺІ';const r={};for(const w of [400,700]){r[w]=[...L].every(c=>document.fonts.check(w+' 20px Onest',c));}
      const loaded=[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.weight+' '+f.unicodeRange.slice(0,12));return {r,loaded:loaded.length}}""")
    rec("T11", "Kazakh letters render with the self-hosted font", all(glyph["r"].values()) and glyph["loaded"] > 0, str(glyph))

    # T12 error handling: translations blocked -> page still readable in English + status note
    pg = br.new_page(viewport={"width": 1280, "height": 800})
    pg.route("**/i18n/kk.json", lambda r: r.abort())
    pg.goto(f"{BASE}/index.html?lang=kk"); pg.wait_for_timeout(1200)
    still = "Almas" in pg.evaluate("document.getElementById('hero-t').textContent") and pg.evaluate("document.querySelectorAll('.subjects li').length") == 12
    note = pg.evaluate("!document.getElementById('i18n-error').hidden")
    rec("T12", "Graceful failure when a translation file cannot load", still and note, f"English fallback kept={still}, status message shown={note}")
    pg.close()

    # T13 reduced motion
    pg = br.new_page(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
    pg.goto(f"{BASE}/index.html?lang=en"); pg.wait_for_timeout(600)
    anim = pg.evaluate("getComputedStyle(document.querySelector('.marquee-track')).animationName")
    vis = pg.evaluate("[...document.querySelectorAll('.reveal')].every(e=>getComputedStyle(e).opacity==='1')")
    rec("T13", "prefers-reduced-motion disables marquee and reveal animations", anim == "none" and vis, f"marquee animation={anim}, all content visible={vis}")
    pg.close()

    # T14 privacy page
    page.goto(f"{BASE}/privacy.html?lang=ru"); page.wait_for_timeout(700)
    t = page.evaluate("document.title"); li = page.locator("main li").count()
    back = page.get_attribute("a.back", "href")
    rec("T14", "Privacy page: localized, 6 statements, back link keeps language", "конфиденциальности" in t and li == 6 and back.endswith("lang=ru"), f"title='{t}', items={li}, back={back}")

    # T15 performance: initial transfer size (home, desktop)
    pg = br.new_page(viewport={"width": 1440, "height": 900}); total = [0]
    pg.on("response", lambda r: total.__setitem__(0, total[0] + len(r.body() or b"")) if r.status == 200 else None)
    pg.goto(f"{BASE}/index.html?lang=ru", wait_until="networkidle"); pg.wait_for_timeout(500)
    rec("T15", "Initial page weight under 1 MB (lazy images excluded)", total[0] < 1_000_000, f"{total[0]/1024:.0f} KB")
    pg.close()

    # T16 console + network health over the whole run
    rec("T16", "No console errors and no failed/4xx requests during the run", not console and not failed_req, f"console={console}, requests={failed_req}")

    # T17 mobile menu usability at 360 px
    pg = br.new_page(viewport={"width": 360, "height": 740}, has_touch=True); pg.goto(f"{BASE}/index.html?lang=en"); pg.wait_for_timeout(600)
    pg.tap("#menu-btn"); pg.wait_for_timeout(800)
    vis = pg.evaluate("getComputedStyle(document.getElementById('menu')).visibility") == "visible"
    pg.tap('#menu a[href="#contact"]'); pg.wait_for_timeout(1000)
    closed = pg.evaluate("document.getElementById('menu-btn').getAttribute('aria-expanded')") == "false"
    pos = pg.evaluate("document.getElementById(\"contact\").getBoundingClientRect().top")  # last section cannot reach the very top of a short page
    rec("T17", "Mobile (360 px): menu opens by tap, link navigates and closes it", vis and closed and 0 <= pos < 740, f"visible={vis}, closed_after_tap={closed}, contact_top={pos:.0f}")
    pg.close()
    # T18 contact: button reveals the address with copy / Gmail / mail-app options
    pg = br.new_page(viewport={"width": 1280, "height": 800}); pg.goto(f"{BASE}/index.html?lang=ru"); pg.wait_for_timeout(600)
    hidden_before = pg.evaluate("document.getElementById('mail-reveal').hidden")
    pg.click("#mail-btn"); pg.wait_for_timeout(300)
    shown = not pg.evaluate("document.getElementById('mail-reveal').hidden")
    addr = pg.inner_text("#mail-addr")
    gm = pg.get_attribute("#mail-gmail", "href"); app = pg.get_attribute("#mail-app", "href")
    ok18 = hidden_before and shown and re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]+", addr) and gm.startswith("https://mail.google.com/") and app.startswith("mailto:")
    rec("T18", "Contact: click reveals address with Gmail / mail-app / copy options (hidden before click)", bool(ok18), f"hidden_before={hidden_before}, shown={shown}, gmail_link_ok={gm.startswith('https://mail.google.com/')}, mailto_ok={app.startswith('mailto:')}")
    pg.close()
    # T19 content: education facts and subject count in every language
    miss = {}
    for lg, needle in (("en", "Information Systems"), ("ru", "информационные системы"), ("kk", "ақпараттық жүйелер")):
        pg = br.new_page(viewport={"width": 1280, "height": 800}); pg.goto(f"{BASE}/index.html?lang={lg}"); pg.wait_for_timeout(700)
        edu = pg.inner_text("#education").lower(); n = pg.locator("#subjects li").count()
        miss[lg] = {"kbtu": "kbtu" in edu, "major": needle.lower() in edu, "school113": "113" in edu, "subjects": n}
        pg.close()
    rec("T19", "Education shows KBTU, major and school 113; at least 10 subjects (EN, RU, KK)", all(v["kbtu"] and v["major"] and v["school113"] and v["subjects"] >= 10 for v in miss.values()), str(miss))

    # T20 projects: description, stack, and a link or an explicit "no public demo" note
    pg = br.new_page(viewport={"width": 1280, "height": 800}); pg.goto(f"{BASE}/index.html?lang=en"); pg.wait_for_timeout(700)
    rows = pg.evaluate("[...document.querySelectorAll('#projects .rows .row')].map(r=>({h:r.querySelector('h3').textContent,stack:!!r.querySelector('.stack'),desc:r.innerText.length>120,link:!!r.querySelector('a[href^=http]'),note:/no public demo/i.test(r.innerText)}))")
    rec("T20", "Projects: each has description, stack and a working link or a 'no public demo' note", len(rows) == 2 and all(r["stack"] and r["desc"] and (r["link"] or r["note"]) for r in rows), str(rows))
    pg.close()

    # T21 no third-party requests (privacy / NFR-05)
    pg = br.new_page(viewport={"width": 1280, "height": 800}); hosts = set()
    pg.on("request", lambda r: hosts.add(re.sub(r"^https?://([^/]+).*", r"\1", r.url)) if r.url.startswith("http") else None)
    pg.goto(f"{BASE}/index.html?lang=kk", wait_until="networkidle"); pg.evaluate("window.scrollTo(0, document.body.scrollHeight)"); pg.wait_for_timeout(1500)
    rec("T21", "Every request goes to the site's own origin (no third-party scripts, fonts or trackers)", len(hosts) == 1, f"hosts={sorted(hosts)}")
    pg.close()
    br.close()

json.dump(results, open(ROOT / "tests" / "results.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
for r in results: print(r["id"], r["result"], "|", r["name"], "|", r["detail"][:230])
sys.exit(1 if any(r["result"] == "FAIL" for r in results) else 0)
