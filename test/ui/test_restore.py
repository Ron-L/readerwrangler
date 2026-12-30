# Screen test: Restore Backup's messages — a file we refuse on purpose is the person's file (a warning, BACKUP-07),
# never our bug (an error); a restore that works says what it brought back. 7.37.0 (TODO #043 build step 4): best effort
# — what a backup doesn't bring is kept — and the question is Ron's table (BACKUP-007…).
# tags: restore, backup, logging, tier 2
# covers: readerwrangler.js, uiHelpers.js, backupCheck.js, logkit/logger.js, logkit-settings.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# 2026-11-08 (7.26.0-alpha.12, the logging switch's BACKUP area): Restore's failures were three console.error lines
# each, and every failure looked the same. Now one entry each: a file the load refuses on purpose (an old Collections
# file, a damaged or pre-2.0 library) is a warning, BACKUP-07; anything else is an error, BACKUP-04, with the stack.
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import AFTER_CHECK, APP_TIMEOUT_MS, FIXTURE, LIMIT_MS, App   # noqa: E402

with App() as app:
    app.page.evaluate("() => rwLog.setSwitch('logDetail', true)")

    def refused_file():
        # an old Collections file, given what the file box checks for ("Not a Backup File", then every part Restore
        # needs — BACKUP-003) so it reaches the load, which refuses it
        path = os.path.join(tempfile.mkdtemp(prefix="rw-test-restore-"), "old-collections.json")
        with open(path, "w", encoding="utf-8") as f:
            # (7.37.0: with one book — a file with none, into a browser with none, is refused before the load)
            json.dump({"isBackup": True, "schemaVersion": "2.4", "type": "collections", "books": {"items": [{"asin": "TST0000001"}]}}, f)
        n0 = len(app.console)
        text = app.restore(path, expect="Restore Error")
        lines = [(t, x) for t, x in app.console[n0:]]
        check("old Collections file" in text, "the box doesn't name the reason: " + text)
        check(any(re.search(r"^warning · BACKUP-07 · That file can't be restored", x) for _, x in lines),
              "no BACKUP-07 warning: " + str([x for _, x in lines][-8:]))
        errors = [x for t, x in lines if t == "error"]
        check(not errors, "a refused file was logged as an error: " + str(errors))
    test("BACKUP-001", "a file Restore refuses on purpose is one warning (BACKUP-07), never an error", refused_file)

    def restored():
        n0 = len(app.console)
        text = app.restore(FIXTURE)
        check("23 books restored" in text, "the fixture didn't restore: " + text)
        hit = [x for _, x in app.console[n0:] if re.search(r"^info · BACKUP · Backup restored: 23 books, \d+ folders", x)]
        check(hit, "no 'Backup restored' line naming the books and folders")
        check(not [x for t, x in app.console[n0:] if t == "error"], "the restore logged an error")
    test("BACKUP-002", "a restore that works logs what it brought back: the books and the folders", restored)

    # 2026-11-08 (Ron): Restore replaces everything but the Cloud Sync credentials — a missing part restores as EMPTY
    # (it used to load like an Import: merged into the library here, folders kept), and a backup is refused only when
    # that leaves the library unusable, naming every problem at once (backupCheck.js; its function tests: BCHK-001…).
    def fixture_without(edit):
        with open(FIXTURE, encoding="utf-8") as f:
            data = json.load(f)
        edit(data)
        path = os.path.join(tempfile.mkdtemp(prefix="rw-test-restore-"), "edited-fixture.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        return path

    # 7.37.0 (TODO #043 build step 4 — best effort; Ron, 2026-12-10): only the version stamp refuses a file. BACKUP-003 was
    # "a backup with tagged books and no tag list is refused" — reversed: such a file restores, and this browser keeps its
    # own tag list. The refusal path is held here by a stamp that isn't a version.
    def unreadable_stamp_refused():
        path = fixture_without(lambda d: d.__setitem__("schemaVersion", "one"))
        before = {k: app.left_count(k) for k in ("All Books", "Inbox")}
        n0 = len(app.console)
        text = app.restore(path, expect="Restore Error")
        check("its version stamp isn't readable" in text and "Nothing was changed" in text, "the box doesn't say why: " + text)
        # every dialog logs what it showed, in the area its caller named (7.26.0-alpha.24, rwLog.dialog)
        check(any(re.search(r'^info · BACKUP · Box shown: "Restore Error" — This backup can.t be restored', x)
                  for _, x in app.console[n0:]), "the Restore Error box isn't in the log")
        check(any(re.search(r"^warning · BACKUP-02 · Refused a backup: its version stamp unreadable", x) for _, x in app.console[n0:]),
              "no BACKUP-02 warning naming the version stamp")
        after = {k: app.left_count(k) for k in ("All Books", "Inbox")}
        check(after == before, f"the library changed: {before} → {after}")
        # a newer version's file: its own words (decided)
        text = app.restore(fixture_without(lambda d: d.__setitem__("schemaVersion", "4.0")), expect="Restore Error")
        check("This backup was made by a newer version of ReaderWrangler. Reload this page to get it, then restore the backup "
              "again." in text, "the newer-version words: " + text)
    test("BACKUP-003", "a backup whose version stamp can't be read is refused — naming why — and the library is left as it "
         "was; a newer version's file gets its own words", unreadable_stamp_refused)

    # BACKUP-004 was "a backup with no folders, Book Lists or Searches restores with none" — reversed (Ron, 2026-12-10
    # §10.13): what the backup doesn't have is kept as this browser has it; its books go into the kept folders where they
    # match, the others to the Inbox — and nothing is reported as a repair.
    HELD = """() => { const o = JSON.parse(localStorage.getItem('readerwrangler-state')).organization;
                      return [o.folders.filter(f => f.id !== '__inbox__').length, o.bookLists.length, o.savedSearches.length,
                              Object.keys(o.tagRegistry || {}).length]; }"""

    def missing_parts_are_kept():
        def strip(d):
            d.pop("organization")
            d["books"]["items"].append({**d["books"]["items"][0], "asin": "TST0000099", "title": "New In This Backup"})
        before = app.page.evaluate(HELD)
        check(before[1] > 0 and before[2] > 0, f"the library had no Book Lists or Searches to keep: {before}")
        n0 = len(app.console)
        text = app.restore(fixture_without(strip))
        check("24 books restored" in text, "it didn't restore: " + text)
        check("Restored, except your folders, Book Lists, Searches and tag list — they aren't in this backup, so you have "
              "the ones from before." in text, "the receipt doesn't say what was kept: " + text)
        app.wait_console(AFTER_CHECK, APP_TIMEOUT_MS // 1000, since=n0)
        check(app.settled(HELD) == before, f"what the backup didn't have wasn't kept: {before} → {app.page.evaluate(HELD)}")
        inbox = app.page.evaluate("() => window.folders.find(f => f.id === '__inbox__').bookIds")
        check("TST0000099" in inbox, "the backup's book that no kept folder holds isn't in the Inbox")
        repairs = [x for t, x in app.console[n0:] if re.search(r"Integrity auto-fixed|Library repair|INTEG-0[268]", x) or t == "error"]
        check(not repairs, "a repair was reported: " + str(repairs))
    test("BACKUP-004", "a backup with no folders, Book Lists or Searches keeps the ones here — its new book to the Inbox, "
         "no repair reported (decided §10.13)", missing_parts_are_kept)

    # 7.29.1 (TODO "Restore dialog calls yesterday's backup 'today'", 20260922-0000a): the "Restore backup?" box counted
    # the backup's age in 24-hour blocks — a backup from 11:59 PM yesterday read "today" all day today. Ron's check: a
    # backup saved yesterday reads "yesterday". The date is made in the browser's own time zone, so the row holds at any
    # hour the test runs (the logic's midnight and clock-change rows: test/dayWords.test.js, DAYS-).
    def yesterday_reads_yesterday():
        late_yesterday = app.page.evaluate("() => { const d = new Date(); d.setHours(0, 0, 0, 0); return new Date(d.getTime() - 60000).toISOString(); }")
        path = fixture_without(lambda d: d["organization"].__setitem__("exportDate", late_yesterday))
        item = app.menu("File", "Restore Backup")
        with app.page.expect_file_chooser() as fc:
            item.click()
        fc.value.set_files(path)
        box = app.page.get_by_text("Restore backup?", exact=True).locator("xpath=ancestor::*[.//button][1]")
        box.wait_for(timeout=LIMIT_MS)
        text = box.inner_text()
        check(re.search(r"This backup is from .+ — yesterday\.", text), "the box doesn't say yesterday: " + text[:200])
        box.get_by_role("button", name="Cancel", exact=True).click()
        box.wait_for(state="detached", timeout=LIMIT_MS)
    test("BACKUP-005", "the Restore box calls a backup from 11:59 PM yesterday \"yesterday\" — calendar days, not 24-hour blocks",
         yesterday_reads_yesterday)

    # 7.37.0 (TODO #043, build step 4; Ron, 2026-12-22, decided item 7): a Book List entry for a book that isn't in the
    # library is KEPT — waiting, not shown — like the folders' rule in "Restore folders before the books…" (#149): restore
    # first, import afterwards must work. Written first to show what the app did with such an entry before step 4.
    SAVED_LISTS = """() => Object.fromEntries(((JSON.parse(localStorage.getItem('readerwrangler-state')).organization
                                               .bookLists) || []).map(l => [l.name, l.bookIds]))"""

    def list_entries_for_missing_books_wait():
        path = fixture_without(lambda d: d["organization"]["bookLists"][0]["bookIds"].append("TST9999999"))
        n0 = len(app.console)
        app.restore(path)
        app.wait_console(AFTER_CHECK, APP_TIMEOUT_MS // 1000, since=n0)
        lists = app.settled(SAVED_LISTS)
        check("TST9999999" in lists.get("Read Next", []), f"the entry for a book not here wasn't kept: {lists}")
        check(app.left_count("Read Next") == 3, f"Read Next shows {app.left_count('Read Next')}, not its 3 books here")
        app.reload()
        lists = app.settled(SAVED_LISTS)
        check("TST9999999" in lists.get("Read Next", []), f"the entry was dropped at the next start: {lists}")
        check(app.left_count("Read Next") == 3, "after a reload, Read Next doesn't show its 3 books here")
    test("BACKUP-006", "a Book List entry for a book not in the library is kept, waiting — not shown, not dropped (decided item 7)",
         list_entries_for_missing_books_wait)

    # --- 7.37.0 (#043 step 4; #021 items 1, 2, 5): the question is Ron's table (decided item 6) -------------------------
    def open_question(path):
        """File → Restore Backup… with `path`, onto this library: the "Restore backup?" box (its locator)."""
        item = app.menu("File", "Restore Backup")
        with app.page.expect_file_chooser() as fc:
            item.click()
        fc.value.set_files(path)
        box = app.page.get_by_text("Restore backup?", exact=True).locator("xpath=ancestor::*[.//button][1]")
        box.wait_for(timeout=LIMIT_MS)
        return box

    def cancel(box):
        box.get_by_role("button", name="Cancel", exact=True).click()
        box.wait_for(state="detached", timeout=LIMIT_MS)

    ROWS_JS = """(box) => [...box.querySelectorAll('[data-restore-row]')]
                             .map(r => [...r.querySelectorAll('td')].map(td => td.innerText.trim()))"""

    def the_table():
        # the fixture over itself, less one book, with one more: one row per part, the five columns
        def edit(d):
            d["books"]["items"] = [b for b in d["books"]["items"] if b["asin"] != "TST0000019"]
            d["books"]["items"].append({**d["books"]["items"][0], "asin": "TST0000098", "title": "Only In The Backup"})
        box = open_question(fixture_without(edit))
        text = box.inner_text()
        heads = box.evaluate("(b) => [...b.querySelectorAll('[data-restore-table] th')].map(th => th.innerText.trim())")
        check(heads == ["", "Now", "After restoring", "Removed", "Added", "What happens"], f"the columns: {heads}")
        rows = box.evaluate(ROWS_JS)
        labels = [r[0] for r in rows]
        check(labels[0] == "Books" and labels[-5:] == ["Folders", "Book Lists", "Books in Book Lists", "Searches", "Tags"],
              f"the rows: {labels}")
        check(rows[0] == ["Books", "23", "23", "1", "1", "Replaced by the backup's"], f"the Books row: {rows[0]}")
        check("It's a complete backup." in text, "the kind line: " + text[:300])
        check("exactly" not in text and "Not in this backup" not in text, "the old sentences are still there: " + text[:400])
        check("Changes made since the backup to what's replaced — folder moves, Book List contents, tags, notes — are undone."
              in text, "the undone line: " + text)
        check("1 book you have now isn't in this backup." in text, "the removed books' line: " + text)
        box.get_by_role("button", name="Show them", exact=True).click()
        listed = box.locator("[data-restore-removed-books]").inner_text()
        check("A Book With a Note" in listed, f"Show them doesn't list the book restoring removes: {listed!r}")
        cancel(box)
    test("BACKUP-007", "the Restore question is a table — Now · After restoring · Removed · Added · What happens — with "
         "the kind line, what's undone, and Show them for the books it removes", the_table)

    MARKED = {"missing": True, "why": "couldn't be read"}

    def incomplete_asks_and_keeps():
        def edit(d):
            for k in ("folders", "bookLists", "savedSearches"):
                d["organization"][k] = dict(MARKED)
            d["schemaVersion"] = "3.0"
        before = app.page.evaluate(HELD)
        box = open_question(fixture_without(edit))
        text = box.inner_text()
        check("It's an incomplete backup. When it was saved, your folders, Book Lists and Searches couldn't be read, so they "
              "aren't in it." in text, "the incomplete line: " + text[:400])
        rows = {r[0]: r[-1] for r in box.evaluate(ROWS_JS)}
        check(rows.get("Folders") == "Unchanged — couldn't be read when this backup was saved", f"the Folders row: {rows}")
        n0 = len(app.console)
        box.get_by_role("button", name="Restore", exact=True).click()
        done_box = app.page.get_by_text("Backup Restored", exact=True).locator("xpath=ancestor::*[.//button][1]")
        done_box.wait_for(timeout=LIMIT_MS)
        receipt = done_box.inner_text()
        done_box.get_by_role("button", name="OK").click()
        check("Restored, except your folders, Book Lists and Searches — the backup's couldn't be read, so you have the ones "
              "from before." in receipt, "the receipt: " + receipt)
        app.wait_console(AFTER_CHECK, APP_TIMEOUT_MS // 1000, since=n0)
        after = app.settled(HELD)
        check(after[:3] == before[:3], f"the folders, Book Lists and Searches weren't kept: {before} → {after}")
        check(not [x for t, x in app.console[n0:] if t == "error"], "the restore logged an error")
    test("BACKUP-008", 'a "3.0" file with sections marked missing: the question says so, the rows say "couldn\'t be read", '
         "and those parts are kept", incomplete_asks_and_keeps)

    def damaged_section_kept():
        box = open_question(fixture_without(lambda d: d["organization"].__setitem__("savedSearches", "not a list")))
        text = box.inner_text()
        check("Part of this backup can't be read: its Searches." in text, "the damaged line: " + text[:400])
        rows = {r[0]: r[-1] for r in box.evaluate(ROWS_JS)}
        check(rows.get("Searches") == "Unchanged — this part of the file is damaged", f"the Searches row: {rows}")
        cancel(box)
    test("BACKUP-009", 'a damaged section: "Part of this backup can\'t be read", its row "this part of the file is damaged"',
         damaged_section_kept)

    def no_books_keeps_books_here():
        n0 = len(app.console)
        box = open_question(fixture_without(lambda d: d["books"].__setitem__("items", [])))
        check("This backup has no books. Restoring keeps the 23 books you have now and puts them in the backup's folders "
              "where they match; the others go to the Inbox." in box.inner_text(), "the no-books line: " + box.inner_text()[:400])
        box.get_by_role("button", name="Restore", exact=True).click()
        done_box = app.page.get_by_text("Backup Restored", exact=True).locator("xpath=ancestor::*[.//button][1]")
        done_box.wait_for(timeout=LIMIT_MS)
        receipt = done_box.inner_text()
        done_box.get_by_role("button", name="OK").click()
        check("Your 23 books are kept — the backup has none." in receipt, "the receipt: " + receipt)
        app.wait_console(AFTER_CHECK, APP_TIMEOUT_MS // 1000, since=n0)
        check(app.left_count("All Books") == 22, f"the books here weren't kept: {app.left_count('All Books')}")
        bad = [x for t, x in app.console[n0:] if t == "error" or "INTEG-06" in x]
        check(not bad, "an expected fit was reported as a repair or error: " + str(bad))
    test("BACKUP-010", "a backup with no books keeps the books here and applies its folders — said, not reported as a repair",
         no_books_keeps_books_here)

    READ_STATUS_JS = """async () => Object.fromEntries((await loadBooksFromIndexedDB())
                                     .map(b => [b.asin, [b.readStatus, b.collections]]))"""

    def collections_marked_keep_their_own():
        before = app.page.evaluate(READ_STATUS_JS).get("TST0000001")
        check(before and before[0] == "READ", f"the book with a read status isn't READ to begin with: {before}")
        app.restore(fixture_without(lambda d: d.__setitem__("collections", dict(MARKED))))
        after = app.page.evaluate(READ_STATUS_JS).get("TST0000001")
        check(after == before, f"its collections weren't kept: {before} → {after}")
    test("BACKUP-011", "collections marked missing: each book keeps its own collections and read status",
         collections_marked_keep_their_own)

    def not_a_backup():
        path = os.path.join(tempfile.mkdtemp(prefix="rw-test-restore-"), "not-a-backup.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"books": {"items": []}}, f)
        text = app.restore(path, expect="Not a Backup File")
        check("This file isn't a ReaderWrangler backup, so it can't be restored. Nothing was changed. Choose a backup made "
              "with File → Save Backup." in text, "the words: " + text)
    test("BACKUP-012", "a file that isn't a backup: the decided words (decided item 10)", not_a_backup)

    # --- an empty browser: a second, fresh one ---------------------------------------------------------------------
    def fresh_restore(path):
        """Restore `path` into an empty browser. Returns (the question's text or None, the box after it, its text)."""
        ctx = app.browser.new_context(viewport={"width": 1400, "height": 900})
        ctx.route(lambda u: "goatcounter" in u or "gc.zgo.at" in u, lambda r: r.fulfill(status=204, body=""))
        p = ctx.new_page()
        p.goto(app.page.url.split("readerwrangler.html")[0] + "readerwrangler.html")
        p.wait_for_selector("#splash", state="detached", timeout=APP_TIMEOUT_MS)
        p.get_by_role("button", name=re.compile(r"^\s*File")).first.click()
        with p.expect_file_chooser() as fc:
            p.get_by_role("button", name=re.compile("Restore Backup")).first.click()
        fc.value.set_files(path)
        question = p.get_by_text("Restore backup?", exact=True)
        result = p.get_by_text(re.compile(r"^(Backup Restored|Restore Error)$"))
        p.wait_for_function("() => /Restore backup\\?|Backup Restored|Restore Error/.test(document.body.innerText)",
                            timeout=LIMIT_MS)
        asked = None
        if question.count():
            asked = question.locator("xpath=ancestor::*[.//button][1]").inner_text()
            p.get_by_role("button", name="Restore", exact=True).first.click()
        result.first.wait_for(timeout=LIMIT_MS)
        box = result.first.locator("xpath=ancestor::*[.//button][1]")
        return ctx, p, asked, box.inner_text()

    def incomplete_asks_in_an_empty_browser():
        ctx, p, asked, said = fresh_restore(fixture_without(lambda d: d["organization"].__setitem__("folders", dict(MARKED))))
        try:
            check(asked and "It's an incomplete backup." in asked, f"an incomplete backup restored into an empty browser "
                  f"without a word: {asked!r}")
            check("Backup Restored" in said, "it didn't restore: " + said)
        finally:
            ctx.close()
        ctx, p, asked, said = fresh_restore(FIXTURE)
        try:
            check(asked is None, f"a complete backup into an empty browser asked: {asked!r}")
        finally:
            ctx.close()
    test("BACKUP-013", "an incomplete backup asks even in an empty browser; a complete one doesn't (decided)",
         incomplete_asks_in_an_empty_browser)

    def no_books_into_an_empty_browser():
        ctx, p, asked, said = fresh_restore(fixture_without(lambda d: d.pop("books")))
        try:
            check("This backup has your folders but no books. Import your books first, then restore it again." in said,
                  "the refusal: " + said)
        finally:
            ctx.close()
    test("BACKUP-014", "a backup with no books into a browser with none is refused: import your books first",
         no_books_into_an_empty_browser)

    def all_view_settings_in_an_empty_browser():
        view = {"folderListSort": "name", "explorerGroupOn": True, "columnOrder": ["author", "title"],
                "sectionsCollapsed": {"searches": True, "bookLists": True, "folders": False},
                "explorerSort": [{"field": "author", "direction": "asc"}], "selectedFolderId": "f-gone"}
        ctx, p, asked, said = fresh_restore(fixture_without(lambda d: d["organization"]["explorerSettings"].update(view)))
        try:
            check("Backup Restored" in said, "it didn't restore: " + said)
            p.wait_for_function("""() => (JSON.parse(localStorage.getItem('readerwrangler-explorer') || '{}')
                                          .selectedFolderId) === '__all__'""", timeout=LIMIT_MS)
            saved = p.evaluate("() => JSON.parse(localStorage.getItem('readerwrangler-explorer'))")
            got = {k: saved.get(k) for k in ("folderListSort", "explorerGroupOn", "sectionsCollapsed", "explorerSort")}
            check(got == {k: view[k] for k in got}, f"the view settings weren't all applied: {got}")
            check(saved.get("columnOrder", [])[:2] == ["author", "title"], f"the column order: {saved.get('columnOrder')}")
        finally:
            ctx.close()
    test("BACKUP-015", "in an empty browser all the view settings are applied — a selected folder the backup doesn't "
         "have falls back to All Books", all_view_settings_in_an_empty_browser)

    def kept_lists_wait_for_their_books():
        # the backup has no Book Lists and lacks two of Read Next's books: the list here is kept, its two entries wait
        gone = ("TST0000003", "TST0000020")

        def edit(d):
            d["organization"].pop("bookLists")
            d["books"]["items"] = [b for b in d["books"]["items"] if b["asin"] not in gone]
            for f in d["organization"]["folders"]:     # (a file true to itself: its folders don't name them either)
                f["bookIds"] = [x for x in f["bookIds"] if x not in gone]
        n0 = len(app.console)
        app.restore(fixture_without(edit))
        app.wait_console(AFTER_CHECK, APP_TIMEOUT_MS // 1000, since=n0)
        lists = app.settled(SAVED_LISTS)
        check({"TST0000003", "TST0000020"} <= set(lists.get("Read Next", [])), f"the kept list's entries were dropped: {lists}")
        check(app.left_count("Read Next") == 1, f"Read Next shows {app.left_count('Read Next')} — its one book here")
    test("BACKUP-016", "a Book List kept over books the backup replaces: entries for books it didn't bring wait, not shown",
         kept_lists_wait_for_their_books)

    # 7.40.0 (TODO #042 "Restore checks every book, folder and list inside a backup — skip a bad one and say so"; Ron,
    # 2026-12-29, decided item 1). Measured before the fix (plan-restore-whole.md §2): a book with no ID went through the
    # check and the one book save then stopped part-way — the books before it kept, the rest lost (TODO #020's bug).
    STORE_IDS = """() => new Promise((resolve, reject) => {
        const r = indexedDB.open('ReaderWranglerDB');
        r.onerror = () => reject(r.error);
        r.onsuccess = () => { const q = r.result.transaction(['books']).objectStore('books').getAll();
            q.onsuccess = () => { r.result.close(); resolve(q.result.map(b => b.id)); }; q.onerror = () => reject(q.error); };
    })"""

    def a_book_with_no_id_is_skipped():
        with open(FIXTURE, encoding="utf-8") as f:
            title = json.load(f)["books"]["items"][9]["title"]
        path = fixture_without(lambda d: d["books"]["items"][9].pop("asin"))
        n0 = len(app.console)
        text = app.restore(path)
        check("22 books restored" in text, "the other 22 weren't restored: " + text)
        check(f"Skipped 1 book that had no ID: “{title}”." in text, "the receipt doesn't name the skipped book: " + text)
        app.wait_console(AFTER_CHECK, APP_TIMEOUT_MS // 1000, since=n0)
        ids = app.page.evaluate(STORE_IDS)
        check(len(ids) == 22 and all(ids), f"the book store holds {len(ids)} books (22 expected, each with its ID)")
        check(app.console_matching(r"^warning · BACKUP-13 · Restore skipped 1 item inside the backup", n0),
              "no BACKUP-13 line in the log (Help → Diagnostics)")
        errors = [x for t, x in app.console[n0:] if t == "error"]
        check(not errors, "the restore logged an error: " + str(errors))
    test("BACKUP-017", "a backup with one book that has no ID: the other 22 are restored, the receipt names it, the book "
         "store holds 22 (it stopped part-way before)", a_book_with_no_id_is_skipped)

    def a_broken_list_and_search_dont_refuse_the_file():
        def edit(d):
            d["books"]["items"].insert(2, None)
            d["organization"]["bookLists"][0]["bookIds"] = "not a list"
            d["organization"]["savedSearches"][0].pop("position")
        n0 = len(app.console)
        text = app.restore(fixture_without(edit))
        check("23 books restored" in text, "the backup was refused or cut short: " + text)
        check("Skipped 1 Book List that couldn't be read: “Read Next”." in text and "Skipped 1 book that couldn't be read." in text,
              "the receipt doesn't say what was skipped: " + text)
        app.wait_console(AFTER_CHECK, APP_TIMEOUT_MS // 1000, since=n0)
        positions = app.settled("""() => (JSON.parse(localStorage.getItem('readerwrangler-state')).organization.savedSearches || [])
                                          .map(s => s.position)""")
        check(len(positions) == 2 and all(isinstance(p, (int, float)) for p in positions),
              f"a Search's position isn't a number: {positions}")
    test("BACKUP-018", "a null book, a Book List whose list isn't a list and a Search with no position: the file restores "
         "(it was refused, or every position became NaN), and says what it skipped", a_broken_list_and_search_dont_refuse_the_file)

done()
