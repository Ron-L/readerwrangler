"""The text people can see in what we ship — for the anti-glossary and the retired-claims checks (2026-11-30).

`visible_texts()` returns (file, line, kind, text) for:
  - scripts (.js): every string, template and JSX text (test/visible_text.js parses them with the build's Babel), so
    code names and comments never count;
  - pages (.html): the text between tags, the attributes a person reads (title, alt, placeholder, aria-label, content
    of a description), and each inline script's strings, parsed the same way;
  - the documents people read: README.md, USER-GUIDE.md, docs/reference/SECURITY.md (fenced code blocks skipped).
A string is not always text (a storage key, an address): the checks judge words, and their lists say what's exempt.
"""
import html
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "git-hooks"))
from shipped_paths import is_shipped_source   # noqa: E402

DOCUMENTS = ("README.md", "USER-GUIDE.md", "docs/reference/SECURITY.md")
SCRIPT = re.compile(r"<script\b([^>]*)>(.*?)</script>", re.S | re.I)
SKIP_BLOCKS = re.compile(r"<(style|script)\b[^>]*>.*?</\1>|<!--.*?-->", re.S | re.I)
READ_ATTRS = re.compile(r"""\b(title|alt|placeholder|aria-label|content)\s*=\s*("([^"]*)"|'([^']*)')""", re.I)
TAG = re.compile(r"<[^>]+>")


def shipped_files():
    names = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    code = [n for n in names if is_shipped_source(n) and n.lower().endswith((".js", ".html", ".htm"))
            and not n.startswith(("tools/", "relay/", "test/"))]
    return code + [d for d in DOCUMENTS if d in names]


def _line_at(text, pos):
    return text.count("\n", 0, pos) + 1


def _blank(m):
    """Keep a removed block's newlines, so later line numbers stay true."""
    return "\n" * m.group(0).count("\n")


def _parse_scripts(jobs):
    if not jobs:
        return []
    out = subprocess.run(["node", os.path.join(ROOT, "test", "visible_text.js")], input=json.dumps(jobs),
                         capture_output=True, text=True, encoding="utf-8")
    if out.returncode:
        raise RuntimeError(out.stderr)
    items = json.loads(out.stdout)
    bad = [i for i in items if "error" in i]
    if bad:
        raise RuntimeError("could not parse: " + "; ".join(f"{b['name']}: {b['error']}" for b in bad))
    return [(i["name"], i["line"], i["kind"], i["text"]) for i in items]


def _page(name, text):
    found, jobs = [], []
    for m in SCRIPT.finditer(text):
        if "src=" not in m.group(1) and "json" not in m.group(1).lower():
            jobs.append({"name": name, "code": m.group(2), "line": _line_at(text, m.start(2))})
    body = SKIP_BLOCKS.sub(_blank, text)
    for m in READ_ATTRS.finditer(body):
        found.append((name, _line_at(body, m.start()), "attr", html.unescape(m.group(3) or m.group(4) or "")))
    pos = 0
    for m in TAG.finditer(body):
        chunk = body[pos:m.start()]
        if chunk.strip():
            found.append((name, _line_at(body, pos + len(chunk) - len(chunk.lstrip())), "text",
                          html.unescape(" ".join(chunk.split()))))
        pos = m.end()
    return found, jobs


def _document(name, text):
    found, fenced = [], False
    for n, line in enumerate(text.split("\n"), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced and line.strip():
            found.append((name, n, "doc", line.strip()))
    return found


def visible_texts(files=None):
    found, jobs = [], []
    for name in files or shipped_files():
        text = open(os.path.join(ROOT, name), encoding="utf-8", errors="replace").read()
        low = name.lower()
        if low.endswith(".js"):
            jobs.append({"name": name, "code": text, "line": 1})
        elif low.endswith((".html", ".htm")):
            f, j = _page(name, text)
            found += f
            jobs += j
        else:
            found += _document(name, text)
    return found + _parse_scripts(jobs)
