# AGENTS.md

Instructions for AI coding assistants working in this repository.

## Scope

Static personal website of Almas Magrupov in Kazakh (kk), Russian (ru) and English (en). Plain HTML, CSS and JavaScript. No framework, no build step, no backend, no login. Hosted on InfinityFree (static files only).

## Commands

- Serve locally: `python3 -m http.server 8765`, then open `http://localhost:8765/index.html?lang=ru`.
- Validate translations: every key in `i18n/en.json` must exist in `i18n/ru.json` and `i18n/kk.json`.

## Conventions

- Semantic HTML: one `<h1>` per page, `<section aria-labelledby>`, landmarks, real `<button>` and `<a>`.
- All visible text, `alt` text, `aria-label` values, page titles and meta descriptions go through `data-i18n` / `data-i18n-attr` and `i18n/*.json`. Never hard-code a user-visible string in `js/app.js`.
- One stylesheet (`css/style.css`) using CSS variables. No CSS framework.
- No third-party scripts, fonts, trackers or CDNs. Fonts are self-hosted.
- Respect `prefers-reduced-motion`.
- Keep the code small: remove unused CSS, JS and files.

## Privacy rules (must not be broken)

- Never publish the phone number, home address, grades, documents or ID numbers.
- The email address must not appear as plain text in HTML or JSON; it is assembled in `js/app.js` on click.
- Photos must have EXIF/GPS metadata removed before they are committed.
- Do not invent achievements, links or demos. A project link is added only if it is real.

## Acceptance criteria (summary)

- Language can be switched from every page, the page stays the same, and the choice is remembered.
- Kazakh letters (ә ғ қ ң ө ұ ү һ і) render correctly.
- No horizontal scroll from 360 px to 1920 px; the menu works by keyboard (Esc closes).
- Contrast at least 4.5:1 for text; visible focus outline.
- No console errors; no missing assets over HTTPS.
