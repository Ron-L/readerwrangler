# Plan — "A new logo that reads at icon size" (TODO id 20261228-2010)

> **Decided at the check-in (Ron, 2026-12-29 — these win over the plan below):**
> 1. **The phone task's item 3** ("tell the home-screen installs apart") moves into this task whole; the rest of "Phone:
>    show which test build is running" stays where it is ("agree").
> 2. **Production's title bar: pale blue in both places** (the page and the install file) — today's look ("agree").
> 3. **The LOCAL band:** the word from 48 px up; at 16 and 32 px a plain yellow stripe ("agree").
> 4. **The social picture:** pale blue, today's words cut pixel-exact, the new art on the left ("agree").
> 5. **A DEV mark in the computer's header on the dev site,** same style as LOCAL ("agree").
> 6. **No large orange backgrounds** (Ron: "too ugly… moves it too far from Prod-Remote"): orange is for banners and
>    BORDERS. The four sets, revised and agreed ("yes"):
>
>    | | Prod, remote | Dev, remote | Prod, local | Dev, local |
>    |---|---|---|---|---|
>    | Icon tile | navy | navy, **orange frame** | navy | navy, **orange frame** |
>    | Banner on the icon | none | **DEV** (orange) | **LOCAL** (yellow) | **LOCAL** (yellow) |
>    | Name under the icon | ReaderWrangler | RW DEV | RW LOCAL | RW DEV LOCAL |
>    | Phone title bar | pale blue | **light peach** | pale blue | **light peach** |
>    | App header | as today | **orange line + DEV mark** | LOCAL mark (today) | **orange line** + LOCAL · CONTRIBUTOR (today) |
>    | Tab title | ReaderWrangler | DEV · ReaderWrangler | LOCAL · ReaderWrangler | DEV LOCAL · ReaderWrangler |
>
>    On Android's masked icons the orange frame becomes a ring just inside the always-visible circle (the tile's edges
>    are cropped there). The planner's own choices stand (two local apps with their own ids; production and dev keep
>    theirs; the Start-menu shortcut takes the DEV LOCAL icon; one transparent logo).
> 7. **The art:** version E (six books), Ron's final pick pending his overnight look — the generator makes swapping it
>    one line. The rope-colour test (lighter hemp, mid-brown outline) is shown on navy AND under the orange frame.

Read-only planning (HOW-WE-WORK rule 7, phase 1), 2026-12-29 10:26–10:40 (14 min of the 40). Nothing changed in any repository. Probes
(hidden Chrome, Pillow) in the scratchpad `probe/` folder.

## 0. Measured today (the facts the plan stands on)

1. **E fits the maskable safe circle at 86 % of its present size.** Rendered `logo-e-navy.svg` at 512: artwork spans
   87.9 % × 79.7 % of the tile, centred; its farthest pixel is 46.7 % of the size from the centre; the safe circle is
   40 %. So the maskable version draws the same art at ×0.857 (about 75 % of the tile wide) — still large.
