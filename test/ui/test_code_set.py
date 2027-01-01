# Screen test: the code set — not contributor mode — decides the cloud server, the bookmarklets on offer and the look, on
# the computer and the phone.
# tags: environment, contributor, relay, bookmarklet, tier 2
# covers: codeset.js, copy-rules.js, environment.js, readerwrangler.html, readerwrangler.js, mobile.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python; it starts its own local relay)
#
# TODO "The code set decides the cloud server, the bookmarklets and the look — not contributor mode" (id 20261231-1640;
# Ron, 2026-12-31; plan docs/design/plans/sprint-16/plan-counts.md §1–3). Until 7.40.0, on a local server, contributor mode
# picked the dev cloud server, the LOCAL / DEV / PROD bookmarklets and the DEV LOCAL look (7.21.0). Now the CODE SET does:
# readerwrangler.com → prod, the dev site → dev, a local server → what serve.py answers in codeset.js (a dev folder: dev; a
# private user's folder: prod — rw.App's code_set plays that answer; serve.py's own is test/test_serve.py's). The four
# pages of truth, each with the contributor flag on and off: the same answers whatever the flag says.
# readerwrangler.com and the dev site are played by routed addresses answered from our own server (test_environment_look.py).
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import APP_TIMEOUT_MS, LIMIT_MS, App   # noqa: E402

PUBLIC = "https://rw-public-address.example"           # a stand-in for readerwrangler.com (https, as it is)
DEV_SITE = "https://ron-l.github.io/readerwranglerdev"  # the dev site's real address, answered locally
DEV_SERVER = "https://readerwrangler-relay-dev.readerwrangler.workers.dev"
FLAG = "readerwrangler-contributor"
# The header mark's tip, in Ron's words (2026-12-31: "approved"; GLOSSARY.md) — per look, and the dev folder's with the flag
DEV_CLOUD = "It keeps its cloud library on the dev cloud server, apart from real people's libraries."
TIPS = {
    "prod": None,
    "dev": "This is the dev site — test builds, not readerwrangler.com. " + DEV_CLOUD,
    "dev-local": "This is a local copy of the dev code, not readerwrangler.com. " + DEV_CLOUD,
    # Ron, 2026-12-31 (approved with "Every count says who and which copy"): was "It uses the normal (production) relay."
    "local": "This is a local copy, not readerwrangler.com. It keeps its cloud library on the production cloud server, where "
             "real people's libraries live.",
}
FLAG_TIP = (' The contributor mode flag is set in this browser: the usage counts sent from here start with "contributor-", '
            "and the developer aids are on (the view chip, the error banner, the save check, the test switches). To turn "
            "the flag off, open the app once with ?contributor=false.")   # its last sentence: Ron, 2027-01-01

# THE four pages of truth: (base address, the local copy's code set or None for a public address) → what each must pick.
# (the expected answers written out; the look's names are environment.js's)
PAGES = {
    "readerwrangler.com":      dict(base=PUBLIC, code_set=None, server=None, look="prod", mark=""),
    "the dev site":            dict(base=DEV_SITE, code_set=None, server=DEV_SERVER, look="dev", mark="DEV"),
    "a dev folder":            dict(base="LOCAL", code_set="dev", server=DEV_SERVER, look="dev-local",
                                    mark="DEV LOCAL", flag_mark="DEV LOCAL · CONTRIBUTOR"),   # Ron, 2026-12-31
    "a private user's folder": dict(base="LOCAL", code_set="prod", server=None, look="local", mark="LOCAL"),
}


def answered_locally(stand_in, local):
    def handler(route):
        route.fulfill(response=route.fetch(url=route.request.url.replace(stand_in, local)))
    return handler


