# Screen test: books sent from Amazon and waiting in the cloud library can't be missed — a window asks when you arrive,
# a strip you can read in every theme stays otherwise, and Data Status's ball turns blue.
# tags: import, sync, relay, theme, tier 2
# covers: readerwrangler.js, readerwrangler.css
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python). Starts its own LOCAL relay
# (App(relay=True) — tools/local_relay.py) with a throwaway test channel — never the dev or production relay.
#
# 2026-12-04 (Ron): "Did New library data available appear? I don't know. I never notice it." — and in the dark theme
# its words were invisible (pale text on a fixed pale gradient). Agreed with Ron the same day: a window when you ARRIVE
# (the page opens, or you come back to the tab) with books waiting; never on top of another window; asked once per
# upload ("Not now" → the strip); the strip solid blue (the theme's own accent), "Books you sent from Amazon are ready."
# [Import them] [Not now]. Written to fail before the change (a fix starts with a failing test).
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import APP_TIMEOUT_MS, FIXTURE, App   # noqa: E402

LIMIT_S = APP_TIMEOUT_MS // 1000
NOW_MS = int(time.time() * 1000)
_batch = [0]


def new_books():
    """Three books a fetch has just found — a fresh set each call, so each upload is a new one."""
    _batch[0] += 1
    b = _batch[0]
    return [{
        "asin": f"TST0007{b}{i}", "onWishlist": False, "ownershipType": "purchased",
        "title": f"A Waiting Book {b}.{i}", "authors": "Quinn Newcomer",
        "coverUrl": "", "coverUrlHiRes": "", "rating": 4.0, "reviewCount": "12",
        "series": "", "seriesPosition": "", "acquisitionDate": str(NOW_MS - i * 60_000), "binding": "Kindle Edition",
        "description": f"A made-up book for ReaderWrangler's tests (waiting {b}.{i}).", "topReviews": [],
    } for i in (1, 2, 3)]


ASK_TITLE = "Your books from Amazon are ready"
STRIP_WORDS = "Books you sent from Amazon are ready."

