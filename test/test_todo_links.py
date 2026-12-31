# Tests for the TODO's links between tasks: every link runs both ways (Ron, 2026-12-30: "any links between tasks should
# be bidirectional so dependencies are not missed even after re-ordering of tasks") — tools/todo_file.py one_way_links.
# tags: backlog, tier 1
# covers: TODO.md, tools/todo_file.py, test/todo_fixture.py
# Run: .venv/Scripts/python.exe test/test_todo_links.py
#
# A task links another by its #number or by its quoted title ("Keep your tabs and browsers in step…"). A one-way link
# is fixed by a line in the other task naming it back — "**Linked from** …: "Its title…" (#NNN) — why."
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "test"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import todo_file as tf   # noqa: E402
from todo_fixture import fixture, task   # noqa: E402


def small(extra_a=(), extra_b=(), extra_sub=(), backlog=()):
    """A TODO with two cards in Before launch (one with a sub-task) and a Backlog, each line list added to its task."""
    return fixture("\n".join([
        "<!-- TOC -->", "", "- [TODO](#todo)", "", "<!-- /TOC -->", "", "", "# TODO", "", "## Current sprint", "",
        "## Before launch", "",
        *task(3, "Keep your tabs and browsers in step: catch up quietly", "20261201-0001", "<!-- review #015 -->",
              extra=list(extra_a)), "",
        *task(4, "The tabs card's own sub-task about catching up", "20261201-0002", "<!-- review #016 -->",
              extra=list(extra_sub)), "",
        *task(3, "Outside code libraries: exact versions and checks", "20261201-0003", "<!-- review #060 -->",
              extra=list(extra_b)), "",
        "## 📥 Backlog", "",
        *task(3, "A new idea waiting for grooming", "20261201-0004", extra=list(backlog)), "",
    ]))


def one_way(text):
    return [(a.title[:20], b.title[:20], how) for a, b, how in tf.one_way_links(tf.parse(text))]


def real_file():
    with open(os.path.join(ROOT, "TODO.md"), encoding="utf-8", newline="") as f:
        found = tf.one_way_links(tf.parse(f.read()))
    check(not found, "one-way links in TODO.md — write a line back in each target task:\n" + "\n".join(
        f'  {a.title[:60]} (line {a.line}) → {b.title[:60]} (line {b.line}), by {how}' for a, b, how in found))


def by_number_and_title():
    w = one_way(small(extra_a=["Weighed with #060 at grooming."]))
    check(w == [("Keep your tabs and b", "Outside code librari", "#060")], f"a #number with no way back: {w}")
    w = one_way(small(extra_b=['See "Keep your tabs and browsers in step…" for the catch-up.']))
    check(len(w) == 1 and w[0][0].startswith("Outside") and w[0][2].startswith('"Keep your tabs'),
          f"a quoted title with no way back: {w}")
    w = one_way(small(extra_a=["Weighed with #060 at grooming."],
                      extra_b=['**Linked from**: "Keep your tabs and browsers in step…" (#015) — weighed together.']))
    check(w == [], f"a link back by title or number makes it two-way: {w}")
    # 2026-12-30: a quoted title that wraps onto the next line glued its two words ("sayswho") and wasn't found
    w = one_way(small(extra_b=['See "Keep your tabs and browsers', 'in step…" for the catch-up.']))
    check(len(w) == 1 and w[0][0].startswith("Outside"), f"a quoted title wrapped across two lines is found: {w}")


def not_links():
    w = one_way(small(extra_sub=['Part of "Keep your tabs and browsers in step…".']))
    check(w == [], f"a sub-task naming its own card isn't a link: {w}")
    w = one_way(small(backlog=["Would sit beside #060 and #015."]))
    check(w == [], f"a Backlog entry's links wait for grooming: {w}")
    w = one_way(small(extra_a=['Its "Outside code libraries are checked" button.']))
    check(len(w) == 1, f"a quote reading like a title IS a link unless NOT_LINKS names the pair: {w}")
    check(all(len(k) == 2 and why for k, why in tf.NOT_LINKS.items()), "each NOT_LINKS entry is a pair with its why")


test("TODOLINK-001", "TODO.md has no one-way link between tasks — each names the other back", real_file)
test("TODOLINK-002", "a link by #number or by quoted title with no link back is found; a link back by either makes it "
     "two-way", by_number_and_title)
test("TODOLINK-003", "not counted: a sub-task naming its own card, a Backlog entry's links (placed at grooming), and the "
     "pairs NOT_LINKS names (a quote of something on screen)", not_links)
done()
