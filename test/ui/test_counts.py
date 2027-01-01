# Screen test: every count the app sends says who and which copy; the contributor query parameter works on every site and, off a
# local copy, changes only the labels; and a dev folder's copy asks once about a missing contributor flag.
# tags: contributor, privacy, environment, tier 2
# covers: copy-rules.js, environment.js, readerwrangler.html, readerwrangler.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# TODO "Every count says who and which copy: real use or a contributor, production or dev" (id 20261230-1925; Ron,
# 2026-12-31 — docs/design/CODE-SET-AND-CONTRIBUTOR.md §3-4). The label is who x which code set (copy-rules.js countLabel):
# prod- / dev- for a real person, contributor-prod- / contributor-dev- for a contributor. Who is only the contributor flag,
# now saved on every site by ?contributor=true / =false (on/off, yes/no, set/reset work too); off a local copy it changes nothing but the labels — no developer aids,
# no test query parameters (a test one wrote over Ron's folders on 2026-12-27), the code set's cloud server, bookmarklets and look.
# The nudge: on a local copy of the dev code, a missing flag is asked about once — [Set flag] / [Not me] (Ron's words).
# readerwrangler.com and the dev site are played by routed addresses answered from our own server (test_code_set.py).
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import APP_TIMEOUT_MS, App   # noqa: E402

PUBLIC = "https://rw-public-address.example"           # a stand-in for readerwrangler.com (https, as it is)
DEV_SITE = "https://ron-l.github.io/readerwranglerdev"  # the dev site's real address, answered locally
FLAG = "readerwrangler-contributor"
STORED = f"() => localStorage.getItem('{FLAG}')"   # its note: 'true' (set), 'false' (answered / off), none (never asked)
# The nudge, in Ron's words (2026-12-31; GLOSSARY.md)
ASK = "This copy runs development code. Set the contributor mode flag in this browser?"
SET_TIP = ('The flag puts "contributor-" in front of the usage counts this browser sends, so we can tell a '
           "contributor's use from real users'.")
# Its two Diagnostics lines, in Ron's words (2027-01-01; GLOSSARY.md)
SET_LINE = "Contributor mode flag set in this browser (from the question on screen)"
NOT_ME_LINE = 'Contributor mode flag: "Not me" — this browser won\'t be asked again'
LOGGED = "() => rwLog.entries().map(e => e.text)"

# THE four pages of truth: (base address, the local copy's code set) → the label of a count, flag off and on
PAGES = {
    "readerwrangler.com":      dict(base=PUBLIC, code_set="prod", labels=("prod-", "contributor-prod-")),
    "the dev site":            dict(base=DEV_SITE, code_set="prod", labels=("dev-", "contributor-dev-")),
    "a dev folder":            dict(base="LOCAL", code_set="dev", labels=("dev-", "contributor-dev-")),
    "a private user's folder": dict(base="LOCAL", code_set="prod", labels=("prod-", "contributor-prod-")),
}


def answered_locally(stand_in, local):
    def handler(route):
        route.fulfill(response=route.fetch(url=route.request.url.replace(stand_in, local)))
    return handler


