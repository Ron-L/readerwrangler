# Tests for tools/todo_review.py — the TODO's review page is built FROM TODO.md, and its changes go back INTO TODO.md.
# tags: backlog, tier 1
# covers: tools/todo_review.py, tools/todo_review_page.tmpl, git-hooks/check-toc.js, tools/backlog_report.py
# Run: python test/test_todo_review.py
#
# 2026-12-07 (Ron: "why keep a TODO.md separately? Are we just creating extra work to keep it in sync?"): TODO.md stays
# the record; each task carries a review line under its ID line; the page is generated from it and writes back through
# one script — so the page and the file can't drift (the first page was a snapshot, and #62's title and the IDs drifted
# within hours).
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402

FIXTURE = """# TODO

<!-- TOC -->

- [TODO](#todo)

<!-- /TOC -->

## 🔝 Up next

### 🚦 The launch gate — target: January 2027

#### A parent with a checklist
<!-- id 20261201-0001 -->
<!-- review #1 | bucket=Must | group=Security | test=b | size=S- | rank=2 | reason=The family. -->

_Why it matters:_ The parent's reason.

**How, in plain words** (2026-12-07)
1. Step one in plain words.
2. Step two in plain words.

##### First child
<!-- id 20261201-0002 -->
<!-- review #2 | bucket=Must | group=Security | test=b | size=M | rank=3 | reason=A child. -->

_Why it matters:_ The child's reason.

1. Its own numbered step.

#### A loose task
<!-- id 20261201-0003 -->
<!-- review #3 | bucket=Should | group=Organizing | test=d | size=L+ | rank=1 | waits=#1 | reason=Loose. -->

_Why it matters:_ Something to do.

**Decided** (Ron, 2026-12-01)
1. **Do the thing** — first. More words here.

## 🗄️ After launch
"""

spec = importlib.util.spec_from_file_location("todo_review", os.path.join(ROOT, "tools", "todo_review.py"))
tmp = tempfile.mkdtemp(prefix="rw-todo-review-")
path = os.path.join(tmp, "TODO.md")
open(path, "w", encoding="utf-8", newline="\n").write(FIXTURE)
os.environ["RW_TODO_FILE"] = path
tr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tr)
tr.toc()


def toc_ok():
    r = subprocess.run(["node", os.path.join(ROOT, "git-hooks", "check-toc.js"), path], capture_output=True, text=True)
    return r.returncode == 0, r.stdout + r.stderr


def data():
    out = os.path.join(tmp, "page.html")
    tr.build(out)
    s = open(out, encoding="utf-8").read()
    start = s.index('<script id="review-data" type="application/json">') + len('<script id="review-data" type="application/json">')
    return json.loads(s[start:s.index("</script>", start)])


def page_from_source():
    d = data()
    R = {r["n"]: r for r in d["rows"]}
    check([r["n"] for r in d["rows"]] == [3, 1, 2], f"rows in review order (rank): {[r['n'] for r in d['rows']]}")
    check(R[1]["plain"] and R[1]["how"] == ["Step one in plain words.", "Step two in plain words."], f"plain how: {R[1]['how']}")
    check(R[2]["parent_n"] == 1, "the child knows its parent")
    check(R[2]["how"] == ["Its own numbered step."], f"no Decided list: its numbered steps are its plan: {R[2]['how']}")
    check(R[3]["how"] and R[3]["how"][0].startswith("Do the thing — first"), f"Decided lead lines: {R[3]['how']}")
    check(R[3]["waits"] == "#1" and R[3]["size"] == "L+" and R[3]["section"] == "Launch gate", str(R[3]))
    ok, out = toc_ok()
    check(ok, f"the regenerated table of contents passes check-toc:\n{out}")
test("TODOREVIEW-001", "the page's data comes from TODO.md: order, fields, plain and extracted plans, parents", page_from_source)


def apply_writes_back():
    st = os.path.join(tmp, "state.json")
    json.dump({"data": {"order": [1, 2, 3], "bucket": {"1": "Must", "2": "Must", "3": "After"}, "kind": {"3": "Fix", "2": "Bogus"},
                        "note": {"3": "Moved: polish can wait."}, "done": {"2": True}}}, open(st, "w", encoding="utf-8"))
    tr.apply(st)
    t = open(path, encoding="utf-8").read()
    check("<!-- review #003 | bucket=After | group=Organizing | test=d | kind=Fix | size=L+ | rank=3 | waits=#1 | reason=Loose. -->"
          in t, "bucket, kind and rank written into #3's review line — its number in three digits")
    check("kind=Bogus" not in t, "a kind that isn't Fix, Feature or Upkeep is refused")
    check("_Ron's note (" in t and "):_ Moved: polish can wait." in t, "the note written under #3")
    check("##### ✅ First child" in t, "the ticked child got its ✅")
    ok, out = toc_ok()
    check(ok and "✅ First child" in t.split("<!-- /TOC -->")[0], f"the table of contents follows the ✅:\n{out}")
    R = {r["n"]: r for r in data()["rows"]}
    check(R[3]["note"] == "Moved: polish can wait." and R[2]["done"] and R[3]["bucket"] == "After" and R[3]["kind"] == "Fix",
          "a rebuild reads the applied note, tick, bucket and kind back")
    json.dump({"data": {"order": [1, 2, 3], "bucket": {}, "kind": {"3": ""}, "note": {"3": ""}, "done": {"2": False}}},
              open(st, "w", encoding="utf-8"))
    tr.apply(st)
    t = open(path, encoding="utf-8").read()
    check("Ron's note" not in t and "##### First child" in t, "an emptied note is removed; an untick removes the ✅")
    check("kind=" not in t, "a cleared kind leaves the review line")
