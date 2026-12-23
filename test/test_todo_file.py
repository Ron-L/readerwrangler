# Tests for tools/todo_file.py — the one reader and writer of TODO.md's shape (#141, 2026-12-22).
# tags: backlog, tier 1
# covers: TODO.md, tools/todo_file.py, tools/merge_branches.py, tools/backlog_report.py, git-hooks/check-toc.js, git-hooks/check-removed-tasks.py
# Run: .venv/Scripts/python.exe test/test_todo_file.py
#
# The rule (the task's Decided item 10): read and written back with nothing changed, TODO.md is byte for byte the same;
# every task in the file is in what it reads; a file it can't place is refused with the line, never guessed. Each change
# touches exactly its own lines (and the table of contents), and the result still passes check-toc and check 11.
import importlib.util
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "tools"))
import todo_file as tf   # noqa: E402
import backlog_report as br   # noqa: E402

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


def round_trips():
    base = fixture()
    for name, text in [("the fixture", base), ("no final newline", base.rstrip("\n")),
                       ("CRLF line endings", base.replace("\n", "\r\n")),
                       ("an empty Backlog at the very end", base + "\n\n"),
                       ("a section with no tasks in the middle", base.replace("## 🧊 Someday", "## Empty\n\nNothing.\n\n## 🧊 Someday")),
                       ("stray --- between tasks", base.replace("\n#### Sub A2", "\n---\n\n#### Sub A2")),
                       ("a code fence holding a ## line", base.replace("Gate text.", "Gate text.\n\n```\n## not a header\n```"))]:
        t = tf.parse(text)
        check(t.text() == text, f"{name}: read and written back, byte for byte the same")
    t = tf.parse(base)
    check([tf.section_name(s) for s in t.sections] == ["Current sprint", "Before launch", "Someday", "Backlog"],
          f"the sections, their emoji dropped: {[tf.section_name(s) for s in t.sections]}")
    check([c.title for c in t.sections[0].children] == ["Card A", "Card B"]
          and [k.title for k in t.sections[0].children[0].children] == ["Sub A1", "Sub A2"], "cards hold their sub-tasks")
    check(t.sections[1].lead[-1] == "Gate text." and t.sections[2].lead[-1] == "_Formerly: Icebox_",
          "each section keeps its opening lines")
    ok, out = toc_ok(base)
    check(ok, f"the fixture's table of contents (merge_branches' builder) passes check-toc:\n{out}")
test("TODOFILE-001", "read and written back with nothing changed, the file is byte for byte the same", round_trips)


def two_readers_agree():
    text = fixture()
    mine = [t.id for t in tf.parse(text).tasks()]
    theirs = [t["id"] for t in br.parse(text)]
    check(mine == theirs and len(mine) == 7, f"every task, as the backlog report reads them: {mine} vs {theirs}")
    t = tf.parse(text).find("20261201-0007")[0]
    check(t.merged == ["20261101-0000"] and t.number == 7, "the merged IDs and the number are read")
    a = tf.parse(text).find("20261201-0001")[0]
    check(a.labels == {"group": "Process", "kind": "Fix", "size": "S"} and a.body[1].startswith("_Why it matters:_"),
          f"the labels and the body: {a.labels}")
test("TODOFILE-002", "it finds the same tasks as the backlog report's reader (two readers)", two_readers_agree)


def refuses_what_it_cant_place():
    base = fixture()
    lines = base.split("\n")
    at = lambda s: lines.index(s) + 1   # noqa: E731
    cases = [
        ("a task at level 5", base.replace("#### Sub A2", "##### Sub A2"), at("#### Sub A2"), "level 5"),
        ("a ### header that isn't a task", base.replace("## 🧊 Someday\n", "## 🧊 Someday\n\n### Just a heading\n\nText.\n"),
         at("## 🧊 Someday") + 2, "isn't a task"),
        ("a sub-task with no card", base.replace("## 🧊 Someday\n\n_Formerly: Icebox_\n\n### Card E", "## 🧊 Someday\n\n_Formerly: Icebox_\n\n#### Card E"),
         at("### Card E"), "no card"),
        ("a task before the first section", base.replace("> Opening instructions.", "### Early\n<!-- id 20261201-0099 -->\n\n_Why it matters:_ x."),
         at("> Opening instructions."), "before the first section"),
        ("a task with no ID line", base.replace("<!-- id 20261201-0004 -->\n", ""), at("### Card B"), "no ID line"),
        ("mixed line endings", base.replace("Gate text.\n", "Gate text.\r\n"), None, "line endings"),
    ]
    for name, text, line, words in cases:
        try:
            tf.parse(text)
            check(False, f"{name}: refused")
        except tf.Unreadable as e:
            check(words in e.reason and (line is None or e.line == line), f"{name}: refused at line {line}: {e}")
test("TODOFILE-003", "a file it can't place is refused with the line number — never guessed", refuses_what_it_cant_place)


