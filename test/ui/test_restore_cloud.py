# Screen test: what a Restore sends to the cloud library — what it APPLIED, never the file as it is.
# tags: restore, backup, relay, tier 2
# covers: readerwrangler.js, backupCheck.js, relay-client.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python; it starts its own local relay)
#
# 7.37.0 (TODO #043 "One backup writer…", build step 4 — docs/design/BACKUP-MARKERS.md §4 "And the cloud", the plan's
# risks 1 and 2): a Restore with Cloud Sync set up writes a "reset" batch to the cloud library's Fetched Copy
# (readerwrangler.js sendRestoreToRelay). It used to copy the FILE's version stamp onto it — a "3.0" file would have put
# "3.0" on the Fetched Copy, which the bookmarklet ignores (it fetches the whole library again) and older tabs refuse at
# Import — and a file with an empty list of books sent an empty reset that emptied the cloud's books. Now: the Fetched
# Copy's own '2.3'; no books in the file → no reset; collections marked or damaged → left out of it. And Ron's "restore
# first, import afterwards must work" for Book List entries (decided item 7).
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import AFTER_CHECK, FIXTURE, LEAVE_JS, LIMIT_S, ROOT, SENDS_JS, TOGGLE_FOLDER_JS, App   # noqa: E402

RECORD_JS = """() => {
    window._runs = [];
    const writeRun = window.RWRelay.writeRun;
    window.RWRelay.writeRun = function (payload, kind) {
        try { const j = JSON.parse(payload);
              window._runs.push({ kind, version: j.schemaVersion, books: j.books && j.books.items && j.books.items.length,
                                  collections: 'collections' in j }); } catch (e) { window._runs.push({ kind, unreadable: true }); }
        return writeRun.apply(this, arguments);
    };
}"""
PUSHED = r"Restore pushed to relay|relay push failed"


