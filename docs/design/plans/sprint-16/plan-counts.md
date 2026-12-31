# Plan — "Every count says who and which copy: real use or a contributor, production or dev"

_Planned read-only 2026-12-31 11:40–12:05 (rule 7), for the check-in with Ron. TODO id 20261230-1925, Current sprint
(an early grooming: sprint 16's tasks all done; the first stranger arrived 2026-12-30). Its split-off part — the
contributor mark in bookmarklets — is the last sub-task of "Cloud Sync: rename Relay…" (#047)._

## 1. What's there today (read in the code)

**Three ways a count is sent** (test/test_counted_events.py finds the first two; SECURITY.md §7 lists every count):
1. **The app** — `trackEvent(name)` / `trackOnce(name)` (readerwrangler.html ~241–253), 9 callers in readerwrangler.js;
   labelled `dev-` when `isTestingTraffic()` (environment.js:27 — contributor mode on a local copy, or the dev site),
   else `prod-`. `isTestingTraffic()` also turns the affiliate tag off (readerwrangler.html:234).
2. **The bookmarklet's scripts on Amazon's page** — 21 hand-written `new Image().src = '…/count?p=/event/…'` lines:
   library fetcher 11, wishlist 7, series 1, author 1 (20, none labelled), and the menu's `menu-first-open` (the only labelled one —
   `prod-`/`dev-` by which bookmarklet started it, bookmarklet-nav-hub.js:358). The collections fetcher sends none.
3. **The relay worker** — `fireGoatCounter` labels by which relay (`prod-`/`dev-`); it can't know who. **Out of scope**
   (a worker deploy, and nothing to label by).

**The contributor flag** `readerwrangler-contributor` (environment.js:20): `?contributor=on` saves it — **local copies
only** (readerwrangler.html:277, `localOnly: true`); `isContributor()` answers "no" anywhere else (environment.js:23).
Local-only on purpose: contributor mode also offers the LOCAL and DEV bookmarklets, which send to the dev cloud server.
Each site keeps its own copy of the flag; a script on amazon.com can't read readerwrangler.com's.

**Which bookmarklets exist where** (generateRelayBookmarklets, readerwrangler.js ~6516): a contributor's local copy
makes LOCAL + DEV + PROD; **the dev site makes DEV for anyone on it** (a tester too); everyone else gets PROD. So a LOCAL
bookmarklet always means a contributor; a DEV one doesn't.

**How the scripts load** (bookmarklet-nav-hub.js ~395): the menu always runs first and loads the fetcher; the three cloud
files load first **only when the bookmarklet holds a key** — so shared code can't live in relay-client.js.

## 2. The design

**Who** × **which copy** → four labels (Ron, 2026-12-30):

| | production | dev site or a local copy |
|---|---|---|
| a real person | `prod-` | `dev-` |
| a contributor | `contributor-prod-` | `contributor-dev-` |

**In the app** — one labelling function in environment.js beside the others:
- `countsAsContributor()` — the flag is on, **on any site**; `isContributor()` stays local-only and keeps driving
  behaviour (bookmarklets, cloud server, the look).
- Which copy: `dev` on the dev site or in contributor mode on a local copy; `prod` otherwise (a self-hoster's local copy
  is real use, as today).
- `trackEvent` takes its label from it. `isTestingTraffic()` keeps its one other job, the affiliate tag — unchanged
  (Ron's own browsers turn the tag off with `remove_affiliate_tag`).
- `?contributor=on` / `=off` saved on every site; on production and the dev site it changes only the labels.

**On Amazon's page** — one counting function, defined by the menu (it always runs first, and it already knows which
bookmarklet started it), used by all five scripts in place of the 20 hand-written lines. Which copy: PROD → `prod`,
DEV / LOCAL → `dev`. Who: see question 1. A script somehow run without the menu counts as `unlabeled-` (honest, never
mistaken for real use). No new file on Amazon's page ("What can reach production…" counts the files that run there).

**Tests first:**
1. A function test of the app's labelling: the four combinations, plus a self-hoster's local copy → `prod-`.
2. NAVHUB-004/005 move to the new labels; a new NAVHUB row: every script's count goes through the one function (the
   counted-events test, extended, finds no raw GoatCounter address outside the menu and the app's `trackEvent`).
3. test_counted_events.py learns the new call, so every count is still found and listed.
4. A screen row: `?contributor=on` on a non-local address relabels counts and changes nothing else (no LOCAL/DEV
   bookmarklets offered, the production cloud server, the production look).

**Words and documents:** SECURITY.md §7 — the labels, the history before this release mixed (as the pre-7.21.0
counts are); the Security & Privacy page's counting paragraph — only if a new stored note results (question 1); no new
words in the app (the switch isn't shown to anyone). CHANGELOG: one line, drafted for Ron at release.

**Size:** M (≈ 1½ days) — two small functions, 20 call sites, four test changes, two documents.

**After it ships, Ron (hands-on):** open readerwrangler.com and the dev site once each with `?contributor=on`.

## 2a. Revised at the check-in (Ron, 2026-12-31 — these win over §2 and §3 above and below)

1. **"Which copy" = which cloud server the copy talks to,** not where the page is served from: the production cloud
   server → `prod-`, the dev cloud server → `dev-`. A private user running their own server may use either, and the
   label says which. Both sides already know: the app's `RELAY_IS_DEV` (readerwrangler.js:234); on Amazon's page, the
   bookmarklet that started the menu (PROD → production; DEV and LOCAL → the dev cloud server, bookmarklet-nav-hub.js
   v1.9.0). The relay worker already labels this way, so all three senders agree.
2. **"Who" = only the contributor flag.** A LOCAL bookmarklet means local, nothing more (Ron: "Only the Contributor flag
   says it is contributor"). The LOCAL-bookmarklet note idea (question 1 below) is **dropped**.
3. **On Amazon's page the flag is set the same way as everywhere:** add `?contributor=on` (or `=off`) to any Amazon
   page's address and click the bookmarklet — the menu reads the address and saves (or removes) the note in that
   browser's amazon.com storage. Ron tried an addition on amazon.com/yourbooks (2026-12-31): Amazon kept it in the
   address. (An address addition is never saved by itself — only our code, run by the click, saves it.)

## 3. Questions for Ron

1. **Your production fetches, until the new bookmarklet.** On Amazon's page the scripts can't see the contributor flag,
   and the mark in your bookmarklet's link waits for "Cloud Sync: rename Relay…" (#047). Until then your PROD-bookmarklet
   fetches would still count `prod-` (only GoatCounter's address filter guards them — a VPN gets past it).
   **New idea:** the menu leaves a "contributor" note in amazon.com's storage whenever a **LOCAL** bookmarklet runs —
   only contributors have LOCAL bookmarklets — and from then on every count in that browser on Amazon's page says
   `contributor-…`, PROD fetches included. No new bookmarklet; it works today in every browser where you ever use your
   LOCAL one. Cost: a third note in amazon.com's storage, contributors only — the Security page's "two for amazon.com"
   gets that line. It could also make #047's contributor-mark sub-task unnecessary.
   **Recommend:** the note — and drop #047's sub-task if it covers you (your PROD fetches happen in browsers where you
   also use LOCAL).

_Not questions — decided in the plan, each with its reason above:_ the shared function lives in the menu (no new file on
Amazon's page); the affiliate tag keeps its own rule; the relay worker's counts stay as they are; a script run without
the menu counts as `unlabeled-`.
