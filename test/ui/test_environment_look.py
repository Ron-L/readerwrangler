# Screen test: each copy of ReaderWrangler wears its own look — production, the dev site, a local copy, a contributor's
# local copy — on every page: the tab title, the icons, the install file Chrome really reads and its app id, the title-bar
# colour; and the app's header marks the dev looks (environment.js, chosen at the top of each page's head).
# tags: icons, environment, contributor, tier 2
# covers: environment.js, codeset.js, copy-rules.js, readerwrangler.html, readerwrangler.js, mobile.js, index.html, features.html, tutorials.html, changelog.html, security.html, reset.html, manifest.json, manifest-dev.json, manifest-local.json, manifest-dev-local.json
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# 7.39.0 — the logo task (TODO id 20261228-2010; plan docs/design/plans/sprint-16/plan-logo.md, its decided box: Ron,
# 2026-12-29). readerwrangler.com and the dev site are played by routed addresses (as test_affiliate_tag.py does): their
# requests are answered from our own local server, so the page sees the real address and picks its look by it. What
# Chrome reads is asked of Chrome itself: Page.getAppManifest (the install file it resolved — a link a script changed
# early is followed, measured by the planner) and Page.getAppId.
# 7.41.0 (TODO "The code set decides the cloud server, the bookmarklets and the look — not contributor mode", Ron
# 2026-12-31): a local copy's look is its CODE SET's — a dev folder's copy (codeset.js answers "dev": app.code_set) wears
# DEV LOCAL, a private user's ("prod") LOCAL — and the contributor flag changes nothing of it (LOOK-001).
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import APP_TIMEOUT_MS, ROOT, App   # noqa: E402

PUBLIC = "https://rw-public-address.example"           # a stand-in for readerwrangler.com (https, as it is: the phone
#                                                         view needs a secure page — its cover store exists only there)
DEV_SITE = "https://ron-l.github.io/readerwranglerdev"  # the dev site's real address, answered locally
PAGES = ["index.html", "features.html", "tutorials.html", "changelog.html", "security.html", "readerwrangler.html",
         "reset.html"]
ORANGE = "rgb(234, 88, 12)"                             # #ea580c — environment.js's orange


def table():
    with open(os.path.join(ROOT, "environment.js"), encoding="utf-8") as f:
        text = f.read()
    return json.loads(re.search(r"/\* LOOKS-BEGIN \*/(.*?)/\* LOOKS-END \*/", text, re.S).group(1))


def own_title(page):
    with open(os.path.join(ROOT, page), encoding="utf-8") as f:
        return re.search(r"<title>(.*?)</title>", f.read(), re.S).group(1).replace("&amp;", "&")


def stamp():
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as f:
        return re.search(r'href="icons/favicon\.ico\?v=([^"]+)"', f.read()).group(1)


LOOKS = table()
STAMP = stamp()

