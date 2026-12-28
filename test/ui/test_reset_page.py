# Screen test: the reset page (reset.html) offers Copy diagnostics and Report this problem.
# tags: report, reset, diagnostics, tier 2
# covers: reset.html, reset.js, reportProblem.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# TODO "When the app can't open: Copy diagnostics and Report this problem, right there" (id 20261111-1104a), item 3:
# the reset page gets the same two as the emergency screen — it loads the logging module too, and it's where people
# land when the app won't open at all. Nothing real is opened: window.open and the clipboard are recorders
# (rw.py stub_outside).
import json
import os
import re
import sys
import tempfile
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import FIXTURE, LIMIT_MS, App    # noqa: E402

COPIED = "Diagnostics copied — paste them into your message to us."
REFUSED = "Diagnostics couldn't be copied — the browser refused the clipboard."
SAVE = "Save my data to a file first"
FIRST_LINE = "Use this page if ReaderWrangler won't open. You can save your data to a file first, then reset to start over."
# the file window is the computer's own: a stand-in that keeps what's written (as test_emergency.py)
PICKER = """() => { window._savedFiles = [];
    window.showSaveFilePicker = async (opts) => ({ name: opts.suggestedName, createWritable: async () => { const parts = [];
        return { write: async (b) => { parts.push(b); }, close: async () => {
            const dbs = indexedDB.databases ? (await indexedDB.databases()).map(d => d.name) : [];
            window._savedFiles.push({ name: opts.suggestedName, dbs, text: await new Blob(parts).text() }); } }; } }); }"""

