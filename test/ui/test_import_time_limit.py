# Screen test: the Import's 30-second limit changes only what the person is told — the Import itself goes on, and the
# mark that says "an Import is running" stays until it has really ended, so a second Import or a Restore Backup can't
# start on top of it.
# tags: import, sync, relay, restore, tier 2
# covers: readerwrangler.js, relay-client.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python). Starts its own LOCAL relay
# (App(relay=True) — tools/local_relay.py) with a throwaway test channel — never the dev or production relay.
#
# TODO #128 "The Import's 30-second limit really stops the Import" (id 20261125-1441; Ron, 2026-11-22, outside review 3
# item 12): after "Import timed out" the Import kept running while the running mark was cleared (readerwrangler.js
# importFromRelay's finally), so a second Import or a Restore could start on top of it. Written to fail before the fix.
# The Import is made slow by holding the relay's answers here (the browser's own request routing) — the app's real
# 30-second limit, not a shortened one: this file takes about half a minute longer than its steps.
#
# Review queue Q-053 (Ron, 2026-12-09: "Agreed"): at the limit the person was told "Import Failed — Import timed out
# after 30 seconds…" while the Import went on, and when it ended the books just appeared — no word, and none of the
# usual after-Import steps (the "books are ready" strip stayed, the relay's copy wasn't combined, the after-check didn't
# run, a late failure was only a log line). Now: at the limit, a note that it's taking longer and goes on (no "Failed");
# when it ends, the usual result — or the usual failure box — and the usual after-Import steps, exactly as for an Import
# that ended in time (IMPORT-013, -016, -018; written to fail before the change).
#
# The hard stop (Ron, 2026-12-09): the relay's requests had no time limit, so an Import whose request stalled never
# ended — its running mark never cleared, and every later Import or Restore was refused until the page was reloaded.
# Now an Import still running 3 minutes after it began has its requests to the cloud library cancelled and ends as a
# failure, through the same end as any other (IMPORT-019, written to fail before the change). Three minutes is shortened
# for that one test — window._rwImportStopMs, read when an Import starts, the way the phone's cloud wait
# (window._rwCloudLimitMs) and the tab-return gap (window._rwReturnGapMs) are shortened — to just past the real
# 30-second note, so the stop comes in the same order it does for real. The other tests run with the real limits.
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import FIXTURE, LIMIT_S, App   # noqa: E402

LIMIT_SECONDS = 30                      # the app's own (readerwrangler.js RELAY_IMPORT_TIMEOUT)
# the refusal while an Import runs (IMPORT-01, and BACKUP-01 for a Restore) — Ron's words, 2026-12-09 (it was "…is
# already running — it will finish in a moment.", a promise an Import past its limit can't keep)
RUNNING = "is still running — you'll see when it's done."
LATE_END = r"^info · IMPORT · The Import that went past its time limit has ended"
# what the person is told at the limit (Q-053 — Ron's words, "This" made "The Import": the note stands alone, its window
# gone; "ReaderWrangler will tell you" — Ron, 2026-12-09) — a warning: it can legitimately happen, so it's amber and
# holds long enough to read (LOGGING.md §1)
SLOW = "The Import is taking longer than usual — it keeps going, and ReaderWrangler will tell you when it's done."
# the hard stop (readerwrangler.js RELAY_IMPORT_STOP, 3 minutes) shortened for IMPORT-019 — still after the note
STOP_FOR_TEST_S = LIMIT_SECONDS + 5
STOPPED = "ReaderWrangler couldn't reach your cloud library."   # the failure box's reason at the hard stop (Ron's words)
SLOW_LINE = r"^warning · IMPORT-06 · " + re.escape(SLOW)
STRIP_WORDS = "Books you sent from Amazon are ready."

NOW_MS = int(time.time() * 1000)
NEW_BOOKS = [{
    "asin": f"TST000060{i}", "onWishlist": False, "ownershipType": "purchased",
    "title": f"A Slow Arrival, Part {i}", "authors": "Quinn Latecomer",
    "coverUrl": "", "coverUrlHiRes": "", "rating": 4.0, "reviewCount": "12",
    "series": "", "seriesPosition": "", "acquisitionDate": str(NOW_MS - i * 60_000), "binding": "Kindle Edition",
    "description": f"A made-up book for ReaderWrangler's tests (slow arrival {i}).", "topReviews": [],
} for i in (1, 2, 3)]

