# Tests for git-hooks/check-private.py — how it reads the staged changes' added lines.
# tags: commit-checks, tier 1
# covers: git-hooks/check-private.py
# Run: python test/test_check_private.py
#
# 2026-11-28 (outside review 2 item 16): deleting the 9.7 MB stray screen recording crashed this check — it split the
# staged diff with str.splitlines(), which also breaks at bytes such as \x0c and \x1c inside a binary file's data, so a
# fragment starting "@@" (with no "+N") was read as a section heading. A crash, not a reason.
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "git-hooks"))
spec = importlib.util.spec_from_file_location("check_private", os.path.join(ROOT, "git-hooks", "check-private.py"))
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402


def binary_deletion_no_crash():
    diff = ("diff --git a/clip.mp4 b/clip.mp4\ndeleted file mode 100644\n--- a/clip.mp4\n+++ /dev/null\n"
            "@@ -1,2 +0,0 @@\n-\x00\x01ftyp\x0c@@ not a heading\x1c+junk\n-more\x85bytes\n")
    lines = list(cp.added_lines(diff))
    check(lines == [], f"a deleted binary file adds no lines, and nothing crashes: {lines}")
test("PRIV-001", "a staged deletion of a binary file whose bytes hold '@@' after a stray break byte doesn't crash",
     binary_deletion_no_crash)


def added_lines_still_found():
    diff = ("diff --git a/notes.md b/notes.md\n--- a/notes.md\n+++ b/notes.md\n@@ -3,0 +4,2 @@\n+first new\n"
            "+second new\n@@ -10 +12 @@\n-old\n+replaced\n")
    lines = list(cp.added_lines(diff))
    check(lines == [("notes.md:4", "first new"), ("notes.md:5", "second new"), ("notes.md:12", "replaced")],
          f"each added line, with its file and line number: {lines}")
test("PRIV-002", "added lines are still found, each with its file and line number (both heading forms)",
     added_lines_still_found)


def crlf_diff_read():
    diff = "--- a/a.txt\r\n+++ b/a.txt\r\n@@ -0,0 +1 @@\r\n+hello\r\n"
    check(list(cp.added_lines(diff)) == [("a.txt:1", "hello")], "a diff with Windows line ends reads the same")
test("PRIV-003", "a diff with Windows line ends reads the same", crlf_diff_read)

done()
