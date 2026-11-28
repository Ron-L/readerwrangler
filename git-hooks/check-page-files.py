#!/usr/bin/env python3
"""
check-page-files.py — refuse a commit that would publish a file able to run code at the live app's address.

WHY (outside review 2 item 16, Ron 2026-11-28): GitHub Pages publishes EVERY file of the repository at
readerwrangler.com, and the browser gives any page there full access to the app's stored data — the library and the
Cloud Sync Key. The old version 4 pages (/v4/, removed in 7.31.1) were exactly that: a page on the live address that
rewrote the live library. A saved Amazon page, a test page or a stray export committed by accident would be the same.
Old versions in git history are no risk — GitHub publishes only the current main, and a copy served anywhere else gets
its own, empty storage.

WHAT: in the STAGED copies of added / changed / renamed files —
  - a web page (.html .htm .xhtml .xht .shtml .mht .mhtml) must be on ALLOWED_PAGES below — adding a real page means
    adding it there, a deliberate act;
  - an SVG image must carry no code (a <script>, an on…= event attribute, a javascript: link, or embedded HTML through
    <foreignObject>) — opened directly, an SVG runs its code at the site's address;
  - an XML file must not name a style sheet (<?xml-stylesheet …?>) — the browser can turn it into a page.
A .js or .css file does nothing unless one of the allowed pages loads it.
Tested by test/test_check_page_files.py.

  python git-hooks/check-page-files.py          the commit check (staged files)
  python git-hooks/check-page-files.py --all    every tracked file, as committed + staged

Exit: 0 clean · 1 refused (each file named, with why).
"""
import re
import subprocess
import sys

# The web pages the site may publish (repo-relative, forward slashes). Each one runs at readerwrangler.com with the
# app's stored data in reach — add a page here only on purpose.
ALLOWED_PAGES = {
    "index.html", "features.html", "tutorials.html", "changelog.html", "security.html",   # the site's pages
    "readerwrangler.html",                                                                  # the app
    "reset.html",                                                                           # the reset page
    "docs/design/RELAY-FLOWS.html",                                                         # the Cloud Sync diagram
}
PAGE_EXT = re.compile(r"\.(html?|xhtml?|xht|shtml|mht|mhtml)$", re.I)
SVG_CODE = re.compile(r"<script\b|\son[a-z]+\s*=|javascript:|<foreignObject\b", re.I)
XML_STYLESHEET = re.compile(r"<\?xml-stylesheet\b", re.I)


def problems(files):
    """files: [(path, text or None)] → one line per refused file (empty = clean)."""
    out = []
    for path, text in files:
        p = path.replace("\\", "/")
        low = p.lower()
        if PAGE_EXT.search(low):
            if p not in ALLOWED_PAGES:
                out.append(f"{p}: a web page that isn't on the allowed list — published, it would run at the live app's "
                           f"address with every visitor's stored library and Cloud Sync Key in reach. If it is a real "
                           f"new page, add it to ALLOWED_PAGES in git-hooks/check-page-files.py.")
        elif low.endswith(".svg"):
            m = SVG_CODE.search(text or "")
            if m:
                out.append(f"{p}: an SVG image that carries code ({m.group(0).strip()!r}) — opened directly, it would run "
                           f"at the live app's address. Remove the code (an icon needs none).")
        elif low.endswith(".xml"):
            if XML_STYLESHEET.search(text or ""):
                out.append(f"{p}: an XML file that names a style sheet — the browser can turn it into a page at the live "
                           f"app's address. Remove the <?xml-stylesheet?> line.")
    return out


def _git(*args):
    return subprocess.run(["git", *args], capture_output=True)


def _staged(path):
    r = _git("show", ":" + path)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None


def main(argv):
    if "--all" in argv:
        names = _git("ls-files").stdout.decode("utf-8", "replace").splitlines()
    else:
        names = _git("diff", "--cached", "--name-only", "--diff-filter=ACMR").stdout.decode("utf-8", "replace").splitlines()
    files = [(n, _staged(n) if n.lower().endswith((".svg", ".xml")) else None) for n in names if n]
    found = problems(files)
    if found:
        print("check-page-files: REFUSED — a file that could run code at readerwrangler.com:", file=sys.stderr)
        for line in found:
            print("  - " + line, file=sys.stderr)
        return 1
    if "--all" in argv:
        print(f"check-page-files: OK — {len(files)} tracked files; web pages only the {len(ALLOWED_PAGES)} allowed, "
              f"no SVG with code, no XML with a style sheet.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
