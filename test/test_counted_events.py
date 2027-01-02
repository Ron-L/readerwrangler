# Tests: every anonymous count the code sends is listed in SECURITY.md's table of counted events.
# tags: privacy, words, tier 1
# covers: readerwrangler.js, readerwrangler.html, bookmarklet-nav-hub.js, amazon-library-fetcher.js, amazon-wishlist-fetcher.js, amazon-collections-fetcher.js, series-page-fetcher.js, author-bibliography-fetcher.js, relay/relay-worker.js, copy-rules.js, mobile.js, docs/reference/SECURITY.md
# Run: python test/test_counted_events.py
#
# 2026-12-04 (Ron: "we have to update Security & Privacy page alongside this kind of change. It needs to stay
# current."): adding three counts (7.33.3) showed the table was already behind — the fetchers' error counts, the
# wishlist, series and author counts and "spreadsheet saved" were sent but never listed. A new count can't ship unlisted
# now: this test finds every count by both ways the code sends one (the app's trackEvent / trackOnce, and a raw
# GoatCounter address — the scripts on Amazon's page and the relay worker's fireGoatCounter), and a count found must be a
# row of the table. Listing it there is the reminder to say it on the Security & Privacy page too.
# 2026-12-31 (TODO "Every count says who and which copy", id 20261230-1925): every count carries a label (who × which code
# set — copy-rules.js countLabel), so a count's address is built in ONE place, copy-rules.js sendCount — the app's
# trackEvent and the bookmarklet's menu send through it, and the scripts on Amazon's page call rwCount, which hands each
# count to the menu's counting function (or, run without the menu, sends it as "unlabeled-": the one raw address each of
# those files keeps). EVENTS-003 is the guard: no other raw count address may appear in the code.
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402

SOURCES = ("readerwrangler.js", "readerwrangler.html", "bookmarklet-nav-hub.js", "amazon-library-fetcher.js",
           "amazon-wishlist-fetcher.js", "amazon-collections-fetcher.js", "series-page-fetcher.js",
           "author-bibliography-fetcher.js", "relay/relay-worker.js")
NAME = r"[A-Za-z][A-Za-z0-9-]*=?"


def read(name):
    return open(os.path.join(ROOT, name), encoding="utf-8").read()


def counted_in_code():
    """Every count the code sends, as the table writes it: a name, or a name ending '<type>' when the code adds a value."""
    found = {}
    for src in SOURCES:
        text = read(src)
        pats = [
            r"track(?:Event|Once)\(\s*['\"`](" + NAME + r")(\$\{)?",            # the app's two count functions
            r"count\?p=/event/(?!unlabeled-)(" + NAME + r")(\$\{)?",              # a raw address with the name in it (EVENTS-003
            #                                                                  refuses any — still found, so still listed)
            r"rwCount\(\s*['\"`](" + NAME + r")(\$\{)?",                        # the scripts on Amazon's page and the menu
            r"fireGoatCounter\(env,\s*['\"`](" + NAME + r")()",                   # the relay worker
        ]
        for pat in pats:
            for m in re.finditer(pat, text):
                name = m.group(1) + ("<type>" if m.group(2) else "")
                found.setdefault(name, f"{src}:{text.count(chr(10), 0, m.start()) + 1}")
    return found


def listed_in_table():
    return set(re.findall(r"^\| `/event/([^`]+)` \|", read("docs/reference/SECURITY.md"), re.M))


def every_count_listed():
    code, table = counted_in_code(), listed_in_table()
    missing = {n: where for n, where in code.items() if n not in table}
    check(not missing, f"{len(missing)} count(s) sent but not in SECURITY.md's table of counted events — list each "
          "there (and say it on the Security & Privacy page): " + ", ".join(f"{n} ({w})" for n, w in sorted(missing.items())))
test("EVENTS-001", "every anonymous count the code sends is listed in SECURITY.md's table of counted events",
     every_count_listed)


def finder_finds_known_ones():
    code = counted_in_code()
    for name in ("library-fetcher-completed", "menu-first-open", "welcome-seen", "relay-channel-used", "integrity-<type>",
                 "fetch-unknown-node-type=<type>", "bibliography-import-completed"):
        check(name in code, f"the finder misses '{name}' — a way of sending a count it doesn't know")
test("EVENTS-002", "the finder sees each way the code sends a count (the app's, the scripts on Amazon's page, the menu, "
     "the relay)", finder_finds_known_ones)

# The scripts on Amazon's page: each count through rwCount — the 20 once hand-written (library 11, wishlist 7, series 1,
# author 1) — and each file's ONE raw address is inside its rwCount, labelled "unlabeled-" (a script run without the menu).
FETCHER_COUNTS = {"amazon-library-fetcher.js": 11, "amazon-wishlist-fetcher.js": 7, "series-page-fetcher.js": 1,
                  "author-bibliography-fetcher.js": 1}
RAW = re.compile(r"goatcounter\.com/count(?!\")")     # a count's address (the page-view script's tag ends with its quote)
HELPER = re.compile(r"^function rwCount\(name\) \{\n(?:(?:    .*)?\n)*?\}\n", re.M)   # top level, to its closing brace
FALLBACK = "new Image().src = 'https://readerwrangler.goatcounter.com/count?p=/event/unlabeled-' + name;"


def one_place_builds_a_count():
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    code = [f for f in tracked if f.endswith((".js", ".html", ".mjs", ".py")) and not f.startswith(("test/", "docs/", "dist/"))]
    allowed = {"copy-rules.js": 1, "relay/relay-worker.js": 1, **{f: 1 for f in FETCHER_COUNTS}}
    found = {}
    for f in code:
        try:
            n = len(RAW.findall(read(f)))
        except (OSError, UnicodeDecodeError):
            continue      # a submodule's folder, a picture
        if n:
            found[f] = n
    check(found == allowed, f"a count's address is built outside copy-rules.js (sendCount), the relay worker and the "
          f"fetchers' one \"unlabeled-\" fallback — send it with trackEvent / rwCount instead. Found: {found}")
    helpers = set()
    for f, want in FETCHER_COUNTS.items():
        text = read(f)
        m = HELPER.search(text)
        check(m and FALLBACK in m.group(0), f"{f}: its rwCount (the menu's counting function, else \"unlabeled-\") is missing "
              "or changed")
        if m:
            helpers.add(m.group(0))
            check(RAW.search(text.replace(m.group(0), "")) is None, f"{f}: a raw count address outside its rwCount")
        calls = len(re.findall(r"\brwCount\(\s*['\"`]", text))
        check(calls == want, f"{f}: {calls} counts through rwCount, should be {want}")
    check(len(helpers) == 1, f"the four fetchers' rwCount should be the same few lines, word for word: {len(helpers)} versions")
test("EVENTS-003", "no raw count address outside copy-rules.js, the relay worker and each fetcher's one \"unlabeled-\" "
     "fallback; the fetchers' 20 counts all go through rwCount", one_place_builds_a_count)

done()