def edited(edit):
    with open(FIXTURE, encoding="utf-8") as f:
        data = json.load(f)
    edit(data)
    path = os.path.join(tempfile.mkdtemp(prefix="rw-test-restore-cloud-"), "edited-fixture.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return path


with App(relay=True) as app:
    page = app.page
    page.evaluate(RECORD_JS)
    runs = lambda: page.evaluate("() => window._runs")   # noqa: E731

    def stamped_with_its_own_version():
        n0 = len(app.console)
        app.restore(edited(lambda d: d.__setitem__("schemaVersion", "3.0")))
        check("Restore pushed to relay" in app.wait_console(PUSHED, LIMIT_S, since=n0), "the Restore didn't reach the relay")
        resets = [r for r in runs() if r["kind"] == "reset"]
        check(resets and resets[-1]["version"] == "2.3", f"the reset batch wasn't stamped the Fetched Copy's own '2.3': {resets}")
        check(resets and resets[-1]["books"] == 23 and resets[-1]["collections"], f"the reset batch: {resets}")
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
    test("RESTCLOUD-001", 'a "3.0" backup restored with Cloud Sync: the cloud\'s reset batch says "2.3" — never the '
         "file's stamp", stamped_with_its_own_version)

    def no_books_no_reset():
        r0 = len(runs())
        n0 = len(app.console)
        text = app.restore(edited(lambda d: d["books"].__setitem__("items", [])))
        check("Your 23 books are kept" in text, "the receipt: " + text)
        app.wait_console(r"The backup brought no books — the cloud library's books were left as they are", LIMIT_S, since=n0)
        check([r for r in runs()[r0:] if r["kind"] == "reset"] == [], f"a backup with no books sent a reset batch: {runs()[r0:]}")
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
    test("RESTCLOUD-002", "a backup with an empty list of books sends no reset batch — the cloud's books are left as they are",
         no_books_no_reset)

    def marked_collections_left_out():
        r0 = len(runs())
        n0 = len(app.console)
        app.restore(edited(lambda d: d.__setitem__("collections", {"missing": True, "why": "couldn't be read"})))
        check("Restore pushed to relay" in app.wait_console(PUSHED, LIMIT_S, since=n0), "the Restore didn't reach the relay")
        resets = [r for r in runs()[r0:] if r["kind"] == "reset"]
        check(resets and resets[-1]["collections"] is False, f"marked collections went to the cloud: {resets}")
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
    test("RESTCLOUD-003", "collections marked missing are left out of the reset batch (a marker never reaches the cloud)",
         marked_collections_left_out)

    def restore_first_import_after():
        # Read Next names a book this library doesn't have yet; the bookmarklet's next fetch brings it, and the Import
        # shows it in the list — the entry waited (decided item 7)
        n0 = len(app.console)
        with open(FIXTURE, encoding="utf-8") as f:
            later = dict(json.load(f)["books"]["items"][0], asin="TST9999999", title="Bought Later")
        app.restore(edited(lambda d: d["organization"]["bookLists"][0]["bookIds"].append("TST9999999")))
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
        check(app.left_count("Read Next") == 3, f"Read Next shows {app.left_count('Read Next')} before the book arrives")
        app.upload_fetch([later])
        n1 = len(app.console)
        app.import_from_relay()
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n1)
        check(app.left_count("Read Next") == 4, f"after the Import brought the book, Read Next shows {app.left_count('Read Next')}")
    test("RESTCLOUD-004", "restore first, import afterwards: a Book List entry for a book not here yet shows once an Import "
         "brings the book", restore_first_import_after)

    # ===== Restore FROM the cloud library (7.40.0 — TODO #044 "Restore from Cloud Sync: your books and organization back
    # from your cloud library, no backup file needed"; plan-restore-whole.md steps 2–3; Ron, 2026-12-29, decided items 2–3).
    # One restore, two readers: File → Restore from Relay… reads the Complete Copy and restores it by the file's own code.
    # It sends nothing back — no reset batch to the Fetched Copy (that would roll back what was fetched since), no new
    # Complete Copy (it IS the cloud's copy) — and the question is always asked, in the cloud's words, dated at the top.
    STATE_JS = """() => new Promise((resolve, reject) => {
        const o = (JSON.parse(localStorage.getItem('readerwrangler-state') || '{}').organization) || {};
        const r = indexedDB.open('ReaderWranglerDB');
        r.onerror = () => reject(r.error);
        r.onsuccess = () => { const q = r.result.transaction(['books']).objectStore('books').getAll();
            q.onsuccess = () => { r.result.close();
                resolve({ books: Object.fromEntries(q.result.map(b => [b.id,
                                                                      { tags: b.tags, note: b.userNote, rating: b.myRating }])),
                          folders: (window.folders || []).filter(f => f.id !== '__inbox__').map(f => f.name).sort(),
                          lists: (o.bookLists || []).map(l => l.name).sort(),
                          searches: (o.savedSearches || []).map(s => s.name).sort(),
                          tags: Object.keys(o.tagRegistry || {}).sort(),
                          kind: JSON.parse(localStorage.getItem('readerwrangler-library-kind') || '"own"') }); };
            q.onerror = () => reject(q.error); };
    })"""
    with open(FIXTURE, encoding="utf-8") as f:
        FIX = json.load(f)
    FIX_FOLDERS = sorted(x["name"] for x in FIX["organization"]["folders"] if x["id"] != "__inbox__")
    FOLDER_NAMES = r"() => (window.folders || []).filter(f => f.id !== '__inbox__').map(f => f.name).sort()"

    def from_cloud(p, answer="Restore"):
        """File → Restore from Relay… on page `p`, through the real menu: returns the question's text and — answered with
        `answer` — the receipt's text (None after Cancel), the receipt closed with its OK."""
        app.menu("File", "Restore from Relay", page=p).click()
        q = p.get_by_role("heading", name="Restore your cloud library?")
        q.wait_for(timeout=LIMIT_S * 1000)
        question = p.locator("[data-restore-table]").locator("xpath=ancestor::*[.//button][1]").inner_text()
        p.get_by_role("button", name=answer, exact=True).click()
        if answer != "Restore":
            return question, None
        done_box = p.get_by_text("Library Restored", exact=True)
        done_box.wait_for(timeout=120_000)
        box = done_box.locator("xpath=ancestor::*[.//button][1]")
        receipt = box.inner_text()
        box.get_by_role("button", name="OK").click()
        return question, receipt

    def a_copy_in_the_cloud():
        """Restore the fixture here: its Restore sends the Complete Copy (the cloud library now holds this library)."""
        n0 = len(app.console)
        text = app.restore(FIXTURE)
        check("synced to the cloud" in text, "the fixture's Restore didn't send the Complete Copy: " + text)
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)

    def a_new_computer():
        a_copy_in_the_cloud()
        ctx, p, log = app.second_computer()
        try:
            app.wait_loaded(p)
            p.evaluate(SENDS_JS)
            # (7.40.0 step 5: it opens held — an empty library, a key, a copy in the cloud; its box is closed, the hold kept,
            # and File → Restore from Relay… is the other way in — test_cloud_hold.py tests the box)
            p.get_by_role("dialog", name="Bring your library back?").wait_for(timeout=LIMIT_S * 1000)
            p.keyboard.press("Escape")
            question, receipt = from_cloud(p)
            check("Your cloud library, as of today" in question, "the question isn't dated at the top: " + question[:300])
            check("Added from your cloud library" in question and "the backup" not in question,
                  "the table doesn't speak of your cloud library: " + question[:600])
            check("Cloud Sync credentials" not in question, "the question has a line about the key")
            check("23 books restored from your cloud library." in receipt, "the receipt: " + receipt)
            check("synced to the cloud" not in receipt, "the receipt says it was sent back: " + receipt)
            p.wait_for_function("() => (window.folders || []).length > 1", timeout=LIMIT_S * 1000)
            got = p.evaluate(STATE_JS)
            check(len(got["books"]) == 23, f"{len(got['books'])} books, not 23")
            check(got["folders"] == FIX_FOLDERS, f"the folders: {got['folders']}")
            check(got["lists"] == sorted(x["name"] for x in FIX["organization"]["bookLists"]), f"the Book Lists: {got['lists']}")
            check(got["searches"] == sorted(x["name"] for x in FIX["organization"]["savedSearches"]),
                  f"the Searches: {got['searches']}")
            check(got["tags"] == sorted(FIX["organization"]["tagRegistry"]), f"the tags: {got['tags']}")
            for b in FIX["books"]["items"]:
                mine = got["books"].get(b["asin"]) or {}
                if b.get("tags") or b.get("note") or b.get("myRating"):
                    check(mine.get("tags") == b.get("tags") and mine.get("note") == b.get("note")
                          and mine.get("rating") == b.get("myRating"), f"{b['title']}: {mine} — the backup had {b.get('tags')}, "
                          f"{b.get('note')!r}, {b.get('myRating')}")
            # nothing sent back: not by the restore, not by its own wave of changes, not when the person leaves the tab
            p.evaluate(LEAVE_JS)
            p.wait_for_timeout(6000)   # timed on purpose: past the restore's 5 s settle window — then leave again
            p.evaluate(LEAVE_JS)
            app.caught_up(p)
            check(p.evaluate("() => window._sends") == [], f"the restore from the cloud sent: {p.evaluate('() => window._sends')}")
            light = p.locator(".sync-indicator").first.get_attribute("class") or ""
            check("sync-indicator-synced" in light, f"the cloud light isn't green after a restore from the cloud: {light}")
            # ...and the next real change is sent as usual (the marks were cleared, not left stuck)
            check(p.evaluate(TOGGLE_FOLDER_JS), "no folder with an open/closed arrow on screen — the test needs one")
            app.caught_up(p)
            p.evaluate(LEAVE_JS)
            p.wait_for_function("() => window._sends.includes('putDeviceState')", timeout=LIMIT_S * 1000)
            errors = [x for t, x in log if t in ("error", "crash")]
            check(not errors, f"the new computer logged errors: {errors[:4]}")
        finally:
            ctx.close()
    test("RESTCLOUD-005", "a new computer given the key: Restore from Relay asks first (even empty), in the cloud's words, "
         "dated; brings back the books, folders, Book Lists, Searches, tags and each book's own details; sends nothing back "
         "— and the next change is sent as usual", a_new_computer)

    def the_demo_over_a_real_library():
        a_copy_in_the_cloud()
        # the published Demo Library ("demo": true) — found by #140: the demo replaces the folders here; the cloud keeps them
        app.restore(os.path.join(ROOT, "readerwrangler-demo-library.json"))
        check(page.evaluate(STATE_JS)["kind"] == "demo", "the Demo Library isn't marked as the demo")
        page.evaluate(SENDS_JS)
        n0 = len(app.console)
        question, _ = from_cloud(page)
        check("Replaced by your cloud library's" in question, "the question: " + question[:400])
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
        got = app.settled(FOLDER_NAMES)
        check(got == FIX_FOLDERS, f"the real folders didn't come back: {got}")
        check(page.evaluate(STATE_JS)["kind"] != "demo", "still marked as the Demo Library")
        check(page.locator("[data-demo-strip]").count() == 0, "the Demo Library's strip is still up")
        check(page.evaluate("() => window._sends") == [], f"sent: {page.evaluate('() => window._sends')}")
    test("RESTCLOUD-006", "the Demo Library restored over a real library, then Restore from Relay: the real folders come "
         "back (Found by #140), and it's no longer the demo", the_demo_over_a_real_library)

    def an_older_copy():
        # a "2.4" copy, as 7.37.0 and older sent it (buildDeviceStatePayload): the fixture is one — a folder renamed to tell it
        older = json.loads(json.dumps(FIX))
        older.pop("relay", None)
        older["organization"]["folders"][1]["name"] = "Fantasy (from 7.37)"
        older["organization"]["exportDate"] = "2026-12-20T15:30:00.000Z"
        page.evaluate("(j) => window.RWRelay.putDeviceState(j)", json.dumps(older))
        n0 = len(app.console)
        question, receipt = from_cloud(page)
        check("Your cloud library, as of Dec 20" in question, "the date line: " + question[:200])
        check("23 books restored from your cloud library." in receipt, "the receipt: " + receipt)
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
        got = app.settled(FOLDER_NAMES)
        check("Fantasy (from 7.37)" in got, f"the 2.4 copy's folders weren't restored: {got}")
    test("RESTCLOUD-007", 'a "2.4" copy (sent by 7.37.0 and older) is read and restored the same way', an_older_copy)

    def cancel_changes_nothing():
        before = page.evaluate(STATE_JS)
        page.evaluate(SENDS_JS)
        from_cloud(page, answer="Cancel")
        app.caught_up()
        check(page.evaluate(STATE_JS) == before, "Cancel changed the library")
        check(page.evaluate("() => window._sends") == [], "Cancel sent something")
    test("RESTCLOUD-008", "Cancel in the question changes nothing and sends nothing", cancel_changes_nothing)

    def no_copy_yet():
        ctx, p, log = app.second_computer(channel="55555555-6666-4777-8888-999999999999", passphrase="another-test-key")
        try:
            app.wait_loaded(p)
            app.menu("File", "Restore from Relay", page=p).click()
            p.get_by_text("Your cloud library doesn't have a copy of your library to restore yet.", exact=False) \
                .wait_for(timeout=LIMIT_S * 1000)
            check(p.get_by_role("button", name="Restore Backup…", exact=True).count() == 1, "the backup file isn't offered")
            p.get_by_role("button", name="Cancel", exact=True).click()
            check(p.evaluate(FOLDER_NAMES) == [], "something was restored")
        finally:
            ctx.close()
    test("RESTCLOUD-009", "a cloud library with no copy yet (a new key, or none sent for 90 days): a plain sentence, the "
         "backup file offered", no_copy_yet)

    def unreachable():
        relay = app.relay.url.rstrip("/")
        cut = lambda u: u.startswith(relay)   # noqa: E731
        page.route(cut, lambda r: r.abort())
        try:
            before = page.evaluate(STATE_JS)
            n0 = len(app.console)
            app.menu("File", "Restore from Relay").click()
            page.get_by_text("Your cloud library couldn't be read, so nothing was changed.", exact=False) \
                .wait_for(timeout=LIMIT_S * 1000)
            check(app.console_matching(r"^warning · SYNC-18 · Couldn't read your cloud library's copy", n0), "no SYNC-18 line")
            page.get_by_role("button", name="OK").last.click()
            check(page.evaluate(STATE_JS) == before, "the library changed")
        finally:
            page.unroute(cut)
    test("RESTCLOUD-010", "the cloud library can't be reached: said plainly (SYNC-18), nothing changed", unreachable)

done()
