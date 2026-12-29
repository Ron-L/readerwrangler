# Screen test: when the app can't open — the screen says whether it couldn't load or stopped with an error, and offers
# what fits: a download that failed offers Reload and no reset; an app that broke offers Reload, then [Save, reset and
# restore…]; both offer Copy diagnostics and Report this problem.
# tags: report, emergency, diagnostics, backup, tier 2
# covers: readerwrangler.html, reportProblem.js, logkit/logger.js, backupWriter.js, uiHelpers.js, readerwrangler.js, mobile.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# TODO #018 "The 'Something went wrong' screen: when the app didn't load, say so — never recommend a reset" (id
# 20261125-1431; sprint 16, plan-018.md). Decided (Ron + Claude, 2026-11-22): (1) a script failed to load → "ReaderWrangler
# couldn't load", check the connection and reload, with no reset; (2) the app really broke → save the data first. Ron's
# design at the sprint-16 check-in (2026-12-25, "Yes!"): ONE button, [Save, reset and restore…] — it saves a real backup
# (the one writer, backupWriter.js), erases only if that worked, and reopens the app to restore the file. Told apart by
# the page's own record from its first line (readerwrangler.html): a script that didn't download, or an app whose code
# never arrived, is "couldn't load"; code that arrived and then stopped with an error is "broke". Built in sprint 13
# (fix/error-screen), the screen half cherry-picked and its words replaced by Ron's.
#
# TODO "When the app can't open: Copy diagnostics and Report this problem, right there" (id 20261111-1104a). Decided
# (Ron + Claude, 2026-11-11): the emergency screen gets a Copy diagnostics button and Report this problem (the shared
# helper, reportProblem.js: copy, then Email us / Report on GitHub — Ron, 2026-11-12). The logging module loads first and
# survives a failed app, so the copy has the kept log; it also carries the build line and the error that stopped the load.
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
COULDNT = "ReaderWrangler couldn't load"
COULDNT_TEXT = ("Part of the ReaderWrangler app didn't arrive from the internet, so it couldn't start. Check your internet "
                "connection, then reload the page. Your library in this browser is safe — it wasn't touched.")
BROKE_TEXT = ("ReaderWrangler loaded, but stopped with an error while starting. Reload the page to try again — that's often "
              "enough to fix it.")
