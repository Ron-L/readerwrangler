# Plan #145: A book added back here is removed again at the next Import (the cloud's deletion records never expire)

> **Not in sprint 16** (Ron, 2026-12-25: the sprint filled at about 12 days). Planned against main at 7.37.0 — **re-check
> against the code before its check-in**; sprint 16's changes may move it.


_Planned read-only on 2026-12-24 against `main` (7.37.0). Read: TODO #145 (id 20261222-1140), `storage.js`
saveBooksToIndexedDB (the kept / deleted step, 153-172), `readerwrangler.js` loadLibrary 7335-7371 (where the deletions
are read), permanentlyDeleteBooks 3584-3653 (the deletion letter), sendRestoreToRelay 6394-6429, `relay-client.js`
composeCanonical 1051-1150 (how the cloud keeps deletion records), TOMBSTONE-DELETE.md, `test/ui/test_import_from_relay.py`
(IMPORT-020…025), `test/ui/test_restore_cloud.py`, `test/ui/rw.py` (upload_fetch, import_from_relay, restore)._

## The task's own list, ticked

**How it works now** (as the agent reported it, 2026-12-08)
1. Deletion records stay in the cloud library for good: a book added back here after an old deletion (e.g. a Restore
   whose push to the cloud failed) is removed again at the next Import → **confirmed by reading the code** (below);
   **to be shown by a test** — build step 1.

**First step:** a failing test that shows the loss; if no test can make it happen, say so and close the task →
**covered: step 1 (and step 2, a second road to the same loss).** I expect it to fail today — the code path is plain —
but the test is the proof; if it passes, the task closes (with the test kept as a guard).

## What happens today (verified in the code)

1. A permanent delete sends a deletion record `{ asin, deletedAt }` to the cloud library (readerwrangler.js 3635-3651).
2. The cloud library's Fetched Copy keeps every deletion record for good (relay-client.js composeCanonical 1104-1111,
   1145-1148). Only a newer fetch of that book (1086-1088) or a Restore's reset (1123-1126) clears it.
3. Every Import hands **all** the records to the save (loadLibrary 7340), and the save removes every book here that the
   incoming copy lacks and a record names (storage.js 156-158) — **with no look at when**: not when the record was made,
   not when the book came back here.
4. So any way a book comes back here *without* the cloud hearing of it loses the book (and its places in folders and Book
   Lists — loadLibrary 7356-7371 takes it out of them) at the next Import. Two roads:
   - **A Restore whose push to the cloud failed** (sendRestoreToRelay's catch, 6426-6428). Its log line even says
     _"the next Import finishes it"_ — nothing does; the next Import removes the book instead.
   - **A Restore made while this browser had no Cloud Sync key** (a backup saved without the credentials), and the key
     entered afterwards: the Restore never sent a reset, so the old records still stand.

## 1. Build list (failing test first in each step; which steps a person sees)

1. **The failing test** — IMPORT-026, in `test/ui/test_import_from_relay.py`'s second block, right after IMPORT-023
   (which leaves a deletion record for "A Book With a Note", TST0000019, absorbed into the cloud library):
   - the library: the fixture (23 books), Cloud Sync on the local relay; IMPORT-023 has just deleted TST0000019 and
     TST0000016 from "another computer" and imported.
   - make the Restore's push fail: wrap `window.RWRelay.writeRun` so a `'reset'` throws (the RECORD_JS pattern from
     test_restore_cloud.py), then restore the fixture → "Backup Restored"; wait for SYNC-07 ("relay push failed").
   - check the setup: TST0000019 is in the book store and in "Old Favorites" (`f-old`), with its note and rating.
   - put `writeRun` back; `upload_fetch` one new book (so there's something to import); Import.
   - **check: TST0000019 is still in the book store, still in Old Favorites, still has its note and rating; TST0000016
     (the wishlist one, also restored) likewise.** Today: both removed. _(The person sees: their restored book stays.)_
2. **The second road** — IMPORT-027: clear this browser's key (the app's own key-removal path — find the call Relay
   Setup uses), restore the fixture (no key in the file: `relay` removed), enter the key back through the same path the
   Relay Setup box uses, Import → the restored books named by the old records are still here. Fails today the same way.
   (If clearing and re-entering the key can't be driven in the test harness within the time limit, keep step 1 only and
   say so.)
