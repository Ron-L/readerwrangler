# Who and which code set — how ReaderWrangler tells them apart

_Design of record, 2026-12-31 (Ron + Claude). Being built in two tasks, in order: "The code set decides the cloud
server, the bookmarklets and the look — not contributor mode", then "Every count says who and which copy" (TODO,
Current sprint; build plan: `plans/sprint-16/plan-counts.md`). Both are built for 7.41.0 (the second from
7.41.0-alpha.6); until 7.41.0 ships, production still works the old way (section 5)._

## 0. Why we want to know

**Which code set — because it decides what the copy talks to and how it presents itself:**
1. **Keep testing off real people's data.** Dev code talks to the dev cloud server; only prod code touches the
   production one, where real libraries live.
2. **Offer the right bookmarklets.** A developer's copy offers LOCAL, DEV and PROD; everyone else only the one that
   matches their copy — a wrong one would send a person's fetch where their app never looks.
3. **Show which copy you're in.** The orange Dev frame and the LOCAL banner (Ron's two axes) keep a developer from
   mistaking a test copy for the real site — and the reverse.
4. **Label the counts** — real use of production vs use of the dev code.

**Who — because a contributor's use must never be mistaken for a real person's, and the reverse:**
1. **See real people.** The usage counts are how we learn anyone is using ReaderWrangler at all — the first stranger
   (2026-12-30) was seen only through them. Counts that mix Ron's testing with real use can't tell us that.
2. **Developer aids only for developers.** Self-check pop-ups, console warnings and the error banner help a contributor
   and would only confuse a real person.
3. **Safety.** The test switches (which can write test data over a library — 2026-12-27) run only for a contributor, and
   only on a local copy.

## 1. The two questions

Every copy of ReaderWrangler answers two separate questions. Each has one answer, decided in one place.

| Question | Answers | Decided by |
|---|---|---|
| **Which code set is this?** | `prod` or `dev` | where the code comes from (below) — **an input**; the cloud server follows from it |
| **Who is using it?** | a contributor, or a real person | **only** the contributor flag, `readerwrangler-contributor`, in this site's Local storage |

They used to be one question (section 5). Keeping them apart is the point of this design: a tester on the dev site is a
real person on the dev code set; Ron on readerwrangler.com is a contributor on the prod code set.

## 2. Which code set

| Where the code runs | Code set | How it's known |
|---|---|---|
| readerwrangler.com | `prod` | its address |
| the dev site (ron-l.github.io/readerwranglerdev) | `dev` | its address |
| a local server (serve.py) | **`dev` if the folder has a remote pointing at the readerwranglerdev repo, else `prod`** | serve.py reads the folder's git remotes at start-up |
| a bookmarklet on Amazon's page | `prod` for the PROD bookmarklet; `dev` for DEV and LOCAL | written into the bookmarklet's link by the app that made it; read on each click |

**Why the remotes decide a local server** (Ron, 2026-12-31): a contributor's code is always some version of dev — prod
is only a series of stable commits from dev, so local code is dev or an earlier dev. Only a developer has the
readerwranglerdev repo connected; a private user's copy has only readerwrangler, so it is prod — real use. Nothing to
set, nothing to remember. (A copy downloaded as a zip, with no git at all, counts as prod — outside what we support.)

