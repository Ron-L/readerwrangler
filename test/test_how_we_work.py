# Tests: CLAUDE.md's "How we work" rules and the page docs/design/HOW-WE-WORK.md say the same rules, word for word.
# tags: process, tier 1
# covers: CLAUDE.md, docs/design/HOW-WE-WORK.md
# Run: python test/test_how_we_work.py
#
# 2026-12-08 (Ron, writing down how we work: "how do we keep them from drifting?"): each rule is written once on the
# page, and CLAUDE.md repeats it for Claude — this test fails the moment one changes without the other. Only the rules
# are held; the page's why and tables live on the page alone.
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402


def numbered(text):
    """The numbered list in `text`, each item joined across its wrapped lines, spaces evened out."""
    items = []
    for line in text.split("\n"):
        m = re.match(r"^(\d+)\. (.*)$", line)
        if m:
            items.append(m.group(2))
        elif items and line.startswith("   ") and line.strip():
            items[-1] += " " + line.strip()
        elif items and not line.strip():
            break
    return [re.sub(r"\s+", " ", i).strip() for i in items]


def section(path, heading_re):
    """The text of the `## ` section whose heading matches, up to the next `## ` heading."""
    s = open(os.path.join(ROOT, path), encoding="utf-8").read()
    m = re.search(r"^## " + heading_re + r".*?$(.*?)(?=^## |\Z)", s, re.M | re.S)
    return m.group(1) if m else ""


def same_rules():
    page = numbered(section("docs/design/HOW-WE-WORK.md", r"The rules").strip())
    rules_part = section("CLAUDE.md", r"How we work")
    claude = numbered(rules_part[rules_part.find("\n1. ") + 1:])
    check(len(page) >= 6, f"the page's rules were found: {len(page)}")
    check(len(claude) >= 6, f"CLAUDE.md's rules were found: {len(claude)}")
    only_claude = [r for r in claude if r not in page]
    only_page = [r for r in page if r not in claude]
    check(not only_claude and not only_page,
          "the rules differ —\n  only in CLAUDE.md: " + repr(only_claude) + "\n  only on the page: " + repr(only_page))
    check(claude == page, "the same rules, in the same order")
test("WORK-001", "CLAUDE.md's 'How we work' rules are the page's 'The rules', word for word and in order", same_rules)

done()
