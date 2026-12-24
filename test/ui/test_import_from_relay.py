# Screen test: File → Import from Relay brings a fetch's new books in — filed in the Inbox, with no false "repair".
# tags: import, sync, relay, integrity, tier 2
# covers: readerwrangler.js, relay-client.js, integrity.js, relay/relay-worker.js, storage.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python). Starts its own LOCAL relay
# (App(relay=True) — tools/local_relay.py) with a throwaway test channel — never the dev or production relay.
#
# IMPORT-004 is TODO "Import files new books once, before the integrity check…" part 1 (LOGGING.md finding F5): today
# Import's library load runs the integrity check while the new books are in no folder yet, so it "repairs" them into the
# Inbox and logs a repair on every normal Import. Written to fail before the fix (Ron's rule: a bug fix starts with a
# failing test). IMPORT-006 runs first, while the channel is still empty; IMPORT-007 is the task's part 2.
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import AFTER_CHECK, APP_TIMEOUT_MS, FIXTURE, App   # noqa: E402

LIMIT_S = APP_TIMEOUT_MS // 1000   # every wait here is for a condition, under the driver's own generous limit (TESTING.md §3)

# Three books a fetch has just found — the library fetcher's own fields (amazon-library-fetcher.js, the book it builds),
# newer than everything in the fixture. A real fetch sends the whole library; Import composes the fetch with the copy the
# Restore put there (all 23 fixture books), so these three alone compose to the same library.
NOW_MS = int(time.time() * 1000)
NEW_BOOKS = [{
    "asin": f"TST000090{i}", "onWishlist": False, "ownershipType": "purchased",
    "title": f"A Brand-New Arrival, Part {i}", "authors": "Quinn Newcomer",
    "coverUrl": "", "coverUrlHiRes": "", "rating": 4.0, "reviewCount": "12",
    "series": "", "seriesPosition": "", "acquisitionDate": str(NOW_MS - i * 60_000), "binding": "Kindle Edition",
    "description": f"A made-up book for ReaderWrangler's tests (new arrival {i}).", "topReviews": [],
} for i in (1, 2, 3)]

REPAIR = r"Integrity auto-fixed|Library repair"

