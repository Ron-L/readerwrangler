# Plan #149: Restore folders before the books (the library check keeps entries for books not here yet)

> **Not in sprint 16** (Ron, 2026-12-25: the sprint filled at about 12 days). Planned against main at 7.37.0 — **re-check
> against the code before its check-in**; sprint 16's changes may move it.


_Planned read-only on 2026-12-24 against `main` (7.37.0). Read: TODO #149 (id 20261210-1417), BACKUP-MARKERS.md §4 B.1/B.5
and §9 item 9, BACKUP-MARKERS-PLAN.md decided item 7, `integrity.js` (all), `readerwrangler.js` loadLibrary
(7171-7650), restoreBackup (6559-6626), the save-time check (5332-5372), the folder counts (3685-3698, 3845-3862),
`backupCheck.js` RESTORE_WORDS + restorePreview, `backupWriter.js` readStoredLibrary, `mobile.js` counts, tests
`test/ui/test_restore.py` (BACKUP-006/010/014/016), `test/ui/test_restore_cloud.py` (RESTCLOUD-004),
`test/integrity.test.js`, GLOSSARY.md (Restore section)._

## The task's own lists, ticked

**"To decide first"** (from the TODO)
1. How long an entry for a missing book is kept → **question 1 for Ron** (my recommendation there).
2. How the person sees which folders wait for books → **question 2 for Ron**.

**"Found building #043"** (from the TODO)
1. Book Lists already keep entries for books not here (BACKUP-006, RESTCLOUD-004); only folders drop them → covered:
   build steps 2-5 give folders the same behaviour (hidden until the book arrives).
2. When built, Restore's refusal of a backup with no books in an empty browser (BACKUP-12, "import your books first")
   goes → covered: build step 6 (BACKUP-014 is reversed; RESTORE_WORDS.noBooksRefusal and the BACKUP-12 code retire).

## What happens today (verified in the code)

- `integrity.js` Check 1 (lines 26-44) drops every folder entry whose book isn't here (or is in the Trash). It runs at
  every start (readerwrangler.js 5202), after an Import or Restore (5461) and inside loadLibrary (7502, 7522).
- So restoring a backup with no books into an empty browser would leave every folder empty, which is why
  restoreBackup refuses it (6593-6600, BACKUP-12).
- A no-books backup over a browser WITH books keeps the books here and drops the folder entries for books not here
  ("fitted", 7505-7506 / BACKUP-010). The comment at 7518-7521 already says "until TODO #149 keeps them waiting".
- Book Lists keep such entries inside `bookIds` and hide them when drawn (15460 maps through the book map).

## The design choice (the first technical decision; it sets the size)

**A. Keep the waiting entries inside each folder's list of books** (as Book Lists do). No new part of the saved data,
but every place that reads a folder's list would have to skip them: `.bookIds` appears 174 times in readerwrangler.js,
16 in mobile.js, 14 in organizeEngine.js. The folder counts (3692, 3851; mobile.js 338, 505, 695, 736) count the raw list,
and positions in a folder (drag, paste, sort by hand) index the raw list. A wide comb, an easy place to miss one. L.

