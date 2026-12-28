# Sprint 16, second half — plan: #138's phone screens + #063's shadows (read-only, rule 7 phase 1)

> **Decided at the check-in (Ron, 2026-12-28 — all "Agreed"; these win over the plan below):**
> 1. **#138 closes whole:** this half also measures the 9 windows on the catalogue's LATER list and the 3 start screens
>    ("couldn't load", "Something went wrong", "still can't start after restoring") — part C.
> 2. **The site pages' shadows here,** inside each page's own theme rules, as their colours were (12-25 decision 2); #064
>    keeps its place and the shared file — part B′.
> 3. **The dark themes keep today's shadow strength, defined once per level** (the "one place" of #063 Decided 4); **the
>    phone's covers' shadow falls straight down** like every other. Ron judges both from before/after pictures.

Planned read-only on 2026-12-28, 16:36 to about 17:20, from `main` 1f2c261 (level with sprint-16) in the backup-chain
copy, detached; nothing in any repository changed. The phone was measured in hidden Chrome with throwaway scripts in this
folder: `phone_probe2.py`, which writes `phone_probe2_log.txt` and its screenshots in `phone_shots/`. They used the
readability test's own measure, `rw.App.readings`, with `App(relay=True)`, the FIXTURE restored, and a 390×844 tab set
to the compact view, the way `test_phone_start.py` does it. Shadows were counted by `shadow_scan.py`
(`shadow_scan_out.txt`).

Scope, as briefed: (1) the phone's screens (#138); (2) the shadows' named levels (#063 Decided 4). **Not** the strips,
which moved into #139. Anything of #139's I found is marked **→ #139**.

---

## 0. The two planning checks (HOW-WE-WORK step 3, "Planning a candidate (rule 7) checks two things")

**Check 1: does a tie to another task name that task's place, and does it pull it forward?**
- **#139** ("Every strip that asks for your attention gets noticed", Before launch, 26th of its 36 tasks). The phone has
  strips too: the demo strip, the "📡 Newer library available" banner, the cloud note, the storage notice, and the
  "Add to Home Screen" hint. They go to #139 under its Decided 1, "everything under the menu bar **or along an edge**".
  Nothing in this plan builds them, so nothing is pulled forward. A flag for #139: the phone's "Newer library
  available" banner still has the fixed light gradient (`#dbeafe → #ede9fe`, mobile.js:3224) that the computer's bar
  had before 7.34.0. Its text is a fixed dark colour too, so it reads in every theme; it only looks light in Dark.
- **#064** ("Site pages use the shared named colors…", Before launch, if it fits, 14th). The site pages' shadows (index.html
  19 hand-written, security.html 7, tutorials.html 1) are #063's by its "How", which lists the site pages. If they move
  to #064, that's a split (check 2), so I ask first (question 3). #064 keeps its place either way: question 3 moves
  work *into* it, not it forward.
- **No other tie.** The fetchers' and bookmarklet's panels on Amazon's page are outside #063 by its own decision
  (2026-10-22: "NOT the fetchers / nav hub"), so their 13 shadows stay out of this plan. That is not a tie.

**Check 2: does every split leave only whole tasks?**
- **#063 closes whole** with this plan, if question 3 says the site pages' shadows go *into* #064's Decided list (a
  whole move, the way #043 → #206 was done). If not, they're built here.
- **#138 does NOT close whole with the brief's scope alone.** Two kinds of what a person reads are still unmeasured,
  and neither is a strip:
  1. **Nine computer windows on the catalogue's `LATER` list** (test/ui/surfaces.py:714): Start with my own books,
     📚 Your books from Amazon are ready, Review Duplicates, the book store gone window, Sync data check failed, New
     folder is hidden, Restore your data, Your folders couldn't be loaded, Restore Backup (the too-full one). All say
     "next sprint". Two of them sit next to strips, but they are **windows** (`<Dialog>`s), which #138 Decided 1 names.
  2. **The start screens in readerwrangler.html**: "ReaderWrangler couldn't load", "Something went wrong", and "still
     can't start after restoring". They're built as plain page elements (no JSX), so no finder sees them and they're
     not in the catalogue at all.

  For #138 to close whole, both go into this half (build steps 13–15; question 1). Otherwise they need a task of their
  own, named now.

---

## 1. What's true today — measured

### 1a. The phone's screens a person reads (mobile.js) and how a test reaches each