with App() as app:
    local = f"http://localhost:{app.port}"
    relays = []     # requests from the fresh profiles below to any cloud server — there must be none
    counted = []    # every count the fresh profiles sent: its label + name

    def fresh_profile():
        """A browser profile with nothing in it — a person's new browser. The stand-in addresses answered from our server;
        cloud servers refused; the counter answered, each count recorded."""
        ctx = app.browser.new_context(viewport={"width": 1400, "height": 900})
        for stand_in in (PUBLIC, DEV_SITE):
            ctx.route(lambda u, s=stand_in: u.startswith(s), answered_locally(stand_in, local))
        ctx.route(lambda u: "workers.dev" in u, lambda r: (relays.append(r.request.url), r.abort()))

        def counter(route):
            if "/event/" in route.request.url:
                counted.append(route.request.url.split("/event/")[1])
            route.fulfill(status=204, body="")
        ctx.route(lambda u: "goatcounter" in u or "gc.zgo.at" in u, counter)
        return ctx

    def shut(ctx):
        ctx.unroute_all(behavior="ignoreErrors")     # an icon still being answered from our server when it closes
        ctx.close()

    def opened(ctx, base, query=""):
        """The app at `base` (with `query` in its address), started: its first screen up."""
        p = ctx.new_page()
        p.goto(f"{base}/readerwrangler.html{query}", timeout=APP_TIMEOUT_MS, wait_until="domcontentloaded")
        p.get_by_text("Welcome to ReaderWrangler").wait_for(timeout=APP_TIMEOUT_MS)   # a fresh profile: no books
        return p

    def a_count(p, name="counts-test"):
        """One count through the app's own counting function; its label + name as the counter received it."""
        counted.clear()
        p.evaluate("(name) => trackEvent(name)", name)
        for _ in range(200):     # until the counter has it (a condition, never a moment)
            if counted:
                break
            p.wait_for_timeout(50)
        return counted[-1] if counted else None

    def labels_everywhere():
        for name, want in PAGES.items():
            app.code_set = want["code_set"]
            base = local if want["base"] == "LOCAL" else want["base"]
            ctx = fresh_profile()
            try:
                p = opened(ctx, base)
                check(a_count(p) == want["labels"][0] + "counts-test", f"{name}, no flag: {counted}")
                p = opened(ctx, base, "?contributor=true")
                check(p.evaluate(STORED) == "true" and p.evaluate("() => location.search") == "",
                      f"{name}: ?contributor=true should be saved here and leave the address: {p.url}")
                check(a_count(p) == want["labels"][1] + "counts-test", f"{name}, the flag set: {counted}")
                p = opened(ctx, base, "?contributor=false")
                check(p.evaluate(STORED) == "false", f"{name}: ?contributor=false should store 'false' (off means off)")
                check(a_count(p) == want["labels"][0] + "counts-test", f"{name}, the flag off again: {counted}")
            finally:
                shut(ctx)
        app.code_set = "prod"
    test("COUNTS-001", "the app's counts say who and which code set on every page of truth — prod- / dev-, and "
         "contributor-prod- / contributor-dev- once ?contributor=true is saved there (every site now); =false stores "
         "'false'", labels_everywhere)

    # The rule (Ron, 2027-01-01): every query parameter a person types takes any of copy-rules.js switchValue's words —
    # true/on/set/yes, false/off/reset/no, any case — and saves 'true' / 'false'; a word it doesn't know changes nothing,
    # stays in the address, and the console says which words it takes. All through ONE routine (applyQueryParameters — its
    # own table COPYRULES-010–012). Each query parameter, each kind of word (the words' full table: COPYRULES-007).
    WORDS = (("TRUE", "true"), ("on", "true"), ("Set", "true"), ("yes", "true"),
             ("False", "false"), ("OFF", "false"), ("reset", "false"), ("No", "false"))

    def every_query_parameter_through_one_routine():
        app.code_set = "dev"
        ctx = fresh_profile()
        said = []
        ctx.on("console", lambda m: said.append(m.text))
        pages = []

        def at(query):
            """The app opened with `query` (the page before it closed: one tab at a time)."""
            while pages:
                pages.pop().close()
            pages.append(opened(ctx, local, query))
            return pages[-1]
        try:
            for name, key in (("contributor", FLAG), ("remove_affiliate_tag", "readerwrangler-remove-affiliate-tag")):
                stored = f"() => localStorage.getItem('{key}')"
                for word, want in WORDS:
                    p = at(f"?{name}={word}&keep=1")
                    check(p.evaluate(stored) == want, f"?{name}={word} should store {want!r}: {p.evaluate(stored)!r}")
                    check(p.evaluate("() => location.search") == "?keep=1", f"?{name}={word} should leave the address: {p.url}")
                before = p.evaluate(stored)
                said.clear()
                p = at(f"?{name}=maybe")
                check(p.evaluate(stored) == before, f"?{name}=maybe changed the stored value")
                check(f"{name}=maybe" in p.evaluate("() => location.search"), "an unknown word should stay in the address")
                check([ln for ln in said if f"?{name}=maybe" in ln and "true, on, set or yes" in ln],
                      f"?{name}=maybe: the console should say which words it takes: {said}")
            # the one-start test query parameter: its words too — and still only in contributor mode on a local server
            at("?contributor=yes")
            for word, on in (("TRUE", True), ("yes", True), ("set", True), ("off", False)):
                p = at(f"?test_unreadable_folders={word}")
                check(p.evaluate("() => isTestSwitchOn('test_unreadable_folders')") == on,
                      f"?test_unreadable_folders={word} should {'turn it on' if on else 'leave it off'}")
                check("test_unreadable_folders" not in p.evaluate("() => location.search"), "a known word leaves the address")
            said.clear()
            p = at("?test_unreadable_folders=maybe")
            check(not p.evaluate("() => isTestSwitchOn('test_unreadable_folders')")
                  and "test_unreadable_folders=maybe" in p.evaluate("() => location.search")
                  and [ln for ln in said if "?test_unreadable_folders=maybe" in ln],
                  f"an unknown word: off, kept in the address, said in the console (as every query parameter): {said}")
            at("?contributor=no")
            p = at("?test_unreadable_folders=true")
            check(not p.evaluate("() => isTestSwitchOn('test_unreadable_folders')"), "a test one ran without contributor mode")
            check("test_unreadable_folders" not in p.evaluate("() => location.search"), "…but it still leaves the address")
        finally:
            shut(ctx)
            app.code_set = "prod"
    test("COUNTS-006", "every query parameter (contributor, remove_affiliate_tag, the test ones) takes true/on/set/yes and "
         "false/off/reset/no in any case and stores 'true' / 'false'; an unknown word changes nothing, stays in the address, "
         "and the console names the words", every_query_parameter_through_one_routine)

    def hand_set_values_read_the_same():
        ctx = fresh_profile()
        try:
            p = opened(ctx, PUBLIC)
            p.evaluate(f"""() => {{ localStorage.setItem('{FLAG}', ' Yes ');
                localStorage.setItem('readerwrangler-remove-affiliate-tag', 'ON'); }}""")
            p = opened(ctx, PUBLIC)
            check(a_count(p) == "contributor-prod-counts-test", f"a hand-typed ' Yes ' should count as the flag set: {counted}")
            check(p.evaluate("() => isAffiliateTagOff() && !isContributor()"),
                  "a hand-typed 'ON' should leave the tag off (and the flag stays counts-only off a local copy)")
            p.evaluate(f"() => localStorage.setItem('{FLAG}', 'on')")        # a note from before 7.41.0
            check(a_count(p) == "contributor-prod-counts-test", f"an old 'on' note should still read as set: {counted}")
            p.evaluate(f"() => localStorage.setItem('{FLAG}', 'RESET')")
            check(a_count(p) == "prod-counts-test", f"a hand-typed 'RESET' should read as off: {counted}")
        finally:
            shut(ctx)
    test("COUNTS-007", "values typed into Local storage by hand are read through the same words (' Yes ', 'ON', an old "
         "'on', 'RESET')", hand_set_values_read_the_same)

    # What a public address must look like with and without the flag: everything but the count's label the same.
    FACTS = """() => ({ contributor: isContributor(), codeSet: codeSet(), offered: bookmarkletsOffered(),
        look: environmentLook().name,
        server: window._RW_RELAY_WORKER_URL === undefined ? null : window._RW_RELAY_WORKER_URL, title: document.title,
        testSwitch: isTestSwitchOn('test_unreadable_folders'), affiliateOff: isAffiliateTagOff(),
        viewChip: [...document.querySelectorAll('div[title^="Tap to switch"]')].length,
        nudge: document.querySelectorAll('[data-contributor-ask]').length, search: location.search })"""

    def switch_off_local_relabels_only():
        for name in ("readerwrangler.com", "the dev site"):
            base = PAGES[name]["base"]
            ctx = fresh_profile()
            try:
                before = opened(ctx, base).evaluate(FACTS)
                p = opened(ctx, base, "?contributor=true&test_unreadable_folders=true")
                after = p.evaluate(FACTS)
                check(p.evaluate("() => countsAsContributor()"), f"{name}: setup — the flag should be saved here")
                check(after == before, f"{name}: the flag changed more than the labels —\n before {before}\n after  {after}")
                check(not after["contributor"] and not after["testSwitch"] and after["viewChip"] == 0,
                      f"{name}: no developer aids and no test query parameter off a local copy: {after}")
                check(after["server"] is None if name == "readerwrangler.com" else True,
                      f"readerwrangler.com: the production cloud server: {after['server']}")
                check(after["offered"] == (["PROD"] if name == "readerwrangler.com" else ["DEV"]),
                      f"{name}: the bookmarklets on offer: {after['offered']}")
                check(a_count(p).startswith("contributor-"), f"{name}: its counts should say contributor-: {counted}")
            finally:
                shut(ctx)
    test("COUNTS-002", "?contributor=true on readerwrangler.com or the dev site relabels the app's counts and changes nothing "
         "else — no developer aids, no test query parameters, the same cloud server, bookmarklets, look and tab title",
         switch_off_local_relabels_only)

    def the_nudge(p):
        """The strip's words, its buttons in order, and their tips — or None when it isn't shown."""
        return p.evaluate("""() => { const s = document.querySelector('[data-contributor-ask]');
            if (!s) return null;
            const b = [...s.querySelectorAll('button')];
            return { words: s.querySelector('[data-contributor-ask-words]').innerText.trim(),
                     buttons: b.map(x => x.innerText.trim()), tips: b.map(x => x.title) }; }""")

    def nudge_on_a_dev_folder():
        app.code_set = "dev"
        try:
            ctx = fresh_profile()
            try:
                p = opened(ctx, local)
                got = the_nudge(p)
                check(got and got["words"] == ASK, f"a dev folder's copy with no flag should ask, in Ron's words: {got}")
                check(got["buttons"] == ["Not me", "Set flag"] and got["tips"][1] == SET_TIP,
                      f"its buttons (the way out first) and [Set flag]'s tip: {got}")
                p.get_by_role("button", name="Set flag").click()
                check(p.evaluate(STORED) == "true", f"[Set flag] should store 'true': {p.evaluate(STORED)!r}")
                check(SET_LINE in p.evaluate(LOGGED), f"Diagnostics should say, in Ron's words: {SET_LINE!r}")
                check(the_nudge(p) is None, "the strip should go once answered")
                check(a_count(p) == "contributor-dev-counts-test", f"the next count should say contributor- at once: {counted}")
                check(the_nudge(opened(ctx, local)) is None, "asked again after [Set flag]")
            finally:
                shut(ctx)
            ctx = fresh_profile()
            try:
                p = opened(ctx, local)
                check(the_nudge(p), "a new browser on a dev folder's copy should ask")
                p.get_by_role("button", name="Not me").click()
                check(p.evaluate(STORED) == "false", f"[Not me] should store 'false': {p.evaluate(STORED)!r}")
                check(NOT_ME_LINE in p.evaluate(LOGGED), f"Diagnostics should say, in Ron's words: {NOT_ME_LINE!r}")
                check(the_nudge(p) is None, "the strip should go once answered")
                check(a_count(p) == "dev-counts-test", f"after Not me the counts are a real person's: {counted}")
                check(the_nudge(opened(ctx, local)) is None, "asked again after [Not me]")
            finally:
                shut(ctx)
            # Ron, 2027-01-01: off means off — ?contributor=false stores 'false', so the question doesn't come back
            ctx = fresh_profile()
            try:
                opened(ctx, local, "?contributor=true")
                p = opened(ctx, local, "?contributor=false")
                check(p.evaluate(STORED) == "false" and the_nudge(p) is None,
                      f"after ?contributor=false the strip asked again (stored {p.evaluate(STORED)!r})")
            finally:
                shut(ctx)
        finally:
            app.code_set = "prod"
    test("COUNTS-003", "a dev folder's copy with no answer asks once: [Set flag] stores 'true' (the next count "
         "contributor-dev-), [Not me] stores 'false' — neither asks again, nor does ?contributor=false",
         nudge_on_a_dev_folder)

    def never_elsewhere():
        for name in ("readerwrangler.com", "the dev site", "a private user's folder"):
            want = PAGES[name]
            app.code_set = want["code_set"]
            ctx = fresh_profile()
            try:
                p = opened(ctx, local if want["base"] == "LOCAL" else want["base"])
                check(the_nudge(p) is None, f"{name}: the strip asked about the flag")
            finally:
                shut(ctx)
        app.code_set = "prod"
        check(not relays, f"no request reached a cloud server: {relays}")
    test("COUNTS-004", "never asked on readerwrangler.com, the dev site or a private user's copy", never_elsewhere)

    test("COUNTS-005", "no request to a real relay or to Amazon, and nothing unexpected in the console",
         lambda: check(not app.violations and not app.unexpected_console(),
                       f"violations {app.violations}; console {app.unexpected_console()}"))

done()
