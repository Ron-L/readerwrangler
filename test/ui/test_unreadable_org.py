# Screen test: a saved organization that can't be used is kept aside, never replaced at the next start; while books exist
# and no folder list was found, nothing is saved over it, and the person is told — don't save a backup; restore one, or
# send us this. Restore Backup is the way out, and reopens saving.
# tags: storage, boot, backup, logging, tier 2
# covers: readerwrangler.js, uiHelpers.js, readerwrangler.css, logkit-settings.js, readerwrangler.html
# Run: py tools/run_tests.py --id UNREAD-001     (or --tier 2; or directly with the venv's Python)
#
# TODO "A saved organization that can't be read is kept aside, never replaced at the next start" (20261125-1432; decided
# Ron + Claude, 2026-11-22 — outside review 3, item 6, its experiment 3). Before 7.35.0 a start that met a saved
# organization it couldn't read (cut short), or one of another shape (what the old version 4 page wrote: "columns", no
# folders), made an Inbox holding every book and saved it over the original at once — every folder, Book List, Search
# and the tag list gone, with one box at most ("…save a backup now", which would have saved the loss), or none at all.
# The fixture (test/fixtures/make-small-fixture.js): 23 books; Science Fiction ⊃ Space Opera ⊃ Old Favorites; Fantasy ⊃
# The Test Saga; Every Ownership Kind; An Empty Folder; the Inbox.
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import FIXTURE, LIMIT_MS, App   # noqa: E402

CRITICAL = "#rw-log-critical"
STRIP = "[data-org-held]"
SAVED = "() => localStorage.getItem('readerwrangler-state')"
ASIDE = "() => localStorage.getItem('readerwrangler-state-set-aside')"
# the saved organization holds the fixture's folders again (a Restore's save has landed)
FOLDERS_SAVED = """() => { try { const f = JSON.parse(localStorage.getItem('readerwrangler-state')).organization.folders;
    return f.some(x => x.id === 'f-scifi'); } catch (e) { return false; } }"""


def since(app, n0, pattern):
    return [x for _, x in app.console[n0:] if re.search(pattern, x)]


def start_with(app, text):
    """The saved organization replaced by `text`, then a start (F5) — returned once its load has finished and everything
    it started has run (its saves included: caught_up). Returns the console line count from before the start."""
    app.page.evaluate("(t) => localStorage.setItem('readerwrangler-state', t)", text)
    n0 = len(app.console)
    app.reload()
    app.wait_loaded()
    app.caught_up()
    return n0


def critical_text(app, code):
    app.page.locator(CRITICAL).get_by_text(f"code {code}", exact=False).wait_for(timeout=LIMIT_MS)
    return app.page.locator(CRITICAL).inner_text()


def close_critical(app):
    if app.page.locator(CRITICAL).count():
        app.click_reachable(app.page.locator(CRITICAL).get_by_text("OK", exact=True))


def held_start(app, text, what):
    """A start with `text` saved, books in the browser: the text kept, nothing saved over it, the person told."""
    page = app.page
    n0 = start_with(app, text)
    box = critical_text(app, "STORE-01")
    check(page.evaluate(SAVED) == text, f"{what}: the start saved over the original")
    check(page.evaluate(ASIDE) == text, f"{what}: the original text wasn't kept aside, byte for byte")
    check("couldn't be read" in box, f"{what}: the box doesn't say the folders couldn't be read: {box!r}")
    check("Don't save a backup" in box and "save a backup now: File" not in box,
          f"{what}: the box gives the usual 'save a backup now' advice: {box!r}")
    check("Restore Backup" in box and "Report a problem" in box, f"{what}: the box doesn't name the ways out: {box!r}")
    check(page.locator(STRIP).count() == 1, f"{what}: no strip saying changes aren't being saved")
    if page.locator(STRIP).count():
        buttons = [b.inner_text().strip() for b in page.locator(STRIP).locator("button").all()]
        check(buttons == ["Report a problem…", "Restore Backup…"], f"{what}: the strip's buttons: {buttons}")
    check(not since(app, n0, r"INTEG-02|Library repair"), f"{what}: the start reported a library repair")
    return n0


