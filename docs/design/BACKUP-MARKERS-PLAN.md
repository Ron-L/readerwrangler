# The backup chain's build plan — #043 "One backup writer…", #019, #018

_Phase 1 of sprint 15 (2026-12-22): a read-only planning agent checked BACKUP-MARKERS.md against main at f3b633c, cut
the database file (step 8 → #147, after launch), and wrote the build list below; Claude spot-checked its claims; Ron
answered its questions the same evening. **The decisions come first; the plan as written follows, unchanged** — where
they differ, the decisions win._

## Decided at the check-in (Ron, 2026-12-22)

1. **The release cut:** sprint 15 builds steps 1–4 (Restore reads "3.0", markers and best effort; nothing writes "3.0"
   yet). Steps 5–7 — the writer used by Save Backup and the Complete Copy, #019, #018 — start the next sprint.
2. **"Restore Backup asks whenever there's an organization…" (#021): its items 1, 2 and 5 are built here** (ask
   whenever there's an organization; the counts; what kind of file it is) and ticked there. Its item 3 (an automatic
   copy of what a Restore replaces) stays in #021.
3. **"Incomplete" comes only from the file:** a section the new writer marked missing, or one that's there but
   damaged. A section an older backup never had is "not in this backup" — kept — and the file isn't called incomplete.
   No list of each version's sections is needed.
4. **The published Demo Library** gets empty Book Lists and Searches, keeping its old version stamp, so the demo
   replaces them as today.
5. **The key's name in new sentences:** "Cloud Sync credentials" (as Restore's refusal already says), and each such
   sentence goes on the Cloud Sync rename's list.
6. **The Restore question becomes a table** (Ron's design, replacing the "exactly as they were" sentence and the two
   "Not in this backup" lines). Columns: **Now · After restoring · Removed · Added · What happens.** Rows:
   | Row | What happens says |
   |---|---|
   | Books | Replaced by the backup's / Unchanged — … |
   | Books you've changed since this backup (tags, notes, rating) | _The backup's details replace yours for these N books_ — counting only the person's own details (tags, notes, their rating, price goal), never Amazon's (they refresh at the next fetch) |
   | Books that go back to a different folder | _N books return to the folder they were in then_ |
   | Folders | Replaced by the backup's / Added from the backup / Unchanged — … |
   | Book Lists | the same |
   | Books in Book Lists | the same, plus _N entries point to books not yet in your library, so they aren't shown yet_ |
   | Searches | the same |
   | Tags | the same |
   "What happens" per row: **Replaced by the backup's** (both have it) · **Added from the backup** (only the backup has
   it) · **Unchanged — not in this backup** (an older backup never had it) · **Unchanged — couldn't be read when this
   backup was saved** (marked missing) · **Unchanged — this part of the file is damaged**. Below the table: _Changes
   made since the backup to what's replaced — folder moves, tags, notes — are undone_ (only when something is
   replaced, naming only those parts); the names of removed folders, Book Lists and Searches; a **Show them** button
   for removed books; the Cloud Sync credentials line. View settings aren't a row (applied only in an empty browser).
   Every new phrase into GLOSSARY.md with the build.
7. **Book List entries for books not in the library are kept, waiting and not shown** — like the folders' rule in
   "Restore folders before the books…" (#149): restore first, import afterwards must work (Ron: "You made a very good
   point"). Today's behaviour for such entries is unverified — the first test shows it.
8. **The paused-saving box** (step 6, next sprint): title _Your saved folders, Book Lists and Searches couldn't be
   read, so changes to them aren't being saved for now._; advice as the plan's question 7, ending _No backup? Tell us:
   Help → Report a problem…_; the held title's false sentence goes into test_retired_claims.py.
9. **The emergency save** (step 7): one sentence under the button — _It holds your Cloud Sync credentials, so keep it
   to yourself._
10. **A file that isn't a backup:** _This file isn't a ReaderWrangler backup, so it can't be restored. Nothing was
    changed. Choose a backup made with File → Save Backup._
11. **The User Guide's "send your backup without your credentials" steps:** the plan's question 10 wording.

---

# Plan — #043 "One backup writer…", then #019 and #018 (phase 1: read-only, for Ron's answers)

_Written 2026-12-22 against `main` at f3b633c (7.36.0). Sources read: `docs/design/BACKUP-MARKERS.md` on
`design/backup-markers` (all 625 lines), TODO.md #043 / #019 / #018 (and #147, #148, #149, #021, #044), GLOSSARY.md,
test/test_retired_claims.py, the held branches' own commits (#019 = 2ae9f6c, 8cd7276, f0df57d; #018 = 92e3254, d322416,
560d67c), and on main: backupCheck.js, uiHelpers.js, storage.js, integrity.js, bookFields.js, readerwrangler.js (Save
Backup, the Complete Copy, Restore, the load, the start, the saves), readerwrangler.html, reset.html / reset.js, mobile.js,
USER-GUIDE.md. Line numbers are today's main unless marked. "Unverified" means I didn't check it in the code._

