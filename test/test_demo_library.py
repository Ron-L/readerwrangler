# Tests: the published Demo Library opens the way a stranger's window needs, carries no key, and says it's the demo.
# tags: site, demo, tier 1
# covers: readerwrangler-demo-library.json, reset.js, readerwrangler.html, mobile.js
# Run: python test/test_demo_library.py
#
# 2026-12-02 (outside review 4 item 8; Ron: the window sizes now, the rest filed): the demo opened with its maker's window
# settings — a 600-pixel left pane and very large covers — so on a laptop the books got half the screen. Restore applies
# a backup's window settings (right for your own backup); the published demo keeps only what shows the library well
# (cover view, the folders' sort orders), never one person's window sizes. And a published backup must never carry a key.
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402

DEMO = os.path.join(ROOT, "readerwrangler-demo-library.json")
data = json.load(open(DEMO, encoding="utf-8"))
settings = (data.get("organization") or {}).get("explorerSettings") or {}

WINDOW_SIZES = ("leftPaneWidth", "explorerCoverCols", "columnWidths")


def no_window_sizes():
    left = [k for k in WINDOW_SIZES if k in settings]
    check(not left, f"the demo still carries its maker's window sizes: {left}")
test("DEMO-001", "the published demo carries no window sizes (left pane width, cover size, column widths)",
     no_window_sizes)


def keeps_the_view():
    check(settings.get("explorerView") == "covers", "the demo should still open in cover view")
    check(settings.get("folderSortSettings"), "the demo should keep its folders' sort orders")
    check(len(data["books"]["items"]) >= 100, f"the demo should still hold its books: {len(data['books']['items'])}")
test("DEMO-002", "it keeps cover view, the sort orders and its books", keeps_the_view)


def carries_no_key():
    relay = data.get("relay") or {}
    check(not relay.get("channelId") and not relay.get("passphrase"), "the published demo carries a key")
test("DEMO-003", "the published demo carries no key", carries_no_key)


# 7.35.0 (TODO #140 "The demo knows it's the demo", decided Ron + Claude 2026-12-09): the demo file carries "demo": true
# at its top — older versions ignore it (restored there, it's a normal library); this one remembers, in this browser,
# "this library is the demo" (uiHelpers.js libraryKind) and keeps it out of the cloud library and out of any Import.
def marked_as_the_demo():
    check(data.get("demo") is True, f'the published demo should carry "demo": true at its top: {data.get("demo")!r}')
    text = open(DEMO, encoding="utf-8").read()
    check(re.match(r'\{\s*"demo": true,', text), 'the marker should be the first thing in the file, where a person sees it')
test("DEMO-004", 'the published demo carries the marker "demo": true at its top', marked_as_the_demo)


# Reset App always deletes everything (Ron) — the demo's mark included — and every reset keeps its own list of what it
# removes (the app's Reset App goes through the app's one clearing, tested on screen: test/ui/test_demo_marker.py).
MARK = "readerwrangler-library-kind"
RESET_LISTS = [
    ("the reset page (reset.js)", "reset.js", r"const STORAGE_KEYS = \[(.*?)\];"),
    ("the \"Something went wrong\" screen's Erase and Reset (readerwrangler.html)", "readerwrangler.html",
     r"var keys = \[(.*?)\];"),
    ("the phone's Reset App and Clear the Demo Library (mobile.js)", "mobile.js", r"const PHONE_LIBRARY_KEYS = \[(.*?)\];"),
]


def every_reset_clears_the_mark():
    for name, path, pattern in RESET_LISTS:
        found = re.search(pattern, open(os.path.join(ROOT, path), encoding="utf-8").read(), re.S)
        check(found, f"{name}: its list of what a reset removes wasn't found")
        check(MARK in found.group(1) or "LIBRARY_KIND_KEY" in found.group(1),
              f"{name}: a reset there leaves the Demo Library's mark behind")
test("DEMO-005", "every reset's list removes the Demo Library's mark (the reset page, the emergency screen, the phone)",
     every_reset_clears_the_mark)

done()
