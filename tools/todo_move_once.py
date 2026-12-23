#!/usr/bin/env python3
"""
todo_move_once.py — the one-time move of TODO.md into the shape the TODO page edits (#141, decided 2026-12-10 and at
the 2026-12-22 check-in — docs/design/TODO-EDITOR.md). Run once, then deleted in the same branch.

    py tools/todo_move_once.py            what it would do: the checks, the counts, every line it would take out
    py tools/todo_move_once.py --write    the same, then TODO.md written (only if every check passed)

What it does:
  1. Seven sections, in the decided order: Current sprint · Before launch · Before launch, if it fits · 🗄️ After launch ·
     👀 Watching · 🧊 Someday · 📥 Backlog. "Up next", "The launch gate", "High priority" and "Polish" go.
  2. Each card to the section its bucket label names, cards in the review page's order (rank); a card's sub-tasks
     with it, in their written order. A sub-task placed in another section than its card becomes a card there, with
     a line "Was part of …" (the check-in's item 2).
  3. The grouping headings (item 3): three become cards holding their tasks; "Fetcher work, in build order" a card for
     its Before-launch tasks, its other tasks each with a "Fetcher build order: step N" line; the rest dissolve.
  4. Tasks at ###, sub-tasks at ####; the bucket= and rank= labels taken out; the tasks the page never showed get
     numbers from #157 (item 6; their labels stay empty); After launch's own tasks at its end, in file order (item 4).
  5. The launch gate's text becomes Before launch's opening, word for word (item 5); the table of contents rebuilt.
The checks (it refuses to write if one fails): every task ID before = after; each task's own text unchanged except its
header's level, its label line and the decided lines; every line that leaves is listed; check-toc and commit check 11
pass; the counts per section match the labels; todo_file reads the result back byte for byte.
"""
import collections
import importlib.util
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backlog_report as br  # noqa: E402
import todo_file as tf  # noqa: E402

_spec = importlib.util.spec_from_file_location("check_removed", os.path.join(ROOT, "git-hooks", "check-removed-tasks.py"))
crt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(crt)

HEAD_RE = re.compile(r'^(#{2,5}) (.+)$')
BUCKET = {"Sprint": "Current sprint", "Must": "Before launch", "Should": "Before launch, if it fits",
          "After": "After launch"}
NEW_ORDER = ["Current sprint", "Before launch", "Before launch, if it fits", "After launch", "Watching", "Someday",
             "Backlog"]

# The decisions, as data (the tests give their own) -------------------------------------------------------------------
POLICY = {
    "up_next": "## 🔝 Up next",
    "after_launch": "## 🗄️ After launch",
    "gate": "### 🚦 The launch gate — target: January 2027",
    "gate_target": "**Target: January 2027.**",
    "old_subsections": ["### High priority", "### Polish"],
    # headings that become cards holding their tasks (item 3), with the "why it matters" line a task needs
    "card_groups": {
        "Search improvements": "Both parts answer the same question — \"is this book in my library?\" — so they are "
                               "built together.",
        "The left pane, one release": "All three change the left pane, so it is designed once and built as one release.",
        "Tag lists and long lists, one release": "All four sit on one shared scrolling list — one build, one test round.",
    },
    "fetcher": "Fetcher work, in build order",
    "fetcher_why": "The fetcher tasks depend on each other; one build order means fewer test rounds on Amazon, each one "
                   "a chance to trip its human check.",
    "fetcher_section": "Must",
    "fetcher_steps": {29: "steps 1 and 4", 30: "step 1", 31: "step 2", 34: "step 4", 35: "step 4", 36: "step 4",
                      37: "step 4", 38: "step 6", 39: "step 6"},
    "dissolve": ["Everyday organizing", "Moving and selecting", "Small fixes",
                 "Speed", "Relay and sync", "Features", "Technical clean-up"],
    "group_ids": ["20261222-1930a", "20261222-1930b", "20261222-1930c", "20261222-1930d"],
    "first_new_number": 157,
    "leads": {
        "Current sprint": [
            "The sprint's tasks, first (Ron, 2026-12-22). **The order is the order below — the top task here is next**,",
            "then down the list: Current sprint, then Before launch, then Before launch, if it fits. The table of contents",
            "shows it (Ron, 2026-11-10: the table of contents is how the order is read, so the tasks themselves sit in that",
            "order; a separate \"order of work\" list drifted). To change the order, move the task — on the TODO page",
            "(`tools/todo_editor.py`) or here.",
        ],
        "Before launch, if it fits": [
            "Wanted before launch, if there's room; the launch doesn't wait for them.",
        ],
    },
    "shape_note": [
        ">",
        "> **The shape** (2026-12-22, #141): each section is a `##` header, each task a `###` header in its section,",
        "> and a task's sub-tasks `####` headers under it; a task's labels (group, test, kind, size, what it waits on,",
        "> the reason) are the `<!-- review #n | … -->` line under its ID line, and its place is only where it sits. The",
        "> TODO page (`tools/todo_editor.py`) reads and writes this file and refuses any other shape, naming the line;",
        "> `py tools/todo_editor.py --release` takes out every ✅ task and prints the `done <id>` list for the release",
        "> commit.",
    ],
    "shape_after": "> (`git-hooks/check-toc.js`). Headers: about 80 characters, 132 at most, no internal names.",
    "separator_before": {"Before launch", "Before launch, if it fits", "After launch", "Watching"},
}


