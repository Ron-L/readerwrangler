# Tests: every anonymous count the code sends is listed in SECURITY.md's table of counted events.
# tags: privacy, words, tier 1
# covers: readerwrangler.js, readerwrangler.html, bookmarklet-nav-hub.js, amazon-library-fetcher.js, amazon-wishlist-fetcher.js, amazon-collections-fetcher.js, series-page-fetcher.js, author-bibliography-fetcher.js, relay/relay-worker.js, docs/reference/SECURITY.md
# Run: python test/test_counted_events.py
#
# 2026-12-04 (Ron: "we have to update Security & Privacy page alongside this kind of change. It needs to stay
# current."): adding three counts (7.33.3) showed the table was already behind — the fetchers' error counts, the
# wishlist, series and author counts and "spreadsheet saved" were sent but never listed. A new count can't ship unlisted
# now: this test finds every count by both ways the code sends one (the app's trackEvent / trackOnce, and a raw
# GoatCounter address — the scripts on Amazon's page and the relay worker's fireGoatCounter), and a count found must be a
# row of the table. Listing it there is the reminder to say it on the Security & Privacy page too.
import os
import re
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
            r"count\?p=/event/(" + NAME + r")(\$\{)?",                            # a raw address with the name in it
            r"count\?p=/event/'\s*\+\s*\([^)]*\)\s*\+\s*'(" + NAME + r")()'",     # the menu: '/event/' + (prod-|dev-) + name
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
    for name in ("library-fetcher-completed", "menu-first-open", "welcome-seen", "relay-channel-used", "integrity-<type>"):
        check(name in code, f"the finder misses '{name}' — a way of sending a count it doesn't know")
test("EVENTS-002", "the finder sees each way the code sends a count (the app's, a raw address, the menu, the relay)",
     finder_finds_known_ones)

done()
