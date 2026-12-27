# Screen test: Save Backup writes the one writer's file — read from storage, never the screen — and it restores whole.
# tags: backup, restore, storage, tier 2
# covers: readerwrangler.js, backupWriter.js, backupCheck.js, uiHelpers.js, storage.js, readerwrangler.html
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# TODO #206 "One backup writer: Save Backup and the cloud copy built by the same code" (sprint 16 — plan-206.md step B;
# the design docs/design/BACKUP-MARKERS.md §2, §5): Save Backup had its own builder, and it already differed from the cloud
# copy's. Now it saves what backupWriter.js buildBackup writes from readStoredLibrary(): "3.0", all 12 view settings, no
# hiddenInstances, the key's section last; a demo file says "demo": true and is named "… (demo).json"; a file with a part
# that couldn't be read is named "… (incomplete).json" and its receipt names exactly what's missing (Ron, 2026-12-24).
# Round trip (the task's item 6): a Save Backup restored in a fresh browser gives the same folders, Book Lists, Searches,
# tags and books.
#
# The save's file window is the computer's own, which the driver can't answer — a stand-in takes its place
# (window.showSaveFilePicker, the one the writer calls), as test_reset_save_backup.py does.
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import AFTER_CHECK, APP_TIMEOUT_MS, FIXTURE, LIMIT_S, ROOT, App   # noqa: E402

DEMO = os.path.join(ROOT, "readerwrangler-demo-library.json")      # the published Demo Library ("demo": true)

PICKER = """() => {
    window._saved = [];
    window.showSaveFilePicker = async (opts) => ({ name: opts.suggestedName, createWritable: async () => {
        const parts = [];
        return { write: async (b) => { parts.push(b); },
                 close: async () => { window._saved.push({ name: opts.suggestedName, text: await new Blob(parts).text(),
                                                           types: opts.types }); } };
    } });
}"""
VIEW_SETTINGS = ['selectedFolderId', 'explorerView', 'explorerSort', 'explorerCoverCols', 'leftPaneWidth',
                 'folderSortSettings', 'folderListSort', 'visibleColumns', 'columnWidths', 'columnOrder', 'explorerGroupOn',
                 'sectionsCollapsed']
NAME = r"readerwrangler-backup-\d{4}-\d\d-\d\d \d\d\.\d\d"
LIBRARY_JS = """() => ({
    folders: window.folders.map(f => [f.id, f.name, f.parentId || null, (f.bookIds || []).slice().sort()]).sort(),
    bookLists: JSON.parse(localStorage.getItem('readerwrangler-state')).organization.bookLists
        .map(l => [l.id, l.name, (l.bookIds || []).slice().sort()]).sort(),
    searches: JSON.parse(localStorage.getItem('readerwrangler-state')).organization.savedSearches.map(s => [s.id, s.name]).sort(),
    tags: Object.keys(JSON.parse(localStorage.getItem('readerwrangler-state')).organization.tagRegistry || {}).sort(),
    books: window.books.map(b => [b.id, b.title, (b.tags || []).slice().sort(), b.userNote || '', b.myRating || 0]).sort(),
})"""


def since(app, n0, pattern):
    return [x for _, x in app.console[n0:] if re.search(pattern, x)]


def save_backup(app):
    """File → Save Backup… with the stand-in file window; returns the file saved (its name, its JSON)."""
    page = app.page
    page.evaluate(PICKER)
    n0 = len(app.console)
    app.menu("File", "Save Backup").click()
    app.wait_console(r"^(info|warning) · BACKUP(-09)? · (Backup saved —|Saved an incomplete backup)", LIMIT_S, since=n0)
    saved = page.evaluate("() => window._saved")
    check(len(saved) == 1, f"{len(saved)} files written, should be 1")
    return saved[-1]["name"], json.loads(saved[-1]["text"]), n0