**Two corrections to the design's order, found on main** (both explained below):
1. "Saving is back on" and the kept-aside exception belong to step 6 (#019), not step 4: the paused state doesn't exist
   on main — it arrives with #019.
2. Step 3 has to bring in two pieces that live only on the held branches today: #019's reading of the saved organization
   (without its write) and #018's read-only book reader (`saveMyData.js` `readBooks`). Neither is on main.

---

## 1. The build list

Branches (CLAUDE.md, autonomous mode item 1): `sprint-15` from main; each task its own branch off it. Every step: a
failing test first; version bump in the same commit (ORGANIZER_VERSION 7.36.0 → **7.37.0-alpha.N**; MOBILE_VERSION
1.15.0 → **1.15.1-alpha.N** in any commit touching mobile.js; cache-busters for `backupCheck.js`, `uiHelpers.js`,
`bookFields.js` if touched, `reset.js`, the new `backupWriter.js`, and `readerwrangler.css?v=` when the CSS moves);
`dist/` rebuilt, never edited; `MESSAGE-CODES.md` regenerated (`py tools/message_codes.py`). Free codes checked:
BACKUP-09/10/11 and STORE-14 are unused on main (the held branches used them; keep them for the same messages).
**If any shipped-code commit lands on or after 2027-01-01, COPYRIGHT_YEARS must become "2025, 2026, 2027" first** (the
version guard refuses it otherwise) — sprint 15 runs to 2027-01-03.

### #043 — branch `feature/one-backup-writer` off `sprint-15` (steps 1–5)

**Step 1 — Restore can read the new markers; the "newer version" refusal.** Nothing writes markers or "3.0" yet.
- Code: `backupCheck.js` — one constant, the highest major version Restore reads (2 in this step; 3 in step 4); the
  version stamp's check becomes "major ≤ that" with its own refusal for a higher major; the parts table (BACKUP_PARTS,
  `backupCheck.js:20-35`) gains the "may be missing" column; `backupMarkers` (81-84) grows from `{ demo }` to
  `{ demo, complete, missing[], keyLeftOut, counts }`. The check still refuses a marker/wrong section in this step
  (best effort comes with step 4, where the load can honour it) — or the check gains the markers only as reading, and the
  refusal rules move in step 4. Either way nothing a person sees changes.
- Failing tests first (Node, `test/backupCheck.test.js`) — **new IDs start at BCHK-014** (BCHK-011..013 were taken by
  #140 on main; the design said "BCHK-011…"): each marker read right; kinds combine (demo + shareable + incomplete);
  `"relay": {}` (what the published Demo Library has) reads as "no key", never as a damaged section; a "3.0" file gets
  the newer-version words in this step, a "4.0" file in every step; no stamp / not a version keeps today's refusal.
- A person sees: nothing.

**Step 2 — the pure writer, `buildBackup(stored, choices)`**, in the new stand-alone `backupWriter.js` (published as
`window.RWBackup`, written `window.RWBackup =` for the name check). Pure, Node-testable.
- Writes `"3.0"`, `isBackup`, `books`, `organization` (folders, Book Lists, Searches, tag list, blank covers,
  `exportDate`, `appVersion`, `theme`, all 12 view settings; **no** `hiddenInstances`), `collections` when fetched, the
  key's section **last**; markers in each section's place; `organization.unreadableText` when the organization didn't
  read; `fetcherVersion` names the caller. Choices: `{ key: 'include' | 'leaveOut' }`, `{ forCloud: true }` (adds
  `savedAt`; refuses an incomplete build), `{ demo: true }`.
- **Absorbs `withBackupMarkers`** (`backupCheck.js:90-94`, new in 7.36.0 — Q-063, not in the design): a backup made while
  the demo is loaded gets `"demo": true` first and no key. One writer; BCHK-013 moves to the writer's tests.
- Also here: `saveFile(file, name)` — the one picker-first save (today three copies: Save Backup 6797-6921, Save as
  Spreadsheet 6940-7000, and #018's held `saveMyData.js` `chooseFile`/`save`); it returns saved / cancelled / failed.
- Failing tests first (Node, new `test/backupWriter.test.js`, prefix **BWRITE-**, free on main): today's library → field
  for field today's Save Backup file (fixture `test/fixtures/small-fixture.json`, 2.4) except the decided changes;
  `backupMarkers(buildBackup(x))` says what was asked; the Complete Copy refuses an incomplete build; a demo build has no
  key; the key is the last key of the file; a frozen copy of today's check (`test/fixtures/backupCheck-7.26.js`, taken
  from `v7.36.0:backupCheck.js`) refuses every file the writer makes.
- A person sees: nothing (nothing calls it yet).

**Step 3 — read storage, never the screen: `readStoredLibrary()`.**
- The start's reading of the organization (main 5120-5139: `readSaved(STORAGE_KEY…)`, then the old-format
  `FOLDERS_KEY` / `BOOKLISTS_KEY` fallbacks) becomes one function in `uiHelpers.js` that the start and the writer both
  call — **#019's `readSavedOrganization` without its write** (taken from `fix/unreadable-organization:uiHelpers.js`;
  the set-aside write comes in step 6). It must include the old-format fallbacks, or a backup would differ from the screen.