3. **The fix — each browser remembers how far it has dealt with deletion records** (one saved value, this browser
   only): 
   - An Import applies only the records newer than it; after the Import's save succeeds, the value moves up to the newest
     record it saw.
   - A Restore moves it up to now: everything deleted before the Restore is settled by the Restore (exactly what the
     cloud's own reset does, 1123-1126 — the rule is the same whether the push worked or not).
   - Where: one small helper beside the Import's `deletedAsins` (loadLibrary 7340) — filter, then advance; set at the
     end of a successful Restore (performRestore). Function tests first if the filter is pulled out as a pure function
     (`test/` Node tier). IMPORT-023 must still pass (its record is newer than the fixture's Restore).
4. **Reset App forgets it**, with the library (clearThisLibrary's list, 7049-7055, and the reset page / emergency reset /
   the phone's PHONE_LIBRARY_KEYS if they carry their own lists — grep at build: every list of the library's saved
   values). A test that Reset leaves no such value (the existing reset tests' "nothing left" check, if one lists keys).
5. **The false sentence**: SYNC-07's _"the next Import finishes it"_ goes into `test/test_retired_claims.py` at once
   (CLAUDE.md rule), and the line becomes the truth: _Restore worked here, but sending it to your cloud library failed — your
   books here are kept; the cloud library has the books from before: {error}_ (a log line; its exact words are Claude's, it
   isn't on screen unless a person copies the log).
6. **The Security page and SECURITY.md** get one line for the new saved value (what this browser keeps: the date of the
   newest deletion it has dealt with — no titles, no ASINs). Release-time comb, but written in this task.
7. **Backlog line** (not built): the cloud's deletion records still pile up for good — a size question, not a loss once
   step 3 is in.

## 2. Technical choices (one line why)

- **Fix it in this browser, not in the cloud** — the loss is this browser applying an old record; no change to the cloud
  library's data, to composeCanonical (shared with the bookmarklets), or to the relay worker. No format change, no deploy.
- **A "dealt with up to" date, not a list of records** — one value; every way it can be wrong keeps a book rather than
  removing one (a late-arriving older record is skipped → the book stays here, and the Import says "Kept 1 book that
  isn't in your cloud library", as #017 already does).
- **A Restore settles older deletions** — it's already the cloud's rule for a reset; this makes the browser agree with it
  when the push failed or never happened.
- **Not expiring the records** (the task title's diagnosis) — expiry would still lose the book inside the window, changes
  the cloud's data (a hard-stop design question), and alters every bookmarklet's merge.
- **Not "retry the failed push at the next Import"** — a stale reset sent later could wipe books fetched in between, and it
  doesn't cover the second road.

## 3. Words a person sees

None new on screen. The Import's existing _Kept N books that aren't in your cloud library._ (decided, 7.35.0) now also
counts a restored book the cloud deleted — true as worded. The Security page line (step 6) is a page sentence: draft
_ReaderWrangler also remembers the date of the newest deletion from another computer it has applied, so it never applies
one twice._ — for Ron's word at release.

## 4. Questions for Ron

1. **After a Restore, which wins: the Restore, or a deletion made earlier on another computer?** Example: you permanently
   delete "Dune" on your laptop on Monday. On Wednesday, on your desktop, you restore a backup from last month that has
   "Dune", and the restore can't reach your cloud library (offline). Today the next Import on the desktop removes "Dune"
   again — with its folders, tags and note. When the Restore *does* reach the cloud, the Restore already wins (the
   cloud forgets older deletions at a Restore). **Recommend: the Restore wins either way — "Dune" stays, and the Import
   says it kept 1 book your cloud library doesn't have.**
2. **Leave the cloud's deletion records as they are (kept for good)?** With the fix above they can't remove a book that
   came back, so the only cost is a little space per deleted book. Making them expire changes your cloud library's data
   (a design you'd see first) and every bookmarklet. **Recommend: leave them; file "deletion records pile up" in the
   Backlog.**

## 5. Risks

1. **Clocks**: a deletion's date comes from the deleting computer's clock, a Restore's from this one's. If the deleting
   computer's clock runs ahead and the Restore happens within that gap after the deletion, the record still applies (the
   old behaviour, in a window of seconds to minutes). Everything else errs toward keeping the book.
2. **A deletion made on another computer *after* this browser's Restore** but stamped earlier (its clock behind) is
   skipped here — the book stays, said by the "Kept" line; the person can delete it again. Safe direction.
3. **Cloud data**: none touched. The relay's format and the relay worker are unchanged — no hard stop.
4. **IMPORT-023 and IMPORT-025** depend on the current order of tests in that file; the new tests go after them and
   leave the library as IMPORT-024 (the console check) expects — the expected SYNC-07 warning is declared (`app.expect`).
5. The second road's test needs the key removed and re-entered in the harness — unverified; step 2 says what to do if it
   can't be.

## 6. Size

**M** (as the TODO says): the fix is ~20 lines, but two relay screen tests, the reset lists comb, the retired claim and
the Security page line. S if step 2's test proves impractical.

## Noticed, not in scope

1. SYNC-07's false claim (step 5) is in scope here because it's the same road; noted in case #145 is not picked: it must
   go into test_retired_claims.py anyway (CLAUDE.md: the moment it's found).
