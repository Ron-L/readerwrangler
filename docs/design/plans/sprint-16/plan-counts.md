# Plan — "Every count says who and which copy" (and the code set it needs)

_The design of record, with its rationale and history: `../../CODE-SET-AND-CONTRIBUTOR.md`._

_Planned read-only 2026-12-31 (rule 7); the design agreed with Ron in conversation the same afternoon (step A), this
file is step B — the build plan. TODO id 20261230-1925 (Current sprint, an early grooming after the first stranger)._

## 1. The design, as agreed (Ron, 2026-12-31)

**Two separate questions, each answered in one place:**

| Question | Answer | Where it comes from |
|---|---|---|
| **Which code set** — prod or dev | the input; **the cloud server follows from it** | readerwrangler.com → prod; the dev site → dev; **a local server → dev if its folder has a remote pointing at the readerwranglerdev repo, else prod** (a contributor's code is always some version of dev; a private user's copy has only the readerwrangler repo) |
| **Contributor** — on or off | who is using it | the `readerwrangler-contributor` note in this site's Local storage, set by `?contributor=on` / `=off` in the address |

**How a page learns its code set:** every page includes `codeset.js` first. The committed file says "no answer — the
address decides" (readerwrangler.com and the dev site serve it; both repos hold identical files). On a local server,
**serve.py answers that address itself** with one line — `window._RW_CODESET = "dev";` — worked out at start-up from the
folder's git remotes, and printed in its window. Nothing to set or remember. The copies of the code that the test agents
build in (`tools/copies.py`, in `ReaderWrangler-copies\`) have only this folder as their remote, so copies.py gives each
copy the dev remote too.

**The bookmarklets:** which code set comes from the link, read on each click, never stored (a stored value is what sent
a PROD fetch to the dev server at v2.2.2): PROD → prod; DEV and LOCAL → dev (LOCAL = your folder's code, not yet pushed,
talking to the dev cloud server). Contributor comes only from amazon.com's own Local storage: the menu moves
`?contributor=on` / `=off` from an Amazon page's address into it and removes it from the address (`history.replaceState`
— no reload).

**The labels** — one small shared file holds the decision (who × which code set → label), included by every page and
loaded by the menu before the fetchers (never environment.js on Amazon's page: it changes a page's title and icons):

| | prod code set | dev code set |
|---|---|---|
| contributor flag off | `prod-` | `dev-` |
| contributor flag on | `contributor-prod-` | `contributor-dev-` |

Plus `unlabeled-` for a script somehow run without the menu, and the relay worker's own counts as today (`prod-`/`dev-`
by which server — it can't know who).

## 2. What changes in the code (read today)

1. **The knot:** on a local server, contributor mode picks the code set today — the dev cloud server
   (readerwrangler.js:224, mobile.js:46), the LOCAL + DEV + PROD bookmarklets (readerwrangler.js ~6531, ~12705, ~12731),
   the "DEV LOCAL" look (environment.js:49). Made so in 7.21.0 (2026-10-13), when contributor was the only switch that
   could keep your copy on the dev server. **All three move to the code set.**
2. **Contributor keeps only "who":** the developer aids (self-check pop-ups, the console warning, the error banner —
   readerwrangler.html:361, readerwrangler.js:1126, logkit-settings.js:44, storage.js:350) and the labels.
3. **The switch is saved on every site** (readerwrangler.html:277 `localOnly` goes). Off a local server it changes only
   the labels; the developer aids and **the test switches stay local-only** (a test switch wrote over your folders on
   12-27 — never on readerwrangler.com).
4. **The counts:** the app's `trackEvent` takes its label from the shared file; on Amazon's page one counting function
   (from the shared file, via the menu) replaces the 20 hand-written count lines (library 11, wishlist 7, series 1,
   author 1); the menu's "first open" count uses it too.

## 3. Recommendation — two whole tasks, this sprint, in this order, one release

1. **"The code set decides the cloud server, the bookmarklets and the look — not contributor mode"** — codeset.js,
   serve.py's answer, copies.py, `codeSet()` in environment.js, items 1–2 above. Whole on its own: it removes the knot.
   **≈ M+ (1½–2 days).** Tests first: serve.py answers codeset.js from the remotes (a dev remote → dev, none → prod);
   the four pages-of-truth (readerwrangler.com, dev site, a dev folder, a private user's folder) pick the right cloud
   server, bookmarklets and look whatever the contributor flag says; the existing tests that turn contributor mode on to
   get the dev server (5 files) move to the code set.
2. **"Every count says who and which copy"** — the shared label file, item 3–4 above, the Amazon-page switch, the
   documents. Built right after task 1 (it reads `codeSet()`). **≈ M (1½ days).** Tests first: the label function's four
   combinations + `unlabeled-`; no raw count address left outside the shared file (test_counted_events.py extended);
   NAVHUB-004/005 on the new labels; the Amazon-page switch saved and removed from the address; the switch on
   readerwrangler.com relabels and changes nothing else.

   **Its last step — the nudge** (Ron, 2026-12-31: "Option 1 please"; ≈ ½ day more): where a contributor goes first in a
   new browser or profile, a missing flag is noticed and asked about once, with one click to fix it — so nobody has to
   remember `?contributor=on` a year from now:
   - **the app on a local server with the dev code set**, the flag not set: *"This copy runs development code. Set the
     contributor mode flag in this browser?"* **[Set flag] [Not me]**
   - **the bookmarklet's menu on Amazon's page**, started from a LOCAL or DEV bookmarklet, the flag not set there: the
     same question in the menu.
   - **[Set flag]'s tooltip:** *"The flag puts "contributor-" in front of the usage counts this browser sends, so we can
     tell a contributor's use from real users'."* (Ron's wording: "Set … flag", not "Turn on" — it sets a flag; it
     doesn't switch on debug output.) **[Not me]** is remembered in that browser, so a tester on the dev site is asked
     once, never again. The words go into GLOSSARY.md as Decided (Ron's) when built.
   - Tests first: asked once with the flag missing; [Set flag] saves it (the count labels change at once); [Not me] is
     never asked again; never asked on readerwrangler.com, the dev site's real users after "Not me", or with a PROD
     bookmarklet.
   **Not covered, on purpose:** you testing *as a stranger* on production in a fresh profile counts as real use
   (`prod-`) — Ron: "you could easily argue that should count as non-dev anyway".

**Why two:** task 1 changes behaviour (which server a local copy talks to) and is tested on its own before anything
depends on it; each task is whole. Together ≈ 3–3½ days of work.

**Documents:** CONTRIBUTING.md (what contributor mode means now; the code set from the remotes); SECURITY.md (the
labels; a third note on amazon.com, contributors only; the counts before this release mixed); the Security & Privacy
page's line, in the words Ron approved: *"…and, only if you turn on contributor mode, a note saying so."*; CHANGELOG
drafted for Ron at release. **TODO:** the counting task rewritten to this design; the code-set task added above it;
"Bookmarklets made with the contributor flag on carry a contributor mark" removed from "Cloud Sync: rename Relay…"
(#047) — the Amazon-page switch replaces it.

**After it ships, Ron (hands-on):** `?contributor=on` once on readerwrangler.com, the dev site, and an Amazon page in
each browser you fetch from (then click the bookmarklet).

## 4. The one question

**Two tasks in this order (recommended), or one?**