- Books: **#018's read-only reader** (`fix/error-screen:saveMyData.js` `readBooks`, which never creates the database)
  moves into `backupWriter.js`, with `normalizeBook` applied (uiHelpers.js) so `packBook` sees app books. Not
  `loadBooksFromIndexedDB`: it opens the database with a version (creates it in an empty browser — EMERG-012's hazard)
  and resets the 7.27.0 "nothing changed" snapshot (`storage.js:335`).
- `whenBooksSaved()` in `storage.js` (today `_dbWriteQueue`, 99-119, is private): the writer waits for it when present
  (the app), skips it where storage.js isn't loaded for saving (the emergency screen, the reset page).
- The rest through `readSaved`: view settings (`EXPLORER_KEY`), theme, `STATUS_KEY` (library and collections dates),
  the key (`RELAY_KEY`), `libraryKind()` (uiHelpers.js:79-82).
- Script order: `readerwrangler.html` loads `backupWriter.js` after `uiHelpers.js` (151) and `bookFields.js` (154);
  `reset.html` gains `uiHelpers.js` and `bookFields.js` (both stand-alone — checked: bookFields needs only uiHelpers).
- Failing tests first: Node (`test/savedOrganization.test.js`, #019's ORGREAD-001..002 and 004..005 adapted to "nothing
  written"); UI: the reading is read-only (no database created in an empty browser, nothing set aside); a change made and
  Save Backup pressed in the same moment is in the file (this settles the design's "React runs effects first" assumption).
- A person sees: nothing.

**Step 4 — Restore, best effort** (#043 item 9; #021 items 1, 2, 5 — see question 1).
- Accepts "3.": the constant from step 1 → 3; the load's own check (`readerwrangler.js:7167`, `startsWith('2.')`).
- `backupOrganization` (`backupCheck.js:55-61`) stops filling absent sections EMPTY: absent, marked or wrong → left
  absent, so the load keeps the app's (it already does for absent ones, 7395-7424, 7465-7470, 7498-7501).
- The tag-list "needed" refusal goes (`backupCheck.js:30`).
- The kept-folders branch (7465-7470) files the file's books that no kept folder holds into the Inbox for a Restore too
  (today only an Import, `!isBackupRestore` on 7469) — else INTEG-08 reports them later.
- No books in the file (absent, marked, wrong or `[]`): this browser has books → the load skips its book save (7298)
  and works on the books here; the folder check's expected repair is said in the receipt, not logged as INTEG-06 (7458).
  This browser has none → refused before the question (until #149).
- Collections marked or wrong → each book keeps its own collections and read status (new code beside 7188-7213, 7237).
- All 12 view settings applied on an empty app (today 6, 7473-7497 — add `folderListSort`, `explorerSort`,
  `columnOrder`, `explorerGroupOn`, `sectionsCollapsed`, `selectedFolderId`); on a library with books only the per-folder
  sort, as today (6478-6484). A `selectedFolderId` naming a folder the restore didn't bring must fall back safely (test).
- The question (`restoreConfirm`, 12839-12890 — already a `<Dialog>`): asked whenever the app has an organization, or
  the file is incomplete or the demo, even on an empty app (today skipped when `books.length === 0`, 6580-6583); the
  kind lines; the counts; the "not in this backup" lines.
- The receipt (7550-7554) adds the one line when something was kept.
- **The cloud push sends only what Restore applied** (`sendRestoreToRelay`, 6392-6423): no reset run when the file
  brings no books (today it returns only when `books.items` is absent, 6394 — an `[]` file would send an empty reset
  and empty the Fetched Copy); collections marked or wrong are left out of the run (6406); **the run is stamped '2.3',
  the Fetched Copy's own version, never the file's** (6403: `parsedData.schemaVersion || '2.3'`; the app's other sends
  stamp '2.3' — `readerwrangler.js:3637`, `relay-client.js:1133`).
- Failing tests first: UI (`test/ui/test_restore.py`, next free BACKUP-006…), with fixture files for each section absent
  / marked / wrong; each kind line; an incomplete file on an empty app asks; the no-books refusal; the reset run's
  version stays '2.3' (and `test/ui/test_import_from_relay.py:257`, which builds a reset run from the file's version,
  changes with it). Tests that **reverse** (Ron decided it, §10.13): BCHK-004 (tag list needed), BCHK-005 (version 2.x
  only), BCHK-007 (missing restores as EMPTY), BCHK-010 (the demo's Book Lists and Searches become none — see question
  3), BACKUP-004 (a backup with no folders, Book Lists or Searches restores with none — now: kept when the browser has
  them).
- A person sees: yes — the Restore question, the receipt, the new refusals.

**Step 5 — Save Backup and the Complete Copy through the writer** (items 1, 2, 4, 5). Files now say "3.0".
- `exportBackup` (6779-6933) and `buildDeviceStatePayload` (6699-6776) are replaced by `readStoredLibrary` +
  `buildBackup` + `saveFile`; the debounced push (5417) and Restore's push (7531-7533, today `pushOrgOverride`) call
  `buildBackup({ ...stored, organization: applied }, { forCloud: true })`. Save as Spreadsheet moves onto `saveFile`
  (Law 22; ~20 lines).
- BACKUP-08 goes (6783-6787): reading storage is safe after a failed start (F1). BOOT-01's advice (5285-5287) says again
  "save a backup now" (#043 item 5's promise — words in section 3).
- Fix while here (quicker than filing): the Restore question's **[Back up current first…]** toasts "Current state backed
  up" even when the file window was closed or the save failed (12877: it ignores `exportBackup`'s outcome). With
  `saveFile` returning the outcome, it says only what happened.
- Failing tests first: a Save Backup → Restore round trip and a cloud round trip give the same organization (item 4); a
  backup after a failed start is complete (BOOT-01's case); a backup with the demo loaded says `"demo": true` and has no
  key; the fixture suite gets a "3.0" fixture beside the 2.4 one (2.4 stays as "an older backup").
- A person sees: yes — the file's name rule (`… (incomplete).json`, `… (demo).json`), the incomplete receipt, BOOT-01.
  Nothing else: the file looks the same to a person who never opens it.

### #019 — branch `fix/unreadable-organization-2` off the #043 tip (step 6)

**How it comes back: ported — cherry-pick its three own commits (2ae9f6c, 8cd7276, f0df57d), then reworked.** Not a
rebase of the old branch: it also carries 7.35.0's alpha commits that main already has squashed (rebasing would replay
them). The old branch is kept as the archive (never force-pushed). Drift, checked with `git merge-tree` against today's
main: conflicts in 6 source files, all "both added beside each other" — the version stamp; `orgLoadedRef` → the
state machine beside 7.35.0's new `runningOpName` (1960); Reset App's two lines, now inside `clearThisLibrary` (7.36.0,
7017-7030); the held strip beside the demo strip (10131-10149); `uiHelpers.js`'s new section beside `libraryKind`;
the phone's reset list, now `PHONE_LIBRARY_KEYS` (mobile.js 2910/2922); the CSS block; cache-busters. After the merge
no stale `orgLoadedRef` is left (checked). Small; a port is right.
- Rework (design §7): Save Backup is no longer refused while saving is paused (BACKUP-09 and its box go — it writes an
  incomplete backup); the set-aside write becomes its own function the start (and the phone, mobile.js 112) call — the
  reading stayed read-only in step 3; **"Saving is back on" and the kept-aside exception** (a Restore reopens saving
  unless the copy couldn't be kept aside); the strip's and STORE-01's words (section 3). The set-aside copy is removed by
  Reset App only — `clearThisLibrary('reset')`, not when leaving the Demo Library (`'demo'`), and on the phone in the
  Reset list (2922), not in `PHONE_LIBRARY_KEYS`, which "Clear the Demo Library" also uses (2927): leaving the demo must
  not delete the only copy of folders that couldn't be read. Ron's item 13 says Reset App deletes everything — that holds.
- Failing tests first: `test_unreadable_org.py` — UNREAD-001's "Save Backup refused" becomes "saves an incomplete
  backup that says so"; "Saving is back on" after a Restore; the kept-aside exception; the strip's words.
- A person sees: yes — the strip, the box, Save Backup's incomplete file.

### #018 — branch `fix/error-screen-2` off the #019 tip (step 7)

**How it comes back: the screen half ported (cherry-pick 92e3254, d322416, 560d67c); its file half rebuilt on the
writer.** Drift is trivial (merge-tree: version stamps and the old error-capture script in readerwrangler.html, which
#018 moves to the page's first script). `saveMyData.js` doesn't come back as its own file: its reader and file window
moved into `backupWriter.js` in steps 2–3; "Save my data to a file first" calls the writer (complete or incomplete, the
key kept — decided). Built after #019 because both touch `reset.js`, `readerwrangler.html` and `test/ui/rw.py`.
- Failing tests first: EMERG-011 reverses (Restore opens the emergency save); SAVEFN-005 goes with saveMyData's own tests
  (the file is a backup now — its checks move to BWRITE-); RESETPG-006/007: the reset page saves a restorable file;
  EMERG-012 (no database made in an empty browser) stays, now on the writer.
- Decision logged, not asked: the phone's own "Something went wrong" screen offers the same save (one screen in
  readerwrangler.html serves both views; the file is a backup a computer can restore).
- A person sees: yes — the two screens, the save's words.

### The release cut
The chain is about 8–11 working days (section 6). Sprint 15 is "about 8 of Ron's days" and has #141 and #150 ahead of
it, so by Rule 3 it won't all fit. **The natural cut is after step 4**: one release in which Restore reads "3.0" before
anything writes it — so a backup made one release later still restores in a tab left one version behind. Steps 5–7 are
the next release. (The design's rule "no file says 3.0 until Restore reads 3.0" holds either way.)

### Each task's own lists, ticked

**#043 "How" 1–13**
1. One builder, each caller adds only its own — ✓ steps 2 and 5 (`buildBackup` choices).
2. The folder-list order joins the view settings — ✓ steps 2, 4 (written; applied on an empty app only).
3. "Remove code left over from older versions…" drops dead parts — ✗ its own Polish task; this chain only stops
   writing `hiddenInstances` (the start still reads it, 5160; the screen uses it, 17406).
4. Round-trip tests — ✓ step 5.
5. Built from storage — ✓ step 3; BOOT-01's advice — step 5.
6. Never lock out Save Backup — ✓ step 5 (BACKUP-08) and step 6 (BACKUP-09).
7. A missing part says so in its own place — ✓ steps 1–2 (`{"missing": true, "why"}`; the key as `"relay": {"leftOut":
   true}`, decided §8.1, not the TODO's `"credentials"`).
8. Kinds are properties — ✓ step 1.
9. Restore reads the markers, not the name — ✓ step 4.
10. File names say it — ✓ step 5, with "(incomplete)", not the TODO's "(partial)" (GLOSSARY, decided 2026-12-10).
11. One writer for every file, the emergency save included — ✓ step 7.
12. **Report a problem offers a shareable copy — ✗ moved out.** The design changed it to the database file (§10.1),
    which Ron deferred (#147). Nothing in this chain changes Report a problem. **Proposed: a line in #147 saying it now
    holds item 12** (Report a problem's button, the email's "attach the file you just saved", the GitHub warning).
13. Reset App deletes everything — ✓ step 6 (the kept-aside copy joins all four reset lists: `clearThisLibrary`,
    the screen's Erase list `readerwrangler.html:429`, `reset.js:6-`, the phone's Reset). **The design's finding 8
    ("already true") is not true on main** — the copy and its key arrive with #019.

**#019 Decided 1–3**
1. Copy the text that couldn't be used before anything is saved — ✓ step 6 (ported).
2. Keep saving closed and say "don't save a backup — restore one, or send us this" — ✓ closed, **words changed**:
   Ron's Q-059 (never lock out a backup) replaces "don't save a backup"; the "send us" half stays as Report a problem.
3. Before launch; check the reviewer's paths — ✓ (built and tested on sprint 13).

**#019 Found 1–4**
1. A Restore after a failed start doesn't save its organization — ✗ stays filed (the state machine has no move from
   "loading"; making one needs its own thought). Step 5 softens it: a backup after a failed start is now complete.
2. While saving is held, an Import still reads the unusable organization (memory only) — ✓ in step 6 if it stays small:
   the Import's reading (7379) goes through the one shared reading and skips an unusable one (Law 22). Else stays filed.
3. STORE-13 on a Restore from the held state with Cloud Sync — ✓ by step 5: the push no longer reads the saved
   organization's time; it is given what Restore applied. A test checks no STORE-13.
4. The new strip isn't measured by the readability test — ✗ stays with #139/#138.

**#018 Decided 1–3**
1. Couldn't load → "check your connection and reload", no Reset — ✓ step 7 (ported as built).
2. Broke → "Save my data to a file first" above Reset — ✓ step 7, now a real backup.
3. Wording is Ron's — section 3.

**#018 Found 1–6**
1. A failure after the first drawing still leaves a blank page — ✗ stays filed (needs a watch beyond start-up).
2. Three copies of the picker-first save — ✓ step 2 (`saveFile`), step 5 (Save as Spreadsheet moves too).
3. "Not a Backup File" says "Library data now syncs automatically through the cloud" (6566) — ✓ step 7 if Ron gives the
   words (question 9); it's quicker to fix than to file.
4. reset.html "won't load due to damaged data" (38); the reset lists differ — ✗ stays with "Reset App: one honest
   message in all four places".
5. The phone's 45-second screen has no screen test — ✗ stays filed.
6. SUPPORT-KB describes the old screen — ✓ at the release sweep.

---

## 2. What moved since the design (sprint-13 at 9d92cae → main f3b633c)

The design's line numbers include #019's and #018's code (sprint-13 had both); main has neither, plus 7.35.0 and
7.36.0. **Claims that changed the plan:**
1. **Save Backup already marks the demo** — the design says "today's Save Backup knows nothing of the demo"
   (fix/demo-marker 6788). Main 6899-6902 writes `"demo": true` and drops the key through `withBackupMarkers`
   (`backupCheck.js:86-94`, 7.36.0-alpha.4, Q-063). → Step 2 absorbs it.
2. **BCHK-011..013 are taken** (#140's tests). → New Node tests start at BCHK-014.
3. **`readSavedOrganization` and `saveMyData.js` are not on main** (design: uiHelpers.js 87-104; saveMyData.js 28-107).
   → Step 3 brings the reading half of the first and the reader of the second from the held branches.
4. **The paused-saving state, BACKUP-09, the strip, STORE-14, the kept-aside copy are not on main** (design 5419, 6742,
   10057, uiHelpers 98-103). → "Saving is back on" moves from step 4 to step 6.
5. **Item 13 "already true" isn't** (design finding 8 read sprint-13). → Step 6 adds the copy to the reset lists.
6. **Reset App is now `clearThisLibrary(why)`** (7.36.0; 7012-7030), shared with leaving the demo. → Only `'reset'`
   removes the kept-aside copy (step 6).
7. **The phone's reset list is `PHONE_LIBRARY_KEYS`** (mobile.js 2910), also used by Clear the Demo Library (2927). →
   Same as 6.
8. **The published Demo Library has `"relay": {}` and no Book Lists or Searches, at "2.3"** (checked in the file). →
   Step 1 test for `{}`; question 3 for the lists.

**Moved, plan unchanged** (old → main):
`readerwrangler.js`: `buildDeviceStatePayload` 6656-6733 → 6699-6776 (stale "shared with exportBackup" comment 6654 →
6697); `exportBackup` 6736-6894 → 6779-6933; BACKUP-08 6748-6752 → 6783-6787; the key before collections 6848-6862 →
6882-6897; Save as Spreadsheet ~6896 → 6940; `sendRestoreToRelay` 6367-6376 → 6392-6423, its version line 6372 → 6403;
the demo never sent → 6397; "Not a Backup File" 6522-6525 → 6565-6568; the check's refusal → 6571-6576; empty app,
no question 6537-6540 → 6580-6583; the key's handling 6410/6416-6421/6453 → 6447-6460; the demo's key never taken 6456 →
6447; presentation only on an empty app 6439-6446 → 6478-6488; `loadLibrary` 7085 → 7147; its "2." check 7105 → 7167;
"very old" 7153-7158 → 7219-7221; `totalBooks` 7120 → 7182; freshness 7162 → 7224; collections absent → none
7143-7151 → 7205-7213; the book save 7231-7232 → 7298; the organization restore 7311-7431 → 7368-7508; the kept-folders
branch 7388-7393 → 7465-7470; INTEG-06 7381 → 7458; view settings applied 7396-7420 → 7473-7497 (still no
`folderListSort`); Restore's push 7452-7458 → 7527-7550 (`pushOrgOverride` 7392); the receipt 7474/7476 → 7550-7554;
the question 12766-12785 → 12839-12890; the organization save 5338-5365 → 5306-5333; the start's reading 5124-5144 →
5120-5178; STORE-01 → 5121 (no advice on main); BOOT-01 5315-5317 → 5284-5287; the 12 view settings 5684-5699 →
5653-5669 (checked: 12); the debounced push → 5382-5446 (5417); the Fetched Copy's own stamps 3636 → 3637,
`relay-client.js:1098` → 1133. `uiHelpers.js`: `readSaved` 52-72 → 49-69; `libraryKind` 114-117 → 79-96.
`storage.js`: write queue 101-113 → 99-119 (#017 added `deletedAsins` and "kept" counting — Import only; Restore still
replaces). `mobile.js`: `org.folders || []` 93-96 → 93; `hiddenInstances` 127/2722 → 122/2735; `folderListSort` 132 →
127; the Complete Copy read 2615-2618 → 2624-2627; `savedAt` guard 2643-2645 → 2654-2655; "no Save Backup" 58 → 58.
`readerwrangler.html`: Erase list 480 → 429; the screen 399-460 → ~380-454; script order 172/176/179 → reportProblem
147, uiHelpers 151, bookFields 154. `reset.html` scripts 99-104 → 95-99. `reset.js` list 8 → 6-. `integrity.js`
26-43 / 63-74 → 22-43 / 68 with `fileHomelessBooks` 101-113. `amazon-library-fetcher.js:1011-1016` unchanged.

**Still true, re-checked:** the check refuses any stamp not starting "2." (`backupCheck.js:21`); Restore never reads
`hiddenInstances`; Restore doesn't apply `folderListSort`; the phone never reads `schemaVersion` (no match in mobile.js)
and checks `isBackup` + books (2627); the relay worker never reads the payload (no `schemaVersion` in relay/ outside
its tests; the copies are encrypted) — **so no relay worker deploy**. **Unverified:** whether an Import re-stamps a
"3.0" reset run to '2.3' when it composes the Fetched Copy (`relay-client.js` composeCanonical writes '2.3', 1133) —
the bookmarklet certainly reads the committed copy raw and would fetch the whole library again
(`amazon-library-fetcher.js:1011`). The fix (stamp '2.3') is the same either way.

---

## 3. Every word a person would see

Status: **Decided** = Ron's word on record; **Approved draft** = drafted in BACKUP-MARKERS.md, which Ron approved
2026-12-22 ("good to go") — his final word at review, like any CHANGELOG copy; **New — needs Ron** = not in the design.
"Cloud Sync Key" in the drafts below: see question 4.

| # | Where | Text | Status |
|---|---|---|---|
| 1 | Restore refusal, a newer file (step 1) | _This backup was made by a newer version of ReaderWrangler. Reload this page to get it, then restore the backup again._ | Decided (§10.6) |
| 2 | Restore refusal, no books here and none in the file (step 4) | _This backup has your folders but no books. Import your books first, then restore it again._ | Approved draft (§4, §10.12) |
| 3 | Restore question, title | _Restore backup?_ | Today's |
| 4 | Restore question, date | _This backup is from 9 December 2026, 21:30 — today._ | Today's |
| 5 | Restore question, main sentence (12857-12860) | today: _Restoring takes your library and organization back **exactly** as they were then. Anything changed since — folder moves, Book List contents, tags, notes — will be undone._ — **false** for an incomplete or no-books file | New — needs Ron (question 5) |
| 6 | kind: complete | _It's a complete backup._ | Approved draft (§4) |
| 7 | kind: a section marked missing | _**It's an incomplete backup.** When it was saved, your folders, Book Lists and Searches couldn't be read, so they aren't in it. Restoring keeps the ones you have now — that can leave books and folders that don't match. If the library looks wrong afterwards, restore a complete backup, or reset the app._ | Approved draft (§4) |
| 8 | kind: a section damaged in the file | _**Part of this backup can't be read:** its Searches. Restoring keeps the ones you have now, and brings everything else._ | Approved draft (§4) |
| 9 | kind: no books, this browser has some | _**This backup has no books.** Restoring keeps the 3,295 books you have now and puts them in the backup's folders where they match; the others go to the Inbox._ | Approved draft (§4) |
| 10 | kind: no key | _It doesn't include a Cloud Sync Key — ReaderWrangler keeps using the one in this browser._ / _You can set up Cloud Sync afterwards._ | Approved draft (§4); the key's name — question 4 |
| 11 | kind: demo | _This is the Demo Library._ | Approved draft (§4) |
| 12 | counts | a small table: Books · Folders · Book Lists · Searches, now and in the backup; a section not restored: _not in the backup — yours kept_ | Approved draft (§4; #021 item 2) |
| 13 | sections the file doesn't have | _Not in this backup — kept as you have them: Folders (12), Book Lists (3)._ | Decided (§10.13) |
| 14 | items missing from a section the file has (today's 12863) | _Not in this backup — restoring removes:_ | Today's — beside 13 it reads the same and means the opposite: question 6 |
| 15 | Restore receipt (7550-7554), one more line | _Restored, except your Searches — the backup's couldn't be read, so you have the ones from before._ | Approved draft (§4) |
| 16 | Restore receipt, after a paused start (step 6) | _Saving is back on._ | Approved draft (§4, §8.4) |
| 17 | Save Backup receipt, incomplete (step 5) | _Saved an incomplete backup — your folders, Book Lists and Searches couldn't be read, so they aren't in it. → readerwrangler-backup-2026-12-10 14.05 (incomplete).json_ | Approved draft (§5) |
| 18 | File names (steps 5, 7) | `readerwrangler-backup-<date> <hh.mm>.json`, `… (incomplete).json`, `… (demo).json`; the emergency save the same | Decided (§5, §10.9) |
| 19 | [Back up current first…] (12877) | says "Current state backed up" only when it was saved; else today's "Backup cancelled — nothing saved" / the error box | Fix of a false message — existing words |
| 20 | BOOT-01 advice (5285-5287, step 5) | _Save a backup now — File → Save Backup… — then reload the page. If this keeps happening, press Copy details and send it to us through Feedback at the bottom of the window._ | Approved draft (§7.5) + today's second sentence |
| 21 | The paused-saving strip (step 6) | _Your saved folders couldn't be read, so changes to your folders, Book Lists and Searches aren't being saved. Changes to your books — tags, notes, ratings — still are._ [Report a problem…] [Restore Backup…] | Approved draft (§10.7) |
| 22 | STORE-01 box, title (held build) | held: _…so ReaderWrangler isn't saving any changes for now._ — **the same false claim as the strip** (book changes still save) | New — needs Ron (question 7) |
| 23 | STORE-01 box, advice | design draft ended _No backup? Send us a dump: Help → Save a dump for us…._ — **the dump is out**; replacement in question 7 | New — needs Ron (question 7) |
| 24 | STORE-14 box (held build) | _Your saved folders, Book Lists and Searches couldn't be read. A copy is kept in this browser, and ReaderWrangler started from an older list of your folders / with an empty Inbox._ Advice: _If you have a backup, restore it: File → Restore Backup…. If this keeps happening, tell us: Help → Report a problem…._ | As built (held, sprint 13); unchanged by the design |
| 25 | Emergency screen, couldn't load | title _ReaderWrangler couldn't load_; _Check your connection and reload. Part of ReaderWrangler didn't download, so it couldn't start — your library in this browser is not affected._ [Reload]; no Reset | As built (held); TODO #018 Decided 1 |
| 26 | Emergency screen, broke | title _Something went wrong_; _ReaderWrangler hit a problem while starting. Reload to try again._ [Reload] | As built (held) |
| 27 | Emergency save button | _Save my data to a file first_ | Decided (TODO #018 Decided 2) |
| 28 | Emergency save, under the button | _Your books, folders and settings from this browser, saved as a backup — restore it after the reset with File → Restore Backup…._ (replaces the held "It isn't a backup… credentials are left out") — the file now holds the key; a warning? | Approved draft (§7 #018.2); the warning — question 8 |
| 29 | Emergency save, status lines | _Saving your data…_ · _Saved: <name> (N books)_ · _Nothing was saved — the file window was closed._ · _Your data couldn't be saved to a file._ — plus the incomplete receipt (17) when so | As built (held) |
| 30 | "Not a Backup File" (6566) | today: _This is not a backup file. Library data now syncs automatically through the cloud._ | New — needs Ron (question 9) |
| 31 | USER-GUIDE FAQ "We asked for your backup file…" (USER-GUIDE.md 484-491) | step 2 says delete "down to the matching `},`" — new files end with the key's section, closed by `}` with no comma | New — needs Ron (question 10) |
| 32 | GLOSSARY "Save Backup / Restore Backup": _Restore **replaces** what this browser has_ | now: replaces what the backup brings, keeps what it doesn't | Glossary meaning, to update with the release (Ron's decision §10.13 — the wording his) |

**Removed from the design's words because the database file is out** (#147): "Send us a dump: Help → Save a dump for
us…" (STORE-01 — question 7 replaces it); Help → Save a dump for us…; Report a problem's **Save a dump for us** button,
its box _Hide titles, authors and notes_, _Saved: readerwrangler-DUMP-…_, the email line _Please attach the file I just
saved…_ and the GitHub warning; #018's "the Report box offers it (Save a dump for us)". The emergency screen's and the
reset page's Report boxes stay as #018 built them (copy the diagnostics, then Email us / Report on GitHub). "Dump"
appears in nothing a person sees.

---

## 4. Questions for Ron

1. **Build the Restore question's counts and "ask even in an empty browser" now?** The approved design builds three
   items of the separate task "Restore Backup asks whenever there's an organization…" inside this one: ask whenever
   there's an organization; show the counts (books, folders, Book Lists, Searches, now and in the backup); show what the
   file is. That task isn't in this sprint's list. Without the first two, an incomplete backup restored into an empty
   browser would still restore without a word. Recommend: build all three here, as the design says, and mark those three
   items done; the automatic copy of what a Restore replaces stays in that task.

2. **What makes a backup "incomplete"?** A section the new ReaderWrangler marked as missing (or one that's damaged) —
   or also a section an older backup simply never had? Backups from before Book Lists existed have none, and so does
   the published Demo Library. If those count, every such backup would be called "incomplete" and would ask even in an
   empty browser. Recommend: only marked or damaged sections make a backup incomplete; a section an older backup never
   had is listed under "Not in this backup — kept as you have them" without the word.

3. **The Demo Library file and your Book Lists.** The published Demo Library was saved before Book Lists and Searches
   existed. Today, restoring it removes your Book Lists and Searches; under "best effort" it would keep them beside the
   demo's books (and "Start with my own books" would then clear them). Recommend: add an empty list of Book Lists and of
   Searches to the published file, keeping its old version stamp so every version still opens it — the Demo Library then
   replaces them, as today.

4. **The key's name in the new words.** The screen still says "Relay" and "credentials" until the Cloud Sync rename
   ships; the app shows "Cloud Sync Key" nowhere yet. This chain adds sentences about the key (the Restore question's
   "doesn't include a Cloud Sync Key", the emergency save's warning in question 8). The design's own rule is to mirror
   the screen until the rename. Recommend: "Cloud Sync credentials" — the words Restore's refusal already shows
   ("its Cloud Sync credentials") — and add these sentences to the rename's list, so they change with the rest.

5. **The Restore question's main sentence.** Today it says restoring takes your library back "exactly" as it was, and
   that tags and notes changed since will be undone. For an incomplete backup, or one with no books, that's no longer
   true — some of what you have is kept. Recommend: keep today's sentence for a complete backup; for any other, say
   instead: "Restoring brings back what this backup has, as it was then. What it doesn't have stays as you have it now."

6. **Two lines that start alike and mean opposite things.** Ron's new line: "Not in this backup — kept as you have
   them: Folders (12), Book Lists (3)." Today's line, for Book Lists and Searches that exist now but aren't in the
   backup: "Not in this backup — restoring removes:". Side by side, the person must read past the dash to learn whether
   they lose something. Recommend: keep your new line as it is, and turn today's into "Restoring removes these — they
   aren't in this backup:".

7. **The paused-saving box (when your saved folders can't be read).** Its title on the held build says "ReaderWrangler
   isn't saving any changes for now" — false in the same way as the strip was (a book's tags, notes and ratings still
   save). Its advice pointed to the database file, which is now after launch. Recommend: title "Your saved folders, Book
   Lists and Searches couldn't be read, so changes to them aren't being saved for now."; advice "A backup saved now will
   be incomplete: it says what couldn't be read. If you have a complete backup, restore it: File → Restore Backup….
   No backup? Tell us: Help → Report a problem…. What couldn't be read is kept in this browser." And the false sentence
   goes into the retired-claims test now (CLAUDE.md's rule), beside "changes aren't being saved".

8. **The emergency save holds your key — say so?** "Save my data to a file first" now saves a real backup, with the
   Cloud Sync key in it (you decided that, so the file works after a reset). The held build told people they could send
   the file to us; the new words don't. Recommend: add one sentence under the button: "It holds your Cloud Sync
   credentials, so keep it to yourself."

9. **Restore's words for a file that isn't a backup.** Today: "This is not a backup file. Library data now syncs
   automatically through the cloud." — the second sentence fits almost no file people pick by mistake. Recommend: "This
   file isn't a ReaderWrangler backup, so it can't be restored. Nothing was changed. Choose a backup made with File →
   Save Backup." — fixed with the "Something went wrong" screen, since it's quicker to fix than to file.

10. **The User Guide's "send your backup without your credentials" steps.** They say to delete from `"relay": {` "down
    to the matching `},`". In new backups the key's section is last, so it ends with `}` and no comma, and the comma to
    delete is on the line above. Recommend steps 2–3 become: "2. Search for `"relay"`. Delete from the line `"relay": {`
    down to its closing `}` — and the comma after it, if there is one. 3. If there was no comma after it, delete the
    comma at the end of the line just above where `"relay"` was." (True for old and new backups alike.)

---

## 5. Risks

1. **The cloud copy's version stamp.** Restore's push copies the file's stamp onto the Fetched Copy today (6403). The
   first "3.0" file restored with Cloud Sync set up would put "3.0" there: the bookmarklet ignores a copy not starting
   "2." and fetches the whole library again (`amazon-library-fetcher.js:1011`), and any tab before step 4 refuses it at
   Import. Step 4 stamps '2.3' and a test holds it — **step 4 must land before step 5**, the first step that writes
   "3.0". The Complete Copy itself goes to "3.0" in step 5; checked: the phone never reads its stamp, the worker never
   reads the payload, and no desktop reads the Complete Copy back yet (#044 will, through this same Restore).
2. **An empty list of books sent to the cloud.** Today a file with `"items": []` sends an empty reset run, emptying the
   Fetched Copy (6394 checks only for absence). Step 4's test: a no-books file sends no reset run.
3. **A marker reaching the phone or the Fetched Copy.** The phone reads `org.folders || []` then `.some(…)`
   (mobile.js 93): an object marker there would break it. The Complete Copy is complete-only (`forCloud` refuses), and
   the reset run drops marked collections — each a test.
4. **Older tabs.** 7.26–7.36 refuse a "3.0" file cleanly; 7.16–7.25 take its key first (asking when it differs), then
   refuse with the wrong words (design §3). Ron accepted the slight risk. The release cut after step 4 shrinks it further.
5. **Screen vs storage.** The writer reads storage; the start changes things in memory before the first save: the
   Inbox made on a fresh start, the folder check's repairs, the Searches' position shift (5163-5172 — Restore applies
   the same shift, 7403-7410). The round-trip test must compare after Restore's own shift. The same-moment test settles
   React's "effects before the next click".
6. **Absent now means kept** (Ron's §10.13). Old backups restored over a library now keep its Book Lists and Searches
   instead of removing them — Book Lists may name books the restored library doesn't have. Book Lists aren't checked by
   the folder check (unverified whether any check drops their missing books); a test should show what a kept Book List
   holds after a Restore that replaced the books.
7. **`"relay": {}`** in the published demo must read as "no key", never as a damaged section (step 1 test).
8. **The emergency save on a broken app.** It must work with only stand-alone scripts: `uiHelpers.js`, `bookFields.js`,
   `backupWriter.js`; no `storage.js` opening (it creates the database — EMERG-012); no `APP_VERSION` on the reset page
   (the writer takes `appVersion` from its caller).
9. **The reading split.** #019's reading writes the set-aside copy while reading; the writer must never write. One
   function reads, another sets aside — each with a test that the other doesn't happen.
10. **Leaving the demo must not delete the kept-aside copy** (step 6) — the shared `clearThisLibrary` and
    `PHONE_LIBRARY_KEYS` would do it by default.
11. **Test churn.** Five Node/UI tests reverse (step 4); every fixture-based test that assumes "2.4" may move in step 5.
    Agents run only the tests for what they changed; the full run at each merge.
12. **Size against the sprint** — section 6.

---

## 6. Size (for a human developer)

| Task | Size | Why |
|---|---|---|
| #043 steps 1–5 | **L** (about 6–9 days) | step 1 S (2–3 h); step 2 M (~1 day); step 3 M (~1 day: the shared reading, the reader, the script order on two pages); step 4 L (3–4 days: every section's rule in the load, the question and counts, the receipt, the cloud push, a fixture per case, five tests reversed); step 5 M (1–1.5 days: two builders deleted, three callers moved, fixture churn). The design's "L+" included the database file; without it, L. |
| #019 (step 6) | **M−** (about 1 day) | the cherry-pick and its six small conflicts (~2 h); BACKUP-09 out, the reading split, "Saving is back on", the words, UNREAD tests reworked |
| #018 (step 7) | **S+** (half a day to a day) | trivial conflicts; the save moved onto the writer; EMERG-011 / RESETPG tests reversed |
| The chain | **about 8–11 days** | more than sprint 15 holds behind #141 and #150 — hence the cut after step 4 |

---

## Noticed, not in scope

1. **#147's TODO text is stale:** its item 4 says the name is open ("Save a support file for us"?), but the design
   §10.11 decided "Save your database for us (anonymized)" and the `(anonymized)` / `(full)` file names. And it should
   say it now holds #043 item 12 (Report a problem's button, the email line, the GitHub warning).
2. **GLOSSARY.md line 104** still lists "a support file / Save a support file for us" as Proposed — superseded by the
   decided name; change with #147.
3. **#149** should say that, when built, it removes Restore's "import your books first" refusal (section 3, row 2).
4. The published Demo Library carries old leftovers (`pinnedTagFolders`, `hiddenInstances`) — harmless; for "Remove
   code left over from older versions…".
5. The Security & Privacy page and SECURITY.md say what a backup holds — the release's comb must re-check them against
   the new file (the key last, demo and emergency files).
