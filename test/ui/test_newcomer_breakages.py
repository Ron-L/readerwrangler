# Screen test: the small breakages a newcomer meets (outside review 4, item 4 of its "before launch" list; Ron,
# 2026-12-02) — words readable in every theme, the app noticing books sent while its tab stayed open, and a Mac shown
# the Mac's key.
# tags: site, theme, sync, words, tier 2
# covers: index.html, readerwrangler.js, uiHelpers.js, readerwrangler.html
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# What the review measured: "Launch ReaderWrangler →" and "Download Demo Library" at 1.45 to 1 in dark and 1.00 to 1
# in both high-contrast themes (a rule meant for links recolored them); the setup window's open row at 1.12 to 1 in dark
# (a fixed light background) and its blue strip at 1.95 to 1; a tab where the key was made never checked for waiting
# books until reloaded; "Show your bookmarks bar (Ctrl+Shift+B)" on a Mac, where it's ⌘+Shift+B — and 14 more Ctrl
# labels the app shows while it accepts ⌘ for all of them.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import FORBIDDEN_HOSTS, LIMIT_MS, App   # noqa: E402

THEMES = ("light", "dark", "hc-light", "hc-dark")
WCAG_AA = 4.5
# the landing page's start buttons are large bold text (WCAG AA: 3 to 1 for that); the site's blue with white is 3.68
# to 1 in the light theme — passing that bar, below 4.5 (a design question for Ron, 2026-12-02)
LARGE_BOLD = 3.0
# the contrast of an element's words against the first background behind them (WCAG's formula)
CONTRAST = """(el) => {
    const lum = (c) => { const [r, g, b] = c.match(/[\\d.]+/g).slice(0, 3).map(Number).map(v => { v /= 255;
        return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
    let bgEl = el, bg = getComputedStyle(el).backgroundColor;
    while (/rgba\\(0, 0, 0, 0\\)|transparent/.test(bg) && bgEl.parentElement) { bgEl = bgEl.parentElement; bg = getComputedStyle(bgEl).backgroundColor; }
    const a = lum(getComputedStyle(el).color), b = lum(bg);
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
}"""

with App() as app:
    base = app.page.url.split("readerwrangler.html")[0]

    def browser(init="", **opts):
        ctx = app.browser.new_context(**({"viewport": {"width": 1366, "height": 900}} | opts))
        ctx.route(lambda u: "goatcounter" in u or "gc.zgo.at" in u, lambda r: r.fulfill(status=204, body=""))
        ctx.route(lambda u: bool(FORBIDDEN_HOSTS.search(u.split("/")[2] if "://" in u else "")), App._block)
        if init:
            ctx.add_init_script(init)
        return ctx, ctx.new_page()

    def landing_buttons_readable():
        bad = []
        for theme in THEMES:
            ctx, page = browser(f"try {{ localStorage.setItem('readerwrangler-theme', '{theme}'); }} catch (e) {{}}")
            page.goto(base + "index.html")
            for name in ("Launch ReaderWrangler", "Download Demo Library"):
                btn = page.locator("a.btn", has_text=name).first
                btn.wait_for(timeout=LIMIT_MS)
                ratio = btn.evaluate(CONTRAST)
                if ratio < LARGE_BOLD:
                    bad.append(f"{theme}: '{name}' {ratio:.2f} to 1")
            ctx.close()
        check(not bad, f"landing-page buttons below {LARGE_BOLD} to 1: {bad}")
    test("NEWCOMER-001", "the landing page's Launch and Download Demo Library buttons are readable in every theme",
         landing_buttons_readable)

    def setup_window_readable():
        bad = []
        page = app.page
        for theme in THEMES:
            page.evaluate(f"() => localStorage.setItem('readerwrangler-theme', '{theme}')")
            page.reload()
            app.wait_loaded()
            app.menu("File", "Relay Setup").click()
            row = page.locator("[data-setup-section='credentials']")
            row.wait_for(timeout=LIMIT_MS)
            if row.get_attribute("aria-expanded") != "true":
                row.click()
            for what, loc in (("the open row's title", row), ("the strip under it", page.locator("[data-setup-strip]").first)):
                loc.wait_for(timeout=LIMIT_MS)
                ratio = loc.evaluate(CONTRAST)
                if ratio < WCAG_AA:
                    bad.append(f"{theme}: {what} {ratio:.2f} to 1")
            page.keyboard.press("Escape")
        page.evaluate("() => localStorage.removeItem('readerwrangler-theme')")
        check(not bad, f"the setup window below {WCAG_AA} to 1: {bad}")
    test("NEWCOMER-002", "the setup window's open row and its strip are readable in every theme", setup_window_readable)

    def mac_sees_command_key():
        mac = "Object.defineProperty(Navigator.prototype, 'platform', { get: () => 'MacIntel' });"
        for name, init, key in (("a Mac", mac, "⌘+"), ("Windows", "", "Ctrl+")):
            ctx, page = browser(init)
            page.goto(base + "readerwrangler.html")
            page.get_by_role("button", name="Help").first.click()
            page.get_by_role("button", name="Keyboard Shortcuts").first.click()
            dialog = page.locator("#modal-shortcuts").locator("xpath=ancestor::*[@role='dialog'][1]")
            dialog.wait_for(timeout=LIMIT_MS)
            text = dialog.inner_text()
            for shortcut in ("Z", "Y", "A", "X", "C", "V", "Click"):
                check(key + shortcut in text, f"{name}: Help → Keyboard Shortcuts should show {key + shortcut}")
            other = "Ctrl+" if key == "⌘+" else "⌘+"
            check(other not in text, f"{name}: the shortcuts window still shows {other}")
            ctx.close()
    test("NEWCOMER-003", "a Mac is shown ⌘ for the shortcuts it accepts, Windows is shown Ctrl", mac_sees_command_key)

with App(relay=True, before_load=lambda ctx: ctx.add_init_script(
        "if (!sessionStorage.getItem('rw-test-no-key')) { sessionStorage.setItem('rw-test-no-key', '1');"
        " localStorage.removeItem('readerwrangler-relay'); }")) as app:
    app.wait_loaded()

    def key_made_in_this_tab_starts_watching():
        page = app.page
        app.menu("File", "Relay Setup").click()
        page.locator("[data-setup-section='credentials']").click()          # open step 1
        page.get_by_role("button", name="Generate credentials").click()
        page.wait_for_function("() => !!localStorage.getItem('readerwrangler-relay')", timeout=LIMIT_MS)
        page.keyboard.press("Escape")
        n0 = len(app.console)
        # leaving for the Amazon tab and coming back, as the browser reports it
        page.evaluate("() => { document.dispatchEvent(new Event('visibilitychange')); window.dispatchEvent(new Event('focus')); }")
        for _ in range(40):
            if app.console_matching(r"Polling the relay for news \(tab return\)", n0):
                break
            page.wait_for_timeout(250)
        check(app.console_matching(r"Polling the relay for news \(tab return\)", n0),
              "coming back to the tab after making a key didn't check for waiting books")
    test("NEWCOMER-004", "a key made in this tab starts the watch for waiting books — coming back to the tab checks at "
         "once, no reload needed", key_made_in_this_tab_starts_watching)

done()
