# Plan — #136 "Restore, made whole: one safe path, from a file or from the cloud" (rule 7, phase 1: read-only)

> **Decided at the check-in (Ron, 2026-12-29 — "Agree with all now"; these win over the plan below):**
> 1. **A broken item inside a backup is skipped and named; everything else restores** (the rule for whole parts, one
>    level down). Only what can't be used is skipped (a book with no ID, a list that isn't a list); a missing optional
>    detail takes its normal empty value. Many skipped: the count and the first few by name, the whole list in Help →
>    Diagnostics. Nothing usable left: the file is refused, as today.
> 2. **The File menu: two items** — **Restore Backup…** (unchanged) and **Restore from Relay…** (built and working in
>    this task; greyed out with its reason only in a browser where Cloud Sync isn't set up — disable, don't hide). The
>    word becomes "Restore from Cloud Sync…" with the rename (on its list).
> 3. **A restore from the cloud always shows the Restore window's table first** (Now / After restoring / Removed / Added
>    / What happens), even into an empty browser, dated at the top: "Your cloud library, as of today 4:12 PM".
> 4. **The hold after a reset is started by what's there, not by marks:** the app opens with an empty library, a key,
>    and a copy in the cloud → nothing is sent until the person chooses: "Your cloud library has your library from
>    Dec 27 — 3,295 books, 41 folders. Bring it back? [Restore from Cloud Sync] [Restore backup file…] [Start fresh]".
> 5. **Placed so every task stays whole:** "Keep one automatic copy of what a Restore replaces" (the old item 3 of "Restore
>    Backup shows what it will do") becomes its own task in "Before launch, if it fits"; the cloud light is built SMALL
>    here (amber while changes wait, red only when sending failed, true words on hover, a click that says which and
>    offers Restore from Cloud Sync) — the row of three lights stays in "Show how much your last backup is missing"
>    (#067, inside "Keeping your library in the browser").

_Planned 2026-12-29 15:51–16:05 against `sprint-16` at 990330e (= main 6cd8a9c, release 7.39.0, plus one doc commit).
Nothing in any repository was changed; one throwaway probe ran in hidden Chrome against the tests' local relay (below).
Read: TODO.md #136 and its sub-tasks #042, #021, #044, and the tasks it ties to (#149, #015, #020, #014, #067, #023,
#047); HOW-WE-WORK.md step 3; PRINCIPLES.md Laws 16, 18, 20, 22, 24, 25; BACKUP-MARKERS-PLAN.md (decisions, risks);
plans/sprint-16/plan-206, -019, -018, -020, -149 (headers and decisions); GLOSSARY.md (Cloud Sync, Backups, Restore's
words, working names); code: backupCheck.js (all), backupWriter.js (buildBackup, readStoredLibrary), relay-client.js
(getDeviceState, putDeviceStateJournal, getDeviceStatePointerGen), readerwrangler.js (the Complete Copy's send, Import,
sendRestoreToRelay, performRestore, restoreBackup, loadLibrary's restore half, cloudCopy, the File menu, the bottom-bar
indicator), storage.js (the one book save), uiHelpers.js (the emergency flag), reset.js, mobile.js (reset, what the
phone writes), bookmarklet-nav-hub.js (its ReaderWrangler-page case), relay/relay-worker.js (lifetimes)._

---

## 0. What's left of the task (its lists, ticked)

**The umbrella's five steps (#136, "How, in plain words")**
1. One backup writer → **done** (7.38.0, #206). Save Backup and the Complete Copy are built by `backupWriter.js`
   `buildBackup`; checked below — the cloud copy is a "3.0" backup.
2. Restore checks every item inside → **#042, not built** — build step 1.
3. Restore asks whenever there's an organization, shows what it replaces → **#021: items 1, 2, 5 done in 7.37.0**;
   item 3 (an automatic copy of what a Restore replaces — "Later", item 4: "can follow") **not built** → question 5.
4. Restore from Cloud Sync → **#044, not built** — build steps 2–8.
5. "Keep your tabs and browsers in step" reuses step 4's reader → **its own task (#015)**, not in this one.

**#042 "Restore checks every book, folder and list…"**: "To decide first: skip or refuse" → question 1; "How: the same
checking function as the parts check, function tests first" → build step 1.

**#021**: 1 ✅ · 2 ✅ · 3 → question 5 · 4 (timing) ✅ · 5 ✅ (7.37.0's kind lines).

**#044's Decided list**
- 0 Built before #015 → yes, #015 stays after it.
- 1 One restore, two readers → build steps 2–3 (and measured: the cloud copy already passes the file path's check).
- 2 Credentials: none in the cloud copy, the current ones kept → build step 3 (the key line changes for the cloud).
- 3 The new computer: tell people a backup FILE brings the key back → build step 6.
- 4 Two computers: whichever sent last → nothing to build; one test documents it.
- 5 Recovery messages offer the file only until this is built; the menu ("Restore…" asking only with Cloud Sync set up —
  "Ron to confirm when it's built") → build step 4; the menu is question 2. "How current" line → build step 3.
- 6 After a reset: one choice, the cloud copy held until it's made → build step 5 (question 4 proposes a simpler trigger).
- 7 The key comes back first (typed / backup file / the bookmarklet) → build step 6.
- "Its status light" (Ron, 2026-12-24) → build step 7, or moved to #067 (question 5).
- "Found by #140" (the demo restored over a real library) → a test in build step 2.

---

## 1. The two planning checks (HOW-WE-WORK step 3)

**Check 1 — every tie names the other task's place and says whether it pulls it forward.** None pulls a task forward.

| Tie | That task's place | Pulled forward? |
|---|---|---|
| #015 "Keep your tabs and browsers in step" reuses the cloud reader | Before launch, 3rd (right after #149) | **No.** It stays after this task, as its own "waits=#44" says. |
| #149 "Restore folders before the books" | Before launch, 2nd (right after this task) | **No.** A copy restored from the cloud always has books (the send skips an empty library), so the cloud path doesn't need #149. Its refusal (BACKUP-12) stays as it is. |
| #020 "A save that fails part-way is undone" — #042 is its decided item 2 | Before launch, 4th | **No.** They're independent: #042 stops a bad record before the save; #020 makes the save all-or-nothing. Note: the measured fact below (a book with no ID breaks the save part-way) is #020's bug, and #042 removes its most likely cause. |
| #067 "Show how much your last backup is missing" — point 8 designs the three lights together, the cloud light among them | Before launch, a sub-task of the 7th task ("Keeping your library in the browser") | **No** — if the light is built here as colours and a small window only; the shared row of lights stays in #067. Question 5 asks whether to move the light into #067 instead. |
| #014 "Know whether the browser will keep your library", items 6–7 (the empty screen recognises a deletion; the bookmarklet's mark) | Before launch, a sub-task of the same 7th task | **No.** The empty screen ASKS without the mark (#044 item 7.1 already allows this); the mark stays in #014. |
| #023 "A Cloud Sync Key never changes hands without asking" — the new bookmarklet; its item 2's "always ask" rule | Before launch, 15th | **No.** The hand-back here asks before the key arrives (the same rule), and it runs on our own page, so #023's risk (a hostile page reading the key) doesn't apply. #023 rebuilds the bookmarklet later; the hand-back moves with it. |
| #047 the Cloud Sync rename (the menu's word: Relay or Cloud Sync) | Before launch, 19th | **No.** Whatever word is chosen goes on the rename's list (question 2). |
| "Reset App: one honest message in all four places" (#044 item 5: it offers the cloud as the second way back) | Before launch, 24th | **No.** No reset sentence becomes false when this ships (a backup file still brings everything back); that task adds the cloud when it's built. |

**Check 2 — a split leaves only whole tasks.** One split is open: **#021's item 3** (an automatic copy of what a Restore
replaces) isn't part of this plan. To leave #021 whole it must move — to a task of its own, or into #067 — or be
dropped. That's question 5. With it moved, #021 is complete and ticks ✅ with this task. #042 and #044 are built whole.
(The status light is also proposed as a possible move — same question.)

---

## 2. What's true today (checked in the code)

### Restore Backup (from a file)
1. **File → Restore Backup…** (readerwrangler.js:10081) and three other buttons (10197 the paused-saving strip, 10223
   the STORE-14 window, 10255 "Restore your data" after the emergency reset) call `restoreBackup` (6682).
2. `restoreBackup` reads the file, refuses a non-backup (`isBackup !== true`, 6699), runs `backupProblems` (only the
   version stamp refuses — backupCheck.js:63), works out `restorePreview` (6713; backupCheck.js:243), refuses "no books
   here and none in the file" (BACKUP-12, 6719), then either restores at once (an empty browser and a complete, non-demo
   file, 6730) or opens the table question (`setRestoreConfirm`, 6739).
3. `performRestore` (6559): decides the key (adopts the file's when this browser has none or the same one; asks on a
   different one, 6576), marks demo/own, keeps the view settings unless the browser was empty, calls `loadLibrary`
   (7105) with the backup's organization, arms the after-check, then `sendRestoreToRelay` (6517).
4. `loadLibrary`'s restore half: writes the books to the book store (replaces them), applies each section the file
   brings, runs the library check on the folders (7436), clears Undo (7526), then — with Cloud Sync set up — sends a
   **new Complete Copy** built by `cloudCopy` (6853 → backupWriter `buildBackup(forCloud)`) and says "…restored and
   synced to the cloud" (7546–7590).
5. `sendRestoreToRelay` writes a **"reset" batch** of the restored books to the Fetched Copy and folds it in (6517–6556),
   so older batches can't come back at the next Import.

### #042's gap — measured (Node probe on backupCheck.js + bookFields.js)
| Bad item in a backup | What happens today |
|---|---|
| A book that is `null` | `restorePreview` throws → the whole file is refused with *"Could not read backup file: Cannot read properties of null (reading 'asin')"* (6748) — jargon, and one record refuses everything |
| A book with no ASIN | Accepted silently (`unpackBook` gives `id: undefined`); the one save (storage.js:285–288, `keyPath: 'id'`) then throws inside a transaction that has already cleared the store — **#020's part-way save**: the books before it are kept, the rest lost |
| Two books with the same ASIN | Counted as one in the table; the save de-duplicates (`uniqueBooks`) — no crash, nothing said |
| A Book List whose list of books isn't a list | `restorePreview` throws (`(l.bookIds || []).map is not a function`) → whole file refused |
| A Search with no position | Restored; `Math.max(...positions)` (7386) becomes NaN — every Search's position NaN |
| A folder with no list of books / null folder | The preview copes; the load gives it `bookIds: []` (7409) |

### Restore from the cloud — doesn't exist; the closest road today
- The computer **sends** the Complete Copy (readerwrangler.js:5497–5565): **60 seconds after the last change, or when you
  leave the tab** (the TODO's "a few seconds after each change" is out of date since 6.12.0); never with an empty
  library (5499), never while saving is held (5502), never the demo (5532). Each send is a whole new version; the cloud
  keeps two (relay-client.js:652 `KEEP_GENS = 2`), the older deleted at the next send.
- **Nothing on the computer reads it back.** `RWRelay.getDeviceState()` exists (relay-client.js:440 — pointer → that
  version → any other listed version → the old single copy) and the phone uses it (mobile.js:2626). The computer calls
  it only in the connection check (readerwrangler.js:2102).
- **The phone never writes to the cloud** (no send in mobile.js) — so a phone reset can't harm the Complete Copy.
- **Measured** (probe in hidden Chrome, local relay, the 23-book fixture): after a Restore, `getDeviceState()` returned
  the Complete Copy in 53 ms; it is `schemaVersion "3.0"`, `isBackup: true`; `backupProblems` → none; `backupMarkers` →
  complete, not the demo, key left out, every section present (books 23, folders 7, Book Lists 2, Searches 2); it
  carries `organization.savedAt` and `exportDate`. **So "one restore, two readers" is already true of the data: the
  cloud copy is a backup the file path reads unchanged.** Copies sent by 7.37.0 and older are "2.4" with `isBackup:
  true` (git show v7.37.0, `buildDeviceStatePayload`) — also readable.
- **Today's hazard** (TODO #044 item 6, confirmed in code): after any reset, a fetch + Import brings the books back
  without folders; the first change after that sends a Complete Copy without the folders; one more send and the copy
  with the folders is gone from the cloud.

### The status indicator today (readerwrangler.js:20931–20940)
Green when synced; **red while a change is merely waiting** (the tower is red for anything but synced or "unverified");
the hover says "All changes synced to mobile"; a click opens Relay Setup.

### The bookmarklet on a ReaderWrangler page today
The menu script **already has a ReaderWrangler-page case** (bookmarklet-nav-hub.js v2.3.0, :89 and :217): it finds the
app by a page marker, shows "You're in ReaderWrangler…", and can press the app's "Import them" button. The TODO's
"has none for a ReaderWrangler page" (#044 item 7.2) is out of date. The key reaches the page as
`window._RW_RELAY_CHANNEL` / `_PASSPHRASE` (set by the bookmarklet before the menu loads) — on our own page, the app
can read it.

---

## 3. Platform guarantees and failure modes (Law 24)

| Platform fact | Source | What it means here |
|---|---|---|
| Cloudflare KV is eventually consistent — a write can take up to about a minute to be seen everywhere | Cloudflare KV docs (already recorded in TODO #015 and MULTI-INSTANCE.md §4) | A Restore from Cloud Sync right after another computer sent may read the version before. One person moving between machines: harmless; say "as of (time)" so it's visible. |
| The Complete Copy lives 90 days after its last send | relay-worker.js:21–22, 44 (`PERSISTENT_TTL`) | A cloud library untouched for 90 days has no Complete Copy — the reader returns nothing; the box must say so and offer the file. |
| The cloud keeps two versions; the older goes at the next send | relay-client.js:652 | The hold (build step 5) is what keeps the one with the folders. |
| Reading costs KV reads, not writes (free plan: 100,000 reads, 1,000 writes a day) | Cloudflare pricing (recorded in RELAY-ECONOMICS.md) | A cloud restore is ~3 reads + one per 20 MB part — and, as planned, **no writes** (build step 3). |
| A browser that frees space deletes all of a site's data at once — the key with it | MDN "Storage quotas and eviction criteria" (TODO #014) | Why the key must come back first (build step 6). |
| A web page can't see bookmarks | (TODO #044 item 7.1) | The app can't find the bookmarklet; it asks. |

---

## 4. The data flow, step by step (Law 25)

**The stores** (exact names; the people's words in brackets):
- **B — the book store** in this browser (IndexedDB `ReaderWranglerDB`) [your books, with your tags, notes, ratings]
- **O — the saved organization** in this browser (`readerwrangler-state` + its siblings) [folders, Book Lists, Searches, tags]
- **K — the key** in this browser (`readerwrangler-relay`) [Cloud Sync credentials]
- **F — the Fetched Copy** in the cloud library [the books the bookmarklet sent; read by Import]
- **C — the Complete Copy** in the cloud library: a pointer + two versions [everything; read today only by the phone]
- **File** — a backup file on disk

### 4a. Restore Backup from a file — today (and unchanged after, except step 2)
| # | Step | Reads | Writes | B | O | K | F | C |
|---|---|---|---|---|---|---|---|---|
| 1 | Pick the file; check it; work out the table | File, B (in memory), O (in memory) | — | old | old | old | old | old |
| 2 | **After:** #042 skips bad items and lists them | the file's items | — | old | old | old | old | old |
| 3 | The question (skipped in an empty browser with a complete file) | — | — | old | old | old | old | old |
| 4 | Key decision | File's key, K | K (adopted when none here or the same; asked when different) | old | old | file's or old | old | old |
| 5 | Load: books replaced, sections applied, library check | File | B, O | **file's** | **file's sections** (+ kept ones) | " | old | old |
| 6 | Send a new Complete Copy | B, O | C (new version; the previous one stays until the next send) | file's | file's | " | old | **file's** |
| 7 | Send a "reset" batch of the books and fold it in | File's books | F | file's | file's | " | **file's books** | file's |

### 4b. "Restore from the cloud" — today there's no such step; what people do instead (the hazard)
| # | Step | Writes | B | O | C (version 2 of 2 / version 1 of 2) |
|---|---|---|---|---|---|
| 1 | Reset App (or a cleared browser, or a new computer + key typed in) | B, O cleared (K kept by Reset App) | empty | empty | **with folders** / older |
| 2 | Fetch on Amazon + Import from Relay | B ← F's books, all in the Inbox | F's books, no tags/notes | Inbox only | with folders / older |
| 3 | Any change → send (60 s, or leaving the tab) | C ← new version | " | " | **Inbox only** / with folders |
| 4 | One more change → send | C ← new version; the one with folders deleted | " | " | Inbox only / Inbox only — **the folders are gone from the cloud** |

### 4c. Restore from Cloud Sync — after
| # | Step | Reads | Writes | B | O | K | F | C |
|---|---|---|---|---|---|---|---|---|
| 1 | File → Restore from Cloud Sync… (needs K) | K, C's pointer + that version (`getDeviceState`) | — | old | old | old | old | v |
| 2 | The same check, the same table (the cloud's words; "as of" its send time) | C's copy, B, O in memory | — | old | old | old | old | v |
| 3 | Key: the cloud copy has none → K kept | — | — | old | old | old | old | v |
| 4 | Load: the same `performRestore` / `loadLibrary` | C's copy | B, O | **v's** | **v's** | old | old | v |
| 5 | **Send nothing back** — no new Complete Copy (it IS the cloud's copy), no reset batch (F keeps whatever was fetched since; the next Import merges it, as for any library) | — | — (records "this browser has seen version v") | v's | v's | old | old | v |
| 6 | The next real change sends as usual | B, O | C (new version) | " | " | " | " | new |

### 4d. A new computer / a cleared browser — after (the key first, then 4c)
| # | Step | Writes | B | O | K | C |
|---|---|---|---|---|---|---|
| 1 | Open ReaderWrangler: empty, no key → the empty screen asks "Used ReaderWrangler before?…" | — | empty | empty | none | v |
| 2a | Click the bookmarklet on that page → the box with the support code: [Restore] [Just the key] [Not now] | K (only on Restore / Just the key) | empty | empty | **yours** | v |
| 2b | — or type the key, or Load credentials from backup file (exists today) | K | " | " | yours | v |
| 3 | Restore → 4c steps 1–5 | B, O | v's | v's | yours | v |

### 4e. The hold — after (TODO #044 item 6; trigger as proposed in question 4)
| # | Step | Writes | B | O | K | C |
|---|---|---|---|---|---|---|
| 1 | The app starts with an empty library and a key; one read of C's pointer finds a copy | the hold mark (in this browser) | empty | empty | yours | v (with folders) |
| 2 | The box: [Restore from Cloud Sync] [Restore backup file…] [Start fresh] — closing it keeps the hold | — | " | " | " | v |
| 3 | Meanwhile an Import brings books; changes are kept here but **not sent** | B | F's books | Inbox | " | **v, untouched** |
| 4 | A choice: Restore → 4c (hold ends); Restore a file → 4a (hold ends; its send replaces C knowingly); Start fresh → hold ends, the next change sends | as chosen | | | | |

---

## 5. Build steps (failing test first in each; sizes for a human developer)

1. **#042 — every item checked; skip a bad one and say so** — **M (1½ days)**
   - Tests first (Node, test/backupCheck.test.js, BCHK-033…): one test per row of the §2 table above, each failing today
     — a null book and a book with no ID are skipped and named; two books with the same ID keep the first; a Book List
     whose list isn't a list is skipped; a Search with no position gets one at the end (repaired, not skipped); a folder
     with no ID is skipped and its books go to the Inbox (the library check does it); a tag entry with no name skipped.
   - backupCheck.js: one `backupItemProblems(file)` beside the parts check — the same list-driven style as
     `BACKUP_PARTS` — returning the file with the bad items taken out plus a list of what was skipped (titles where
     there are any); `restorePreview` and the load use the cleaned file. Refuse only when nothing usable is left (Ron's
     2026-11-08 rule for parts).
   - The words: one line above the table and in the receipt — *"Skipped 1 book that had no ID: 'Title'"* — in
     RESTORE_WORDS and GLOSSARY.md; the skipped items logged (BACKUP area, a new code, `MESSAGE-CODES.md` regenerated).
   - Screen test (test/ui/test_restore.py): a file with one book without an ID restores the other 22, says so, and the
     book store holds 22 (this is also the case that breaks the save part-way today).
2. **The cloud reader, through the one path** — **S+ (1 day)**
   - Tests first (test/ui/test_restore_cloud.py, App(relay=True), RESTCLOUD-005…): Restore, change nothing, reset the
     library, Restore from Cloud Sync → books, folders, Book Lists, Searches, tags, each book's notes and tags back; no
     reset batch written to the Fetched Copy; no new Complete Copy sent; the receipt's words. "Found by #140": restore
     the Demo Library over a real library, then Restore from Cloud Sync → the real folders come back. A "2.4" copy
     (sent by 7.37.0) is read too. No copy in the cloud (or 90 days gone) → a plain sentence, the file offered.
   - readerwrangler.js: `restoreFromCloud()` — `getDeviceState()` → the same `backupProblems` → `restorePreview` →
     the question → `performRestore(…, { source: 'cloud', gen })`. `performRestore` skips `sendRestoreToRelay` and the
     Complete Copy send for `source: 'cloud'`, clears the "waiting to send" marks exactly as a successful send does
     (pending false, the start's first-wave flag cleared — both bugs already met in 7.6.2 / 7.7.0 / #206), and records
     the version it took. The running-operation guard and the progress window are the file path's.
3. **The question and the receipt in the cloud's words** — **S (½ day)**
   - Tests first (Node): `restorePreview(file, here, unpack, { source: 'cloud' })` returns the cloud's lines; the key
     line ("It doesn't include Cloud Sync credentials…") is never shown for the cloud.
   - RESTORE_WORDS gets the cloud's set (title, "as of" line, "Replaced by your cloud library's", "Added from your cloud
     library", "Changes made since … are undone", the receipt "N books restored from your cloud library."). Always
     asked, even in an empty browser (question 3). Words into GLOSSARY.md as Proposed; Ron's wording.
4. **The menu, and the recovery messages that may now offer it** — **S (½ day)**
   - Tests first (test/ui/test_file_menu.py): the item is there; without Cloud Sync it is greyed with its reason (Law 16);
     it opens the cloud restore.
   - The File menu item(s) (question 2). The places that offer "Restore Backup…" as the way back and could offer the
     cloud too — the STORE-14 window (10223) and the paused-saving strip (10197): add the cloud button when Cloud Sync
     is set up (they're the moments the cloud copy is the cure). "Restore your data" (10255) stays file-only (the person
     just saved that file). The Reset App words stay for their own task (§1).
5. **The hold after an empty start** — **M− (1 day)**
   - Tests first (test/ui/test_reset.py, App(relay=True), RESET-007…): Reset App → Import → a change → no Complete Copy
     sent until a choice is made; Start fresh → the next change sends; Restore from Cloud Sync → the folders come back;
     closing the box asks again at the next start; an empty cloud library → no box, no hold (a newcomer is never held).
   - readerwrangler.js: at start, with an empty library and a key, one pointer read (`getDeviceStatePointerGen`, one KV
     read); a copy there → the hold (one saved mark) and the box (a `<Dialog>`, per CLAUDE.md). The send's effect (5497)
     gets one more guard beside `orgSaveRef`. The three buttons: Restore from Cloud Sync / Restore backup file… / Start
     fresh.
6. **The key comes back first** — **M (1½ days)**
   - Tests first: NAVHUB-008… (test/ui/test_nav_hub_env.py): the menu script on an empty ReaderWrangler page with a key
     shows no menu and hands the key to the app; on a page that has its key: "already connected", nothing handed; a
     LOCAL/DEV bookmarklet on the other site's page: says so, hands nothing. A screen test: the box shows the support
     code; [Not now] stores nothing; [Just the key] stores it; [Restore] stores it and runs 4c.
   - The empty screen: *"Used ReaderWrangler before? If you have its bookmarklet, click it now — it can bring back your
     Cloud Sync Key."* plus #044 item 3's line (a backup file made since your key was created brings it back, through
     Load credentials from backup file). The menu script (bookmarklet-nav-hub.js, its version bumped): an
     empty-app case; the app exposes one receiving function on the page (never adopting silently). The box: *"Found your
     Cloud Sync Key in your bookmarklet (support code …7Q2K9). Restore your library from Cloud Sync — books, folders, tags
     and notes, last saved 2 days ago?" [Restore] [Just the key] [Not now]* (#044 item 7.3; Ron's wording at build).
   - The menu script is the same file in every copy of the site, so it goes to dev and prod together (CLAUDE.md); Ron
     tries it with the LOCAL bookmarklet.
7. **The cloud light: amber while waiting, red only when a send failed** — **S (½ day)** — or moved to #067 (question 5)
   - Tests first: the indicator's colour per state (synced / waiting / failed / key not yet checked), its hover words.
   - Today's indicator (20931): amber for waiting (today red), red only for a failed send; hover words true ("Every
     change has reached your cloud library" — not "synced to mobile"); a click opens a small window saying which, when
     last sent, and offering Restore from Cloud Sync. The row of lights and the comparison table stay in #067.
8. **The words comb** — **S (½ day)**
   - GLOSSARY.md "your cloud library" (its "books today; your organization once the app can take it back… until then,
     Save Backup is your backup" becomes false) → test_retired_claims.py first, then every sentence saying it: USER-GUIDE.md,
     SUPPORT-KB.md (:900), the Security & Privacy page and SECURITY.md (who reads the Complete Copy: now the computer
     too), test/test_reset_words.py's note (:22). The TODO's out-of-date "a few seconds after each change" and "has none
     for a ReaderWrangler page" (filed by Claude, not by an agent).

**Total: about 7 days (L+).** The TODO's labels add up to about 5½ (#042 M + #044 L); the difference is the hold, the
key's return and the light, which #044's L under-counted. If a sprint can't hold it, the cut is at a whole task: #042
alone (1½ days) is a whole sub-task; #044 (steps 2–8) is the other.

**Order:** 1 first (the cloud path runs through the same check, so it's protected too), then 2 → 3 → 4, then 5 and 6
(each needs 2), 7 and 8 last. Agents in their own copies; no agent edits TODO.md.

**Not changed:** the relay worker (no deploy — the reader already exists), any backup or cloud format (the reader
reads today's), the Fetched Copy.

---

## 6. Questions for Ron

1. **When one book, folder or list inside a backup is broken — skip it and say so?** Today a single broken book makes
   Restore refuse the whole file with a technical message ("Cannot read properties of null"), or — if the book only
   lacks its ID — goes on, and the save then stops part-way, keeping part of the library. My recommendation: restore
   everything else, skip only what can't be used, and say which — *"Skipped 1 book that had no ID: 'Title'"* — and mend
   what can be mended without guessing (a Search with no position goes to the end of the list). Refuse the file only
   when nothing usable is left. This is the rule you gave for whole parts of a backup on 2026-11-08 and 2026-12-10, one
   level down. Agreed?

2. **The File menu: one "Restore…" item that asks "from a backup file or from Cloud Sync", or two items?** The plan
   from 2026-11-09 (my UX verdict, "Ron to confirm when it's built") was one item, "Restore…", that asks only when Cloud
   Sync is set up. I now recommend two items, side by side: **Restore Backup…** (unchanged — so no sentence in the
   guide, the help or the messages has to change) and **Restore from Relay…**, greyed out with its reason when Cloud
   Sync isn't set up (disable, don't hide). Two items are one click each, and each says exactly what it does. On the word:
   the menu says "Import from Relay" today, and our word list says to keep "Relay" on screen until the Cloud Sync
   rename; so "Restore from Relay…" now, becoming "Restore from Cloud Sync…" with the rename (on its list). Or would
   you rather show "Cloud Sync" in this new item already?

3. **Restoring from the cloud always shows the table first, even in an empty browser?** A backup file restores into an
   empty browser without a question (the person picked the file themselves). The cloud copy is one they've never seen,
   and it may be older than they think (sent up to a minute after a change, or when they left the tab), so I recommend
   the table every time, with its date at the top: *"Your cloud library, as of today 4:12 PM"*, and the table's words
   saying "your cloud library" where a file's say "the backup". The line about Cloud Sync credentials is left out (the
   key in this browser is the one that opened it). Agreed?

4. **The hold after a reset: start it whenever the app opens empty with a key and the cloud has a copy — instead of a
   "just reset" mark set in four places?** Decided on 2026-11-11: after any reset, nothing is sent to the cloud until
   the person chooses Restore from Cloud Sync, Restore backup file… or Start fresh — so the cloud's copy with their
   folders can't be overwritten by a library brought back without them. I recommend a different trigger with the same
   effect: an empty library, a key, and a copy in the cloud. It covers the reset (all four kinds), but also a browser
   that deleted its data and a new computer given the key — the most common way to lose the folders — with no marks to
   add to four reset paths (the phone never writes to the cloud, so it never needed one). A newcomer is never held
   (their cloud library has no copy yet). The box then can't say "You've reset ReaderWrangler"; it would say: *"Your
   cloud library has your library from Dec 27 — 3,295 books, 41 folders. Bring it back? [Restore from Cloud Sync]
   [Restore backup file…] [Start fresh]"* — and until you choose, changes stay in this browser and aren't sent. Agreed?

5. **Two pieces to place, so every task stays whole:**
   - **"Keep one automatic copy of what a Restore replaces"** (#021 item 3, "later"). Everything else in #021 shipped in
     7.37.0. My recommendation: a task of its own in "Before launch, if it fits", after #067 — today's line "Save a
     backup first — then this restore is fully reversible" covers the need, and from this task on the cloud copy is a
     second way back. Or drop it?
   - **The cloud light** (added to this task on 2026-12-24). My recommendation: build it here in small — amber while
     changes are waiting (today it's red, which reads as a failure), red only when sending failed, true words on hover,
     and a click that says which and offers Restore from Cloud Sync — and leave the row of three lights and the "what's
     changed" table to #067, which already describes the cloud light (its point 8). Or move it all into #067?

---

## 7. Risks

1. **Echo sends after a cloud restore.** The restore's own wave of changes would arm the 60-second send (7.6.2 and
   7.7.0 both met this) — step 2 must clear the same marks a successful send clears; a test counts sends (zero).
2. **The reset batch.** If a cloud restore sent one, the Fetched Copy's books would roll back to the Complete Copy's —
   losing anything fetched since. Step 2's test proves none is written.
3. **An older tab** (7.37–7.39) open while another tab restores from the cloud: today's two-tab risk (#015), not new.
4. **The hold vs the emergency reset** (#018): after Save, reset and restore… the app already asks to restore the saved
   file ("Restore your data"). The hold's box must not stack on it: that window counts as the choice (a test).
5. **The hold's pointer read fails** (offline): no box, and no hold? Fail safe = hold, and ask at the next start. A test.
6. **The bookmarklet's key on our page**: it stays in `window._RW_RELAY_*` until the page is left (#023 ends that later).
   On our own page that's no leak; the app must not save it until the person clicks.
7. **Size against the sprint** — §5's total.

---

## 8. Found outside this task (for the TODO — to file, not fixed)

1. **TODO #044's "a few seconds after each change"** is out of date: the Complete Copy is sent 60 seconds after the last
   change, or when the tab is left (6.12.0, readerwrangler.js:5494). Also in "Why it matters" — and it's what the cloud
   restore's "as of" line must be honest about.
2. **TODO #044 item 7.2's "has none for a ReaderWrangler page"** is out of date: the menu script has had one since its
   v2.3.0 (bookmarklet-nav-hub.js:217).
3. **The cloud indicator's hover says "All changes synced to mobile"** and is red while a change is only waiting —
   both misleading today (step 7 fixes them if kept here; otherwise #067 should list them).
4. **A book with no ID in a backup breaks the one save part-way today** — #020's bug, measured; #020's plan
   (plan-020.md) should name this as its realistic trigger.
5. **GLOSSARY.md "your cloud library"** sends readers to "Keep your tabs and browsers in step" for taking the
   organization back; it's this task that does it (#015 reuses it).
6. **"Restore Backup…" buttons in four places** (10081, 10197, 10223, 10255) each call `restoreBackup` directly — fine
   today; if question 2's answer is one "Restore…" item, all four become a class-of-sites change.
