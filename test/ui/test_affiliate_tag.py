# Screen test: the affiliate tag on Amazon links — the app's own tag for everyone, left off on the test rig and in the
# owner's own browsers, the real page's answer (readerwrangler.html isAffiliateTagOff, asked by uiHelpers.js getAmazonUrl).
# tags: amazon, links, contributor, tier 2
# covers: readerwrangler.html, uiHelpers.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# 7.35.0 — TODO "Leave the affiliate tag off Amazon links on the test rig" (20261021-1401) and "Switch the affiliate tag
# to readerwrangler-20" (20261021-1401a). Decided (Ron + Claude, 2026-10-21; widened 2026-11-20): the tag is left off
# when the page's central check says this is testing (contributor mode — a local server AND this browser's contributor
# flag — or the dev site); a plain local server is a self-hoster and gets production behavior, tag included. And off in
# any browser where the owner turned on remove_affiliate_tag — set the way the contributor flag is set: open the app once
# with ?remove_affiliate_tag=on (or =off), remembered in this browser, then taken out of the address bar. Unlike the
# contributor flag it works on every address: it is for the owner's everyday browsers on readerwrangler.com.
# The function itself, and "one place builds the link": test/amazonUrl.test.js.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import APP_TIMEOUT_MS, App       # noqa: E402

ASIN = "B001ODEQ7A"
TAGGED = f"https://www.amazon.com/dp/{ASIN}?tag=readerwrangler-20"
PLAIN = f"https://www.amazon.com/dp/{ASIN}"
KEY = "readerwrangler-remove-affiliate-tag"
LINK = f"() => getAmazonUrl('{ASIN}')"
SAVED = f"() => localStorage.getItem('{KEY}')"
PUBLIC = "http://rw-public-address.example"     # a stand-in for readerwrangler.com: not a local server, not the dev site


def open_at(app, url):
    app.page.goto(url, timeout=APP_TIMEOUT_MS)
    app.page.wait_for_selector("#splash", state="detached", timeout=APP_TIMEOUT_MS)


with App() as app:
    page = app.page
    base = f"http://localhost:{app.port}/readerwrangler.html"

    def self_hoster():
        check(page.evaluate("() => isLocalServer() && !isContributor()"), "setup: this should be a plain local server")
        check(page.evaluate(LINK) == TAGGED, f"a self-hoster's link should carry the app's tag: {page.evaluate(LINK)}")
    test("AFFTAG-001", "a plain local server (a self-hoster, no contributor flag) gets production links: the app's own "
         "tag, readerwrangler-20", self_hoster)

    def switch_on():
        open_at(app, base + "?remove_affiliate_tag=on")
        check("remove_affiliate_tag" not in page.evaluate("() => location.search"),
              f"the switch is still in the address bar: {page.url}")
        check(page.evaluate(SAVED) == "on", f"the switch wasn't remembered in this browser: {page.evaluate(SAVED)!r}")
        check(page.evaluate(LINK) == PLAIN, f"the link still carries a tag: {page.evaluate(LINK)}")
        app.reload()
        check(page.evaluate(LINK) == PLAIN, f"after a reload the tag came back: {page.evaluate(LINK)}")
    test("AFFTAG-002", "opening the app once with ?remove_affiliate_tag=on leaves the tag off in this browser — "
         "remembered across a reload, and taken out of the address bar", switch_on)

    def switch_off():
        open_at(app, base + "?remove_affiliate_tag=off")
        check(page.evaluate(SAVED) is None, f"=off didn't remove the setting: {page.evaluate(SAVED)!r}")
        check("remove_affiliate_tag" not in page.evaluate("() => location.search"), page.url)
        check(page.evaluate(LINK) == TAGGED, f"the tag didn't come back: {page.evaluate(LINK)}")
    test("AFFTAG-003", "?remove_affiliate_tag=off puts the tag back", switch_off)

    def contributor():
        open_at(app, base + "?contributor=on")
        check(page.evaluate("() => isContributor() && isTestingTraffic()"), "setup: contributor mode didn't turn on")
        check(page.evaluate(SAVED) is None, "setup: the per-browser setting should be off")
        check(page.evaluate(LINK) == PLAIN, f"the test rig's link still carries a tag: {page.evaluate(LINK)}")
        open_at(app, base + "?contributor=off")
        check(page.evaluate(LINK) == TAGGED, f"contributor mode off, the tag didn't come back: {page.evaluate(LINK)}")
    test("AFFTAG-004", "contributor mode (the test rig) leaves the tag off with no other setting; turned off, it's back",
         contributor)

    def both_switches_at_once():
        open_at(app, base + "?contributor=on&remove_affiliate_tag=on&keep=1")
        check(page.evaluate("() => isContributor()") and page.evaluate(SAVED) == "on",
              "two switches in one address: not both remembered")
        search = page.evaluate("() => location.search")
        check(search == "?keep=1", f"the switches should leave the address and anything else stay: {search!r}")
        open_at(app, base + "?contributor=off&remove_affiliate_tag=off")
    test("AFFTAG-005", "both switches in one address are both remembered and both leave it; anything else in the "
         "address stays", both_switches_at_once)

    # readerwrangler.com, played by a made-up public address whose every request our own server answers
    app.ctx.route(lambda u: u.startswith(PUBLIC),
                  lambda r: r.fulfill(response=r.fetch(url=r.request.url.replace(PUBLIC, f"http://localhost:{app.port}"))))

    def public_address():
        open_at(app, PUBLIC + "/readerwrangler.html")
        check(page.evaluate("() => !isLocalServer() && !isDevSite()"), "setup: the stand-in should be a public address")
        check(page.evaluate(LINK) == TAGGED, f"a public address should carry the app's tag: {page.evaluate(LINK)}")
        open_at(app, PUBLIC + "/readerwrangler.html?remove_affiliate_tag=on&contributor=on")
        check(page.evaluate(SAVED) == "on", "the owner's switch should work on a public address")
        check(not page.evaluate("() => isContributor()") and page.evaluate("() => localStorage.getItem('readerwrangler-contributor')") is None,
              "the contributor switch must stay ignored anywhere but a local server")
        check(page.evaluate(LINK) == PLAIN, f"the owner's browser still gets a tag: {page.evaluate(LINK)}")
        check("remove_affiliate_tag" not in page.evaluate("() => location.search")
              and "contributor" not in page.evaluate("() => location.search"), page.url)
    test("AFFTAG-006", "on a public address (as readerwrangler.com) ?remove_affiliate_tag=on works — the owner's everyday "
         "browsers — while ?contributor=on stays ignored", public_address)

done()