class Stop(Exception):
    pass


def chunks(lines, start):
    """Every header from `start` on: (index, level, title, own lines up to the last real one)."""
    heads = [(i, len(m.group(1)), m.group(2).strip()) for i in range(start, len(lines)) if (m := HEAD_RE.match(lines[i]))]
    out = []
    for k, (i, lv, title) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        own = lines[i:end]
        while own and tf.is_gap(own[-1]):
            own.pop()
        out.append({"i": i, "level": lv, "title": title, "lines": own,
                    "task": any(tf.WHY in ln for ln in own)})
    return out


def label_of(lines):
    """(number, fields) of a task's label line (right under its ID line), or (None, [])."""
    if len(lines) > 2 and tf.LABEL_RE.match(lines[2]):
        return tf.parse_label(lines[2])
    return None, []


def task_id(lines):
    m = tf.ID_RE.match(lines[1].strip()) if len(lines) > 1 else None
    if not m:
        raise Stop(f'"{lines[0]}" has no ID line right under it')
    return m.group(1)


def read_old(text, P):
    """The old file → (preamble lines, section leads by old header, the tasks in file order)."""
    lines = text.split("\n")
    todo = next(i for i, ln in enumerate(lines) if ln.startswith("# TODO"))
    start = next(i for i in range(todo, len(lines)) if lines[i].startswith("## "))
    pre = lines[:start]
    leads, tasks = {}, []
    section = sub_of = group = None
    gate_lead = None
    for c in chunks(lines, start):
        lv, title = c["level"], c["title"]
        if lv == 2:
            section, sub_of, group = c["lines"][0], None, None
            leads[section] = c["lines"]
            continue
        if not c["task"]:
            if section == P["up_next"] and lv == 3:
                if c["lines"][0] == P["gate"]:
                    gate_lead = c["lines"]
                elif c["lines"][0] not in P["old_subsections"]:
                    raise Stop(f"an Up next sub-section this move doesn't know: {c['lines'][0]}")
                sub_of = group = None
                continue
            known = set(P["card_groups"]) | {P["fetcher"]} | set(P["dissolve"])
            if title not in known:
                raise Stop(f"a grouping heading this move doesn't know: {c['lines'][0]} (line {c['i'] + 1})")
            group, sub_of = {"title": title, "lines": c["lines"]}, None
            continue
        n, fields = label_of(c["lines"])
        f = dict(fields)
        t = {"id": task_id(c["lines"]), "n": n, "fields": fields, "bucket": f.get("bucket"),
             "rank": int(f["rank"]) if "rank" in f else None, "lines": c["lines"], "section": section,
             "card": None, "group": None, "line": c["i"] + 1}
        if section == P["up_next"]:
            if lv == 4:
                sub_of, group = t, None
            elif lv == 5:
                if sub_of is not None:
                    t["card"] = sub_of["id"]
                elif group is not None:
                    t["group"] = group
                else:
                    raise Stop(f"a ##### task with nothing above it: line {t['line']}")
            else:
                raise Stop(f"a task at level {lv} in Up next: line {t['line']}")
            if t["bucket"] not in BUCKET:
                raise Stop(f"#{n}'s bucket {t['bucket']!r} names no section (line {t['line']})")
        elif section == P["after_launch"]:
            if lv != 4:
                raise Stop(f"a task at level {lv} in After launch: line {t['line']}")
            t["bucket"], t["group"] = "After", group
        else:
            if lv != 3:
                raise Stop(f"a task at level {lv} in {section}: line {t['line']}")
        tasks.append(t)
    if gate_lead is None:
        raise Stop("the launch gate's heading wasn't found")
    return pre, leads, gate_lead, tasks