**How a page learns it — `codeset.js`.** Every page includes `codeset.js` before anything else. The committed file says
"no answer — the address decides"; readerwrangler.com and the dev site serve it (both repos hold identical files, so a
committed file can't tell them apart — their addresses do). On a local server, **serve.py answers that address itself**
with one line, `window._RW_CODESET = "dev";`, and prints the code set in its window when it starts.

**The copies of the code the test agents build in** (made by `tools/copies.py` in `ReaderWrangler-copies\`) are clones
of the main folder, so their only remote is that folder; copies.py gives each the dev remote too, so they answer `dev`.

**One routine — so the label and the server can never disagree** (Ron, 2026-12-31). The code set is answered once, and
everything that depends on it reads that one answer. Before this design the cloud server was picked in three separate
places (the app, the phone view, the bookmarklet's menu) and the label in a fourth. Now one small shared file,
`copy-rules.js` — pure functions, nothing done on load, so it is safe on Amazon's page — holds the rules:

| Function | Answers | Read by |
|---|---|---|
| `codeSet()` (environment.js, a page's own) | this page's code set, from its address or serve.py's `codeset.js` | the app and the phone view |
| `codeSetOfBookmarklet(targetEnv)` | the code set of the bookmarklet that was clicked | the menu on Amazon's page |
| `cloudServerFor(codeSet)` | which cloud server that code set talks to | the app, the phone view, the menu — the only place the dev server's address is written |
| `countLabel(codeSet, contributor)` | the label on every count (section 4) | the app's counts, and every count from Amazon's page |

A test fails if the dev cloud server's address appears anywhere else in the code — the guard that keeps it one routine.
If the menu can't load `copy-rules.js`, it falls back to production and says so: a PROD click must never reach the dev
server.

**What follows from the code set:** the cloud server (dev code set → the dev cloud server, so testing never touches
production data), the bookmarklets on offer (a dev local copy: LOCAL, DEV and PROD; the dev site: DEV; prod: PROD), and
the look (Dev: orange frame and "DEV"; Local: the LOCAL banner — Ron's two axes, 2026-12-29).

**The three bookmarklets** differ only in where their scripts come from and which cloud server they send to:
PROD — readerwrangler.com's scripts, the production server; DEV — the dev site's scripts, the dev server; LOCAL — the
scripts in the local folder, not yet pushed anywhere, the dev server (how a fetcher change is tried on Amazon's page
before it ships). The scripts never talk to the app's server; they talk to Amazon and the cloud server.

## 3. Who — the contributor flag

- **Set by a query parameter:** add `?contributor=true` (or `=false`) to the address once; the page saves it as
  `readerwrangler-contributor` in that site's Local storage and removes it from the address (`history.replaceState` —
  no reload). Every Local storage name of ours starts with `readerwrangler-` (a site's storage is shared by everything
  on it — on amazon.com, Amazon's own entries sit beside ours). The other saved query parameter works the same way:
  `?remove_affiliate_tag=true` → `readerwrangler-remove-affiliate-tag`.
- **One rule for anything set by hand** (Ron, 2027-01-01: "we should do this as a rule"): every query parameter, and a value typed
  into Local storage by hand, takes true/on/set/yes and false/off/reset/no in any case, read by one function
  (`copy-rules.js` `switchValue`) into true / false; a word it doesn't know changes nothing, and the console says which
  words it takes. Values are stored `'true'` / `'false'` (an older `'on'` still reads as set).
- **Three states** (Ron, 2027-01-01): `'true'` (set), `'false'` (asked and answered, or turned off — never asked again),
  no note (never asked). `=false` stores `'false'`, so off means off and the nudge doesn't come back.
- **Saved per site, per browser:** each site keeps its own Local storage, so the flag is set once in each place a
  contributor uses — the local app, readerwrangler.com, the dev site, and Amazon (one setting covers every Amazon page).
- **On Amazon's page** our code runs only when the bookmarklet is clicked, so the menu does the moving: it reads
  `?contributor=true` from the Amazon page's address at the click, saves it in amazon.com's Local storage, and removes it
  from the address. (Amazon keeps such an addition in the address — Ron tried it, 2026-12-31.)
- **What it changes:** off a local server, only the count labels. On a local server, also the developer aids
  (self-check pop-ups, the console warning, the error banner). **The test switches stay local-only** whatever the flag
  says: a test switch wrote over Ron's folders on 2026-12-27; it must never be able to run on readerwrangler.com.
- **The nudge** — so nobody has to remember the flag in a new browser or profile: where a contributor goes first (the app
  on a local server with the dev code set; the menu started from a LOCAL or DEV bookmarklet), a missing flag is asked
  about once: *"This copy runs development code. Set the contributor mode flag in this browser?"* **[Set flag] [Not
  me]**. [Set flag]'s tooltip: *"The flag puts "contributor-" in front of the usage counts this browser sends, so we can
  tell a contributor's use from real users'."* [Not me] is remembered, so a tester on the dev site is asked once. ("Set …
  flag", not "Turn on": it sets a flag; it doesn't switch on debug output — Ron.)

## 4. The labels on the usage counts

Every count is a label plus the event name, e.g. `prod-library-fetcher-completed`. The decision is `countLabel` in
`copy-rules.js` (section 2's one routine) — every page includes that file, and the bookmarklet's menu loads it on
Amazon's page before the fetchers, so a count's code set is the very one its cloud server came from.

| | prod code set | dev code set |
|---|---|---|
| contributor flag off | `prod-` — **real use, the number that matters** | `dev-` — a real person on the dev code set |
| contributor flag on | `contributor-prod-` | `contributor-dev-` |

- `unlabeled-` — a script somehow run on Amazon's page without the menu (not a normal path).
- **The relay worker's own counts** stay `prod-` / `dev-` by which server it is — it can't know who.
- **Ron testing as a stranger** on production in a fresh profile counts as real use (`prod-`) — on purpose: it is the
  real thing being exercised (Ron: "you could easily argue that should count as non-dev anyway").
- **Reading them in GoatCounter:** filter real use with `/event/prod-` — a plain `prod-` also catches
  `contributor-prod-`. GoatCounter's own filter on Ron's address stays as a backstop; a VPN or a changed home address
  gets past it, which is why the labels don't rely on it.
- **Counts from before the change are mixed:** before 7.21.0 none had a label; from 7.21.0 the app's `dev-` meant
  "contributor mode or the dev site"; the bookmarklet's scripts' counts had no label until this design.

## 5. History — how it got here

- **2026-08-14 (relay phase 1):** the DEV and LOCAL bookmarklets send to the dev cloud server, so fetcher testing never
  touches production data. At that time every local server used the dev server too.
- **2026-10-13 (7.21.0) — contributor mode.** A private user running their own copy was sent to the dev server and saw
  developer behaviour. 7.21.0 sent private users to production and added contributor mode (`?contributor=on`, local
  servers only) for Ron's copy. With only one setting available, **contributor mode also picked the code set**: the dev
  server, the LOCAL / DEV bookmarklets, the orange look — and the app's counts became `prod-` / `dev-` (contributor or
  the dev site → `dev-`), one label for two questions.
- **2026-10-18 (7.22.0):** the relay worker labels its own counts `prod-` / `dev-` by which server it is.
- **2026-11-29 (menu v2.2.2):** a value that lingered in an Amazon tab sent a PROD fetch to the dev server after a DEV
  click. The lesson kept here: **the bookmarklet's code set is read from its link on every click, never stored.**
- **2026-12-04 (7.33.3):** the first once-per-browser counts (Welcome seen, the menu's first opening, the first import)
  — the menu's first-opening count labelled `prod-` / `dev-` by bookmarklet; the other bookmarklet counts stayed
  unlabelled.
- **2026-12-30 — the first stranger** used ReaderWrangler, seen only through the counts: Welcome → a key → a fetch →
  an import. Reading them that evening showed two gaps: the bookmarklet's counts had no label at all, so Ron's fetches
  and a stranger's looked the same (a VPN gets past GoatCounter's address filter); and `dev-` hid a real person on the
  dev site while Ron on production counted as a stranger.
- **2026-12-31 — this design** (Ron + Claude, in conversation): separate "who" from "which code set"; Ron's reasoning
  that local code is always dev; serve.py answering `codeset.js` from the folder's remotes; one shared decision; the
  query parameter on Amazon's page; the nudge.

## 6. Considered and turned down

- **A query parameter for the code set** (`?codeset=dev`): Ron — "a recipe for confusion. Forgetting to set (or reset)
  it will lead to wrong results." The remotes decide instead.
- **A hand-set git value** (`git config readerwrangler.codeset dev`): a developer would have to know to run it. The
  remotes already say it.
- **The page reading git's files itself:** a browser page can't read the folder's files (it would need a file picker),
  and serve.py can.
- **"A LOCAL bookmarklet means a contributor"** (Claude's first idea for Amazon's page): LOCAL only means local code —
  Ron: "Only the Contributor flag says it is contributor."
- **A contributor mark inside the bookmarklet's link** (a sub-task of the rename, 2026-12-30, dropped 2026-12-31): the
  query parameter on Amazon's page does the job without changing any bookmarklet link.
- **Storing the bookmarklet's code set in Local storage:** the v2.2.2 lesson — a stored value lingers between clicks.
- **The installer copying the shared function into the bookmarklet's link:** every change to it would mean everyone
  dragging a new bookmarklet; the menu loads the shared file from the site instead.
- **Not sending contributor counts at all** (instead of labelling them): a contributor's counts are how we see that
  counting works, and a dropped count can't be told from a broken one; GoatCounter hides a label with one filter.
