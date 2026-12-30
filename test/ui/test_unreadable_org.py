# Screen test: a saved organization that can't be used is kept aside, never replaced at the next start; while books exist
# and no folder list was found, nothing is saved over it, and the person is told what to do.
# tags: storage, boot, backup, logging, tier 2
# covers: readerwrangler.js, uiHelpers.js, readerwrangler.css, logkit/logger.js, logkit-settings.js, readerwrangler.html, backupWriter.js
# Run: py tools/run_tests.py --id UNREAD-001     (or --tier 2; or directly with the venv's Python)
#
# TODO #019 "A saved organization that can't be read is kept aside, never replaced at the next start" (20261125-1432;
# decided Ron + Claude, 2026-11-22 — outside review 3, item 6, its experiment 3; re-planned for sprint 16, plan-019.md,
# with Ron's check-in decisions of 2026-12-24/25). Before, a start that met a saved organization it couldn't read (cut
# short), or one of another shape (what the old version 4 page wrote: "columns", no folders), made an Inbox holding every
# book and saved it over the original at once — every folder, Book List, Search and the tag list gone. Re-applied by hand
# from the held fix/unreadable-organization (sprint 13), whose own tests these are, reworked for the decisions since: never
# lock out a backup (a backup saved now is incomplete and says so); a [Report a problem…] button, not directions; a test
# switch, ?test_unreadable_folders=on, that makes one start behave so without touching anything.
# The fixture (test/fixtures/make-small-fixture.js): 23 books; Science Fiction ⊃ Space Opera ⊃ Old Favorites; Fantasy ⊃
# The Test Saga; Every Ownership Kind; An Empty Folder; the Inbox.
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import APP_TIMEOUT_MS, FIXTURE, LIMIT_MS, ROOT, App   # noqa: E402

DEMO = os.path.join(ROOT, "readerwrangler-demo-library.json")      # the published Demo Library ("demo": true)

CRITICAL = "#rw-log-critical"
STRIP = "[data-org-held]"
STRIP_WORDS = ("Your saved folders couldn't be read, so changes to your folders, Book Lists and Searches aren't being saved. "
               "Changes to your books — tags, notes, ratings — still are.")
PICKER = """() => { window._saved = [];
    window.showSaveFilePicker = async (opts) => ({ name: opts.suggestedName, createWritable: async () => { const parts = [];
        return { write: async (b) => { parts.push(b); }, close: async () => {
            window._saved.push({ name: opts.suggestedName, text: await new Blob(parts).text() }); } }; } }); }"""
SAVED = "() => localStorage.getItem('readerwrangler-state')"
ASIDE = "() => localStorage.getItem('readerwrangler-state-set-aside')"
# the saved organization holds the fixture's folders (a Restore's save has landed)
FOLDERS_SAVED = """() => { try { const f = JSON.parse(localStorage.getItem('readerwrangler-state')).organization.folders;
    return f.some(x => x.id === 'f-scifi'); } catch (e) { return false; } }"""
NOT_LOADED = "Your folders couldn't be loaded"
# (Ron, 2026-12-27, plan-019 decided item 9) ONE window for both cases — the words of each, exactly
NOT_LOADED_TEXT = ("The copy it couldn't read is kept in this browser, not deleted. If you report the problem, we may ask you "
                   "for it.", "If you have a backup, restore it. If this keeps happening, tell us.")
WITH_BOOKS_TEXT = ("so for now all your books are in the Inbox. Your books themselves aren't affected.",
                   "Until this is fixed, ReaderWrangler won't save changes to your folders, so the copy it couldn't read isn't "
                   "replaced. That copy is kept in this browser, not deleted. If you report the problem, we may ask you for it.",
                   "If you have a backup, restore it. If this keeps happening, tell us.")
FOR_GOOD = ("ReaderWrangler couldn't read the folders it had saved in this browser, and there was no room left in this browser "
            "to keep a copy of them. Restoring this backup replaces those old folders with the backup's, for good — they "
            "can't be recovered afterwards.")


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
    """The "Your folders couldn't be loaded" window for STORE-01 (books here, saving paused) — since 2026-12-27 a window,
    not the critical box (plan-019 decided item 9); its text."""
    if code == "STORE-01":
        return not_loaded_window(app, "STORE-01").inner_text()
    return old_critical_text(app, code)


def old_critical_text(app, code):
    app.page.locator(CRITICAL).get_by_text(f"code {code}", exact=False).wait_for(timeout=LIMIT_MS)
    return app.page.locator(CRITICAL).inner_text()


