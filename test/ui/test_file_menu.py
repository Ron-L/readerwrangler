# Screen test: File menu items greyed out with an empty library say why (Law 16).
# tags: menus, backup, tier 2
# covers: readerwrangler.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# 2026-11-12 (sprint 2, found building the Reset App box's Save Backup… button): File → Save Backup… and File → Save
# Spreadsheet (CSV)… were greyed out with an empty library and said nothing about why — the Reset App box's own Save
# Backup… button already did ("Your library is empty — there are no books to back up"). A disabled item keeps its place
# and says why (PRINCIPLES Law 16).
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import FIXTURE, LIMIT_MS, App    # noqa: E402

EMPTY = re.compile(r"^Your library is empty — there are no books to ")

with App() as app:
    page = app.page

    def item(name):
        return app.menu("File", name)

    def greyed_saying_why():
        for name in ("Save Backup…", "Save Spreadsheet (CSV)…"):
            it = item(name)
            check(it.is_disabled(), f"File → {name} isn't greyed out with an empty library")
            title = it.get_attribute("title") or ""
            check(EMPTY.search(title), f"File → {name} doesn't say why it's greyed out: {title!r}")
            page.keyboard.press("Escape")
    test("FILEMENU-001", "with an empty library, File → Save Backup… and Save Spreadsheet (CSV)… are greyed out, saying why",
         greyed_saying_why)

    def same_words_as_reset_box():
        backup_title = item("Save Backup…").get_attribute("title")
        page.keyboard.press("Escape")
        app.menu("Tools", "Reset App").click()
        box = page.locator('[role="dialog"]', has=page.locator("#modal-reset-confirm"))
        box.wait_for(timeout=LIMIT_MS)
        check(box.get_by_role("button", name="Save Backup…", exact=True).get_attribute("title") == backup_title,
              "the Reset App box's Save Backup… and File → Save Backup… say different things")
        box.get_by_role("button", name="Cancel", exact=True).click()
        box.wait_for(state="detached", timeout=LIMIT_MS)
    test("FILEMENU-002", "File → Save Backup… says the same as the Reset App box's Save Backup… (one sentence)",
         same_words_as_reset_box)

    def with_books():
        app.restore(FIXTURE)
        backup, sheet = item("Save Backup…"), None
        check(backup.is_enabled(), "Save Backup… is greyed out with books")
        check(not EMPTY.search(backup.get_attribute("title") or ""), "Save Backup… still says the library is empty")
        page.keyboard.press("Escape")
        sheet = item("Save Spreadsheet (CSV)…")
        check(sheet.is_enabled(), "Save Spreadsheet is greyed out with books")
        check((sheet.get_attribute("title") or "").startswith("Your library as a spreadsheet file (CSV)"),
              f"Save Spreadsheet lost its description: {sheet.get_attribute('title')!r}")
        page.keyboard.press("Escape")
    test("FILEMENU-003", "with books, both are offered, and Save Spreadsheet keeps its description", with_books)

    # #206 step F (plan-206.md; #018's found item 2, Law 22): Save as Spreadsheet saves through the one picker-first save
    # (backupWriter.js saveFile) — its content and words unchanged. The file window is the computer's own: a stand-in.
    def spreadsheet_on_the_one_save():
        page.evaluate("""() => { window._saved = [];
            window.showSaveFilePicker = async (opts) => ({ name: opts.suggestedName, createWritable: async () => { const parts = [];
                return { write: async (b) => { parts.push(b); }, close: async () => { const blob = new Blob(parts);
                    window._saved.push({ name: opts.suggestedName, types: opts.types, type: parts[0] && parts[0].type,
                                         bytes: [...new Uint8Array(await blob.arrayBuffer())].slice(0, 3),
                                         text: await blob.text() }); } }; } }); }""")
        n0 = len(app.console)
        item("Save Spreadsheet (CSV)…").click()
        app.wait_console(r"^info · BACKUP · Spreadsheet saved — ", LIMIT_MS // 1000, since=n0)
        f = page.evaluate("() => window._saved[0]")
        check(re.fullmatch(r"readerwrangler-library-\d{4}-\d\d-\d\d\.csv", f["name"]), f"the file's name: {f['name']!r}")
        check(f["types"] == [{"description": "Spreadsheet (CSV)", "accept": {"text/csv": [".csv"]}}],
              f"the file window doesn't offer a spreadsheet: {f['types']}")
        check(f["type"] == "text/csv;charset=utf-8", f"the file's type: {f['type']!r}")
        check(f["bytes"] == [0xEF, 0xBB, 0xBF], "no BOM at the start (Excel needs it to read UTF-8)")
        lines = f["text"].lstrip("﻿").split("\r\n")
        check(lines[0].startswith("ASIN,Title,Author,Series"), f"the header row: {lines[0][:60]!r}")
        kept = page.evaluate("() => window.books.filter(b => !b.isDeleted).length")   # (the Trash isn't in it, as before)
        check(len([x for x in lines[1:] if x]) == kept, f"{len([x for x in lines[1:] if x])} book rows, should be {kept}")
    test("FILEMENU-005", "Save as Spreadsheet saves a CSV through the one save: .csv offered, its BOM, its header and a "
         "row per book", spreadsheet_on_the_one_save)

    # 7.40.0 (TODO #044 "Restore from Cloud Sync"; Ron, 2026-12-29, decided item 2): File → Restore from Relay… sits beside
    # Restore Backup…, and where Cloud Sync isn't set up it keeps its place, greyed out, saying why (Law 16) — Import from
    # Relay's own reason. (With Cloud Sync, the item opens the cloud restore: test_restore_cloud.py RESTCLOUD-005…)
    def restore_from_relay_greyed():
        it = item("Restore from Relay…")
        check(it.is_disabled(), "File → Restore from Relay… isn't greyed out without Cloud Sync")
        title = it.get_attribute("title") or ""
        check(title == "Set up cloud sync first — File > Relay Setup", f"it doesn't say why: {title!r}")
        check(title == (page.get_by_role("button", name=re.compile("Import from Relay")).first.get_attribute("title") or ""),
              "Restore from Relay and Import from Relay give different reasons")
        items = page.locator('[role="menu"][aria-label="File"]').get_by_role("button").all_inner_texts()
        names = [re.sub(r"^\W+", "", x).strip() for x in items]
        at = names.index("Restore Backup…") if "Restore Backup…" in names else -1
        check(at >= 0 and names[at + 1:at + 2] == ["Restore from Relay…"], f"not beside Restore Backup…: {names}")
        page.keyboard.press("Escape")
    test("FILEMENU-006", "without Cloud Sync, File → Restore from Relay… is beside Restore Backup…, greyed out, saying why",
         restore_from_relay_greyed)

    test("FILEMENU-004", "no unexpected console messages",
         lambda: check(not app.unexpected_console(), app.unexpected_console()))

done()
