# Screen test: the affiliate tag on Amazon links — the app's own tag for everyone, left off on the test rig and in the
# owner's own browsers, the real page's answer (readerwrangler.html isAffiliateTagOff, asked by uiHelpers.js getAmazonUrl).
# tags: amazon, links, contributor, tier 2
# covers: readerwrangler.html, uiHelpers.js, environment.js, codeset.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# 7.35.0 — TODO "Leave the affiliate tag off Amazon links on the test rig" (20261021-1401) and "Switch the affiliate tag
# to readerwrangler-20" (20261021-1401a). Decided (Ron + Claude, 2026-10-21; widened 2026-11-20): the tag is left off
# when the page's central check says this is testing (contributor mode — a local server AND this browser's contributor
# flag — or the dev site); a plain local server is a self-hoster and gets production behavior, tag included. And off in
# any browser where the owner turned on remove_affiliate_tag — set the way the contributor flag is set: open the app once
# with ?remove_affiliate_tag=true (or =false; on/off, yes/no and set/reset work too — copy-rules.js switchValue, Ron
# 2027-01-01), remembered in this browser as 'true' / 'false', then taken out of the address bar. It works on every
# address: it is for the owner's everyday browsers on readerwrangler.com (since 7.41.0 the contributor flag does too).
# The function itself, and "one place builds the link": test/amazonUrl.test.js.
#
# 7.35.0-alpha.2 (Ron's verdict on review-queue Q-051, 2026-12-09: "Keep on share and copy") - in a browser where the tag
# is off, a link the person SHARES or COPIES for someone else still carries it (a friend's purchase is a real referral);
# only the links the person opens are plain. AFFTAG-007..008 press the real Share and Copy items (uiHelpers.js
# getAmazonShareUrl) and the real open links (getAmazonUrl) on a restored library.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import APP_TIMEOUT_MS, FIXTURE, LIMIT_MS, App   # noqa: E402

ASIN = "B001ODEQ7A"
TAGGED = f"https://www.amazon.com/dp/{ASIN}?tag=readerwrangler-20"
PLAIN = f"https://www.amazon.com/dp/{ASIN}"
KEY = "readerwrangler-remove-affiliate-tag"
LINK = f"() => getAmazonUrl('{ASIN}')"
SAVED = f"() => localStorage.getItem('{KEY}')"
PUBLIC = "http://rw-public-address.example"     # a stand-in for readerwrangler.com: not a local server, not the dev site


