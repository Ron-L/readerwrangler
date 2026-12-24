"""test/todo_fixture.py — a small TODO.md in the TODO page's shape, shared by the TODO page's tests (#141, 2026-12-22):
test/test_todo_file.py (the reader), test/test_todo_editor.py (the server), test/ui/test_todo_editor_page.py (the page).
One fixture, one place. Also: check-toc on a text, and check 11's removal_problems."""
import importlib.util
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import todo_file as tf   # noqa: E402

_spec = importlib.util.spec_from_file_location("check_removed", os.path.join(ROOT, "git-hooks", "check-removed-tasks.py"))
crt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(crt)


def task(level, title, tid, label=None, body="Body line.", extra=()):
    out = ["#" * level + " " + title, f"<!-- id {tid} -->"]
    if label:
        out.append(label)
    out += ["", f"_Why it matters:_ Why {title}.", "", body, *extra]
    return out


FIX = "\n".join([
    "<!-- TOC -->", "", "- [TODO](#todo)", "", "<!-- /TOC -->", "", "", "# TODO", "",
    "> Opening instructions.", "", "---", "",
    "## Current sprint", "", "The sprint's opening line.", "",
    *task(3, "Card A", "20261201-0001", "<!-- review #001 | group=Process | kind=Fix | size=S -->"), "",
    *task(4, "Sub A1", "20261201-0002", "<!-- review #002 | group=Process -->"), "",
    *task(4, "Sub A2", "20261201-0003", "<!-- review #003 -->"), "",
    *task(3, "Card B", "20261201-0004", "<!-- review #004 | kind=Feature -->"), "",
    "---", "",
    "## Before launch", "", "**Target: January 2027.**", "", "Gate text.", "",
    *task(3, "Card C", "20261201-0005", "<!-- review #005 | group=Security | reason=Because. -->"), "",
    *task(3, "Card D, no labels", "20261201-0006"), "",
    "## 🧊 Someday", "", "_Formerly: Icebox_", "",
    *task(3, "Card E", "20261201-0007; merged 20261101-0000", "<!-- review #007 -->"), "",
    "## 📥 Backlog", "", "_New tasks wait here._", "",
])


def fixture(text=FIX):
    """The fixture with its real table of contents (merge_branches' builder)."""
    return tf.with_toc(text)


def toc_ok(text):
    p = os.path.join(tempfile.mkdtemp(prefix="rw-todo-file-"), "TODO.md")
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    r = subprocess.run(["node", os.path.join(ROOT, "git-hooks", "check-toc.js"), p], capture_output=True, text=True)
    return r.returncode == 0, r.stdout + r.stderr
