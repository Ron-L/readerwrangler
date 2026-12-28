# Plan — #206 "One backup writer: Save Backup and the cloud copy built by the same code" (sprint 16, phase 1)

> **Decided at the sprint-16 check-in (Ron, 2026-12-24 — these win over the plan below):**
> 1. **The "incomplete backup" receipt names exactly what's missing**, from the same list of parts as Restore's table
>    ("Agreed").
> 2. **A Restore whose send to the cloud fails says so** — not "synced to the cloud" — and the send is tried again at the
>    next change or when the tab is left, as ordinary changes are; the false sentence goes into test_retired_claims.py
>    ("Agreed"). (Checked in the code by Claude: readerwrangler.js ~7630, the receipt runs after the SYNC-08 catch.)
> 4. **After the build (Ron, 2026-12-27):** the failed-send words accepted — _"Restored. Sending it to the cloud didn't work
>    — it's tried again at your next change, or when you leave this tab."_ — and **"(incomplete)" belongs in the file name
>    even when it's the books that can't be read**: measure the full read first; under ~1 s read everything before the
>    file window, else a quick open-and-count check of the book store before it (no several-second pause either way).
> 3. The planner's own decisions stand (Ron didn't object): Save Backup stays available after a failed start; a demo
>    that's also incomplete is "… (demo, incomplete).json"; the false "Current state backed up" goes.