def close_critical(app):
    close_not_loaded(app)
    old_close_critical(app)


def old_close_critical(app):
    if app.page.locator(CRITICAL).count():
        app.click_reachable(app.page.locator(CRITICAL).get_by_text("OK", exact=True))


def not_loaded_window(app, code="STORE-14"):
    """The "Your folders couldn't be loaded" window (Ron, 2026-12-27): its title, its words for the case — STORE-01, books
    here and saving paused; STORE-14, no books and saving goes on — its two buttons, and its code."""
    box = app.page.get_by_role("dialog").filter(has_text=NOT_LOADED)
    box.wait_for(timeout=LIMIT_MS)
    text = box.inner_text()
    for words in (WITH_BOOKS_TEXT if code == "STORE-01" else NOT_LOADED_TEXT):
        check(words in text, f"the window doesn't say {words!r}: {text!r}")
    if code == "STORE-14":
        for words in ("Inbox", "won't save changes"):
            check(words not in text, f"the no-books window says {words!r}: {text!r}")
    check("A backup saved now will be incomplete" not in text, "the old advice is still there")
    check(f"(code {code})" in text, f"the window doesn't show its code {code}: {text!r}")
    names = [b.inner_text().strip() for b in box.locator("button").all() if b.inner_text().strip() not in ("×", "✕", "")]
    # 7.40.0 (TODO #044, plan step 4): with Cloud Sync set up, the cloud library is offered too — never without it
    want = (["Restore from Relay…"] if app.relay else []) + ["Restore Backup…", "Report a problem…"]
    check(names == want, f"the window's buttons: {names}, should be {want}")
    check(app.page.locator(CRITICAL).count() == 0, "a critical box too")
    return box


def close_not_loaded(app):
    box = app.page.get_by_role("dialog").filter(has_text=NOT_LOADED)
    if not box.count():
        return
    app.page.keyboard.press("Escape")
    box.wait_for(state="detached", timeout=LIMIT_MS)


def held_start(app, text, what):
    """A start with `text` saved, books in the browser: the text kept, nothing saved over it, the person told."""
    page = app.page
    n0 = start_with(app, text)
    not_loaded_window(app, "STORE-01")   # (its words, buttons and code — and no critical box)
    check(page.evaluate(SAVED) == text, f"{what}: the start saved over the original")
    check(page.evaluate(ASIDE) == text, f"{what}: the original text wasn't kept aside, byte for byte")
    check(page.locator(STRIP).count() == 1, f"{what}: no strip while saving is paused")
    check(not since(app, n0, r"INTEG-02|Library repair"), f"{what}: the start reported a library repair")
    return n0