with App(relay=True) as app:
    # extra detail on, so the after-Import check's own debug line is kept (IMPORT-004 proves it still runs)
    app.page.evaluate("() => window.rwLog.setSwitch('logDetail', true)")
    # First, while the channel is still empty: nothing sent yet, OR credentials that don't match the bookmarklet's — the
    # relay can't tell the two apart (a mistyped Channel ID is an empty channel), so the message names both (Ron,
    # 2026-11-05).
    def empty_channel_says_what_to_do():
        text = app.import_from_relay()
        for words in ("Nothing is on the relay for these credentials yet.", "New here?", "Download Library",
                      "Already did that?", "different credentials", "File → Relay Setup"):
            check(words in text, f"missing {words!r} in: {text}")
    test("IMPORT-006", "Import on an empty channel says what to do: send your library, or check the credentials",
         empty_channel_says_what_to_do)

    def restore_reaches_relay():
        n0 = len(app.console)
        check("23 books restored" in app.restore(FIXTURE), "the fixture didn't restore")
        line = app.wait_console(r"Restore pushed to relay|relay push failed", LIMIT_S, since=n0)
        check("Restore pushed to relay" in line, line)
        # 2026-11-08: IMPORT-006's empty Import left the after-check armed; it went off mid-Restore against the folders
        # from before it and reported a false "Library repair: 22 issues fixed" (proved with the INTEG debug lines).
        # Wait for the Restore's own after-check — it runs once the screen has settled (before: a 2.5 s sleep)
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
        check(not app.console_matching(REPAIR), "a repair was reported after a Restore: " + str(app.console_matching(REPAIR)))
    test("IMPORT-001", "with Cloud Sync on, Restore sends its copy to the relay — and reports no false repair after an "
         "empty Import", restore_reaches_relay)

    before = {k: app.left_count(k) for k in ("All Books", "Inbox")}
    repairs_before = len(app.console_matching(REPAIR))
    imported = {}

    def import_brings_new_books():
        app.upload_fetch(NEW_BOOKS)
        imported["checks_before"] = app.page.evaluate("() => window.rwLog.entries().filter(e => e.text.startsWith('After-Import check sees')).length")
        imported["n0"] = len(app.console)
        imported["text"] = app.import_from_relay()
        check("3 new" in imported["text"], "the Import's report: " + imported["text"])
    test("IMPORT-002", "a fetch sends 3 new books; File → Import from Relay reports them (\"3 new\")",
         import_brings_new_books)

    def new_books_in_inbox():
        after = {k: app.left_count(k) for k in ("All Books", "Inbox")}
        check(after == {"All Books": before["All Books"] + 3, "Inbox": before["Inbox"] + 3},
              f"left pane before {before}, after {after} — expected 3 more in each")
    test("IMPORT-003", "the 3 new books are in All Books and in the Inbox", new_books_in_inbox)

    def no_repair_after_settling():
        # 2026-11-08: wait for the check that runs AFTER an Import (once the screen has settled) — checking right away let
        # a false "Library repair: 22 issues fixed" through on 11-05 (the alpha.3 fix covered only the check inside the load)
        # — its own line, since this Import began (before: a 2.5 s sleep)
        app.wait_console(AFTER_CHECK, LIMIT_S, since=imported.get("n0", len(app.console)))
        check(len(app.console_matching(REPAIR)) == repairs_before,
              "a repair was reported for the normal path: " + str(app.console_matching(REPAIR)[repairs_before:]))
        # …and the after-Import check still RUNS after a successful Import (alpha.10 arms it only then — not switched
        # off): counted since this Import began (the Restore before it runs the check too)
        ran = app.page.evaluate("() => window.rwLog.entries().filter(e => e.text.startsWith('After-Import check sees')).length") - imported.get("checks_before", 0)
        check(ran >= 1, "the after-Import check didn't run after the Import")
    test("IMPORT-004", "a normal Import reports no library repair — after the screen has settled too (F5, and 2026-11-08)",
         no_repair_after_settling)

    # Part 2 of the same task — a backstop: the books store emptied while the folders survived (Sep 3: all 3,076 books
    # were copied into the Inbox). Every book looks new to Import; only books in no folder may go to the Inbox.
    def emptied_store_keeps_inbox():
        inbox = app.left_count("Inbox")
        app.empty_book_store()
        app.reload()
        # The app's own word for this state (its Welcome screen, shown once loading has finished with no books) — not
        # the left pane, which shows "All Books (0)" only for a moment while the app is still loading (a race).
        app.page.get_by_text("Your folders and lists are intact", exact=False).wait_for(timeout=APP_TIMEOUT_MS)   # a load
        backstop_before = len(app.console_matching(r"Inbox backstop"))
        repairs_before_007 = len(app.console_matching(REPAIR))
        n0 = len(app.console)
        app.import_from_relay()
        # the check after an Import runs once the screen has settled — its own line (before: a 1.5 s sleep)
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
        # 2026-11-08: the hole that let a false "Library repair: 22 issues fixed" through — this row never asserted "no
        # repair", as IMPORT-004 / 008 / 009 / 010 do (the second, after-the-Import check read stale folders here)
        check(len(app.console_matching(REPAIR)) == repairs_before_007,
              "a repair was reported for an Import into an emptied store: "
              + str(app.console_matching(REPAIR)[repairs_before_007:]))
        check(app.left_count("All Books") == before["All Books"] + 3, f"All Books = {app.left_count('All Books')}")
        check(app.left_count("Inbox") == inbox, f"Inbox went from {inbox} to {app.left_count('Inbox')} — books already in "
                                                "folders were added to it")
        check(len(app.console_matching(r"Inbox backstop")) > backstop_before,
              "the backstop kept books out of the Inbox without saying so in the console")
    test("IMPORT-007", "Import into an emptied book store leaves the Inbox as it was (TODO part 2, the backstop)",
         emptied_store_keeps_inbox)

    test("IMPORT-005", "no unexpected console messages, and no requests to a real relay or Amazon",
         lambda: (check(not app.unexpected_console(), app.unexpected_console()),
                  check(not app.violations, app.violations)))

    print("    screenshot:", app.shot("IMPORT-after"))

