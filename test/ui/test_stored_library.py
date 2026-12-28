# Screen test: the backup writer reads what this browser has STORED — never the screen — and only reads.
# tags: backup, storage, tier 2
# covers: backupWriter.js, uiHelpers.js, storage.js, readerwrangler.js, readerwrangler.html
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# 7.37.0 (TODO #043 "One backup writer…", build step 3 — docs/design/BACKUP-MARKERS-PLAN.md): readStoredLibrary()
# (backupWriter.js) reads the book store, the organization (through THE reading the start uses, uiHelpers.js
# readSavedOrganization) and the settings, for the one writer (buildBackup) — so a backup made after a start that failed
# is still whole (step 5 moves Save Backup onto it). It must never write: no database made in an empty browser (that
# would stop the app from making its own — EMERG-012's hazard), nothing saved. And storage must already hold a change
# made in the moment before (the design's "React runs effects before the next click" — settled here).
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import AFTER_CHECK, FIXTURE, LIMIT_S, App   # noqa: E402

SNAPSHOT_JS = """async () => {
    const items = {};
    for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); items[k] = localStorage.getItem(k); }
    const dbs = indexedDB.databases ? (await indexedDB.databases()).map(d => d.name + '@' + d.version).sort() : [];
    return { items, dbs };
}"""
READ_JS = """async () => { const s = await RWBackup.readStoredLibrary();
    return { books: s.books && s.books.map(b => ({ id: b.id, tags: b.tags || [] })), booksProblem: s.booksProblem,
             organization: s.organization, organizationProblem: s.organizationProblem, view: s.view, theme: s.theme,
             status: s.status, demo: s.demo, complete: backupMarkers(RWBackup.buildBackup(s)).complete }; }"""

with App() as app:
    page = app.page

    def empty_browser_stays_empty():
        # a browser that never opened ReaderWrangler: a page of the site with only the writer's stand-alone scripts
        ctx = app.browser.new_context()
        try:
            p = ctx.new_page()
            p.goto(f"http://localhost:{app.port}/robots.txt")
            for src in ("uiHelpers.js", "bookFields.js", "backupWriter.js"):
                p.add_script_tag(url=f"/{src}")
            before = p.evaluate(SNAPSHOT_JS)
            s = p.evaluate("""async () => { const s = await RWBackup.readStoredLibrary();
                return { books: s.books, problem: s.booksProblem, org: s.organization, orgProblem: s.organizationProblem }; }""")
            after = p.evaluate(SNAPSHOT_JS)
            check(s["books"] == [] and s["problem"] is None, f"an empty browser didn't read as no books: {s}")
            check(s["org"] == {"folders": [], "bookLists": [], "savedSearches": [], "tagRegistry": {}, "blankImageBooks": []}
                  and s["orgProblem"] is None, f"an empty browser didn't read as an empty organization: {s}")
            check(not any(d.startswith("ReaderWranglerDB") for d in after["dbs"]), f"reading made the database: {after['dbs']}")
            check(after == before, f"reading changed what the browser keeps: {before} → {after}")
        finally:
            ctx.close()
    test("STORED-001", "in an empty browser, reading makes nothing — no database, no saved item", empty_browser_stays_empty)

    n0 = len(app.console)
    app.restore(FIXTURE)
    app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)

    def storage_is_the_screen():
        before = page.evaluate(SNAPSHOT_JS)
        s = page.evaluate(READ_JS)
        after = page.evaluate(SNAPSHOT_JS)
        check(after == before, "reading changed what the browser keeps")
        screen = page.evaluate("""() => ({ folders: window.folders.map(f => [f.id, f.bookIds || []]),
                                           books: window.books.length })""")
        check(len(s["books"]) == screen["books"] == 23,
              f"the books read ({len(s['books'] or [])}) aren't the screen's ({screen['books']})")
        stored = [[f["id"], f.get("bookIds") or []] for f in s["organization"]["folders"]]
        check(stored == screen["folders"], f"the folders read aren't the screen's: {stored} vs {screen['folders']}")
        check(len(s["organization"]["bookLists"]) == 2, f"the Book Lists read: {s['organization']['bookLists']}")
        check(len(s["organization"]["savedSearches"]) == 2, "the Searches weren't read")
        check(s["view"] and "explorerView" in s["view"], f"the view settings weren't read: {s['view']}")
        check(s["complete"], "a backup built from what was read isn't complete")
    test("STORED-002", "after a Restore, what storage holds is what the screen shows — read without changing anything",
         storage_is_the_screen)

    def same_moment_folder():
        # one click on a folder's open/closed arrow, and the reading right after it — in the same moment, as a click on
        # Save Backup would follow it
        r = page.evaluate("""async () => {
            const before = (await RWBackup.readStoredLibrary()).organization.folders.map(f => [f.id, !!f.collapsed]);
            const arrow = [...document.querySelectorAll('span.cursor-pointer.w-4')].find(s => /^[▼▶]\\uFE0E?$/.test(s.textContent.trim()));   // 7.38.0: ▶ carries the text-style marker
            if (!arrow) return { none: true };
            arrow.click();
            const after = (await RWBackup.readStoredLibrary()).organization.folders.map(f => [f.id, !!f.collapsed]);
            return { before, after };
        }""")
        check(not r.get("none"), "no folder with an open/closed arrow on screen — the test needs one")
        if r.get("none"):
            return
        flipped = [a[0] for a, b in zip(r["before"], r["after"]) if a[1] != b[1]]
        check(len(flipped) == 1, f"the click's change isn't in storage at once (flipped: {flipped})")
    test("STORED-003", "a folder change made a moment before is already in storage when the reading follows",
         same_moment_folder)

    def same_moment_book():
        # a book save queued and not awaited — the reading waits for it (storage.js whenBooksSaved)
        tags = page.evaluate("""async () => {
            const b = window.books[0];
            saveBooksToIndexedDB(window.books.map(x => x.id === b.id ? { ...x, tags: [...(x.tags || []), 'same-moment'] } : x));
            const s = await RWBackup.readStoredLibrary();
            return s.books.find(x => x.id === b.id).tags;
        }""")
        check("same-moment" in tags, f"a book save queued a moment before isn't in the reading: {tags}")
    test("STORED-004", "a book save queued a moment before is in the reading (it waits for the saves already asked for)",
         same_moment_book)

done()