with App() as app:
    page = app.page
    app.expect("STORE-01")   # caused on purpose — the end-of-session log check lets exactly this through
    app.restore(FIXTURE)
    page.wait_for_function(FOLDERS_SAVED, timeout=LIMIT_MS)
    good = page.evaluate(SAVED)
    damaged = good[: len(good) * 9 // 10]          # the last tenth cut off, as the reviewer's experiment 3

    def unreadable_kept():
        n0 = held_start(app, damaged, "cut short")
        # the window's [Report a problem…] is the one report (Help → Report a problem…'s window, the diagnostics copied)
        app.click_reachable(page.get_by_role("dialog").filter(has_text=NOT_LOADED)
                            .get_by_role("button", name="Report a problem…", exact=True))
        report = page.locator('[role="dialog"]', has=page.get_by_text("Report a problem", exact=True))
        report.wait_for(timeout=LIMIT_MS)
        check(since(app, n0, r"folders couldn.t be loaded"), "the report doesn't say it came from the window")
        page.keyboard.press("Escape")
        report.wait_for(state="detached", timeout=LIMIT_MS)
        close_critical(app)
        # a change while held — the test hook takes a book out of every folder, as a change to the folders would — is
        # not saved either, and isn't "repaired" by the check at every save (that one runs only while saving is open)
        book = page.evaluate("() => window.books.find(b => !b.isDeleted).id")
        page.evaluate("(id) => window._rwTestLeaveInNoFolder([id])", book)
        app.caught_up()
        check(page.evaluate(SAVED) == damaged, "a change while held saved over the original")
        check(not since(app, n0, r"INTEG-08"), "the check at every save ran while held")
        # the next start still says so, and still saves nothing over it
        held_start(app, damaged, "the second start")
        close_critical(app)
    test("UNREAD-001", "a saved organization cut short: kept aside, nothing saved over it at the start or after a change, "
         "the box's decided words and its [Report a problem…]; the next start still says so", unreadable_kept)

    def other_shape_kept():
        books = page.evaluate("() => window.books.map(b => b.id)")
        v4 = json.dumps({"organization": {"columns": [{"id": "c1", "name": "Sci-Fi", "bookIds": books[:3]}],
                                          "dataSource": "enriched", "blankImageBooks": [], "hiddenInstances": [],
                                          "tagRegistry": {}},
                         "lastSyncTime": 1700000000000, "savedAt": 1700000000000})
        held_start(app, v4, "the version 4 page's shape")
        close_critical(app)
        text = app.restore(FIXTURE, via=page.locator(STRIP).get_by_role("button", name="Restore Backup…"))
        check("Saving is back on." in text, f"the receipt: {text!r}")
        app.until(lambda: page.evaluate(FOLDERS_SAVED))
        check(page.evaluate(FOLDERS_SAVED), "after Restore Backup the restored folders weren't saved")
    def the_strip_and_an_incomplete_backup():
        # (held since UNREAD-001's second start) the strip says so where the eye already is, with its two ways out
        strip = page.locator(STRIP)
        check(strip.count() == 1, "no strip while saving is held")
        if not strip.count():
            return
        check(STRIP_WORDS in strip.inner_text(), f"the strip's words: {strip.inner_text()!r}")
        buttons = [(b.inner_text().strip(), b.get_attribute("title")) for b in strip.locator("button").all()]
        check(buttons == [("Report a problem…", "Copies the diagnostics, then lets you email us or report it on GitHub"),
                          ("Restore Backup…", "Your latest backup brings your folders back, and saving starts again")],
              f"the strip's buttons and hints: {buttons}")
        # never lock out a backup (Ron, Q-059): Save Backup saves an incomplete one, and says what's missing
        app.expect("BACKUP-09")
        page.evaluate(PICKER)
        n0 = len(app.console)
        app.menu("File", "Save Backup").click()
        line = app.wait_console(r"^warning · BACKUP-09 · ", LIMIT_MS // 1000, since=n0)
        saved = page.evaluate("() => window._saved")
        check(len(saved) == 1, f"{len(saved)} files saved")
        f = json.loads(saved[0]["text"])
        check(saved[0]["name"].endswith(" (incomplete).json"), f"the file's name: {saved[0]['name']!r}")
        marked = {"missing": True, "why": "couldn't be read"}
        for part in ("folders", "bookLists", "savedSearches", "tagRegistry", "blankImageBooks"):
            check(f["organization"].get(part) == marked, f"the file's {part} aren't marked missing: {f['organization'].get(part)!r}"[:160])
        check(len(f["books"]["items"]) == 23, "the file's books aren't whole")
        check(f["organization"].get("unreadableText") == damaged, "the file doesn't carry the text that couldn't be read")
        check("Saved an incomplete backup — your folders, Book Lists, Searches, tag list and list of blank covers couldn't "
              "be read, so they aren't in it. → " in line, f"the receipt: {line!r}")
        check(page.evaluate(SAVED) == damaged, "saving the backup saved over the original")
    test("UNREAD-005", "while held: the strip, its two buttons and their hints; Save Backup saves an incomplete backup that "
         "says what's missing, carrying the text that couldn't be read", the_strip_and_an_incomplete_backup)

    def restore_without_folders_stays_paused():
        # the incomplete backup just saved (UNREAD-005) has no folders: restoring it brings the books back, but saving stays
        # paused — else the stand-in Inbox would be saved as the folders (Ron, 2026-12-24, decided item 1)
        saved = page.evaluate("() => window._saved")
        path = os.path.join(tempfile.mkdtemp(prefix="rw-test-unread-"), saved[-1]["name"])
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(saved[-1]["text"])
        text = app.restore(path, via=page.locator(STRIP).get_by_role("button", name="Restore Backup…"))
        check("Saving is still paused — this backup doesn't have your folders either." in text, f"the receipt: {text!r}")
        check("Saving is back on" not in text, "the receipt says saving is back on")
        app.caught_up()
        check(page.evaluate(SAVED) == damaged, "a Restore without folders saved over the original")
        check(page.locator(STRIP).count() == 1, "the strip went, though saving is still paused")
    test("UNREAD-006", "while held, a Restore of a backup without folders leaves saving paused and says so (Ron, 2026-12-24)",
         restore_without_folders_stays_paused)

    def restore_with_folders_reopens():
        text = app.restore(FIXTURE, via=page.locator(STRIP).get_by_role("button", name="Restore Backup…"))
        check("Saving is back on." in text, f"the receipt doesn't say saving is back on: {text!r}")
        app.until(lambda: page.evaluate(FOLDERS_SAVED))
        check(page.evaluate(FOLDERS_SAVED), "after Restore Backup the restored folders weren't saved")
        check(page.locator(STRIP).count() == 0, "the strip stayed after Restore Backup")
        check(page.evaluate(ASIDE) == damaged, "the kept-aside copy was lost by the Restore")
    test("UNREAD-007", "the way out: the strip's Restore Backup… with a backup that has the folders — 'Saving is back on.', "
         "the folders saved, the strip gone, the kept-aside copy kept", restore_with_folders_reopens)

    test("UNREAD-002", "a readable saved organization of another shape (the old version 4 page's — no folder list) is "
         "kept aside and held the same way, with the box", other_shape_kept)

with App() as app:
    page = app.page

    def no_books_kept_and_open():
        # no books in this browser: nothing on screen to lose, so saving stays open — but the text is still kept aside
        # before the start saves its new Inbox
        app.restore(FIXTURE)
        page.wait_for_function(FOLDERS_SAVED, timeout=LIMIT_MS)
        damaged = page.evaluate(SAVED)[:200]
        app.empty_book_store()
        start_with(app, damaged)
        box = not_loaded_window(app)
        check(page.evaluate(ASIDE) == damaged, "the original text wasn't kept aside before the start saved")
        app.until(lambda: page.evaluate(SAVED) != damaged)
        saved = page.evaluate(SAVED)
        check(saved != damaged and json.loads(saved)["organization"]["folders"][0]["id"] == "__inbox__",
              f"saving stayed closed with no books: {saved[:120]!r}")
        text = box.inner_text()
        check("ReaderWrangler couldn't read your saved folders, Book Lists and Searches in this browser." in text,
              f"the window: {text!r}")
        close_not_loaded(app)
    test("UNREAD-003", "with no books in the browser, a saved organization that can't be read is kept aside, and the start "
         "goes on with an empty Inbox (saving open) — the window 'Your folders couldn't be loaded' in Ron's words (2026-12-27)",
         no_books_kept_and_open)

    def names_exactly_what():
        # readable, but no folder list — its Book Lists and Searches are there: the window names only the folders
        app.empty_book_store()
        start_with(app, json.dumps({"organization": {"bookLists": [], "savedSearches": [], "tagRegistry": {}},
                                    "lastSyncTime": 1, "savedAt": 1}))
        text = not_loaded_window(app).inner_text()
        check("ReaderWrangler couldn't read your saved folders in this browser." in text, f"the window: {text!r}")
        close_not_loaded(app)
    test("UNREAD-012", "the window names exactly the parts that couldn't be read — here, only the folders", names_exactly_what)

    def leaving_the_demo_keeps_it():
        aside = page.evaluate(ASIDE)
        check(aside, "the test needs a kept-aside copy (UNREAD-003's)")
        app.restore(DEMO)
        strip = page.locator("[data-demo-strip]")
        strip.wait_for(timeout=LIMIT_MS)
        strip.get_by_role("button", name="Start with my own books").click()
        page.get_by_role("dialog").get_by_role("button", name="Start with my own books").click()
        page.get_by_text("Welcome to ReaderWrangler").wait_for(timeout=LIMIT_MS)
        page.keyboard.press("Escape")
        check(page.evaluate(ASIDE) == aside, "leaving the Demo Library removed the kept-aside copy")
    test("UNREAD-008", "[Start with my own books] (leaving the Demo Library) keeps the kept-aside copy", leaving_the_demo_keeps_it)

    def reset_app_removes_it():
        app.restore(FIXTURE)
        app.menu("Tools", "Reset App").click()
        page.get_by_role("button", name="Reset App", exact=True).last.click()
        page.get_by_text("Welcome to ReaderWrangler").wait_for(timeout=LIMIT_MS)
        app.wait_console(r"Reset App: the library was cleared", LIMIT_MS // 1000)
        check(page.evaluate(ASIDE) is None, "Reset App left the kept-aside copy")
    test("UNREAD-009", "Reset App erases the kept-aside copy with everything else", reset_app_removes_it)

with App() as app:
    page = app.page
    app.expect("STORE-01")   # caused on purpose, by the test switch

    def test_switch_touches_nothing():
        app.restore(FIXTURE)
        page.wait_for_function(FOLDERS_SAVED, timeout=LIMIT_MS)
        good = page.evaluate(SAVED)
        port = app.port
        # contributor mode, then one start with the switch: held, as if the saved folders couldn't be read
        page.goto(f"http://localhost:{port}/readerwrangler.html?contributor=on&test_unreadable_folders=on")
        app.wait_loaded()
        app.caught_up()
        critical_text(app, "STORE-01")   # the window, for a paused start
        check("test_unreadable_folders" not in page.url, f"the switch stayed in the address bar: {page.url}")
        close_critical(app)
        book = page.evaluate("() => window.books.find(b => !b.isDeleted).id")
        page.evaluate("(id) => window._rwTestLeaveInNoFolder([id])", book)
        app.caught_up()
        check(page.evaluate(SAVED) == good, "the test switch's start changed the saved organization")
        check(page.evaluate(ASIDE) is None, "the test switch's start wrote a set-aside copy")
        # the next normal start is the real library
        n0 = len(app.console)
        app.reload()
        app.wait_loaded()
        app.caught_up()
        check(not since(app, n0, r"STORE-01|STORE-14"), "the next start, without the switch, still said unreadable")
        check(page.locator(CRITICAL).count() == 0, "a critical box at the next normal start")
        check(page.evaluate("() => window.folders.some(f => f.id === 'f-scifi')"), "the next start didn't show the real folders")
        # outside contributor mode the switch is ignored
        page.goto(f"http://localhost:{port}/readerwrangler.html?contributor=off")
        app.wait_loaded()
        n0 = len(app.console)
        page.goto(f"http://localhost:{port}/readerwrangler.html?test_unreadable_folders=on")
        app.wait_loaded()
        app.caught_up()
        check(not since(app, n0, r"STORE-01"), "the test switch worked outside contributor mode")
    test("UNREAD-004", "the contributor's test switch ?test_unreadable_folders=on: one start held as if the folders couldn't "
         "be read, nothing touched; the next normal start is the real library; ignored outside contributor mode",
         test_switch_touches_nothing)

with App() as app:
    page = app.page
    app.expect("STORE-01")   # caused on purpose, by the test switch
    OLD = "() => [localStorage.getItem('readerwrangler-folders'), localStorage.getItem('readerwrangler-booklists')]"

    # 2026-12-27 (a real loss — Ron's own browser, alpha.28): with the switch on, the stand-in read the saved organization
    # cut short and pretended its copy aside; the old-format folder list (his September 1 folders, still in the browser)
    # stood in as "a folder list found", so saving opened — and the September list was saved over the real organization.
    # Ron's exact state: a saved organization, an older, DIFFERENT old-format folder list and Book List list, books here.
    def switch_writes_nothing():
        app.restore(FIXTURE)
        page.wait_for_function(FOLDERS_SAVED, timeout=LIMIT_MS)
        page.evaluate("""() => {
            localStorage.setItem('readerwrangler-folders', JSON.stringify([
                { id: '__inbox__', name: 'Inbox', bookIds: [], parentId: null },
                { id: 'f-september', name: 'September folders', bookIds: [], parentId: null }]));
            localStorage.setItem('readerwrangler-booklists', JSON.stringify([{ id: 'bl-old', name: 'An old list', bookIds: [] }])); }""")
        good, old = page.evaluate(SAVED), page.evaluate(OLD)
        page.goto(f"http://localhost:{app.port}/readerwrangler.html?contributor=on&test_unreadable_folders=on")
        app.wait_loaded()
        app.caught_up()
        page.wait_for_timeout(2500)   # timed on purpose: proving NOTHING is written — past any save the start sets off
        check(page.evaluate(SAVED) == good, "the switch's start wrote the saved organization (the September loss)")
        check(page.evaluate(OLD) == old, "the switch's start changed the old-format items")
        check(page.evaluate(ASIDE) is None, "the switch's start wrote a set-aside copy")
        check(page.locator(STRIP).count() == 1, "the switch's start didn't pause saving (no strip)")
        close_critical(app)
        # a change while the switch holds: still nothing written
        book = page.evaluate("() => window.books.find(b => !b.isDeleted).id")
        page.evaluate("(id) => window._rwTestLeaveInNoFolder([id])", book)
        app.caught_up()
        page.wait_for_timeout(1000)   # timed on purpose: proving nothing is written
        check(page.evaluate(SAVED) == good, "a change under the switch wrote the saved organization")
    test("UNREAD-014", "Ron's state (a saved organization, older old-format lists, books): with the switch on, the start "
         "and a change after it write nothing — the saved organization byte for byte as it was", switch_writes_nothing)

    def restore_is_the_exception():
        # the switch's one documented way to write: an explicit Restore Backup (it reopens saving and saves)
        text = app.restore(FIXTURE, via=page.locator(STRIP).get_by_role("button", name="Restore Backup…"))
        check("Saving is back on." in text, f"the receipt: {text!r}")
        app.until(lambda: page.evaluate("() => JSON.parse(localStorage.getItem('readerwrangler-state')).savedAt") > 0
                  and page.locator(STRIP).count() == 0)
        check(page.locator(STRIP).count() == 0, "the strip stayed after Restore Backup")
    test("UNREAD-015", "under the switch, Restore Backup is the one thing that writes the saved organization (it reopens "
         "saving)", restore_is_the_exception)

    def old_lists_go_at_a_normal_start():
        # (Ron, 2026-12-27) nothing reads the old-format items any more: a normal start removes them
        check(page.evaluate(OLD) != [None, None], "the test needs the old-format items still here (UNREAD-014's)")
        app.reload()
        app.wait_loaded()
        app.caught_up()
        check(page.evaluate(OLD) == [None, None], f"a normal start left the old-format items: {page.evaluate(OLD)}")
    test("UNREAD-016", "a normal start removes the old-format folder and Book List items (nothing reads them now)",
         old_lists_go_at_a_normal_start)

    def switch_holds_by_itself():
        # the switch's promise must hold on its own, not by luck of the reading: with NO books in the store the start used
        # to go on with saving open (a copy "kept" that the stand-in had only pretended) and save its empty Inbox over the
        # real organization. Now the switch holds, and the pretended copy isn't counted as kept.
        good = page.evaluate(SAVED)
        app.empty_book_store()
        page.goto(f"http://localhost:{app.port}/readerwrangler.html?contributor=on&test_unreadable_folders=on")
        app.wait_loaded()
        app.caught_up()
        page.wait_for_timeout(2500)   # timed on purpose: proving NOTHING is written
        check(page.evaluate(SAVED) == good, "with no books, the switch's start saved over the organization")
        check(page.evaluate(ASIDE) is None, "the switch's start wrote a set-aside copy")
    test("UNREAD-017", "the switch holds by itself: even with no books in the store, its start writes nothing",
         switch_holds_by_itself)

with App() as app:
    page = app.page
    app.expect("STORE-01")   # caused on purpose
    OLD = "() => [localStorage.getItem('readerwrangler-folders'), localStorage.getItem('readerwrangler-booklists')]"

    def old_lists_stay_when_unreadable():
        # (the review of ea913d4) the old-format items go only after a CLEAN read: when the saved organization can't be
        # read, the old list may be the only older copy left — so a start that holds saving leaves them in place
        app.restore(FIXTURE)
        page.wait_for_function(FOLDERS_SAVED, timeout=LIMIT_MS)
        page.evaluate("""() => {
            localStorage.setItem('readerwrangler-folders', JSON.stringify([{ id: 'f-old', name: 'Old folders', bookIds: [] }]));
            localStorage.setItem('readerwrangler-booklists', JSON.stringify([{ id: 'bl-old', name: 'An old list', bookIds: [] }])); }""")
        old = page.evaluate(OLD)
        good = page.evaluate(SAVED)
        start_with(app, good[: len(good) * 9 // 10])
        critical_text(app, "STORE-01")
        close_critical(app)
        check(page.evaluate(OLD) == old, f"a start with an unreadable organization removed the old lists: {page.evaluate(OLD)}")
    test("UNREAD-018", "a start whose saved organization can't be read leaves the old-format lists in place (only a clean "
         "read removes them)", old_lists_stay_when_unreadable)

with App(before_load=lambda ctx: ctx.add_init_script("""(() => { const set = Storage.prototype.setItem;
        Storage.prototype.setItem = function (k, v) {
            if (k === 'readerwrangler-state-set-aside') throw new DOMException('the browser is full (screen test)', 'QuotaExceededError');
            return set.call(this, k, v); }; })()""")) as app:
    page = app.page
    app.expect("STORE-01")   # caused on purpose

    def too_full_asks_first():
        # the browser refuses the copy aside (full): the original is the only copy. A Restore that brings folders may
        # replace it — after saying so, and only on [Restore anyway] (Ron, 2026-12-27)
        app.restore(FIXTURE)
        page.wait_for_function(FOLDERS_SAVED, timeout=LIMIT_MS)
        good = page.evaluate(SAVED)
        damaged = good[: len(good) * 9 // 10]
        start_with(app, damaged)
        critical_text(app, "STORE-01")
        close_critical(app)
        check(page.evaluate(ASIDE) is None, "the test's full browser kept a copy after all")
        strip_restore = page.locator(STRIP).get_by_role("button", name="Restore Backup…")

        def ask():
            with page.expect_file_chooser() as fc:
                strip_restore.click()
            fc.value.set_files(FIXTURE)
            page.get_by_role("button", name="Restore", exact=True).click()   # the Restore question
            box = page.get_by_role("dialog").filter(has_text="no room left in this browser")
            box.wait_for(timeout=LIMIT_MS)
            return box
        box = ask()
        check(FOR_GOOD in box.inner_text(), f"the ask: {box.inner_text()!r}")
        names = [b.inner_text().strip() for b in box.locator("button").all() if b.inner_text().strip() not in ("×", "✕", "")]
        check(names == ["Cancel", "Restore anyway"], f"its buttons: {names}")
        box.get_by_role("button", name="Cancel", exact=True).click()
        box.wait_for(state="detached", timeout=LIMIT_MS)
        app.caught_up()
        check(page.evaluate(SAVED) == damaged and page.locator(STRIP).count() == 1, "Cancel restored something")
        box = ask()
        box.get_by_role("button", name="Restore anyway", exact=True).click()
        page.get_by_text("Backup Restored", exact=True).wait_for(timeout=LIMIT_MS)
        receipt = page.get_by_text("Backup Restored", exact=True).locator("xpath=ancestor::*[.//button][1]")
        text = receipt.inner_text()
        check("Saving is back on." in text and "only copy" not in text, f"the receipt: {text!r}")
        receipt.get_by_role("button", name="OK").click()
        app.until(lambda: page.evaluate(FOLDERS_SAVED))
        check(page.evaluate(FOLDERS_SAVED) and page.locator(STRIP).count() == 0, "the folders weren't saved, or the strip stayed")
    test("UNREAD-013", "no room to keep a copy: a Restore with folders asks first — [Cancel] changes nothing; [Restore anyway] "
         "replaces them for good and saving is back on", too_full_asks_first)

with App(relay=True) as app:
    page = app.page
    app.expect("STORE-01")   # caused on purpose

    def restore_with_cloud_sync():
        # #019 Found 3: with Cloud Sync set up, a Restore out of the paused state could log a STORE-13 warning (its cloud send
        # read the saved time before the save landed). Now the send is given its time (#206), and what the Restore applied
        # goes to the cloud even though storage still held the unreadable organization a moment before.
        n0 = len(app.console)
        app.restore(FIXTURE)
        page.wait_for_function(FOLDERS_SAVED, timeout=LIMIT_MS)
        # (2026-12-25, flaky 2 runs in 3 at the merge review) a Restore sends its books to the cloud in the background — a
        # "reset" batch, then the generation that absorbs it (readerwrangler.js sendRestoreToRelay). Reloading before that
        # commit leaves the batch unabsorbed in the mailbox, and the next start offers it — "Your books from Amazon are
        # ready", a window over the strip (the designed way an interrupted send is finished: the next Import). Wait for the
        # send's own last line, as test_restore_cloud.py does, before the start.
        check("Restore pushed to relay" in app.wait_console(r"Restore pushed to relay|relay push failed", LIMIT_MS // 1000,
                                                            since=n0), "the first Restore's cloud send failed")
        good = page.evaluate(SAVED)
        start_with(app, good[: len(good) * 9 // 10])
        critical_text(app, "STORE-01")
        close_critical(app)
        check(page.get_by_text("Your books from Amazon are ready", exact=True).count() == 0,
              "the start offered waiting books (the test's setup is out of step with the cloud)")
        n0 = len(app.console)
        text = app.restore(FIXTURE, via=page.locator(STRIP).get_by_role("button", name="Restore Backup…"))
        check("23 books restored and synced to the cloud." in text and "Saving is back on." in text, f"the receipt: {text!r}")
        check(not since(app, n0, r"STORE-13|SYNC-08"), f"a warning: {since(app, n0, r'STORE-13|SYNC-08')}")
        app.wait_console(r"Restore pushed to relay|relay push failed", LIMIT_MS // 1000, since=n0)   # (nothing left in flight)
    test("UNREAD-010", "with Cloud Sync set up, a Restore out of the paused state is sent to the cloud — no STORE-13, no "
         "failed send — and saving is back on", restore_with_cloud_sync)

    # 7.40.0 (TODO #044 "Restore from Cloud Sync", plan-restore-whole.md step 4): the paused-saving strip and the "folders
    # couldn't be loaded" window offer the cloud library too, with Cloud Sync set up — nothing is sent while saving is
    # paused, so its copy still has the folders (UNREAD-010 just sent it).
    def back_from_the_cloud():
        good = page.evaluate(SAVED)
        start_with(app, good[: len(good) * 9 // 10])
        box = not_loaded_window(app, "STORE-01")            # (its buttons: Restore from Relay… first — checked there)
        check(box.get_by_role("button", name="Restore from Relay…").get_attribute("title")
              == "Your cloud library brings your folders back, and saving starts again", "the window's cloud button: its hover")
        close_critical(app)
        cloud = page.locator(STRIP).get_by_role("button", name="Restore from Relay…")
        check(cloud.count() == 1, "the strip doesn't offer the cloud library")
        n0 = len(app.console)
        cloud.click()
        page.get_by_role("heading", name="Restore your cloud library?").wait_for(timeout=LIMIT_MS)
        page.get_by_role("button", name="Restore", exact=True).click()
        done_box = page.get_by_text("Library Restored", exact=True)
        done_box.wait_for(timeout=120_000)
        box = done_box.locator("xpath=ancestor::*[.//button][1]")
        text = box.inner_text()
        box.get_by_role("button", name="OK").click()
        check("23 books restored from your cloud library." in text and "Saving is back on." in text, f"the receipt: {text!r}")
        page.wait_for_function(FOLDERS_SAVED, timeout=LIMIT_MS)
        check(page.locator(STRIP).count() == 0, "the strip is still up: saving didn't open")
        check(not since(app, n0, r"STORE-13|SYNC-0"), f"a warning: {since(app, n0, r'STORE-13|SYNC-0')}")
    test("UNREAD-020", "with Cloud Sync, the window and the paused-saving strip offer Restore from Relay…: the cloud "
         "library's copy brings the folders back and saving reopens", back_from_the_cloud)

    def the_phone_ignores_the_old_folders():
        # (decided item 7, the phone too) the phone's cached folders are the saved organization's, or none — never the
        # old-format folders item
        ctx = app.browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        try:
            p = ctx.new_page()
            p.goto(f"http://localhost:{app.port}/readerwrangler.html", timeout=APP_TIMEOUT_MS)
            p.wait_for_function("() => typeof readCachedFolders === 'function'", timeout=APP_TIMEOUT_MS)
            got = p.evaluate("""() => { localStorage.removeItem('readerwrangler-state');
                localStorage.setItem('readerwrangler-folders', JSON.stringify([{ id: 'f-old', name: 'Old folders', bookIds: [] }]));
                return readCachedFolders(); }""")
            check(got == [], f"the phone read the old-format folders: {got}")
        finally:
            ctx.close()
    test("UNREAD-019", "the phone never reads the old-format folders item (its cached folders, or none)",
         the_phone_ignores_the_old_folders)

    def the_phone_keeps_it_aside():
        # the phone saves the cloud's copy over this browser's organization (mobile.js restoreOrganization) — an unusable one
        # is kept aside first, as the full view's start does
        ctx = app.browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        try:
            p = ctx.new_page()
            p.goto(f"http://localhost:{app.port}/readerwrangler.html", timeout=APP_TIMEOUT_MS)
            p.wait_for_function("() => typeof restoreOrganization === 'function'", timeout=APP_TIMEOUT_MS)
            r = p.evaluate("""() => { const bad = '{"organization": {"fold';
                localStorage.setItem('readerwrangler-state', bad);
                restoreOrganization({ folders: [{ id: '__inbox__', name: 'Inbox', bookIds: [] }] }, [], 5);
                return { bad, aside: localStorage.getItem('readerwrangler-state-set-aside'),
                         folders: JSON.parse(localStorage.getItem('readerwrangler-state')).organization.folders.length }; }""")
            check(r["aside"] == r["bad"], f"the phone didn't keep the unusable organization aside: {r['aside']!r}")
            check(r["folders"] == 1, "the phone didn't save the cloud's copy")
        finally:
            ctx.close()
    test("UNREAD-011", "the phone keeps an unusable organization aside before the cloud's copy is saved over it",
         the_phone_keeps_it_aside)

done()
