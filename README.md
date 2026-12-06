# almas-portfolio

Personal website of **Almas Magrupov** (Information Systems, KBTU). Static, three languages (Kazakh, Russian, English), responsive, no tracking.

Built as TSIS #01 for the Software Engineering course with AI assistance (Claude). The full engineering report (requirements, design, tests, AI log) is submitted separately.

## Run locally

No build step. Any static server works:

```bash
python3 -m http.server 8765
# open http://localhost:8765/index.html?lang=kk
```

Opening `index.html` straight from disk will show English only, because the browser blocks `fetch` of the translation files from `file://`.

## Structure

```
index.html        single-page site (sections 01–07)
privacy.html      privacy statement
css/fonts.css     @font-face for self-hosted Onest
css/style.css     all styles (CSS variables, one stylesheet)
js/app.js         language switching, menu, marquee, reveal, email button
i18n/{kk,ru,en}.json   all visible text, page titles and meta descriptions
img/              WebP photos (EXIF/GPS removed)
fonts/            Onest woff2 files + SIL OFL licence
```

## How languages work

Every translatable element has `data-i18n="key"`; attributes use `data-i18n-attr="alt:key"`. `js/app.js` loads `i18n/<lang>.json`, replaces the text, sets `<html lang>`, the page title and the meta description, and stores the choice in `localStorage` and `?lang=`. The English text in the HTML is the fallback if the JSON cannot be loaded.

To change text: edit the JSON files (all three, same keys). If the English text changes, update the English fallback in the HTML as well.

## Deploy (InfinityFree)

Upload the contents of this repository (without `.git`) to the `htdocs` folder via File Manager or FTP. Use the HTTPS URL of the free subdomain.

## Credits and licences

| Item | Source | Licence |
| --- | --- | --- |
| Onest font | [simpals/onest](https://github.com/simpals/onest), via the `@fontsource/onest` npm package | SIL Open Font License 1.1 (`fonts/OFL-Onest.txt`) |
| Photographs | Almas Magrupov (own photos) | All rights reserved by the author |
| Code and text | Almas Magrupov, generated with AI assistance and reviewed by the author | — |

No third-party scripts, icons or analytics are used.
