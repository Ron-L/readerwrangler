# Backups that say what they are — one writer, markers in place

_Design for TODO "One backup writer…" (#043, id 20261108-1800b) items 1–13, with "Restore Backup asks whenever…" (#021)
item 5, and what it changes for #018, #019, #140 and #126. Written 2026-12-09 overnight (sprint 13, night 2); **revised
2026-12-10 with Ron's answers** (every open question answered — section 8; the new ones — section 9). **No code is built
until Ron has read this revision** — it changes the backup format. Every claim about today's code was read in the code
and carries its file:line: sprint-13 at 9d92cae unless marked **(fix/demo-marker)** — #140, built on that branch since.
Words a person would see are drafts, in GLOSSARY.md's voice; the new words go into the glossary first._

**Ron's answers (2026-12-10), and where each landed:**
1. The words of this document — below. (A)
2. **Best effort:** a Restore loads what it can and says why it's incomplete, rather than refusing; the person can
   discard it after taking what they need — section 4. (B)
3. **Versions:** the new writer stamps `"3.0"`, which every version since 7.26 refuses cleanly; the words for a newer
   file come first — section 3. (C)
4. **File names:** one rule; Restore never trusts the name; the key's section is written last — section 5. (D)
5. The twelve open questions — section 8; **the dump** — section 5. (E)
6. **A shareable copy of any backup file**, its own low-priority task — section 5. (F)
7. **The phone** — section 6. (G)
8. **The demo** — sections 2 and 5. (H)
9. #019, #018 and the order of building — section 7. (I)

**Words used below, once each:**
- **ReaderWrangler's database** — the browser's database where ReaderWrangler keeps the books (`ReaderWranglerDB`,
  `storage.js:7`). It has one table today, `books` (`storage.js:8`, 66). (Not "the book store" — Ron: it sounded like
  Amazon.)
- **the list of books** — the books in a backup file (`books.items`), or the records in that table.
- **settings** — the small items the browser keeps for the site: the view settings (`readerwrangler-explorer`), the
  theme, the Cloud Sync Key (`readerwrangler-relay`) and others (`uiHelpers.js:6-28`). One of them is the organization:
  so where it's included, this says **settings and organization data**.
- **organization data** — the one item that holds folders, Book Lists, Searches, the tag list and the list of blank
  covers together (`readerwrangler-state`, written at `readerwrangler.js:5338-5365`). Saved as one, so they can only be
  unreadable together.
- **a section** — one named piece of a backup file: a **top-level section** (`books`, `organization`, `collections`,
  `relay`…) or a section inside the organization (`folders`, `bookLists`…). The list of sections is one table in
  `backupCheck.js:20-35`.
- **a marker** — a small object that stands in a section's own place and says why the real section isn't there.
- **an older version** — the app as it was before this ships: in practice a tab left open across an update (the site
  serves everyone the newest version at the next reload).
- **a stand-alone script** — a script that works without the app's main code (no React), like `saveMyData.js` and
  `reportProblem.js`, so it still runs on the "Something went wrong" screen and the reset page.
- **the Cloud Sync Key** — what a backup's `relay` section holds: `channelId` and `passphrase`
  (`uiHelpers.js:26`, read at `relay-client.js:199-210`). "Credentials" is a word people never see (GLOSSARY "Words
  users never see"); the screen still says "relay credentials" until the Cloud Sync rename ships (GLOSSARY "On screen
  today"), and drafts below that ship before the rename mirror the screen's words.
- **saving** (in #019's sense) — writing the organization data into this browser's storage. While it's paused, the
  cloud library's Complete Copy isn't sent either (`readerwrangler.js:5339`, 5419) — section 7.
- **incomplete** and **shareable** — the two words people see (Ron, 2026-12-10, question 11): an **incomplete** backup
  has a section missing and says which; a **shareable** one has no Cloud Sync Key inside.
- **the dump** — a support file: everything ReaderWrangler keeps in this browser, raw, without the key (section 5).
  Backups are for restoring; the dump is for support (Ron, 2026-12-10).

---

## 1. Today's backup, section by section

Two builders write the same shape: **Save Backup** (`exportBackup`, `readerwrangler.js:6736-6894`) and **the Complete
Copy** sent to the cloud library (`buildDeviceStatePayload`, `readerwrangler.js:6656-6733`, whose comment at 6654 still
says it is "shared with exportBackup" — it isn't).

**What the check does** (`backupCheck.js`, 7.26.0): for each section, absent → a problem only if the section is needed
(`backupCheck.js:44-45`); present but the wrong kind → "isn't readable", and the whole file is refused
(`backupCheck.js:46-47`, the words at 67-74). **What Restore then does with an absent section**: `backupOrganization`
(`backupCheck.js:55-61`) gives every organization section with an empty value its EMPTY value; the load
(`loadLibrary`, `readerwrangler.js:7085`) keeps the app's own value only for sections still absent after that.

| Section (where in the file) | Save Backup | Complete Copy | The check (7.26.0) | Restore today, with it absent / empty / wrong kind |
| --- | --- | --- | --- | --- |
| `schemaVersion` | "2.4" (6802) | "2.4" (6673) | needed; must start "2." (21-22) | absent or other → refused |
| `isBackup` | true (6803) | true (6674) | — (read before the check, 6522) | not true → "Not a Backup File" (6522-6525) |
| `books.items` (the list of books) | ReaderWrangler's database, packed by `packBook` (6779, 6787) | same (6657, 6661) | needed; a list (23-24) | absent → refused; `[]` → a library of no books; wrong → refused |
| `books.fetchDate` / `totalBooks` | yes (6805-6807) | yes (6676-6678) | — | never refused: `fetchDate` absent → "how fresh" shows unknown (7162); `totalBooks` absent → the list's own count (7120) |
| `books.fetcherVersion` | "app-export" (6806) | "device-state" (6677) | — | only written to the log (7123) |
| `organization` | yes | yes | optional; an object (25) | absent → every section below EMPTY; wrong → refused |
| `organization.folders` | from the screen (6814) | from the screen (6692) | `[]` if absent; a list (26) | absent → none, books to the Inbox (7370-7374); wrong → refused |
| `organization.bookLists` | from the screen (6840) | from the screen (6693) | `[]` if absent; a list (27) | absent → none; wrong → refused |
| `organization.savedSearches` | from the screen (6839) | from the screen (6716) | `[]` if absent; a list (28) | absent → none; wrong → refused |
| `organization.tagRegistry` (the tag list) | from the screen (6838) | from the screen (6715) | `{}` if absent; needed when a book has a tag (30) | absent with tagged books → refused; wrong → refused |
| `organization.blankImageBooks` | yes (6811) | yes (6687) | `[]` if absent; a list (31) | absent → none; wrong → refused |
| `organization.explorerSettings` (view settings) | 6 settings (6816-6836) | the same 6 **+ `folderListSort`** (6694-6713) | optional; an object (32) | absent → the app's kept (7421-7424); on a library with books only the per-folder sort is taken (6439-6446) |
| `organization.theme` | **yes** (6842) | no | — | taken only on an empty app (6443, 7428-7431) |
| `organization.exportDate` | yes (6837) | **yes** (6714) | — | shown in Restore's question as the backup's date (6552) |
| `organization.appVersion` | yes (6843) | **yes** (6718) | — | not read |
| `organization.savedAt` | no | **yes** — the organization data's own time, not "now" (6686) | — | not read by Restore; the phone's "is this newer?" guard reads it (`mobile.js:2643-2645`) |
| `organization.hiddenInstances` | yes (6841) | yes (6717) | — | **never applied** — no line in the load reads it (7311-7431); always `[]` (TODO #095 item 1.1: dead since v4) |
| `collections` | only when collections were fetched (6853-6862) | same (6722-6730) | optional; an object with a list (33) | absent → every book's collections and read status reset to none (7143-7151, 7175-7177); wrong → refused |
| `relay` (the Cloud Sync Key) | **yes**, when one is set up (6848-6851) — written before `collections` | no | optional; an object (34) | absent or no `channelId` → this browser's key kept (6410, 6453); a different key → asked (6416-6421) |

**Where the two builders differ today** (the TODO's "Found", re-checked — it is partly out of date):
1. The Complete Copy has `savedAt` and `explorerSettings.folderListSort`; Save Backup has `theme` and `relay`.
2. `fetcherVersion` says "device-state" or "app-export" (only ever logged).
3. **Not a difference any more:** the TODO says only Save Backup has `exportDate` and `appVersion` — the Complete Copy
   writes both too (6714, 6718).

**Other findings that bear on the design:**
1. Both builders take folders, Book Lists, Searches and the tag list **from the screen**, the books from ReaderWrangler's
   database (item 5's point). Save Backup refuses while the start is unfinished (BACKUP-08, 6748-6752) and — since
   #019 on sprint-13 — while saving is paused (BACKUP-09, 6742-6747).
2. The backup carries 6 of the **12** view settings this browser saves (`readerwrangler.js:5684-5699`; the three
   section open/closed states are saved as one): not the column order, the grouping, the section open/closed states,
   the selected folder, the list sort — and not `folderListSort`. (Last night's draft said 13; it is 12.) Restore
   doesn't apply `folderListSort` even when present (7396-7420 never sets it) — item 2 needs both halves.
3. Restore's question appears only when the app already has books (6537-6540): on an empty app, any file restores
   without a word.
4. The cloud push after a Restore forwards the file's `books` and `collections` as they are (`sendRestoreToRelay`,
   6367-6376), and the phone reads the Complete Copy's `folders` with `org.folders || []` then `.some(…)`
   (`mobile.js:93-96`) — **a marker must never reach either** (section 4, "And the cloud").
5. **That push also copies the file's version stamp into the cloud library's Fetched Copy:**
   `schemaVersion: parsedData.schemaVersion || '2.3'` (6372). A `"3.0"` file restored there would put `"3.0"` on the
   Fetched Copy — and every Import reads that copy through the load's `schemaVersion?.startsWith('2.')` (7105, refusing
   anything else as "a very old, unsupported version", 7153-7158), and the bookmarklet ignores it and fetches the whole
   library again (`amazon-library-fetcher.js:1011-1016`). **The push must stamp the Fetched Copy's own version** (as the
   app's other sends do: `readerwrangler.js:3636`, `relay-client.js:1098`), never the file's — section 7, step 4.
6. The picker-first save (file window first, then the slow work, then "Saved") is written three times: Save Backup
   (6762-6882), `saveMyData.js:111-159`, and Save as Spreadsheet (~6896-6935). Law 22: one.
7. `readSavedOrganization` (`uiHelpers.js:87-104`) **writes** the set-aside copy as part of reading. A backup writer
   needs the reading without the write.
8. **Item 13 is already true:** all four reset lists clear the set-aside copy (`reset.js:8`, `readerwrangler.html:480`,
   `mobile.js:2896`, `readerwrangler.js:6983`).
9. **Most of the dump exists already:** `saveMyData.js` (#018) saves the settings raw — a damaged one as its text —
   and the list of books as stored, read-only, leaving out the key's item (`saveMyData.js:28-31`, 56-80, 89-107). Two
   limits: only items whose names start `readerwrangler-` (28, 61) — so `rw_mobile_shelves_collapsed`,
   `rw-serialization-selftest` and others are missed — and only the `books` table, by name (31).
10. **The key search exists already, in the logger:** its cleaner turns every Channel ID (found by its shape, so an old
    key's too) into its short form and the passphrase (found by its exact value) into "[passphrase]"
    (`logkit/logger.js:36-48`; RW's settings `logkit-settings.js:45-54`). Every log entry is cleaned when it's recorded
    (`logkit/logger.js:156-157`). It isn't reachable from outside the logger today (only the logger's global is
    published, `logkit/logger.js:24`).

---

## 2. One writer (items 1–5)

**The shape:** one stand-alone script, `backupWriter.js` (published as `window.RWBackup`), which grows out of
`saveMyData.js` (#018) and replaces both builders. Stand-alone, so the emergency screen and the reset page can run it
with the app broken (item 11). Three pieces, each with one job:

1. **`readStoredLibrary()` — read storage, never the screen** (item 5). Read-only:
   1. the list of books: ReaderWrangler's database, through `saveMyData.js`'s read-only reader (`readBooks`, 89-107 —
      it never creates the database), after waiting for any book save already queued (`storage.js:101-113`, the write
      queue — exposed as one `whenBooksSaved()`);
   2. the organization data: through the **same reading as the start** — the start's lines 5124-5144 become one
      function in `uiHelpers.js` that both call, without the set-aside write (finding 7). When it doesn't read, its
      text comes back too (section 3, "The unreadable text");
   3. the view settings, the theme, the library and collections dates (`readerwrangler-status`), the Cloud Sync Key,
      and whether this library is the demo (`readerwrangler-library-kind` through `libraryKind()`, **(fix/demo-marker)**
      `uiHelpers.js:114-117`) — each through `readSaved` (`uiHelpers.js:52-72`).

   Answers `{ books | booksProblem, organization | organizationProblem, view, theme, status, key, demo }`.

2. **`buildBackup(stored, choices)` — pure** (testable in Node, like `backupCheck.js`): one file from what was read.
   - **What every file has:** `schemaVersion: "3.0"` (section 3), `isBackup`, `books`, `organization` (folders, Book
     Lists, Searches, tag list, blank covers, `exportDate`, `appVersion`, `theme`, and **all 12 view settings** —
     Ron, 2026-12-10: "adding one without the others is a new inconsistency"; question 8), `collections` (when
     fetched). **Not** `hiddenInstances` (decided — question 9).
   - **The key's section is written last** (Ron, 2026-12-10), so instructions can say "it's at the end of the file".
     (Today it comes before `collections`, 6848-6862.)
   - **What each caller adds** (item 1):

     | Caller | Adds | Says to the writer |
     | --- | --- | --- |
     | Save Backup | the Cloud Sync Key (`relay`), when set up | `{ key: 'include' }` |
     | Complete Copy | `organization.savedAt` (the organization data's own time) | `{ forCloud: true }` — **complete only**: a section missing → no copy, the push waits (as the paused state already does, 5419) |
     | The emergency save (#018) | the key, like Save Backup (decided — question 3) | `{ key: 'include' }` |
     | Share Library (#126), a shareable copy of a file (section 5) | `"relay": {"leftOut": true}` | `{ key: 'leaveOut' }` |
     | The demo file | `"demo": true` and the key left out | `{ demo: true }` |
   - **A backup made while the demo is loaded writes `"demo": true`** (Ron, Q-063) — whichever caller made it — and
     **leaves the key out**: Restore never takes a key from a demo file (**(fix/demo-marker)**
     `readerwrangler.js:6456`), so a key in one could only leak. (Today's Save Backup knows nothing of the demo
     (fix/demo-marker, `exportBackup` from 6788): a saved and restored demo comes back as the person's own library.)
   - `fetcherVersion` names the caller ("app-export", "device-state", "emergency"…) — only a log line reads it.
   - The theme and the view settings ride along in every file; Restore applies them only on an empty app (section 4).

3. **`saveFile(file, name)` — the one picker-first save** (finding 6): Save Backup, the emergency save, the dump, the
   shareable copy of a file and (when it moves) Save as Spreadsheet.

**Storage vs the screen** (item 5's check, "nothing pending is lost"): the organization data is saved by an effect
after every change (5338-5365) — React runs such effects before it handles the next click, so a click on Save Backup
should find it saved (React's documented rule, not yet checked here — the test below is what settles it); the book
saves queue (`storage.js:101-113`) and the writer waits for the queue. A test pins both: make a change and press Save
Backup in the same moment; the file has the change. **The one exception is Restore's own push to the cloud**
(7452-7458): it runs before the restored organization is saved, so it passes what it applied as the organization
(today's `pushOrgOverride`, made explicit: `buildBackup({ ...stored, organization: applied }, …)`).

**What goes away:** `buildDeviceStatePayload`'s copy, Save Backup's copy, BACKUP-08 (reading storage is safe during
and after a failed start — the start writes nothing until it finishes, F1), BACKUP-09 (item 6), and
`hiddenInstances` in what's written.

**Later, not here:** Ron's idea of the demo going to the cloud library so a paired phone shows it belongs to the
one-app redesign (TODO "One app, two layouts…"), not this design.

---

## 3. Markers in each section's own place (items 7–8), and the version

**The rule (Ron's):** one source of truth — a section that isn't there says so where it would be; nothing at the top
lists what's missing. What a file is gets **worked out by reading it** (`backupMarkers`, section 4), never stored.

**The two markers:**
- **Missing:** `{"missing": true, "why": "couldn't be read"}` in place of the section. One `why` today; the field is
  there for the person who opens the file, and for later reasons. When there was something there that couldn't be
  used (a section of the wrong shape), the marker keeps it as text: `"text": "…"` (Ron, 2026-12-10 — B.4).
- **Left out on purpose:** `"relay": {"leftOut": true}` — the key's own place (decided — question 1). A file with no
  `relay` at all (hand-edited) means the same: the key isn't in it, and this browser keeps its own (today's path,
  6410).

**Kinds are properties, not one choice** (item 8): a file can be complete or incomplete; shareable or not; the demo or
not. The demo is complete and shareable.

**Where markers can appear:** `books`, each section inside `organization` (folders, Book Lists, Searches, tag list,
blank covers, view settings), `collections` (they come from the records in ReaderWrangler's database, so only with
`books` missing), and `relay`. **Never in place of `organization` as a whole** — markers go inside it. `"demo": true`
is at the top (#140).

**The unreadable text** (decided — question 5, Ron, 2026-12-10: yes): when the organization data doesn't read at all,
the incomplete backup carries its text once, as `organization.unreadableText`, so a savvy person (Ron's "edit the
JSON") can often mend it by hand. Restore never reads it. (The support copy of everything is the dump — section 5.)

**The version: `"3.0"`** (Ron, 2026-12-10 — his idea: a major number the old code refuses). Today's check already
refuses any `schemaVersion` that doesn't start "2." (`backupCheck.js:21-22`), so:
1. **7.26–7.35** refuse a `"3.0"` file before anything is touched: "This backup can't be restored: its version stamp
   isn't readable. Nothing was changed." (`backupCheck.js:67-74`).
2. **7.16–7.25** (no check yet) refuse it in the load — "a very old, unsupported version" (`git show
   v7.25.0:readerwrangler.js`, 6489, 6550) — the wrong words, but nothing in the library changes. One thing happens
   first there: the file's key is taken as today (asked when it differs, 5842 before the load at 5866).
3. **Before 7.16**: "Invalid library JSON format" (`git show v7.15.0:readerwrangler.js`, 6067, 6118, 6135).

So the per-section dangers last night's draft weighed (a tag list marker alone accepted by 7.26 as two tags; question
2) can't happen: an older version never reads past the version stamp. **Why not worry more about older versions**
(Ron, 2026-12-10): tabs reload with browser updates and reboots; the user base is about one; ReaderWrangler isn't
launched — it's a beta; the chance is slight.

**The words for a newer file come first** (Ron, 2026-12-10 — build step 1): a `schemaVersion` whose first number is
higher than this version knows gets its own refusal, so every future major change can use it. Draft (Ron's): _This
backup was made by a newer ReaderWrangler. Reload this page to update, then restore it._ (The glossary keeps "update"
off this notice — new question 6.)

---

## 4. Restore: best effort (item 9; #021 items 1, 2, 5)

**Ron's principle (2026-12-10):** a Restore loads what it can and tells the person why it's incomplete, rather than
refusing; they can discard it after taking what they need (restore a complete backup, or Reset App). A section that's
present but wrong is refused **on its own**, not the file (Ron: "refuse just the section. Best effort"): the app's is
kept, the warning names it. Older versions still refuse such a file — the safe failure.

**The one place Restore reads markers:** `backupMarkers(file)` in `backupCheck.js` — **built by #140 (fix/demo-marker,
`backupCheck.js:76-84`)**, which today answers only `{ demo }` and whose comment already names this work's properties.
It grows, beside the sections table (each row gains one column, "may be missing", and the words for it):

```
{ demo: true | false,
  complete: true | false,
  missing: [{ section: 'folders', words: 'your folders', why: "couldn't be read" }, …],   // marked or wrong
  keyLeftOut: true | false,      // shareable
  counts: { books, folders, bookLists, searches } }
```

Everything else asks it: the check (a marker or a wrong section is no longer a refusal), `backupOrganization` (a
marked or wrong section → left **absent**, so the load keeps the app's), Restore's question (the words), the receipt.
No second reader (Law 22).

**Section by section.** "Kept" means the app's own is kept; on an empty app that is none.

| Section | Absent, marked missing, or wrong | What Restore does | Change needed |
| --- | --- | --- | --- |
| `isBackup` | not true | "Not a Backup File", as today (6522-6525) | none |
| `schemaVersion` | starts "2." or "3." | read as today | the load accepts "3." too (7105) |
| | a higher first number | refused: the newer-file words (section 3) | new (step 1) |
| | absent or not a version | refused, as today (new question 2) | none |
| the list of books (B.1, B.5) | absent, marked, wrong, or `[]` | **this browser has books** → keeps them, and applies the file's organization to the ones that match: the library check drops folder entries for books that aren't here (`integrity.js:26-43`) and puts this browser's books that no folder holds in the Inbox (`integrity.js:63-74`); says what was missing. **This browser has none** → refused (below) | new: the load skips its book save (7231-7232) and works on the books here; the repair is expected, so it's said in the receipt, not logged as an error (INTEG-06, 7381) |
| `books.fetchDate` / `totalBooks` (B.2) | absent | only "how fresh" shows unknown (7162); the count comes from the list (7120) | none |
| `organization` as a whole (B.3) | absent, or not an object | every section below as absent — **and said** (today it's silent). On an empty app, nothing is kept, so the books go to the Inbox | the words |
| folders | absent, marked, wrong | kept — and the file's books that no kept folder holds go to the Inbox | the "kept" branch (7388-7393) runs the Inbox filing too; today it doesn't, and those books would be caught later as an error (INTEG-08) |
| Book Lists, Searches, blank covers | absent, marked, wrong | kept, named | `backupOrganization` stops filling them EMPTY (55-61) |
| tag list | absent, marked, wrong | kept, named (tags on the restored books that the kept list doesn't know stay on the books but leave the tag filter) | the "needed when a book has a tag" refusal goes (`backupCheck.js:30`) |
| view settings | absent, marked, wrong | kept | none (7421-7424) |
| `collections` | marked or wrong | each book's collections and read status kept from the app, matched by book | new |
| | absent | as today: none fetched — reset to none (7143-7151) — the writer's own meaning (it omits them when none were fetched, 6853) | none |
| `relay` (the key) | absent, left out, marked, wrong | this browser's key kept (6410); a wrong one is named | none (today's path) |
| `"demo": true` | anything but exactly `true` | a normal backup (**(fix/demo-marker)** `backupCheck.js:81-84`) | none |

**The view settings and the theme** (decided — question 8): all 12 are in the file; Restore applies them only when
restoring into an empty app, as today's rule for the six (6439-6446; Ron, 2026-11-08: "restore changes organization,
not views"). The one exception stays: the per-folder sort is taken onto a library with books too (6444 — it rides with
curation: losing "Manual" would hide drag-ordered work).

**And the cloud:** the push after a Restore sends **what Restore applied, never the file as it is**:
1. no books in the file → no reset run (`sendRestoreToRelay` already returns when `books.items` is absent, 6369 — it
   must also when it's wrong or empty);
2. collections marked or wrong → left out of the run (6375 would forward a marker today);
3. the run carries the Fetched Copy's own version, never the file's (finding 5, 6372);
4. the Complete Copy is built from what the app now has (complete, so it goes).

**Saving back on** (decided — question 4): a Restore while saving is paused (#019) reopens saving — today any Restore
does (7442) — **unless** the copy kept aside when the start couldn't read the organization couldn't be made (storage
full: `keptAside` false, `uiHelpers.js:98-103`), because then the unreadable original is the only copy. And **the
person is told** (Ron, 2026-12-10): the strip says saving is paused; when it resumes, the receipt ("Backup Restored",
7474, 7476) adds a line, drafted: _Saving is back on._

**When this browser has no books and the file has none** (B.5) — refused before the question, until the library
check is changed. Draft (Ron's): _This backup has your folders but no books. Import your books first, then restore it
again._ **Why it must refuse for now:** the library check drops every folder entry for a book that isn't here
(`integrity.js:26-43`), so restoring first would leave every folder empty. **A separate task** changes that (keep
folder entries for books not here yet, until an Import brings them), so restoring first and importing after also works
— to be filed in the Backlog (Rule 1).

**The question before restoring** — asked whenever the app has an organization (#021 item 1) **or** the file isn't
complete or is the demo, **even on an empty app** (decided — question 12). Drafts:

1. Title: **Restore backup?**
2. _This backup is from 9 December 2026, 21:30 — today._ (as now, 12766)
3. The kind, read from the file:
   - complete: _It's a complete backup._
   - incomplete, a section marked missing: _**It's an incomplete backup.** When it was saved, your folders, Book Lists
     and Searches couldn't be read, so they aren't in it. Restoring keeps the ones you have now — that can leave books
     and folders that don't match. If the library looks wrong afterwards, restore a complete backup, or reset the
     app._
   - incomplete, a section wrong in the file: _**Part of this backup can't be read:** its Searches. Restoring keeps the
     ones you have now, and brings everything else._
   - no books, this browser has some: _**This backup has no books.** Restoring keeps the 3,295 books you have now and
     puts them in the backup's folders where they match; the others go to the Inbox._
   - key left out: _It doesn't include a Cloud Sync Key — ReaderWrangler keeps using the one in this browser._ (or,
     with none here: _You can set up Cloud Sync afterwards._)
   - demo: _This is the Demo Library._ (#140's words take over from here.)
4. The counts, now and in the backup (#021 item 2) — a small table: Books · Folders · Book Lists · Searches; a section
   not restored shows "not in the backup — yours kept".
5. Today's "Not in this backup — restoring removes:" lines (12772-12785) stay, counted only over sections the file
   brings.
6. Buttons as today: [Back up current first…] [Cancel] [Restore].

**The receipt** says it again in one line, so it's on screen after the question closes: _Restored, except your
Searches — the backup's couldn't be read, so you have the ones from before._ Plus _Saving is back on._ when it was
paused.

---

## 5. Who writes which kind, the file names, and the dump

**The file name — one rule** (Ron, 2026-12-10): what made it, the date and time, the kind in parentheses:
`readerwrangler-backup-2026-12-10 14.05 (shareable).json`. **Restore never trusts the name** (Ron: people rename files
as a habit — relying on names would be a hidden trap; editing a file's contents is their own foot gun, and we don't
take it away).

| Writer | Key | Can be incomplete | Demo | Default name |
| --- | --- | --- | --- | --- |
| **Save Backup** | included — left out when the demo is loaded | yes — when a section can't be read: **never refused** (item 6) | when the demo is loaded | `readerwrangler-backup-2026-12-10 14.05.json`; `… (incomplete).json`; `… (demo).json` (new question 9) |
| **Complete Copy** (cloud) | never | **never** — the push waits | never (#140: the demo is never sent) | — |
| **"Save my data to a file first"** (#018, the emergency save) | included (decided — question 3) | yes | when the demo is loaded | as Save Backup |
| **The dump** | its item left out, and its values searched for (below) | — (raw) | — | `readerwrangler-DUMP-2026-12-10 14.05.json` |
| **A shareable copy of a backup file** (F) | taken out | as the file was | as the file was | the file's own name with ` (shareable)` (new question 8) |
| **The demo file** (#140, #068) | left out | no | yes | `readerwrangler-demo-library.json` (fixed — the site's download) |
| **Share Library** (#126, after launch) | left out | yes | no | #126's `readerwrangler-share-2026-12-10 14.05.json` — it says "share" already (decided — question 7); `(incomplete)` when so |

**Save Backup when the folders can't be read** (#019's paused state): it saves an incomplete backup and says so in its
receipt — _Saved an incomplete backup — your folders, Book Lists and Searches couldn't be read, so they aren't in it.
→ readerwrangler-backup-2026-12-10 14.05 (incomplete).json_.

**The emergency save, run with the app broken** (item 11). The "Something went wrong" screen appears only when the
app's code arrived and then failed (`readerwrangler.html:399-401`, 434-460) — the stand-alone scripts it needs are
there. So:
1. `backupWriter.js` loads after `uiHelpers.js` and `bookFields.js` (for `packBook`); today `saveMyData.js` loads
   before them (`readerwrangler.html:172` vs 176, 179).
2. The reset page (`reset.html:99-104`) loads `uiHelpers.js` and `bookFields.js` too (both are stand-alone: constants
   and functions, no app). If either failed to download there, the button says the save isn't available here and to
   reload.
3. The file is a real backup: Restore opens it (EMERG-011 reverses). It keeps the key (decided — question 3): it's the
   copy for after a reset, and a reset deletes the key from this browser.
4. What the app may have choked on is in that file. If a Restore of it breaks again, the person still has the file —
   and the dump for us; "Restore checks every book, folder and list…" (#042) is the guard for that — not this task.

**The dump** (Ron, 2026-12-10 — it replaces the narrower idea of making the incomplete backup our support copy):
1. **What it is:** one common function that saves EVERYTHING ReaderWrangler keeps in this browser, raw — every
   settings item (not only those named `readerwrangler-…`) and every record in every table of ReaderWrangler's
   database (by the database's own list of tables, so a later table comes along) — whether or not it fits our format.
   It grows out of today's `saveMyData.js`, which already does most of it (finding 9). Cover pictures (the browser's
   picture cache, `rw-covers`, `storage.js:12`) are left out — new question 10.
2. **Its name:** `readerwrangler-DUMP-2026-12-10 14.05.json`. Restore refuses it ("Not a Backup File" — it carries no
   `isBackup`), as it refuses today's file (EMERG-011's case).
3. **Where it's offered:** Help → **Save a dump for us…**, and every message that asks for data — a button in the
   message box when there is one. The standard advice becomes _Help → Save a dump for us_. Today's messages that ask
   for data: STORE-01 (`readerwrangler.js:5298`), STORE-14 (5304), the paused-saving strip's Report button (10060),
   Help → Report a problem… (10038), the Report box on the emergency screen and the reset page (`reportProblem.js`),
   the USER-GUIDE FAQ "We asked for your backup file…" (sprint-14, `USER-GUIDE.md:484`). The critical box and BOOT-01
   ask for **diagnostics** (Copy details — `logkit-settings.js:59-60`, `readerwrangler.js:5316`, `mobile.js:60`), not
   data: left as they are unless Ron says otherwise (new question 4).
4. **Key safety — a mechanism, not a promise** (Ron, 2026-12-10): the dump leaves out the key's item **and** searches
   everything it writes for the key's actual values — the Channel ID and the passphrase — replacing any match before
   it saves, so a copy hiding elsewhere (a log line, an old item) can't slip out. **The search is the logger's cleaner**
   (finding 10), made reachable as one function (`rwLog.clean`), not a second copy: it finds every Channel ID by its
   shape (an old key's too) and the passphrase by its value. Ron proposed keeping the key in a separate store instead;
   Claude's smaller guarantee has the same effect without moving the key — **recommended: the search**, with a test
   that plants the key's values in three other items and finds none in the file.
5. **Privacy — "Hide titles, authors and notes"**, a box on the dump, **on by default** (Ron, 2026-12-10, question 6):
   titles, authors and notes — and ASINs, consistently — are replaced with stand-ins that keep counts and structure
   ("Title 17", "Author 5", "ASIN-0017": the same book gets the same stand-in everywhere). A note becomes a marker with
   its length, _[note: 214 characters]_ (Ron's idea, folded in). The same search-and-replace as the key, so a title in
   a log line or an unreadable item is caught too (new question 5 has the edges). Encrypting the dump with the
   passphrase is rejected (Ron: we couldn't read it).
6. **The phone:** new question 3.

**Report a problem** (item 12, as changed by the dump): Help → Report a problem…, the emergency screen and the reset
page (one helper, `reportProblem.js`). Drafts:
1. A button: **Save a dump for us** — under it: _Everything ReaderWrangler keeps in this browser, in one file, without
   your Cloud Sync Key. Attach it to your email._ With the box: [✓] _Hide titles, authors and notes_.
2. After it saves: _Saved: readerwrangler-DUMP-2026-12-10 14.05.json._ Then **Email us** opens the mail program with
   the body line _Please attach the file I just saved: readerwrangler-DUMP-… .json_ (a mail link can't attach a file
   itself; the name keeps the body short — the diagnostics stay on the clipboard as now).
3. Beside **Report on GitHub**: _Reports on GitHub are public — don't attach your library there; email it to us
   instead._

This reads Ron's two answers together — the dump is offered "from every message that asks for data", and Report a
problem is one; his button words **Save a shareable copy for us** go where a backup file is in hand (F, below). Claude's
reading — new question 1.

**A shareable copy of any backup file, without loading it** (Ron, 2026-12-10 — F; **low priority, its own task**):
1. Help → **Make a shareable copy of a backup file…**: picks a file, reads it, takes the key out (`relay` →
   `{"leftOut": true}`, and the key-value search on the rest), and saves `… (shareable).json`. Nothing in the library
   changes.
2. The same as a button — **Save a shareable copy for us** (Ron, question 11) — on Restore's refusal ("this backup
   can't be restored…"), where we most want that very file, and in the "send us your backup" instructions (the
   USER-GUIDE FAQ, sprint-14 `USER-GUIDE.md:484-491`, which today walks a person through deleting the `relay` lines by
   hand — and its step 3, the comma, becomes simpler once the key is always last).
3. A file that doesn't read as a backup at all: it says it can't make a copy of that file, and to send it only by
   email.

**Words today that change** — `saveMyData.js:36-37` says "Your Cloud Sync credentials are left out"; "credentials" is
on the never-see list (GLOSSARY "Words users never see"). Gone with the rewrite.

---

## 6. The phone (Ron's principle, Q-062: a task applies equally to both versions of the app, except where they differ)

**By construction, this design changes nothing on the phone.** The phone never saves or restores a backup
(`mobile.js:58`: "the phone has no Save Backup"); it reads only the cloud library's Complete Copy (`mobile.js:2615-2618`),
and this design keeps that copy **complete** (the push waits rather than send an incomplete one), **without a key**,
and **never the demo** (#140).

What the phone will see differ in the Complete Copy, each checked against what it reads:

| Change | What the phone does with it |
| --- | --- |
| `schemaVersion` "3.0" | nothing — the phone never reads it (no `schemaVersion` in `mobile.js`; it checks `isBackup` and the list of books, 2618) |
| `hiddenInstances` no longer written | read as `org.hiddenInstances \|\| []` (`mobile.js:127`, 2722) — the same as today's always-empty list |
| all 12 view settings | it reads only `folderListSort` (`mobile.js:132`), which the Complete Copy already carries |
| `fetcherVersion` names the caller | never read |

**What does touch the phone:**
1. **Reset lists:** this design adds no setting to the browser (the dump and the shareable copy write files; "Saving is
   back on" is words), so the phone's reset list (`mobile.js:2896`; **(fix/demo-marker)** `PHONE_LIBRARY_KEYS`,
   `mobile.js:2915`) and the other three stay as they are.
2. **The dump** — the phone keeps settings and a database too, and has no Help menu: new question 3.
3. **The Fetched Copy** keeps its own version (finding 5), so nothing the phone or the bookmarklet reads changes there.

---

## 7. What changes for #019 and #018, and the order of building

**#019 — "A saved organization that can't be read is kept aside…"** (built, on sprint-13 as df490d0, held):
1. Save Backup is no longer refused while saving is paused (BACKUP-09 and its box go;
   `readerwrangler.js:6742-6747`): it writes an incomplete backup.
2. **What "saving" means here** (Ron asked for it explained): writing the organization data — folders, Book Lists,
   Searches, the tag list, blank covers — into this browser's storage (5339), and with it the check for books in no
   folder (5385, 5406) and the Complete Copy's send to the cloud library (5419). Changes to the books themselves — a
   tag on a book, a note, a rating — still save (e.g. 1614, 7748: `saveBooksToIndexedDB` has no such gate), and so do
   the view settings (5662-5699). The strip says "changes aren't being saved" (10057), which is more than is true — new
   question 7.
3. STORE-01's advice (5297-5299), drafted: _A backup saved now will be incomplete: it says what couldn't be read. If
   you have a complete backup, restore it: File → Restore Backup…. No backup? Send us a dump: Help → Save a dump for
   us…. What couldn't be read is kept in this browser._
4. The strip keeps its [Restore Backup…] first; the words — new question 7.
5. BOOT-01's advice (5315-5317) can say again: _Save a backup now — File → Save Backup… — then reload._ (item 5's
   promise: the backup comes from storage, which holds the whole library.)
6. **A Restore while saving is paused** reopens saving unless the kept-aside copy couldn't be made, and says _Saving
   is back on._ (section 4; decided — question 4).

**#018 — "The 'Something went wrong' screen…"** (built, on sprint-13 as 1dd9ef1, held):
1. "Save my data to a file first" writes a backup through the writer (complete or incomplete; the key kept — decided).
2. Its explanation, drafted: _Your books, folders and settings from this browser, saved as a backup — restore it after
   the reset with File → Restore Backup…._ The file's name follows Save Backup's.
3. Today's raw file — what `saveMyData.js` writes — becomes the dump (section 5), widened to every setting and every
   table; the Report box on the same screen offers it (**Save a dump for us**).
4. Tests that reverse: EMERG-011 (Restore now accepts the emergency save), SAVEFN-005 (it is dressed as a backup now).

**Build order — smallest safe steps, each with its failing test first.** One rule orders them: **no file says "3.0"
until Restore reads "3.0"** — otherwise the app would refuse its own backups.
1. **Read markers, and the newer-file words** (`backupCheck.js`: the "may be missing" column; `backupMarkers` grows
   from #140's `{ demo }`; a version above what this build knows gets the newer-file refusal). Nothing writes markers
   or "3.0" yet, so nothing changes for anyone. Tests (Node, BCHK-011…): each marker read right; kinds combine; a
   `"4.0"` file gets the newer-file words.
2. **The pure writer** (`buildBackup`). Tests (Node): today's library → field for field today's Save Backup file
   (fixture) except the decided changes (`"3.0"`, all 12 view settings, no `hiddenInstances`, the key last); each
   kind; `backupMarkers(buildBackup(x))` says what was asked; the Complete Copy refuses an incomplete build; a demo
   build has no key; a frozen copy of today's check (`test/fixtures/backupCheck-7.26.js`) refuses every file the
   writer makes.
3. **Read storage** (`readStoredLibrary`, the start's organization reading shared, `whenBooksSaved`). Tests: the
   reading is read-only (no database created, no set-aside written); the same-moment change is in the file.
4. **Restore, best effort** (item 9; #021 items 1, 2, 5; Ron's B): accepts "3." (`backupCheck.js:21`, the load at
   7105); each section as section 4's table; the books-kept path; the no-books refusal; the question and the receipt;
   "Saving is back on"; all 12 view settings applied on an empty app; the cloud push sends only what was applied, with
   the Fetched Copy's own version. Tests (UI, with fixture files): each section absent / marked / wrong; the
   question's kind lines; an incomplete file on an empty app asks; the no-books refusal; the reset run's version stays
   "2.3".
5. **Save Backup and the Complete Copy through the writer** (items 1, 2, 4, 5): the two builders deleted; now files
   say "3.0". Tests (item 4): Save Backup → Restore and a cloud round trip give the same organization; a backup after a
   failed start is complete (BOOT-01's case); a backup with the demo loaded says `"demo": true` and has no key.
6. **#019 unheld** — the paused state saves an incomplete backup; its words. Tests: test_unreadable_org.py's BACKUP-09
   case becomes "saves an incomplete backup".
7. **#018 unheld** — the emergency save through the writer; the reset page's scripts. Tests: EMERG-011 / SAVEFN-005
   reversed; the reset page saves a restorable file.
8. **The dump** — from `saveMyData.js`: every setting, every table, the key's item out and the key search
   (`rwLog.clean`), the "Hide titles, authors and notes" box; Help → Save a dump for us…; the buttons in the messages
   that ask for data; Report a problem. Tests: the planted key values appear nowhere; hidden titles appear nowhere and
   the counts match; a damaged setting is kept as its text.
9. Then, each its own task: **a shareable copy of a backup file** (F, low priority); **the library check keeps folder
   entries for books not here yet** (so restore-first, import-after works — B.5); "Restore from Cloud Sync" (#044)
   reads the Complete Copy through the same Restore; Share Library (#126) is one more caller.

Steps 1–3 change nothing a person sees and can merge one by one. Size: L+ (the TODO said "M → L?"; best effort and the
dump add to it).

---

## 8. Open questions — answered (Ron, 2026-12-10)

1. **The key's marker in the key's own place, `"relay": {"leftOut": true}`** — **agreed.** And a file with no `relay` at
   all (hand-edited) means the key was left out: this browser keeps its key.
2. **The tag list's marker could trip an older version** — **settled by "3.0"**: older versions refuse the whole file
   at the version stamp (section 3).
3. **"Save my data to a file first" keeps the Cloud Sync Key** — **agreed.**
4. **An incomplete Restore while saving is paused reopens saving** (unless the kept-aside copy couldn't be made) —
   **agreed, and the person is told**: _Saving is back on._ (draft); "saving" explained (section 7).
5. **The unreadable text in an incomplete backup** — **yes.** And Ron's dump replaces the narrower idea of using the
   backup as our support copy (section 5).
6. **Notes in the copy for us** — a box on the dump, **"Hide titles, authors and notes", on by default**; stand-ins
   keep counts and structure; a note becomes a marker with its length; encrypting with the passphrase rejected.
7. **File names** — one rule: what made it, the date and time, the kind in parentheses; Share Library keeps #126's
   `readerwrangler-share-…`.
8. **The view settings a backup carries** — **all of them** (12 — section 1, finding 2), applied only when restoring
   into an empty app.
9. **Stop writing `hiddenInstances`** — **agreed.**
10. **`schemaVersion`** — **"3.0"**, not "2.5".
11. **The words** — on screen, **incomplete** (Ron uses partial and incomplete both; "incomplete" is the everyday word)
    and **shareable**; the button **Save a shareable copy for us**. Into GLOSSARY.md first, with **Save a dump for us**.
12. **Restore's question on an empty app** — asked whenever the file is incomplete or the demo — **agreed.**

---

## 9. New open questions

1. **Report a problem's button: the dump, or the shareable copy?** Ron's answers name both — the dump "from every
   message that asks for data", and the button **Save a shareable copy for us**. _Recommend (Claude's reading): Report a
   problem offers the dump_ — it holds everything a shareable backup does and what a backup can't carry, and hides
   titles by default; **Save a shareable copy for us** goes where a backup file is in hand (Restore's refusal, the
   FAQ — F). Two "for us" buttons in one box would make the person choose without knowing why.
2. **A file with no version stamp, or one that isn't a version** — best effort would try to load it. _Recommend: keep
   refusing_ (today's words): the stamp is the one section that says how to read the others.
3. **The dump on the phone** (Q-062): the phone keeps its own settings and database, and has no Help menu or Report a
   problem. _Recommend: the same stand-alone function, from the phone's ⋮ menu_ — "Save a dump for us"; the same box.
4. **Messages that ask for diagnostics, not data** — the critical box, BOOT-01, the phone's (`logkit-settings.js:59-60`,
   `readerwrangler.js:5316`, `mobile.js:60`) say "press Copy details and send it to us". _Recommend: leave them_ — the
   dump is for data; a scope narrowing, so named here.
5. **The privacy box's edges.** (a) Folder, Book List, Search and tag names are the person's own words, like notes.
   _Recommend: hide them too_, and the box says _Hide titles, authors, notes and names_. (b) Text that doesn't read
   (a damaged setting) can't be searched by its structure; the search-and-replace still finds exact titles in it, but
   the logger's cleaner skips values shorter than 4 characters (`logkit/logger.js:45`), so a two-letter title could
   stay. _Recommend: accept it_, and the dump's first line says so.
6. **"Update" in the newer-file words.** The glossary keeps "update" off the new-version notice — it already means
   books waiting and a fetch (GLOSSARY "In the app", "A new version of ReaderWrangler is out…"). _Recommend:_ _This
   backup was made by a newer version of ReaderWrangler. Reload this page to get it, then restore the backup again._
7. **The paused-saving strip says more than is true.** "Your saved folders couldn't be read, so changes aren't being
   saved" (10057) — but changes to books (tags on a book, notes, ratings) and the view settings still save (section 7).
   _Recommend:_ _…so changes to your folders, Book Lists and Searches aren't being saved._ — and, since it's a false
   claim, into `test/test_retired_claims.py` now (CLAUDE.md's rule), not with this build. (Not done here: this task
   changes only this document.)
8. **The shareable copy of a file — its name.** _Recommend: the file's own name with ` (shareable)` added_ — so the
   person can match the two; never added twice.
9. **A backup made with the demo loaded — its name.** _Recommend: `… (demo).json`_ — the demo is always shareable, so
   "(demo, shareable)" would say it twice (the same reasoning as Share Library's name).
10. **Cover pictures in the dump.** _Recommend: leave them out_ — they're pictures, often most of the size, and they
    come back from Amazon.
11. **"Dump" on screen.** Ron's word; the voice rule says the words a Kindle reader uses (GLOSSARY "Plain"). It's a
    builder's word. _Recommend:_ see it in a sentence first — _Help → Save a dump for us_ — and if it jars, _Save a
    support file for us_.
12. **An empty list of books (`[]`) counts as "no books"** (B.5): today it restores as a library of no books — every
    book here deleted. _Recommend: yes_ — Reset App is the way to an empty library.
13. **Absent sections are now kept, not emptied** (B.3, as read here) — this reverses 2026-11-08's "a section that's
    missing restores as EMPTY, never as keep what's here" (`backupCheck.js:3-5`, 55-61) for the organization's
    sections. _Recommend: confirm_ — one rule for absent, marked and wrong (kept), which on an empty app gives exactly
    "books to the Inbox". `collections` keeps today's meaning for absent (none fetched).
_(Not a question — done: the two Backlog tasks below were filed 2026-12-10. Ron: a list of questions should hold only
questions; say "this is not a question" or keep such items apart.)_
14. **Filed** (Rule 1, Backlog): the library check keeps folder entries for books not here yet (B.5) — "Restore folders
    before the books"; the shareable copy of a backup file (F) — "A shareable copy of any backup file".

## 10. Ron's answers to §9 (2026-12-10, second round)

1. **Report a problem offers the database file** (Claude's reading confirmed). Reading one: Claude reads and analyses it;
   for Ron's own eyes some day, perhaps a fresh browser profile — speculative, not filed (Ron: "if the need arises, the
   idea will resurface").
2. A file with no version stamp — keep refusing. **Agreed.**
3. The database file on the phone, from its ⋮ menu. **Agreed.**
4. Diagnostics messages left as they are. **Agreed.**
5. **Hide names too** — folder, Book List, Search and tag names replaced with stand-ins ("Folder 1", "Folder 2"…, or a
   marker as for titles). A very short title surviving the cleaner is accepted (Ron: "a 3-letter title… is not really
   information").
6. "Reload this page to get it" (not "update"). **Agreed.**
7. **The strip says both** what pauses and what doesn't (Ron: a person won't deduce what IS saved from what isn't):
   _"Your saved folders couldn't be read, so changes to your folders, Book Lists and Searches aren't being saved. Changes
   to your books — tags, notes, ratings — still are."_ (draft; the false claim is already in test_retired_claims.py).
8. The shareable copy keeps the file's name + " (shareable)". **Agreed.**
9. A demo backup is named "… (demo).json". **Agreed.**
10. **Cover pictures and their addresses left out** of the database file — either one shows the title (Ron).
11. **The name:** not "dump" (accurate but misleading without its key quality) and not "support file" (vague — hides that
    it could hold private data). Button: **"Save your database for us (anonymized)"**; tooltip: _"Titles, authors,
    notes, and folder, Book List, Search and tag names are replaced; your Cloud Sync Key is left out."_ File:
    `readerwrangler-database-<date> <time> (anonymized).json` — or `(full)` when support asks for the privacy box off;
    the words beside the box say which. "Backup" stays the word for what Restore opens. (Ron's "Your Database —
    Anonymized", Claude's form; Ron: "Agreed".)
12. **An empty list of books counts as "no books"** — this browser's books are kept and the organization applied; an
    empty browser refuses with "import your books first". **Agreed.**
13. **Absent sections are kept** (11-08's "restores as empty" reversed for best effort). **No checkboxes** (Ron chose the
    UX recommendation over a per-section choice): Restore's question lists what's missing and what happens — _"Not in
    this backup — kept as you have them: Folders (12), Book Lists (3)."_ Wiping stays available on purpose: Reset App, or
    a complete backup.
