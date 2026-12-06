# Screen test: a newcomer's first books from Amazon are asked about where a newcomer actually is — on the Welcome
# screen, or with the setup window still open.
# tags: import, sync, relay, newcomer, tier 2
# covers: readerwrangler.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python). Starts its own LOCAL relay
# (App(relay=True) — tools/local_relay.py) with a throwaway test channel — never the dev or production relay.
#
# 2026-12-06 (Ron + Claude, outside review 4 question 4 — "may the first import happen by itself?" — no: it would teach
# that books appear by themselves). 7.34.0's arrival window is the answer, but its tests used an existing library: this
# file walks the newcomer's road. A fresh browser here has a key (the test channel) and no books — the Welcome screen.
# The Welcome screen is not a window, so the arrival window may open over it; the setup window IS one, and a newcomer
# likely leaves it open while on Amazon (it's where the bookmarklet was dragged from) — then the strip only, and the
# window asks on the next arrival once setup is closed.
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import APP_TIMEOUT_MS, App   # noqa: E402

LIMIT_S = APP_TIMEOUT_MS // 1000
NOW_MS = int(time.time() * 1000)
_batch = [0]


def new_books():
    """Three books a fetch has just found — a fresh set each call, so each upload is a new one."""
    _batch[0] += 1
    b = _batch[0]
    return [{
        "asin": f"TST0008{b}{i}", "onWishlist": False, "ownershipType": "purchased",
        "title": f"A First Book {b}.{i}", "authors": "Quinn Newcomer",
        "coverUrl": "", "coverUrlHiRes": "", "rating": 4.0, "reviewCount": "12",
        "series": "", "seriesPosition": "", "acquisitionDate": str(NOW_MS - i * 60_000), "binding": "Kindle Edition",
        "description": f"A made-up book for ReaderWrangler's tests (newcomer {b}.{i}).", "topReviews": [],
    } for i in (1, 2, 3)]


ASK_TITLE = "Your books from Amazon are ready"

with App(relay=True) as app:
    page = app.page
    ask = page.get_by_role("dialog").filter(has_text=ASK_TITLE)
    strip = page.locator("[data-waiting-strip]")

    def back_to_tab():
        """Coming back to the tab, as after the Amazon tab — the app checks at once (the 90-second gap shortened)."""
        page.evaluate("() => { window._rwReturnGapMs = 0; window.dispatchEvent(new Event('focus')); }")

    def welcome_screen_gets_the_window():
        check(page.get_by_text("Welcome to ReaderWrangler").count() > 0, "setup: a fresh browser should show Welcome")
        app.upload_fetch(new_books())
        back_to_tab()
        ask.wait_for(timeout=LIMIT_S * 1000)
        ask.get_by_role("button", name="Import them").click()
        ok = page.locator(".rw-imperative-overlay [data-progress-ok]")
        ok.wait_for(timeout=120_000)
        check("in your Inbox" in ok.locator("xpath=ancestor::div[contains(@class, 'rw-imperative-overlay')]").inner_text(),
              "the first import's box should say the books are in the Inbox")
        ok.click()
        check(page.get_by_text("Welcome to ReaderWrangler").count() == 0, "after the first import, Welcome should be gone")
    test("WAIT-007", "a newcomer on the Welcome screen: books sent from Amazon get the arrival window",
         welcome_screen_gets_the_window)

    def setup_window_open_gets_the_strip():
        app.menu("File", "Relay Setup").click()
        setup = page.get_by_role("dialog").first
        setup.wait_for()
        app.upload_fetch(new_books())
        back_to_tab()
        strip.wait_for(timeout=LIMIT_S * 1000)
        page.wait_for_timeout(400)
        check(ask.count() == 0, "the arrival window opened on top of the setup window")
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        back_to_tab()
        ask.wait_for(timeout=LIMIT_S * 1000)    # not asked yet about this upload: the next arrival asks
    test("WAIT-008", "the setup window still open: the strip only — and the next arrival asks, once setup is closed",
         setup_window_open_gets_the_strip)

done()