with App(relay=True) as app:
    local = f"http://localhost:{app.port}"
    relays = []     # requests from the fresh profiles below to any cloud server — there must be none

    def fresh_profile(touch=False):
        """A browser profile with nothing in it (no Cloud Sync Key, no test relay set before the page): the page picks
        its own cloud server, as a person's does. The stand-in addresses answered from our server; cloud servers refused."""
        ctx = app.browser.new_context(**(dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
                                         if touch else dict(viewport={"width": 1400, "height": 900})))
        for stand_in in (PUBLIC, DEV_SITE):
            ctx.route(lambda u, s=stand_in: u.startswith(s), answered_locally(stand_in, local))
        ctx.route(lambda u: "workers.dev" in u, lambda r: (relays.append(r.request.url), r.abort()))
        ctx.route(lambda u: "goatcounter" in u or "gc.zgo.at" in u, lambda r: r.fulfill(status=204, body=""))
        return ctx

    def shut(ctx):
        ctx.unroute_all(behavior="ignoreErrors")     # an icon still being answered from our server when it closes
        ctx.close()

    def opened(ctx, base, flag):
        """The app at `base`, the contributor flag set (or not) in this browser before it loads."""
        p = ctx.new_page()
        url = f"{base}/readerwrangler.html"
        p.goto(url, timeout=APP_TIMEOUT_MS, wait_until="domcontentloaded")
        p.evaluate(f"(on) => on ? localStorage.setItem('{FLAG}', 'on') : localStorage.removeItem('{FLAG}')", flag)
        p.goto(url, timeout=APP_TIMEOUT_MS, wait_until="domcontentloaded")
        return p

    def mark_tip(p):
        return p.evaluate("""() => { const a = document.querySelector('a[title="Go to ReaderWrangler home page"]');
            const s = a && a.querySelector('span[title]'); return s ? s.getAttribute('title') : null; }""")

    def computer_mark(p):
        return p.evaluate("""() => { const a = document.querySelector('a[title="Go to ReaderWrangler home page"]');
            const s = a && a.querySelector('span[title]'); return s ? s.innerText.trim() : ''; }""")

    def every_page_of_truth():
        for name, want in PAGES.items():
            for flag in (False, True):
                app.code_set = want["code_set"] or "prod"
                ctx = fresh_profile()
                try:
                    p = opened(ctx, local if want["base"] == "LOCAL" else want["base"], flag)
                    p.wait_for_selector("#splash", state="detached", timeout=APP_TIMEOUT_MS)
                    where = f"{name}, contributor flag {'on' if flag else 'off'}"
                    got = p.evaluate("() => ({ codeSet: codeSet(), contributor: isContributor(), look: environmentLook().name,"
                                     " server: window._RW_RELAY_WORKER_URL === undefined ? null : window._RW_RELAY_WORKER_URL,"
                                     " offered: bookmarkletsOffered() })")
                    check(got["contributor"] == (flag and want["base"] == "LOCAL"),
                          f"{where}: setup — contributor mode is the flag on a local server only: {got}")
                    check(got["server"] == want["server"], f"{where}: the cloud server is {got['server']}, should be "
                                                           f"{want['server'] or 'production (none set)'}")
                    check(got["look"] == want["look"], f"{where}: the look is {got['look']}, should be {want['look']}")
                    mark, want_mark = computer_mark(p), want.get("flag_mark", want["mark"]) if flag else want["mark"]
                    check(mark == want_mark, f"{where}: the header's mark is {mark!r}, should be {want_mark!r}")
                    tip = TIPS[want["look"]] and TIPS[want["look"]] + (FLAG_TIP if flag and want["look"] == "dev-local" else "")
                    check(mark_tip(p) == tip, f"{where}: the mark's tip is {mark_tip(p)!r}, should be {tip!r}")
                finally:
                    shut(ctx)
        check(not relays, f"no request reached a cloud server: {relays}")
    test("CODESET-010", "readerwrangler.com, the dev site, a dev folder and a private user's folder each pick their own "
         "cloud server, look and header mark — the same with the contributor flag on and off", every_page_of_truth)

    # The bookmarklets Relay Setup offers — read from the links themselves (each says its target) — in the session's own
    # profile, which has the test's Cloud Sync Key (so the bookmarklets are made) and the local relay.
    page = app.page

    def offered_in_relay_setup():
        app.menu("File", "Relay Setup").click()
        page.locator("[data-setup-section='bookmarklet']").wait_for(timeout=LIMIT_MS)
        links = page.evaluate("""() => [...document.querySelectorAll('a[href^="javascript:"]')]
            .map(a => (a.getAttribute('href').match(/_READERWRANGLER_TARGET_ENV='([A-Z]+)'/) || [])[1])""")
        note = page.get_by_text("Developer mode: showing all 3 environments.").count() > 0
        page.keyboard.press("Escape")
        return links, note

    def bookmarklets_follow_the_code_set():
        for code_set, want in (("dev", ["LOCAL", "DEV", "PROD"]), ("prod", ["PROD"])):
            for flag in (False, True):
                app.code_set = code_set
                page.evaluate(f"(on) => on ? localStorage.setItem('{FLAG}', 'on') : localStorage.removeItem('{FLAG}')", flag)
                app.reload()
                links, note = offered_in_relay_setup()
                where = f"{'a dev folder' if code_set == 'dev' else 'a private user' + chr(39) + 's folder'}, " \
                        f"contributor flag {'on' if flag else 'off'}"
                check(links == want, f"{where}: Relay Setup offers {links}, should offer {want}")
                check(note == (len(want) == 3), f"{where}: the 'showing all 3' note {'missing' if len(want) == 3 else 'shown'}")
        page.evaluate(f"() => localStorage.removeItem('{FLAG}')")
        app.code_set = "prod"
        app.reload()
    test("CODESET-011", "Relay Setup's bookmarklets follow the code set: a dev folder LOCAL + DEV + PROD (with its note), a "
         "private user's folder PROD — the contributor flag on or off", bookmarklets_follow_the_code_set)

    def phone():
        for code_set, server, chips, orange in (("dev", DEV_SERVER, ("DEV LOCAL", "DEV LOCAL · CONTRIBUTOR"), True),
                                                ("prod", None, ("LOCAL", "LOCAL"), False)):
            for flag in (False, True):
                chip = chips[flag]
                app.code_set = code_set
                ctx = fresh_profile(touch=True)
                try:
                    p = opened(ctx, local, flag)
                    p.wait_for_function("() => typeof SERVER_ENV !== 'undefined'", timeout=APP_TIMEOUT_MS)
                    got = p.evaluate("() => ({ env: SERVER_ENV, server: window._RW_RELAY_WORKER_URL === undefined ? null :"
                                     " window._RW_RELAY_WORKER_URL })")
                    where = f"the phone, code set {code_set}, contributor flag {'on' if flag else 'off'}"
                    check(got["server"] == server, f"{where}: the cloud server is {got['server']}, should be {server}")
                    check(got["env"]["chip"] == chip and got["env"]["devLocal"] == orange,
                          f"{where}: the chip {got['env']['chip']!r} (orange: {got['env']['devLocal']}), should be {chip!r}")
                    check(got["env"]["label"].endswith("contributor mode") == flag,
                          f"{where}: About's 'Server:' line names contributor mode only with the flag: {got['env']['label']!r}")
                finally:
                    shut(ctx)
        check(not relays, f"no request reached a cloud server: {relays}")
    test("CODESET-012", "the phone view follows the code set too: a dev folder's phone the dev cloud server and the orange "
         "DEV LOCAL chip (+ · CONTRIBUTOR only with the flag — Ron, 2026-12-31), a private user's production and LOCAL; "
         "About names contributor mode only when it's on", phone)

    test("CODESET-013", "no request to a real relay or to Amazon, and nothing unexpected in the console",
         lambda: check(not app.violations and not app.unexpected_console(),
                       f"violations {app.violations}; console {app.unexpected_console()}"))

done()
