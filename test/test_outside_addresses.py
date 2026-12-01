# Tests: every outside address in a shipped file names its scheme (https:), never "//host/…".
# tags: site, tier 1
# covers: readerwrangler.html, index.html, features.html, tutorials.html, security.html, changelog.html, reset.html
# Run: python test/test_outside_addresses.py
#
# 2026-11-30 (Ron, opening readerwrangler.html as a file — what the Security page's "Run It Locally" tells people to
# do): one load in four or five took 20-30 seconds. The visit counter was written "//gc.zgo.at/count.js", which borrows
# the page's own scheme — opened as a file that's file://gc.zgo.at/count.js, a Windows network-share path, and Windows
# spent ~21 s trying to reach a computer of that name over file sharing (DevTools: count.js failed at 21.1 s, every
# local script waiting behind it), then remembered the failure for a few loads. Trying file sharing with an outside
# computer can also offer it the Windows sign-in.
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "git-hooks"))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from shipped_paths import is_shipped_source   # noqa: E402
from harness import check, done, test   # noqa: E402

# src="//…", href='//…', s.src = '//…', url(//…) — an address that borrows the page's scheme
SCHEMELESS = re.compile(r"""(?:\b(?:src|href)\s*[=:]\s*|\burl\(\s*)["'`]?//[A-Za-z0-9]""", re.I)


def shipped():
    names = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    return [n for n in names if is_shipped_source(n) and n.lower().endswith((".html", ".htm", ".js", ".css"))]


def no_schemeless_addresses():
    hits = []
    for name in shipped():
        text = open(os.path.join(ROOT, name), encoding="utf-8", errors="replace").read()
        for m in SCHEMELESS.finditer(text):
            hits.append(f"{name}:{text.count(chr(10), 0, m.start()) + 1}: {m.group(0)!r}")
    check(not hits, f"{len(hits)} address(es) without https: — opened as a file, each becomes a Windows network path:\n"
          "      " + "\n      ".join(hits))
test("ADDR-001", "no shipped file has an outside address without its scheme", no_schemeless_addresses)


def pattern_catches_the_counter():
    check(SCHEMELESS.search('async src="//gc.zgo.at/count.js"') and not SCHEMELESS.search('src="https://gc.zgo.at/count.js"'),
          "the pattern catches '//host' and passes 'https://host'")
test("ADDR-002", "the pattern catches the counter's old address and passes https:", pattern_catches_the_counter)

done()
