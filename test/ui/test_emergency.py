# Screen test: when the app can't open — the "Something went wrong" screen offers Copy diagnostics and Report this problem;
# a download that failed says so and offers no reset; an app that broke offers "Save my data to a file first" above Reset.
# tags: report, emergency, diagnostics, backup, tier 2
# covers: readerwrangler.html, reportProblem.js, logkit/logger.js, saveMyData.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# TODO "The 'Something went wrong' screen: when the app didn't load, say so — never recommend a reset" (id
# 20261125-1431). Decided (Ron + Claude, 2026-11-22): (1) a script failed to load → "ReaderWrangler couldn't load —
# check your connection and reload", with no reset button; (2) the app really broke → "Save my data to a file first"
# above Reset — a small page script that writes out the saved items and the book store, needing no app. Told apart by
# the page's own record from its first line (readerwrangler.html): a script that didn't download, or an app whose code
# never arrived, is "couldn't load"; code that arrived and then stopped with an error is "broke". The file is not a
# backup — Restore Backup refuses it (EMERG-011) — and never carries the Cloud Sync credentials.
#
# TODO "When the app can't open: Copy diagnostics and Report this problem, right there" (id 20261111-1104a). Decided
# (Ron + Claude, 2026-11-11): the emergency screen gets a Copy diagnostics button and Report this problem (the shared
# helper, reportProblem.js: copy, then Email us / Report on GitHub — Ron, 2026-11-12); NOT on its "Erase and Reset"
# confirmation — one place, offered before anyone reaches the reset. The logging module loads first and survives a
# failed app, so the copy has the kept log; it also carries the build line and the error that stopped the load.
#
# The load is made to fail ON PURPOSE (rw.py open_broken_app: the app's code is answered with a syntax error, as
# 7.27.1's screenshots did). Nothing real is opened: window.open and the clipboard are recorders (rw.py stub_outside).
import json
import os
import re
import sys
import tempfile
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import FIXTURE, LIMIT_MS, ROOT, App    # noqa: E402

COPIED = "Diagnostics copied — paste them into your message to us."
REFUSED = "Diagnostics couldn't be copied — the browser refused the clipboard."
SAVE = "Save my data to a file first"
COULDNT = "ReaderWrangler couldn't load"
CHECK = "Check your connection and reload."
FILE_NAME = r"readerwrangler-saved-data-\d{4}-\d\d-\d\d \d\d\.\d\d\.json"
# The file window is the computer's own, which the driver can't answer — a stand-in takes its place (the one
# saveMyData.js calls, as test_reset_save_backup.py does for Save Backup): it keeps what's written, or answers
# "cancelled" as a person closing the window does.
PICKER = """(mode) => {
    window._savedFiles = window._savedFiles || [];
    window.showSaveFilePicker = async (opts) => {
        if (mode === 'cancel') throw new DOMException('The user aborted a request.', 'AbortError');
        return { name: opts.suggestedName, createWritable: async () => {
            const parts = [];
            return { write: async (b) => { parts.push(b); },
                     close: async () => { window._savedFiles.push(await new Blob(parts).text()); } };
        } };
    };
}"""
RAW_BOOKS = """() => new Promise((resolve, reject) => {
    const r = indexedDB.open('ReaderWranglerDB');
    r.onerror = () => reject(r.error);
    r.onsuccess = () => { const q = r.result.transaction(['books']).objectStore('books').getAll();
                          q.onsuccess = () => { r.result.close(); resolve(JSON.stringify(q.result)); }; };
})"""

