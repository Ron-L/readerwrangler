# Tests for tools/todo_move_once.py — the one-time move of TODO.md into the TODO page's shape (#141, 2026-12-22).
# tags: backlog, tier 1
# covers: tools/todo_move_once.py
# Run: .venv/Scripts/python.exe test/test_todo_move_once.py
#
# Deleted with the script once the move is made (the plan: "run once, then deleted in the same branch"). On a small
# copy of the old shape: the new shape comes out, and every check the script runs before writing passes — and a check
# that should fail, fails.
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "tools"))
import todo_file as tf   # noqa: E402
import todo_move_once as mv   # noqa: E402


def t(level, title, tid, label=None):
    out = ["#" * level + " " + title, f"<!-- id {tid} -->"] + ([label] if label else [])
    return out + ["", f"_Why it matters:_ Why {title}.", "", f"Text of {title}.", ""]


def lab(n, bucket, rank, extra=""):
    return f"<!-- review #{n:03d} | bucket={bucket} | group=Process{extra} | rank={rank} -->"


OLD = "\n".join([
    "<!-- TOC -->", "", "<!-- /TOC -->", "", "# TODO", "", "> Instructions.", "> (`x`). End.", "", "---", "",
    "## 🔝 Up next", "", "_Formerly: TOP_", "", "The order paragraph.", "",
    "### 🚦 The launch gate — target: January 2027", "", "**Why a gate:** gate text.", "",
    *t(4, "Must card late", "20261201-0001", lab(1, "Must", 9)),
    *t(5, "Its Must sub", "20261201-0002", lab(2, "Must", 10)),
    *t(5, "Its Should sub", "20261201-0003", lab(3, "Should", 5)),
    *t(4, "Sprint card", "20261201-0004", lab(4, "Sprint", 1)),
    "#### Fetcher", "", "Build order text.", "",
    *t(5, "Fetcher must", "20261201-0005", lab(5, "Must", 3)),
    *t(5, "Fetcher after", "20261201-0006", lab(6, "After", 20)),
    "---", "",
    "### High priority", "",
    *t(4, "Must card early", "20261201-0007", lab(7, "Must", 2, " | kind=Fix")),
    "#### Grouped pair", "", "Pair text.", "", "",
    *t(5, "Pair one", "20261201-0008", lab(8, "After", 30)),
    *t(5, "Pair two", "20261201-0009", lab(9, "After", 25)),
    "### Polish", "",
    "#### Little fixes", "",
    *t(5, "A little fix", "20261201-0010", lab(10, "Should", 4)),
    "## 🗄️ After launch", "", "_Formerly: post-launch_", "", "### Speed", "", "_Formerly: fast_", "",
    *t(4, "Unlabelled after", "20261201-0011"),
    "---", "",
    "## 👀 Watching", "", "Watch text.", "",
    *t(3, "A watch", "20261201-0012"),
    "## 🧊 Someday", "", "_Formerly: ice_", "",
    *t(3, "A someday", "20261201-0013"),
    "## 📥 Backlog", "", "_New tasks wait here._", "",
])

P = dict(mv.POLICY, card_groups={"Grouped pair": "Built together."}, fetcher="Fetcher", fetcher_why="One order.",
         fetcher_steps={6: "step 2"}, dissolve=["Little fixes", "Speed"], group_ids=["20261222-0001a", "20261222-0001b"],
         first_new_number=11, shape_after="> (`x`). End.")


def moved():
    old = tf.with_toc(OLD)
    new, report = mv.move(old, P)
    T = tf.parse(new)
    shape = [(tf.section_name(s), [(c.title, [k.title for k in c.children]) for c in s.children]) for s in T.sections]
    check(shape == [
        ("Current sprint", [("Sprint card", [])]),
        ("Before launch", [("Must card early", []), ("Fetcher", ["Fetcher must"]), ("Must card late", ["Its Must sub"])]),
        ("Before launch, if it fits", [("A little fix", []), ("Its Should sub", [])]),
        ("After launch", [("Fetcher after", []), ("Grouped pair", ["Pair one", "Pair two"]), ("Unlabelled after", [])]),
        ("Watching", [("A watch", [])]), ("Someday", [("A someday", [])]), ("Backlog", [])],
        f"sections in the decided order; cards by rank; sub-tasks with their card, in written order: {shape}")
    sec = T.section("Before launch")
    check(sec.lead[2] == "**Target: January 2027.**" and sec.lead[4] == "**Why a gate:** gate text.",
          "the launch gate's text opens Before launch, the target first")
    check('_Was part of "Must card late"._' in new and '_Fetcher build order: step 2 — see "Fetcher"._' in new,
          "the decided lines on the task placed apart and on the fetcher's other task")
    early = T.find("20261201-0007")[0]
    check(early.lead[2] == "<!-- review #007 | group=Process | kind=Fix -->", f"bucket= and rank= out: {early.lead[2]}")
    check(T.find("20261201-0011")[0].number == 11 and T.find("20261201-0012")[0].number == 12
          and T.find("20261201-0013")[0].number == 13, "the never-shown tasks numbered on, in file order")
    pair = T.find("20261222-0001b")[0]
    check(pair.number == 15 and "_Why it matters:_ Built together." in pair.lead and "Pair text." in pair.lead,
          f"a grouping heading became a card: an ID, a number, a why line, its text kept: {pair.lead}")
    check("The order paragraph." not in new and "_Formerly: fast_" not in new and "### Speed" not in new
          and "_Formerly: post-launch_" in new, "the old headings and lines go; After launch keeps its opening")
    check("> **The shape** (2026-12-22, #141)" in new, "the shape note joins the opening instructions")
    problems = mv.all_checks(old, new, report)
    check(not problems, f"every check passes: {problems}")
    # a check that should catch a change: one task's text altered after the move
    bad = new.replace("Text of Pair one.", "Text of Pair 1.")
    check(any("own text changed" in p for p in mv.check_task_text(old, bad, report)), "an altered task is caught")
    lost = new.replace("<!-- id 20261201-0013 -->", "<!-- id 20261201-0099 -->")
    check(mv.check_ids(old, lost, report["new_ids"]), "a lost ID is caught")
test("TODOMOVE-001", "the old shape moves into the decided one, and its checks pass", moved)


def refuses_the_unknown():
    old = tf.with_toc(OLD.replace("#### Little fixes", "#### Something new"))
    try:
        mv.move(old, P)
        check(False, "an unknown grouping heading is refused")
    except mv.Stop as e:
        check("Something new" in str(e), f"refused, naming it: {e}")
test("TODOMOVE-002", "a heading the move doesn't know stops it — never guessed", refuses_the_unknown)

done()
