# Screen test: a phone visitor is told the setup happens on a computer first, and can send the link to one.
# tags: phone, site, words, tier 2
# covers: index.html, mobile.js, sendToComputer.js, readerwrangler.html
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# 2026-12-01 (outside review 4, item 3 of its "before launch" list; Ron's wording): about half the people who follow a
# link are on a phone, where the setup can't be done (no bookmarks bar for the bookmarklet), and nothing said so —
# "Get Started" led to "Pair with your desktop to sync your library". Now the landing page (phone-sized, touch only)
# and the phone's first screen say "First set up ReaderWrangler and organize your library on a computer…", with a
# button that hands the site's address to the phone's own share sheet (or its mail app) — we send nothing.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import FORBIDDEN_HOSTS, LIMIT_MS, App   # noqa: E402

SENTENCE = ("First set up ReaderWrangler and organize your library on a computer, in Chrome or Edge. "
            "Then your library is on your phone too, to browse.")
SEND_WORDS = "Send this link to my computer"   # Ron, 2026-12-10 (Q-063): these words on every send button, from one place
PHONE = dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
# records what the share sheet was handed, instead of opening one
SHARE_STUB = "window._shared = []; navigator.share = (d) => { window._shared.push(d); return Promise.resolve(); };"

with App() as app:
    base = app.page.url.split("readerwrangler.html")[0]

    def browser(**opts):
        ctx = app.browser.new_context(**opts)
        ctx.route(lambda u: "goatcounter" in u or "gc.zgo.at" in u, lambda r: r.fulfill(status=204, body=""))
        ctx.route(lambda u: bool(FORBIDDEN_HOSTS.search(u.split("/")[2] if "://" in u else "")), App._block)
        ctx.add_init_script(SHARE_STUB)
        return ctx, ctx.new_page()

    def landing_on_a_phone():
        ctx, page = browser(**PHONE)
        page.goto(base + "index.html")
        box = page.locator("[data-phone-first]")
        box.wait_for(timeout=LIMIT_MS)
        check(box.is_visible(), "the phone box isn't shown on a phone")
        check(SENTENCE in " ".join(box.inner_text().split()), f"the sentence isn't Ron's: {box.inner_text()!r}")
        box.get_by_role("button", name=SEND_WORDS, exact=True).click()
        shared = page.evaluate("() => window._shared")
        check(shared and shared[0].get("url") == base, f"the share sheet should get the site's front page {base}: {shared}")
        ctx.close()
    test("PHONEFIRST-001", "on a phone, the landing page says the setup happens on a computer first, and its button "
         "hands the site's address to the phone's share sheet", landing_on_a_phone)

    def landing_on_a_computer():
        for name, opts in (("a computer", dict(viewport={"width": 1366, "height": 768})),
                           ("a narrow computer window", dict(viewport={"width": 600, "height": 800}))):
            ctx, page = browser(**opts)
            page.goto(base + "index.html")
            page.locator(".hero").wait_for(timeout=LIMIT_MS)
            check(not page.locator("[data-phone-first]").is_visible(), f"the phone box shows on {name}")
            ctx.close()
    test("PHONEFIRST-002", "on a computer — wide, or a narrow window with a mouse — the phone box stays hidden",
         landing_on_a_computer)

    def phone_first_screen():
        ctx, page = browser(**PHONE)          # nothing saved, no key: the phone's pairing screen
        page.goto(base + "readerwrangler.html")
        page.get_by_text("New here?").wait_for(timeout=LIMIT_MS)
        text = " ".join(page.locator("body").inner_text().split())
        check(SENTENCE in text, "the phone's first screen doesn't say the setup happens on a computer first")
        check("Already set up on your computer? Pair to bring your library here." in text,
              "the pairing isn't introduced for people who already set up")
        check("Pair with your desktop" not in text, "the old 'desktop' line is still there")
        page.get_by_role("button", name=SEND_WORDS, exact=True).click()
        shared = page.evaluate("() => window._shared")
        check(shared and shared[0].get("url") == base, f"the share sheet should get the site's front page {base}: {shared}")
        ctx.close()
    test("PHONEFIRST-003", "the phone's first screen says the same, offers to send the link, and introduces pairing "
         "for people who already set up", phone_first_screen)

done()