# A brand-new user's first Import: no organization saved yet, nothing in the book store — every book goes to the Inbox,
# and none of it is reported as a repair. Its own fresh browser (a Restore on top of an imported library would ask first).
FIRST_BOOKS = [dict(b, asin=b["asin"].replace("TST000090", "TST000080"), title=b["title"].replace("Arrival", "Reader"))
               for b in NEW_BOOKS[:2]]
with App(relay=True) as app:
    # extra detail on: IMPORT-009/010 prove their path by the load's own debug lines
    app.page.evaluate("() => window.rwLog.setSwitch('logDetail', true)")

    def first_import_fills_inbox():
        app.upload_fetch(FIRST_BOOKS)
        text = app.import_from_relay()
        # 7.33.2 (outside review 4 item 5): the first import hands over the next step
        check("2 books are in your Inbox." in text, "the Import's report: " + text)
        check("Auto-Organize by author and series…" in text and "Look around first" in text,
              "the first import's box should offer Auto-Organize and Look around first: " + text)
        got = {k: app.left_count(k) for k in ("All Books", "Inbox")}
        check(got == {"All Books": 2, "Inbox": 2}, f"left pane {got} — expected both books in All Books and the Inbox")
        check(not app.console_matching(REPAIR), "a repair was reported: " + str(app.console_matching(REPAIR)))
        check(not app.unexpected_console(), app.unexpected_console())
        check(not app.violations, app.violations)
    test("IMPORT-008", "a fresh app's first Import puts every book in the Inbox, with no repair reported",
         first_import_fills_inbox)

    # The filing step's other two call sites (readerwrangler.js loadLibrary): an Import finds a saved organization with
    # no folders in it, or none at all — each still files its new book into the Inbox, with no repair reported. The saved
    # organization (uiHelpers.js STORAGE_KEY) is edited just before the Import, which reads it.
    def import_without_saved_folders(n, edit_js, branch_proof):
        book = dict(FIRST_BOOKS[0], asin=f"TST000070{n}", title=f"A Late Arrival, Part {n}")
        all_books, inbox = app.left_count("All Books"), app.left_count("Inbox")
        app.upload_fetch([book])
        app.page.evaluate(edit_js)
        lines_before = len(app.console)
        text = app.import_from_relay()
        branch_proof([x for _, x in app.console[lines_before:]])
        check("1 new" in text, "the Import's report: " + text)
        got = {k: app.left_count(k) for k in ("All Books", "Inbox")}
        check(got == {"All Books": all_books + 1, "Inbox": inbox + 1}, f"left pane {got}, expected one more in each")
        check(not app.console_matching(REPAIR), "a repair was reported: " + str(app.console_matching(REPAIR)))
    test("IMPORT-009", "an Import with a saved organization that has no folders still files its new book in the Inbox",
         lambda: import_without_saved_folders(1, """() => { const s = JSON.parse(localStorage.getItem('readerwrangler-state'));
             delete s.organization.folders; localStorage.setItem('readerwrangler-state', JSON.stringify(s)); }""",
             lambda lines: check(any("saved organization has no folders" in x for x in lines), "the Import didn't take the no-folders path")))
    test("IMPORT-010", "an Import with no saved organization at all still files its new book in the Inbox",
         lambda: import_without_saved_folders(2, """() => { const s = JSON.parse(localStorage.getItem('readerwrangler-state'));
             delete s.organization; localStorage.setItem('readerwrangler-state', JSON.stringify(s)); }""",
             lambda lines: check(any("No saved organization" in x for x in lines),
                                 "the Import found a saved organization — it didn't take the no-organization path")))

# 7.33.2 (outside review 4 item 5; Ron 2026-12-02): a newcomer's first minutes — no red before they've done anything,
# the first import's box hands over Auto-Organize, and Collections not brought in yet aren't "Must act" (they're optional).
def data_status(app):
    app.page.get_by_role("button", name=re.compile(r"^\s*File")).first.click()
    line = app.page.get_by_text(re.compile(r"Data Status:")).first
    line.wait_for(timeout=30_000)
    text = line.inner_text()
    app.page.keyboard.press("Escape")
    return text