with App() as app:
    app.restore(FIXTURE)             # books and folders in this browser, for "Save my data" to save
    page, log = app.open_broken_app()
    app.stub_outside(page)
    screen = page.locator("#splash")

    def button(name, where=None):
        return (where or screen).get_by_role("button", name=name, exact=True)

    def report_box():
        return page.locator('[role="dialog"]', has=page.get_by_text("Report a problem", exact=True))

    def offered_before_reset():
        for name in ("Copy diagnostics", "Report this problem"):
            check(button(name).count() == 1, f"the emergency screen has no {name} button")
            app.hover(button(name))   # refuses a covered or zero-size button
        reset_top = button("Reset App").bounding_box()["y"]
        for name in ("Copy diagnostics", "Report this problem"):
            check(button(name).bounding_box()["y"] < reset_top, f"{name} isn't above Reset App (offered before the reset)")
    test("EMERG-001", "the emergency screen offers Copy diagnostics and Report this problem, above Reset App",
         offered_before_reset)

    def copy_has_build_and_error():
        app.click_reachable(button("Copy diagnostics"))
        screen.get_by_text(COPIED).wait_for(timeout=LIMIT_MS)
        copied = app.copied(page)
        check(len(copied) == 1, f"{len(copied)} copies, should be 1")
        text = copied[0]
        check(text.startswith("ReaderWrangler diagnostics"), f"not the diagnostics: {text[:120]!r}")
        check(re.search(r"^Desktop app didn't open \(page \d+\.\d+\.\d+", text, re.M), f"no build line: {text[:400]!r}")
        check(re.search(r"^Load error: .*SyntaxError", text, re.M), f"no load error line: {text[:400]!r}")
        check(re.search(r"error · UI-03 · Uncaught error: .*readerwrangler\.js", text), "the kept log's record of the error isn't in it")
    test("EMERG-002", "Copy diagnostics copies the build line, the error that stopped the load and the kept log — and says so",
         copy_has_build_and_error)

    def report_flow():
        n0 = len(app.copied(page))
        app.click_reachable(button("Report this problem"))
        report_box().wait_for(timeout=LIMIT_MS)
        report_box().get_by_text(COPIED).wait_for(timeout=LIMIT_MS)
        check(len(app.copied(page)) == n0 + 1, "Report this problem didn't copy the diagnostics first")
        o0 = len(app.opened(page))
        app.click_reachable(button("Email us", report_box()))
        url = app.opened(page)[o0][0]
        q = parse_qs(urlsplit(url).query)
        check(url.startswith("mailto:contact@readerwrangler.com?") and set(q) == {"subject"}
              and re.fullmatch(r"ReaderWrangler problem report \(\d+\.\d+\.\d+\S*\)", q["subject"][0]),
              f"not an email to us with only a subject: {url}")
        app.click_reachable(button("Report on GitHub", report_box()))
        opened = app.opened(page)[o0 + 1:]
        check(opened and opened[0][0] == "https://github.com/Ron-L/ReaderWrangler/issues/new" and opened[0][1:2] == ["_blank"],
              f"not a new GitHub issue in a new tab: {opened}")
        check(report_box().is_visible(), "the box closed after a choice — its address and reminder are gone")
        page.keyboard.press("Escape")
        report_box().wait_for(state="detached", timeout=LIMIT_MS)
        app.click_reachable(button("Report this problem"))
        report_box().wait_for(timeout=LIMIT_MS)
        app.click_reachable(button("Close", report_box()))
        report_box().wait_for(state="detached", timeout=LIMIT_MS)
    test("EMERG-003", "Report this problem copies, then offers Email us / Report on GitHub; Esc and Close close the box",
         report_flow)

    def refused():
        app.stub_outside(page, refuse_clipboard=True)
        app.click_reachable(button("Copy diagnostics"))
        screen.get_by_text(REFUSED).wait_for(timeout=LIMIT_MS)
        app.click_reachable(button("Report this problem"))
        report_box().get_by_text(REFUSED).wait_for(timeout=LIMIT_MS)
        for name in ("Email us", "Report on GitHub"):
            check(button(name, report_box()).is_enabled(), f"{name} isn't offered when the copy was refused")
        app.click_reachable(button("Close", report_box()))
        report_box().wait_for(state="detached", timeout=LIMIT_MS)
        app.stub_outside(page, refuse_clipboard=False)
    test("EMERG-004", "a refused clipboard is said plainly — on the screen and in the box — and the choice is still offered",
         refused)

    def not_on_the_confirmation():
        app.click_reachable(button("Reset App"))
        confirm = page.locator("#emergencyConfirm")
        confirm.wait_for(timeout=LIMIT_MS)
        check(confirm.get_by_role("button", name="Erase and Reset", exact=True).count() == 1, "not the reset's confirmation")
        for name in ("Copy diagnostics", "Report this problem"):
            check(confirm.get_by_role("button", name=name, exact=True).count() == 0, f"{name} is on the Erase and Reset box")
        button("Cancel", confirm).click()
        confirm.wait_for(state="detached", timeout=LIMIT_MS)
    test("EMERG-005", "the 'Erase and Reset' confirmation offers neither (one place, before the reset)", not_on_the_confirmation)

    # --- the app broke: "Save my data to a file first", above Reset (TODO 20261125-1431, item 2) ---------------------
    status = page.locator("#rwSaveMyData [role=status]")

    def save_offered_above_reset():
        check(button(SAVE).count() == 1, f"the screen has no {SAVE!r} button")
        app.hover(button(SAVE))   # refuses a covered or zero-size button
        check(button(SAVE).bounding_box()["y"] < button("Reset App").bounding_box()["y"], f"{SAVE!r} isn't above Reset App")
        check(button("Reload").count() == 1, "no Reload button")
        text = screen.inner_text()
        check("damaged data" not in text and "reset the app to fix" not in text,
              f"the screen still names damaged data as the cause, or a reset as the fix: {text[:300]!r}")
        check(COULDNT not in text, "the broken app's screen says it couldn't load")
    test("EMERG-007", f"an app that broke offers {SAVE!r} above Reset App — and no longer blames damaged data",
         save_offered_above_reset)

    saved = {}

    def saves_items_and_books():
        app.page.evaluate("() => localStorage.setItem('readerwrangler-relay', "
                          "JSON.stringify({channelId: 'test-channel-not-real', passphrase: 'test-pass-not-real'}))")
        try:
            page.evaluate(PICKER, "save")
            app.click_reachable(button(SAVE))
            status.get_by_text(re.compile(r"^✓ Saved: ")).wait_for(timeout=LIMIT_MS)
        finally:
            app.page.evaluate("() => localStorage.removeItem('readerwrangler-relay')")
        files = page.evaluate("() => window._savedFiles")
        check(len(files) == 1, f"{len(files)} files written, should be 1")
        f = json.loads(files[0])
        saved["text"] = files[0]
        books = json.loads(app.page.evaluate(RAW_BOOKS))
        check(len(books) > 0 and f["books"] == books, f"the file's books aren't the book store's: {len(f['books'])} vs {len(books)}")
        state = app.page.evaluate("() => localStorage.getItem('readerwrangler-state')")
        check(state and f["savedItems"].get("readerwrangler-state") == state, "the saved folders aren't in the file, as stored")
        check("readerwrangler-relay" not in f["savedItems"] and f["leftOut"] == ["readerwrangler-relay"],
              f"the Cloud Sync credentials aren't left out: {f['leftOut']}")
        check("test-pass-not-real" not in files[0], "the passphrase is in the file")
        check(f["savedFrom"] == 'the "Something went wrong" screen' and re.fullmatch(r"\d+\.\d+\.\d+\S*", f["page"] or ""),
              f"the file doesn't say where it came from: {f['savedFrom']!r}, {f['page']!r}")
        words = status.inner_text()
        check(re.fullmatch(rf"✓ Saved: {FILE_NAME} \({len(books)} books\)", words), f"the receipt: {words!r}")
    test("EMERG-008", f"{SAVE!r} saves one file: the saved items as stored and the book store's books — the Cloud Sync "
         "credentials left out — and says so", saves_items_and_books)

    def cancelled():
        page.evaluate(PICKER, "cancel")
        n0 = len(page.evaluate("() => window._savedFiles"))
        app.click_reachable(button(SAVE))
        status.get_by_text("Nothing was saved — the file window was closed.", exact=True).wait_for(timeout=LIMIT_MS)
        check(len(page.evaluate("() => window._savedFiles")) == n0, "a file was written")
    test("EMERG-009", "closing the file window saves nothing, and says so", cancelled)

    def downloaded():
        page.evaluate("() => { window.showSaveFilePicker = undefined; }")
        with page.expect_download(timeout=LIMIT_MS) as dl:
            app.click_reachable(button(SAVE))
        check(re.fullmatch(FILE_NAME, dl.value.suggested_filename), f"the download's name: {dl.value.suggested_filename!r}")
        with open(dl.value.path(), encoding="utf-8") as fh:
            f = json.load(fh)
        check(len(f["books"]) == len(json.loads(app.page.evaluate(RAW_BOOKS))), "the downloaded file doesn't hold the books")
        status.get_by_text(re.compile(r"^✓ Saved: ")).wait_for(timeout=LIMIT_MS)
    test("EMERG-010", "where the browser has no file window (Firefox, Safari), the same file is downloaded", downloaded)

    def restore_refuses_it():
        all_books = app.left_count("All Books")
        path = os.path.join(tempfile.mkdtemp(), "readerwrangler-saved-data-test.json")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(saved["text"])
        said = app.restore(path, expect="Not a Backup File")
        check("This is not a backup file." in said, f"Restore's refusal: {said!r}")
        check(app.left_count("All Books") == all_books, "the library changed")
    test("EMERG-011", "Restore Backup refuses the saved file (it isn't a backup, and the words say so) — nothing changes",
         restore_refuses_it)

    def nothing_else_wrong():
        crashes = [x for t, x in log if t == "crash"]
        errors = [x for t, x in log if t == "error" and "UI-03" not in x]   # UI-03: the logger's record of that one crash
        check(len(crashes) == 1, f"one crash expected — the broken load's own — got {len(crashes)}: {crashes}")
        check(not errors, f"other errors: {errors}")
    test("EMERG-006", "nothing else goes wrong on the emergency screen (the broken load's own error excepted)",
         nothing_else_wrong)
    page.close()

    # --- a browser with nothing saved: the file holds no books, and the book store isn't made ---------------------------
    def empty_browser():
        ctx2 = app.browser.new_context()
        try:
            ctx2.route(lambda u: "goatcounter" in u or "gc.zgo.at" in u, lambda r: r.fulfill(status=204, body=""))
            p2, _ = app.open_broken_app(ctx=ctx2)
            p2.evaluate(PICKER, "save")
            app.click_reachable(p2.get_by_role("button", name=SAVE, exact=True))
            p2.locator("#rwSaveMyData [role=status]").get_by_text(re.compile(r"^✓ Saved: .* \(0 books\)$")).wait_for(timeout=LIMIT_MS)
            f = json.loads(p2.evaluate("() => window._savedFiles[0]"))
            check(f["books"] == [] and f["bookStoreProblem"] is None, f"books {len(f['books'])}, problem {f['bookStoreProblem']!r}")
            # the app makes its book store only when the database is new — so it must still be new
            new = p2.evaluate("""() => new Promise((resolve, reject) => {
                let upgraded = false;
                const r = indexedDB.open('ReaderWranglerDB', 1);
                r.onupgradeneeded = () => { upgraded = true; };
                r.onsuccess = () => { r.result.close(); resolve(upgraded); };
                r.onerror = () => reject(r.error);
            })""")
            check(new, "saving made the book store — the app could never make its own")
        finally:
            ctx2.close()
    test("EMERG-012", "in a browser with nothing saved, the file holds no books and the book store is NOT made (the app "
         "makes it only when it's new)", empty_browser)

    # --- a script didn't download: "couldn't load", no reset (TODO 20261125-1431, item 1) --------------------------------
    def couldnt_load(how, wait_until="load"):
        p, _ = app.open_broken_app(route=how, expect=COULDNT, wait_until=wait_until)
        try:
            text = p.locator("#splash").inner_text()
            check(CHECK in text, f"the screen doesn't say {CHECK!r}: {text[:300]!r}")
            for name in ("Reset App", SAVE):
                check(p.get_by_role("button", name=name, exact=True).count() == 0, f"the screen offers {name!r}")
            check("Something went wrong" not in text and "damaged data" not in text, f"it blames the app or the data: {text[:300]!r}")
            for name in ("Reload", "Copy diagnostics", "Report this problem"):
                check(p.get_by_role("button", name=name, exact=True).count() == 1, f"no {name!r} button")
            with p.expect_navigation(wait_until="commit", timeout=LIMIT_MS):
                p.get_by_role("button", name="Reload", exact=True).click()
        finally:
            p.unroute_all(behavior="ignoreErrors")   # a request held on purpose (EMERG-015) is let go quietly
            p.close()

    test("EMERG-013", "the app's own code refused (a dropped download) → 'couldn't load — check your connection and "
         "reload', with Reload and no reset",
         lambda: couldnt_load((lambda u: "/dist/readerwrangler.js" in u, lambda r: r.abort("failed"))))
    # ("failed", not "blockedbyclient": Playwright names that one ERR_BLOCKED_BY_CLIENT.Inspector, which the driver
    # can't tell from the network's own trouble)
    test("EMERG-014", "React refused at the library site → the same — its 'React is not defined' isn't taken for a "
         "broken app", lambda: couldnt_load((lambda u: "unpkg.com/react@" in u, lambda r: r.abort("failed"))))
    test("EMERG-015", "the app's code never arrives (a download that hangs) → the same",
         lambda: couldnt_load((lambda u: "/dist/readerwrangler.js" in u, lambda r: None), wait_until="domcontentloaded"))
    # (found on the way: the page's own first log line threw without the logging kit, so the app was never asked for)
    test("EMERG-016", "the logging kit refused → the same (the start screen no longer stays up for good)",
         lambda: couldnt_load((lambda u: "/logkit/logger.js" in u, lambda r: r.abort("failed"))))
    # (found on the way: the app stopped the screen's timer at the TOP of its code, so a script that failed later — the
    # book store's, here — or a crash while it first drew left a blank page for good; it now stops it once it has drawn)
    test("EMERG-018", "the book store's script refused → the same (was a blank page for good)",
         lambda: couldnt_load((lambda u: "/storage.js" in u, lambda r: r.abort("failed"))))

    def crash_while_drawing():
        src = open(os.path.join(ROOT, "dist", "readerwrangler.js"), encoding="utf-8").read()
        needle = "ReactDOM.render(/*#__PURE__*/React.createElement(ReaderWrangler, null)"
        check(needle in src, "the built app's first drawing line wasn't found — this test's setup is out of date")
        src = src.replace(needle, "ReactDOM.render(React.createElement(function Broken() { throw new Error('broken on "
                                  "purpose (screen test)'); }, null)")
        p, plog = app.open_broken_app(route=(lambda u: "/dist/readerwrangler.js" in u,
                                             lambda r: r.fulfill(status=200, content_type="application/javascript", body=src)))
        try:
            for name in ("Reload", SAVE, "Reset App"):
                check(p.get_by_role("button", name=name, exact=True).count() == 1, f"no {name!r} button")
            check(COULDNT not in p.locator("#splash").inner_text(), "it says it couldn't load")
            check(any("broken on purpose" in x for t, x in plog if t == "crash"), "the crash wasn't the planted one")
        finally:
            p.close()
    test("EMERG-017", "a crash while the app first draws itself → 'Something went wrong' with Save my data and Reset "
         "(was a blank page for good)", crash_while_drawing)

done()
