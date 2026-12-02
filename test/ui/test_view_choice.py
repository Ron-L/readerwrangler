# Screen test: ONE function picks the view — compact for a small touch screen (by its shorter side), full otherwise —
# your own choice wins and switches both ways, and no tab remembers a view behind your back.
# tags: phone, boot, tier 2
# covers: readerwrangler.html, mobile.js, readerwrangler.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# 2026-12-01 (TODO 20261201-1206; Ron: "There should be a single function that decides which mode"): three things
# decided the view — a saved "desktop mode" choice, a note in the tab that every refresh obeyed, and the window's width.
# A narrow window on a computer got the phone's screen and kept it (outside review 4); Ron's phone kept whichever view
# its tab had first, whatever he did with the browser's desktop mode; the only way back from the full view on a phone
# was a one-time question at start. Names people see: the full view and the compact view (Ron, 2026-12-01).
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import FORBIDDEN_HOSTS, LIMIT_MS, App   # noqa: E402

FULL = re.compile(r"BOOT · Desktop app \S+ running")
COMPACT = re.compile(r"BOOT · Phone app \S+ running")
PHONE = dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
PHONE_SIDEWAYS = dict(viewport={"width": 844, "height": 390}, is_mobile=True, has_touch=True)
NARROW_COMPUTER = dict(viewport={"width": 600, "height": 800})
WIDE_COMPUTER = dict(viewport={"width": 1366, "height": 768})

with App() as app:
    url = app.page.url

    class Browser:
        """A fresh browser of the given kind, with its own record of the console."""
        def __init__(self, before=None, **opts):
            self.ctx = app.browser.new_context(**opts)
            self.ctx.route(lambda u: "goatcounter" in u or "gc.zgo.at" in u, lambda r: r.fulfill(status=204, body=""))
            self.ctx.route(lambda u: bool(FORBIDDEN_HOSTS.search(u.split("/")[2] if "://" in u else "")), App._block)
            if before:
                self.ctx.add_init_script(before)
            self.log = []
            self.page = self.ctx.new_page()
            self.page.on("console", lambda m: self.log.append(m.text))
            self.page.goto(url)

        def view(self, since=0):
            for _ in range(LIMIT_MS // 250):
                lines = self.log[since:]
                if any(FULL.search(x) for x in lines):
                    return "full"
                if any(COMPACT.search(x) for x in lines):
                    return "compact"
                self.page.wait_for_timeout(250)
            raise AssertionError(f"neither view started; last lines: {self.log[-4:]}")

        def reload(self):
            n = len(self.log)
            self.page.reload()
            return self.view(n)

    def starting_views():
        for name, opts, want in (("a wide computer window", WIDE_COMPUTER, "full"),
                                 ("a narrow computer window (mouse)", NARROW_COMPUTER, "full"),
                                 ("a phone", PHONE, "compact"),
                                 ("a phone turned sideways", PHONE_SIDEWAYS, "compact")):
            b = Browser(**opts)
            got = b.view()
            check(got == want, f"{name} started in the {got} view, not the {want} view")
            check([x for x in b.log if "View:" in x and want in x], f"{name}: the record doesn't say which view and why")
            b.ctx.close()
    test("VIEW-001", "the starting view: full on a computer (wide or narrow), compact on a phone (either way round)",
         starting_views)

    def switch_both_ways():
        b = Browser(**PHONE)
        check(b.view() == "compact", "a phone should start compact")
        skip = b.page.get_by_text("Skip — use local data only")          # an unpaired phone: past the pairing screen
        skip.wait_for(timeout=LIMIT_MS)
        skip.click()
        b.page.get_by_role("button", name="Menu").first.click()
        n = len(b.log)
        b.page.get_by_role("button", name="Switch to the full view").click()
        check(b.view(n) == "full", "Switch to the full view didn't open the full view")
        check(b.reload() == "full", "the choice didn't stick across a refresh")
        b.page.locator("text=View").first.click()
        n = len(b.log)
        b.page.get_by_text("Switch to the compact view").click()
        check(b.view(n) == "compact", "View → Switch to the compact view didn't open the compact view")
        check(b.reload() == "compact", "the compact choice didn't stick across a refresh")
        b.ctx.close()
    test("VIEW-002", "your choice wins and switches both ways: ⋮ → Switch to the full view, View → Switch to the "
         "compact view, each kept across a refresh", switch_both_ways)

    def old_choice_carries_over():
        b = Browser(before="if (!sessionStorage.getItem('t')) { sessionStorage.setItem('t', '1'); "
                           "localStorage.setItem('readerwrangler-desktopMode', 'true'); }", **PHONE)
        check(b.view() == "full", "a phone that had chosen desktop mode before should open the full view")
        check(b.page.evaluate("() => localStorage.getItem('readerwrangler-view')") == "full",
              "the old choice wasn't carried over to the new one")
        check(b.page.evaluate("() => localStorage.getItem('readerwrangler-desktopMode')") is None,
              "the old choice's key was left behind")
        b.ctx.close()
    test("VIEW-003", "a phone's old 'desktop mode' choice carries over as the full view", old_choice_carries_over)

    def no_tab_note():
        b = Browser(before="sessionStorage.setItem('readerwrangler-sessionMode', 'desktop');", **PHONE)
        check(b.view() == "compact", "an old tab note ('desktop') still decided the view")
        b.ctx.close()
    test("VIEW-004", "no tab note decides the view any more", no_tab_note)

done()