_Read-only plan, written 2026-12-24 against `main` at 92e5509 (release 7.37.0 + doc commits). Sources: TODO.md #206,
docs/design/BACKUP-MARKERS-PLAN.md (decisions first), docs/design/BACKUP-MARKERS.md §2, §5, §7, GLOSSARY.md,
test/test_retired_claims.py, and on main: backupWriter.js (all), backupCheck.js, uiHelpers.js, storage.js,
readerwrangler.js (both builders, Save as Spreadsheet, the debounced push, Restore's push, BOOT-01, the Restore
question's buttons, the File menu), mobile.js (what the phone reads from the cloud copy), USER-GUIDE.md,
docs/reference/SECURITY.md, the tests named below. Line numbers are today's main. "Unverified" = not checked in code._

Branch: `sprint-16` from main; this task `feature/one-backup-writer-2` off it (the old `feature/one-backup-writer`
holds 7.37.0's four alphas — keep it as the archive). Version: the sprint's next alpha on ORGANIZER_VERSION (7.37.0 →
7.37.1-alpha.N or 7.38.0-alpha.N, whichever the sprint's release is); cache-busters for `backupWriter.js`,
`backupCheck.js`, `readerwrangler.css` only if touched; `dist/` rebuilt; `MESSAGE-CODES.md` regenerated. **If any
shipped-code commit lands on or after 2027-01-01, COPYRIGHT_YEARS becomes "2025, 2026, 2027" first.**

---

## 1. The build list (smallest safe steps, each with its failing test first)

**Step A — the one file name, and `saveFile` for any kind of file** (backupWriter.js only; nothing calls them yet).
- Code: `backupFileName(now, markers)` → `readerwrangler-backup-2026-12-24 14.05.json`, `… (incomplete).json`,
  `… (demo).json` (decided, design §5 and §10.9); both kinds → `… (demo, incomplete).json` (logged, not asked — Restore
  never trusts the name). `saveFile` gains a `type` option (`{ description, accept, mime }`, default today's backup one)
  — today it fixes the file window's type and the Blob to JSON (backupWriter.js:124, 133), which Save as Spreadsheet
  can't use.
- Failing tests first (Node, `test/backupWriter.test.js`, next free **BWRITE-012…**): each name, from `backupMarkers`
  of a built file; `saveFile` with a CSV type offers `.csv` and writes `text/csv`.
- A person sees: nothing.

**Step B — Save Backup through the writer** (TODO items 1, 2, 3, 4, 5; items 2–3 come free with the writer).
- Code: `exportBackup` (readerwrangler.js 6803-~6961) becomes: `saveFile({ name, build })` where `build` opens the
  progress box and returns `buildBackup(await RWBackup.readStoredLibrary(), { appVersion: ORGANIZER_VERSION })`;
  the receipt from the outcome. **It returns the outcome** (`saved` / `cancelled` / `failed`) for its callers. The old
  copy goes; `withBackupMarkers` goes from backupCheck.js (153, 341) — the writer has its rule (BWRITE-004); BCHK-013
  is deleted (its case is BWRITE-004). **BACKUP-08 goes** (6807-6811): reading storage is safe during and after a
  failed start. The name comes from step A.
- Failing tests first: UI (new `test/ui/test_save_backup.py`, stand-in file window as `test_reset_save_backup.py`
  does): the saved file says "3.0", has all 12 view settings, no `hiddenInstances`, the key last; **Save Backup →
  Restore** in a fresh browser gives the same folders, Book Lists, Searches, tags and books (item 6); with the demo
  loaded the file starts `"demo": true`, has no key, and is named `… (demo).json`. **BOOT-003 reverses**
  (test_boot.py:103): a start that fails after the books appear → Save Backup saves a **complete** file (the folders
  from storage), no BACKUP-08.
- Also: RSAVE-002..005 (the Reset App box's Save Backup…) and DMARK tests that save a backup must still pass — run them.
- A person sees: yes — the file's name when incomplete or the demo; the incomplete receipt (section 3, row 3);
  otherwise the file looks the same to someone who never opens it.

**Step C — Save Backup can be reached after a failed start, and BOOT-01 says to use it** (item 4's promise).
- Code: the File menu's Save Backup… (10109) and the Reset App box's (12455) are greyed out on `books.length === 0`;
  after a start that failed before the books appeared (BOOT-004's case: the book store won't open) they're greyed, yet
  storage still holds the folders. Greyed only when **the start finished** and the library is empty (one small state,
  set in the start's success and failure paths). BOOT-01's advice (5282-5284) becomes the approved draft (row 5).
  `"Don't save a backup now"` goes into test_retired_claims.py in the same commit (it becomes false with this step).
- Failing tests first: BOOT-004's case → Save Backup is offered and saves a file that keeps the folders (books marked
  missing → "(incomplete)" — or complete, if the test's way of breaking the book store leaves it readable to the
  writer's own reader: unverified, the first run shows it); BOOT-003's box words say "Save a backup now"; CLAIM-001
  fails until the old advice is gone.
- A person sees: yes — BOOT-01's advice; Save Backup no longer greyed after a failed start.
- _Logged decision (predicted from Q-059 "never lock out a backup", Law 16/18): not asked._

**Step D — the false receipt: [Back up current first…]** (item 7).
- Code: 13006 toasts "Current state backed up" after `exportBackup()` whatever happened. With step B's outcome, it
  says nothing more — `exportBackup`'s own receipt ("Backup saved — … → name", "Backup cancelled — nothing saved", the
  error box) is the one message. No new words.
- Failing test first: UI — the file window closed from the Restore question → no "Current state backed up" toast,
  the question stays open.
- A person sees: yes — no false "backed up".

**Step E — the cloud copy through the writer** (item 1).
- Code: `buildDeviceStatePayload` (6723-~6800) goes. The debounced push (5414) sends
  `buildBackup(await RWBackup.readStoredLibrary(), { forCloud: true, appVersion: ORGANIZER_VERSION })`. Restore's push
  (7612-7614) sends `buildBackup({ ...stored, organization: { ...stored.organization, ...pushOrgOverride },
  organizationSavedAt: Date.now() }, { forCloud: true, … })` — what Restore applied, with the fresh time it carries today.
  A refused build (an incomplete library, the demo) is logged as today's SYNC-04 / SYNC-08 — it never sends.
- Checked: the phone reads the cloud copy's `isBackup`, books, collections, `organization.folders/bookLists/
  savedSearches/tagRegistry/blankImageBooks/hiddenInstances`, `explorerSettings.folderListSort` and `savedAt`
  (mobile.js 90-135, 2624-2658); it never reads `schemaVersion`, `theme` or the other view settings. `hiddenInstances`
  is stored by the phone (122, 2735) but **never used** (hiding uses each book's own mark, `isHidden`) — dropping it is
  safe. The relay worker never reads the copy; no desktop reads it back (2035 only tests the connection). **No relay
  deploy.**
- Failing tests first: UI — **the cloud round trip** (item 6): stub `RWRelay.putDeviceState`, make a change, flush;
  the sent copy says "3.0", has `savedAt` equal to the saved organization's time, no key, and fed to the phone's
  `restoreOrganization` gives the same folders and Book Lists; after a Restore the sent copy holds the restored
  folders and a fresh `savedAt`; with the demo loaded nothing is sent (DMARK-003 still passes).
- A person sees: nothing (the phone shows the same).

**Step F — Save as Spreadsheet on the one save** (#018 found item 2, Law 22; ~20 lines).
- Code: `exportSpreadsheet` (6964-~7032) keeps its own content (screen folders, as today) and moves onto
  `saveFile({ name, build, type: CSV })`. Its words unchanged.
- Failing test first: FILEMENU-003 still passes; one UI check that the saved file is CSV with the BOM.
- A person sees: nothing.

**Step G — the words in documents** (item 8; decided item 11).
- USER-GUIDE.md 487-488 → the decided steps (row 6). DATA-SCHEMA.md's backup shape (it still shows `hiddenInstances`,
  line 110) → "3.0", the key last. SECURITY.md §5: the key is at the end of the file; the file names. GLOSSARY.md: the
  new receipt line (row 3) and the BOOT-01 advice.
- No test; the release comb (SUPPORT-KB, the Security page) re-checks.

**Release order inside the sprint:** A → B → C → D → E → F → G. B is the first commit that writes "3.0" — safe: 7.37.0
reads it, and the cloud's Fetched Copy already gets its own "2.3" stamp (FETCHED_COPY_VERSION, 166; 6409).

### The task's own list (TODO #206 "How it will work"), ticked
1. One builder; each caller adds only what it needs; the two old builders deleted — ✓ steps B, E.
2. New files say "3.0" — ✓ step B (the writer already writes it).
3. All 12 view settings; `hiddenInstances` no longer written — ✓ step B/E (the writer; checked the phone doesn't need it).
4. Built from storage, not the screen; BOOT-01 says "save a backup now" again — ✓ steps B, C.
5. The file names `… (incomplete).json`, `… (demo).json` — ✓ step A, used in B.
6. Round-trip tests (Save Backup → Restore; the cloud copy) — ✓ steps B, E.
7. Fix the false receipt "Current state backed up" — ✓ step D.
8. The User Guide's "send your backup without your credentials" steps — ✓ step G (decided item 11 wording).
9. Then #019 and #018 — their own plans (plan-019.md, plan-018.md).

---

## 2. What moved since the plan (plan written at f3b633c → today's main)

1. **Steps 1–4 shipped (7.37.0).** The plan's risk 1 ("step 4 must land before step 5") is met: Restore reads "3."
   (`BACKUP_READS_UP_TO = 3`, backupCheck.js:18) and the reset run is stamped `FETCHED_COPY_VERSION` '2.3'
   (readerwrangler.js:166, 6409).
2. **`saveFile(file, name)` → `saveFile({ name, build, description })`** (backupWriter.js:119): the file window first,
   then `build()`, then written — better than planned (the slow read runs after the click's permission is spent). But
   its type is fixed to JSON → step A adds a `type` option for the spreadsheet.
3. **`readStoredLibrary` exists and is tested** (backupWriter.js:191; test/ui/test_stored_library.py) — read-only, no
   database made, and "a change in the same moment is in storage" is settled (its own test).
4. **The start's reading is `readSavedOrganization`** (uiHelpers.js:114, read-only, old-format fallbacks included) —
   the start uses it (readerwrangler.js:5128).
5. **`whenBooksSaved`** is in storage.js:105.
6. **`withBackupMarkers`** still lives in backupCheck.js:153, used only by Save Backup (6926) and BCHK-013 — the comment
   there already says it goes with this step.
7. **The frozen check is `test/fixtures/backupCheck-7.36.js`** (not "-7.26"); BWRITE-006 already holds every file the
   writer makes against it; BWRITE-001 already holds the writer to today's file field for field.
8. **Line moves:** `buildDeviceStatePayload` 6699-6776 → 6723-~6800; `exportBackup` 6779-6933 → 6803-~6961; BACKUP-08
   6783-6787 → 6807-6811; Save as Spreadsheet 6940 → 6964; the debounced push 5417 → 5414; Restore's push 7531-7533 →
   7612-7614 (`pushOrgOverride` from 7436); BOOT-01 5284-5287 → 5281-5284; [Back up current first…] 12877 → 13006.
9. **A demo file's key:** the writer writes `"relay": {"leftOut": true}`; today's Save Backup leaves `relay` out. Both
   read as "no key"; the Restore question shows no key line for the demo either way (backupCheck.js:316). No change a
   person sees.
10. **New, not in the plan:** (a) after a failed start before the books appear, Save Backup is greyed out (10109,
    12455) — BOOT-01's new advice would point at a greyed item → step C. (b) Restore says "…and synced to the cloud"
    even when the send failed (7631 runs after the `catch` that logs SYNC-08) → question 2. (c) Today every Save
    Backup and every cloud push reads the books through `loadBooksFromIndexedDB`, which also resets the save's
    "nothing changed" snapshot (storage.js:339); the writer's read-only reader ends that side effect (a small gain).
11. **#018's "Not a Backup File" words are done** (7.37.0, 6576) — no longer part of this chain.

---

## 3. Every word a person would see

| # | Where | Text | Status |
|---|---|---|---|
| 1 | File names | `readerwrangler-backup-<date> <hh.mm>.json` · `… (incomplete).json` · `… (demo).json` | Decided (design §5, §10.9) |
| 2 | File name, both kinds (rare) | `… (demo, incomplete).json` | New — logged, not asked (no one reads it but the person; Restore ignores names) |
| 3 | Save Backup receipt, incomplete | _Saved an incomplete backup — your folders, Book Lists and Searches couldn't be read, so they aren't in it. → readerwrangler-backup-… (incomplete).json_ | Approved draft (design §5) — **which parts it names: question 1** |
| 4 | Save Backup receipt, complete | _Backup saved — 3,295 books, 4.1 MB → name_ | Today's |
| 5 | BOOT-01 advice | _Save a backup now — File → Save Backup… — then reload the page. If this keeps happening, press Copy details and send it to us through Feedback at the bottom of the window._ | Approved draft (§7.5) + today's second sentence (plan row 20) |
| 6 | USER-GUIDE FAQ steps 2–3 | _2. Search for `"relay"`. Delete from the line `"relay": {` down to its closing `}` — and the comma after it, if there is one. 3. If there was no comma after it, delete the comma at the end of the line just above where `"relay"` was._ | Decided (2026-12-22, item 11) |
| 7 | [Back up current first…] | no "Current state backed up" after a cancel or failure — only Save Backup's own receipt | Fix of a false message — existing words |
| 8 | Restore receipt when the cloud send failed | today: _N books restored and synced to the cloud._ (false then) | New — question 2 |
| 9 | Retired claim | _Don't save a backup now_ → test_retired_claims.py | Follows CLAUDE.md's rule |

Every new line goes into GLOSSARY.md's "Restore's question…" section (or a new "Save Backup's receipt" row) with the build.

---

## 4. Questions for Ron

1. **What the "incomplete backup" receipt names.** When a backup is saved while part of the library can't be read, the
   approved wording is: "Saved an incomplete backup — your folders, Book Lists and Searches couldn't be read, so they
   aren't in it." But what's missing isn't always those three: when the saved folders can't be read, the tag list and
   the list of blank covers are missing too; after a start where the books couldn't be opened, it's the books. The
   Restore question already names exactly what's missing from a file ("When it was saved, your folders, Book Lists,
   Searches, tag list and list of blank covers couldn't be read…"). Recommend: the receipt names exactly what's
   missing, from the same list as the Restore question — "Saved an incomplete backup — your books couldn't be read, so
   they aren't in it. → …" — so the two always say the same.

2. **Restore says "synced to the cloud" even when sending failed.** After restoring a backup with Cloud Sync set up,
   the box says "3,295 books restored and synced to the cloud." — also when the send to the cloud failed (a warning is
   logged, but the box still says synced, and nothing tries again until your next change). This step rewrites that
   send anyway. Recommend: when it failed, the box says "3,295 books restored. Sending them to the cloud didn't work —
   it's tried again at your next change, or when you leave this tab." and the app does try again then.

---

## 5. Risks

1. **Storage vs the screen, when browser storage is full.** Today the cloud copy is built from the screen, so with
   storage full (STORE-02's critical box) your latest changes still reach the cloud; built from storage, the cloud copy
   carries what was last saved. Both are imperfect today (the copy's time comes from storage either way). Rare, and the
   critical box already tells the person. Accepted by the design ("built from storage"); flagged, not asked.
2. **Restore's push** must merge what Restore applied over what storage holds, field by field, with a fresh
   `savedAt` — otherwise the phone's guard skips the copy (MULTI-INSTANCE.md §3). Step E's test holds it.
3. **A refused cloud build** (books unreadable, the organization unusable) now throws inside the push; it must land in
   the existing SYNC-04 path (logged, retried), never as an unhandled error. A test with an unreadable book store.
4. **Fixture churn:** tests that save a backup and read it back (RSAVE-, DMARK-, BACKUP-) may assume today's field order
   or the "2.4" stamp — run each one touched; `small-fixture.json` stays "2.4" as "an older backup".
5. **The greyed menu rule (step C)** reads the start's outcome at drawing time — a state, not the ref
   (`orgLoadedRef` changes nothing on screen by itself).
6. **Old tabs:** a 7.26–7.36 tab refuses a "3.0" file cleanly (BWRITE-006); 7.16–7.25 take its key first, then refuse
   with the wrong words (design §3) — accepted by Ron earlier.
7. **COPYRIGHT_YEARS** if the work crosses into 2027 (the version guard refuses the commit otherwise).

---

## 6. Size and Ron's testing

**M — about 1½ to 2 days** for a human developer: steps A, D, F small (an hour or two each); B the core (half a day,
plus the round-trip test); C small but touches the start (2–3 h); E half a day (two callers, the round trip, the
phone's reading); G an hour.

**Needs Ron's own testing** (LOCAL bookmarklet not needed): Save Backup in real Chrome (the real file window, the
name it suggests — normal and with the demo loaded), then Restore that file in a fresh browser profile; with Cloud
Sync set up, change a folder, leave the tab, and check the phone shows it; restore a backup and check the phone. A
failed start can't be produced by hand easily — the screen tests cover it.

---

## Noticed, not in scope
1. The phone stores the cloud copy's `hiddenInstances` but never uses it (mobile.js 122, 2477, 2735) — for "Remove code
   left over from older versions…" (#095).
2. docs/reference/DATA-SCHEMA.md still lists `hiddenInstances` in the saved organization (line 269) — true today (the
   desktop still saves it); for #095.
3. BACKUP-MARKERS-PLAN.md's line numbers are stale after 7.37.0 — this file replaces them for step 5.
