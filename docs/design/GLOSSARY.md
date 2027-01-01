# Glossary — the words ReaderWrangler shows users

_The single list of user-facing terms (Ron, 2026-11-04: "show me our legend / terms / glossary"). **Decided** terms
come from their decision records; **proposed** ones are under discussion and change status here when decided. Words
users never see (IndexedDB, JSON, localStorage, tombstone, Relay, "Sync now"…) are listed at the end._

_**Read this before writing any words a person sees** — a message, a button, a help line, a page, the CHANGELOG (Ron,
2026-11-12: CLAUDE.md points here; every agent brief that touches words names this file). A new term, or a change, is
proposed here first and decided by Ron. (Until 2026-11-12 this header said the User Guide's glossary is built from this
list — no page had a glossary; a page built from this file is TODO "A glossary page on the site, built from
GLOSSARY.md".)_

## How ReaderWrangler speaks — the voice (Ron + Claude, 2026-12-06)

Outside review 4 heard three voices: the salesman on the site ("Then the magic happens", "Finally!", "It's Free!"), the
engineer in setup ("configure your relay", "credentials baked in", "Validating APIs"), and "a plain, kind, exact voice"
in the help notes — "A Book List is a stack of index cards … tear up a card and the book stays on its shelf". **The
third is ReaderWrangler's voice, everywhere** — distilled from Ron's own corrections over the weeks.

1. **Plain** — the words a Kindle reader uses, never the builders' (the never-see list at the end).
   _Yes:_ "Books you sent from Amazon are ready." _No:_ "New library data available on the relay."
2. **Exact** — say what's true, including what it doesn't do; no claim we can't show ("the only", "never", "instantly").
   _Yes:_ "Amazon's Your Books page shows your covers as one long list, sortable only by author, title or date bought."
   _No:_ "Amazon won't let you sort, group, or reorder."
3. **Kind** — speak to the person ("your books"), in the active voice, and say what to do next: give the button.
   _Yes:_ "First set up ReaderWrangler on a computer." _No:_ "ReaderWrangler must first be set up."
4. **Calm** — no exclamation marks; no "magic", "Finally", "That's it", "the heavy lifting" (Ron: "I can do without a
   single exclamation mark").
5. **Short** — one idea per sentence; the first sentence answers.
6. **Selling — the home page and the Features page** sell; that's their job (Ron). They may be bolder and shorter and
   lead with the benefit — but with specifics, not hype: a bold benefit line, then the true detail.
   _Yes:_ "Unbury your next great read." "Your own order, folders inside folders, reading lists, and tags of your own."
   _No:_ "The only tool for Amazon Kindle libraries." "It's Free!"

**The one exception — the loading screen's rotating lines** (readerwrangler.html, the `blurbs` list): playful by design
and mixed with silly sayings, they get a pass (Ron, 2026-12-06) — and wherever else such lines are used.

## On screen today — until the Cloud Sync rename ships

Until the rename ships (TODO "Cloud Sync: rename Relay…"), the app still shows **Relay, Credentials, Channel ID,
Passphrase, Import from Relay, Download Library / Download Collections** — mirror those exact words on the surfaces
that show them (don't invent "Cloud Storage"); they become the Cloud Sync words below when the rename ships. **Plain
"cloud" is fine in ordinary prose** ("syncs through the cloud") — the 2026-08-28 vocabulary rule (7.0.1–7.4.0
post-mortem).

## Cloud Sync (decided 2026-10-23 — docs/design/CLOUD-SYNC-NAMING.md; building it: TODO "Cloud Sync: rename Relay…")

**The concept (Ron, 2026-11-29): Cloud Sync is an encrypted cloud store — a server that keeps your library — not a
relay that passes things along.** Your library lives in your browser **and**, encrypted, in your cloud library; only
your Cloud Sync Key opens it, and we can't. So no words a person sees may say or imply that the data stays only in
the browser, that the cloud copy is temporary, or that the service "just passes things along" ("stays in your
browser", "temporary copy", "relay", "never leaves your device" for the library). Why, and what was weighed:
`docs/design/DATA-DURABILITY.md`, "The cloud is a server, not a relay". ("Relay" stays as the code's internal name.)

| Term | Meaning | Status |
| --- | --- | --- |
| **Cloud Sync** | The service that carries your library and organization between your computer, your phone and the bookmarklet, encrypted end to end. Replaces "Relay". | Decided |
| **Cloud Sync Setup** | The window where you set it up (was Relay Setup). | Decided |
| **Cloud Sync Key** | The one secret that opens your cloud library: `RW1-` + 13 groups of 5 characters. Replaces Credentials / Channel ID / Passphrase. Whoever has it can read **and change** your cloud copy. | Decided |
| **Support code** | The last 6 characters of the key's ID, shown beside the key — safe to quote to support. | Decided |
| **Save Key** | Save the key you typed (was "Save Credentials"). | Decided |
| **Make a new key** | Replace your key and lock out the old one ("change the locks"); your books and folders stay as they are. | Decided |
| **Import** (from Cloud Sync) | The click that brings new data in — never "Sync now". | Decided |
| **Send Library / Send Collections to ReaderWrangler** | The bookmarklet's buttons on Amazon's page. | Decided |
| **the sync server** | The server, on the security and site pages (was "relay server"). | Decided |
| **your cloud library** | What your Cloud Sync Key opens, held by Cloud Sync — **always encrypted**, readable only with your key in your ReaderWrangler or your bookmarklets. Two purposes: **(1) where your library is kept** besides your browser — the bookmarklet's fetches land there, the app and the phone read from it (a server, not a relay — the concept above, 2026-11-29); **(2) a backup** of your books and organization — **File → Restore from Relay…** brings them back, no backup file needed (7.40.0; "Keep your tabs and browsers in step…" will use the same reading to catch a browser up). _(Until 7.40.0 this said "books today; your organization once the app can take it back… until then, Save Backup is your backup" — false since Restore from Cloud Sync: test_retired_claims.py; Claude, 2026-12-29.)_ A **new key means a new cloud library** — no problem: your next fetch and your next change fill it (set up the bookmarklet and phone again — the old key is built into them); "Make a new key" deletes the old one right away, and a cloud library nobody uses for a year is deleted (planned). Inside it: two copies — the Fetched Copy and the Complete Copy (see "Our working names"). | Decided 2026-11-04 (Ron); **renamed 2026-11-23** (Ron) from "your cloud copy" — "copy" now means only one of its two parts |

## Backups

| Term | Meaning | Status |
| --- | --- | --- |
| **Save Backup / Restore Backup** | A file of your whole library and organization — never "Import/Export". Restore **replaces** what this browser has. | Decided (CLAUDE.md). **Meaning to update with 7.37.0** (best effort, Ron 2026-12-10 §10.13): Restore replaces what the backup brings and keeps what it doesn't — proposed: "Restore **replaces** what the backup brings; what it doesn't bring stays as you have it" (Claude, 2026-12-22; the wording Ron's — plan row 32) |
| **key password** | An optional password that **locks the Cloud Sync Key inside your backups**, so sharing a backup file doesn't share access to your cloud library. Forgetting it loses nothing but the key (restore everything else; enter the key or make a new one). | Decided 2026-11-04 (not "backup password" — reads as "protects the backup" or "a spare password"); menu **File → Key Password…** |
| **lock** (the key) | What the key password does — chosen over "scramble" (sounds undoable by anyone) and "encrypt" (that's what Cloud Sync does). | Decided 2026-11-04 |
| **Save as Spreadsheet** | Your books as a spreadsheet file (CSV) — no key, no organization. | Decided (7.10) |

### Save Backup's file and its receipt, and the cloud send after a Restore (7.38.0 — TODO #206 "One backup writer…")

| Where | Words | Status |
| --- | --- | --- |
| The file's name | `readerwrangler-backup-<date> <hh.mm>.json` · `… (incomplete).json` · `… (demo).json` | Decided (BACKUP-MARKERS.md §5, §10.9) |
| — both kinds (rare) | `… (demo, incomplete).json` | **Proposed** (Claude, 2026-12-25 — plan-206 logged it, not asked; Restore never reads the name) |
| Save Backup's receipt, incomplete | _Saved an incomplete backup — your folders, Book Lists, Searches, tag list and list of blank covers couldn't be read, so they aren't in it. → readerwrangler-backup-… (incomplete).json_ — naming exactly the parts the file marks, with the Restore question's own nouns (_your books and collections…_, _your view settings…_, _your tag list couldn't be read, so it isn't in it._) | Approved draft (§5); "names exactly what's missing" decided by Ron, 2026-12-24 (plan-206 item 1). Words in `backupCheck.js` savedIncompleteText |
| Save Backup's receipt, complete | _Backup saved — 3,295 books, 4.1 MB → name_ · _Backup cancelled — nothing saved_ | Today's |
| [Back up current first…] | (no words of its own — Save Backup's receipt is the one message; _Current state backed up_ retired: it was said after a cancel or a failure too) | Decided (plan-206 item 7) |
| BOOT-01's advice (the start failed) | _Save a backup now — File → Save Backup… — then reload the page. If this keeps happening, press Copy details and send it to us through Feedback at the bottom of the window._ | Approved draft (§7.5) + today's second sentence; _Don't save a backup now_ retired (test_retired_claims.py) |
| Restore's receipt, the cloud send failed | _3,295 books restored. Sending them to the cloud didn't work — it's tried again at your next change, or when you leave this tab._ | Decided (Ron, 2026-12-24, plan-206 item 2) |
| — the same, a backup with no books | _Restored. Sending it to the cloud didn't work — it's tried again at your next change, or when you leave this tab._ | **Proposed** (Claude, 2026-12-25 — the no-books form of the decided line) |
| User Guide, sending a backup without the credentials (FAQ steps 2–3) | _2. Search for `"relay"`. Delete from the line `"relay": {` down to its closing `}` — and the comma after it, if there is one. 3. If there was no comma after it, delete the comma at the end of the line just above where `"relay"` was._ | Decided (2026-12-22, item 11) |

### When the saved folders can't be read (7.38.0 — TODO #019 "A saved organization that can't be read is kept aside…")

| Where | Words | Status |
| --- | --- | --- |
| The strip (while saving is paused) | ⚠️ **Your saved folders couldn't be read, so changes to your folders, Book Lists and Searches aren't being saved.** Changes to your books — tags, notes, ratings — still are. **[Report a problem…] [Restore Backup…]** | Approved draft (BACKUP-MARKERS.md §10.7) |
| — its buttons, on hover | _Copies the diagnostics, then lets you email us or report it on GitHub_ · _Your latest backup brings your folders back, and saving starts again_ | As built in sprint 13; kept (Ron, 2026-12-24/25, plan-019 item 2) |
| The box (STORE-01), saving paused — its line | _Your saved folders, Book Lists and Searches couldn't be read, so changes to them aren't being saved for now._ | Decided (2026-12-22, item 8) **Replaced** (Ron, 2026-12-27, plan-019 item 9): the window below, with books |
| — its advice | _A backup saved now will be incomplete: it says what couldn't be read. If you have a complete backup, restore it: File → Restore Backup…. No backup? Tell us. What couldn't be read is kept in this browser._ **[Report a problem…]** | Decided (item 8), with "Tell us: Help → Report a problem…." made a button (plan-019 item 3: a button, not directions) — **"No backup? Tell us." is Claude's reading of the two decisions together** (Proposed, 2026-12-25) **Replaced/retired** (Ron, 2026-12-27, plan-019 item 9) — the backup's own name says "(incomplete)"; test_retired_claims.py |
| The window, both cases (STORE-01 with books — saving paused; STORE-14 without — the copy kept aside, saving goes on) | title **Your folders couldn't be loaded** · **With books:** _ReaderWrangler couldn't read your saved folders and Book Lists in this browser, so for now all your books are in the Inbox. Your books themselves aren't affected._ / _Until this is fixed, ReaderWrangler won't save changes to your folders, so the copy it couldn't read isn't replaced. That copy is kept in this browser, not deleted. If you report the problem, we may ask you for it._ / _If you have a backup, restore it. If this keeps happening, tell us._ **[Restore Backup…] [Report a problem…]** _(code STORE-01)_ · **Without books:** _ReaderWrangler couldn't read your saved folders and Book Lists in this browser._ / _The copy it couldn't read is kept in this browser, not deleted. If you report the problem, we may ask you for it._ / _If you have a backup, restore it. If this keeps happening, tell us._ — the same buttons, _(code STORE-14)_. Both name exactly the parts that couldn't be read (_folders_ / _folders and Book Lists_ / _folders, Book Lists and Searches_) | Decided (Ron, 2026-12-27, plan-019 items 6 and 9); **the without-books second paragraph keeps item 6's "The copy it couldn't read…"** (Claude — item 9 says only "without 'won't save changes…'", and its "That copy…" would point at nothing) |
| Restore's receipt, saving paused before | _Saving is back on._ | Approved draft (BACKUP-MARKERS.md §4, §8.4) |
| — the backup has no folders | _Saving is still paused — this backup doesn't have your folders either._ | Decided (Ron, 2026-12-24, plan-019 item 1) |
| — the copy couldn't be kept aside (storage full): asked before a Restore that brings folders | _ReaderWrangler couldn't read the folders it had saved in this browser, and there was no room left in this browser to keep a copy of them. Restoring this backup replaces those old folders with the backup's, for good — they can't be recovered afterwards._ **[Cancel] [Restore anyway]** | Decided (Ron, 2026-12-27) — replaces "Saving is still paused — the folders that couldn't be read are the only copy…"; **the window's title "Restore Backup" Proposed** (Claude, 2026-12-27) |
| Save Backup while paused | the incomplete receipt and `… (incomplete).json` (above) | From #206 |
| Retired | _…isn't saving any changes_ (the held build's title: a book's own changes still save) | test_retired_claims.py |

### When the app won't open — the "Something went wrong" screen and the reset page (7.38.0 — TODO #018)

| Where | Words | Status |
| --- | --- | --- |
| Couldn't load — title, text, button | **ReaderWrangler couldn't load** · _Part of the ReaderWrangler app didn't arrive from the internet, so it couldn't start. Check your internet connection, then reload the page. Your library in this browser is safe — it wasn't touched._ · **[Reload the page]** (no reset) | Decided (Ron, 2026-12-25, plan-018 item 1) |
| — after it, for when reloading keeps failing | _If reloading doesn't help, the website part of the app comes from may be down — try again later._ | Decided (Ron, 2026-12-27, plan-018 item 10) |
| Save, reset and restore… — the file went as a download (no file window) | _Your backup is downloading. Check that it's in your Downloads folder, then press **[Erase and restore]**._ — nothing is erased until it's pressed (no timer) | Decided (Ron, 2026-12-27, plan-018 item 9) |
| Something went wrong — text, button | _ReaderWrangler loaded, but stopped with an error while starting. Reload the page to try again — that's often enough to fix it._ · **[Reload the page]** | Decided (item 2) |
| — the one button | _If you see this page again after the reload, the button below fixes most problems:_ **[Save, reset and restore…]** · _It does three things, in order: 1. Saves your books, folders and settings to a backup file — you choose where. 2. **Erases everything ReaderWrangler keeps in this browser.** Step 3 is what brings it back. 3. Reopens ReaderWrangler and asks you to restore the file you just saved. If the save doesn't work, nothing is erased._ | Decided (items 2–3) |
| — the save's lines | _Saving your data…_ · _Saved: (file name) (3,295 books)._ · _Save cancelled — nothing was saved._ · _Your data couldn't be saved to a file. Don't reset — your library is still in this browser, and a reset would erase it. Tell us, and we'll help:_ **[Report a problem…]** | Decided (item 4) |
| — under the button, when the file will hold the key | _It holds your Cloud Sync credentials, so keep it to yourself._ | Decided (2026-12-22, item 9) — shown under both emergency buttons; **its place under the new one button is Claude's reading** |
| The app reopened, asking for the file | title **Restore your data** · _Now restore the file you just saved, (file name):_ **[Restore it]** | The line and button decided (item 3); **the title "Restore your data" Proposed** (Claude, 2026-12-25); without a known name: _Now restore the file you just saved:_ — Proposed |
| Still can't start after restoring | _ReaderWrangler still can't start after restoring, so the problem is probably in your data. Tell us, and we'll help:_ **[Report a problem…]** | Decided (item 5) |
| The phone's screen when the app broke | the "Something went wrong" text with **[Reload the page]** and the report buttons — no Save, reset and restore… (the phone can't restore a file) | **Proposed** (Claude, 2026-12-25 — not asked; a question for Ron) |
| The reset page — first line | _Use this page if ReaderWrangler won't open. You can save your data to a file first, then reset to start over._ | Decided (item 6); "damaged data" retired |
| — its save | **[Save my data to a file first]** (the same lines as above) · without its scripts: the button greyed out, and _Saving a file isn't available on this page right now — reload it to try again._ | The button's name decided (TODO #018 Decided 2); the greyed line decided (item 7) |
| The Security page | _Whether an emergency restore just happened, as the time it was done — removed at the next normal start._ (its lead-in **After an emergency restore:** Proposed) | Decided (item 5) |

### Restore's question, its refusals and its receipt (7.37.0 — TODO #043 build step 4; the words live in `backupCheck.js` RESTORE_WORDS)

_Every sentence that names the key says **Cloud Sync credentials** (as Restore's refusal already does) and goes on the
Cloud Sync rename's list (Ron, 2026-12-22, decided item 5): the key-left-out lines below, and "your Cloud Sync
credentials" when that section is damaged._

| Where | Words | Status |
| --- | --- | --- |
| Refusal, a newer version's file | _This backup was made by a newer version of ReaderWrangler. Reload this page to get it, then restore the backup again._ | Decided (BACKUP-MARKERS.md §10.6) |
| Refusal, not a backup | _This file isn't a ReaderWrangler backup, so it can't be restored. Nothing was changed. Choose a backup made with File → Save Backup._ | Decided (2026-12-22, item 10) |
| Refusal, no books in the file or the browser | _This backup has your folders but no books. Import your books first, then restore it again._ | Approved draft (§4) |
| The question's table — columns | **Now · After restoring · Removed · Added · What happens** | Decided (2026-12-22, item 6) |
| — rows | Books · Books you've changed since this backup (tags, notes, rating) · Books that go back to a different folder · Folders · Book Lists · Books in Book Lists · Searches · Tags | Decided (item 6) |
| — What happens | _Replaced by the backup's_ · _Added from the backup_ · _Unchanged — not in this backup_ · _Unchanged — couldn't be read when this backup was saved_ · _Unchanged — this part of the file is damaged_ | Decided (item 6) |
| — the two count rows, and the Book List entries | _The backup's details replace yours for these N books_ · _N books return to the folder they were in then_ · _N entries point to books not yet in your library, so they aren't shown yet_ | Decided (item 6) |
| — the same, for one | _The backup's details replace yours for this book_ · _1 book returns to the folder it was in then_ · _1 entry points to a book not yet in your library, so it isn't shown yet_ | Decided (Ron, 2026-12-24, Q-067: "Accept all") |
| — a part neither has | **—** in What happens (e.g. no Searches here or in the backup) | Decided (Ron, 2026-12-24, Q-067: "Accept all") |
| — the two count rows appear only when N > 0 | (no words) | Decided (Ron, 2026-12-24, Q-067: "Accept all") |
| Under the table — what's undone | _Changes made since the backup to what's replaced — folder moves, Book List contents, tags, notes — are undone._ (naming only the parts replaced: folder moves = folders, Book List contents = Book Lists, tags and notes = the books) | Decided (item 6); "Book List contents" kept from today's sentence — decided by Ron, 2026-12-24 (Q-067) |
| — what restoring removes, by name | _Restoring removes these — they aren't in this backup:_ then _• 2 folders: “A”, “B”_ · _• 1 Book List: …_ · _• 1 Search: …_ | Decided (Ron, 2026-12-24, Q-067 — the plan's question 6 recommendation; item 6 asks for the names, not these words) |
| — the books restoring removes | _N books you have now aren't in this backup._ (_1 book you have now isn't in this backup._) **[Show them]** / **[Hide them]** | "Show them" decided (item 6); the sentence and "Hide them" decided (Q-067) |
| — the key | _It doesn't include Cloud Sync credentials — ReaderWrangler keeps using the ones in this browser._ / with none here: _It doesn't include Cloud Sync credentials. You can set up Cloud Sync afterwards._ | Approved draft (§4) with item 5's name; the second joined into one line — decided by Ron, 2026-12-24 (Q-067) |
| — today's line, kept | _Want to keep a copy of today's state? Save a backup first — then this restore is fully reversible._ (now shown whenever something is removed or undone) | Today's |
| The kind lines (above the table) | _It's a complete backup._ · _This is the Demo Library._ · **It's an incomplete backup.** _When it was saved, your folders, Book Lists and Searches couldn't be read, so they aren't in it. Restoring keeps the ones you have now — that can leave books and folders that don't match. If the library looks wrong afterwards, restore a complete backup, or reset the app._ · **Part of this backup can't be read:** _its Searches. Restoring keeps the ones you have now, and brings everything else._ · **This backup has no books.** _Restoring keeps the 3,295 books you have now and puts them in the backup's folders where they match; the others go to the Inbox._ | Approved drafts (§4). The incomplete and damaged lines name whichever parts the file marks (… _your tag list couldn't be read, so it isn't in it_) — decided by Ron, 2026-12-24 (Q-067); the no-books line without folders in the file ends _…the 3,295 books you have now._ — decided by Ron, 2026-12-24 (Q-067) |
| Receipt ("Backup Restored"), a part kept | _Restored, except your Searches — the backup's couldn't be read, so you have the ones from before._ | Approved draft (§4) |
| — the same, other reasons | _Restored, except your Book Lists and Searches — they aren't in this backup, so you have the ones from before._ · _Restored, except your Searches — that part of the file is damaged, so you have the ones from before._ | Decided (Ron, 2026-12-24, Q-067: "Accept all") |
| — a backup with no books | _Your 3,295 books are kept — the backup has none. They're in the backup's folders where they match; the others are in the Inbox._ — with Cloud Sync, in place of "N books restored and synced to the cloud": _Restored and synced to the cloud._ | Decided (Ron, 2026-12-24, Q-067: "Accept all") |
| What was skipped inside the backup (7.40.0, TODO #042) — above the table and in the receipt, one line per kind and reason | _Skipped 1 book that had no ID: “Title”._ · _Skipped 1 book that couldn't be read._ (no title to name) · _Skipped 1 book that had the same ID as another book: “Title”._ · _Skipped 1 Book List that couldn't be read: “Read Next”._ · _Skipped 1 tag that had no name: “favorites”._ (named by its tag) — the same for folders and Searches. Many: _Skipped 5 books that had no ID: “A”, “B”, “C” and 2 more._ and, past three in all, _Help → Diagnostics lists every one._ | Decided (Ron, 2026-12-30) |
| — nothing usable left (refused) | _This backup can't be restored: nothing in it could be used. Skipped 1 book that couldn't be read. … Nothing was changed._ / _Choose a backup made with File → Save Backup._ (BACKUP-14) | Decided (Ron, 2026-12-30) |
| — a folder, Book List or Search with no name | restored as **(unnamed)** — the question's own word for a nameless one in its "Removed" names | Decided (Ron, 2026-12-30) |
| Retired from the question | _Restoring takes your library and organization back **exactly** as they were then. Anything changed since — folder moves, Book List contents, tags, notes — will be undone._ · _Not in this backup — restoring removes:_ · _✓ No Book Lists or Searches will be removed — all that exist now are also in this backup._ (the table's Removed column says it) | Gone in 7.37.0 (item 6) |

### Restore from Cloud Sync (7.40.0 — TODO #044; the question's words live in `backupCheck.js` RESTORE_WORDS.cloud, the rest in `readerwrangler.js` CLOUD_RESTORE_WORDS)

_Every "Relay" here goes on the Cloud Sync rename's list (Ron, 2026-12-29, decided item 2: "Restore from Relay…" becomes
"Restore from Cloud Sync…" with the rename)._

| Where | Words | Status |
| --- | --- | --- |
| The File menu, beside Restore Backup… | **📡 Restore from Relay…** — on hover: _Brings back your books, folders, Book Lists, Searches and tags from your cloud library — no backup file needed_; greyed out without Cloud Sync: _Set up cloud sync first — File > Relay Setup_ (Import from Relay's own reason, now one word list for both) | Decided (Ron, 2026-12-30) |
| The question — its title and date line | **Restore your cloud library?** · **Your cloud library, as of today 4:12 PM** (_as of yesterday 9:05 AM_ · _as of Dec 27, 9:30 PM_ · _as of Jun 2, 2025, 8:00 AM_) | Decided (Ron, 2026-12-30) |
| — the table's What happens | _Replaced by your cloud library's_ · _Added from your cloud library_ · _Unchanged — not in your cloud library_ (and, never met while the cloud copy is always complete: _Unchanged — couldn't be read when your cloud library was saved_ · _Unchanged — this part of your cloud library is damaged_) | Decided (Ron, 2026-12-30) |
| — the rows and lines that differ | _Books you've changed since then (tags, notes, rating)_ · _Your cloud library's details replace yours for these N books_ / _…for this book_ · _Changes made since then to what's replaced — folder moves, Book List contents, tags, notes — are undone._ · _Restoring removes these — they aren't in your cloud library:_ · _N books you have now aren't in your cloud library._ — no "It's a complete backup." line (the date line says what it is) and **no Cloud Sync credentials line** | Decided (Ron, 2026-12-30) |
| The progress window | title **Restore from Relay** · _Reading your cloud library…_ then _Bringing your library back from your cloud library… This can take a little while for a large library._ | Decided (Ron, 2026-12-30) |
| The receipt | title **Library Restored** · _3,295 books restored from your cloud library._ (and the kept / skipped lines, as for a file: _Restored, except your Searches — they aren't in your cloud library, so you have the ones from before._) — never "synced to the cloud" (nothing is sent back) | Decided (Ron, 2026-12-30) |
| No copy in the cloud library | _Your cloud library doesn't have a copy of your library to restore yet. A backup file can bring it back._ **[Cancel] [Restore Backup…]** | Decided (Ron, 2026-12-30) |
| The cloud library can't be read | _Your cloud library couldn't be read, so nothing was changed. Check your internet connection and try again — or restore a backup file._ (SYNC-18) | Decided (Ron, 2026-12-30) |
| The hold after an empty start (an empty library, a key, a copy in the cloud library) | title **Bring your library back?** · _Your cloud library has your library from Dec 27 — 3,295 books, 41 folders. Bring it back?_ (_from today_ · _from yesterday_ · _from Jun 2, 2025_; no folders: _— 23 books. Bring it back?_) · smaller: _Until you choose, changes stay in this browser and aren't sent to your cloud library._ · **[Start fresh] [Restore backup file…] [Restore from Relay]** (becomes "Restore from Cloud Sync" with the rename — on its list) (closing it keeps the hold) | Decided (Ron, 2026-12-30) |
| The key comes back first — the empty screen, with no key here | _Used ReaderWrangler before? If you have its bookmarklet, click it now — it can bring back your Cloud Sync Key._ · _A backup file made since your key was created brings it back too:_ **[Load credentials from backup file…]** (a link-style button; on hover: _Takes only the Cloud Sync Key from the file — your library isn't changed_) | Decided (Ron, 2026-12-30) |
| — the bookmarklet's key, handed over on our page | title **Cloud Sync Key found** · _Found your Cloud Sync Key in your bookmarklet (support code …888888). Restore your books, folders, tags and notes from your cloud library — last saved 2 days ago?_ (no time known: _…from your cloud library?_) **[Not now] [Just the key] [Restore]** · no copy in the cloud library: _Found your Cloud Sync Key in your bookmarklet (support code …888888). Your cloud library has no copy of your library yet. Use this key?_ **[Not now] [Use this key]** | Decided (Ron, 2026-12-30) |
| — the bookmarklet's menu, a bookmarklet of another copy on ours | _This bookmarklet belongs to another copy of ReaderWrangler (LOCAL), so it doesn't give its Cloud Sync Key to this one._ (only contributors meet it: a DEV or LOCAL bookmarklet) | Decided (Ron, 2026-12-30) |
| The cloud light (the tower in the bottom bar) — on hover | green: _Every change has reached your cloud library_ · amber, pulsing: _Changes are waiting to be sent to your cloud library — they go a minute after your last change, or when you leave this tab_ · amber, still: _Changes are kept in this browser, not sent, until you choose: bring your cloud library back, or start fresh_ · red: _Sending to your cloud library didn't work — it's tried again at your next change, or when you leave this tab_ / _These Cloud Sync credentials no longer work — open Relay Setup to make new ones_ · grey: _Cloud Sync credentials loaded, not checked yet — they are checked the first time a change is sent_ | Decided (Ron, 2026-12-30) · _All changes synced to mobile_ retired (false: test_retired_claims.py) |
| — clicked | title **Your cloud library** · the hover words · _Your cloud library, as of today 4:12 PM._ (its copy's own time) or _It doesn't have a copy of your library yet._ · **[Relay Setup…] [Restore from Relay…]** | Decided (Ron, 2026-12-30) |
| The Security page, its stored notes | **After an empty start:** _Whether ReaderWrangler is waiting for your choice — bring your library back from your cloud library, restore a backup file, or start fresh — and since when; nothing is sent to your cloud library until you choose. Removed when you choose._ | Decided (Ron, 2026-12-30) |
| The paused-saving strip and the "Your folders couldn't be loaded" window, with Cloud Sync set up | a **[Restore from Relay…]** button before **[Restore Backup…]** — on hover: _Your cloud library brings your folders back, and saving starts again_ | Decided (Ron, 2026-12-30) |

## In the app

| Term | Meaning | Status |
| --- | --- | --- |
| **saved in this browser** | The plain phrase for what ReaderWrangler keeps in the browser's own storage — never "browser DB", "IndexedDB" or "localStorage" (words users never see). | Decided (Ron, 2026-12-27) |
| **All Books** | A **view** of every book, not a folder ("shortcut" / "Linked Copies" retired). | Decided (User Guide review, 2026-10-23) |
| **Folders · Book Lists · Searches** | Where you organize: folders hold books; Book Lists are hand-picked lists; Searches are saved filters. | Decided (6.12) |
| **Inbox · Trash** | Landmarks: new books arrive in the Inbox; deleted books wait in the Trash. | Decided |
| **Demo Library** | The ready-made library of 100+ books anyone can download and open with File → Restore Backup… to look around before setting up. **Not "sample library"** — "Sample" is Amazon's word for a Kindle sample, and the app shows it as an ownership type. | Decided (Ron, 2026-11-30, outside review 4) |
| **No sign-up** | What we promise: no account **with us** — no email, no password, no registration. Not "no account": people do need their Amazon account. | Decided (Ron, 2026-11-30: "perfect") |
| **computer** | Where you set up and organize: a **full browser** — a mouse or trackpad, a bookmarks bar for the bookmarklet (Chrome or Edge), and room for ReaderWrangler's full view — as against a phone's browser (TODO "One function decides the phone view or the full view…"). A **phone** is for browsing your library. The real line is big screen vs. small screen, but people don't say that — so say "computer", and let the sentence carry the why ("set up and organized on a computer… on your phone, to browse"). **Not "PC"** (reads as Windows-only — Mac owners think it isn't for them) and **not "desktop"** (reads as a tower, not a laptop) — both in "Words users never see". | Decided (Ron, 2026-12-01, outside review 4 item 3) |
| **Send this link to my computer** | The button on a phone that hands the site's address to the phone's share menu (or its email), so the setup can be picked up at a computer — on the home page, the phone's first screen and the Demo Library's strip. The words come from one place (`sendToComputer.js`). Not "Send this page to my computer" or "Send this to my computer". | Decided (Ron, 2026-12-10, Q-063) |
| **full view · compact view** | The two ways ReaderWrangler shows your library: the **full view** (both panels — where you organize) and the **compact view** (for a small touch screen — a phone). A small touch screen starts compact, everything else full; your own choice wins and sticks: **View → Switch to the compact view** in the full view, **⋮ → Switch to the full view** in the compact one. Not "desktop" / "mobile" / "Desktop Mode" / "phone view". (v8 may make the compact view a set of switches on the full view — TODO "One app, two layouts…") | Decided (Ron, 2026-12-01) |
| **beta** | Until launch, the landing page says, right under its title: _"ReaderWrangler is in beta: free to use, still being polished before its launch."_ It comes off at launch (TODO "Say 'beta' on the landing page until launch"). | Decided (Ron, 2026-12-22: "wording is fine") |
| **DEV · LOCAL · DEV LOCAL** (which copy this is) | The marks that tell a test copy from readerwrangler.com — seen by contributors and self-hosters, never on readerwrangler.com. **DEV** is the dev site; **LOCAL** a copy running on your own computer; **DEV LOCAL** a contributor's local copy (LOCAL with the dev site's orange). They show as the tab title's prefix ("DEV · ReaderWrangler", "LOCAL · ReaderWrangler", "DEV LOCAL · ReaderWrangler"), the band on the icon (DEV orange, LOCAL yellow), the computer header's mark and the phone header's chip (DEV, LOCAL, or DEV LOCAL — **DEV LOCAL · CONTRIBUTOR** when the contributor flag is set there; Ron, 2026-12-31: was LOCAL · CONTRIBUTOR). A local copy is DEV LOCAL when it runs the dev code (its folder has the readerwranglerdev repo as a remote), not because of the flag. The two dev looks also draw a thin orange line under the header. The words and colours live in one table, `environment.js`. | Decided (Ron, 2026-12-29 — the logo task's decided items 5–6) |
| **RW DEV · RW LOCAL · RW DEV LOCAL** | The name under the home-screen icon of an installed dev-site copy, local copy or contributor's local copy. Production's stays **ReaderWrangler**. | Decided (Ron, 2026-12-29 — the logo task's decided item 6) |
| — the DEV LOCAL mark, on hover (a local copy of the dev code) | _This is a local copy of the dev code, not readerwrangler.com. It keeps its cloud library on the dev cloud server, apart from real people's libraries._ — and when the contributor flag is set in that browser, after it: _The contributor mode flag is set in this browser: the usage counts sent from here start with "contributor-", and the developer aids are on (the view chip, the error banner, the save check, the test switches). To turn the flag off, open the app once with ?contributor=false._ (its last sentence was "To clear the flag, open the app once with ?contributor=off." — true/false is what we teach) | Decided (Ron, 2026-12-31; last sentence Ron, 2027-01-01) |
| — the DEV mark, on hover (the dev site) | _This is the dev site — test builds, not readerwrangler.com. It keeps its cloud library on the dev cloud server, apart from real people's libraries._ | Decided (Ron, 2026-12-31) |
| — the LOCAL mark, on hover (a local copy of the production code — a private user's) | _This is a local copy, not readerwrangler.com. It keeps its cloud library on the production cloud server, where real people's libraries live._ (was "It uses the normal (production) relay.") | Decided (Ron, 2026-12-31) |
| The contributor mode flag, asked about once (a local copy of the dev code, and the bookmarklet's menu from a LOCAL or DEV bookmarklet, when this browser has no answer) | _This copy runs development code. Set the contributor mode flag in this browser?_ **[Not me] [Set flag]** — [Set flag]'s tip: _The flag puts "contributor-" in front of the usage counts this browser sends, so we can tell a contributor's use from real users'._ "Set … flag", not "Turn on": it sets a flag; it doesn't switch on debug output (Ron). [Not me] is remembered in that browser. (Only contributors and testers of the dev code meet it.) | Decided (Ron, 2026-12-31) |
| — its two lines in Diagnostics | _Contributor mode flag set in this browser (from the question on screen)_ · _Contributor mode flag: "Not me" — this browser won't be asked again_ | Decided (Ron, 2027-01-01) |
| The query parameters typed into the address (`?contributor=`, `?remove_affiliate_tag=`, the test ones) — the `?name=value` part of a page's address | Taught as **true / false** (`?contributor=true`); **on/off, yes/no and set/reset** work too, in any case — one rule for anything a person or contributor sets by hand (`copy-rules.js` `switchValue`). Only contributors and the owner meet them. | Decided (Ron, 2027-01-01: "we should do this as a rule") |
| Data Status, a copy running the dev code | _Copies running the dev code (the dev site, and a local copy of the dev code) keep their cloud library in the dev cloud server's own storage, separate from the production server where real people's libraries live, so testing never mixes with them._ | Decided (Ron, 2026-12-31) |
| serve.py's window, at start-up (which code set the folder runs) | `Code set: dev - this folder has a git remote for the readerwranglerdev repo` · `Code set: prod - no git remote for the readerwranglerdev repo here (production code)` (a plain hyphen: a Windows console garbles "—") | Decided (Ron, 2026-12-31) |
| The home page's sharing title (`og:title`, `twitter:title` — the same as its browser-tab title) | _ReaderWrangler - Organize Your Amazon Kindle Library_ (52 characters; previews cut past ~60) | Decided (Ron, 2026-12-29 — "Option C") |
| The home page's description (`description` for search results, `og:description`, `twitter:description` for previews) | _Free and private: see your whole Kindle library — covers, ratings and reviews — and sort it into folders your way._ (114 characters; previews show ~125, Google ~155) | Decided (Ron, 2026-12-29) — replaces the 197-character one that ended "100% private - works in your browser." |
| The social picture's description (`og:image:alt`, `twitter:image:alt` — read aloud by screen readers) | _ReaderWrangler's logo: a lasso around a row of books, with the words Your books, your order._ | Decided (Ron, 2026-12-29) |
| **Tags** | Your own labels in ReaderWrangler. | Decided |
| **Amazon tags** | Amazon's genre tags for a book ("Magical Realism", "Spine-Chilling Horror") — always prefixed "Amazon" so they're never confused with your tags. | Decided 2026-11-03 |
| **Collections** | Your Kindle collections, brought in from Amazon (edited on your Kindle / Amazon, not in the app). | Decided |
| **Data Status** | The File-menu indicator of how fresh your library data is — not a sync status. | Decided |
| **Toast** | The small floating message near the status bar (not a window). | Decided (CLAUDE.md) |
| **View on Amazon** | Opens the book's Amazon page. | The app's label (checked 2026-11-02) |
| **Read in Kindle** | Opens the book to read (Kindle app on Android; Cloud Reader elsewhere). | Decided 2026-11-02 (not built) |
| **bookmarklet** | The button you drag to your bookmarks bar that fetches from Amazon's pages. Kept — no plainer word. | Decided |
| **update your library from Amazon** | Running the bookmarklet on Amazon's page to bring your books in — the act, in messages ("…the next time you update your library from Amazon"). Replaces "run the fetcher": the TOOL is **the bookmarklet**, the ACT is this — "fetcher" is retired (Ron, 2026-11-12, review queue Q-033/Q-034). First used in 7.28.1's owned-book boxes; the rest of the app, the help pages and the User Guide still say "the fetcher" until the Cloud Sync rename's sweep, which the anti-glossary then enforces. | Decided 2026-11-12 (Ron) |
| **A new version of ReaderWrangler is out · What's new · Reload · Later** | The notice in a tab opened before a release: the sentence; What's new shows the CHANGELOG entries since the tab's version; Reload loads the new version; Later hides it for a day. **Never "update"** for this — it already means books waiting (Data Status's "Update available") and a fetch ("update your library from Amazon"). Not on screen yet — TODO "An open tab learns that a new version…". | Decided (Ron, 2026-12-05 — deferred to Claude's UX proposal) |
| **How It Works** | The site page with the three steps (Import · Organize · Browse anywhere) and the Demo Library — its address stays `tutorials.html` — and the bookmarklet menu's button to it. **Not "Tutorials" or "Watch Tutorials"**: no teaching videos exist or are planned; the User Guide takes that place in Help later. | Decided (Ron, 2026-12-06, outside review 4 question 10) |
| **Planned** | The heading for what's next, on the Features page and in the README — replaces "Coming Soon", with one line under it: "Plans can change; nothing here has a date." The same rule for "planned" in the User Guide: say **what**, never **when** (no "soon", no dates). | Proposed 2026-12-08 (Claude; Ron agreed the rule — "Plans are always subject to change" — the words are his to decide; TODO Backlog "'Coming Soon' becomes 'Planned'…") |
| **incomplete** (a backup) | A backup with some sections missing — it says which. Not "partial" on screen (Ron uses both in talk; one word on screen). | Decided (Ron, 2026-12-10) |
| **shareable** (a backup) | A backup with no Cloud Sync Key inside — safe to send. | Decided (Ron, 2026-12-10) |
| **Save a shareable copy for us** | The button that saves a shareable copy for support (Ron: "so it is obvious without the tool tip what is special about a copy for us"). | Decided (Ron, 2026-12-10) |
| **Save your database for us (anonymized)** | The button that saves everything this browser holds, raw, for us to look at — the Cloud Sync Key searched out; titles, authors, notes and folder, Book List, Search and tag names replaced. File: `readerwrangler-database-<date> <time> (anonymized).json` (`(full)` when support asks for the privacy box off). Not "dump" (accurate but misleading without its key quality) and not "support file" (vague — hides that it could hold private data). Building it: TODO "A support file for us…" (after launch). | Decided (Ron, 2026-12-10, BACKUP-MARKERS.md §10.11) |

## Our working names — for docs, code and our talk (internal)

_Muddled names lead to muddled thinking (Ron, 2026-11-22, during outside review 3). Mostly not shown to people — they
see "your cloud library". Named by **what the thing holds or is**, not who writes it or what device shows it, so the names
stay true if the writers change (the phone may edit one day)._

| Term | Meaning | Replaces (retired when the rename migrates — TODO "Our working names in the code and docs…") | Status |
| --- | --- | --- | --- |
| **Fetched Copy** | The copy of your **books** in your cloud library, as fetched from Amazon — fed by the bookmarklet's uploads, read by Import. Holds no organization. **After a Restore Backup, it starts from the backup's books, your edits included** (Ron, 2026-11-23). | "the canonical", "canonical library", "generations" (of the library), "the cloud's library copy" | Decided 2026-11-22 (Ron) |
| **Complete Copy** | The copy of **everything** in your cloud library — books, organization and your own fields — written by the app, read by the compact view (and, once "Keep your tabs and browsers in step" is built, by any browser that's behind). | "device-state", "dstate", "the phone's copy", "the mobile payload" | Decided 2026-11-22 (Ron) |
| **version** | One saved state of a copy. Each copy keeps its newest versions (today two; one between saves once the pointer keeper is built — MULTI-INSTANCE.md §4). The three levels never share a word: **cloud library** → its two **copies** → their **versions**. | "generation" (the code's word), "copy" when it meant a saved state | Decided 2026-11-23 (Ron) |
| **compact view** | ReaderWrangler on a small screen (a window under 768 pixels wide — a phone, or a narrow computer window): `mobile.js`. | "the phone page", "mobile app", "mobile viewer", "the phone" (when it means the view, not the device) | Decided 2026-11-22 (Ron) |
| **full view** | ReaderWrangler on a wider screen — everything: `readerwrangler.js`. | "the desktop app", "desktop" (when it means the view) | Decided 2026-11-22 (Ron) |

## Words users never see

**Claims we've found false** — whole sentences, not words ("no cloud storage", "open source", "temporary copy"…) —
are listed in `test/test_retired_claims.py`, which refuses them in everything we ship; a false claim goes there the
moment it's found (CLAUDE.md, 2026-11-30).

Relay · Credentials · Channel ID · Passphrase (until the rename ships, they're still on screen) · **"re-pair"** — say "pair … again" (Ron, 2026-12-25: Chrome's model read "re-pair your phone" as "Repair"; "repair" is fine when it means fix) · **the salesman's tics** (the voice section above; Ron, 2026-12-06): "magic" · "Finally!" · "It's Free!" · "That's it." · "the heavy lifting" · "the only tool" · any exclamation mark (the loading screen's lines excepted) · "Sync now" ·
"Import/Export" for backups · IndexedDB · JSON · localStorage · tombstone · mailbox · storage bucket · "your cloud copy"
(now "your cloud library", 2026-11-23) · **PC** and **desktop** for the machine — say "computer" (Ron, 2026-12-01; on
2026-12-01 "desktop" was on screen 47 times — USER-GUIDE, the phone view, the app page, README — and "PC" once, in
SECURITY.md: both start as Retiring words in the anti-glossary) · **the first fetch's words** (outside review 4 item 6;
Ron, 2026-12-02: into the anti-glossary, not fixed one by one): "relay data expired", "orphans", "Enriching Data",
"Validating APIs", "unified file", "Check console for details", "Production", "baked in" — engineering words a
newcomer meets during their first fetch; Retiring until the anti-glossary's sweep replaces them.