def changed(before, after):
    """The lines that differ, the table of contents left out — (removed, added)."""
    import difflib
    strip = lambda s: s.split("<!-- /TOC -->", 1)[1].split("\n")   # noqa: E731
    d = list(difflib.ndiff(strip(before), strip(after)))
    return [x[2:] for x in d if x.startswith("- ")], [x[2:] for x in d if x.startswith("+ ")]


def write(t):
    return tf.with_toc(t.text())


def moves():
    base = fixture()
    t = tf.parse(base)
    t.move_card("20261201-0004", "Before launch", before="20261201-0006")   # Card B: last of the sprint → between C and D
    new = write(t)
    sec = tf.parse(new).section("Before launch")
    check([c.title for c in sec.children] == ["Card C", "Card B", "Card D, no labels"], "Card B now sits before D")
    check([c.title for c in tf.parse(new).section("Current sprint").children] == ["Card A"], "and left the sprint")
    check("Sub A2." in new and "\n---\n\n## Before launch" in new, "the sprint's end gap (---) stayed at the end of the sprint")
    ok, out = toc_ok(new)
    check(ok and "    - [Card B](#card-b)" in new.split("<!-- /TOC -->")[0], f"the table of contents follows:\n{out}")
    check(tf.parse(new).text() == new and not crt.removal_problems(base, new, ""), "round trip and check 11 still pass")
    removed, added = changed(base, new)
    check(sorted(removed) == sorted(added), f"only lines moved — none changed: -{removed} +{added}")
    # to the end of a section, and into an empty one
    t = tf.parse(new)
    t.move_card("20261201-0005", "Backlog")
    t.move_card("20261201-0007", "Backlog", before="20261201-0005")
    new2 = write(t)
    check([c.title for c in tf.parse(new2).section("Backlog").children] == ["Card E", "Card C"]
          and tf.parse(new2).section("Someday").children == [], "a card moved into an empty section, and before another")
    check(new2.endswith("Body line.\n") and "_Formerly: Icebox_\n\n## 📥 Backlog" in new2,
          "the file's end and the emptied section's place keep their gaps")
    ok, out = toc_ok(new2)
    check(ok and tf.parse(new2).text() == new2, f"still a well-formed file:\n{out}")
    # sub-tasks: within their card only
    t = tf.parse(base)
    t.move_sub("20261201-0003", before="20261201-0002")
    check([k.title for k in t.find("20261201-0001")[0].children] == ["Sub A2", "Sub A1"], "a sub-task reordered in its card")
    for what, fn, words in [
        ("a sub-task out of its card", lambda: t.move_sub("20261201-0002", before="20261201-0005"), "its own card"),
        ("a sub-task moved as a card", lambda: t.move_card("20261201-0002", "Someday"), "only inside its card"),
        ("a card dropped inside another card", lambda: t.move_card("20261201-0004", "Current sprint", before="20261201-0002"),
         "never inside another card"),
        ("an unknown task", lambda: t.move_card("20990101-0000", "Someday"), "no task with the ID"),
        ("an unknown section", lambda: t.move_card("20261201-0004", "Nowhere"), "no section called"),
    ]:
        before = t.text()
        try:
            fn()
            check(False, f"{what}: refused")
        except tf.Refused as e:
            check(words in str(e) and t.text() == before, f"{what}: refused, nothing changed ({e})")
test("TODOFILE-004", "moving a card or a sub-task moves exactly its lines; what can't move is refused", moves)


def labels_notes_done():
    base = fixture()
    t = tf.parse(base)
    t.set_label("20261201-0004", "group", "Security")
    t.set_label("20261201-0004", "size", "M+")
    t.set_label("20261201-0001", "kind", "")
    new = t.text()
    check("<!-- review #004 | group=Security | kind=Feature | size=M+ -->" in new, "group and size set, in the label order")
    check("<!-- review #001 | group=Process | size=S -->" in new, "a cleared kind leaves the line")
    for bad in [("kind", "Bogus"), ("size", "XL"), ("group", "Nowhere"), ("waits", "#1")]:
        try:
            t.set_label("20261201-0004", *bad)
            check(False, f"{bad} refused")
        except tf.Refused:
            check(True, f"{bad} refused")
    t.set_label("20261201-0006", "kind", "Fix")
    check("### Card D, no labels\n<!-- id 20261201-0006 -->\n<!-- review #008 | kind=Fix -->" in t.text(),
          "a task with no labels gets the next number and its label line under the ID line")
    t.set_note("20261201-0005", "  Later,\n maybe. ", today="2026-12-22")
    check("<!-- review #005 | group=Security | reason=Because. -->\n\n_Ron's note (2026-12-22):_ Later, maybe.\n\n_Why"
          in t.text(), "a note under the labels, one line")
    t.set_note("20261201-0005", "", today="2026-12-22")
    check("Ron's note" not in t.text(), "an emptied note leaves, with its blank line")
    removed, added = changed(base, tf.with_toc(t.text()))
    check(len(removed) == 2 and len(added) == 3, f"only the touched label lines changed: -{removed} +{added}")
    # Done
    t = tf.parse(base)
    try:
        t.set_done("20261201-0001", True)
        check(False, "a card with open sub-tasks can't be ticked")
    except tf.Refused as e:
        check("#002" in str(e) and "#003" in str(e) and "✅" not in t.text(), f"refused, naming them: {e}")
    t.set_done("20261201-0002", True)
    t.set_done("20261201-0003", True)
    t.set_done("20261201-0001", True)
    check("### ✅ Card A" in t.text() and "#### ✅ Sub A1" in t.text(), "ticked: ✅ on the header")
    t.set_done("20261201-0003", False)
    check("#### Sub A2" in t.text(), "unticked: the ✅ comes off")
    ok, out = toc_ok(tf.with_toc(t.text()))
    check(ok, f"the table of contents follows the ✅:\n{out}")