with App(relay=True) as app:
    page = app.page
    ask = page.get_by_role("dialog").filter(has_text=ASK_TITLE)
    strip = page.locator("[data-waiting-strip]")

    def arrival_check_done(since):
        """The app's check of the cloud library has answered (the strip appears with it when books are waiting)."""
        strip.wait_for(timeout=LIMIT_S * 1000)
        page.wait_for_timeout(400)   # the window, if any, opens in the same moment — give the screen a beat to draw

    def back_to_tab():
        """Coming back to the tab, as after the Amazon tab — the app checks at once (the 90-second gap shortened)."""
        page.evaluate("() => { window._rwReturnGapMs = 0; window.dispatchEvent(new Event('focus')); }")

    n0 = len(app.console)
    check("23 books restored" in app.restore(FIXTURE), "the fixture didn't restore")
    app.wait_console(r"Restore pushed to relay|relay push failed", LIMIT_S, since=n0)

    def asks_on_arrival():
        app.upload_fetch(new_books())
        app.reload()
        ask.wait_for(timeout=LIMIT_S * 1000)
        for words in ("Bring them into your library now?", "a reminder stays at the top of the page"):
            check(words in ask.inner_text(), f"the window should say {words!r}: {ask.inner_text()!r}")
        # alpha.3 (Ron, 2026-12-04): the strip stays put (closing the window shifts nothing) but shows only its words while
        # the window asks — its white "Import them" would contradict the window's white "Not now"
        check(strip.is_visible() and STRIP_WORDS in strip.inner_text(), "the strip should stay in place behind the window")
        check(strip.locator("button:visible").count() == 0, "while the window asks, the strip should show no buttons")
        ask.get_by_role("button", name="Import them").click()
        ok = page.locator(".rw-imperative-overlay [data-progress-ok]")
        ok.wait_for(timeout=120_000)
        ok.click()
        check(page.get_by_text("A Waiting Book 1.1").count() > 0 or app.heard(r"Import from Relay complete"),
              "Import them didn't bring the waiting books in")
        check(strip.count() == 0, "the strip is still up after the import")
    test("WAIT-001", "books waiting when the app opens: a window asks, and Import them brings them in", asks_on_arrival)

    def never_over_another_window():
        app.menu("Help", "About ReaderWrangler").click()
        about = page.get_by_role("dialog").filter(has_text="About")
        about.wait_for()
        app.upload_fetch(new_books())
        back_to_tab()
        arrival_check_done(0)
        check(ask.count() == 0, "the window opened on top of About")
        page.keyboard.press("Escape")
        about.wait_for(state="detached")
    test("WAIT-002", "a window is already open: no second window on top of it — the strip instead",
         never_over_another_window)

    def asks_on_return():
        back_to_tab()
        ask.wait_for(timeout=LIMIT_S * 1000)
        height_while_asking = strip.bounding_box()["height"]
        ask.get_by_role("button", name="Not now").click()
        ask.wait_for(state="detached")
        # (Ron, 2026-12-04: "close the dialog and the app content suddenly shifts seems confusing") — nothing moves
        check(strip.bounding_box()["height"] == height_while_asking,
              f"the strip changed height when its buttons appeared: {height_while_asking} → {strip.bounding_box()['height']}")
        check(strip.is_visible(), "after Not now, the strip should stay")
        check(STRIP_WORDS in strip.inner_text() and "Import them" in strip.inner_text(),
              f"the strip's words: {strip.inner_text()!r}")
    test("WAIT-003", "coming back to the tab asks (the strip's upload wasn't asked yet); Not now leaves the strip",
         asks_on_return)

    def asked_once_per_upload():
        app.reload()
        arrival_check_done(0)
        check(ask.count() == 0, "a reload asked again about an upload already answered with Not now")
        back_to_tab()
        page.wait_for_timeout(1500)
        check(ask.count() == 0, "coming back to the tab asked again about the same upload")
        check(strip.is_visible(), "the strip should still be up")
    test("WAIT-004", "never asked twice about the same upload — a reload or a tab return shows the strip only",
         asked_once_per_upload)

    def hide_lasts_for_that_upload():
        # alpha.4 (Ron, 2026-12-04): the strip's button is "Hide" — not a second "Not now", which means something else
        # in the window — and it lasts for that upload: a reload doesn't bring the strip back; a NEW upload asks again
        hide = strip.get_by_role("button", name="Hide")
        check("until you send more books" in (hide.get_attribute("title") or ""), "Hide's tip should say how long it lasts")
        hide.click()
        strip.wait_for(state="detached")
        app.reload()
        page.wait_for_timeout(3000)    # the app's check of the cloud library has had time to answer
        check(strip.count() == 0 and ask.count() == 0, "after Hide, a reload brought back the strip or the window")
        app.upload_fetch(new_books())
        back_to_tab()
        ask.wait_for(timeout=LIMIT_S * 1000)
        ask.get_by_role("button", name="Not now").click()
        ask.wait_for(state="detached")
        check(strip.is_visible(), "a new upload after Hide should bring the strip back")
    test("WAIT-006", "the strip's Hide lasts for that upload — a reload keeps it hidden; a new upload asks again",
         hide_lasts_for_that_upload)

    def readable_in_every_theme():
        for theme in ("light", "dark", "hc-light", "hc-dark"):
            page.evaluate(f"() => localStorage.setItem('readerwrangler-theme', '{theme}')")
            app.reload()
            arrival_check_done(0)
            ratio = page.evaluate("""() => {
                const el = document.querySelector('[data-waiting-strip]');
                const words = el.querySelector('[data-waiting-words]');
                const rgb = s => (s.match(/[\\d.]+/g) || []).slice(0, 3).map(Number);
                const lin = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
                const lum = ([r, g, b]) => 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
                const bgS = getComputedStyle(el).backgroundColor, fgS = getComputedStyle(words).color;
                if (getComputedStyle(el).backgroundImage !== 'none') return 0;    // a gradient: unmeasurable, not allowed
                const a = lum(rgb(bgS)), b = lum(rgb(fgS));
                return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
            }""")
            check(ratio >= 4.5, f"{theme}: the strip's words are hard to read (contrast {ratio:.2f}, needs 4.5)")
            # (a 0 ratio means the strip has a gradient behind it — unmeasurable, so not allowed)
            file_button = page.get_by_role("button", name=re.compile(r"^\s*File")).first.inner_text()
            check("🔵" in file_button, f"{theme}: Data Status's ball (beside File) should be blue while books are "
                                      f"waiting: {file_button!r}")
        page.evaluate("() => localStorage.setItem('readerwrangler-theme', 'light')")
    test("WAIT-005", "the strip is readable in every theme, and Data Status's ball is blue while books wait",
         readable_in_every_theme)

done()