with App(relay=True) as app:
    def first_minutes():
        before = data_status(app)
        check("No books yet" in before and "🔴" not in before and "Must act" not in before,
              f"an empty app should say 'No books yet', not red: {before!r}")
        app.upload_fetch(FIRST_BOOKS)
        app.import_from_relay(choose="Auto-Organize by author and series…")
        app.page.locator("#modal-wizard").wait_for(timeout=30_000)
        app.page.keyboard.press("Escape")
        after = data_status(app)
        check("No Collections yet" in after and "🔴" not in after and "Must act" not in after,
              f"a fresh library with no Collections should say 'No Collections yet', not red: {after!r}")
    test("IMPORT-011", "a newcomer's first minutes: 'No books yet' (not red), the first import's Auto-Organize button "
         "opens Auto-Organize, then 'No Collections yet' (not red)", first_minutes)

# 7.33.3 (outside review 4 item 10; Ron 2026-12-04): two anonymous counts on a newcomer's road, each once per browser —
# the Welcome screen seen BY A PERSON (sent only at the first mouse move, tap, scroll or key: robots that run the page's
# script but never move send nothing), and the first import done.
with App(relay=True) as app:
    counts = []
    app.page.on("request", lambda r: counts.append(r.url) if "goatcounter" in r.url and "/event/" in r.url else None)

    def newcomer_counts():
        app.page.wait_for_timeout(1500)
        check(not [u for u in counts if "welcome-seen" in u], f"counted before any sign of a person: {counts}")
        app.page.mouse.move(400, 300)
        app.page.mouse.move(420, 320)
        app.page.wait_for_timeout(500)
        seen = [u for u in counts if "welcome-seen" in u]
        check(len(seen) == 1, f"the Welcome screen seen by a person should be counted once: {counts}")
        app.page.reload()
        app.wait_loaded()
        app.page.mouse.move(300, 300)
        app.page.wait_for_timeout(500)
        check(len([u for u in counts if "welcome-seen" in u]) == 1, f"counted again in the same browser: {counts}")
        app.upload_fetch(FIRST_BOOKS)
        app.import_from_relay()
        app.page.wait_for_timeout(500)
        check(len([u for u in counts if u.endswith("first-import")]) == 1, f"the first import should be counted once: {counts}")
    test("IMPORT-012", "a newcomer's road is counted once per browser: the Welcome screen seen by a person (not before "
         "they move), then the first import", newcomer_counts)

# 7.35.0 (TODO #017 "Import from Relay keeps the books the cloud doesn't have — it never removes an owned book silently"):
# an Import kept only the books your cloud library holds (plus wishlist books it lacked) — every OWNED book it lacked was
# removed from this browser, with its own fields and its places in folders, under "No new books found". Decided (Ron +
# Claude, 2026-11-22): keep them, remove a book only when a deletion names it (a permanent delete on another computer),
# and say how many were kept. Written to fail before the fix (a bug fix starts with a failing test).
# The way in used here: another computer restores an older backup that lacks three books — its Restore replaces what your
# cloud library holds (readerwrangler.js sendRestoreToRelay: a "reset" batch, written here exactly as it writes it).
KEPT = {"TST0000019": "A Book With a Note",     # a note, a tag, a rating; in Old Favorites
        "TST0000005": "Good Omens",              # in two folders: Fantasy and Science Fiction
        "TST0000020": "Deep in the Folders"}     # a tag; in Old Favorites and in the Read Next Book List
OWN_FIELDS = ("title", "ownershipType", "tags", "userNote", "myRating", "isHidden", "priceTrigger", "isDeleted")
STORE_JS = """() => new Promise((resolve, reject) => {
    const r = indexedDB.open('ReaderWranglerDB');
    r.onerror = () => reject(r.error);
    r.onsuccess = () => { const q = r.result.transaction(['books']).objectStore('books').getAll();
        q.onsuccess = () => { r.result.close(); resolve(q.result); }; q.onerror = () => reject(q.error); };
})"""
ORG_JS = """() => { const o = (JSON.parse(localStorage.getItem('readerwrangler-state') || '{}').organization) || {};
    return { folders: Object.fromEntries((window.folders || []).map(f => [f.id, f.bookIds || []])),
             lists: Object.fromEntries((o.bookLists || []).map(l => [l.name, l.bookIds || []])) }; }"""