def open_at(app, url):
    # 2026-12-10: not the page's full "load" (every outside download — fonts, libraries); AFFTAG-006 timed out at exactly
    # that step twice on bad network days (release-7.35.0's merge, sprint-14's). The app being ready is the next line.
    app.page.goto(url, timeout=APP_TIMEOUT_MS, wait_until="domcontentloaded")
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
        open_at(app, base + "?remove_affiliate_tag=true")
        check("remove_affiliate_tag" not in page.evaluate("() => location.search"),
              f"the switch is still in the address bar: {page.url}")
        check(page.evaluate(SAVED) == "true", f"the query parameter wasn't remembered in this browser: {page.evaluate(SAVED)!r}")
        check(page.evaluate(LINK) == PLAIN, f"the link still carries a tag: {page.evaluate(LINK)}")
        app.reload()
        check(page.evaluate(LINK) == PLAIN, f"after a reload the tag came back: {page.evaluate(LINK)}")
    test("AFFTAG-002", "opening the app once with ?remove_affiliate_tag=true leaves the tag off in this browser — "
         "remembered across a reload, and taken out of the address bar", switch_on)

    def switch_off():
        open_at(app, base + "?remove_affiliate_tag=false")
        check(page.evaluate(SAVED) == "false", f"=false should store 'false': {page.evaluate(SAVED)!r}")
        check("remove_affiliate_tag" not in page.evaluate("() => location.search"), page.url)
        check(page.evaluate(LINK) == TAGGED, f"the tag didn't come back: {page.evaluate(LINK)}")
    test("AFFTAG-003", "?remove_affiliate_tag=false puts the tag back", switch_off)

    def contributor():
        open_at(app, base + "?contributor=true")
        check(page.evaluate("() => isContributor() && countsAsContributor()"), "setup: contributor mode didn't turn on")
        check(page.evaluate(SAVED) in (None, "false"), "setup: the per-browser setting should be off")
        check(page.evaluate(LINK) == PLAIN, f"the test rig's link still carries a tag: {page.evaluate(LINK)}")
        open_at(app, base + "?contributor=false")
        check(page.evaluate(LINK) == TAGGED, f"contributor mode off, the tag didn't come back: {page.evaluate(LINK)}")
    test("AFFTAG-004", "contributor mode (the test rig) leaves the tag off with no other setting; turned off, it's back",
         contributor)

    def both_switches_at_once():
        open_at(app, base + "?contributor=true&remove_affiliate_tag=true&keep=1")
        check(page.evaluate("() => isContributor()") and page.evaluate(SAVED) == "true",
              "two switches in one address: not both remembered")
        search = page.evaluate("() => location.search")
        check(search == "?keep=1", f"the switches should leave the address and anything else stay: {search!r}")
        open_at(app, base + "?contributor=false&remove_affiliate_tag=false")
    test("AFFTAG-005", "both switches in one address are both remembered and both leave it; anything else in the "
         "address stays", both_switches_at_once)

    # Ron, 2026-12-31 (TODO "The code set decides the cloud server, the bookmarklets and the look"): test clicks shouldn't
    # earn referrals — the tag is off whenever the code set is dev (a copy of the dev code, the dev site) OR the contributor
    # flag is set; a private user's copy (the prod code set, rw.App's default) keeps it (AFFTAG-001).
    def dev_code_set():
        app.code_set = "dev"
        try:
            open_at(app, base)
            check(page.evaluate("() => codeSet() === 'dev' && !isContributor()"),
                  "setup: a copy of the dev code, the contributor flag off")
            check(page.evaluate(SAVED) in (None, "false"), "setup: the per-browser setting should be off")
            check(page.evaluate(LINK) == PLAIN, f"a copy of the dev code still puts the tag on: {page.evaluate(LINK)}")
        finally:
            app.code_set = "prod"
            open_at(app, base)
        check(page.evaluate(LINK) == TAGGED, f"back on the prod code set, the tag should be back: {page.evaluate(LINK)}")
    test("AFFTAG-009", "a copy of the dev code leaves the tag off with the contributor flag off (test clicks earn no "
         "referrals); a private user's copy keeps it", dev_code_set)

    # --- shared and copied links keep the tag in a tag-off browser; opened links don't (Q-051) -------------------------
    BOOK, BOOK_ASIN = "Good Omens", "TST0000005"               # test/fixtures/make-small-fixture.js
    SECOND, SECOND_ASIN = "A Book With No Description", "TST0000018"

    def tagged(asin):
        return f"https://www.amazon.com/dp/{asin}?tag=readerwrangler-20"

    def plain(asin):
        return f"https://www.amazon.com/dp/{asin}"

    open_at(app, base + "?remove_affiliate_tag=true")
    app.restore(FIXTURE)
    app.menu("View", "List View").click()
    all_books = page.get_by_text("All Books", exact=True).first
    app.click_reachable(all_books)
    page.wait_for_function("el => !!el.closest('.bg-blue-100')", arg=all_books.element_handle(), timeout=APP_TIMEOUT_MS)
    app.stub_outside()
    # the system's share sheet, recorded like the clipboard (headless Chrome may have none: then the Share… item isn't
    # drawn) — set before any menu draws, so the menus offer Share…
    page.evaluate("""() => { window._shared = []; Object.defineProperty(navigator, 'share', { configurable: true,
        value: async (d) => { window._shared.push(d.text || ''); } }); }""")

    def book_window_share_and_copy():
        check(page.evaluate("() => isAffiliateTagOff()"), "setup: the tag should be off in this browser")
        page.locator("tbody tr", has_text=BOOK).first.dblclick()
        page.get_by_role("button", name="Copy title").wait_for(timeout=LIMIT_MS)
        try:
            opened = page.locator('a[title="View on Amazon"]').first.get_attribute("href")
            check(opened == plain(BOOK_ASIN), f"the book window's own link (opened by the person) carries a tag: {opened}")
            share = page.get_by_title("Share this book")
            c0 = len(app.copied())
            app.click_reachable(share)
            app.click_reachable(page.get_by_role("menuitem").filter(has_text="Copy Amazon Link").first)
            app.until(lambda: len(app.copied()) > c0)
            check(app.copied()[-1] == tagged(BOOK_ASIN), f"Copy Amazon Link copied {app.copied()[-1]!r}")
            app.click_reachable(share)
            app.click_reachable(page.get_by_role("menuitem").filter(has_text="Share…").first)
            app.until(lambda: page.evaluate("() => window._shared.length") > 0)
            text = page.evaluate("() => window._shared[window._shared.length - 1]")
            check(f"View on Amazon: {tagged(BOOK_ASIN)}" in text, f"Share… sent {text!r}")
            app.click_reachable(share)
            app.click_reachable(page.get_by_role("menuitem").filter(has_text="Email to a Friend").first)
            window = page.get_by_role("heading", name="Share by Email")
            window.wait_for(timeout=LIMIT_MS)
            c1 = len(app.copied())
            app.click_reachable(page.get_by_role("button", name="Copy to clipboard"))
            app.until(lambda: len(app.copied()) > c1)
            check(f"View on Amazon: {tagged(BOOK_ASIN)}" in app.copied()[-1], f"Email to a Friend copied {app.copied()[-1]!r}")
            window.wait_for(state="detached", timeout=LIMIT_MS)
        finally:
            page.keyboard.press("Escape")
            page.get_by_role("button", name="Copy title").wait_for(state="detached", timeout=LIMIT_MS)
    test("AFFTAG-007", "a tag-off browser, the book window: Share ▾ → Copy Amazon Link, Share… and Email to a Friend all "
         "carry readerwrangler-20 (a friend's purchase is a referral); the window's own link to Amazon is plain",
         book_window_share_and_copy)

    def right_click_share_and_copy():
        menu = page.get_by_role("menu", name="Book options")
        page.locator("tbody tr", has_text=BOOK).first.click()
        page.locator("tbody tr", has_text=BOOK).first.click(button="right")
        menu.wait_for(timeout=LIMIT_MS)
        o0 = len(app.opened())
        app.click_reachable(menu.get_by_role("menuitem").filter(has_text="Open in Amazon").first)
        app.until(lambda: len(app.opened()) > o0)
        check(app.opened()[-1][0] == plain(BOOK_ASIN), f"Open in Amazon opened {app.opened()[-1]!r}")
        page.locator("tbody tr", has_text=SECOND).first.click(modifiers=["Control"])
        page.locator("tbody tr", has_text=BOOK).first.click(button="right")
        menu.wait_for(timeout=LIMIT_MS)
        app.hover(menu.locator(".submenu-trigger", has_text="Share").first)
        sub = page.locator('[aria-label="Share options"]')
        sub.wait_for(timeout=LIMIT_MS)
        c0 = len(app.copied())
        try:
            app.click_reachable(sub.get_by_text("Copy Amazon Links", exact=True).first)
            app.until(lambda: len(app.copied()) > c0)
            got = sorted(app.copied()[-1].splitlines())
            check(got == sorted([tagged(BOOK_ASIN), tagged(SECOND_ASIN)]), f"Copy Amazon Links copied {got!r}")
        finally:
            page.keyboard.press("Escape")
    test("AFFTAG-008", "a tag-off browser, the right-click menu: Share ▶ Copy Amazon Links (2 books) carry "
         "readerwrangler-20; Open in Amazon is plain", right_click_share_and_copy)

    open_at(app, base + "?remove_affiliate_tag=false")

    # readerwrangler.com, played by a made-up public address whose every request our own server answers
    app.ctx.route(lambda u: u.startswith(PUBLIC),
                  lambda r: r.fulfill(response=r.fetch(url=r.request.url.replace(PUBLIC, f"http://localhost:{app.port}"))))

    def public_address():
        open_at(app, PUBLIC + "/readerwrangler.html")
        check(page.evaluate("() => !isLocalServer() && !isDevSite()"), "setup: the stand-in should be a public address")
        check(page.evaluate(LINK) == TAGGED, f"a public address should carry the app's tag: {page.evaluate(LINK)}")
        open_at(app, PUBLIC + "/readerwrangler.html?remove_affiliate_tag=true&contributor=true")
        check(page.evaluate(SAVED) == "true", "the owner's query parameter should work on a public address")
        # 7.41.0 (TODO "Every count says who and which copy", Ron 2026-12-31): the contributor query parameter is saved on every
        # address now — there it labels only the counts: no contributor mode (isContributor), so it leaves the tag alone
        check(not page.evaluate("() => isContributor()")
              and page.evaluate("() => localStorage.getItem('readerwrangler-contributor')") == "true",
              "the contributor query parameter should be saved here, with no contributor mode off a local server")
        check(page.evaluate(LINK) == PLAIN, f"the owner's browser still gets a tag: {page.evaluate(LINK)}")
        check("remove_affiliate_tag" not in page.evaluate("() => location.search")
              and "contributor" not in page.evaluate("() => location.search"), page.url)
        open_at(app, PUBLIC + "/readerwrangler.html?remove_affiliate_tag=false")
        check(page.evaluate(LINK) == TAGGED,
              f"the contributor flag alone took the tag off a public address: {page.evaluate(LINK)}")
        open_at(app, PUBLIC + "/readerwrangler.html?contributor=false")
    test("AFFTAG-006", "on a public address (as readerwrangler.com) ?remove_affiliate_tag=true works — the owner's everyday "
         "browsers — while ?contributor=true, saved there now, labels only the counts (the tag stays)", public_address)

done()