with App() as app:
    page = app.page
    app.expect("STORE-01")   # caused on purpose — the end-of-session log check lets exactly this through
    app.restore(FIXTURE)
    page.wait_for_function(FOLDERS_SAVED, timeout=LIMIT_MS)
    good = page.evaluate(SAVED)

    def unreadable_kept():
        damaged = good[: len(good) * 9 // 10]          # the last tenth cut off, as the reviewer's experiment 3
        n0 = held_start(app, damaged, "cut short")
        close_critical(app)
        # a change while held — the test hook takes a book out of every folder, as a change to the folders would — is
        # not saved either, and isn't "repaired" by the check at every save (that one runs only while saving is open)
        book = page.evaluate("() => window.books.find(b => !b.isDeleted).id")
        page.evaluate("(id) => window._rwTestLeaveInNoFolder([id])", book)
        app.caught_up()
        check(page.evaluate(SAVED) == damaged, "a change while held saved over the original")
        check(not since(app, n0, r"INTEG-08"), "the check at every save ran while held")
        # Save Backup refuses: a backup made now would be missing every folder
        app.menu("File", "Save Backup").click()
        page.get_by_text("a backup now would be missing them", exact=False).wait_for(timeout=LIMIT_MS)
        check(since(app, n0, r"^warning · BACKUP-09 · "), "no BACKUP-09 warning for the refused Save Backup")
        page.get_by_role("button", name="OK", exact=True).first.click()
        # the next start still warns, and still saves nothing over it
        held_start(app, damaged, "the second start")
        close_critical(app)
        # the way out: the strip's Restore Backup… — its organization is saved, the strip goes, the kept-aside copy stays
        app.restore(FIXTURE, via=page.locator(STRIP).get_by_role("button", name="Restore Backup…"))
        app.until(lambda: page.evaluate(FOLDERS_SAVED))
        check(page.evaluate(FOLDERS_SAVED), "after Restore Backup the restored folders weren't saved")
        check(page.locator(STRIP).count() == 0, "the strip stayed after Restore Backup")
        check(page.evaluate(ASIDE) == damaged, "the kept-aside copy was lost by the Restore")
    test("UNREAD-001", "a saved organization cut short: kept aside, nothing saved over it at the start or after a change, "
         "the box says don't save a backup, Save Backup refuses, the next start still warns — and Restore Backup reopens "
         "saving", unreadable_kept)

    def other_shape_kept():
        books = page.evaluate("() => window.books.map(b => b.id)")
        v4 = json.dumps({"organization": {"columns": [{"id": "c1", "name": "Sci-Fi", "bookIds": books[:3]}],
                                          "dataSource": "enriched", "blankImageBooks": [], "hiddenInstances": [],
                                          "tagRegistry": {}},
                         "lastSyncTime": 1700000000000, "savedAt": 1700000000000})
        held_start(app, v4, "the version 4 page's shape")
        close_critical(app)
        app.restore(FIXTURE, via=page.locator(STRIP).get_by_role("button", name="Restore Backup…"))
        app.until(lambda: page.evaluate(FOLDERS_SAVED))
        check(page.evaluate(FOLDERS_SAVED), "after Restore Backup the restored folders weren't saved")
    test("UNREAD-002", "a readable saved organization of another shape (the old version 4 page's — no folder list) is "
         "kept aside and held the same way, with the box", other_shape_kept)

with App() as app:
    page = app.page
    app.expect("STORE-14")   # caused on purpose

    def no_books_kept_and_open():
        # no books in this browser: nothing on screen to lose, so saving stays open — but the text is still kept aside
        # before the start saves its new Inbox
        app.restore(FIXTURE)
        page.wait_for_function(FOLDERS_SAVED, timeout=LIMIT_MS)
        damaged = page.evaluate(SAVED)[:200]
        app.empty_book_store()
        start_with(app, damaged)
        box = critical_text(app, "STORE-14")
        check(page.evaluate(ASIDE) == damaged, "the original text wasn't kept aside before the start saved")
        app.until(lambda: page.evaluate(SAVED) != damaged)
        saved = page.evaluate(SAVED)
        check(saved != damaged and json.loads(saved)["organization"]["folders"][0]["id"] == "__inbox__",
              f"saving stayed closed with no books: {saved[:120]!r}")
        check(page.locator(STRIP).count() == 0, "the strip showed with no books")
        check("Restore Backup" in box, f"the box doesn't offer Restore Backup: {box!r}")
    test("UNREAD-003", "with no books in the browser, a saved organization that can't be read is kept aside, and the start "
         "goes on with an empty Inbox (saving open, no strip)", no_books_kept_and_open)

done()