| # | Screen / popup | In the code | Reached in a test |
|---|---|---|---|
| 1 | Home (the dashboard: shelves of covers, folder tiles) | `Dashboard` (mobile.js:1574) | the compact tab, a library (relay + restore, as test_phone_start.py) |
| 2 | The folder drawer | `FolderDrawer` (:702), `activeOverlay === 'drawer'` | tap **Folders** (aria-label) |
| 3 | The ⋮ menu (theme, view, Sync, Help & About, credentials) | `AppMenu` (:930), `'menu'` | tap **Menu** |
| 4 | A folder, Book List or Search | `FolderView` (:1903), `currentNav.view === 'folder'` | drawer → a folder's name |
| 5 | A book's details | `BookDetailView` (:2118), `'detail'` | tap a cover (the fixture's covers are placeholders, so it needs the cover tile's locator, not `img`) |
| 6 | Search results, with chips | `SearchView` (:2321), `'search'` | tap **Search books**, type |
| 7 | The pairing screens: prompt, manual entry, success (scanning needs a camera, so by eye) | `pairingScreen` 'prompt' / 'scanning' / 'success' (:3069–3160) | a fresh phone context with no key |
| 8 | The loading screen | `if (loading)` (:3169) | held relay (test_phone_start.py's `relay_down`) |
| 9 | The menu's credentials view (Show credentials) | `showCreds` (:933) | ⋮ → Sync → Show credentials |
| — | **→ #139:** demo strip (:3314), "Newer library available" (:3221), cloud note (:3201), storage notice (:3185), Add to Home Screen (:3401) | | |
| — | **By eye:** the two `confirm()` boxes (Unpair, Reset): the browser draws them, and no theme reaches them | | |

A completeness finder for the catalogue is cheap and exact: the phone's screens are the values the code compares
`currentNav.view`, `activeOverlay` and `pairingScreen` to (plus `loading` and `showCreds`). A new value is a new
screen, and test_surfaces_listed.py fails until it's listed. That's #138 Decided 3 for the phone.

### 1b. Measured, all four themes

(Pieces of text below the standard, out of all measured; the worst kinds, each colour pair once.)

| Screen | Light | Dark | HC light | HC dark | The failures, and the likely fix class |
|---|---|---|---|---|---|
| Home (dashboard), 350 pieces of text | **31** | **26** | **31** | **26** | Cover badges: white on SAMPLE amber **2.00–2.11**, BORROWED/LIBRARY teal 2.40–2.43 (a fixed table, §1c 1). The ownership label on placeholder covers: grey on beige **1.92** (Light), 2.21 (HC light), 2.47 (Dark), 3.06 (HC dark) (a pair that fails as defined, §1c 3) |
| The folder drawer, 64 | 0 | **37** | 0 | 0 | Dark only: the section headings and arrows `#9eafc3` on the Dark section tints (`#4f4a36`, `#224b4e`): **3.97–4.29**. Named pair: Dark's `--section-*` tints are too light for its muted text |
| The ⋮ menu, 25 | 1 | 3 | 1 | 2 | The green "●" `#16a34a`: 3.30 on white, 4.44 on navy. **Unpair** `#dc2626`: **3.03** (Dark), 4.10 (HC dark). Hard-coded colours, §1c 2 |
| A folder (The Test Saga), 28 | 1 | 1 | 1 | 1 | Only the LOCAL chip (white on `#6366f1`, 4.47, shown on a local server only) |
| A book's details, 31 | 3 | 3 | 3 | 3 | **View on Amazon**: white on orange `#f97316`, **2.80** in every theme (hard-coded); the LOCAL chip |
| The pairing screen (no key), 15 | 0 | 0 | 0 | 0 | 1 by eye (the logo) |
| Search | (0 of 28) | (0) | (0) | (0) | **Not really measured**: typing in the header didn't open the results in the probe, so only the header was read. The build's opener must reach the results |
| Loading, manual entry, success, credentials | — | — | — | — | Not measured in the time box: the build's openers (step 2) |

**What it tells:**
- The phone's own screen colours mostly hold: the drawer passes in three themes, and the pairing screen in all four.
- The failures are **fixed colours that ignore the theme**: the badges, View on Amazon, Unpair, the green dot.
- There are two failing **named pairs**: Dark's drawer section tints, and the placeholder cover's label.
- Measuring note: the phone remembers where you were (`readerwrangler-mobile-nav`) across reloads, so an opener must
  clear it first or "home" shows the last folder. The first probe stumbled on exactly that.

### 1c. Fixed colours on the phone (the likely fix classes)

1. **Cover badges, one fixed table** (mobile.js:1232–1243): SAMPLE `#f59e0b`, BORROWED/LIBRARY `#14b8a6`, PRIME/KU/…
   `#a855f7`, `?` `#6b7280`, all with white text at opacity 0.9. White on amber measures **2.00** in every theme. The
   computer has its own copy of the same table (readerwrangler.js:18371, Tailwind classes). That's two copies (Law 22),
   so one shared table of named badge colours fixes both.
2. **Hard-coded text and button colours** on about 20 lines: the error red `#dc2626` (×4), the green dot `#16a34a`
   (the menu's "●", 3.30 on white), the pairing buttons `#4f46e5` / `#2563eb` with `#fff`, the price badges `#22c55e`
   / `#f97316` / `#6b7280`, the rating star `#facc15`, and the LOCAL chip `#6366f1` with white (4.47, just under). Fix
   class: **named colour missing**. Each becomes a theme name (most already exist on the computer: `--text-danger`,
   `--bg-accent`, `--text-on-accent`…).
3. **The ownership label on a placeholder cover** ("Owned as wishlist", grey on the beige placeholder, 1.92–1.94 in
   Light): its colour comes from the placeholder's fixed tints (`--bg-book-placeholder` fallback `#d4c5a9`). Fix class:
   a pair that fails as defined.
4. Hard-coded **shadows** (7) and see-through **backdrops** (2): the shadows are in §1d; the backdrops are fine (they
   dim, they carry no text).

### 1d. Shadows — the inventory (shipped app and site pages; not dist/, tests or tools)

**Already named:** `--shadow-card`, `--shadow-elevated`, `--shadow-modal` are defined in all four themes
(readerwrangler.css:112–114, 207–209, 341–343, 432–434). **Only `--shadow-modal` is used** (6 uses, all in
readerwrangler.js); `--shadow-card` and `--shadow-elevated` are used nowhere.

| Where | Hand-written values | Tailwind shadow classes |
|---|---|---|
| readerwrangler.js | 26: 17 `boxShadow:` (+6 `var(--shadow-modal)`), the rest `box-shadow:` in CSS strings | 54: `shadow-lg` 31, `shadow-2xl` 14, `shadow-xl` 4, `shadow` 3, `shadow-sm` 2 |
| readerwrangler.css | 27, of which 8 are Dark and HC-dark's own copies of `.shadow`, `.shadow-lg`, `.shadow-xl`, `.shadow-2xl` (hand-tuned, stronger) | (the override rules) |
| mobile.js | 7: cover lift `4px 4px 8px 2px rgba(128,128,128,.5)` ×2, `2px 2px 4px 1px …` ×2, cards `0 4px 12px rgba(0,0,0,.15)` ×2, the install hint's upward one | 0 |
| logkit/logger.js | 2 (the red bar, the problem box) | 0 |
| readerwrangler.html | 1 (the start screen's button) | 0 |
| reportProblem.js | 1 (its box) | 0 |
| reset.html / reset.js | 0 | 3 (`shadow-xl`, `shadow-2xl` ×2) |
| index.html | **19**, many per theme by hand (`0 10px 15px -3px rgba(0,0,0,.1/.3/.4/.5/.6)`) | 0 |
| security.html | 1 (its own Dark override) | 6 `shadow-md` |
| tutorials.html | 1 | 0 |
| *Out of scope:* the fetchers ×5, bookmarklet-nav-hub.js ×3 (Amazon's page) | 8 | |

**The values, by what they do.** Most "shadows" are elevation, and some only use the same property:
1. **Elevation, small (a card, a cover, a chip):** `0 1px 2–3px`, `0 2px 4–8px`, `0 4px 6px rgba(0,0,0,.1)` ×6, Tailwind
   `shadow-sm` / `shadow`. About 25.
2. **Elevation, a popup (menus, hover cards, notes, the drawer):** `0 4px 12px .15` ×4, `0 4px 16px .2`, `0 10px 15px
   -3px` / `shadow-lg` ×31. About 40.
3. **Elevation, a window:** `var(--shadow-modal)` ×6, `shadow-2xl` ×16, `shadow-xl` ×5, `0 20px 60px .3` (the report
   box), `0 10px 30px .3` (the problem box). About 30.
4. **Not elevation** (each keeps its own name or stays as is):
   - focus rings `0 0 0 3px …` ×3
   - the chosen-item bar `inset 3px 0 0 var(--border-mark…)` ×3 (#138 round 4, already named)
   - two pulse animations (keyframes)
   - the folder "stack" 3D effect (offset hard shadows, two themes by hand)
   - `none` ×4

**What's wrong today:**
- Three named levels exist and two are unused.
- Tailwind's classes get a stronger copy only in Dark and HC-dark, through 8 hand-copied rules; HC-light and Light use
  Tailwind's defaults.
- The hand-written values in JS ignore the theme. The phone's cover lift is a grey `rgba(128,128,128,.5)` offset
  down-right, while everything else is black straight down. That's the "one direction" problem in #063 Decided 4's
  origin.
- The site pages repeat per-theme values by hand.

---

## 2. The build — numbered, failing tests first

**Part A — the phone's screens (#138)**
1. **Tier 1, failing first:** `test_surfaces_listed.py` gains SURFACE-00x, "every phone screen in the code is in the
   catalogue". The finder reads mobile.js for the values compared with `currentNav.view`, `activeOverlay` and
   `pairingScreen` (plus `loading`, `showCreds`). It fails today: the catalogue has no `phone` kind.
2. surfaces.py: the `phone` kind. The nine phone screens of §1a, each with an opener (the drawer, the menu, a folder, a
   book, search, the pairing prompt, manual entry, success, loading, credentials), and a shared set-up `Ctx.phone()`:
   `App(relay=True)`, restore, a compact tab, as test_phone_start.py does. The camera's scanning screen and the
   `confirm()` boxes go on the by-eye list with the reason.
3. test_readable.py: four new cells (READ-024–027, the phone per theme). The phone tab is a second page in the same
   App, so the existing cells are untouched. They fail today (§1b).
4. Fix: **one shared badge table** for the computer and the phone (named colours per theme; white text only where it
   measures 4.5). A tier-1 check in the existing colour-name test: no badge colour outside the table.
5. Fix: the phone's hard-coded text and button colours → the theme's names (about 20 lines, §1c item 2).
6. Fix: the placeholder cover's label pair (§1c item 3) → a name that passes on the placeholder tint in each theme.
7. 👁 Ron: phone screenshots before and after (RW_READ_SHOTS), all four themes.

**Part B — the shadows' named levels (#063 Decided 4)**

8. **Tier 1, failing first** (in the existing colour-name test, `test_theme_names`-style, no browser):
   - every elevation shadow in readerwrangler.js, mobile.js, readerwrangler.css, logkit and reportProblem.js is
     `var(--shadow-…)`, except the listed not-elevation kinds (§1d item 4);
   - each `--shadow-*` name is defined in all four themes;
   - the count of hand-written elevation shadows only goes down.

   It fails today on about 50 values.
9. readerwrangler.css: **four elevation levels**, each defined once per theme. `--shadow-raised` is a card, a cover
   or a chip. `--shadow-popup` is a menu, hover card, note or the drawer. `--shadow-modal` is a window (it exists).
   `--shadow-strip` is the upward shadow of an edge bar (one use today; #139 will use it). Today's unused
   `--shadow-card` / `--shadow-elevated` are renamed to the first two, so there's no third set. The dark themes'
   values go in their blocks (Decided 4: "the dark themes soften them in one place"; question 4).
10. Tailwind's `shadow`, `shadow-sm`, `shadow-lg`, `shadow-xl` and `shadow-2xl` point at the levels in **one rule per
    class for all themes** (`.shadow-lg { box-shadow: var(--shadow-popup) }`…), and Dark and HC-dark's 8 hand-copied
    rules go. That's the same move as 7.38's colour table, with no edits on screens.
11. The hand-written values in readerwrangler.js (17), mobile.js (7), logger.js (2), reportProblem.js (1) and
    readerwrangler.html (1) → `var(--shadow-…)`. The phone's grey diagonal cover lift becomes the straight-down
    `--shadow-raised` (👁).
12. Site pages: per question 3, either each page's shadows move onto its own theme rules as the same four levels
    (index.html 19, security.html 7, tutorials.html 1, reset 3), or that work is written into #064.

**Part C — so #138 closes whole (question 1)**

13. The nine `LATER` windows: an opener each, using the set-ups their own tests already have (test_waiting_books.py,
    test_reset.py, test_unreadable_org.py UNREAD-003/-013, test_emergency.py…). They come off `LATER`; `LATER` keeps
    only the strips' entries, pointing at #139.
14. The start screens: a finder for readerwrangler.html's three screens (their titles), and openers that block a script
    ("couldn't load"), throw at start ("Something went wrong"), or set the emergency-restore flag. That's the way
    test_load.py / test_emergency.py reach them. Measured in all four themes, on the computer and the phone.
15. Fix what 13–14 find (unknown until measured; the start screens use `var(--text-muted,#64748b)` fallbacks and a
    fixed `#2563eb` button, so likely few).

Then the merge's full run; READ-001–027 in the before/after table for Ron.

---

## 3. Size (S ½ day · M 1½ · L 4, ± a quarter)

| Part | Size | Why |
|---|---|---|
| A. The phone's screens: finder, 9 openers, 4 cells, the fixes | **M** (1½) | The set-up exists (test_phone_start.py). The fixes are about 20 lines plus one shared badge table |
| B. Shadows: 4 named levels, one Tailwind table, about 30 JS values, the tier-1 test | **S+** (⅝) | No layout changes, all mechanical. Most of the risk is in Ron's look (question 4) |
| B'. Site pages' shadows (if kept here, question 3) | **S−** (⅜) | 30 values in 4 pages, inside their own theme rules |
| C. The 9 LATER windows + the start screens | **M−** (1⅛) | Openers need set-ups that exist in other tests; the start screens need one new finder |
| **Together** | **about 3¾ days of work (L−)** | A + B + C; with B', about 4 |

---

## 4. Questions for Ron

1. **#138 can't close whole with only the phone added: may this half also measure the nine computer windows still on
   the "later" list, and the start screens?** The 12-28 correction moved the strips to #139 so that #138 and #063
   close whole this sprint. But the readability test's catalogue still lists nine computer windows as "next sprint":
   Start with my own books, Your books from Amazon are ready, Review Duplicates, the "another tab reset the app"
   window, Sync data check failed, New folder is hidden, Restore your data, Your folders couldn't be loaded, and the
   too-full Restore Backup. Each needs a particular set-up to appear. They are windows, not strips, so #139 doesn't
   cover them. Neither does it cover the three start screens ("ReaderWrangler couldn't load", "Something went wrong",
   "still can't start after restoring"), which aren't in the catalogue at all. Without them #138 stays open, which is
   what the correction was meant to stop. Adding them costs about a day (their set-ups already exist in other tests).
   **Recommend: yes, add them to this half (build part C), so #138 closes whole in 7.39.0.**
2. **The site pages' shadows: fix them here, or move them into "Site pages use the shared named colors…" (#064)?**
   #063's shadow decision covers the site pages too. The home page alone has 19 shadows written by hand, several
   repeated once per theme; Security has 7 and Tutorials 1. For the site pages' colours you chose (12-25, decision
   2) "fixed now, inside each page's own theme rules; the shared file stays with #064". Doing the shadows the same
   way is about a third of a day, and #063 then closes whole without touching #064. **Recommend: here, inside each
   page's own rules, the same as the colours.**
3. **👁 How should shadows look in the dark themes, and on the phone's covers?** Your shadow decision says the dark
   themes "soften them in one place". Today Dark and High-contrast dark make them *stronger* (black at 50–80%), copied
   by hand in 8 rules. On a dark page a black shadow barely shows, and since 7.38.0 every window and menu also has a
   measured edge that separates it. Separately, the phone's covers have a grey shadow that falls down and to the right,
   while every other shadow falls straight down. **Recommend: keep the dark themes' current strength, now defined once
   per level, and make the phone's covers fall straight down like everything else. You judge both from before/after
   screenshots in all four themes.**

---

## 5. Noticed, not in scope

1. **The cover badge table exists twice**: the phone's (mobile.js:1232, hex) and the computer's (readerwrangler.js:18371,
   Tailwind classes). Step 4 makes it one (Law 22). Did the computer's badges pass in 7.38? The same white-on-amber
   pair would measure about 2.1 there too. I didn't check; step 3's cells and READ-008 will show it.
2. **#139:** the phone's five strips (§1a), and the "Newer library available" banner's fixed gradient (check 1).
3. **TODO.md's "Before launch" says "Target: January 2027."** HOW-WE-WORK rule 6: "Words about the future say what's
   planned, never when." (Not touched: read-only, and TODO is Ron's to change.)
4. **Already reported, still true:** three of the four resets don't clear the old `readerwrangler-booklists` item
   (reset.js, the "Something went wrong" erase list, the phone's PHONE_LIBRARY_KEYS).
5. **The search screen's opener**: in the probe, typing in the header's search box didn't show results within 1.2 s,
   even with Enter. Either the view needs a further tap, or it filters the folder in place. The build must find the
   real way in (find the live handler first).
6. The fetchers' and bookmarklet's 8 shadows (Amazon's page) stay outside #063 by its 2026-10-22 decision. Nothing
   to do; listed so the count adds up.