def wrap(text, width=120):
    """A new paragraph, wrapped as TODO.md's lines are (120 characters)."""
    import textwrap
    return textwrap.wrap(text, width=width, break_long_words=False, break_on_hyphens=False)


def relevel(lines, level, extra=None, number=None):
    """A task's lines at its new level: the bucket= and rank= labels out; a label line (number) where it had none; one
    decided line under the labels (extra)."""
    out = ["#" * level + lines[0].lstrip("#")] + list(lines[1:])
    n, fields = label_of(lines)
    if n is not None:
        out[2] = tf.format_label(n, [(k, v) for k, v in fields if k not in ("bucket", "rank")]) \
            if any(k in ("bucket", "rank") for k, _ in fields) else out[2]
        at = 3
    else:
        out.insert(2, tf.format_label(number, []))
        at = 3
    if extra:
        out[at:at] = ["", extra]
    return out


def move(text, P=POLICY):
    """The old TODO.md → (the new text, a report: the counts and the lines that left)."""
    if "\r\n" in text:
        raise Stop("TODO.md has Windows line endings; the move expects the repository's (LF)")
    pre, leads, gate_lead, tasks = read_old(text, P)
    by_id = {t["id"]: t for t in tasks}
    cards = {name: [] for name in NEW_ORDER}          # name → [(sort key, card dict)]
    # a card: {"lines": own lines (level 3), "subs": [lines (level 4)], "key": ...}
    tail = {"After launch": [], "Watching": [], "Someday": [], "Backlog": []}   # never shown on the page: file order, at the end
    groups = {}                                       # group title → card dict (the card-groups and the fetcher)
    gids = iter(P["group_ids"])
    for t in tasks:
        if t["section"] not in (P["up_next"], P["after_launch"]):
            name = tf.section_name(tf.Node(2, [t["section"]], 0))
            tail[name].append({"task": t, "subs": []})
            continue
        if t["section"] == P["after_launch"]:
            tail["After launch"].append({"task": t, "subs": []})
            continue
        home = BUCKET[t["bucket"]]
        if t["card"] is not None:
            card = by_id[t["card"]]
            if card["bucket"] == t["bucket"]:
                card.setdefault("_subs", []).append(t)
                continue
            t["_extra"] = f'_Was part of "{re.sub(r"^[✅🚧 ]+", "", card["lines"][0].lstrip("#").strip())}"._'
        elif t["group"] is not None:
            g = t["group"]["title"]
            if g in P["card_groups"] or (g == P["fetcher"] and t["bucket"] == P["fetcher_section"]):
                gc = groups.get(g)
                if gc is None:
                    gc = groups[g] = {"title": g, "heading": t["group"]["lines"], "members": [], "bucket": t["bucket"],
                                      "id": next(gids)}
                if gc["bucket"] != t["bucket"]:
                    raise Stop(f'"{g}" holds tasks placed in different sections — the move can\'t make it one card')
                gc["members"].append(t)
                continue
            if g == P["fetcher"]:
                step = P["fetcher_steps"].get(t["n"])
                if step is None:
                    raise Stop(f"#{t['n']} is in the fetcher's build order but has no step in the move's list")
                t["_extra"] = f'_Fetcher build order: {step} — see "{P["fetcher"]}"._'
        cards[home].append(((t["rank"], t["n"]), {"task": t}))
    for g, gc in groups.items():
        cards[BUCKET[gc["bucket"]]].append(((min(m["rank"] for m in gc["members"]), 0), {"group": gc}))
    unused = set(P["fetcher_steps"]) - {t["n"] for t in tasks if t.get("_extra", "").startswith("_Fetcher build")}
    if unused:
        raise Stop(f"fetcher build-order steps for tasks not found: {sorted(unused)}")
    # numbers for the tasks the page never showed, then the new group cards — in the new file's order
    nxt = P["first_new_number"]
    for name in ("After launch", "Watching", "Someday"):
        for c in tail[name]:
            if c["task"]["n"] is None:
                c["task"]["_number"] = nxt
                nxt += 1
    out_sections = []
    for name in NEW_ORDER:
        ordered = [c for _, c in sorted(cards[name], key=lambda kc: kc[0])] + tail.get(name, [])
        blocks = []
        for c in ordered:
            if "group" in c:
                gc = c["group"]
                fields = []
                common = {dict(m["fields"]).get("group") for m in gc["members"]}
                if len(common) == 1 and None not in common:
                    fields.append(("group", common.pop()))
                kinds = {dict(m["fields"]).get("kind") for m in gc["members"]}
                if len(kinds) == 1 and None not in kinds:
                    fields.append(("kind", kinds.pop()))
                head = gc["heading"]
                body = head[1:]
                while body and not body[0].strip():
                    body = body[1:]
                gc["_number"] = nxt
                nxt += 1
                why = P['fetcher_why'] if gc['title'] == P['fetcher'] else P['card_groups'][gc['title']]
                lead = ["### " + gc["title"], f"<!-- id {gc['id']} -->", tf.format_label(gc["_number"], fields), "",
                        *wrap(f"{tf.WHY} {why}"), "", *body]
                blocks.append([lead] + [relevel(m["lines"], 4) for m in gc["members"]])
                continue
            t = c["task"]
            subs = [relevel(s["lines"], 4) for s in t.get("_subs", [])]
            blocks.append([relevel(t["lines"], 3, t.get("_extra"), t.get("_number"))] + subs)
        out_sections.append((name, blocks))
    # the section leads
    old_lead = {tf.section_name(tf.Node(2, [h], 0)): ln for h, ln in leads.items()}
    gate_body = gate_lead[1:]
    while gate_body and not gate_body[0].strip():
        gate_body = gate_body[1:]
    new_leads = {
        "Current sprint": ["## Current sprint", "", *P["leads"]["Current sprint"]],
        "Before launch": ["## Before launch", "", P["gate_target"], "", *gate_body],
        "Before launch, if it fits": ["## Before launch, if it fits", "", *P["leads"]["Before launch, if it fits"]],
    }
    for name in ("After launch", "Watching", "Someday", "Backlog"):
        new_leads[name] = old_lead[name]
    # the preamble: the shape note after its last instructions line; its trailing gap (---) kept
    pre_lead, pre_gap = tf._split(pre)
    if P["shape_after"] in pre_lead:
        at = pre_lead.index(P["shape_after"]) + 1
        pre_lead = pre_lead[:at] + P["shape_note"] + pre_lead[at:]
    out = pre_lead + pre_gap
    for k, (name, blocks) in enumerate(out_sections):
        if k:
            out += ["", "---", ""] if name in P["separator_before"] else [""]
        out += new_leads[name]
        for card in blocks:
            out += [""] + card[0]
            for sub in card[1:]:
                out += [""] + sub
    out += [""]
    if not text.endswith("\n"):
        out.pop()
    new = tf.with_toc("\n".join(out))
    new_ids = [gc["id"] for gc in groups.values()]
    return new, {"tasks": tasks, "groups": groups, "new_ids": new_ids, "leads": new_leads}


