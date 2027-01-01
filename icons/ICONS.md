# Icons Reference

_Rewritten 7.39.0 (the logo task — TODO id 20261228-2010; plan `docs/design/plans/sprint-16/plan-logo.md`, its decided
box Ron's, 2026-12-29). **Every picture in this folder is made by `tools/logo/make_icons.py` — never edited by hand.**
To change one, change the generator (or the table of looks in `environment.js`) and run
`py tools/logo/make_icons.py`; `test/test_icons.py` (ICON-009) fails when a picture isn't what the generator draws._

## The art

Ron's own Canva rope (`tools/logo/canva-original.svg`, his "ReaderWranglerWordless (500 x 500 px)" file; its two rope
paths in `tools/logo/rope-paths.json`), recoloured to hemp, its tail reshaped below the knot, with standing books inside
the loop, on a navy tile (`#1f3a5b`, books outlined `#13253b`). Two settings at the top of the generator choose it:

- **`ART`** — `"E"` (six tall books — today's) or `"D"` (five). Ron's final pick is pending; swapping is that one line.
- **`ROPE`** — `"today"` (hemp `#c9a26b`, outline `#4a3420`) or `"lighter"` (hemp `#dcbf8f`, mid-brown outline
  `#8a5a2b`). `py tools/logo/make_icons.py --colours` writes the comparison page (`temp/logo-colours/`, not saved).

## The four looks (one per copy of ReaderWrangler)

Each copy wears its own look, so its tab, its home-screen icon and its installed window can't be mistaken for another.
The table is in `environment.js` (the pages read it; the generator reads the same table):

| | Production (readerwrangler.com) | Dev site | A local copy | A contributor's local copy |
|---|---|---|---|---|
| Icon folder | `icons/` | `icons/dev/` | `icons/local/` | `icons/dev-local/` |
| Icon | navy tile | navy, **orange frame**, orange **DEV** band | navy, yellow **LOCAL** band | navy, **orange frame**, yellow **LOCAL** band |
| Install file | `manifest.json` | `manifest-dev.json` | `manifest-local.json` | `manifest-dev-local.json` |
| Name under the icon | ReaderWrangler | RW DEV | RW LOCAL | RW DEV LOCAL |
| Phone title bar | pale blue `#dbeafe` | light peach `#ffedd5` | pale blue | light peach |
| Tab title | ReaderWrangler | DEV · ReaderWrangler | LOCAL · ReaderWrangler | DEV LOCAL · ReaderWrangler |
| App header (computer) | as before | orange line + orange DEV mark | LOCAL mark | orange line + DEV LOCAL mark (DEV LOCAL · CONTRIBUTOR with the flag — 2026-12-31) |
| App header (phone) | as before | orange line (DEV chip as before) | as before (LOCAL chip) | orange line (DEV LOCAL chip; · CONTRIBUTOR with the flag) |
| App id | `/readerwrangler.html` | `/readerwranglerdev/readerwrangler.html` | `/readerwrangler.html` | `/readerwrangler.html?dev-local` |

The band's word shows from 48 pixels up; at 16 and 32 it is a plain stripe (the letters are a smear there). On the
maskable icons the orange frame becomes a ring just inside the always-visible circle. Production and the dev site keep
the app ids their installs already have, so those installs update in place; the two local looks share one address, so
they get two ids (two apps).

**How a page picks its look:** every page's head carries the same block — production's four icon links (each with
`?v=`), then `environment.js`, which moves them to the look's folder and, on the app page, swaps the install file, the
title-bar colour and the home-screen name, and prefixes the tab title. With scripts off a page is plain production.

## Every file

Per look — in `icons/` (production) and in each of `icons/dev/`, `icons/local/`, `icons/dev-local/`:

| File | Size | What it is | Used in |
|------|------|------------|---------|
| `favicon.ico` | 16 + 32 + 48 | the rounded tile, clear corners | every page's tab (all seven pages); the Start-menu shortcuts (`tools/shortcuts.py`: "ReaderWrangler (local)" takes `icons/dev-local/`, "ReaderWrangler TODO" production's) |
| `favicon-16.png` | 16 × 16 | the rounded tile | every page's tab |
| `favicon-32.png` | 32 × 32 | the rounded tile | every page's tab |
| `apple-touch-icon.png` | 180 × 180 | the full square (iPhone rounds it; clear corners would turn black) | every page — iPhone's "Add to Home Screen" |
| `icon-any-192.png` | 192 × 192 | the rounded tile, clear corners | the look's install file — `"purpose": "any"` |
| `icon-any-512.png` | 512 × 512 | the rounded tile, clear corners | the look's install file — `"purpose": "any"` |
| `icon-maskable-192.png` | 192 × 192 | the full square, the art inside the safe circle (40 % of the size) | the look's install file — `"purpose": "maskable"` (Android's shapes) |
| `icon-maskable-512.png` | 512 × 512 | the same | the look's install file — `"purpose": "maskable"` |

Once, for all four looks (`icons/`):

| File | Size | What it is | Used in |
|------|------|------------|---------|
| `logo-transparent.png` | 500 × 500 | the art alone, clear background | the app's start screen (`readerwrangler.html`), About (`readerwrangler.js`), the phone's first screens (`mobile.js`), the home page's hero (`index.html`), the bookmarklets' windows (`amazon-library-fetcher.js`, `bookmarklet-nav-hub.js` — from each copy's own site) |
| `logo-transparent-32.png` | 32 × 32 | the art alone, clear background | the site pages' top bars (`index.html`, `features.html`, `tutorials.html`, `changelog.html`); the app's menu bar (`readerwrangler.js`, shown at 20 px) |
| `og-image.png` | 1200 × 630 | the social picture: today's pale blue, today's words (cut pixel-exact from the old picture — `tools/logo/og-words.png`), the art on the left | the home page's `og:image` and `twitter:image` (`index.html`, absolute readerwrangler.com address with `?v=`) |

Not the logo (not made by the generator): `sync-tower-green.svg`, `sync-tower-neutral.svg`, `sync-tower-amber.svg` (7.40.0 — changes waiting, or held), `sync-tower-red.svg` and
`status-unknown.svg` — the Cloud Sync status lights.

## Retired

- 7.39.0: `icon-192.png` and `icon-512.png` (one picture for both "any" and "maskable" — web.dev advises against it:
  the padding a mask needs makes the "any" use small). Split into `icon-any-*` and `icon-maskable-*`. The old blue
  lasso-and-open-book art is in git history (`git log --all --full-history -- icons/<file>`).
- v5.6.x (the icon cleanup during the phone view work): `ReaderWrangler.png`, `ReaderWranglerXparent.png`,
  `ReaderWrangler180.png`, `ReaderWranglerWordless.png` (source art with or without its tagline), two browser shortcuts;
  renamed then: `ReaderWranglerWordless16/32.png` → `favicon-16/32.png`, `ReaderWrangler192.png` → `icon-192.png`,
  `ReaderWranglerWordlessXparent(32).png` → `logo-transparent(-32).png`.
