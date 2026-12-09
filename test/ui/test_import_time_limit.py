# Screen test: the Import's 30-second limit changes only what the person is told — the Import itself goes on, and the
# mark that says "an Import is running" stays until it has really ended, so a second Import or a Restore Backup can't
# start on top of it.
# tags: import, sync, relay, restore, tier 2
# covers: readerwrangler.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python). Starts its own LOCAL relay
# (App(relay=True) — tools/local_relay.py) with a throwaway test channel — never the dev or production relay.
#
# TODO #128 "The Import's 30-second limit really stops the Import" (id 20261125-1441; Ron, 2026-11-22, outside review 3
# item 12): after "Import timed out" the Import kept running while the running mark was cleared (readerwrangler.js
# importFromRelay's finally), so a second Import or a Restore could start on top of it. Written to fail before the fix.
# The Import is made slow by holding the relay's answers here (the browser's own request routing) — the app's real
# 30-second limit, not a shortened one: this file takes about half a minute longer than its steps.
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import FIXTURE, LIMIT_S, App   # noqa: E402

LIMIT_SECONDS = 30                      # the app's own (readerwrangler.js RELAY_IMPORT_TIMEOUT)
RUNNING = "is already running — it will finish in a moment."   # the existing words (IMPORT-01, BACKUP-01)
LATE_END = r"^info · IMPORT · The Import that went past its time limit has ended"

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
        started = time.monotonic()
        app.menu("File", "Import from Relay").click()
        ok = app.page.locator(".rw-imperative-overlay [data-progress-ok]")
        ok.wait_for(timeout=(LIMIT_SECONDS + LIMIT_S) * 1000)
        took = time.monotonic() - started
        text = ok.locator("xpath=ancestor::div[contains(@class, 'rw-imperative-overlay')]").inner_text()
        ok.click()
        check("Import timed out after 30 seconds" in text, "the box after the limit: " + text)
        check(took >= LIMIT_SECONDS - 1, f"the box came after {took:.1f} s — before the limit")
        check(hold["routes"], "no request to the relay was held — the Import wasn't slowed")
    test("IMPORT-013", "an Import slower than 30 seconds tells the person it timed out (the relay's answers held)",
         timed_out_import)

    def second_import_refused():
        n0 = len(app.console)
        app.menu("File", "Import from Relay").click()
        said = app.toast(RUNNING)
        check("An Import " + RUNNING in said, "a second Import while the first still runs should be refused with the "
                                              "existing words; the toast: " + repr(said))
        check(app.console_matching(r"^warning · IMPORT-01 · An Import is already running", since=n0),
              "no IMPORT-01 line for the refused second Import")
        check(not app.page.locator(".rw-imperative-overlay [data-progress-ok], .rw-imperative-overlay").count(),
              "a second Import's window opened")
    test("IMPORT-014", "while that Import still runs (past the limit), a second Import is refused with the existing "
         "'already running' words", second_import_refused)

    def restore_refused():
        n0 = len(app.console)
        item = app.menu("File", "Restore Backup")
        with app.page.expect_file_chooser() as fc:
            item.click()
        fc.value.set_files(FIXTURE)
        app.page.get_by_role("button", name="Restore", exact=True).first.click()   # the "restore?" box: Restore
        said = app.toast(RUNNING)
        check("An Import " + RUNNING in said, "a Restore while the Import still runs should be refused with the "
                                              "existing words; the toast: " + repr(said))
        check(app.console_matching(r"^warning · BACKUP-01 · An Import is already running", since=n0),
              "no BACKUP-01 line for the refused Restore")
        check(not app.console_matching(r"Backup restored", since=n0), "the Restore ran on top of the Import")
    test("IMPORT-015", "while that Import still runs, a Restore Backup is refused with the same words", restore_refused)

    def ends_then_free():
        n0 = len(app.console)
        release()
        app.wait_console(LATE_END, LIMIT_S, since=n0)
        check(app.left_count("All Books") == books_before + 3,
              f"All Books = {app.left_count('All Books')}, expected {books_before + 3} — the held Import's books")
        n1 = len(app.console)
        text = app.import_from_relay()
        check("timed out" not in text and "already running" not in text, "a new Import after the end: " + text)
        check(re.search(r"No new books found|Library updated", text), "a new Import after the end: " + text)
        # the held Import ended past its limit without combining the relay's copy; this one does (in the background) —
        # waited for, so the next test's unreachable relay can't interrupt it
        line = app.wait_console(r"Saved a new combined copy on the relay|Combining the relay's copy was put off",
                                LIMIT_S, since=n1)
        check("Saved a new combined copy" in line, line)
    test("IMPORT-016", "once the held Import really ends, it says so in the log, its books are in, and a new Import "
         "runs", ends_then_free)

    EXPECTED = r"IMPORT-01 · |IMPORT-02 · Import from Relay failed — the relay couldn't be reached: Import timed out|BACKUP-01 · "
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
        hold["fail"] = hold["on"] = False
        text = app.import_from_relay()
        check(re.search(r"No new books found", text), "a new Import after the failed one ended: " + text)
        # only what this test caused: the refusal, the time limit, and the browser's own lines for the refused requests
        relay_refused = r"^Failed to load resource: net::ERR_FAILED \[" + re.escape(relay_at)
        odd = [f"{t}: {x[:200]}" for t, x in app.console[n_start:] if t in ("error", "warning")
               and not re.search(EXPECTED, x) and not re.search(relay_refused, x)]
        check(not odd, odd)
    test("IMPORT-018", "a held Import that FAILS after the limit clears the mark too: refused while it runs, a new "
         "Import runs once it has failed", fails_late_then_free)

done()
