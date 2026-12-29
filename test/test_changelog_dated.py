# Tests: a released version's CHANGELOG entry carries its date — never the placeholder.
# tags: release, words, tier 1
# covers: CHANGELOG.md, readerwrangler.html
# Run: python test/test_changelog_dated.py
#
# 2026-12-29 (the 7.38.1 build found it): 7.38.0 went live with "## [7.38.0] - (the release day)" and 7.38.1 the same —
# the release steps never put the date in. Twice in one sprint, so a test (Law 23's brake), not a reminder: once the
# app's own version (APP_VERSION) is the CHANGELOG's newest version, that entry must have a real date. While a release
# is being built, the newest entry may still say "(the release day)" — APP_VERSION only moves in the release commit.
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


def released_entries_dated():
    app = re.search(r'const\s+APP_VERSION\s*=\s*"([^"]+)"', read("readerwrangler.html")).group(1)
    heads = re.findall(r"^## \[(\d+\.\d+\.\d+)\] - (.+)$", read("CHANGELOG.md"), re.M)
    check(heads, "no version headings found in CHANGELOG.md")
    newest, when = heads[0]
    if newest == app:
        check(re.fullmatch(r"\d{4}-\d{2}-\d{2}", when.strip()),
              f"CHANGELOG's [{newest}] is the app's version but says {when.strip()!r} — put the release date in")
    for ver, when in heads[1:]:
        check(re.fullmatch(r"\d{4}-\d{2}-\d{2}", when.strip()), f"an older entry, [{ver}], has no date: {when.strip()!r}")


test("CHANGELOG-001", "the app's released version, and every older entry, carry a date in the CHANGELOG",
     released_entries_dated)
done()
