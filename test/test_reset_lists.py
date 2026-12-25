# Tests: every Reset erases the kept-aside copy of an unreadable organization; leaving the Demo Library doesn't.
# tags: reset, storage, tier 1
# covers: readerwrangler.html, reset.js, mobile.js, readerwrangler.js, uiHelpers.js
# Run: python test/test_reset_lists.py
#
# TODO #019 (sprint 16, plan-019.md step 5; the old #043 item 13 "Reset App deletes everything"): a saved organization that
# can't be used is kept aside as "readerwrangler-state-set-aside" (uiHelpers.js ORG_SET_ASIDE_KEY). Reset App erases what
# ReaderWrangler keeps in this browser — so all four resets must erase it too: Tools → Reset App (readerwrangler.js
# clearThisLibrary, tested on screen: UNREAD-009), the "Something went wrong" screen's erase (readerwrangler.html), the
# reset page (reset.js) and the phone's Reset App (mobile.js). Leaving the Demo Library is not a reset: the phone's
# "Clear the Demo Library" (PHONE_LIBRARY_KEYS) and the desktop's [Start with my own books] keep it (UNREAD-008).
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402

KEY = "readerwrangler-state-set-aside"


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


def the_key_is_one_name():
    m = re.search(r'const ORG_SET_ASIDE_KEY = "([^"]+)"', read("uiHelpers.js"))
    check(m and m.group(1) == KEY, f"uiHelpers.js ORG_SET_ASIDE_KEY isn't {KEY!r}")
test("RESETKEY-001", "the kept-aside copy's name is uiHelpers.js ORG_SET_ASIDE_KEY", the_key_is_one_name)


def every_reset_erases_it():
    html = read("readerwrangler.html")
    erase = re.search(r"var keys = \[([^\]]*)\];", html)
    check(erase and KEY in erase.group(1), "the 'Something went wrong' screen's erase list doesn't hold the kept-aside copy")
    page = re.search(r"const STORAGE_KEYS = \[([^\]]*)\];", read("reset.js"))
    check(page and KEY in page.group(1), "the reset page's list (reset.js STORAGE_KEYS) doesn't hold the kept-aside copy")
    phone = re.search(r"const handleReset = \(\) => \{.*?clearAndReload\(\[([^\]]*)\]\)", read("mobile.js"), re.S)
    check(phone and "ORG_SET_ASIDE_KEY" in phone.group(1), "the phone's Reset App doesn't erase the kept-aside copy")
    app = re.search(r"const clearThisLibrary = async \(why\) => \{.*?\n            \};", read("readerwrangler.js"), re.S)
    check(app and re.search(r"if \(why !== 'demo'\) localStorage\.removeItem\(ORG_SET_ASIDE_KEY\)", app.group(0)),
          "Tools → Reset App doesn't erase the kept-aside copy (only when it isn't leaving the demo)")
test("RESETKEY-002", "all four resets erase the kept-aside copy", every_reset_erases_it)


def leaving_the_demo_keeps_it():
    keys = re.search(r"const PHONE_LIBRARY_KEYS = \[([^\]]*)\];", read("mobile.js"))
    check(keys and "ORG_SET_ASIDE_KEY" not in keys.group(1) and KEY not in keys.group(1),
          "the phone's Clear the Demo Library (PHONE_LIBRARY_KEYS) would erase the kept-aside copy")
test("RESETKEY-003", "the phone's Clear the Demo Library keeps the kept-aside copy", leaving_the_demo_keeps_it)

done()
