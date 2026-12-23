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
from rw import AFTER_CHECK, FIXTURE, LIMIT_S, App   # noqa: E402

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

done()