test("TODOFILE-005", "labels, notes and Done change only their own lines; wrong values are refused", labels_notes_done)


def release():
    base = fixture()
    t = tf.parse(base)
    t.set_done("20261201-0002", True)
    t.set_done("20261201-0003", True)
    t.set_done("20261201-0001", True)
    t.set_done("20261201-0003", False)
    try:
        t.release()
        check(False, "a ✅ card with an open sub-task stops the release")
    except tf.Refused as e:
        check("Sub A2" in str(e), f"refused, naming it: {e}")
    t.set_done("20261201-0003", True)
    t.set_done("20261201-0005", True)
    t2 = tf.parse(base)
    t2.set_done("20261201-0002", True)
    t.set_done("20261201-0007", True)
    gone = t.release()
    new = tf.with_toc(t.text())
    check(gone == ["20261201-0001", "20261201-0002", "20261201-0003", "20261201-0005", "20261201-0007"],
          f"every ✅ task left, sub-tasks with their card, in file order: {gone}")
    check("Card A" not in new and "Card C" not in new and "Card B" in new and "Card D" in new, "the open ones stay")
    check(not crt.removal_problems(base, new, "done " + ", ".join(gone)), "check 11 accepts it with the done list")
    gone2 = t2.release()
    left = tf.with_toc(t2.text())
    check(gone2 == ["20261201-0002"] and "Sub A1" not in left and "Sub A2" in left,
          "a ✅ sub-task leaves its open card")
    ok, out = toc_ok(new)
    check(ok and tf.parse(new).text() == new, f"what's left is well formed:\n{out}")
test("TODOFILE-006", "the release takes out every ✅ task and names each ID that left", release)

# The backlog report must not miscount after the move (2026-12-22, phase 1: "Current sprint" and "Before launch, if it
# fits" read as "unknown", and "Before launch" too — the old words were "before public launch"). Its forecasts and
# charts by section are #156; this is only that the launch is still counted as the launch.
def report_reads_the_new_sections():
    names = {"## Current sprint": "sprint", "## Before launch": "before_launch", "## Before launch, if it fits": "if_it_fits",
             "## 🗄️ After launch": "after_launch", "## 👀 Watching": "watching", "## 🧊 Someday": "someday",
             "## 📥 Backlog": "backlog", "## 🔝 Up next": "up_next", "## 🚀 Before public launch": "before_launch"}
    for title, key in names.items():
        check(br.section_of(title) == key, f"{title!r} → {key} (got {br.section_of(title)})")
    check(set(br.LAUNCH_SCOPE) == {"sprint", "up_next", "before_launch", "if_it_fits"},
          f"the launch = the sprint, Before launch and if it fits (and the old Up next): {br.LAUNCH_SCOPE}")
    keys = [k for k, _ in br.SECTIONS]
    check(all(k in keys for k in br.LAUNCH_SCOPE) and "unknown" not in keys, f"every section has its row: {keys}")
    counts = {t["section"] for t in br.parse(fixture())}
    check(counts == {"sprint", "before_launch", "someday"}, f"the fixture's tasks, by section: {counts}")
test("TODOFILE-007", "the backlog report reads the new section names as the launch", report_reads_the_new_sections)

# The real file, at every commit that changes it (covers: TODO.md) — a hand edit that breaks the shape is caught at the
# commit, with the line, without new enforcement code (the plan's technical choice 16).
def the_real_file():
    with open(os.path.join(ROOT, "TODO.md"), encoding="utf-8", newline="") as f:
        text = f.read()
    try:
        t = tf.parse(text)
    except tf.Unreadable as e:
        check(False, f"TODO.md is in the shape the TODO page reads — {e}")
        return
    check(t.text() == text, "TODO.md read and written back: byte for byte the same")
    check([x.id for x in t.tasks()] == [x["id"] for x in br.parse(text)], "every task in it is read, as the report reads them")
    check(tf.with_toc(text) == text, "its table of contents is the one the page writes (no change on its first save)")
    nums = [x.number for x in t.tasks() if x.number is not None]
    check(len(nums) == len(set(nums)), f"no number is used twice: {sorted(n for n in nums if nums.count(n) > 1)}")
test("TODOFILE-008", "the real TODO.md: read back byte for byte, every task found, no number twice", the_real_file)

done()
