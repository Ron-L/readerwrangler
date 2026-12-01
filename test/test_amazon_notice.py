# Tests: every page people see says Amazon's names are Amazon's, and that we're not Amazon.
# tags: words, tier 1
# covers: index.html, features.html, tutorials.html, changelog.html, security.html, reset.html, readerwrangler.html, readerwrangler.js
# Run: python test/test_amazon_notice.py
#
# 2026-11-30 (Ron: "does that first mention of Amazon and Kindle… need a TM mark?"): the answer is the notice, not a
# mark — and the security page and the changelog had none, while index, features and tutorials did. The app's About
# lacked it too (TODO "A one-day truth-and-safety release", item 12). A new page must carry it or be named below with
# its reason, so a page can't be added without anyone deciding.
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "git-hooks"))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from shipped_paths import is_shipped_source   # noqa: E402
from harness import check, done, test   # noqa: E402

TRADEMARK = "Amazon, Kindle, and Amazon Kindle are trademarks of Amazon.com, Inc."
NOT_AMAZON = "is not affiliated with, endorsed by, or sponsored by Amazon."

# pages that don't carry the notice themselves — each with why
EXEMPT = {
    "reset.html": "the emergency reset never names Amazon or Kindle",
    "readerwrangler.html": "the app — its notice is in Help → About (checked in readerwrangler.js below)",
}


def read(name):
    return open(os.path.join(ROOT, name), encoding="utf-8").read()


def shipped_pages():
    names = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    return [n for n in names if is_shipped_source(n) and n.lower().endswith((".html", ".htm"))]


def every_page_has_notice():
    missing = [p for p in shipped_pages() if p not in EXEMPT and not (TRADEMARK in read(p) and NOT_AMAZON in read(p))]
    check(not missing, f"{len(missing)} page(s) without the trademark notice: {', '.join(missing)}")
test("NOTICE-001", "every shipped page carries the Amazon trademark notice, or is exempt with a reason",
     every_page_has_notice)


def app_about_has_notice():
    js = read("readerwrangler.js")
    about = js[js.index('id="modal-about"'):]
    about = about[:about.index("</Dialog>")]
    check(TRADEMARK in about and NOT_AMAZON in about, "the app's About box carries the trademark notice")
test("NOTICE-002", "the app's About box carries the Amazon trademark notice", app_about_has_notice)


def exemptions_are_real():
    pages = shipped_pages()
    stale = [p for p in EXEMPT if p not in pages]
    check(not stale, f"exempt pages that are no longer shipped: {stale}")
test("NOTICE-003", "every exempt page still exists", exemptions_are_real)

done()