with App(relay=True) as app:
    check("23 books restored" in app.restore(FIXTURE), "the fixture didn't restore")
    app.upload_fetch(NEW_BOOKS)
    books_before = app.left_count("All Books")
    # the "books are ready" strip for those books: coming back to the tab checks the cloud library at once (the
    # 90-second gap shortened, as test_waiting_books.py does); its window asks — Not now leaves the strip
    strip = app.page.locator("[data-waiting-strip]")
    ask = app.page.get_by_role("dialog").filter(has_text="Your books from Amazon are ready")
    app.page.evaluate("() => { window._rwReturnGapMs = 0; window.dispatchEvent(new Event('focus')); }")
    ask.wait_for(timeout=LIMIT_S * 1000)
    ask.get_by_role("button", name="Not now").click()
    ask.wait_for(state="detached")
    check(strip.is_visible() and STRIP_WORDS in strip.inner_text(), "the 'books are ready' strip didn't come up")

    # The relay's answers, held while `hold["on"]`: each held request waits here until released (its route kept).
    relay_at = app.relay.url.rstrip("/")
    hold = {"on": False, "routes": [], "fail": False}

    def maybe_hold(route):
        if hold["fail"]:
            route.abort()           # the relay can't be reached
        elif hold["on"]:
            hold["routes"].append(route)
        else:
            route.fallback()
    app.page.route(lambda u: u.startswith(relay_at), maybe_hold)

    def release():
        hold["on"] = False
        routes, hold["routes"] = hold["routes"], []
        for r in routes:
            r.fallback()

    def timed_out_import():
        hold["on"] = True
        check(not hold["routes"], "requests still held from before")
        n0 = len(app.console)
        started = time.monotonic()
        app.menu("File", "Import from Relay").click()
        app.page.locator(".rw-imperative-overlay").wait_for()   # the Import's window
        # at the limit its window goes (before Q-053 it stayed, saying "Import Failed", with an OK to press)
        app.page.wait_for_function(
            "() => !document.querySelector('.rw-imperative-overlay') "
            "|| !!document.querySelector('.rw-imperative-overlay [data-progress-ok]')",
            timeout=(LIMIT_SECONDS + LIMIT_S) * 1000)
        took = time.monotonic() - started
        ok = app.page.locator(".rw-imperative-overlay [data-progress-ok]")
        if ok.count():
            text = ok.locator("xpath=ancestor::div[contains(@class, 'rw-imperative-overlay')]").inner_text()
            ok.click()
            check(False, "at the limit a box the person must close, not a note — it said: " + text)
        said = app.toast(SLOW)
        check(SLOW in said, "at the limit the person should be told it's taking longer and goes on; the toast: "
                            + repr(said))
        look = app.amber_look(SLOW)
        check("warning" in look["cls"], f"the note should be a warning's (amber, held long enough to read): {look}")
        check(app.console_matching(SLOW_LINE, since=n0), "no IMPORT-06 line for the note")
        check(not app.console_matching(r'"Import Failed"|timed out', since=n0),
              "at the limit nothing may say the Import failed or timed out: "
              + repr(app.console_matching(r'"Import Failed"|timed out', since=n0)))
        check(took >= LIMIT_SECONDS - 1, f"the note came after {took:.1f} s — before the limit")
        check(hold["routes"], "no request to the relay was held — the Import wasn't slowed")
    test("IMPORT-013", "an Import slower than 30 seconds says it's taking longer and goes on — a note, no 'Failed' box "
         "(the relay's answers held)", timed_out_import)

    def second_import_refused():
        n0 = len(app.console)
        app.menu("File", "Import from Relay").click()
        said = app.toast(RUNNING)
        check("An Import " + RUNNING in said, "a second Import while the first still runs should be refused with the "
                                              "'still running' words; the toast: " + repr(said))
        check(app.console_matching(r"^warning · IMPORT-01 · An Import " + re.escape(RUNNING), since=n0),
              "no IMPORT-01 line for the refused second Import")
        check(not app.page.locator(".rw-imperative-overlay [data-progress-ok], .rw-imperative-overlay").count(),
              "a second Import's window opened")
    test("IMPORT-014", "while that Import still runs (past the limit), a second Import is refused with the 'still "
         "running' words", second_import_refused)

    def restore_refused():
        n0 = len(app.console)
        item = app.menu("File", "Restore Backup")
        with app.page.expect_file_chooser() as fc:
            item.click()
        fc.value.set_files(FIXTURE)
        app.page.get_by_role("button", name="Restore", exact=True).first.click()   # the "restore?" box: Restore
        said = app.toast(RUNNING)
        check("An Import " + RUNNING in said, "a Restore while the Import still runs should be refused with the "
                                              "same words; the toast: " + repr(said))
        check(app.console_matching(r"^warning · BACKUP-01 · An Import " + re.escape(RUNNING), since=n0),
              "no BACKUP-01 line for the refused Restore")
        check(not app.console_matching(r"Backup restored", since=n0), "the Restore ran on top of the Import")
    test("IMPORT-015", "while that Import still runs, a Restore Backup is refused with the same words", restore_refused)

    def ends_then_free():
        check(strip.is_visible(), "the 'books are ready' strip should still be up while the held Import runs")
        n0 = len(app.console)
        release()
        app.wait_console(LATE_END, LIMIT_S, since=n0)
        # the usual result, as for an Import that ended in time (before Q-053: no word at all)
        ok = app.page.locator(".rw-imperative-overlay [data-progress-ok]")
        try:
            ok.wait_for(timeout=LIMIT_S * 1000)
        except Exception:   # noqa: BLE001 — no window is the answer the check below gives
            pass
        check(ok.count(), "the held Import ended with no word — the usual result window should show")
        text = ok.locator("xpath=ancestor::div[contains(@class, 'rw-imperative-overlay')]").inner_text()
        check(re.search(r"Library updated: \d+ books \(3 new\)", text), "the late Import's result: " + text)
        check("Failed" not in text and "timed out" not in text, "the late Import's result: " + text)
        # the usual after-Import steps: the strip cleared, the after-check run, the relay's copy combined (in the
        # background — waited for, so the next test's unreachable relay can't interrupt it)
        check(app.heard(r"After-Import check sees \d+ books", since=n0), "the after-Import check didn't run")
        line = app.wait_console(r"Saved a new combined copy on the relay|Combining the relay's copy was put off",
                                LIMIT_S, since=n0)
        check("Saved a new combined copy" in line, line)
        ok.click()
        check(strip.count() == 0, "the 'books are ready' strip is still up after the held Import brought them in")
        check(app.left_count("All Books") == books_before + 3,
              f"All Books = {app.left_count('All Books')}, expected {books_before + 3} — the held Import's books")
        text = app.import_from_relay()
        check("timed out" not in text and "still running" not in text, "a new Import after the end: " + text)
        check(re.search(r"No new books found", text), "a new Import after the end (all already in): " + text)
    test("IMPORT-016", "once the held Import really ends: the usual result window, the strip cleared, the after-Import "
         "check run and the relay's copy combined — and a new Import runs", ends_then_free)

    EXPECTED = r"IMPORT-01 · |IMPORT-06 · |BACKUP-01 · "
    test("IMPORT-017", "no unexpected console messages beyond the refusals and the time limit, and no requests to a "
         "real relay or Amazon",
         lambda: (check(not [x for x in app.unexpected_console() if not re.search(EXPECTED, x)],
                        [x for x in app.unexpected_console() if not re.search(EXPECTED, x)]),
                  check(not app.violations, app.violations)))

    # The other way a held Import ends: it FAILS after the limit (the relay can't be reached) — the mark is cleared then too.
    def fails_late_then_free():
        n_start = len(app.console)
        timed_out_import()
        n0 = len(app.console)
        app.menu("File", "Import from Relay").click()
        check("An Import " + RUNNING in app.toast(RUNNING), "a second Import wasn't refused while the held one ran")
        hold["fail"] = True
        routes, hold["routes"] = hold["routes"], []
        for r in routes:
            r.abort()
        line = app.wait_console(LATE_END, LIMIT_S, since=n0)
        check("it failed" in line, "the held Import should have ended by failing: " + line)
        # the usual failure handling, as for an Import that failed in time: its line and the "Import Failed" box
        ok = app.page.locator(".rw-imperative-overlay [data-progress-ok]")
        try:
            ok.wait_for(timeout=LIMIT_S * 1000)
        except Exception:   # noqa: BLE001 — no window is the answer the check below gives
            pass
        hold["fail"] = hold["on"] = False
        check(ok.count(), "the held Import failed with no word — the usual 'Import Failed' box should show")
        text = ok.locator("xpath=ancestor::div[contains(@class, 'rw-imperative-overlay')]").inner_text()
        ok.click()
        check("Import Failed" in text, "the late failure's box: " + text)
        check(app.console_matching(r"^warning · IMPORT-02 · Import from Relay failed — the relay couldn't be reached",
                                   since=n0), "no IMPORT-02 line for the late failure")
        text = app.import_from_relay()
        check(re.search(r"No new books found", text), "a new Import after the failed one ended: " + text)
        # only what this test caused: the refusal, the note at the limit, the late failure, and the browser's own lines
        # for the refused requests
        relay_refused = r"^Failed to load resource: net::ERR_FAILED \[" + re.escape(relay_at)
        odd = [f"{t}: {x[:200]}" for t, x in app.console[n_start:] if t in ("error", "warning")
               and not re.search(EXPECTED + "|IMPORT-02 · ", x) and not re.search(relay_refused, x)]
        check(not odd, odd)
    test("IMPORT-018", "a held Import that FAILS after the limit gets the usual 'Import Failed' box and clears the mark "
         "too: refused while it runs, a new Import runs once it has failed", fails_late_then_free)

    # The hard stop: the relay's answers held FOREVER (never released, never refused) — the Import must end by itself.
    def stalled_import_stopped():
        n_start = len(app.console)
        cancelled = []          # the relay requests the browser reports cancelled (net::ERR_ABORTED)

        def on_failed(req):
            if req.url.startswith(relay_at):
                cancelled.append(req.failure or "")
        app.page.on("requestfailed", on_failed)
        app.page.evaluate(f"() => {{ window._rwImportStopMs = {STOP_FOR_TEST_S * 1000}; }}")
        try:
            started = time.monotonic()
            timed_out_import()              # held from its start; at 30 s the note (checked there)
            n0 = len(app.console)
            ok = app.page.locator(".rw-imperative-overlay [data-progress-ok]")
            try:
                ok.wait_for(timeout=(STOP_FOR_TEST_S - LIMIT_SECONDS + LIMIT_S) * 1000)
            except Exception:   # noqa: BLE001 — no box is the answer the check below gives
                pass
            stopped = bool(ok.count())
            took = time.monotonic() - started
            if not stopped:     # (before the hard stop) end it the old way, so what follows starts clean
                release()
                ok.wait_for(timeout=LIMIT_S * 1000)
            text = ok.locator("xpath=ancestor::div[contains(@class, 'rw-imperative-overlay')]").inner_text()
            ok.click()
            check(stopped, "the stalled Import was never stopped — its requests have no time limit, so it would never "
                           "end (released by hand here); the box after release: " + text)
            check("Import Failed" in text and STOPPED in text,
                  "at the hard stop: the usual 'Import Failed' box, saying " + repr(STOPPED) + " — it said: " + text)
            check(took >= STOP_FOR_TEST_S - 1, f"the stop came after {took:.1f} s — before its limit")
            line = app.wait_console(LATE_END, LIMIT_S, since=n0) if stopped else ""
            check("stopped" in line, "the late-end line should say the Import was stopped: " + repr(line))
            check(app.console_matching(r"^warning · IMPORT-02 · Import from Relay failed — the relay couldn't be reached",
                                       since=n0), "no IMPORT-02 line for the stopped Import")
            app.caught_up()
            check(cancelled and all("ERR_ABORTED" in f for f in cancelled),
                  f"the stalled requests to the relay should have been cancelled: {cancelled}")
        finally:
            app.page.remove_listener("requestfailed", on_failed)
            app.page.evaluate("() => { delete window._rwImportStopMs; }")
            hold["on"] = False
            routes, hold["routes"] = hold["routes"], []
            for r in routes:        # cancelled by the page; settled here so none is left waiting when the browser closes
                try:
                    r.abort()
                except Exception:   # noqa: BLE001 — a route its request no longer needs may refuse; nothing to settle
                    pass
        n1 = len(app.console)
        text = app.import_from_relay()
        check(re.search(r"No new books found", text), "a new Import after the stopped one: " + text)
        check(not app.console_matching(r"IMPORT-01 · ", since=n1), "the new Import was refused as 'still running'")
        relay_refused = r"^Failed to load resource: net::ERR_(FAILED|ABORTED) \[" + re.escape(relay_at)
        odd = [f"{t}: {x[:200]}" for t, x in app.console[n_start:] if t in ("error", "warning")
               and not re.search(EXPECTED + "|IMPORT-02 · ", x) and not re.search(relay_refused, x)]
        check(not odd, odd)
    test("IMPORT-019", "a stalled Import (the relay's answers held forever) is stopped at its time limit: its requests "
         "cancelled, the usual 'Import Failed' box saying it couldn't reach the cloud library, the mark cleared — a new "
         "Import runs", stalled_import_stopped)

done()