# --- the checks ---------------------------------------------------------------------------------------------------------
def check_ids(old, new, new_ids):
    before = {t["id"] for t in br.parse(old)} | {m for t in br.parse(old) for m in t["merged"]}
    after = {t["id"] for t in br.parse(new)} | {m for t in br.parse(new) for m in t["merged"]}
    problems = []
    if before != after - set(new_ids):
        problems.append(f"IDs lost: {sorted(before - after)}; IDs gained: {sorted(after - before - set(new_ids))}")
    return problems


def check_task_text(old, new, report):
    """Each task's own text, line for line, except its header's level, its label line and the decided lines."""
    problems = []
    t_new = tf.parse(new)
    for t in report["tasks"]:
        node = t_new.find(t["id"])[0]
        a, b = list(t["lines"]), list(node.lead)
        if a[0].lstrip("#") != b[0].lstrip("#"):
            problems.append(f"#{t['n']} {t['id']}: its header changed")
        n, fields = label_of(a)
        if n is not None:
            want = tf.format_label(n, [(k, v) for k, v in fields if k not in ("bucket", "rank")]) \
                if any(k in ("bucket", "rank") for k, _ in fields) else a[2]
            if b[2] != want:
                problems.append(f"#{t['n']} {t['id']}: its label line is {b[2]!r}, expected {want!r}")
            a, b = a[3:], b[3:]
        else:
            if not tf.LABEL_RE.match(b[2]) or tf.parse_label(b[2])[1]:
                problems.append(f"{t['id']}: no new, empty label line under its ID")
            a, b = a[2:], b[3:]
        if t.get("_extra"):
            if b[:2] != ["", t["_extra"]]:
                problems.append(f"#{t['n']} {t['id']}: the decided line isn't under its labels")
            b = b[2:]
        if a != b:
            problems.append(f"#{t['n']} {t['id']}: its own text changed")
    return problems


