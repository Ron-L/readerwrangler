# Plan — #019 "A saved organization that can't be read is kept aside, never replaced at the next start" (sprint 16, phase 1; the backup chain's step 6)

> **Decided at the sprint-16 check-in (Ron, 2026-12-24/25 — these win over the plan below):**
> 1. **Saving reopens only when the restored backup brought the folders**; otherwise it stays paused and the receipt says
>    _"Saving is still paused — this backup doesn't have your folders either."_ ("Agreed")
> 2. **The sprint-13 words are kept** (the STORE-14 box, its advice, the strip's two button hints) ("Agreed") — except:
> 3. **A [Report a problem…] button, not directions:** the boxes' advice says _"If this keeps happening, tell us."_ and
>    offers the button, calling the one shared helper (`reportProblem.js`, window.RWReport) — Law 20 ("Yes").
> 4. **A test switch for Ron's own run:** `?test_unreadable_folders=on` on a local server in contributor mode makes that
>    one start behave as if the saved folders couldn't be read, WITHOUT touching them (the next normal start is the real
>    library); ignored on a public address, like the other contributor switches; the screen tests use it too ("Yes").
>
> **Decided at the after-build check-in (Ron, 2026-12-27, several rounds — "Yes!"):**
> 5. **No room to keep a copy:** a Restore that brings folders asks first — _"ReaderWrangler couldn't read the folders it
>    had saved in this browser, and there was no room left in this browser to keep a copy of them. Restoring this backup
>    replaces those old folders with the backup's, for good — they can't be recovered afterwards."_ **[Cancel] [Restore
>    anyway]** (GLOSSARY; the window's title "Restore Backup" still Proposed).
> 6. **The STORE-14 window, one case:** **Your folders couldn't be loaded** — _ReaderWrangler couldn't read your saved
>    folders and Book Lists in this browser, so for now all your books are in the Inbox. Your books themselves aren't
>    affected. The copy it couldn't read is kept in this browser, not deleted. If you report the problem, we may ask you
>    for it. If you have a backup, restore it. If this keeps happening, tell us._ **[Restore Backup…] [Report a
>    problem…]** · _(code STORE-14)_.
> 7. **The old-format fallback goes** (reading the folders and Book Lists where versions before 7.7.0 kept them): there
>    is effectively one user, whose browser moved long ago; a future change of where things are kept moves them at its
>    first start, never as a fallback when something fails (Ron: "no need for that check and that wording"). That piece
>    of #095 is done.
> 8. **"saved in this browser"** is the plain phrase (GLOSSARY).
>
> 9. **One window for both cases** (Ron, 2026-12-27, "Agreed" — after the fallback went, item 6's window covered only a
>    browser with no books, and the usual case still showed the older STORE-01 box). The window of item 6, in both:
>    - **With books** (saving pauses — code STORE-01): _ReaderWrangler couldn't read your saved folders and Book Lists in
>      this browser, so for now all your books are in the Inbox. Your books themselves aren't affected._ / _Until this is
>      fixed, ReaderWrangler won't save changes to your folders, so the copy it couldn't read isn't replaced. That copy is
>      kept in this browser, not deleted. If you report the problem, we may ask you for it._ / _If you have a backup,
>      restore it. If this keeps happening, tell us._ **[Restore Backup…] [Report a problem…]** · _(code STORE-01)_
>    - **Without books** (the copy kept aside first, saving goes on — code STORE-14): the same, without the Inbox sentence
>      and without "won't save changes…".
>    - **Dropped:** "A backup saved now will be incomplete…" — the backup's own name now says "(incomplete)" (#206).
>
> **Found the same day — a real loss (2026-12-27 21:04, Ron's browser, alpha.28):** the test switch's start saved Ron's
> September 1 folders (the old-format list, still in the browser) over his real organization: the stand-in pretended to
> keep the copy aside (so the hold stayed off), and the fallback found a folder list, so saving opened. Restored from the
> 12/24 backup the same afternoon (nothing lost: the books were identical). Guarded on the branch before it merges: a test
> of exactly that state; the switch writes nothing by itself (and never claims a copy it didn't keep); the old-format
> keys removed from the browser. The post-mortem names it as a bug no test caught.


_Read-only plan, written 2026-12-24 against `main` at 92e5509. Sources: TODO.md #019 (Decided 1–3, Found 1–4),
BACKUP-MARKERS-PLAN.md (decision 8; the plan's #019 section), BACKUP-MARKERS.md §7, GLOSSARY.md,
test/test_retired_claims.py; the held branch `fix/unreadable-organization` (its own commits 2ae9f6c, 8cd7276, f0df57d —
read in full as a diff against d262e14); on main: uiHelpers.js (readSavedOrganization), readerwrangler.js (the start,
the saves, clearThisLibrary, Restore), mobile.js (restoreOrganization, the reset lists), readerwrangler.html (the Erase
list), reset.js. Drift measured with `git merge-tree --write-tree --merge-base=d262e14 main f0df57d` (no refs written)._

**Waits on #206** (plan-206.md): Save Backup must already build from storage, so that "never lock out a backup"
becomes "an incomplete backup that says what's missing". Branch: `fix/unreadable-organization-2` off #206's tip (the
old branch stays as the archive). MOBILE_VERSION 1.15.0 → 1.15.1-alpha.N in commits touching mobile.js; cache-busters
for `uiHelpers.js`, `reset.js`, `readerwrangler.css`.

---

## How it comes back: **re-applied by hand from the held diff, not cherry-picked**

The plan said cherry-pick the three own commits. Measured today: the cherry-pick conflicts in **8 files, 22 places**
(readerwrangler.js 5, test/savedOrganization.test.js 5 — an add/add, uiHelpers.js 2, mobile.js 2,
readerwrangler.html 3, MESSAGE-CODES.md 3, readerwrangler.css 1, reset.html 1, plus both `dist/` files). The cause is
7.37.0, not noise: main already has the **reading half** of `readSavedOrganization` in a different shape (read-only,
old-format fallbacks, `damaged` / `text` — uiHelpers.js:114), and the start's reading was rewritten around it
(readerwrangler.js:5128-5136). The held version's `readSavedOrganization` *writes* — exactly what step 3 split off. So
the held commits' value is now the **design and the tests**, not the text. Re-applying their ~125 lines of app code by
hand against today's main is less work and less risk than resolving 22 conflicts where most "theirs" sides are wrong.

**Still needed from the held commits:** the state machine (`ORG_SAVE_MOVES`, `moveOrgSave`, `orgSaveRef` /
`orgSaveShown` — 2ae9f6c), `holdSaving`, the set-aside key `ORG_SET_ASIDE_KEY = "readerwrangler-state-set-aside"`, the
strip and its CSS, the reset-list lines, the phone's set-aside call, STORE-01 / STORE-14 (f0df57d's advice text is
superseded by decision 8), `test/ui/test_unreadable_org.py` (UNREAD-001..003) and 8cd7276's test-helper change
(`app.restore via=` in test/ui/rw.py — check it still applies; rw.py merges cleanly). **Not needed:** its
`readSavedOrganization` (main's replaces it), BACKUP-09 and its box (decided: never lock out a backup), the
"isn't saving any changes" title.

---

## 1. The build list (each with its failing test first)

**Step 1 — the set-aside, its own function** (uiHelpers.js; nothing calls it yet).
- Code: `ORG_SET_ASIDE_KEY`; `setAsideUnusableOrganization({ storage })` → reads through `readSavedOrganization`; when
  `problem` and there is text, copies it byte for byte to the second item; returns `{ problem, keptAside }`. The
  reading stays read-only (step 3 of the chain).
- Failing tests first (Node, test/savedOrganization.test.js): the held ORGREAD-003 (cut-short text copied byte for
  byte) and ORGREAD-006 (storage full → `keptAside: false`, original untouched) come back under **new IDs ORGREAD-009,
  -010** (003/006 are free, but the reading's tests already renumbered — keep one meaning per ID); a usable one → nothing
  written (ORGREAD-001 stays as is).
- A person sees: nothing.

**Step 2 — the start: kept aside first, then saving open or paused** (Decided 1, 2).
- Code (readerwrangler.js): `orgLoadedRef` (still a boolean on main, 1962; set at 5271, cleared at 5621 when another
  tab resets the book store; read at 5304, 5349, 5370, 5628, 6807 — 6807 goes with #206) becomes the held state
  machine — `loading → open | held | stopped` — read by the organization save (5304), the no-folder check (5349,
  5370), the status save (5628: saved while held too), the cloud push (~5380: never while held); the
  start calls `setAsideUnusableOrganization()` before anything saves; `holdSaving = problem && (!keptAside ||
  (books > 0 && no folder list found))` (main's `savedOrg.folders` already includes the old-format folders); while
  held the books are only shown in the Inbox (`fileHomelessBooks`, not a repair).
- STORE-01 (5130): when held → the decided title and advice (section 3, rows 2–3); STORE-14 when the copy is kept and
  saving opens (rows 5–6). Today's STORE-01 for a damaged item stays only for a case that no longer reaches it — check
  and remove if dead (unverified).
- Failing tests first: UI test_unreadable_org.py — UNREAD-001 (cut short: kept aside, nothing saved over it at the start
  or after a change), UNREAD-002 (another shape: the same), UNREAD-003 (no books: kept aside, saving opens, STORE-14).
- A person sees: yes — the box (STORE-01 / STORE-14).

**Step 3 — the strip, and Save Backup while paused** (the decided "never lock out a backup").
- Code: the strip (held `data-org-held`, `.rw-held-strip`) beside today's demo strip (~10216); its words (row 1); its
  [Report a problem…] (`copyForReport`, 1718) and [Restore Backup…] (`restoreBackup`, 6559). Save Backup while held
  writes an **incomplete backup** through #206's writer (the organization marked missing, its text carried as
  `unreadableText`), named `… (incomplete).json`, with #206's incomplete receipt. No BACKUP-09.
- Failing tests first: UNREAD-001's old "Save Backup refused" becomes "saves an incomplete backup that says so" — the
  file's folders/Book Lists/Searches are marked missing, its books whole, `unreadableText` is the saved text; the strip's
  words (and the retired claim below) are checked.
- `"isn't saving any changes"` goes into test_retired_claims.py (decision 8), beside "changes aren't being saved".
- A person sees: yes — the strip; Save Backup's incomplete file.

**Step 4 — the way out: a Restore reopens saving** ("Saving is back on").
- Code: Restore (after the organization is applied, ~7590) → `moveOrgSave('replaced')` and the receipt adds _Saving
  is back on._ — **unless** the kept-aside copy couldn't be made (then the original is the only copy; stay paused), and
  per question 1, unless the backup didn't bring the folders. Reset App: `clearThisLibrary('reset')` (7042) moves
  `replaced` and removes `ORG_SET_ASIDE_KEY`; **leaving the Demo Library (`'demo'`) does not remove it**.
- Failing tests first: a Restore from the paused state → "Saving is back on", the restored folders saved; the
  copy-couldn't-be-kept case stays paused; [Start with my own books] keeps the set-aside item; Reset App removes it.
- Also fixes #019 Found 3 for free: Restore's cloud send no longer reads the saved time (it's given it — #206 step E);
  a test: no STORE-13 warning after a Restore from the paused state with Cloud Sync set up.
- A person sees: yes — "Saving is back on."

**Step 5 — the other three places** (Reset App deletes everything — the old #043 item 13).
- Code: the "Something went wrong" screen's Erase list (readerwrangler.html:431), reset.js's list (6-), the phone's
  Reset list (mobile.js:2922 — **not** `PHONE_LIBRARY_KEYS` at 2910, which "Clear the Demo Library" also uses, 2927);
  the phone's `restoreOrganization` (mobile.js:90) calls `setAsideUnusableOrganization()` before saving the cloud's copy
  over this browser's.
- Failing tests first: each list holds the key (a Node or source-reading test, as test_reset_words.py reads sources);
  the phone keeps an unusable organization aside before the cloud's copy lands.
- A person sees: nothing.

**Step 6 (only if it stays small — else stays filed) — Found 2:** while paused, an Import still reads the unusable
organization in memory (~7379 area, unverified on today's lines): route it through the one reading and skip an unusable
one. Nothing is lost either way (nothing saves while paused).

### The task's own lists, ticked
**Decided 1–3**
1. Copy the text that couldn't be used before anything is saved — ✓ steps 1, 2 (and the phone, step 5).
2. Keep saving closed while books exist and no folder list was found; say "don't save a backup — restore one, or send
   us this" — ✓ closed (step 2); **words changed by Ron** (Q-059, decision 8): never lock out a backup — a backup now
   is incomplete and says so; "send us this" stays as Report a problem.
3. Before launch; check the reviewer's paths — ✓ (paths re-checked on today's main above).

**Found while building it 1–4**
1. A Restore after a failed start doesn't save its organization — ✗ stays filed (the state machine has no move from
   "loading"; #206 step C softens it: a backup after a failed start is now whole).
2. An Import reads the unusable organization while paused — step 6 if small, else stays filed.
3. STORE-13 on a Restore from the paused state with Cloud Sync — ✓ step 4 (via #206 step E).
4. The strip isn't measured by the readability test — ✗ stays with #139 / #138 (it uses the warning colours, defined
   in every theme).

---

## 2. What moved since the plan

1. **Cherry-pick → re-apply by hand** (above): 22 conflicts in 8 files, because 7.37.0 brought the reading half in a
   new shape. The plan expected "6 source files, all side by side".
2. **The reading is already shared and read-only** (uiHelpers.js:114): step 1 adds only the set-aside write, as its own
   function — the plan's "reading split" (its risk 9) is half built.
3. **The old-format folders are part of the reading now** (`foldersFromOldFormat`), so `foundFolderList` is simply
   `savedOrg.folders.length > 0` — the held code read FOLDERS_KEY itself.
4. **`orgLoadedRef` is still a boolean on main**; Reset App is `clearThisLibrary(why)` (7042); the phone's lists are
   `PHONE_LIBRARY_KEYS` (2910) + Reset's own (2922) — as the plan said.
5. **BACKUP-09 / -10 / -11 and STORE-14 are still free** on main (checked); BACKUP-09 is no longer needed (no refusal).
6. **The held STORE-01 advice** (f0df57d: "Don't save a backup — it would be missing them…") is superseded by decision
   8's advice; **the held strip's words** ("…so changes aren't being saved.") are superseded by the approved draft
   (row 1) — the retired-claims test already catches the old one.
7. **The words aren't in GLOSSARY.md yet** — the strip, the box and "Saving is back on" go in with the build.

---

## 3. Every word a person would see

| # | Where | Text | Status |
|---|---|---|---|
| 1 | The strip | ⚠️ _Your saved folders couldn't be read, so changes to your folders, Book Lists and Searches aren't being saved. Changes to your books — tags, notes, ratings — still are._ [Report a problem…] [Restore Backup…] | Approved draft (design §10.7) |
| 1a | The strip's buttons, on hover | _Copies the diagnostics, then lets you email us or report it on GitHub_ · _Your latest backup brings your folders back, and saving starts again_ | As built (sprint 13), never confirmed — question 2 |
| 2 | STORE-01 box, title (paused) | _Your saved folders, Book Lists and Searches couldn't be read, so changes to them aren't being saved for now._ | Decided (2026-12-22, item 8) |
| 3 | STORE-01 box, advice | _A backup saved now will be incomplete: it says what couldn't be read. If you have a complete backup, restore it: File → Restore Backup…. No backup? Tell us: Help → Report a problem…. What couldn't be read is kept in this browser._ | Decided (item 8 = the plan's question 7) |
| 4 | Retired claim | _isn't saving any changes_ → test_retired_claims.py | Decided (item 8) |
| 5 | STORE-14 box (kept aside, saving open) | _Your saved folders, Book Lists and Searches couldn't be read. A copy is kept in this browser, and ReaderWrangler started from an older list of your folders._ / _…started with an empty Inbox._ | As built (sprint 13), never confirmed — question 2 |
| 6 | STORE-14 advice | _If you have a backup, restore it: File → Restore Backup…. If this keeps happening, tell us: Help → Report a problem…._ | As built (f0df57d) — question 2 |
| 7 | Restore receipt, after a paused start | _Saving is back on._ | Approved draft (design §4, §8.4) |
| 8 | Restore receipt, paused and the backup has no folders | _Saving is still paused — this backup doesn't have your folders either._ | New — question 1 |
| 9 | Save Backup while paused | #206's incomplete receipt and `… (incomplete).json` | From plan-206 (its question 1) |

---

## 4. Questions for Ron

1. **Restoring a backup that doesn't have the folders, while saving is paused.** When your saved folders can't be
   read, saving them pauses until you restore a backup. But a backup can lack folders too — an incomplete one (for
   example one saved during this very pause), or a very old one. Restoring it brings the books back, yet your folders
   would still be the stand-in Inbox; if saving reopened then, that Inbox would be saved as your folders (the unreadable
   original stays kept aside, but nothing would show it). Recommend: saving reopens only when the backup brought the
   folders; otherwise it stays paused and the receipt says "Saving is still paused — this backup doesn't have your
   folders either."

2. **The words built in sprint 13 that you haven't seen yet.** Three pieces were written when this was first built
   and never shown to you: the box when the folders couldn't be read but a copy was kept and the app went on ("Your
   saved folders, Book Lists and Searches couldn't be read. A copy is kept in this browser, and ReaderWrangler started
   from an older list of your folders" — or "with an empty Inbox"), its advice ("If you have a backup, restore it: File
   → Restore Backup…. If this keeps happening, tell us: Help → Report a problem…."), and the strip's two button hints
   ("Copies the diagnostics, then lets you email us or report it on GitHub"; "Your latest backup brings your folders
   back, and saving starts again"). Recommend: keep them as they are.

---

## 5. Risks

1. **Leaving the demo must not delete the kept-aside copy** — `clearThisLibrary` and `PHONE_LIBRARY_KEYS` are shared
   with leaving the demo; the key goes only into Reset's own lists. A test each.
2. **The state machine touches every save gate.** A gate missed (the status save, the no-folder check, the cloud push,
   the view-settings save) either saves a stand-in or stops a save that should run. The comb: every reader of
   `orgLoadedRef` today (git grep) becomes a reader of the state — a site map before editing (CLAUDE.md's class-of-sites
   rule).
3. **The reading must stay read-only** (#206's writer reads through it): the set-aside is called only by the start and
   the phone. ORGREAD-001/002 and test_stored_library.py hold it.
4. **An incomplete backup made while paused, restored later in the same browser,** is the question 1 case.
5. **The phone** saves the cloud's copy over an unusable organization (after setting it aside) — as built; no pause on
   the phone (it has no Save Backup; the cloud copy is a whole organization).

---

## 6. Size and Ron's testing

**M− → M — about 1 to 1½ days** for a human developer: re-applying the state machine and its gates (half a day with the
site map), the strip and boxes (2–3 h), the reset lists and the phone (1–2 h), the three UI tests reworked plus the new
ones (half a day).

**Needs Ron's own testing:** the strip and the box in all four themes (the readability test doesn't measure the strip
yet); a real paused start — this needs the saved organization damaged by hand (Diagnostics doesn't offer it; the
screen tests do it), so Ron's check is mostly reading the words on a test page the sprint can set up in hidden Chrome
and screenshot.

---

## Noticed, not in scope
1. The strip's [Restore Backup…] hint promises "saving starts again" — true only under question 1's rule; if Ron
   chooses otherwise, the hint changes with it.
2. The held branch's `test/ui/rw.py` change (8cd7276: menu helper fenced, `app.restore via=`) — merges cleanly by
   itself; check it's still wanted against 7.37.0's helpers.
