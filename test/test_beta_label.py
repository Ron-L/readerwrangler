# Tests: until launch, the landing page says ReaderWrangler is in beta — in Ron's words, once, right under the title.
# tags: site, tier 1
# covers: index.html, docs/design/GLOSSARY.md
# Run: python test/test_beta_label.py
#
# 2026-12-22 (TODO #150 "Say 'beta' on the landing page until launch"; Ron, 2026-12-10: "we have not announced a launch,
# so trying it now is considered beta level"; the wording, Ron 2026-12-22: "wording is fine"). It comes off at launch —
# and this test with it.
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402

WORDS = "ReaderWrangler is in beta: free to use, still being polished before its launch."


def read(name):
    return open(os.path.join(ROOT, name), encoding="utf-8").read()


def beta_under_the_title():
    page = read("index.html")
    hero = re.search(r'<div class="hero" id="hero">(.*?)<p class="tagline">', page, re.S)
    check(hero is not None, "the landing page's title block is where the test expects it")
    if hero:
        check(WORDS in hero.group(1), "the beta line sits right under the title, before the tagline")
    check(page.count(WORDS) == 1, "said once on the page")
    check("beta" in read("docs/design/GLOSSARY.md").lower(), "the word is in the glossary")
test("BETA-001", "the landing page says it's a beta, in Ron's words, right under the title", beta_under_the_title)

done()
