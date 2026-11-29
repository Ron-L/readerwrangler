# Screen test: the bookmarklet's menu always talks to the right Cloud Sync server, and says which copy it is.
# tags: bookmarklet, relay, tier 2
# covers: bookmarklet-nav-hub.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# 2026-11-29 (Ron's live test of menu v2.2.1): he clicked the DEV bookmarklet, then the PROD one in the same Amazon
# tab. The DEV run left a note on the page (window._RW_RELAY_WORKER_URL = the dev server) that lasts until a reload,
# and the PROD run never cleared it — so production's fetch read from and sent to the DEV server ("0 new books" against
# dev's copy; production got nothing). v2.2.2: a PROD run removes the note; the console names the server on every
# run; and the menu's title carries a DEV / LOCAL badge (Ron's idea — the two menus looked identical).
# The menu script runs on a blank page here, every request refused — nothing reaches Amazon, a relay or the site.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from playwright.sync_api import sync_playwright   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HUB = open(os.path.join(ROOT, "bookmarklet-nav-hub.js"), encoding="utf-8").read()
DEV_RELAY = "https://readerwrangler-relay-dev.readerwrangler.workers.dev"


def run_menu(page, env):
    """One click of a bookmarklet: set its target, run the menu script, and return what the page then holds."""
    page.evaluate("""env => {
        const d = document.getElementById('readerwrangler-nav-dialog'); if (d) d.remove();   // a closed menu
        if (env === null) delete window._READERWRANGLER_TARGET_ENV; else window._READERWRANGLER_TARGET_ENV = env;
    }""", env)
    page.add_script_tag(content=HUB)
    return page.evaluate("""() => {
        const d = document.getElementById('readerwrangler-nav-dialog');
        return { relay: window._RW_RELAY_WORKER_URL === undefined ? null : window._RW_RELAY_WORKER_URL,
                 title: d ? d.innerText.split('\\n').slice(0, 4).join(' | ') : null,
                 badge: d ? (d.querySelector('[data-rw-env-badge]') || {}).textContent || null : null };
    }""")


with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page()
    page.route("**/*", lambda route: route.abort())        # offline: the logo and anything else are refused
    page.set_content("<html><body><p>a page that isn't Amazon's</p></body></html>")
    logs = []
    page.on("console", lambda m: logs.append(m.text))

    def prod_after_dev_uses_production():
        dev = run_menu(page, "DEV")
        check(dev["relay"] == DEV_RELAY, f"setup: a DEV run points at the dev server: {dev['relay']}")
        prod = run_menu(page, "PROD")
        check(prod["relay"] is None, f"a PROD run after a DEV run in the same page must use production (the dev note "
                                     f"removed): still {prod['relay']}")
    test("NAVHUB-001", "a PROD run after a DEV run in the same page talks to production, not the dev server",
         prod_after_dev_uses_production)

    def server_named_every_run():
        logs.clear()
        run_menu(page, "PROD")
        check(any("Relay worker" in line and "PRODUCTION" in line for line in logs),
              f"a PROD run names the production server in the console: {[l for l in logs if 'Relay' in l]}")
        logs.clear()
        run_menu(page, "DEV")
        check(any("Relay worker" in line and "DEV" in line for line in logs), "a DEV run names the dev server")
    test("NAVHUB-002", "the console names the Cloud Sync server on every run, production included", server_named_every_run)

    def badge_names_the_copy():
        check(run_menu(page, "DEV")["badge"] == "DEV", "the DEV menu's title carries a DEV badge")
        check(run_menu(page, "LOCAL")["badge"] == "LOCAL", "the LOCAL menu's title carries a LOCAL badge")
        check(run_menu(page, "PROD")["badge"] is None, "the production menu has no badge — it's all users ever see")
        check(run_menu(page, None)["badge"] is None, "an old bookmarklet with no target is production: no badge")
        odd = run_menu(page, "<img src=x onerror=alert(1)>")
        check(odd["badge"] is None, f"an unknown target shows no badge (and is never written into the page): {odd}")
    test("NAVHUB-003", "the menu's title says DEV or LOCAL for those copies, nothing for production", badge_names_the_copy)

    browser.close()

done()
