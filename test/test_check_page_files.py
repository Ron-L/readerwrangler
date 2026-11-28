# Tests for git-hooks/check-page-files.py — nothing that can run code gets published at the live app's address.
# tags: commit-checks, tier 1
# covers: git-hooks/check-page-files.py
# Run: python test/test_check_page_files.py
#
# Outside review 2 item 16 (Ron, 2026-11-28): GitHub Pages publishes every file of the repository at readerwrangler.com,
# and any page there can read the app's stored library and Cloud Sync Key — the old /v4/ pages did exactly that.
import importlib.util
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("check_pages", os.path.join(ROOT, "git-hooks", "check-page-files.py"))
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402


def stray_page_refused():
    for path in ("v4/index.html", "saved-amazon-page.htm", "test/fixtures/page.xhtml", "docs/old.mhtml"):
        p = cp.problems([(path, None)])
        check(len(p) == 1 and path in p[0] and "ALLOWED_PAGES" in p[0], f"{path} should be refused, named: {p}")
test("PAGE-001", "a web page not on the allowed list is refused, named, with how to allow it", stray_page_refused)


def allowed_pages_pass():
    p = cp.problems([(path, None) for path in sorted(cp.ALLOWED_PAGES)])
    check(not p, f"every allowed page passes: {p}")
    check(cp.problems([("docs\\design\\RELAY-FLOWS.html", None)]) == [], "a Windows-style path is read the same")
test("PAGE-002", "the allowed pages pass (Windows-style paths too)", allowed_pages_pass)


def svg_with_code_refused():
    for body in ('<svg><script>alert(1)</script></svg>', '<svg><rect onload="x()"/></svg>',
                 '<svg><a href="javascript:x()"/></svg>', '<svg><foreignObject><div/></foreignObject></svg>'):
        p = cp.problems([("icons/new.svg", body)])
        check(len(p) == 1 and "icons/new.svg" in p[0], f"should refuse {body!r}: {p}")
    check(not cp.problems([("icons/ok.svg", '<svg viewBox="0 0 24 24"><path d="M0 0h24v24H0z" fill="green"/></svg>')]),
          "a plain icon passes")
test("PAGE-003", "an SVG with a script, an event attribute, a javascript: link or embedded HTML is refused; a plain one passes",
     svg_with_code_refused)


def xml_stylesheet_refused():
    check(cp.problems([("feed.xml", '<?xml version="1.0"?><?xml-stylesheet type="text/xsl" href="x.xsl"?><a/>')]),
          "an XML file naming a style sheet is refused")
    check(not cp.problems([("sitemap.xml", '<?xml version="1.0"?><urlset/>')]), "a plain XML file (the sitemap) passes")
test("PAGE-004", "an XML file naming a style sheet is refused; a plain one passes", xml_stylesheet_refused)


def other_files_pass():
    check(not cp.problems([(f, None) for f in ("app.js", "style.css", "notes.md", "data.json", "video.mp4")]),
          "scripts, styles, notes, data and media aren't pages")
test("PAGE-005", "other file types pass (a script does nothing unless an allowed page loads it)", other_files_pass)


def repository_today_clean():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "git-hooks", "check-page-files.py"), "--all"],
                       cwd=ROOT, capture_output=True, text=True)
    check(r.returncode == 0, f"the repository as it stands passes --all: {r.stdout}{r.stderr}")
test("PAGE-006", "the repository as it stands passes (--all)", repository_today_clean)

done()
