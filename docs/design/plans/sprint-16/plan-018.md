# Plan — #018 "The 'Something went wrong' screen: when the app didn't load, say so — never recommend a reset" (sprint 16, phase 1; the backup chain's step 7)

> **Decided at the sprint-16 check-in (Ron, 2026-12-25, after several rounds — "Yes!"; these win over the plan below,
> including its "three buttons" design and its words table):**
> 1. **"Couldn't load"** (one of the app's own files didn't arrive — the internet connection to the website, not the
>    relay, not the browser's storage):
>    **ReaderWrangler couldn't load** — _Part of the ReaderWrangler app didn't arrive from the internet, so it couldn't
>    start. Check your internet connection, then reload the page. Your library in this browser is safe — it wasn't
>    touched._ **[Reload the page]** — no reset offered (it would only erase a library that's fine).
> 2. **"Something went wrong"** (everything arrived; the app stopped with an error):
>    _ReaderWrangler loaded, but stopped with an error while starting. Reload the page to try again — that's often enough
>    to fix it._ **[Reload the page]** · _If you see this page again after the reload, the button below fixes most
>    problems:_ **[Save, reset and restore…]** · _It does three things, in order: 1. Saves your books, folders and
>    settings to a backup file — you choose where. 2. **Erases everything ReaderWrangler keeps in this browser.** Step 3
>    is what brings it back. 3. Reopens ReaderWrangler and asks you to restore the file you just saved. If the save
>    doesn't work, nothing is erased._
> 3. **ONE button, not three** (Ron's idea): Save → (only if the save worked) erase → reopen; after the reopen the
>    browser needs one more click to open a file window: _"Now restore the file you just saved, (file name):"_
>    **[Restore it]**. No separate Reset button on this screen — the reset page is the way to erase without saving.
> 4. **The save's lines:** _Saving your data…_ · _Saved: (file name) (3,295 books)._ · _Save cancelled — nothing was
>    saved._ · failed: _Your data couldn't be saved to a file. Don't reset — your library is still in this browser, and a
>    reset would erase it. Tell us, and we'll help:_ **[Report a problem…]**
> 5. **After restoring, if it fails to start again:** _ReaderWrangler still can't start after restoring, so the problem is
>    probably in your data. Tell us, and we'll help:_ **[Report a problem…]** — known by a FLAG,
>    `readerwrangler-emergency-restore`, whose value is the time step 3 set it; a normal start clears it; the error screen
>    trusts it only for about a day (a stale flag can't mislabel a later failure). The Security page and SECURITY.md get
>    its line in the same release: _"Whether an emergency restore just happened, as the time it was done — removed at the
>    next normal start."_
> 6. **The reset page's first line:** _Use this page if ReaderWrangler won't open. You can save your data to a file
>    first, then reset to start over._ ("damaged data" retired in test_retired_claims.py). **Ron's warning wording goes
>    to #052** ("Reset App: one honest message in all four places"), so all four reset messages change together:
>    _⚠ This can't be undone. It erases ReaderWrangler's data in this browser — your books, folders, Book Lists and
>    settings. To get them back, restore a backup file afterwards. Without one, you'd import your books again and redo
>    your organizing._
> 7. **When the save can't run on the reset page** (a script didn't download): the button stays visible, greyed out,
>    with the reason under it — _"Saving a file isn't available on this page right now — reload it to try again."_
>    (Law 16).
>
> **Decided at the after-build check-in (Ron, 2026-12-27):**
> 8. **The phone gets no Save, reset and restore** on its screen ("agreed"); **the "Restore your data" window's words as
>    built** ("agreed").
> 9. **No timer before erasing.** With the browser's file window (Chrome, Edge on a computer) the erase already waits for
>    the file to be written. Without one (Firefox, Safari, or the window refused) the file goes as a download, and a
>    browser gives the page no signal when a download finishes — so the 2-second wait goes, and the person confirms:
>    _"Your backup is downloading. Check that it's in your Downloads folder, then press **[Erase and restore]**."_ Nothing
>    is erased until they press it. (Ron: "I've been burnt too many times using timers and hoping for the best." — "yes")
> 10. **The "couldn't load" screen keeps no Reset** (it would erase a library that's fine, and the app still wouldn't
>     start) and gains one sentence for when reloading keeps failing: _"If reloading doesn't help, the website part of the
>     app comes from may be down — try again later."_ ("agreed"). The lasting fix is the outside-code-libraries task,
>     item 6 (every script from our own site); it also covers the unpinned `react@18` address.


_Read-only plan, written 2026-12-24 against `main` at 92e5509. Sources: TODO.md #018 (Decided 1–3, Found 1–6),
BACKUP-MARKERS-PLAN.md (decision 9; the plan's #018 section), BACKUP-MARKERS.md §5 and §7, GLOSSARY.md,
test/test_retired_claims.py; the held branch `fix/error-screen` — its own commits 92e3254, d322416, 560d67c, read as the
diff df490d0..560d67c (df490d0 is #019 squashed into it; 5869731 is a TODO-only commit) and its `saveMyData.js` in full;
on main: readerwrangler.html (the screen ~370-450, the Erase list 431, the script order 142-174), reset.html, reset.js,
backupWriter.js, mobile.js:53, readerwrangler.js:156, test/ui/test_emergency.py, test/ui/test_reset_page.py. Drift
measured with `git merge-tree --write-tree --merge-base=df490d0 main 560d67c` (no refs written)._

**Waits on #206 and #019** (both touch readerwrangler.html, reset.js and test/ui/rw.py; the Erase list must already
hold #019's kept-aside key). Branch: `fix/error-screen-2` off #019's tip. MOBILE_VERSION 1.15.1-alpha.N (mobile.js
changes); cache-busters for `backupWriter.js`, `uiHelpers.js`, `bookFields.js`, `reset.js` on the pages that gain them.

---

## How it comes back: **the screen half cherry-picked; the file half rebuilt on the writer**

Drift is still trivial: the three commits conflict in **4 source files, 4 places, all stamps or one script tag** —
ORGANIZER_VERSION (beside 7.37.0's new FETCHED_COPY_VERSION, readerwrangler.js:163-166), MOBILE_VERSION,
reset.html's script lines (storage.js / reset.js stamps beside the held `saveMyData.js` tag), readerwrangler.html's
old error-capture script (main also moved relay-client.js's stamp) — plus `dist/` and MESSAGE-CODES.md (regenerated
anyway). reset.js and test/ui/rw.py merge cleanly. So: cherry-pick 92e3254, d322416, 560d67c; resolve the stamps;
then **replace every `RWSaveMyData` use with the writer** and do not bring `saveMyData.js` / `test/saveMyData.test.js`
back as files (their reader already lives in backupWriter.js `readBooks`; the raw-file part became the database file,
#147, after launch).

**Still needed from the held commits:** the page's first script recording failed scripts and errors
(`_failedScripts`, `_loadErrors`); `whyAppDidntStart()`; the screen's two forms ("couldn't load" — Reload, no Reset;
"broke" — Reload, the save, Reset); the empty-page catch (React removed the start screen and drew nothing); the start-up
timer stopped at the **end** of readerwrangler.js and mobile.js, once drawn (today at the top: readerwrangler.js:156,
mobile.js:53); `if (window.rwLog)` before the view line; EMERG-007..017 (minus the saved-file ones, reworked).
**Not needed:** `saveMyData.js` as its own script, its "It isn't a backup…" words, SAVEFN- tests, EMERG-011 as
written (it reverses).

---

## 1. The build list (each with its failing test first)

**Step 1 — the screen tells "couldn't load" from "broke"** (Decided 1; cherry-pick).
- Code: as above; the "broke" form's save slot (`emergencySave`) stays empty in this step.
- Failing tests first (UI, test/ui/test_emergency.py, as held): EMERG-013 (the app's code refused → "couldn't load —
  check your connection", no Reset), EMERG-014 (React refused), EMERG-015 (the code never arrives), EMERG-016 (the
  logging kit refused — the start screen no longer stays up for good), EMERG-017 (a crash while first drawing →
  "Something went wrong"), EMERG-007's "no longer blames damaged data". EMERG-001..006 keep passing.
- **"damaged data" goes into test_retired_claims.py** (the claim was found 2026-11-22 and never filed — CLAUDE.md's
  rule) — which makes reset.html:38 fail too, so its one sentence is fixed here (question 2). The held commit's HTML
  comment quoting "damaged data" (readerwrangler.html) must be reworded, or the test trips on it.
- A person sees: yes — both screens.

**Step 2 — "Save my data to a file first" saves a real backup** (Decided 2; rebuilt on the writer).
- Code: one small piece in backupWriter.js — `addEmergencySave(container, { from, appVersion })` — draws the button,
  its sentence(s) and a status line, and on click runs `saveFile({ name: backupFileName(…), build: async () =>
  buildBackup(await readStoredLibrary(), { key: 'include', fetcherVersion: 'emergency', appVersion }) })` (#206's
  name rule: `… (incomplete).json`, `… (demo).json`). The screen calls it in the "broke" form only.
- The key sentence (decision 9) shows **only when the file will hold a key** (a key in this browser, not the demo) —
  else it would be false. Logged, not asked.
- Failing tests first: EMERG-008 rewritten (the saved file is a backup: "3.0", `isBackup`, the books and the
  organization; the key kept, last); **EMERG-011 reverses** (Restore Backup opens the saved file and restores it);
  EMERG-009 (file window closed → nothing saved, says so), EMERG-010 (no file window → a download); **EMERG-012
  stays** (an empty browser: no book store made — now on the writer's reader); a new one: the saved organization
  unreadable → the file is incomplete, named so, and its status line says so.
- A person sees: yes — the button, its sentences, the status line.

**Step 3 — the reset page offers the same save** (Decided 2).
- Code: reset.html loads `uiHelpers.js`, `bookFields.js`, `backupWriter.js` before reset.js (checked: no top-level name
  clashes with reset.js's three — `STORAGE_KEYS`, `clearLocalStorage`, `showBlockedNotice`; storage.js already loads
  there and opens no database by itself); a `resetSave` slot above Reset App; reset.js calls `addEmergencySave` with no
  `appVersion` (the reset page has no APP_VERSION — the file says `null`). If the writer isn't there (a script didn't
  download), the slot says so — question 3.
- Failing tests first: RESETPG-006 (as held: the save is offered, above Reset App), RESETPG-007 reworked (it saves a
  backup that Restore Backup opens — held, it saved the raw file), new RESETPG-008 (in an empty browser no book store
  is made); RESETPG-001..005 keep passing.
- A person sees: yes — the reset page's save.

**Step 4 — the phone's screen** (logged in the plan, not asked): the same screen serves both views
(readerwrangler.html), so the phone gets "couldn't load" / "broke" and the save; the file is a backup a computer can
restore. MOBILE: the timer stop moved to the end of mobile.js (d322416). Test: one phone-width run of EMERG-017's case.

### The task's own lists, ticked
**Decided 1–3**
1. A script failed to load → "couldn't load — check your connection and reload", no reset button — ✓ step 1.
2. The app really broke → "Save my data to a file first" above Reset, needing no app — ✓ steps 2–3, now a real backup
   (Ron, Q-060).
3. Wording is Ron's (GLOSSARY first) — section 3; every line into GLOSSARY.md with the build.

**Found while building it 1–6**
1. A failure after the first drawing still leaves a blank page — ✗ stays filed (needs a watch beyond start-up). The
   empty-page catch covers only "React removed the start screen and drew nothing".
2. Three copies of the picker-first save — ✓ by #206 (`saveFile` for Save Backup and the spreadsheet) and step 2 here.
3. Restore's "Not a Backup File" words — ✓ **already done in 7.37.0** (decision 10; readerwrangler.js:6576).
4. reset.html "won't load due to damaged data"; the four reset lists differ — **the sentence ✓ step 1** (forced by
   the retired-claims rule, question 2); the lists ✗ stay with #052 "Reset App: one honest message in all four places".
5. The phone's 45-second screen has no screen test — ✗ stays filed (step 4 tests the shared screen at phone width,
   not the phone's own one).
6. SUPPORT-KB describes the old screen — ✓ at the release sweep (and docs/reference/SECURITY.md §5: the emergency save
   is a second file holding the key — "the only file … that contains relay credentials" is no longer true).

---

## 2. What moved since the plan

1. **Drift unchanged in kind** (stamps and one script tag) — the plan's cherry-pick holds.
2. **`saveMyData.js`'s reader is already in backupWriter.js** (`readBooks`, 166-184) and the file window is `saveFile`
   (119) — so step 2 is smaller than "rebuilt": only the button piece moves over.
3. **"Not a Backup File" is done** (7.37.0) — the plan's question 9 and Found 3 are closed.
4. **The file name rule is #206's `backupFileName`** (plan-206 step A) — the held `readerwrangler-saved-data-…` name
   goes.
5. **The words for the key** are decided (decision 9) — "Cloud Sync credentials", as Restore's question says.
6. **New:** "damaged data" was never put in the retired-claims test; doing so now pulls reset.html:38 into this task.

---

## 3. Every word a person would see

| # | Where | Text | Status |
|---|---|---|---|
| 1 | Screen, couldn't load — title | _ReaderWrangler couldn't load_ | Decided in substance (TODO #018 Decided 1); exact words as built — question 1 |
| 2 | — text, button | _Check your connection and reload. Part of ReaderWrangler didn't download, so it couldn't start — your library in this browser is not affected._ [Reload] (no Reset) | As built — question 1 |
| 3 | Screen, broke — title, text | _Something went wrong_ · _ReaderWrangler hit a problem while starting. Reload to try again._ [Reload] | As built — question 1 |
| 4 | The save's button | _Save my data to a file first_ | Decided (TODO #018 Decided 2) |
| 5 | Under the button | _Your books, folders and settings from this browser, saved as a backup — restore it after the reset with File → Restore Backup…._ | Approved draft (design §7 #018.2) |
| 6 | — when the file holds a key | _It holds your Cloud Sync credentials, so keep it to yourself._ | Decided (2026-12-22, item 9) |
| 7 | Status lines | _Saving your data…_ · _✓ Saved: <name> (N books)_ · _Nothing was saved — the file window was closed._ · _⚠ Your data couldn't be saved to a file._ | As built — question 1 |
| 8 | Status line, incomplete | #206's incomplete receipt (plan-206 question 1) | From plan-206 |
| 9 | File name | `readerwrangler-backup-<date> <hh.mm>.json` and its `(incomplete)` / `(demo)` forms | Decided (design §5) |
| 10 | Kept as they are | _Your saved backup files are not touched._ · _To get everything back afterwards: File → Restore Backup… with your backup file._ · the Report box | Today's (test_reset_words.py holds the shared sentences) |
| 11 | reset.html:38 | today: _Use this page if the main app won't load due to damaged data._ → _Use this page if the main app won't open._ | New — question 2 |
| 12 | Reset page, the writer missing | _Saving a file isn't available on this page right now — reload it to try again._ | New — question 3 |
| 13 | Retired claim | _damaged data_ → test_retired_claims.py | CLAUDE.md's rule |

---

## 4. Questions for Ron

1. **The two screens' words, as built in sprint 13.** When the app can't start, the screen will say one of two
   things. If part of the app didn't download: title "ReaderWrangler couldn't load", then "Check your connection and
   reload. Part of ReaderWrangler didn't download, so it couldn't start — your library in this browser is not
   affected." with only a Reload button. If it downloaded but stopped with an error: title "Something went wrong",
   then "ReaderWrangler hit a problem while starting. Reload to try again." with Reload, "Save my data to a file
   first", and Reset App below. The save's progress lines: "Saving your data…", "Saved: <file name> (3,295 books)",
   "Nothing was saved — the file window was closed.", "Your data couldn't be saved to a file." You approved the idea
   and the button's name, not these exact sentences. Recommend: keep them as they are.

2. **The reset page's first line.** The reset page says "Use this page if the main app won't load due to damaged
   data." — the same guess the old error screen made (damaged data is rarely the cause). Our rule puts a false claim
   into the test the moment it's found, and that test then fails until every copy is fixed, so this line has to change
   with this task (the rest of the reset page's words stay with "Reset App: one honest message in all four places").
   Recommend: "Use this page if the main app won't open."

3. **When the save can't run on the reset page.** The reset page needs three small scripts for the save; if one of
   them didn't download, the button can't work. Recommend: instead of the button, a line saying "Saving a file isn't
   available on this page right now — reload it to try again." (rather than hiding it silently).

---

## 5. Risks

1. **The save must run with the app broken:** only stand-alone scripts (uiHelpers.js, bookFields.js, backupWriter.js);
   no storage.js database opening (EMERG-012). On the "broke" screen they're loaded (the screen appears only when the
   code arrived); a "couldn't load" screen offers no save at all.
2. **A Restore of the emergency file may break the app again** (what it choked on is in the file) — the person still
   has the file; "Restore checks every book, folder and list…" (#042) is the guard, not this task.
3. **The retired-claims test scans comments too** — the held commit's HTML comment quoting "damaged data" must be
   reworded.
4. **The timer moved to the end of the app's file** (d322416): any early `return` or thrown error before the end now
   shows the screen — intended; EMERG-016/017 hold it. A slow first drawing on a large library must still finish inside
   the timer (unverified on a 3,000-book library — Ron's test).
5. **The phone shares the screen** — the save there writes a backup the phone can't restore (it has no Restore); the
   file is for a computer. Logged decision; the words say "File → Restore Backup…", which is a computer's menu.

---

## 6. Size and Ron's testing

**S+ — half a day to a day** for a human developer: the cherry-pick and its stamps (an hour), the save piece on the
writer (2–3 h), the reset page (1–2 h), the reworked tests (2–3 h).

**Needs Ron's own testing:** in real Chrome, block one script in DevTools (Network → block request URL) and reload —
the "couldn't load" screen; on the reset page, "Save my data to a file first" with the real file window, then restore
that file on the main page; the screen at phone width. The start on his own large library must not show the screen
by mistake (risk 4).

---

## Noticed, not in scope
1. The phone's own 45-second screen (mobile.js) still has no screen test — stays filed (Found 5).
2. docs/reference/SECURITY.md §5 says the backup file "is the only file a user saves locally that contains relay
   credentials" — false once the emergency save exists; for the release's Security comb (it's the same kind of file,
   so the fix is one sentence).
