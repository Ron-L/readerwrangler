# Plan #020: A save that fails part-way is undone, not kept (a failed Restore leaves no fragment)

> **Not in sprint 16** (Ron, 2026-12-25: the sprint filled at about 12 days). Planned against main at 7.37.0 — **re-check
> against the code before its check-in**; sprint 16's changes may move it.


_Planned read-only on 2026-12-24 against `main` (7.37.0). Read: TODO #020 (id 20261125-1433) and #042 (20261108-1800a,
"Restore checks every book…"), `storage.js` (all), `readerwrangler.js` performRestore (6436-6557), loadLibrary
(7171-7650), the relay key's save (1989-2010), the status save (5630), `test/ui/test_storage.py` (STORE-001…004),
`test/ui/test_restore.py`, `mobile.js` 2657 (the phone's call of the same save)._

## The task's own list, ticked

**Decided** (Ron + Claude, 2026-11-22)
1. In the one save (`storage.js` ~264-270 — now 282-298), cancel the whole write on any error while adding books →
   **covered: build steps 1-3.**
2. Then "Restore checks every book, folder and list inside a backup…" (#042, already planned) refuses the bad record up
   front → **not this task** (it's #042's job; noted so nobody thinks #020 does it). After #020 the bad record can no
   longer cost the library; after #042 it can't even stop the Restore.
3. Before launch. Test first: a save with one bad record leaves the book store exactly as before → **covered: step 1 is
   that test, written first.**

## What happens today (verified in the code — the outside reviewer's finding holds, and it's worse)

The save (storage.js 282-298) does `store.clear()` then `store.add(book)` for each book in one transaction, inside a
`new Promise(...)`. Two kinds of failure behave differently:

1. **A failure the browser reports later** (two books with the same id): the browser cancels the whole transaction by
   itself, `txn.onerror` rejects, the library is untouched. Fine today.
2. **A failure the browser reports at once** — `add` *throws* — for a book with no id ("Evaluating the object store's
   key path did not yield a value"), or a book holding something that can't be stored. The throw escapes the Promise's
   function, so the promise rejects — **but nothing cancels the transaction.** It finishes on its own and keeps what was
   queued: the clear and every book added before the bad one. If the bad book sorts first, the library is **emptied**.
   The Restore then shows "Restore Error"; at the next start the integrity check drops every folder entry for the books
   now gone, and saves that — their places in folders are lost for good.
3. **A failure when the transaction commits** (the browser's storage full): the browser sends only an "abort" event.
   The save listens for `oncomplete` and `onerror`, not `onabort`, so **the promise never settles, the write lock is
   never released, and every later save in that tab waits forever** — silently. (Found reading the code; to be shown by
   a test, step 3.)

A failed Restore also leaves other fragments, all written before the books' save:
- the backup's Cloud Sync credentials are already adopted (`relayOp('setKeys')`, 6499-6500, saved at once);
- the library's and collections' dates and the collections map are already set (loadLibrary 7238-7267, saved by the
  status save at 5630).

## 1. Build list (failing test first in each step; which steps a person sees)

1. **The decided test first** — STORE-005 (`test/ui/test_storage.py`): with the fixture's 23 books stored, call the
   page's own `saveBooksToIndexedDB` with the 23 plus one book with no id placed in the middle. Expect: the save rejects,
   and the book store holds exactly what it held (the same 23 records, byte for byte, by `loadBooksFromIndexedDB`).
   Second case: the bad book first — the store is not emptied. Fails today (a fragment / an empty store). _Not seen._
2. **The fix in the one save**: the adds inside a `try`; on a throw, `txn.abort()` and reject with that error — the clear
   and the adds so far are undone by the browser. One settle (a flag) so the abort's own events don't log twice; the
   STORE-06/07 lines stay. The phone's call (mobile.js 2657) and all ~50 everyday saves get it with no change. _Not seen
   (nothing is lost any more)._
3. **The storage-full case** — STORE-006 first: make the commit fail for real (Chrome's DevTools call
   `Storage.overrideQuotaForOrigin` through Playwright's CDP session, a tiny quota, then a save of the fixture). Expect:
   the save rejects within the driver's limit (not a hang), the store is as before, STORE-07 is logged, and once the quota
   is put back the next save works (the lock was released). Then add `txn.onabort` → reject with `txn.error`. If the CDP
   call can't produce the abort in the hidden Chrome, fall back to a stub that fires only `abort` — and say so in the
   test's comment. _Not seen._
4. **A failed Restore leaves no fragment** — BACKUP-018 first (`test/ui/test_restore.py`): restore a copy of the fixture
   with one book lacking its ASIN (and a different Cloud Sync key in it) over the fixture. Expect: "Restore Error"; the
   books, folders, Book Lists, the library's date and the Cloud Sync key are exactly as before — also after a reload (no
   folder entry dropped at the start). Fix: performRestore captures the key and the two status records before it starts
   and puts them back in its `catch`, beside today's `markLibrary(kindBefore)` (the same pattern); loadLibrary moves its
   status/collections writes after the book save, or the catch restores them — whichever the code reads cleaner. _Seen:
   the error box now tells the truth._
5. **A failure after the books are saved** (the organization part of loadLibrary, 7412-7643): first find, with a test,
   whether one is reachable at all (e.g. a Book List entry that is `null` — `{ ...bl }` survives it, but `bl.bookIds`
   throws — though the Restore question's own preview may refuse the file before). If one is reachable: the catch writes
   back the books read before (`booksHereBefore`, already in hand). If none is: say so in the test file and leave it to
   #042. Time-limited: one look; past it, it's #042's.
6. **The words** (question 1 and 2): the Restore Error says nothing was changed, without the browser's technical text;
   during a Restore the book save's own critical box is not shown on top of it (one box). Tests: BACKUP-018 checks the
   words; STORE-002 still checks STORE-07 outside a Restore. GLOSSARY.md first. _Seen._

## 2. Technical choices (one line why)

- **`txn.abort()` on a throw** — the browser's own rollback; nothing to copy or undo by hand.
- **`onabort` as well as `onerror`** — the storage-full failure sends only abort; without it the tab's saves hang.
- **Settle once** — abort fires error events on pending adds and then abort; one rejection, one log line.
- **Capture-and-put-back for the key and dates** — the pattern performRestore already uses for the demo mark; moving the
  key adoption later would tangle with the cloud pushes that need it.
- **Real quota failure via CDP, a stub only as fallback** — a test that fails the way the browser really fails (Law: the
  live path).
- **No change to #042's job** — skipping or refusing the bad record is a decision of its own, already filed.

## 3. Words a person sees (drafts for Ron; into GLOSSARY.md first)

- The Restore Error after a failed save (today: _Failed to load backup file: Failed to execute 'add' on
  'IDBObjectStore': …_): **Restore Error** — _This backup couldn't be restored — this browser couldn't save its books.
  Nothing was changed: your library is as it was._ (When the browser says its storage is full, the same plus: _This
  browser's storage may be full._ — the words STORE-02 already uses: "browser storage may be full".)
- No new words for everyday saves: STORE-07's _Your books could not be saved in this browser._ stays, and is now
  true without a hidden loss behind it.

## 4. Questions for Ron

1. **One box or two when a Restore fails to save the books?** Today a failed Restore shows two boxes: the red one that
   says "Your books could not be saved in this browser" and then "Restore Error". After this fix nothing is lost, so one
   box can say it all. **Recommend: one box — the Restore Error, saying nothing was changed; the red one stays for
   everyday saves outside a Restore.**
2. **The Restore Error's words.** Draft: _This backup couldn't be restored — this browser couldn't save its books.
   Nothing was changed: your library is as it was._ — with _This browser's storage may be full._ added when that's the
   cause. Today the box shows the browser's own technical message. **Recommend: the draft.**
3. **How far does "a failed Restore leaves no fragment" go?** The decided step is the book save. Reading the code, a failed
   Restore also keeps the backup's Cloud Sync credentials (they're taken before the books are saved) and the backup's
   "library loaded" date. Both are small to put back with the same pattern already used for the Demo Library mark.
   **Recommend: include both in this task** (quicker to fix and test than to file).

## 5. Risks

1. **The everyday saves (~50 calls, most not awaited):** after the fix a failed one leaves the store as it was while the
   screen shows the change until a reload — the same as today minus the fragment; STORE-07 says so. Not made worse.
2. **The phone page** uses the same save (mobile.js 2657); its tests (test_phone*.py) run at the merge.
3. **The CDP quota call** is Chrome-only and its effect on the hidden Chrome is unverified (step 3 has the fallback).
4. **No cloud data touched**: nothing in this task changes what's sent to the cloud library or its format. No relay
   worker change.
5. **Settle-once bug risk**: a double rejection or a missing one would show as a hang in STORE-001/STORE-006.

## 6. Size

**M** (as the TODO says): the core fix is ~15 lines, but three screen tests (one with a real quota failure), the
fragment put-back in performRestore, and the words.

## Noticed, not in scope

1. Most everyday saves call `saveBooksToIndexedDB(updated)` without `await` or `.catch` (e.g. readerwrangler.js 1618,
   2610, 3468…): a failure is an unhandled rejection in the console besides STORE-07. Harmless after this fix; Backlog.