def fixture_without(asins):
    """The fixture's books and collections less `asins` — an older backup, as another computer's Restore sends it."""
    d = json.load(open(FIXTURE, encoding="utf-8"))
    items = [b for b in d["books"]["items"] if b["asin"] not in asins]
    # (7.37.0: the Fetched Copy's own stamp, as the Restore writes it — never the file's; TODO #043 step 4)
    return {"schemaVersion": "2.3", "source": "app-restore",
            "books": dict(d["books"], items=items, totalBooks=len(items)),
            "collections": dict(d["collections"], items=[c for c in d["collections"]["items"] if c["asin"] not in asins])}


with App(relay=True) as app:
    app.page.evaluate("() => window.rwLog.setSwitch('logDetail', true)")
    n0 = len(app.console)
    check("23 books restored" in app.restore(FIXTURE), "the fixture didn't restore")
    check("Restore pushed to relay" in app.wait_console(r"Restore pushed to relay|relay push failed", LIMIT_S, since=n0),
          "the Restore didn't reach the relay")
    app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
    by_asin = lambda: {b["asin"]: b for b in app.page.evaluate(STORE_JS)}   # noqa: E731
    stored_before = by_asin()
    org_before = app.settled(ORG_JS)
    all_before = app.left_count("All Books")
    kept_run = {}

    def import_keeps_owned_books():
        # the setup is there: the three books are here, owned, with their fields and their places
        check(all(a in stored_before and stored_before[a]["ownershipType"] == "purchased" for a in KEPT),
              "the fixture's three owned books aren't in the book store before the Import")
        check(stored_before["TST0000019"].get("userNote") and stored_before["TST0000019"].get("myRating") == 3,
              "the book with a note has no note or rating before the Import — the test would prove nothing")
        check("TST0000019" in org_before["folders"].get("f-old", []), "the book with a note isn't in Old Favorites to begin with")
        app.page.evaluate("async (p) => { await window.RWRelay.writeRun(JSON.stringify(p), 'reset', () => {}); }",
                          fixture_without(set(KEPT)))
        kept_run["n0"] = len(app.console)
        kept_run["text"] = app.import_from_relay()
        app.wait_console(AFTER_CHECK, LIMIT_S, since=kept_run["n0"])
        after = by_asin()
        missing = [t for a, t in KEPT.items() if a not in after]
        check(not missing, f"the Import removed owned books your cloud library didn't have: {missing}")
        for a in KEPT:
            changed = {f: (stored_before[a].get(f), after[a].get(f)) for f in OWN_FIELDS
                       if stored_before[a].get(f) != after[a].get(f)}
            check(not changed, f"{KEPT[a]}: its own fields changed (before, after): {changed}")
        check(app.left_count("All Books") == all_before, f"All Books went from {all_before} to {app.left_count('All Books')}")
    test("IMPORT-020", "an Import whose cloud library lacks three owned books keeps them, with their own fields (note, "
         "tags, rating)", import_keeps_owned_books)

    def kept_books_keep_their_places():
        org = app.settled(ORG_JS)
        for fid, ids in org_before["folders"].items():
            lost = [KEPT[a] for a in KEPT if a in ids and a not in org["folders"].get(fid, [])]
            check(not lost, f"folder {fid} lost {lost}")
        for name, ids in org_before["lists"].items():
            lost = [KEPT[a] for a in KEPT if a in ids and a not in org["lists"].get(name, [])]
            check(not lost, f"Book List {name!r} lost {lost}")
        check("TST0000005" in org["folders"]["f-fantasy"] and "TST0000005" in org["folders"]["f-scifi"],
              "Good Omens should still be in both Fantasy and Science Fiction")
        check("TST0000020" in org["lists"].get("Read Next", []), "Deep in the Folders should still be in Read Next")
        check(not app.console_matching(REPAIR, since=kept_run.get("n0", 0)),
              "a repair was reported: " + str(app.console_matching(REPAIR, since=kept_run.get("n0", 0))))
    test("IMPORT-021", "…and their places: in their folders (one in two) and in a Book List", kept_books_keep_their_places)

    test("IMPORT-022", "the Import's message says how many books it kept that your cloud library doesn't have",
         lambda: check("Kept 3 books that aren't in your cloud library." in kept_run.get("text", ""),
                       "the Import's report: " + kept_run.get("text", "")))

    def deletion_removes_book():
        # another computer permanently deletes (empties the Trash of) an owned book and the wishlist book — the deletion
        # it sends to the cloud library, exactly as readerwrangler.js's permanent delete writes it
        gone = {"TST0000019": "A Book With a Note", "TST0000016": "Owned as wishlist"}
        check(all(a in by_asin() for a in gone), "the books to delete aren't here before the Import")
        app.page.evaluate("""async (asins) => { const deletedAt = new Date().toISOString();
            await window.RWRelay.writeRun(JSON.stringify({ schemaVersion: '2.3', source: 'app-permanent-delete',
                tombstones: { items: asins.map(asin => ({ asin, deletedAt })) } }), 'tombstone', () => {}); }""", list(gone))
        # …and a fetch brings one new book in the same Import: "1 new" counts it (the total went DOWN by one — the count
        # was the change in the total until 7.35.0, so it said nothing new)
        app.upload_fetch([dict(NEW_BOOKS[0], asin="TST0000060", title="Arrived With a Deletion")])
        n1 = len(app.console)
        text = app.import_from_relay()
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n1)
        after = by_asin()
        still = [t for a, t in gone.items() if a in after]
        check(not still, f"a deleted book is still here: {still}")
        check("TST0000005" in after and "TST0000020" in after, "the two kept books the deletion didn't name were removed")
        org = app.settled(ORG_JS)
        check(not any(a in ids for ids in org["folders"].values() for a in gone), "a deleted book is still in a folder")
        check("TST0000016" in org_before["lists"].get("Read Next", []), "the wishlist book wasn't in Read Next to begin with")
        check(not any(a in ids for ids in org["lists"].values() for a in gone), "a deleted book is still in a Book List")
        # taken out of its folders by the Import itself, as Empty Trash does — not found there afterwards and "repaired"
        check(not app.console_matching(REPAIR, since=n1), "a repair was reported: " + str(app.console_matching(REPAIR, since=n1)))
        check("Kept 2 books that aren't in your cloud library." in text and "(1 new)" in text, "the Import's report: " + text)
    test("IMPORT-023", "a deletion from another computer removes the book here (an owned one and a wishlist one), from its "
         "folders and Book Lists with no repair reported; the books it doesn't name are still kept; a book arriving in "
         "the same Import counts as \"1 new\"", deletion_removes_book)

    # 7.35.0 (review queue Q-055, Ron 2026-12-09: "Agreed. Say it once.") - wishlist books and books no longer at Amazon
    # never come back to the cloud library, so the "Kept N…" line would repeat on every Import. It is said only when the
    # count differs from the one last said in this browser; back at 0 it says nothing. The log records it every time.
    def kept_line_said_once():
        fixture_book = {b["asin"]: b for b in json.load(open(FIXTURE, encoding="utf-8"))["books"]["items"]}

        def import_once(send=()):
            if send:
                app.upload_fetch([fixture_book[a] for a in send])
            n = len(app.console)
            text = app.import_from_relay()
            app.wait_console(AFTER_CHECK, LIMIT_S, since=n)
            return text, n
        # IMPORT-023 just said "Kept 2…": the same two, unchanged — not said again, but the log still has the count
        text, n = import_once()
        check("Kept" not in text, "the same kept count was said again: " + text)
        check(app.console_matching(r"Kept 2 books the incoming copy doesn't have", since=n),
              "the log didn't record the kept count on the Import that didn't say it")
        # a fetch brings Good Omens into the cloud library: one kept now — a different count, said again
        text, _ = import_once(send=["TST0000005"])
        check("Kept 1 book that isn't in your cloud library." in text, "a changed kept count wasn't said: " + text)
        # …and the last one: none kept — nothing to say
        text, _ = import_once(send=["TST0000020"])
        check("Kept" not in text, "a kept line at 0: " + text)
    test("IMPORT-025", "the kept line is said once: not repeated when the count is unchanged, said again when it changes, "
         "silent at 0", kept_line_said_once)

    test("IMPORT-024", "no unexpected console messages, and no requests to a real relay or Amazon",
         lambda: (check(not app.unexpected_console(), app.unexpected_console()),
                  check(not app.violations, app.violations)))

done()