RELOAD = "Reload the page"
MAY_BE_DOWN = "If reloading doesn't help, the website part of the app comes from may be down — try again later."
DOWNLOADING = "Your backup is downloading. Check that it's in your Downloads folder, then press"
SRR = "Save, reset and restore…"
NAME = r"readerwrangler-backup-\d{4}-\d\d-\d\d \d\d\.\d\d"
FLAG = "readerwrangler-emergency-restore"
# The file window is the computer's own, which the driver can't answer — a stand-in takes its place (the one the writer
# calls, as test_save_backup.py does): it keeps what's written — and what databases the browser had at that moment — or
# answers "cancelled" as a person closing the window does, or refuses to write.
PICKER = """(mode) => {
    window.showSaveFilePicker = async (opts) => {
        if (mode === 'cancel') throw new DOMException('The user aborted a request.', 'AbortError');
        return { name: opts.suggestedName, createWritable: async () => {
            if (mode === 'fail') throw new Error('the disk refused the file (screen test)');
            const parts = [];
            return { write: async (b) => { parts.push(b); },
                     close: async () => {
                         const dbs = indexedDB.databases ? (await indexedDB.databases()).map(d => d.name) : [];
                         localStorage.setItem('rw-test-saved', JSON.stringify({ name: opts.suggestedName, dbs,
                                                                                 text: await new Blob(parts).text() })); } };
        } };
    };
}"""
SAVED = "() => JSON.parse(localStorage.getItem('rw-test-saved') || 'null')"
with App() as app:
    app.restore(FIXTURE)             # books and folders in this browser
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
        reset_top = button(SRR).bounding_box()["y"]
        for name in ("Copy diagnostics", "Report this problem"):
            check(button(name).bounding_box()["y"] < reset_top, f"{name} isn't above {SRR!r} (offered before the reset)")
    test("EMERG-001", f"the emergency screen offers Copy diagnostics and Report this problem, above {SRR!r}",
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

    def one_button():
        # (Ron, 2026-12-25) ONE button: no Reset of its own, no "Erase and Reset" box — the reset page erases without saving
        for name in ("Reset App", "Erase and Reset"):
            check(button(name, page).count() == 0, f"the screen still offers {name!r}")
        check(button(SRR).count() == 1, f"no {SRR!r} button")
        text = screen.inner_text()
        for words in ("If you see this page again after the reload, the button below fixes most problems:",
                      "It does three things, in order:",
                      "Saves your books, folders and settings to a backup file — you choose where.",
                      "Erases everything ReaderWrangler keeps in this browser. Step 3 is what brings it back.",
                      "Reopens ReaderWrangler and asks you to restore the file you just saved.",
                      "If the save doesn't work, nothing is erased."):
            check(words in text, f"the screen doesn't say {words!r}")
        check(screen.locator("strong", has_text="Erases everything ReaderWrangler keeps in this browser.").count() == 1,
              "the erase step isn't in bold")
    test("EMERG-005", f"the broken app's screen offers ONE button, {SRR!r}, and says its three steps — no Reset of its own",
         one_button)

    def broke_words():
        text = screen.inner_text()
        check(BROKE_TEXT in text, f"the broken app's screen doesn't say the decided words: {text[:300]!r}")
        check(MAY_BE_DOWN not in text, "the broken app's screen says the website may be down (that's the couldn't-load one)")
        check(button(RELOAD).count() == 1, f"no {RELOAD!r} button")
        check("damaged" not in text.lower() and "reset the app to fix" not in text,
              f"the screen still names damaged data as the cause, or a reset as the fix: {text[:300]!r}")
        check(COULDNT not in text, "the broken app's screen says it couldn't load")
    test("EMERG-007", "an app that broke says so in Ron's words, with Reload the page — and no longer blames damaged data",
         broke_words)

    def cancelled():
        page.evaluate(PICKER, "cancel")
        before = page.evaluate("() => localStorage.getItem('readerwrangler-state')")
        app.click_reachable(button(SRR))
        page.get_by_text("Save cancelled — nothing was saved.", exact=True).wait_for(timeout=LIMIT_MS)
        check(page.evaluate("() => localStorage.getItem('readerwrangler-state')") == before, "something was erased")
        check(page.url.endswith("/readerwrangler.html"), f"the page moved on: {page.url}")
    test("EMERG-009", "closing the file window saves nothing, erases nothing, and says so", cancelled)

    def failed():
        page.evaluate(PICKER, "fail")
        before = page.evaluate("() => localStorage.getItem('readerwrangler-state')")
        app.click_reachable(button(SRR))
        page.get_by_text(re.compile(r"^Your data couldn't be saved to a file\. Don't reset — your library is still in this "
                                    r"browser, and a reset would erase it\. Tell us, and we'll help:")).wait_for(timeout=LIMIT_MS)
        check(page.evaluate("() => localStorage.getItem('readerwrangler-state')") == before, "something was erased")
        status = page.locator("#rwEmergencySave [role=status]")
        check(status.get_by_role("button", name="Report a problem…", exact=True).count() == 1, "no [Report a problem…]")
        app.click_reachable(status.get_by_role("button", name="Report a problem…", exact=True))
        report_box().wait_for(timeout=LIMIT_MS)
        app.click_reachable(button("Close", report_box()))
        report_box().wait_for(state="detached", timeout=LIMIT_MS)
    test("EMERG-018", "a save that fails erases nothing: it says don't reset, and offers [Report a problem…]", failed)

    def nothing_else_wrong():
        crashes = [x for t, x in log if t == "crash"]
        errors = [x for t, x in log if t == "error" and "UI-03" not in x and "BACKUP-10" not in x]   # UI-03: the logger's record of
        # that one crash; BACKUP-10: EMERG-018's save, refused on purpose
        check(len(crashes) == 1, f"one crash expected — the broken load's own — got {len(crashes)}: {crashes}")
        check(not errors, f"other errors: {errors}")
    test("EMERG-006", "nothing else goes wrong on the emergency screen (the broken load's own error excepted)",
         nothing_else_wrong)
    page.close()

    # --- [Save, reset and restore…], the whole way: a real backup, the erase, the reopen, the restore ------------------
    def download_waits_for_the_person():
        # (Ron, 2026-12-27: "I've been burnt too many times using timers") — without a file window the backup goes as a
        # download, and a browser never says when a download has finished: nothing is erased until the person presses
        # [Erase and restore]
        ctx2 = app.browser.new_context(accept_downloads=True)
        try:
            ctx2.route(lambda u: "goatcounter" in u or "gc.zgo.at" in u, lambda r: r.fulfill(status=204, body=""))
            main = app.page
            p0 = ctx2.new_page()
            p0.goto(f"http://localhost:{app.port}/readerwrangler.html")
            p0.wait_for_selector("#splash", state="detached", timeout=LIMIT_MS)
            app.page = p0
            app.restore(FIXTURE)
            app.page = main
            p0.close()
            p, _ = app.open_broken_app(ctx=ctx2)
            p.evaluate("() => { window.showSaveFilePicker = undefined; }")
            p.unroute_all(behavior="ignoreErrors")   # the reopened app loads for real
            p.clock.resume()
            state = "() => localStorage.getItem('readerwrangler-state')"
            before = p.evaluate(state)
            with p.expect_download(timeout=LIMIT_MS) as dl:
                p.get_by_role("button", name=SRR, exact=True).click()
            check(re.fullmatch(NAME + r"\.json", dl.value.suggested_filename), f"the download's name: {dl.value.suggested_filename!r}")
            p.get_by_text(DOWNLOADING, exact=False).wait_for(timeout=LIMIT_MS)
            p.wait_for_timeout(3000)   # timed on purpose: proving NOTHING is erased by a timer (the old wait was 2 s)
            check(p.evaluate(state) == before, "the download path erased before the person confirmed")
            check(p.url.endswith("/readerwrangler.html"), f"the page moved on without the person: {p.url}")
            with p.expect_navigation(timeout=LIMIT_MS):
                p.get_by_role("button", name="Erase and restore", exact=True).click()
            p.wait_for_selector("#splash", state="detached", timeout=LIMIT_MS)
            p.get_by_role("dialog").filter(has_text="Now restore the file you just saved").wait_for(timeout=LIMIT_MS)
            check(p.evaluate("() => window.books.length") == 0, "[Erase and restore] didn't erase the books")
        finally:
            app.page = main
            ctx2.close()
    test("EMERG-021", "a download (no file window) erases nothing until [Erase and restore] is pressed — then it erases and "
         "reopens asking for the file (Ron, 2026-12-27: no timer)", download_waits_for_the_person)

    def save_reset_restore():
        ctx2 = app.browser.new_context()
        try:
            ctx2.route(lambda u: "goatcounter" in u or "gc.zgo.at" in u, lambda r: r.fulfill(status=204, body=""))
            ctx2.add_init_script("localStorage.setItem('readerwrangler-log-detail', 'on')")
            main = app.page
            p0 = ctx2.new_page()
            p0.goto(f"http://localhost:{app.port}/readerwrangler.html")
            p0.wait_for_selector("#splash", state="detached", timeout=LIMIT_MS)
            app.page = p0
            app.restore(FIXTURE)
            folders = p0.evaluate("() => window.folders.map(f => f.id).sort()")
            p0.evaluate("() => localStorage.setItem('readerwrangler-relay', JSON.stringify({channelId: 'test-channel-not-real', "
                        "passphrase: 'test-pass-not-real'}))")
            app.page = main
            p0.close()
            p, plog = app.open_broken_app(ctx=ctx2)
            check(p.get_by_text("It holds your Cloud Sync credentials, so keep it to yourself.", exact=True).count() == 1,
                  "no key line, though the file will hold the Cloud Sync credentials")
            p.evaluate(PICKER, "save")
            p.unroute_all(behavior="ignoreErrors")   # the reopened app loads for real
            p.clock.resume()                         # ...on the real clock (the screen's was moved on by hand)
            with p.expect_navigation(timeout=LIMIT_MS):
                p.get_by_role("button", name=SRR, exact=True).click()
            p.wait_for_selector("#splash", state="detached", timeout=LIMIT_MS)
            saved = p.evaluate(SAVED)
            f = json.loads(saved["text"])
            check(re.fullmatch(NAME + r"\.json", saved["name"]), f"the file's name: {saved['name']!r}")
            check(f["schemaVersion"] == "3.0" and f["isBackup"] is True and len(f["books"]["items"]) == 23,
                  "the saved file isn't a whole backup")
            check(sorted(x["id"] for x in f["organization"]["folders"]) == folders, "the saved file's folders")
            check(list(f)[-1] == "relay" and f["relay"]["channelId"] == "test-channel-not-real", "the key isn't kept, last")
            check(f["books"]["fetcherVersion"] == "emergency", "the file doesn't say it's the emergency save")
            # the erase happened, the flag is set, the reopened app asks for the file by name
            check(p.evaluate("() => localStorage.getItem('readerwrangler-state')") is None
                  or p.evaluate("() => JSON.parse(localStorage.getItem('readerwrangler-state')).organization.folders.length") == 1,
                  "the saved folders weren't erased")
            check(p.evaluate(f"() => localStorage.getItem('{FLAG}')"), "the emergency-restore flag isn't set")
            check("restore_saved" not in p.url, f"the file's name stayed in the address bar: {p.url}")
            ask = p.get_by_role("dialog").filter(has_text="Now restore the file you just saved")
            ask.wait_for(timeout=LIMIT_MS)
            check(f"Now restore the file you just saved, {saved['name']}:" in ask.inner_text(), f"the ask: {ask.inner_text()!r}")
            # [Restore it] opens Restore Backup's file window: the saved file, restored
            path = os.path.join(tempfile.mkdtemp(prefix="rw-test-emergency-"), saved["name"])
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(saved["text"])
            with p.expect_file_chooser() as fc:
                ask.get_by_role("button", name="Restore it", exact=True).click()
            fc.value.set_files(path)
            p.get_by_text("Backup Restored", exact=True).wait_for(timeout=LIMIT_MS)
            p.get_by_role("button", name="OK", exact=True).first.click()
            check(p.evaluate("() => window.folders.map(f => f.id).sort()") == folders, "the folders didn't come back")
            check(p.evaluate("() => window.books.length") == 23, "the books didn't come back")
            # the next normal start ends the flag
            p.reload()
            p.wait_for_selector("#splash", state="detached", timeout=LIMIT_MS)
            p.wait_for_function(f"() => localStorage.getItem('{FLAG}') === null", timeout=LIMIT_MS)
            check(saved["dbs"] and "ReaderWranglerDB" in saved["dbs"], "the test's browser had no book store to save")
        finally:
            app.page = main
            ctx2.close()
    test("EMERG-008", f"{SRR!r}: a real backup (\"3.0\", the books, the folders, the key kept last), then the erase, then "
         "the app reopened asking for that file by name; [Restore it] restores it; the next start ends the flag", save_reset_restore)

    def empty_browser():
        # a browser with nothing saved: the save makes no book store (the app makes it only when the database is new)
        ctx2 = app.browser.new_context()
        try:
            ctx2.route(lambda u: "goatcounter" in u or "gc.zgo.at" in u, lambda r: r.fulfill(status=204, body=""))
            p2, _ = app.open_broken_app(ctx=ctx2)
            p2.evaluate(PICKER, "save")
            p2.route(lambda u: "restore_saved" in u, lambda r: r.fulfill(status=204, body=""))   # stay on this screen
            # 2026-12-29 (its third failure in two days, each under the full run's load, never alone): the click waited
            # 30 s for the button to become "visible, enabled and stable" and never did — the app never disables it before
            # a click, and the screen builds it once. Playwright's "stable" waits on the page's animation frames, and this
            # page's clock is the test's (open_broken_app); under load that wait is the likeliest stall (not proven). So:
            # the real condition — the button is there and enabled — is checked, then the click skips the "stable" wait.
            # The save's outcome below is checked in full; the other EMERG tests still click this button normally.
            srr = p2.get_by_role("button", name=SRR, exact=True)
            srr.wait_for(state="visible", timeout=LIMIT_MS)
            check(srr.is_enabled(), "Save, reset and restore… is shown greyed out")
            srr.click(force=True)
            p2.wait_for_function("() => localStorage.getItem('rw-test-saved') !== null", timeout=LIMIT_MS)
            saved = p2.evaluate(SAVED)
            check("ReaderWranglerDB" not in saved["dbs"], f"saving made the book store: {saved['dbs']}")
            check(json.loads(saved["text"])["books"]["items"] == [], "the file holds books")
        finally:
            ctx2.close()
    test("EMERG-012", "in a browser with nothing saved, the save makes no book store (the app makes it only when it's new)",
         empty_browser)

    def restored_again():
        # an emergency restore happened (within the day) and the app still can't start: the data, probably
        ctx2 = app.browser.new_context()
        try:
            ctx2.route(lambda u: "goatcounter" in u or "gc.zgo.at" in u, lambda r: r.fulfill(status=204, body=""))
            ctx2.add_init_script(f"if (!localStorage.getItem('rw-test-flag-set')) {{ localStorage.setItem('rw-test-flag-set', '1'); "
                                 f"localStorage.setItem('{FLAG}', JSON.stringify(Date.now())); }}")
            p3, _ = app.open_broken_app(ctx=ctx2, expect="Something went wrong")
            text = p3.locator("#splash").inner_text()
            check("ReaderWrangler still can't start after restoring, so the problem is probably in your data. Tell us, and "
                  "we'll help:" in text, f"the screen: {text[:300]!r}")
            check(p3.get_by_role("button", name="Report a problem…", exact=True).count() == 1, "no [Report a problem…]")
            check(p3.get_by_role("button", name=SRR, exact=True).count() == 0, f"it offers {SRR!r} again")
            # a flag from more than a day ago is not trusted
            p3.evaluate(f"() => localStorage.setItem('{FLAG}', JSON.stringify(Date.now() - 2 * 24 * 3600 * 1000))")
            p3.close()
            p4, _ = app.open_broken_app(ctx=ctx2, expect="Something went wrong")
            check(BROKE_TEXT in p4.locator("#splash").inner_text(), "a stale flag still says 'after restoring'")
        finally:
            ctx2.close()
    test("EMERG-019", "after an emergency restore, a start that still fails says the problem is probably in the data, "
         "with [Report a problem…]; a flag older than a day isn't trusted", restored_again)

    def phone_width():
        ctx2 = app.browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        try:
            ctx2.route(lambda u: "goatcounter" in u or "gc.zgo.at" in u, lambda r: r.fulfill(status=204, body=""))
            p5 = ctx2.new_page()
            p5.route(lambda u: "/dist/mobile.js" in u,
                     lambda r: r.fulfill(status=200, content_type="application/javascript", body="this is not javascript {"))
            p5.clock.install()
            p5.goto(f"http://localhost:{app.port}/readerwrangler.html")
            p5.clock.fast_forward(46_000)          # the phone's screen waits 45 s (readerwrangler.html _appTimeout)
            p5.get_by_text("Something went wrong", exact=True).wait_for(timeout=LIMIT_MS)
            text = p5.locator("#splash").inner_text()
            check(BROKE_TEXT in text, f"the phone's screen: {text[:300]!r}")
            check(p5.get_by_role("button", name=RELOAD, exact=True).count() == 1, "no Reload on the phone")
            check(p5.get_by_role("button", name="Report this problem", exact=True).count() == 1, "no report button on the phone")
            check(p5.get_by_role("button", name=SRR, exact=True).count() == 0, "the phone offers a restore it can't do")
        finally:
            ctx2.close()
    test("EMERG-020", "at phone width (the compact view), the broken app's screen offers Reload and the report buttons — "
         f"not {SRR!r}: the phone can't restore a file", phone_width)

    # --- a script didn't download: "couldn't load", no reset (TODO 20261125-1431, item 1) --------------------------------
    def couldnt_load(how, wait_until="load"):
        p, _ = app.open_broken_app(route=how, expect=COULDNT, wait_until=wait_until)
        try:
            text = p.locator("#splash").inner_text()
            check(COULDNT_TEXT in text, f"the screen doesn't say the decided words: {text[:300]!r}")
            check(MAY_BE_DOWN in text and text.index(MAY_BE_DOWN) > text.index(COULDNT_TEXT),
                  f"no 'may be down' sentence after the screen's words (Ron, 2026-12-27): {text[:400]!r}")
            for name in ("Reset App", "Save, reset and restore…"):
                check(p.get_by_role("button", name=name, exact=True).count() == 0, f"the screen offers {name!r}")
            check("Something went wrong" not in text and "damaged" not in text.lower(), f"it blames the app or the data: {text[:300]!r}")
            for name in (RELOAD, "Copy diagnostics", "Report this problem"):
                check(p.get_by_role("button", name=name, exact=True).count() == 1, f"no {name!r} button")
            with p.expect_navigation(wait_until="commit", timeout=LIMIT_MS):
                p.get_by_role("button", name=RELOAD, exact=True).click()
        finally:
            p.unroute_all(behavior="ignoreErrors")   # a request held on purpose (EMERG-015) is let go quietly
            p.close()

    test("EMERG-013", "the app's own code refused (a dropped download) → 'couldn't load' in Ron's words, with Reload the "
         "page and no reset",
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
    # (found on the way: the app stopped the screen's timer at the TOP of its code, so a crash while it first drew left a
    # blank page for good; it now stops it once it has drawn. NOT covered: a failure AFTER the first drawing — the book
    # store's script missing fails in the app's first effects — still leaves a blank page; reported, not fixed here.)
    def crash_while_drawing():
        src = open(os.path.join(ROOT, "dist", "readerwrangler.js"), encoding="utf-8").read()
        needle = "ReactDOM.render(/*#__PURE__*/React.createElement(ReaderWrangler, null)"
        check(needle in src, "the built app's first drawing line wasn't found — this test's setup is out of date")
        src = src.replace(needle, "ReactDOM.render(React.createElement(function Broken() { throw new Error('broken on "
                                  "purpose (screen test)'); }, null)")
        p, plog = app.open_broken_app(route=(lambda u: "/dist/readerwrangler.js" in u,
                                             lambda r: r.fulfill(status=200, content_type="application/javascript", body=src)))
        try:
            for name in (RELOAD, SRR):
                check(p.get_by_role("button", name=name, exact=True).count() == 1, f"no {name!r} button")
            check(COULDNT not in p.locator("#splash").inner_text(), "it says it couldn't load")
            check(any("broken on purpose" in x for t, x in plog if t == "crash"), "the crash wasn't the planted one")
        finally:
            p.close()
    test("EMERG-017", "a crash while the app first draws itself → 'Something went wrong' (was a blank page for good)",
         crash_while_drawing)

done()