test("TODOREVIEW-002", "apply writes order, buckets, kinds, notes and ticks into TODO.md — and takes them back out",
     apply_writes_back)


def backlog_report_still_reads_it():
    spec2 = importlib.util.spec_from_file_location("backlog_report", os.path.join(ROOT, "tools", "backlog_report.py"))
    br = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(br)
    tasks = br.parse(open(path, encoding="utf-8").read())
    ids = sorted(t["id"] for t in tasks)
    check(ids == ["20261201-0001", "20261201-0002", "20261201-0003"],
          f"the backlog report's parser finds every task and its ID past the review line: {ids}")
test("TODOREVIEW-003", "the review line doesn't disturb the backlog report's reading of a task", backlog_report_still_reads_it)


# 2026-12-08 (Ron: "I'd check the checkboxes for these 2 and say apply and you'd take them out of the list"): a card
# ticked Done leaves TODO.md at apply, with its checklist — never while an item of it is still open.
def done_cards_leave():
    st = os.path.join(tmp, "state.json")
    before = open(path, encoding="utf-8").read()
    json.dump({"data": {"order": [1, 2, 3], "done": {"1": True, "2": False}}}, open(st, "w", encoding="utf-8"))
    try:
        tr.apply(st)
        refused = False
    except SystemExit as e:
        refused = "#002" in str(e) and "NOT applied" in str(e)
    check(refused and open(path, encoding="utf-8").read() == before,
          "a card ticked Done with an open checklist item is refused, naming the item — and nothing changes")
    json.dump({"data": {"order": [1, 2, 3], "done": {"3": True}}}, open(st, "w", encoding="utf-8"))
    removed = tr.apply(st)
    t = open(path, encoding="utf-8").read()
    check(removed == ["20261201-0003"] and "A loose task" not in t and "20261201-0003" not in t,
          f"a finished card is taken out, ID and all, and its ID is returned for the commit: {removed}")
    check("A parent with a checklist" in t and "First child" in t, "the other tasks stay")
    json.dump({"data": {"order": [1, 2], "done": {"1": True, "2": True}}}, open(st, "w", encoding="utf-8"))
    removed = tr.apply(st)
    t = open(path, encoding="utf-8").read()
    check(sorted(removed) == ["20261201-0001", "20261201-0002"] and "First child" not in t,
          f"a finished card leaves with its checklist — every ID returned: {removed}")
    ok, out = toc_ok()
    check(ok and "## 🗄️ After launch" in t, f"what's left still passes check-toc, the next section untouched:\n{out}")
test("TODOREVIEW-004", "a card ticked Done leaves TODO.md at apply, with its checklist — refused while an item is open",
     done_cards_leave)


def cards_wear_their_bucket():
    # Ron, 2026-12-22: "so as I scan, it is really easy to see when I pass from 1 bucket to the next" — and
    # automatically: the colour comes from the bucket the card sits in (a rule on the bucket, not on the card), so a
    # card dragged to another bucket changes colour by itself. Every bucket the tool knows has its rule.
    css = open(os.path.join(ROOT, "tools", "todo_review_page.tmpl"), encoding="utf-8").read()
    var = {"Sprint": "sprint", "Must": "must", "Should": "should", "After": "after", "Close": "close"}
    check(tr.BUCKETS[0] == "Sprint" and tr.BLABEL["Sprint"] == "Current sprint",
          "the current sprint is a bucket of its own, first (Ron, 2026-12-22)")
    for b in tr.BUCKETS:
        rule = re.search(r'\.bucket\[data-b="%s"\] \.task \{[^}]*background: var\(--%s-bg\)[^}]*border-left: 4px solid '
                         r'var\(--%s\)' % (b, var[b], var[b]), css)
        check(rule is not None, f"cards in {b} take {b}'s colours from their bucket")
test("TODOREVIEW-005", "every card wears its bucket's colours, from the bucket it sits in", cards_wear_their_bucket)

done()