**B. Keep them beside the list: a new part of each folder, `waiting: [{ id, at }]`** (the book's id and its place in the
backup's list), the way the Trash remembers where a book was (`{ folderId, index }`). Every folder is copied with
`{ ...folder }` everywhere, so the part rides along untouched: the saved organization, Save Backup, the Complete Copy
and the phone all carry it with no change to their code. Counts and positions don't change at all. Nothing but the
library check and the Import's filing has to know it exists. M.

**Recommendation: B.** But B adds a part to the folder record that goes into **backups and the Complete Copy in the
cloud library** — a data-format change. The rule says not without a design Ron has seen: **this plan is that design,
and step 2 waits for Ron's yes (question 3).**

## 1. Build list (failing test first in each step; which steps a person sees)

1. **Function tests first** (`test/integrity.test.js`, new WAIT-001…): (a) a folder entry for a book not here becomes
   `waiting` with its place, not dropped; (b) a waiting entry whose book is here goes into its folder at its place
   (clamped), and leaves `waiting`; (c) several arriving at once keep the backup's order; (d) a book placed from waiting
   is not also reported as "in no folder"; (e) a book in the Trash isn't placed; (f) a folder with no `waiting` comes
   back as the SAME object (nothing to save). All fail today. _Not seen._
2. **integrity.js** (after Ron's yes to question 3): Check 1 moves entries for books not here into `waiting` instead of
   dropping them; a new step before it, `placeWaitingBooks(books, folders)`, puts arrived books into their folders. One
   rule at every run of the check (start, Import, Restore — Law 22). The "N missing book references removed" repair line
   goes; a waiting entry isn't a repair. _Not seen directly._
3. **The Import files arrived books in their folders, not the Inbox**: in loadLibrary's Import path (7494 and 7529),
   `placeWaitingBooks` runs **before** `fileNewBooksInInbox`, which then gets only the books nothing waited for (else a
   book would land in both). A deletion from another computer also takes its book out of `waiting` (the `withoutRemoved`
   helper, 7362). Failing test first: RESTCLOUD-005 (below). _Seen: the books go back into their folders._
4. **Restore keeps them waiting**: the three Restore sites (7502 for a normal and a no-books backup, 7522 for a backup
   without folders) now keep the entries waiting — the comment at 7518-7521 comes true. BACKUP-010 is extended: the
   entries for books not here are still in the saved organization after the Restore and after a reload. _Seen in the
   question and the receipt (step 5)._
5. **The question and the receipt say it** (backupCheck.js RESTORE_WORDS + restorePreview): a line under the Folders row
   and in the receipt, the folders' twin of today's Book Lists line (words below, question 2). Function tests first
   (`test/backupCheck.test.js`). _Seen._
6. **Retire the refusal** (BACKUP-12): a backup with no books into a browser with none restores its folders, Book Lists
   and Searches; every folder entry waits. BACKUP-014 is rewritten to expect "Backup Restored" with the empty-browser
   words (question 4); `noBooksRefusal`, its GLOSSARY row ("Approved draft (§4)") and the BACKUP-12 code go
   (`py tools/message_codes.py` regenerates MESSAGE-CODES.md). The no-books line in the question also needs its
   empty-browser form (today it would say "Restoring keeps the 0 books you have now…"). _Seen._
7. **The whole road, end to end** (`test/ui/test_restore_cloud.py`, App(relay=True)) — RESTCLOUD-005: in a fresh
   browser, restore the fixture with its books taken out (folders still name them) → every folder shows 0, nothing in
   the Inbox → `upload_fetch` the fixture's 23 books → Import → every book is in the backup's folder at its place, the
   Inbox holds only what the backup's Inbox held, no repair line (INTEG-06) in the log. Then reload: still so.
   Written first (it fails at the refusal today). _Seen._
8. **A backup saved while books wait keeps them** (BACKUP-017): restore-first, Save Backup, Reset, restore that file
   over the fixture's books → the books go into their folders. Proves the part rides through the one backup writer.
9. **Words and docs**: GLOSSARY.md rows (the new lines, the retired refusal), BACKUP-MARKERS.md §4 B.5 ("until the
   library check is changed" → done), FORMAT-POLICY.md / SERIALIZATION.md one line for the new folder part, the User
   Guide's Restore section if it says "import first" (grep at build), SUPPORT-KB.md at release.

Agents run only the tests for what they changed (integrity, backupCheck, test_restore.py, test_restore_cloud.py,
test_import_from_relay.py); the full run is at the merge.

## 2. Technical choices (one line why)

- **Design B (a `waiting` part beside the list)** — it keeps every count and position as it is; A touches ~200 readers.
- **`{ id, at }` with the place in the backup's list** — the book goes back where it was, as the Trash does; `at` is
  clamped when the folder is shorter by then.
- **One function in integrity.js, used by the check** — one rule everywhere (Law 22); a book can't be in its folder by
  one path and in the Inbox by another.
- **Placement before the Inbox filing at Import** — otherwise the same book lands in both.
- **No schema-version bump** — the part is additive; an older app copies folders with `{ ...folder }` and keeps it (to
  confirm in FORMAT-POLICY.md at build; if the policy says otherwise, that's a question, not a guess).
- **The phone ignores it** — it counts `bookIds`, which doesn't change; no mobile.js edit.

## 3. Words a person sees (all drafts for Ron; into GLOSSARY.md first)

- Under the question's Folders row (the twin of the decided Book Lists line): _N books in these folders aren't in your
  library yet — each goes into its folder when an Import brings it._ / for one: _1 book in these folders isn't in your
  library yet — it goes into its folder when an Import brings it._
- The receipt, same sentence after "Backup Restored".
- Empty browser, a backup with no books (the question's kind line, replacing the refusal): **This backup has no books.**
  _Restoring brings back your folders, Book Lists and Searches. Then import your books — each goes into its folders._
- Retired: _This backup has your folders but no books. Import your books first, then restore it again._

## 4. Questions for Ron

1. **How long does a folder keep a book that isn't in your library yet?** After a Restore, a folder can name books you
   haven't imported yet; they're kept out of sight and go into the folder when an Import brings them. Some may never come
   (a book you returned, or deleted on another computer). Keeping them costs nothing you can see, but they stay out of
   sight. Choices: keep them until the book arrives, the folder is deleted, another Restore replaces your folders, or you
   reset the app; or drop them after a set time (say 90 days); or drop them at the first Import after the Restore (risky:
   a first fetch can stop part-way). **Recommend: keep them until one of those four things happens — no time limit.**
2. **How do you see which folders are waiting for books?** Book Lists do this today with one line in the Restore
   question ("N entries point to books not yet in your library, so they aren't shown yet") and nothing anywhere else.
   Choices: the same for folders — one line in the question and in the receipt; or also a note on each waiting folder in
   the folder list; or a count in File → Data Status. **Recommend: the same as Book Lists — one line in the question and
   one in the receipt, nothing in the folder list.**
3. **May the backup file and the copy in your cloud library carry this new part of each folder?** To remember the books
   a folder is waiting for, each folder gets a short list of them beside its books. It goes into Save Backup's file and
   into the Complete Copy in your cloud library (the phone ignores it). An older ReaderWrangler keeps it untouched. The
   other way — mixing them into the folder's own list of books, as Book Lists do — needs no new part, but every count and
   position in a folder (about 200 places in the code) would have to skip them. **Recommend: the new part, as described.**
4. **The words for a backup with no books, restored into an empty browser** (today it's refused: "Import your books
   first"). Draft: **This backup has no books.** _Restoring brings back your folders, Book Lists and Searches. Then
   import your books — each goes into its folders._ And under the Folders row: _N books in these folders aren't in your
   library yet — each goes into its folder when an Import brings it._ **Recommend: these drafts.**

## 5. Risks

1. **Data-format change (hard stop until Ron's yes):** a new part on every folder that has waiting books, in the saved
   organization, the backup file and the Complete Copy. Additive, inside the encrypted copy; the relay worker never reads
   it. No relay worker change, no deploy.
2. **A waiting entry that never arrives** stays out of sight for good (question 1). Harmless to the library; tiny.
3. **Books in the Trash:** Check 1 also treats them as "not here". A folder entry for a trashed book (shouldn't exist)
   would wait; it's never placed (step 1e), and a restore from the Trash uses its own memory — Check 2 de-duplicates if
   both ever put it back.
4. **Ghost entries at a normal start now wait instead of being dropped** (one rule): a real bug that leaves a ghost would
   no longer show as "N missing book references removed" in Data Status. Acceptable: permanent delete and the Import's
   deletions remove entries themselves, so a ghost comes only from a Restore.
5. **Import placement order**: if placement ran after the Inbox filing, books would be in two places; step 1d and
   RESTCLOUD-005 hold it.
6. **Size grew**: the TODO says S; honestly M.

## 6. Size

**M** (design B). Design A would be **L**. Not S: four call sites in loadLibrary, a new part in the format, the
question/receipt lines, the reversed refusal, and two end-to-end screen tests.

## Noticed, not in scope

1. The phone's Book List count (mobile.js 837) counts the raw list — it includes books in the Trash and books not here
   yet, so it can disagree with the computer's count. File in the Backlog.