2. **Contrast of the rope on each tile** (WCAG ratio): on navy `#1f3a5b` the hemp body is 4.9:1 but the dark outline
   `#4a3420` is **1.01:1 — invisible** (confirms the task's note). On the dev orange `#ea580c` it flips: hemp body
   **1.5:1 (nearly vanishes)**, outline 3.3:1, pale books 3.1:1. On safety orange `#ff6700` the hemp is 1.2:1. The rope
   test must therefore be run on the orange tile too, not only on navy.
3. **The four environment cues, prototyped** (prod / orange dev / LOCAL band / both, at 192–16 px): orange reads at
   every size; a yellow LOCAL band reads as a band at 16 px but its **letters are a smear below 48 px**.
4. **Chrome follows a manifest link changed by a script early in the page.** Probe page linked `a.json`; an inline
   script right after it set `b.json`. Chrome fetched **only `b.json`** (never `a.json`); DevTools' protocol
   (`Page.getAppManifest`) reported b.json with no errors; `Page.getAppId` gave the id b.json declared; installability's
   only complaint was the headless "incognito". **The same for favicons**: the page linked `p.png`, the script swapped
   to `d.png` — Chrome requested only `d.png`. Both are therefore testable in tier 2.
5. **An `id` resolves against the site's root, not the folder**: `"id": "app.html?dev"` became
   `http://127.0.0.1:…/app.html?dev`, and Chrome's recommended id was `/app.html`. So the dev site's manifest needs
   `"id": "/readerwranglerdev/readerwrangler.html"` to keep the identity its installs have today.
6. **The social picture's words can be kept pixel for pixel.** `og-image.png` (1200×630): pale blue `#dbeafe`
   background; left, today's blue rope lasso with the open book, its long S-shaped tail running down to the bottom
   middle; right, "ReaderWrangler" in a dark navy serif with a soft drop shadow, under it "YOUR BOOKS, YOUR ORDER" in a
   thin, widely letter-spaced sans. The box x 445–1145, y 285–456 holds the words and their shadow (bbox 457,300–1132,444)
   and **no rope pixel** (counted: 0) — the block can be lifted out and pasted onto the new picture unchanged, as long as
   the background stays `#dbeafe`. **Font**, compared side by side in Chrome: the wordmark matches **EB Garamond
   SemiBold** (crossed W, the g, the R's leg; Canva offers it); the tagline matches **Montserrat** (wide tracking). Not
   recorded anywhere in git (the commits of 2026-01-18 and 2026-02-17 say only "re-exported"). Needed only if the words
   must be re-set (a navy background, say).
7. **Two environment facts the decided table doesn't yet know:**
   - The desktop sets its own tab title today (readerwrangler.js:280): "ReaderWrangler (local · contributor)" /
     "ReaderWrangler (local)" / "ReaderWrangler" — **the dev site gets no mark at all**. It must ask the shared code.
   - The desktop shows a header chip **only on a local server** (`IS_LOCAL_HOST`, readerwrangler.js:9994); on the dev site
     the desktop has **no DEV chip** (the phone has one, mobile.js:30). "The header chips already exist" is true for the
     phone and for local, not for the desktop on the dev site.
8. **The environment checks live only in readerwrangler.html** (lines 225–232; isLocalServer / isDevSite / isContributor
   / isTestingTraffic). None of the six site pages has them. One implementation for every page therefore means moving
   them into a small shared file loaded at the top of each page; the name check (git-hooks/check-names.js) already
   derives page names from every local script readerwrangler.html loads, so it follows the move without a change.
9. **Today's two colour settings disagree:** readerwrangler.html's `theme-color` is pale blue `#dbeafe`; manifest.json's
   `theme_color` is bright blue `#2563eb` (its splash `background_color` is `#dbeafe`). In an open page the page's value
   wins, so the installed window shows pale blue.
10. **Vendor guarantees** (MDN, web.dev "maskable-icon" and "manifest-updates", Chrome blog "improvements to web app
    updates"):
    - Safe zone: a circle of radius 40 % of the width; web.dev advises **against** `"any maskable"` (padding makes the
      "any" use small) — the split is right.
    - "Don't change the name or location of your web app manifest file" (web.dev) — **production keeps `manifest.json`
      where it is**; each environment gets its own fixed file.
    - Only the first `<link rel="manifest">` counts; a page ignores a later manifest whose `id` differs.
    - Updates: Chrome re-reads an installed app's manifest when it hasn't in 24 h. **Android** takes new icons and names
      (a confirmation, then a new home-screen app when charging on Wi-Fi). **Desktop** (Chrome 144+): an optional "Review
      app update" in the app's menu; it notices an icon change by the icon's **address**, not its bytes — so the new icons
      get new addresses (the any/maskable split gives them anyway, plus `?v=`).
    - **iPhone:** uses `apple-touch-icon`, read once at "Add to Home Screen" and never updated (re-add to see a new one);
      transparent corners turn black, so that icon must be the full square (iOS rounds it). Whether Safari reads a
      link a script swapped can't be checked here — Ron's iPhone check on the dev site.
    - Favicons: browsers keep them long; a changed link address (`?v=`) makes the next visit fetch anew (measured above
      for Chrome).

## 1. Every logo/icon file today and every place it's used

9 picture files, **45 references in 13 shipped files** (7 pages, manifest.json, 5 scripts) + 2 tests + tools/shortcuts.py
counted in the 13; plus ICONS.md and the built `dist/` copies (regenerated by the build, never edited).

| File (bytes, size) | Used at (file:line) | Replaced by |
|---|---|---|
| `icons/favicon.ico` (15,406; 16+32+48) | 7 pages: changelog.html:7, features.html:12, index.html:29, readerwrangler.html:10, reset.html:9, security.html:7, tutorials.html:12; tools/shortcuts.py:81, :90 (Start-menu shortcuts); test/test_shortcuts.py:73 | New .ico (rounded tile), same name; plus `icons/dev/`, `icons/local/`, `icons/dev-local/` copies |
| `icons/favicon-16.png` (366) | features:14, index:31, readerwrangler:12, reset:11, tutorials:14 — **missing on changelog and security** | Same name ×4 sets; every page gets the same block |
| `icons/favicon-32.png` (860) | changelog:8, features:13, index:30, readerwrangler:11, reset:10, tutorials:13 — **missing on security** | Same name ×4 sets |
| `icons/apple-touch-icon.png` (18,403; 180, opaque) | features:15, index:32, readerwrangler:13, reset:12, tutorials:15 — **missing on changelog and security** | Same name ×4 sets — the FULL square (iOS rounds it) |
| `icons/icon-192.png` (20,117) | manifest.json:9 (`any maskable`) | `icon-any-192.png` (rounded tile, clear corners) + `icon-maskable-192.png` (full-bleed square, art inside the circle) ×4 sets |
| `icons/icon-512.png` (39,449) | manifest.json:10 (`any maskable`) | `icon-any-512.png` + `icon-maskable-512.png` ×4 sets; the old two files deleted |
| `icons/logo-transparent.png` (30,729; 500, clear) | readerwrangler.html:108 (start screen), readerwrangler.js:10327, :12567 (About, 200 px), mobile.js:3055, :3161, :3319, index.html:1429 (hero), amazon-library-fetcher.js:88 and bookmarklet-nav-hub.js:211 (the bookmarklets' dialogs, from each environment's own site); test/ui/test_environment.py:37 (a probe) | Same name, new art (rope + books, no tile) — one file for all environments (it sits inside pages that already say where they are) |
| `icons/logo-transparent-32.png` (1,692) | changelog:35, features:683, index:1369, tutorials:777 (top bars), readerwrangler.js:9988 (menu bar, 20 px) | Same name, new art |
| `icons/og-image.png` (107,727; 1200×630) | index.html:19 (`og:image`), :26 (`twitter:image`) — absolute readerwrangler.com address | Same name, new art, words lifted exactly; the tags get `?v=` so sharing sites fetch it anew |
| `manifest.json` | readerwrangler.html:14 | Kept (production); + `manifest-dev.json`, `manifest-local.json`, `manifest-dev-local.json`; each gets its own `id`; icons split |
| `<meta name="theme-color">` | readerwrangler.html:15 (only page with it) | Set per environment by the shared script (orange for both dev sets) |
| `apple-mobile-web-app-title` | readerwrangler.html:19 | Set per environment (ReaderWrangler / RW DEV / RW LOCAL / RW DEV LOCAL) |
| tab title | 7 pages' `<title>`; readerwrangler.js:280 overwrites it | The shared script prefixes "DEV · ", "LOCAL · ", "DEV LOCAL · "; readerwrangler.js:280 asks it |
| `icons/ICONS.md` | — | Rewritten (its "All HTML pages" is false today for the 16 px and Apple icons; "install page header" names no page) |

Not touched: the three `sync-tower-*.svg` and `status-unknown.svg` (status lights, not the logo); `docs/design/RELAY-FLOWS.html`
(a design page, no icon links). New files: about 4 × 8 = 32 environment pictures + 3 manifests + `environment.js` + the
source SVGs (commit check 12: an SVG must carry no code — the generator's SVGs carry none).

## 2. The pipeline

1. **Generator** `tools/make_icons.py` (Python, keepopen), extended from temp/logo-work/canva/make.py (its rope paths and
   book table move in; make.py stays the throwaway it is). One table of the four environments — tile colour, band yes/no,
   folder, phone name, tab prefix, title-bar colour, manifest file, `id` — is its only input besides the art.
2. Per environment it writes: rounded-tile SVG → PNG 16, 32, 48, 192, 512 (`any`); full-bleed SVG → 180 (Apple) and
   maskable 192, 512 (art ×0.857, the LOCAL band may run edge to edge, its word inside the circle). PNGs by hidden Chrome
   (Playwright, `channel="chrome"` as the tests launch it — the bundled headless shell isn't installed); `favicon.ico`
   (16+32+48) by Pillow. Below 48 px the LOCAL band carries no letters (measured smear) — Question 3.
3. Once: `logo-transparent.png` (500) and `-32`; `og-image.png` = `#dbeafe` + the new transparent art at left + the words
   block cut from today's file (x 445–1145, y 285–456) — taken from git's copy of today's picture, so a rerun never
   cuts from an already-new one.
4. Writes the four manifests from the same table (production's stays `manifest.json` at the root).
5. Output is committed (pictures are binaries; Chrome versions may change bytes, so tests check sizes and geometry, not
   bytes).

## 3. The per-environment switch (one implementation, every page a thin call)

1. **`environment.js`** (new, root, versioned): the four checks moved out of readerwrangler.html unchanged, plus
   `environmentLook()` (which of the four) and `applyEnvironmentLook()` — swaps the icon, Apple-icon and manifest links'
   addresses, `theme-color`, `apple-mobile-web-app-title`, and prefixes `document.title`. Production is the default
   written in the HTML, so a page with scripts off, or the file failing to load, is plain production.
2. **Every page's head** carries the same block: the icon links (production set, `?v=`), the manifest link (app page
   only — installing from other pages is "Install as an app"'s question), then `<script src="environment.js?v=…">`.
   A tier-1 test holds the seven blocks identical.
3. readerwrangler.html loads it first and keeps its switch reader (`?contributor=on/off` etc.); after a switch it calls
   `applyEnvironmentLook()` again, so the first load with `?contributor=on` is already right.
4. readerwrangler.js:280's own title line goes; it asks the shared code. The phone's chips and the desktop's LOCAL chip
   stay as they are (Ron's decision 5); a desktop DEV chip only if Ron says so (Question 5).
5. **Local installs on one address:** production-local and dev-local both live at localhost:8000, so their manifests
   get different `id`s (`/readerwrangler.html` and `/readerwrangler.html?dev-local`) — two separate apps, never one
   whose icon flips with the contributor switch. Production and the dev site keep the ids Chrome computes for them today
   (`/readerwrangler.html`, `/readerwranglerdev/readerwrangler.html`), so existing installs stay the same app and
   update in place. (Also what "Install as an app" needs: a declared `id`.)
6. Start-menu shortcut `ReaderWrangler (local)` → `icons/dev-local/favicon.ico` (it opens Ron's contributor copy);
   the TODO shortcut keeps production's (a DECISIONS line, not a question).

## 4. Tests (written first, failing)

Tier 1 (`test/test_icons.py`, covers icons/, manifest*.json, environment.js, the pages, tools/make_icons.py):
1. ICON-001 every picture the environment table names exists at its declared pixel size (×4 sets).
2. ICON-002 each `favicon.ico` holds 16, 32 and 48.
3. ICON-003 each manifest lists `any` and `maskable` as separate entries, 192 and 512 each; never `"any maskable"`.
4. ICON-004 the safe zone holds: every pixel of a maskable icon outside the 40 % circle equals the background-only
   render (tile + band) the generator also writes.
5. ICON-005 the Apple icons are opaque 180×180 squares; the `any` icons have clear corners.
6. ICON-006 `og-image.png` is 1200×630; the `og:`/`twitter:` tags point at it with the same `?v=`.
7. ICON-007 all seven pages carry the identical head block, production by default, every `?v=` equal.
8. ICON-008 the environment table in environment.js and the four manifests agree (names, colours, folders, ids).

Tier 2 (`test/ui/test_environment_look.py`; the dev site and readerwrangler.com played by routed addresses, as
test_affiliate_tag.py does): for each of the four environments and each of the seven pages — the tab title, the icon and
Apple-icon addresses, `theme-color`; on the app page also the manifest Chrome actually resolved
(`Page.getAppManifest`) and its app id (`Page.getAppId`) — and production's id equals Chrome's recommended id.

Manual (Ron, on the dev site): Android install — the maskable shape and the name; computer install — the title-bar colour
and the taskbar icon; iPhone Add to Home Screen — icon and "RW DEV"; the Start-menu shortcut; a sharing-preview checker
for the social picture; existing installs offered the update.

## 5. Sizes and build steps

| Part | Size |
|---|---|
| A. Art final: Ron's pick; the rope-colour test (navy AND orange, 16–192 px); the band at small sizes | S (½ day) |
| B. Generator + the 32 pictures + manifests + social picture + tier-1 tests | M (1½ days) |
| C. environment.js, seven head blocks, the title line, the re-apply after a switch + tier-2 tests | M (1½ days) |
| D. Rollout: ICONS.md, GLOSSARY entries for the environment words, shortcuts, CHANGELOG draft, Ron's manual checks | S (½ day) |
| **Total** | **L (4 days)** — more than "S"-sized logo work because of the four sets |

Build steps:
1. Comparison page (temp/, git-ignored): today's rope vs lighter hemp `#d9b98a`-ish with a mid-brown outline, on navy
   and orange, 16–192 px; the LOCAL band with and without letters at 16/32. Ron picks (E or D; the rope; the band).
2. Write the tier-1 tests ICON-001…008 against the environment table — they fail (no files, old manifest).
3. tools/make_icons.py; run it; ICON-001…006, 008 pass.
4. Write the tier-2 test — fails (no environment.js).
5. environment.js; move the four checks; the seven head blocks; readerwrangler.html re-apply; readerwrangler.js:280.
   ICON-007 and the tier-2 test pass. Bump versions (ORGANIZER_VERSION, MOBILE_VERSION if touched, CSS not touched).
6. Delete icon-192.png / icon-512.png (git grep shows no other use); ICONS.md; shortcuts.py + its test; GLOSSARY.
7. Full tiers at merge; Ron's manual list on the dev site; CHANGELOG wording to the queue.

## 6. Planning checks (HOW-WE-WORK rule 7, step 3)

**1. Ties to other tasks — each one's place, and whether it is pulled forward:**
1. **"Phone: show which test build is running"** (id 20260922-0000, After launch, TODO.md line 5099). Its item 3 ("tell
   the installs apart on the home screen": a red DEV overlay, "RW Dev", a LOCAL one planned) and its manifest note are
   exactly this task's four sets — now decided differently (orange, "RW DEV", four sets). **This pulls item 3 forward
   from After launch.** Proposed: item 3 moves whole into this task; the phone task keeps items 1–2 (the one Build
   stamp and its commit check) — still a whole task, in its place. (Question 1.)
2. **"Offer 'Install as an app'…"** (id 20261222-1100, Before launch if it fits, line 3030). This task delivers its item 4
   (dev and test installs with their own name and icon) and the declared `id` it needs. **Not pulled forward** — no button
   is built; a note in it says item 4 is done.
3. **"Every site page carries the same shared parts… written once"** (id 20261206-1443, Before launch if it fits, line
   2935). The icon head block is the same kind of shared part (and today's pages differ: security has only the .ico,
   changelog no 16 px or Apple icon). **Not pulled forward:** this task writes the seven blocks by hand and a tier-1 test
   holds them identical; when that task builds the stamping, the head block joins it (a note there). Its item 4
   (sharing previews on every page) will reuse the new social picture — no pull.
4. **"Move the site to Cloudflare"** (id 20261129-1125, Before launch, line 1021): no tie in the order. The social
   picture's absolute address doesn't change; if the dev site's address ever moves, `isDevSite()` is still one place.

**2. A split leaves only whole tasks:** the task stays whole — art, every file, the four sets, the tests and rollout in
one. The one split is the phone task's item 3 moving in (above). "The wordmark beside it (if any)" in "Left to do" is
settled by decision 3 (the header stays as it is): no wordmark, nothing left over. Nothing of this task is carried to
another.

## 7. Questions for Ron

1. **The test-build task's home-screen item comes into this one.** "Phone: show which test build is running" (After
   launch) has an item from 2026-10-15: tell the installs apart on the home screen — then a red DEV mark and the name "RW
   Dev". Your four sets (orange, "RW DEV", "RW LOCAL", "RW DEV LOCAL") do that job, so the old item would be built here,
   now. My recommendation: move that item into this task whole, and leave the rest of that task (one build number on both
   screens) where it is — so neither is half-done and nothing moves up silently. Agreed?

2. **Production's title-bar colour.** Today the app page asks for pale blue (the colour you see on an installed window)
   while the app's install file asks for bright blue — they disagree, and only one shows. Dev gets orange in both; what
   should production say? My recommendation: pale blue in both, as you see it today — "keep today's choices", and it sits
   well beside the navy icon. (The alternative is navy, to match the new icon's tile.)

3. **The LOCAL band at tab size.** At 16 and 32 pixels (the browser tab) the word LOCAL on the band is an unreadable
   smear — I tried it. My recommendation: the band with the word at 48 pixels and up; at 16 and 32 a plain yellow band
   with no letters (the tab's title already starts "LOCAL ·"). I'll show both on the comparison page with the rope
   colours. Yellow is my suggestion for the band — it reads on navy and on orange. All right?

4. **The social-sharing picture.** Its words and lettering can be kept exactly — cut from today's picture and placed
   beside the new rope and books — but only on today's pale blue background (the words are dark navy). My recommendation:
   keep the pale blue, the words as they are, the new art on the left. If you'd rather a navy background, the words have
   to be set again (the closest match is EB Garamond with a spaced-out Montserrat line) and turned light. Pale blue?

5. **The computer's header on the dev site.** The phone shows a DEV mark on the dev site and the computer shows LOCAL on
   a local copy, but the computer shows nothing on the dev site. With the orange tab icon and "DEV ·" in the tab it's
   still told apart, but the header is the place the eye goes. My recommendation: add a DEV mark there in the same style
   as LOCAL (orange) — a few lines, in this task. Add it?
