# Screen test: the bookmarklet's menu always talks to the right Cloud Sync server, and says which copy it is.
# tags: bookmarklet, relay, contributor, privacy, tier 2
# covers: bookmarklet-nav-hub.js, copy-rules.js, amazon-library-fetcher.js, amazon-wishlist-fetcher.js, series-page-fetcher.js, author-bibliography-fetcher.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# 2026-11-29 (Ron's live test of menu v2.2.1): he clicked the DEV bookmarklet, then the PROD one in the same Amazon
# tab. The DEV run left a note on the page (window._RW_RELAY_WORKER_URL = the dev server) that lasts until a reload,
# and the PROD run never cleared it — so production's fetch read from and sent to the DEV server ("0 new books" against
# dev's copy; production got nothing). v2.2.2: a PROD run removes the note; the console names the server on every
# run; and the menu's title carries a DEV / LOCAL badge (Ron's idea — the two menus looked identical).
# The menu script runs on a blank page here, every request refused — nothing reaches Amazon, a relay or the site.
# v2.5.0 (2026-12-31, TODO "The code set decides the cloud server…" — Ron: ONE routine decides the cloud server): the menu
# asks copy-rules.js (cloudServerFor(codeSetOfBookmarklet(target))), loaded from its own copy's address — answered here
# from the file itself, every other request still refused. If it can't load, the run talks to production and says so.
# Still v2.5.0 (unshipped — TODO "Every count says who and which copy", 2026-12-31): the menu's counts and the fetchers'
# carry the label who x which code set (NAVHUB-004/005, 015-017), and a LOCAL or DEV menu asks about a missing contributor
# flag once (NAVHUB-018).
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from playwright.sync_api import sync_playwright   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HUB = open(os.path.join(ROOT, "bookmarklet-nav-hub.js"), encoding="utf-8").read()
DEV_RELAY = "https://readerwrangler-relay-dev.readerwrangler.workers.dev"
RULES = open(os.path.join(ROOT, "copy-rules.js"), encoding="utf-8").read()
rules_asked = []     # every copy-rules.js address the menu asked for


def offline_but_the_rules(route):
    """Everything refused but copy-rules.js, answered from the file (wherever the menu asks for it — recorded)."""
    url = route.request.url
    if url.split("?")[0].endswith("/copy-rules.js"):
        rules_asked.append(url.split("?")[0])
        route.fulfill(status=200, content_type="text/javascript", body=RULES)
    else:
        route.abort()