with App() as app:
    app.restore(FIXTURE)             # books in this browser, for the save to save
    page, log = app.open_tab("reset.html", wait_for_app=False)
    page.get_by_text("Emergency Reset", exact=True).wait_for(timeout=LIMIT_MS)
    app.stub_outside(page)

    def button(name, where=None):
        return (where or page).get_by_role("button", name=name, exact=True)

    def report_box():
        return page.locator('[role="dialog"]', has=page.get_by_text("Report a problem", exact=True))

    def offered():
        for name in ("Copy diagnostics", "Report this problem"):
            check(button(name).count() == 1, f"the reset page has no {name} button")
            app.hover(button(name))   # refuses a covered or zero-size button
        reset_top = button("Reset App").bounding_box()["y"]
        for name in ("Copy diagnostics", "Report this problem"):
            check(button(name).bounding_box()["y"] < reset_top, f"{name} isn't above Reset App (offered before the reset)")
    test("RESETPG-001", "the reset page offers Copy diagnostics and Report this problem, above Reset App", offered)

    def copies():
        app.click_reachable(button("Copy diagnostics"))
        page.get_by_text(COPIED).wait_for(timeout=LIMIT_MS)
        copied = app.copied(page)
        check(len(copied) == 1, f"{len(copied)} copies, should be 1")
        text = copied[0]
        check(text.startswith("ReaderWrangler diagnostics"), f"not the diagnostics: {text[:120]!r}")
        check(re.search(r"^From the reset page", text, re.M), f"doesn't say where it came from: {text[:300]!r}")
        check("Page loaded — build" in text, "the kept log isn't in it (the app's own earlier loads are)")
    test("RESETPG-002", "Copy diagnostics copies the kept log, saying it came from the reset page — and says so", copies)

    def report_flow():
        app.click_reachable(button("Report this problem"))
        report_box().get_by_text(COPIED).wait_for(timeout=LIMIT_MS)
        o0 = len(app.opened(page))
        app.click_reachable(button("Email us", report_box()))
        url = app.opened(page)[o0][0]
        q = parse_qs(urlsplit(url).query)
        check(url.startswith("mailto:contact@readerwrangler.com?") and set(q) == {"subject"}
              and q["subject"][0] == "ReaderWrangler problem report", f"not an email to us with only a subject: {url}")
        app.click_reachable(button("Report on GitHub", report_box()))
        opened = app.opened(page)[o0 + 1:]
        check(opened and opened[0][0] == "https://github.com/Ron-L/ReaderWrangler/issues/new", f"not a new GitHub issue: {opened}")
        app.click_reachable(button("Close", report_box()))
        report_box().wait_for(state="detached", timeout=LIMIT_MS)
    test("RESETPG-003", "Report this problem copies, then Email us / Report on GitHub open what they say; Close closes",
         report_flow)

    def refused():
        app.stub_outside(page, refuse_clipboard=True)
        app.click_reachable(button("Copy diagnostics"))
        page.get_by_text(REFUSED).first.wait_for(timeout=LIMIT_MS)
        app.click_reachable(button("Report this problem"))
        report_box().get_by_text(REFUSED).wait_for(timeout=LIMIT_MS)
        check(button("Email us", report_box()).is_enabled() and button("Report on GitHub", report_box()).is_enabled(),
              "the choice isn't offered when the copy was refused")
        page.keyboard.press("Escape")
        report_box().wait_for(state="detached", timeout=LIMIT_MS)
    test("RESETPG-004", "a refused clipboard is said plainly and the choice is still offered; Esc closes the box", refused)

    # #018 (sprint 16; Ron, 2026-12-25): the reset page offers the one emergency save above Reset App
    def save_offered():
        check(FIRST_LINE in page.inner_text("body"), "the page's first line isn't the decided one")
        check(button(SAVE).count() == 1, f"the reset page has no {SAVE!r} button")
        app.hover(button(SAVE))   # refuses a covered or zero-size button
        check(button(SAVE).bounding_box()["y"] < button("Reset App").bounding_box()["y"], f"{SAVE!r} isn't above Reset App")
    test("RESETPG-006", f"the reset page says it can save first, and offers {SAVE!r}, above Reset App", save_offered)

    def saves_a_backup():
        page.evaluate(PICKER)
        app.click_reachable(button(SAVE))
        page.locator("#rwEmergencySave [role=status]").get_by_text(re.compile(r"^Saved: readerwrangler-backup-.* \(23 books\)\.$")).wait_for(timeout=LIMIT_MS)
        f = page.evaluate("() => window._savedFiles[0]")
        backup = json.loads(f["text"])
        check(backup["schemaVersion"] == "3.0" and backup["isBackup"] is True and len(backup["books"]["items"]) == 23,
              "the file isn't a whole backup")
        check(page.get_by_text("Emergency Reset", exact=True).count() == 1, "the save left the reset page (it only saves)")
        # Restore Backup opens it, in the app
        path = os.path.join(tempfile.mkdtemp(prefix="rw-test-resetpg-"), f["name"])
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(f["text"])
        text = app.restore(path)
        check("23 books restored" in text, f"Restore Backup didn't restore the saved file: {text!r}")
    test("RESETPG-007", f"{SAVE!r} saves a real backup, and Restore Backup restores it", saves_a_backup)

    def clean():
        bad = [f"{t}: {x}" for t, x in log if t in ("error", "crash") or (t == "warning" and "UI-06" not in x)]
        check(not bad, bad)
    test("RESETPG-005", "nothing goes wrong on the reset page (RESETPG-004's deliberate UI-06 excepted)", clean)

    def empty_browser():
        ctx2 = app.browser.new_context()
        try:
            p2 = ctx2.new_page()
            p2.goto(f"http://localhost:{app.port}/reset.html")
            p2.get_by_text("Emergency Reset", exact=True).wait_for(timeout=LIMIT_MS)
            p2.evaluate(PICKER)
            p2.get_by_role("button", name=SAVE, exact=True).click()
            p2.wait_for_function("() => window._savedFiles.length === 1", timeout=LIMIT_MS)
            f = p2.evaluate("() => window._savedFiles[0]")
            check("ReaderWranglerDB" not in f["dbs"], f"saving made the book store: {f['dbs']}")
        finally:
            ctx2.close()
    test("RESETPG-008", "in a browser with nothing saved, the reset page's save makes no book store", empty_browser)

    def writer_missing():
        p3 = app.ctx.new_page()
        try:
            p3.route(lambda u: "/backupWriter.js" in u, lambda r: r.abort("failed"))
            p3.goto(f"http://localhost:{app.port}/reset.html")
            p3.get_by_text("Emergency Reset", exact=True).wait_for(timeout=LIMIT_MS)
            b = p3.get_by_role("button", name=SAVE, exact=True)
            check(b.count() == 1 and b.is_disabled(), "without the writer the button isn't there, greyed out")
            check(p3.get_by_text("Saving a file isn't available on this page right now — reload it to try again.",
                                 exact=True).count() == 1, "it doesn't say why")
        finally:
            p3.close()
    test("RESETPG-009", "when a script the save needs didn't download, the button stays, greyed out, saying why",
         writer_missing)
    page.close()

done()
