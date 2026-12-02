# Tests: the published Demo Library opens the way a stranger's window needs, and carries no key.
# tags: site, demo, tier 1
# covers: readerwrangler-demo-library.json
# Run: python test/test_demo_library.py
#
# 2026-12-02 (outside review 4 item 8; Ron: the window sizes now, the rest filed): the demo opened with its maker's window
# settings — a 600-pixel left pane and very large covers — so on a laptop the books got half the screen. Restore applies
# a backup's window settings (right for your own backup); the published demo keeps only what shows the library well
# (cover view, the folders' sort orders), never one person's window sizes. And a published backup must never carry a key.
import json
import os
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

done()