with App() as app:
    page = app.page
    n0 = len(app.console)
    app.restore(FIXTURE)
    app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
    here = page.evaluate(LIBRARY_JS)
    keep = {}

    def the_writers_file():
        name, f, n0 = save_backup(app)
        keep["name"], keep["file"] = name, f
        check(re.fullmatch(NAME + r"\.json", name), f"the file's name: {name!r}")
        check(f.get("schemaVersion") == "3.0", f"the file says {f.get('schemaVersion')!r}, not \"3.0\"")
        check(f.get("isBackup") is True and "demo" not in f, "not an ordinary backup")
        es = f["organization"].get("explorerSettings") or {}
        check(sorted(es) == sorted(VIEW_SETTINGS), f"not all 12 view settings: {sorted(es)}")
        check("hiddenInstances" not in f["organization"], "hiddenInstances is still written")
        check(len(f["books"]["items"]) == 23, f"{len(f['books']['items'])} books in the file")
        check(list(f)[-1] in ("relay", "collections"), f"the file's last section: {list(f)[-1]}")
        check(f["books"]["fetcherVersion"] == "app-export", "the books aren't stamped as Save Backup's")
        check(since(app, n0, r"^info · BACKUP · Backup saved — 23 books, [\d.]+ MB → " + NAME + r"\.json$"),
              "no receipt naming the books and the file")
        check(not since(app, n0, r"BACKUP-08"), "Save Backup refused")
        check(page.locator(".rw-imperative-overlay").count() == 0, "the save's progress box is still up")
    test("SAVEBK-001", 'Save Backup writes the one writer\'s file: "3.0", all 12 view settings, no hiddenInstances — and '
         "says so in its receipt", the_writers_file)

    def round_trip():
        path = os.path.join(tempfile.mkdtemp(prefix="rw-test-save-backup-"), keep["name"])
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(keep["file"], fh)
        ctx = app.browser.new_context(viewport={"width": 1400, "height": 900})
        ctx.add_init_script("localStorage.setItem('readerwrangler-log-detail', 'on')")   # its After-Import line (debug)
        main = app.page
        try:
            p = ctx.new_page()
            p.on("console", app._record_console)
            p.goto(f"http://localhost:{app.port}/readerwrangler.html", timeout=APP_TIMEOUT_MS)
            p.wait_for_selector("#splash", state="detached", timeout=APP_TIMEOUT_MS)
            app.page = p
            n0 = len(app.console)
            app.restore(path)
            app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
            there = p.evaluate(LIBRARY_JS)
            for part in ("folders", "bookLists", "searches", "tags", "books"):
                check(there[part] == here[part], f"the {part} restored in a fresh browser differ from the ones saved")
        finally:
            app.page = main
            ctx.close()
    test("SAVEBK-002", "Save Backup → Restore in a fresh browser: the same folders, Book Lists, Searches, tags and books",
         round_trip)

    def demo_file():
        n0 = len(app.console)
        app.restore(DEMO)
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
        name, f, n0 = save_backup(app)
        check(re.fullmatch(NAME + r" \(demo\)\.json", name), f"the demo's file name: {name!r}")
        check(list(f)[0] == "demo" and f["demo"] is True, f"the file doesn't start with \"demo\": true: {list(f)[:2]}")
        check(not (f.get("relay") or {}).get("channelId"), "a demo file holds a key")
    test("SAVEBK-003", 'with the Demo Library loaded the file starts "demo": true, holds no key, and is named "… (demo).json"',
         demo_file)

    def incomplete_file():
        app.expect("BACKUP-09")     # the incomplete receipt is a warning, on purpose
        # the saved view settings made unreadable: the file says they couldn't be read, and so do its name and receipt
        page.evaluate("() => localStorage.setItem('readerwrangler-explorer', '{damaged')")
        name, f, n0 = save_backup(app)
        check(re.fullmatch(NAME + r" \(demo, incomplete\)\.json", name), f"the file name: {name!r}")
        check(f["organization"]["explorerSettings"] == {"missing": True, "why": "couldn't be read"},
              f"the view settings aren't marked missing: {f['organization'].get('explorerSettings')}")
        check(since(app, n0, r"^warning · BACKUP-09 · Saved an incomplete backup — your view settings couldn't be read, "
                             r"so they aren't in it\. → " + NAME + r" \(demo, incomplete\)\.json$"),
              "the receipt doesn't name what's missing: " + str(app.console[n0:][-5:]))
    test("SAVEBK-004", 'a part that couldn\'t be read: the file marks it, is named "… (incomplete).json", and the receipt '
         "names exactly what's missing", incomplete_file)

    def back_up_first_tells_the_truth():
        # the Restore question open over a library with books (the demo, from SAVEBK-003): its [Back up current first…]
        with page.expect_file_chooser() as fc:
            app.menu("File", "Restore Backup").click()
        fc.value.set_files(FIXTURE)
        button = page.get_by_role("button", name="Back up current first…", exact=True)
        button.wait_for(timeout=LIMIT_S * 1000)
        page.evaluate("""() => { window.showSaveFilePicker = async () => {
            throw new DOMException('The user aborted a request.', 'AbortError'); }; }""")
        n0 = len(app.console)
        button.click()
        app.wait_console(r"^info · BACKUP · Backup cancelled — nothing saved", LIMIT_S, since=n0)
        page.evaluate("0")
        check(not since(app, n0, r"Current state backed up"), "the cancelled save still says 'Current state backed up'")
        check(button.is_visible(), "the Restore question closed after the save")
        page.get_by_role("button", name="Cancel", exact=True).click()
        button.wait_for(state="detached", timeout=LIMIT_S * 1000)
    test("SAVEBK-006", "the Restore question's [Back up current first…], its file window closed: only \"Backup cancelled — "
         "nothing saved\", never \"Current state backed up\"; the question stays open", back_up_first_tells_the_truth)

    test("SAVEBK-005", "no unexpected console messages (SAVEBK-004's incomplete receipt excepted)",
         lambda: check(not [x for x in app.unexpected_console() if "BACKUP-09" not in x and "STORE-13" not in x],
                       [x for x in app.unexpected_console() if "BACKUP-09" not in x and "STORE-13" not in x]))

def download_names_it_too():
    # (Ron, 2026-12-27) no file window (Firefox, Safari): the download is named from what was read too, and starts inside
    # the click's permission. The book store refused here, so the name says incomplete.
    with App() as app2:
        p = app2.page
        app2.restore(FIXTURE)
        app2.expect("BACKUP-09")
        p.evaluate("""() => { window.showSaveFilePicker = undefined; window._downloads = [];
            const click = HTMLAnchorElement.prototype.click;
            HTMLAnchorElement.prototype.click = function () {
                if (this.download) window._downloads.push({ name: this.download,
                    active: navigator.userActivation ? navigator.userActivation.isActive : null });
                return click.call(this); };
            indexedDB.open = () => { throw new Error('the book store refused to open (screen test)'); }; }""")
        with p.expect_download(timeout=LIMIT_S * 1000):
            app2.menu("File", "Save Backup").click()
        d = p.evaluate("() => window._downloads[0]")
        check(re.fullmatch(NAME + r" \(incomplete\)\.json", d["name"]), f"the download's name: {d['name']!r}")
        check(d["active"] is not False, "the download started after the click's permission ran out")


test("SAVEBK-007", "with no file window, the download is named from what was read — a book store that can't be read "
     "makes it '… (incomplete).json' — and starts inside the click's permission", download_names_it_too)

done()