with App() as app:
    page = app.page
    local = f"http://localhost:{app.port}"
    def answered_locally(stand_in):
        # (a handler of its own per address: Playwright passes a handler the request too when it takes two arguments,
        # so a default argument can't carry the address)
        def handler(route):
            route.fulfill(response=route.fetch(url=route.request.url.replace(stand_in, local)))
        return handler
    for stand_in in (PUBLIC, DEV_SITE):
        app.ctx.route(lambda u, s=stand_in: u.startswith(s), answered_locally(stand_in))
    cdp = app.ctx.new_cdp_session(page)

    def open_page(base, name, query=""):
        page.goto(f"{base}/{name}{query}", timeout=APP_TIMEOUT_MS, wait_until="domcontentloaded")
        if name == "readerwrangler.html":
            page.wait_for_selector("#splash", state="detached", timeout=APP_TIMEOUT_MS)

    def wears(look_name, base, name, origin):
        look = LOOKS[look_name]
        title = page.title()
        check(title == look["tabPrefix"] + own_title(name), f"{look_name} {name}: the tab title is {title!r}")
        folder = "icons/" + (look["folder"] + "/" if look["folder"] else "")
        hrefs = page.evaluate("""() => [...document.querySelectorAll('link[rel~="icon"], link[rel="apple-touch-icon"]')]
                                       .map(l => l.getAttribute('href'))""")
        want = sorted(f"{folder}{n}?v={STAMP}" for n in ("favicon.ico", "favicon-32.png", "favicon-16.png",
                                                          "apple-touch-icon.png"))
        check(sorted(hrefs) == want, f"{look_name} {name}: the icon links are {hrefs}, should be {want}")
        if name != "readerwrangler.html":
            return
        bar = page.evaluate("() => document.querySelector('meta[name=\"theme-color\"]').content")
        check(bar == look["titleBar"], f"{look_name}: the title-bar colour is {bar}, should be {look['titleBar']}")
        home = page.evaluate("() => document.querySelector('meta[name=\"apple-mobile-web-app-title\"]').content")
        check(home == look["appName"], f"{look_name}: the home-screen name is {home!r}")
        m = cdp.send("Page.getAppManifest")
        check(m.get("url", "").split("/")[-1] == look["manifest"], f"{look_name}: Chrome read {m.get('url')}, should be "
                                                                   f"{look['manifest']}")
        check(not m.get("errors"), f"{look_name}: Chrome found errors in the install file: {m.get('errors')}")
        data = json.loads(m.get("data") or "{}")
        check(data.get("name") == look["appName"], f"{look_name}: the install file Chrome read is named {data.get('name')!r}")
        ids = cdp.send("Page.getAppId")
        check(ids.get("appId") == origin + look["appId"], f"{look_name}: Chrome's app id is {ids.get('appId')}, should be "
                                                          f"{origin + look['appId']}")
        if look_name in ("prod", "dev"):   # the installs people have today stay the same app
            check(ids.get("recommendedId") == look["appId"],
                  f"{look_name}: the declared id {look['appId']} isn't the one Chrome gives this app by itself "
                  f"({ids.get('recommendedId')}) — today's installs would become a different app")

    def every_page(look_name, base, origin, first_query=""):
        def run():
            for i, name in enumerate(PAGES):
                open_page(base, name, first_query if i == 0 else "")
                wears(look_name, base, name, origin)
        return run

    # 7.41.0 - the contributor switch no longer changes the look (it was the only switch that could, 7.21.0–7.40.0): the
    # code set does. Turned on in a private user's copy: still LOCAL; turned off in a dev folder's copy: still DEV LOCAL.
    def the_flag_changes_no_look():
        app.code_set = "prod"
        open_page(local, "readerwrangler.html", "?contributor=on")
        check(page.evaluate("() => isContributor()"), "setup: contributor mode didn't turn on")
        wears("local", local, "readerwrangler.html", local)
        open_page(local, "readerwrangler.html")                          # and on the next load
        wears("local", local, "readerwrangler.html", local)
        app.code_set = "dev"
        open_page(local, "readerwrangler.html", "?contributor=off")
        check(not page.evaluate("() => isContributor()"), "setup: contributor mode didn't turn off")
        wears("dev-local", local, "readerwrangler.html", local)
    test("LOOK-001", "the contributor flag changes no look: on in a private user's copy, still LOCAL; off in a dev "
         "folder's copy, still DEV LOCAL — the code set decides", the_flag_changes_no_look)

    def in_code_set(code_set, run):
        def go():
            app.code_set = code_set
            run()
        return go
    test("LOOK-002", "a dev folder's local copy (the dev code set): every page wears DEV LOCAL — tab title, icons; the app "
         "its install file (RW DEV LOCAL), light-peach title bar and its own app id",
         in_code_set("dev", every_page("dev-local", local, local)))
    test("LOOK-003", "a private user's local copy (the prod code set): every page wears LOCAL — and the app a different "
         "id from the dev folder's, so the two installs are two apps",
         in_code_set("prod", every_page("local", local, local)))
    test("LOOK-004", "the dev site: every page wears DEV — and the app keeps the id its installs have today",
         every_page("dev", DEV_SITE, "https://ron-l.github.io"))
    test("LOOK-005", "readerwrangler.com: every page is production — no prefix, production's icons, manifest.json, "
         "pale-blue title bar, the id Chrome gives it by itself", every_page("prod", PUBLIC, PUBLIC))

    # --- the headers: the dev looks get an orange line along the bottom; the dev site's computer header a DEV mark -----
    def computer_header():
        return page.evaluate("""() => { const a = document.querySelector('a[title="Go to ReaderWrangler home page"]');
            const bar = a.parentElement, cs = getComputedStyle(bar);
            return { line: cs.borderBottomColor, width: cs.borderBottomWidth, mark: a.innerText.replace('ReaderWrangler', '')
                     .replace('™', '').trim(), markColour: a.querySelector('span[title]') ?
                     getComputedStyle(a.querySelector('span[title]')).color : null }; }""")

    def phone_header():
        return page.evaluate("""() => { const b = document.querySelector('button[aria-label="Folders"]');
            const cs = getComputedStyle(b.closest('.fixed'));
            return { line: cs.borderBottomColor, width: cs.borderBottomWidth }; }""")

    def headers():
        cases = [("prod", PUBLIC, "", False), ("dev", DEV_SITE, "DEV", True), ("local", local, "LOCAL", False),
                 ("dev-local", local, "DEV LOCAL", True)]       # (+ " · CONTRIBUTOR" only with the flag: CODESET-007)
        for look_name, base, mark, orange in cases:
            app.code_set = "dev" if look_name == "dev-local" else "prod"     # (the stand-ins answer by their address)
            open_page(base, "readerwrangler.html")
            h = computer_header()
            check(h["mark"] == mark, f"{look_name}: the computer's header mark is {h['mark']!r}, should be {mark!r}")
            check((h["line"] == ORANGE) == orange, f"{look_name}: the computer's header line is {h['line']} "
                                                   f"({'should' if orange else 'should not'} be orange)")
            if look_name == "dev":
                check(h["markColour"] == ORANGE, f"the DEV mark should be orange, like DEV LOCAL: {h}")
            page.evaluate("() => localStorage.setItem('readerwrangler-view', 'compact')")
            page.goto(f"{base}/readerwrangler.html", timeout=APP_TIMEOUT_MS, wait_until="domcontentloaded")
            skip = page.get_by_text("Skip — use local data only")   # an unpaired phone asks to pair first
            page.locator('button[aria-label="Folders"]').or_(skip).first.wait_for(timeout=APP_TIMEOUT_MS)
            if skip.is_visible():
                skip.click()
            page.wait_for_selector('button[aria-label="Folders"]', timeout=APP_TIMEOUT_MS)
            p = phone_header()
            check((p["line"] == ORANGE) == orange, f"{look_name}: the phone's header line is {p['line']} "
                                                   f"({'should' if orange else 'should not'} be orange)")
            page.evaluate("() => localStorage.removeItem('readerwrangler-view')")
    test("LOOK-006", "the headers: the dev site's computer header shows an orange DEV mark (LOCAL and, on a dev "
         "folder's copy, DEV LOCAL; none on production); both dev looks draw an orange line along the bottom of the "
         "computer's and the phone's header — the other two don't", headers)

    test("LOOK-007", "no request to a relay or to Amazon, and nothing unexpected in the console",
         lambda: check(not app.violations and not app.unexpected_console(),
                       f"violations {app.violations}; console {app.unexpected_console()}"))

done()