def run_menu(page, env):
    """One click of a bookmarklet: set its target, run the menu script, and return what the page then holds."""
    page.evaluate("""env => {
        const d = document.getElementById('readerwrangler-nav-dialog'); if (d) d.remove();   // a closed menu
        if (env === null) delete window._READERWRANGLER_TARGET_ENV; else window._READERWRANGLER_TARGET_ENV = env;
    }""", env)
    # the run has decided its server once it names it in the console (v2.5.0: after copy-rules.js has loaded, or failed to)
    with page.expect_console_message(lambda m: "Relay worker" in m.text, timeout=30_000):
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
    page.route("**/*", offline_but_the_rules)               # offline: the logo and anything else are refused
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

    def one_routine_from_its_own_copy():
        rules_asked.clear()
        got = {env: run_menu(page, env)["relay"] for env in ("LOCAL", "DEV", "PROD")}
        check(got == {"LOCAL": DEV_RELAY, "DEV": DEV_RELAY, "PROD": None},
              f"LOCAL and DEV talk to the dev cloud server, PROD to production: {got}")
        check(rules_asked == ["http://localhost:8000/copy-rules.js", "https://ron-l.github.io/readerwranglerdev/copy-rules.js",
                              "https://readerwrangler.com/copy-rules.js"],
              f"each run asked its own copy for the rules: {rules_asked}")
        check("readerwrangler-relay-dev" not in HUB, "the menu writes no server address of its own (copy-rules.js holds it)")
    test("NAVHUB-013", "the menu's server comes from copy-rules.js, loaded from its own copy's address: LOCAL and DEV → the "
         "dev cloud server, PROD → production", one_routine_from_its_own_copy)

    # 2026-12-31 (the coordinator's review): without the rules the menu can't know which cloud server is its own, and
    # guessing production would send a DEV or LOCAL test fetch where real libraries live. So: no fetcher starts — for any
    # bookmarklet, PROD included (one rule) — the load-failure box shows (with its Retry), the console says why, and
    # nothing is sent anywhere. Played on a stand-in of Amazon's library page (answered here, never fetched) with a Cloud
    # Sync Key on the page, so a fetch would load the cloud modules and the fetcher; every request is recorded and refused.
    def rules_missing_means_nothing_starts():
        amazon_page = browser.new_page()
        asked = []

        def library_or_nothing(route):
            url = route.request.url
            if url.startswith("https://www.amazon.com/yourbooks"):
                route.fulfill(status=200, content_type="text/html", body="<html><body><p>a stand-in library page</p></body></html>")
            else:
                asked.append(url.split("?")[0])
                route.abort()
        amazon_page.route("**/*", library_or_nothing)
        said = []
        amazon_page.on("console", lambda m: said.append(m.text))
        try:
            amazon_page.goto("https://www.amazon.com/yourbooks")
            amazon_page.evaluate("""dev => { window._RW_RELAY_WORKER_URL = dev;   // a DEV run's leftover note
                window._RW_RELAY_CHANNEL = '44444444-5555-4666-8777-888888888888';
                window._RW_RELAY_PASSPHRASE = 'screen-test-passphrase'; }""", DEV_RELAY)
            for env in ("PROD", "DEV", "LOCAL"):
                asked.clear()
                said.clear()
                got = run_menu(amazon_page, env)
                check(got["relay"] is None, f"{env}: the leftover dev note is removed first: {got['relay']}")
                amazon_page.click("#runLibrary")
                box = amazon_page.locator("#rw-err-retry")
                box.wait_for(timeout=30_000)
                check(amazon_page.get_by_text("Failed to load library fetcher").count() == 1,
                      f"{env}: the load-failure box (with its Retry) should show")
                started = [u for u in asked if re.search(r"/(relay-[a-z]+|[a-z-]+-fetcher)\.js$", u)]   # (the menu's
                #                                                    logo and first-open count are the menu's own)
                check(not started, f"{env}: without the rules nothing may start — asked for: {started}")
                check(not [u for u in asked if "workers.dev" in u], f"{env}: a request went to a cloud server: {asked}")
                why = [ln for ln in said if "copy-rules.js" in ln and "nothing" in ln]
                check(why, f"{env}: the console should say why: {[ln for ln in said if 'Relay' in ln or 'rules' in ln]}")
                amazon_page.click("#rw-err-cancel")
        finally:
            amazon_page.close()
    test("NAVHUB-014", "copy-rules.js can't load: no fetcher starts, for any bookmarklet (PROD, DEV, LOCAL) — the "
         "load-failure box shows, the console says why, the leftover dev note is removed and nothing goes to either "
         "cloud server", rules_missing_means_nothing_starts)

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

    # v2.2.3 (outside review 4 item 10; Ron 2026-12-02/04): the menu opened for the first time in this browser is
    # counted ONCE — an anonymous tally, labeled prod- or dev- like the app's — with a "counted" note left in the page's
    # storage. A stand-in page at a made-up address (served here, never sent anywhere) so the page has storage.
    # v2.5.0 (TODO "Every count says who and which copy", 2026-12-31): the label is copy-rules.js's countLabel — who (the
    # contributor flag in this site's storage) x which code set (the bookmarklet clicked) — so the count follows the rules'
    # load (answered here from the file); without them nothing is sent (NAVHUB-014's rule). Amazon's pages are stand-ins
    # too, answered here.
    counted = []

    def serve_or_record(route):
        url = route.request.url
        if "menu-test.invalid" in url or url.startswith("https://www.amazon.com/"):
            route.fulfill(status=200, content_type="text/html", body="<html><body><p>a stand-in page</p></body></html>")
        elif url.split("?")[0].endswith("/copy-rules.js"):
            route.fulfill(status=200, content_type="text/javascript", body=RULES)
        else:
            if "goatcounter" in url:
                counted.append(url)
            route.abort()

    def counts_sent(pg, n):
        """The counts sent so far (each as its label + name), once there are at least n — a condition, never a moment."""
        for _ in range(200):
            if len([u for u in counted if "/event/" in u]) >= n:
                break
            pg.wait_for_timeout(50)
        return [u.split("/event/")[1] for u in counted if "/event/" in u]

    page2 = browser.new_page()
    page2.route("**/*", serve_or_record)
    page2.goto("https://menu-test.invalid/")

    def first_open_counted_once():
        run_menu(page2, "PROD")
        first = counts_sent(page2, 1)
        check(first == ["prod-menu-first-open"],
              f"the first menu in this browser should be counted once, as prod-menu-first-open: {first}")
        check(page2.evaluate("() => localStorage.getItem('readerwrangler-menu-counted')") == "1",
              "the 'counted' note isn't in the page's storage")
        run_menu(page2, "PROD")
        page2.wait_for_timeout(300)   # timed on purpose: proving NOTHING more is sent
        check(len(counts_sent(page2, 1)) == 1, f"a second menu was counted again: {counted}")
    test("NAVHUB-004", "the menu's first opening in a browser is counted once (prod-menu-first-open), never again",
         first_open_counted_once)

    def test_copies_say_dev():
        for env in ("DEV", "LOCAL"):
            page2.evaluate("() => localStorage.removeItem('readerwrangler-menu-counted')")
            counted.clear()
            run_menu(page2, env)
            got = counts_sent(page2, 1)
            check(got == ["dev-menu-first-open"], f"a {env} menu's count should say dev- (the dev code set): {got}")
    test("NAVHUB-005", "a DEV or LOCAL menu's count is labeled dev-, so tests never look like newcomers",
         test_copies_say_dev)

    # TODO "Every count says who and which copy" (id 20261230-1925; Ron, 2026-12-31 — docs/design/CODE-SET-AND-CONTRIBUTOR.md
    # §3-4). On Amazon's page our code runs only at the click, so the menu moves the contributor query parameter from the page's
    # address into amazon.com's storage; its counts — and every fetcher's, through rwCount — carry countLabel(the
    # bookmarklet's code set, that flag).
    FLAG = "readerwrangler-contributor"
    FETCHER = open(os.path.join(ROOT, "amazon-library-fetcher.js"), encoding="utf-8").read()
    RW_COUNT = re.search(r"^function rwCount\(name\) \{\n(?:(?:    .*)?\n)*?\}\n", FETCHER, re.M).group(0)

    def switch_moved_into_amazon_storage():
        collections = "https://www.amazon.com/hz/mycd/digital-console/contentlist/booksAll/dateDsc/"
        stored = f"() => localStorage.getItem('{FLAG}')"
        page2.goto(collections + "?ref_=a%2Cb+c&contributor=true&x=1#top")
        page2.evaluate(f"() => {{ localStorage.removeItem('{FLAG}'); window.notReloaded = true; }}")
        run_menu(page2, "PROD")
        check(page2.evaluate(stored) == "true", f"?contributor=true wasn't saved in amazon.com's storage: {page2.evaluate(stored)!r}")
        href = page2.evaluate("() => location.href")
        check(href == collections + "?ref_=a%2Cb+c&x=1#top",
              f"only the query parameter should leave the address, the rest of Amazon's kept as it was: {href}")
        check(page2.evaluate("() => window.notReloaded === true"), "the page was reloaded")
        # Ron, 2027-01-01: off means off — it stores 'false' (never asked again); and every word of copy-rules.js switchValue
        for word, want in (("false", "false"), ("YES", "true"), ("off", "false"), ("%20Set%20", "true"), ("Reset", "false"),
                           ("on", "true"), ("no", "false")):
            page2.goto(f"https://www.amazon.com/yourbooks?contributor={word}")
            run_menu(page2, "PROD")
            check(page2.evaluate(stored) == want, f"?contributor={word} should store {want!r}: {page2.evaluate(stored)!r}")
            check(page2.evaluate("() => location.href") == "https://www.amazon.com/yourbooks",
                  f"?contributor={word} should leave the address: {page2.evaluate('() => location.href')}")
        said = []
        page2.on("console", lambda m: said.append(m.text))
        page2.goto("https://www.amazon.com/yourbooks?contributor=maybe")
        run_menu(page2, "PROD")
        check(page2.evaluate(stored) == "false" and "contributor=maybe" in page2.evaluate("() => location.href"),
              "a word the query parameter doesn't take is left alone, in the address and in storage")
        check([ln for ln in said if "?contributor=maybe" in ln and "true, on, set or yes" in ln],
              f"the console should say which words it takes: {said}")
        page2.evaluate(f"() => localStorage.removeItem('{FLAG}')")
    test("NAVHUB-015", "?contributor=true in an Amazon page's address is saved in amazon.com's storage and taken out of the "
         "address (the rest of it kept, no reload); =false stores 'false'; every one of its words works, an unknown one changes "
         "nothing and the console names the words", switch_moved_into_amazon_storage)

    def labels_from_the_menu():
        page2.goto("https://www.amazon.com/yourbooks")
        LABELS = {("PROD", False): "prod-", ("DEV", False): "dev-", ("LOCAL", False): "dev-",
                  ("PROD", True): "contributor-prod-", ("DEV", True): "contributor-dev-", ("LOCAL", True): "contributor-dev-"}
        for (env, flag), label in LABELS.items():
            page2.evaluate(f"""on => {{ localStorage.removeItem('readerwrangler-menu-counted');
                on ? localStorage.setItem('{FLAG}', 'true') : localStorage.removeItem('{FLAG}'); }}""", flag)
            counted.clear()
            run_menu(page2, env)
            counts_sent(page2, 1)
            page2.add_script_tag(content=RW_COUNT)            # a fetcher's own rwCount, as the fetcher file defines it
            page2.evaluate("() => rwCount('library-fetcher-completed')")
            got = counts_sent(page2, 2)
            where = f"{env}, contributor flag {'set' if flag else 'not set'}"
            check(got == [label + "menu-first-open", label + "library-fetcher-completed"],
                  f"{where}: the menu's count and a fetcher's should both say {label}: {got}")
        # the flag set after the menu opened: the next count says so at once (asked at each count, never kept)
        page2.evaluate(f"() => localStorage.removeItem('{FLAG}')")
        run_menu(page2, "DEV")
        counted.clear()
        page2.evaluate(f"() => {{ localStorage.setItem('{FLAG}', 'true'); rwCount('fetch-delisted'); }}")
        check(counts_sent(page2, 1) == ["contributor-dev-fetch-delisted"], f"the flag didn't take effect at once: {counted}")
        # typed into amazon.com's storage by hand (Ron, 2027-01-01: read through switchValue) — and an old 'on' note
        for typed, label in ((" Yes ", "contributor-dev-"), ("on", "contributor-dev-"), ("RESET", "dev-"), ("maybe", "dev-")):
            counted.clear()
            page2.evaluate(f"(v) => {{ localStorage.setItem('{FLAG}', v); rwCount('fetch-delisted'); }}", typed)
            check(counts_sent(page2, 1) == [label + "fetch-delisted"], f"a stored {typed!r} should label {label}: {counted}")
        page2.evaluate(f"() => localStorage.removeItem('{FLAG}')")
    test("NAVHUB-016", "counts from a PROD / DEV / LOCAL menu, flag set or not (any of its words, typed by hand too), carry prod- / dev- / contributor-prod- / "
         "contributor-dev- — the menu's first opening and a fetcher's count (through the menu's function) alike",
         labels_from_the_menu)

    def without_the_menu_unlabeled():
        page2.goto("https://www.amazon.com/yourbooks")             # a fresh page: no menu ran here
        counted.clear()
        page2.add_script_tag(content=RW_COUNT)
        page2.evaluate("() => rwCount('library-fetcher-completed')")
        check(counts_sent(page2, 1) == ["unlabeled-library-fetcher-completed"],
              f"a fetcher run without the menu should send unlabeled-: {counted}")
    test("NAVHUB-017", "a fetcher run without the menu sends its counts as unlabeled-", without_the_menu_unlabeled)

    # The nudge (Ron, 2026-12-31: "Option 1 please"; his words — GLOSSARY.md): a menu from a LOCAL or DEV bookmarklet, with
    # no answer saved on amazon.com, asks once. [Set flag] stores 'true' (the next count is contributor-); [Not me] stores
    # 'false' in the same note (Ron, 2027-01-01: the flag's three states), as ?contributor=false does; a PROD menu never asks.
    ASK = "This copy runs development code. Set the contributor mode flag in this browser?"
    SET_TIP = ('The flag puts "contributor-" in front of the usage counts this browser sends, so we can tell a '
               "contributor's use from real users'.")

    def ask_after(env):
        """Click a bookmarklet of `env`; the menu's question about the flag, if it asks (its words, buttons and tips)."""
        run_menu(page2, env)
        return page2.evaluate("""() => { const a = document.querySelector('[data-rw-contributor-ask]');
            if (!a) return null;
            const b = [...a.querySelectorAll('button')];
            return { words: a.querySelector('[data-rw-ask-words]').innerText.trim(), buttons: b.map(x => x.innerText.trim()),
                     tips: b.map(x => x.title) }; }""")

    def asking_now():
        return page2.locator("[data-rw-contributor-ask]").count() > 0

    def menu_nudge():
        page2.goto("https://www.amazon.com/yourbooks")
        page2.evaluate(f"() => localStorage.removeItem('{FLAG}')")
        check(ask_after("PROD") is None, "a PROD menu asked about the flag")
        ask = ask_after("LOCAL")
        check(ask and ask["words"] == ASK, f"a LOCAL menu with no answer should ask, in Ron's words: {ask}")
        check(ask["buttons"] == ["Not me", "Set flag"] and ask["tips"][1] == SET_TIP, f"its two buttons and the tip: {ask}")
        page2.click("[data-rw-contributor-ask] >> text=Set flag")
        check(page2.evaluate(f"() => localStorage.getItem('{FLAG}')") == "true", "[Set flag] should store 'true'")
        check(not asking_now() and page2.locator("#readerwrangler-nav-dialog").count() == 1,
              "the question should go, the menu stay")
        counted.clear()
        page2.evaluate("() => window._RW_COUNT('fetch-delisted')")
        check(counts_sent(page2, 1) == ["contributor-dev-fetch-delisted"], f"the next count isn't contributor-: {counted}")
        check(ask_after("DEV") is None, "asked again with the flag set")
        page2.evaluate(f"() => localStorage.removeItem('{FLAG}')")
        check(ask_after("DEV"), "a DEV menu with no answer should ask")
        page2.click("[data-rw-contributor-ask] >> text=Not me")
        check(page2.evaluate(f"() => localStorage.getItem('{FLAG}')") == "false", "[Not me] should store 'false'")
        check(not asking_now(), "the question should go")
        for env in ("LOCAL", "DEV"):
            check(ask_after(env) is None, f"{env}: asked again after Not me")
        counted.clear()
        page2.evaluate("() => window._RW_COUNT('fetch-delisted')")
        check(counts_sent(page2, 1) == ["dev-fetch-delisted"], f"after Not me the counts are a real person's: {counted}")
        page2.evaluate(f"() => localStorage.removeItem('{FLAG}')")
        page2.goto("https://www.amazon.com/yourbooks?contributor=off")    # off means off: stored 'false', never asked
        check(ask_after("LOCAL") is None, "a LOCAL menu asked after ?contributor=off")
        page2.evaluate(f"() => localStorage.removeItem('{FLAG}')")
    test("NAVHUB-018", "the nudge in the menu: a LOCAL or DEV menu with no answer asks once; [Set flag] stores 'true' (the "
         "next count contributor-), [Not me] 'false'; neither asks again, nor does ?contributor=off; a PROD menu never "
         "asks", menu_nudge)

    # v2.3.0 (Ron, 2026-12-04): "after a fetch I go for the bookmarklet again, though Import is in File" — opened on
    # ReaderWrangler itself, the menu says where its menus are, greys out Launch App (why in its tip), and offers the
    # waiting books' Import them when the app shows one. A stand-in page carrying the app's marker, nothing loaded.
    # v2.4.1 (the coordinator's review, 2026-12-29 — BLOCKING): the marker alone proves nothing (any site can carry it), so
    # each stand-in is now served at a real ADDRESS — ReaderWrangler's own copies (readerwrangler.com, the dev site,
    # localhost:8000) or a look-alike elsewhere — the rest of the network still refused.
    APP_PAGE = ('<html><head><meta name="readerwrangler-page" content="app"></head><body>{}'
                '<script>window.appImports = 0;</script></body></html>')
    WAITING = '<button data-waiting-import onclick="window.appImports++">Import them</button>'
    PROD_APP = "https://readerwrangler.com/readerwrangler.html"
    DEV_APP = "https://ron-l.github.io/readerwranglerdev/readerwrangler.html"
    LOOK_ALIKE = "https://readerwrangler.example.com/readerwrangler.html"

    def show(url, html):
        """`html` served at `url` (only that address answers), and the page opened there."""
        page.unroute_all()
        page.route("**/*", lambda route: route.abort())
        page.route(url, lambda route: route.fulfill(status=200, content_type="text/html", body=html))
        page.goto(url)

    def menu_facts(pg):
        return pg.evaluate("""() => {
            const d = document.getElementById('readerwrangler-nav-dialog');
            const notice = d.querySelector('[data-rw-in-app]');
            const launch = d.querySelector('#launchApp');
            return { notice: notice ? notice.innerText : null, launchDisabled: launch.disabled, launchTip: launch.title,
                     importWaiting: !!d.querySelector('#importWaiting') };
        }""")

    def in_app_says_so():
        show(PROD_APP, APP_PAGE.format(""))
        run_menu(page, "PROD")
        f = menu_facts(page)
        check(f["notice"] and "You're in ReaderWrangler." in f["notice"] and "File, View, Tools, Help" in f["notice"],
              f"the notice should say where the menus are: {f['notice']!r}")
        check(f["launchDisabled"] and f["launchTip"] == "You're already in ReaderWrangler",
              f"Launch App should be greyed out, saying why: {f}")
        check(not f["importWaiting"], "no books waiting: no Import them in the menu")
        page.set_content("<html><body><p>a page that isn't the app</p></body></html>")
        run_menu(page, "PROD")
        f = menu_facts(page)
        check(f["notice"] is None and not f["launchDisabled"], f"elsewhere: no notice, Launch App works: {f}")
    test("NAVHUB-006", "opened on ReaderWrangler itself: a notice pointing to its menus, and Launch App greyed out "
         "with why", in_app_says_so)

    def waiting_books_offered():
        show(PROD_APP, APP_PAGE.format(WAITING))
        run_menu(page, "PROD")
        check(menu_facts(page)["importWaiting"], "books waiting: the menu should offer Import them")
        page.click("#importWaiting")
        check(page.evaluate("() => window.appImports") == 1, "the menu's Import them should press the app's own button")
        check(page.evaluate("() => !document.getElementById('readerwrangler-nav-dialog')"), "the menu should close")
    test("NAVHUB-007", "on ReaderWrangler with books waiting, the menu's Import them runs the app's own import",
         waiting_books_offered)

    # v2.4.0 (TODO #044 item 7 "the key comes back first"; plan-restore-whole.md step 6): on ReaderWrangler, the menu hands
    # its Cloud Sync Key to the app's one receiving function (window.ReaderWranglerApp.receiveKey), which answers 'asked'
    # (no key there — the app asks; no menu here), 'already' (the usual menu) or 'otherSite' (said; nothing handed). A
    # stand-in app answers as told and records what it was given. The page's own cloud server is left alone.
    # v2.4.1 (BLOCKING review): ONLY at the bookmarklet's own copy's address — never on a page that merely claims to be
    # ReaderWrangler.
    RECEIVER = ('<script>window.handed = []; window._RW_RELAY_WORKER_URL = "http://the-app-s-own-server";'
                'window.ReaderWranglerApp = { receiveKey(k) { window.handed.push(k); return "ANSWER"; } };</script>')
    KEY = {"channelId": "44444444-5555-4666-8777-888888888888", "passphrase": "screen-test-passphrase"}
    HANDED = "() => window.handed"

    def with_key(pg, env):
        pg.evaluate("""() => { window._RW_RELAY_CHANNEL = '44444444-5555-4666-8777-888888888888';
                               window._RW_RELAY_PASSPHRASE = 'screen-test-passphrase'; }""")
        return run_menu(pg, env)

    def hands_the_key():
        show(PROD_APP, APP_PAGE.format(RECEIVER.replace("ANSWER", "asked")))
        got = with_key(page, "PROD")
        handed = page.evaluate(HANDED)
        check(handed == [dict(KEY, env="PROD")], f"what the app was handed: {handed}")
        check(got["title"] is None, f"a menu was shown although the app asks: {got['title']!r}")
        check(got["relay"] == "http://the-app-s-own-server", f"the page's cloud server was changed: {got['relay']!r}")
        show(DEV_APP, APP_PAGE.format(RECEIVER.replace("ANSWER", "asked")))
        with_key(page, "DEV")
        check(page.evaluate(HANDED) == [dict(KEY, env="DEV")], "a DEV bookmarklet on the dev site: not handed")
    test("NAVHUB-008", "on the bookmarklet's own copy of ReaderWrangler (its address) with no key there, the menu hands "
         "its key to the app (which asks) and shows no menu; the page's cloud server is left alone", hands_the_key)

    def already_has_one():
        show(PROD_APP, APP_PAGE.format(RECEIVER.replace("ANSWER", "already")))
        with_key(page, "PROD")
        f = menu_facts(page)
        check(f["notice"] and "You're in ReaderWrangler." in f["notice"], "the usual menu, with its notice, should show")
        check(page.evaluate("() => !document.querySelector('[data-rw-other-copy]')"), "an 'another copy' line was shown")
    test("NAVHUB-009", "on its own copy that has its key: the usual menu, nothing more", already_has_one)

    def another_copy():
        show(PROD_APP, APP_PAGE.format(RECEIVER.replace("ANSWER", "otherSite")))
        got = with_key(page, "LOCAL")
        line = page.evaluate("() => (document.querySelector('[data-rw-other-copy]') || {}).innerText || null")
        check(line and "belongs to another copy of ReaderWrangler (LOCAL)" in line
              and "doesn't give its Cloud Sync Key to this one" in line, f"the menu doesn't say so: {line!r}")
        check(page.evaluate(HANDED) == [], "the key was handed to another copy (receiveKey was called)")
        check(got["relay"] == "http://the-app-s-own-server", f"a LOCAL run moved the page to another server: {got['relay']!r}")
    test("NAVHUB-010", "a bookmarklet of another copy (LOCAL) on readerwrangler.com: the menu says so; receiveKey is never "
         "called, the page's server left alone", another_copy)

    def no_key_no_handing():
        show(PROD_APP, APP_PAGE.format(RECEIVER.replace("ANSWER", "asked")))
        page.evaluate("() => { delete window._RW_RELAY_CHANNEL; delete window._RW_RELAY_PASSPHRASE; }")
        run_menu(page, "PROD")
        check(page.evaluate(HANDED) == [], "a bookmarklet without a key handed something")
        check(menu_facts(page)["notice"], "the usual menu should show")
    test("NAVHUB-011", "a bookmarklet without a key hands nothing (the usual menu)", no_key_no_handing)

    def a_look_alike_gets_nothing():
        # any site can carry the marker and define receiveKey: this one records whatever it is given
        show(LOOK_ALIKE, APP_PAGE.format(RECEIVER.replace("ANSWER", "asked")))
        with_key(page, "PROD")
        check(page.evaluate(HANDED) == [], f"the look-alike was handed the key: {page.evaluate(HANDED)}")
        f = menu_facts(page)
        check(f["notice"] is None and not f["launchDisabled"], f"the look-alike was treated as ReaderWrangler: {f}")
        check(page.evaluate("() => !document.querySelector('[data-rw-other-copy]')"), "the look-alike was called a copy")
        # (the same page at no address at all — about:blank — gets nothing either)
        page.set_content(APP_PAGE.format(RECEIVER.replace("ANSWER", "asked")))
        with_key(page, "PROD")
        check(page.evaluate(HANDED) == [], "a page at no address was handed the key")
    test("NAVHUB-012", "a look-alike page — the marker and a receiveKey, at another address — is never handed the key and "
         "is treated as any page", a_look_alike_gets_nothing)

    browser.close()

done()
