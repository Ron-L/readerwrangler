# Backups that say what they are — one writer, markers in place

_Design for TODO "One backup writer…" (#043, id 20261108-1800b) items 1–13, with "Restore Backup asks whenever…" (#021)
item 5, and what it changes for #018, #019, #140 and #126. Written 2026-12-09 overnight (sprint 13, night 2) for Ron's
review. **No code is built until Ron has read this** — it changes the backup format. Every claim about today's code was
read in the code (sprint-13 at 9d92cae) and carries its file:line. Words a person would see are drafts, in GLOSSARY.md's
voice; the new terms go into the glossary first (question 11)._

**Words used below, once each:**
- **the book store** — the browser's database where ReaderWrangler keeps the books (`ReaderWranglerDB`, `storage.js`).
- **saved items** — the small notes the browser keeps for the site: the organization (`readerwrangler-state`), the view
  settings (`readerwrangler-explorer`), the theme, the Cloud Sync Key (`readerwrangler-relay`) and others
  (`uiHelpers.js:6-28`).
- **the organization note** — the one saved item that holds folders, Book Lists, Searches, the tag list and the list of
  blank covers together (written at `readerwrangler.js:5338-5365`). They are saved as one, so they can only be
  unreadable together.
- **a part** — one top-level piece of a backup file (books, folders, the tag list…). The list of parts is one table in
  `backupCheck.js:20-35`.
- **a marker** — a small object that stands in a part's own place and says why the real part isn't there.
- **an older version** — the app as it was before this ships: in practice a tab left open across an update (the site
  serves everyone the newest version at the next reload).
- **a plain page script** — a script that works without the app's main code (no React), like `saveMyData.js` and
  `reportProblem.js`, so it still runs on the "Something went wrong" screen and the reset page.

---

## 1. Today's backup, part by part

Two builders write the same shape: **Save Backup** (`exportBackup`, `readerwrangler.js:6736-6894`) and **the Complete
Copy** sent to the cloud library (`buildDeviceStatePayload`, `readerwrangler.js:6656-6733`, whose comment at 6654 still
says it is "shared with exportBackup" — it isn't).

**What the check does** (`backupCheck.js`, 7.26.0): for each part, absent → a problem only if the part is needed
(`backupCheck.js:44-45`); present but the wrong kind → "isn't readable", and the whole file is refused
(`backupCheck.js:46-47`, the words at 67-74). **What Restore then does with an absent part**: `backupOrganization`
(`backupCheck.js:55-61`) gives every organization part with an empty value its EMPTY value; the load
(`loadLibrary`, `readerwrangler.js:7085`) keeps the app's own value only for parts that are still absent after that.

| Part (where in the file) | Save Backup | Complete Copy | The check (7.26.0) | Restore with it absent / empty / wrong kind |
| --- | --- | --- | --- | --- |
| `schemaVersion` | "2.4" (6802) | "2.4" (6673) | needed; must start "2." (21-22) | absent or other → refused |
| `isBackup` | true (6803) | true (6674) | — (read before the check, 6522) | not true → "Not a Backup File" (6522-6525) |
| `books.items` | the book store, packed by `packBook` (6779, 6787) | same (6657, 6661) | needed; a list (23-24) | absent → refused; `[]` → a library of no books; wrong → refused |
| `books.fetchDate` / `totalBooks` | yes (6805-6807) | yes (6676-6678) | — | sets "how fresh" (7116-7121, 7162-7167) |
| `books.fetcherVersion` | "app-export" (6806) | "device-state" (6677) | — | only written to the log (7123) |
| `organization` | yes | yes | optional; an object (25) | absent → every part below EMPTY; wrong → refused |
| `organization.folders` | from the screen (6814) | from the screen (6692) | `[]` if absent; a list (26) | absent → none, books to the Inbox (7370-7374); wrong → refused |
| `organization.bookLists` | from the screen (6840) | from the screen (6693) | `[]` if absent; a list (27) | absent → none; wrong → refused |
| `organization.savedSearches` | from the screen (6839) | from the screen (6716) | `[]` if absent; a list (28) | absent → none; wrong → refused |
| `organization.tagRegistry` (the tag list) | from the screen (6838) | from the screen (6715) | `{}` if absent; needed when a book has a tag (30) | absent with tagged books → refused; wrong → refused |
| `organization.blankImageBooks` | yes (6811) | yes (6687) | `[]` if absent; a list (31) | absent → none; wrong → refused |
| `organization.explorerSettings` (view settings) | 6 settings (6816-6836) | the same 6 **+ `folderListSort`** (6694-6713) | optional; an object (32) | absent → the app's kept (7421-7424); on a library with books only the per-folder sort is taken (6439-6446) |
| `organization.theme` | **yes** (6842) | no | — | taken only on an empty app (6443, 7428-7431) |
| `organization.exportDate` | yes (6837) | **yes** (6714) | — | shown in Restore's question as the backup's date (6552) |
| `organization.appVersion` | yes (6843) | **yes** (6718) | — | not read |
| `organization.savedAt` | no | **yes** — the organization note's own time, not "now" (6686) | — | not read by Restore; the phone's "is this newer?" guard reads it (`mobile.js:2643-2645`) |
| `organization.hiddenInstances` | yes (6841) | yes (6717) | — | **never applied** — no line in the load reads it (7311-7431); always `[]` (TODO #095 item 1.1: dead since v4) |
| `collections` | only when collections were fetched (6853-6862) | same (6722-6730) | optional; an object with a list (33) | absent → every book's collections and read status reset to none (7143-7151, 7175-7177); wrong → refused |
| `relay` (the Cloud Sync Key) | **yes**, when one is set up (6848-6851) | no | optional; an object (34) | absent or no `channelId` → this browser's key kept (6410, 6453); a different key → asked (6416-6421) |

**Where the two builders differ today** (the TODO's "Found", re-checked — it is partly out of date):
1. The Complete Copy has `savedAt` and `explorerSettings.folderListSort`; Save Backup has `theme` and `relay`.
2. `fetcherVersion` says "device-state" or "app-export" (only ever logged).
3. **Not a difference any more:** the TODO says only Save Backup has `exportDate` and `appVersion` — the Complete Copy
   writes both too (6714, 6718).

**Other findings that bear on the design:**
1. Both builders take folders, Book Lists, Searches and the tag list **from the screen**, the books from the book store
   (item 5's point). Save Backup refuses while the start is unfinished (BACKUP-08, 6748-6752) and — since #019 on
   sprint-13 — while saving is held (BACKUP-09, 6742-6747).
2. The backup carries 6 of the 13 view settings this browser saves (`readerwrangler.js:5684-5699`): not the column
   order, grouping, the section open/closed states, the selected folder, the list sort — and not `folderListSort`.
   Restore doesn't apply `folderListSort` even when present (7396-7420 never sets it) — item 2 needs both halves.
3. Restore's question appears only when the app already has books (6537-6540): on an empty app, any file restores
   without a word.
4. The relay push after a Restore forwards the file's `books` and `collections` as they are (`sendRestoreToRelay`,
   6367-6376), and the phone reads the Complete Copy's `folders` with `org.folders || []` then `.some(…)`
   (`mobile.js:93-96`) — **a marker must never reach either** (section 3).
5. The picker-first save (file window first, then the slow work, then "Saved") is written three times: Save Backup
   (6762-6882), `saveMyData.js:111-159`, and Save as Spreadsheet (~6896-6935). Law 22: one.
6. `readSavedOrganization` (`uiHelpers.js:87-104`) **writes** the set-aside copy as part of reading. A backup writer
   needs the reading without the write.
7. **Item 13 is already true:** all four reset lists clear the set-aside copy (`reset.js:8`, `readerwrangler.html:480`,
   `mobile.js:2896`, `readerwrangler.js:6983`).

---

## 2. One writer (items 1–5)

**The shape:** one plain page script, `backupWriter.js` (published as `window.RWBackup`), which grows out of
`saveMyData.js` (#018) and replaces both builders. Plain, so the emergency screen and the reset page can run it with the
app broken (item 11). Three pieces, each with one job:

1. **`readStoredLibrary()` — read storage, never the screen** (item 5). Read-only:
   1. the books: the book store's records, through `saveMyData.js`'s read-only reader (`readBooks`, 89-107 — it never
      creates a book store), after waiting for any book save already queued (`storage.js:101-113`, the write queue —
      exposed as one `whenBooksSaved()`);
   2. the organization note: through the **same reading as the start** — the start's lines 5124-5144 become one
      function in `uiHelpers.js` that both call, without the set-aside write (finding 6);
   3. the view settings, the theme, the library and collections dates (`readerwrangler-status`), the Cloud Sync Key —
      each through `readSaved` (`uiHelpers.js:52-72`).

   Answers `{ books | bookProblem, organization | organizationProblem, view, theme, status, key }`.

2. **`buildBackup(stored, choices)` — pure** (testable in Node, like `backupCheck.js`): one file from what was read.
   - **What every file has:** `schemaVersion`, `isBackup`, `books`, `organization` (folders, Book Lists, Searches, tag
     list, blank covers, view settings **with `folderListSort`** — item 2), `exportDate`, `appVersion`, `theme`,
     `collections` (when fetched).
   - **What each caller adds** (item 1):
     | Caller | Adds | Says to the writer |
     | --- | --- | --- |
     | Save Backup | the Cloud Sync Key (`relay`), when set up | `{ key: 'include' }` |
     | Complete Copy | `organization.savedAt` (the note's own time) | `{ forCloud: true }` — **complete only**: a part missing → no copy, the push waits (as the held state already does, 5419) |
     | Report a problem's copy / Share Library | `"relay": {"leftOut": true}` | `{ key: 'leaveOut' }` |
     | The demo file | `"demo": true` and the key left out | `{ demo: true }` |
   - `fetcherVersion` names the caller ("app-export", "device-state", "emergency"…) — only a log line reads it.
   - The theme rides along in every file; Restore keeps its rule (taken only on an empty app).

3. **`saveFile(file, name)` — the one picker-first save** (finding 5): Save Backup, the emergency save, Report's copy and
   (when it moves) Save as Spreadsheet.

**Storage vs the screen** (item 5's check, "nothing pending is lost"): the organization note is saved by an effect after
every change (5338-5365) — React runs such effects before it handles the next click, so a click on Save Backup should
find it saved (React's documented rule, not yet checked here — the test below is what settles it); the book saves queue (`storage.js:101-113`) and the writer waits for the queue. A test pins both: make a
change and press Save Backup in the same moment; the file has the change. **The one exception is Restore's own push to
the cloud** (7452-7458): it runs before the restored organization is saved, so it passes what it applied as the
organization (today's `pushOrgOverride`, made explicit: `buildBackup({ ...stored, organization: applied }, …)`).

**What goes away:** `buildDeviceStatePayload`'s copy, Save Backup's copy, BACKUP-08 (reading storage is safe during and
after a failed start — the start writes nothing until it finishes, F1), and BACKUP-09 (item 6). `hiddenInstances`:
question 9.

---

## 3. Markers in each part's own place (items 7–8)

**The rule (Ron's):** one source of truth — a part that isn't there says so where it would be; nothing at the top lists
what's missing. What a file is gets **worked out by reading it** (section 4's `backupKind`), never stored.

**The two markers:**
- **Missing:** `{"missing": true, "why": "couldn't be read"}` in place of the part. One `why` today ("couldn't be read"
  — an organization note that doesn't read, or has a shape this version can't use); the field is there for the person
  who opens the file, and for later reasons.
- **Left out on purpose:** `"relay": {"leftOut": true}` — the Cloud Sync Key's real place is `relay` (question 1: the
  TODO's example said `"credentials"`).

**Kinds are properties, not one choice** (item 8): a file can be complete or partial; shareable or not; the demo or not.
The demo is complete and shareable.

**Every part, what it looks like, and what an older version does with it.** "The 7.26 check" is `backupCheck.js` as it is
today (7.26.0–7.35.0). Verified by reading `backupProblems` (39-51): an object where a list belongs is "unreadable" and
**the whole file is refused**; an object where an object belongs passes.

| Part | When it's missing | Older version (7.26–7.35) | Safe? |
| --- | --- | --- | --- |
| `books` | `"books": {"missing": true, "why": …}` — the book store couldn't be read | `books.items` absent → "it's missing its list of books" → refused (23-24, 44-45) | **Yes** |
| `organization.folders` | `"folders": {"missing": true, "why": …}` | not a list → refused (26, 46-47) | **Yes** |
| `organization.bookLists` | marker | not a list → refused (27) | **Yes** |
| `organization.savedSearches` | marker | not a list → refused (28) | **Yes** |
| `organization.blankImageBooks` | marker | not a list → refused (31) | **Yes** |
| `organization.tagRegistry` | marker | **an object → accepted**, restored as a tag list with two tags, "missing" and "why"; making any new tag then crashes (`t.label.toLowerCase()` on `true`, `readerwrangler.js:1584`) | **No, alone** — see below |
| `organization.explorerSettings` | marker (a view-settings note that doesn't read — rare: `readSaved` falls back to defaults) | an object → accepted; every setting is read through `if (settings.x)` (7399-7420) → nothing applied, the app's settings kept | **Yes** — and "kept" is exactly the new meaning |
| `collections` | marker (they come from the book store's records, so only with `books` missing) | not an object with a list → refused (33) | **Yes** |
| `relay` | `{"leftOut": true}`, or `{"missing": true, …}` if the key's note doesn't read | an object → accepted; no `channelId` → not adopted, this browser's key kept (6410, 6453) — the demo file's `"relay": {}` takes this path today | **Yes** |
| `organization` as a whole | **never written as a marker** | it would pass (25) and `backupOrganization` would make every part inside it EMPTY | **No** — so markers go inside it, never in its place |
| `"demo": true` (top level, #140) | — | unknown top-level names are never read (the check walks only its table; the load reads named parts) — a normal library | **Yes** |

**The tag list — the one unsafe case, and what to do.** The tag list lives in the organization note with the folders, so
the writer can only ever find it unreadable when the folders are unreadable too — and then the folders' marker makes an
older version refuse the whole file before the tag list matters. (The other way a part goes missing — the note reads
but has no folder list — leaves the tag list readable, so it's written for real.) **Proposed:** rely on that, and pin it
with a test rather than a mechanism (Law 23): every partial file the writer can produce is given to a frozen copy of
today's check (a test fixture, `test/fixtures/backupCheck-7.26.js`) and must be refused or, for `relay` and the view
settings, kept. A hand-edited file that marks only the tag list could still trip an older version — accepted (question
2).

**Versions before 7.26.0** (no parts check; Restore up to 2026-11-10) would keep the app's folders, Book Lists and
Searches for a marker (each read through `Array.isArray` — `git show v7.25.0:readerwrangler.js`, 6727-6759) but take
a tag list marker as the tag list (6728). No one runs those versions (not launched; Rule 0), so nothing is proposed.

**`schemaVersion`:** "2.5" for files with markers possible (all files from this writer). Older versions accept any "2.";
the number is a record for support, not a gate (question 10).

**The damaged text itself** — when the organization note doesn't read, a savvy person (Ron's "edit the JSON") or we,
from a report, could often mend it by hand. Proposed: the partial file carries it once, in its own place,
`organization.unreadableText` (older versions keep unknown parts and never read them, `backupCheck.js:53-54`)
(question 5).

---

## 4. Restore with markers (item 9; #021 items 1, 2, 5)

**The one place Restore reads markers:** `backupKind(file)` in `backupCheck.js`, beside the parts table — each row gains
one column, "may be missing" (and the words for it). It answers:

```
{ complete: true | false,
  missing: [{ part: 'folders', words: 'your folders', why: "couldn't be read" }, …],
  keyLeftOut: true | false,      // shareable
  demo: true | false,
  counts: { books, folders, bookLists, searches } }
```

Everything else asks it: the check (a marker is not a problem), `backupOrganization` (a marker → leave the part
**absent**, not empty), Restore's question (the words), and #140's "remember this is the demo". **#140 is being built
tonight** and needs only `demo`; if it lands with its own reading of `file.demo === true`, this work moves that one line
into `backupKind` — one place, no second reader (Law 22).

**What Restore keeps from the app for each missing part.** The load already has the "absent → keep the app's" path for
every organization part (7316-7424: "absent → preserve current") — today `backupOrganization` fills absent parts with
empty values before the load sees them. A marker skips that fill, so the existing path does the keeping:

| Missing in the file | Restore keeps | Change needed in the load |
| --- | --- | --- |
| folders | the app's folders | the integrity check must run on them too — today the "kept" branch (7388-7393) doesn't, and the file's books in no folder would be caught later as an error (INTEG-08) instead of going to the Inbox quietly |
| Book Lists, Searches, blank covers | the app's | none |
| tag list | the app's | none (the warning names it: tags from the backup the app doesn't know stay on the books but leave the tag filter) |
| view settings | the app's | none |
| collections | each book's collections and read status from the app, matched by book | new: today absent means "none fetched" and resets them (7143-7151) |
| books | the app's books | new; **refused when the app has no books** — a library with no books is unusable (Ron's rule, 2026-11-08: "if that makes it unusable, we reject it") |
| the Cloud Sync Key (left out) | this browser's key | none (today's path, 6410) |

**And the cloud:** after a partial Restore, the relay push sends only what's real — no `books` marker becomes a reset run
(`sendRestoreToRelay` skips when books are missing; collections left out when missing), and the Complete Copy is built
from what the app now has (complete, so it goes).

**The question before restoring** — asked whenever the app has an organization (#021 item 1) **or** the file isn't
complete or is the demo (so a partial file never restores in silence on an empty app — finding 3). Drafts:

1. Title: **Restore backup?**
2. _This backup is from 9 December 2026, 21:30 — today._ (as now, 12766)
3. The kind, read from the file:
   - complete: _It's a complete backup._
   - partial: _**It's a partial backup.** When it was saved, your folders, Book Lists and Searches couldn't be read, so
     they aren't in it. Restoring keeps the ones you have now — that can leave books and folders that don't match. If
     the library looks wrong afterwards, restore a complete backup, or reset the app._
   - key left out: _It doesn't include a Cloud Sync Key — ReaderWrangler keeps using the one in this browser._ (or, with
     none here: _You can set up Cloud Sync afterwards._)
   - demo: _This is the Demo Library._ (#140's words take over from here.)
4. The counts, now and in the backup (#021 item 2) — a small table: Books · Folders · Book Lists · Searches; a missing
   part shows "not in the backup — yours kept".
5. Today's "Not in this backup — restoring removes:" lines (12772-12785) stay, counted only over parts the file has.
6. Buttons as today: [Back up current first…] [Cancel] [Restore].

**When the books are missing and the app has none** — refused before the question: _This backup can't be restored here:
its books couldn't be read when it was saved, and this browser has no books to keep. Restore a backup that has your
books first, then this one if you need its folders. Nothing was changed._

---

## 5. Who writes which kind

| Writer | Key | Can be partial | Demo | Default name (item 10) |
| --- | --- | --- | --- | --- |
| **Save Backup** | included | yes — when a part can't be read: **never refused** (item 6) | no | `readerwrangler-backup-2026-12-09 21.30.json`, or `… (partial).json` |
| **Complete Copy** (cloud) | never | **never** — the push waits | no | — |
| **"Save my data to a file first"** (#018) | included (question 3) | yes | no | as Save Backup |
| **Report a problem's copy** (item 12) | left out | yes | no | `… (shareable).json` / `… (partial, shareable).json` |
| **The demo file** (#140, #068) | left out | no | yes | `readerwrangler-demo-library.json` (fixed — the site's download) |
| **Share Library** (#126, after launch) | left out | yes | no | question 7 |

The name is a convenience only (people rename files) — Restore reads the markers, never the name.

**Save Backup when the folders can't be read** (the #019 held state): it saves a partial backup and says so in its
receipt — _Saved a partial backup — your folders, Book Lists and Searches couldn't be read, so they aren't in it. →
readerwrangler-backup-2026-12-09 21.30 (partial).json_.

**The emergency save, run with the app broken** (item 11). The "Something went wrong" screen appears only when the app's
code arrived and then failed (`readerwrangler.html:399-401`, 434-460) — the plain scripts it needs are there. So:
1. `backupWriter.js` loads after `uiHelpers.js` and `bookFields.js` (for `packBook`); today `saveMyData.js` loads before
   them (`readerwrangler.html:172` vs 176, 179).
2. The reset page (`reset.html:99-104`) loads `uiHelpers.js` and `bookFields.js` too (both are plain: constants and
   functions, no app). If either failed to download there, the button says the save isn't available here and to reload.
3. The file is a real backup: Restore opens it (EMERG-011 reverses). Its key: question 3 — recommended **kept**, because
   this is the copy for after a reset, and a reset deletes the key from this browser; the copy to send us comes from the
   Report box on the same screen (item 12).
4. What the app may have choked on is in that file. If a Restore of it breaks again, the person still has the file to
   send us, and "Restore checks every book, folder and list…" (#042) is the guard for that — not this task.

**Report a problem's shareable copy** (item 12), in the app's Help → Report a problem… and on the emergency screen and
reset page (one helper, `reportProblem.js`). Drafts:
1. A button: **Save a copy for us** — under it: _Your books, notes and organization in one file, without your Cloud Sync
   Key. Attach it to your email._ (Notes: question 6.)
2. After it saves: _Saved: readerwrangler-backup-2026-12-09 21.30 (shareable).json._ Then **Email us** opens the mail
   program with the body line _Please attach the file I just saved: readerwrangler-backup-… (shareable).json_ (a mail
   link can't attach a file itself; the name keeps the body short — the diagnostics stay on the clipboard as now).
3. Beside **Report on GitHub**: _Reports on GitHub are public — don't attach your library there; email it to us
   instead._

**Words today that change** — `saveMyData.js:36-37` says "Your Cloud Sync credentials are left out"; "credentials" is on
the never-see list (GLOSSARY "Words users never see"). Gone with the rewrite.

---

## 6. What changes for #019 and #018, and the order of building

**#019 — "A saved organization that can't be read is kept aside…"** (built, on sprint-13 as df490d0, held):
1. Save Backup is no longer refused in the held state (BACKUP-09 and its box go; `readerwrangler.js:6742-6747`): it
   writes a partial backup.
2. STORE-01's advice (5297-5299), drafted: _A backup saved now will be partial: it says what couldn't be read. If you
   have a complete backup, restore it: File → Restore Backup…. No backup? Send us this: Help → Report a problem…. What
   couldn't be read is kept in this browser._
3. The strip keeps its words; its [Restore Backup…] stays first.
4. BOOT-01's advice (5315-5317) can say again: _Save a backup now — File → Save Backup… — then reload._ (item 5's
   promise: the backup comes from storage, which holds the whole library.)
5. **A partial Restore while saving is held** — the file brings no folders, so the screen's stand-in Inbox stays. Reopen
   saving or keep it held? Question 4.

**#018 — "The 'Something went wrong' screen…"** (built, on sprint-13 as 1dd9ef1, held):
1. "Save my data to a file first" writes a backup through the writer (complete or partial; the key per question 3).
2. Its explanation, drafted: _Your books, folders and settings from this browser, saved as a backup — restore it after
   the reset with File → Restore Backup…._ The file's name follows Save Backup's.
3. The Report box on the same screen gains the shareable copy (item 12).
4. Tests that reverse: EMERG-011 (Restore now accepts the file), SAVEFN-005 (it is dressed as a backup now).

**Build order — smallest safe steps, each with its failing test first:**
1. **Read markers** (`backupCheck.js`: the "may be missing" column, `backupKind`, `backupOrganization` leaves a marker
   absent). Nothing writes markers yet, so nothing changes for anyone. Tests (Node, BCHK-011…): each marker read
   right; kinds combine; the frozen-7.26 check refuses every partial shape the writer can make (section 3's table as
   tests). _Folds in #140's demo reading if it has landed._
2. **The pure writer** (`buildBackup`). Tests (Node): today's library → field for field today's Save Backup file
   (fixture) except the decided changes (`folderListSort`, `schemaVersion`); each kind; `backupKind(buildBackup(x))`
   says what was asked; the Complete Copy refuses a partial build.
3. **Read storage** (`readStoredLibrary`, the start's organization reading shared, `whenBooksSaved`). Tests: the reading
   is read-only (no book store created, no set-aside written); the same-moment change is in the file.
4. **Save Backup and the Complete Copy through the writer** (items 1, 2, 4, 5): the two builders deleted; Restore applies
   `folderListSort`. Tests (item 4): Save Backup → Restore and a relay round trip give the same organization; a backup
   after a failed start is complete (BOOT-01's case).
5. **Restore honours markers** (item 9) and **asks with the kind and counts** (#021 items 1, 2, 5): kept parts per
   section 4, the integrity check on kept folders, the books-missing refusal, the relay push skips markers. Tests (UI):
   each missing part kept; the question's kind lines; a partial file on an empty app asks.
6. **#019 unheld** — the held state saves a partial backup; its words. Tests: test_unreadable_org.py's BACKUP-09 case
   becomes "saves a partial backup".
7. **#018 unheld** — the emergency save through the writer; the reset page's scripts. Tests: EMERG-011 / SAVEFN-005
   reversed; the reset page saves a restorable file.
8. **Report a problem's shareable copy** (item 12). Tests: RPT- (the file has no key; the mail body names it).
9. Then "Restore from Cloud Sync" (#044) reads the Complete Copy through the same Restore; Share Library (#126) is one
   more caller.

Steps 1–3 change nothing a person sees and can merge one by one. Size: L (the TODO's "M → L?").

---

## 7. Open questions for Ron

1. **The key's marker sits in the key's own place: `"relay": {"leftOut": true}`** — the TODO's example wrote
   `"credentials"`, but the key has always been stored under `relay` in backups. _Recommend `relay`:_ one place for the
   key, and an older version treats it safely (keeps this browser's key — the demo file's empty `relay` does exactly
   that today).
2. **The tag list's marker could trip an older version if it were ever the only part missing.** The app can't write
   such a file (the tag list and folders are saved together), and a test will hold that. _Recommend: accept it_ — the
   only way to get one is to edit a file by hand and restore it into a tab left open from before the update.
3. **Does "Save my data to a file first" keep the Cloud Sync Key?** It's the copy for after a reset, and a reset deletes
   the key from this browser — without it, the person must find the key or make a new one (a new cloud library).
   _Recommend: keep it in;_ the copy to send us comes from the Report box beside it, without the key.
4. **A partial backup restored while saving is held** (#019's state: the folders couldn't be read, nothing saves). The
   file has no folders either, so the screen's one Inbox stays. _Recommend: saving reopens_ (you chose to restore; the
   unreadable original is already kept aside), **unless** the kept-aside copy couldn't be made (storage full) — then it
   stays held, since the original in place is the only copy.
5. **Put the unreadable text itself in a partial backup** (`organization.unreadableText`)? It's the folders, Book Lists
   and Searches as they were saved, just not readable by the app — often mendable by hand. _Recommend yes_ — it's the
   person's data, and it's what we'd need from a report.
6. **Does Report a problem's copy include notes?** Share Library (#126) decided a switch, off by default, because notes
   can be private. A copy for us is different — we may need them to see the problem. _Recommend: included, and the words
   say so_ ("Your books, notes and organization…").
7. **Share Library's file name** — #126 decided `readerwrangler-share-<date> <time>.json`; item 10 says the kind goes
   before the dot. _Recommend one rule: the start says what made it, the end says the kind_ —
   `readerwrangler-share-… (shareable).json` reads twice, so either keep #126's name as is (it says "share" already) or
   follow the rule; your choice, nothing hangs on it.
8. **The view settings a backup carries.** Item 2 adds the folder order (Manual / Name). The backup still leaves out 6
   others this browser saves (column order, grouping, open/closed sections…). _Recommend: file it_ (Backlog) — not
   asked for, and Restore applies view settings only on an empty app anyway.
9. **Stop writing `hiddenInstances`** — always empty, nothing restores it, dead since v4 (#095). _Recommend: yes, in
   the one writer_ — the phone reads it as `|| []`, so its absence is safe (`mobile.js:127`).
10. **`schemaVersion` "2.5"** for this writer's files. _Recommend yes_ — older versions accept any "2.", and support can
    tell the new files apart.
11. **New words for the glossary** (yours to decide, GLOSSARY.md first): **partial backup** ("a backup with some parts
    missing — it says which"), **shareable** (no Cloud Sync Key inside), and the button **Save a copy for us**.
12. **Restore's question on an empty app** — today a backup restores without a word when the app has no books. With
    kinds, a partial or demo file should still say what it is. _Recommend: ask whenever the file isn't complete or is
    the demo_, even on an empty app; a complete backup onto an empty app still restores straight away.