def removed_lines(old, new):
    """The real lines of the old file that the new one no longer has (with a count), the table of contents aside —
    re-levelled headers, relabelled lines and what the move takes out on purpose, printed for the record."""
    strip_toc = lambda s: s.split("<!-- /TOC -->", 1)[1].split("\n")   # noqa: E731
    o = collections.Counter(ln for ln in strip_toc(old) if ln.strip())
    n = collections.Counter(ln for ln in strip_toc(new) if ln.strip())
    return o - n


def check_toc(new):
    p = os.path.join(tempfile.mkdtemp(prefix="rw-todo-move-"), "TODO.md")
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(new)
    r = subprocess.run(["node", os.path.join(ROOT, "git-hooks", "check-toc.js"), p], capture_output=True, text=True,
                       encoding="utf-8")
    return [] if r.returncode == 0 else [r.stdout + r.stderr]


def counts(old, new, report):
    """Tasks per section, by the labels (before) and by where they sit (after, the new group cards left out)."""
    want = collections.Counter()
    for t in report["tasks"]:
        if t["bucket"]:
            want[BUCKET[t["bucket"]]] += 1
        else:
            want[tf.section_name(tf.Node(2, [t["section"]], 0))] += 1
    got = collections.Counter()
    gids = set(report["new_ids"])
    for s in tf.parse(new).sections:
        for c in s.children:
            for k in [c, *c.children]:
                if k.id not in gids:
                    got[tf.section_name(s)] += 1
    return want, got


def all_checks(old, new, report):
    problems = check_ids(old, new, report["new_ids"])
    problems += check_task_text(old, new, report)
    problems += check_toc(new)
    problems += [f"check 11: {p}" for p in crt.removal_problems(old, new, "")]
    want, got = counts(old, new, report)
    if want != got:
        problems.append(f"the counts per section don't match the labels: labels {dict(want)}, file {dict(got)}")
    t = tf.parse(new)
    if t.text() != new:
        problems.append("todo_file doesn't read the result back byte for byte")
    if [x.id for x in t.tasks()] != [x["id"] for x in br.parse(new)]:
        problems.append("todo_file and the backlog report find different tasks")
    return problems


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    argv = sys.argv[1:] if argv is None else argv
    path = os.environ.get("RW_TODO_FILE") or os.path.join(ROOT, "TODO.md")
    with open(path, encoding="utf-8", newline="") as f:
        old = f.read()
    new, report = move(old)
    problems = all_checks(old, new, report)
    want, got = counts(old, new, report)
    print(f"Tasks before: {len(br.parse(old))}; after: {len(br.parse(new))} "
          f"(+{len(report['new_ids'])} new cards from grouping headings).")
    print("Per section — by the labels, and as the file now holds them (without the new cards):")
    for name in NEW_ORDER:
        extra = sum(1 for g in report["groups"].values() if BUCKET[g["bucket"]] == name)
        print(f"  {name:26} labels {want[name]:3}   file {got[name]:3}" + (f"   (+{extra} new card(s))" if extra else ""))
    gone = removed_lines(old, new)
    headers = sum(c for ln, c in gone.items() if HEAD_RE.match(ln))
    labels = sum(c for ln, c in gone.items() if tf.LABEL_RE.match(ln))
    print(f"\nLines taken out: {headers} headers (re-levelled or gone), {labels} label lines (bucket= and rank= out), and:")
    for ln, c in gone.items():
        if not HEAD_RE.match(ln) and not tf.LABEL_RE.match(ln):
            print(f"  {'' if c == 1 else f'{c}× '}{ln[:150]}")
    print("Headers gone entirely:")
    new_heads = {ln.lstrip("#") for ln in new.split("\n") if HEAD_RE.match(ln)}
    for ln in gone:
        if HEAD_RE.match(ln) and ln.lstrip("#") not in new_heads:
            print(f"  {ln}")
    if problems:
        print("\nNOT WRITTEN — a check failed:\n  " + "\n  ".join(problems))
        return 1
    print("\nEvery check passed.")
    if "--write" in argv:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(new)
        print(f"Written: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
