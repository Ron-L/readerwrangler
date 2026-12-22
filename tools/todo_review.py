#!/usr/bin/env python3
"""
todo_review.py — the TODO's review page: built FROM TODO.md, and its changes written BACK into TODO.md.

TODO.md stays the one record (git history, the commit checks, the backlog report); the page is how Ron reads and steers
it (Ron, 2026-12-07: "HTML as the viewer/editor and MD as the backend… like looking at assembler instead of C").

Each task carries its review fields on ONE line right under its ID line (the ID line's own format is strict — two checks
read it — so it is left alone):

    <!-- review #14 | bucket=Must | group=Recovery & data safety | test=a | size=M | rank=15 | waits=#44 | reason=… -->

  #n      the task's review number — stable; Ron refers to tasks by it
  bucket  Sprint (the current sprint) · Must (before launch) · Should (before launch, if it fits) · After (after
          launch) · Close (done or duplicate)
  group   the shared surface it belongs to          test   a loss · b false or unsafe · c newcomer road · d polish · - process
  kind    Fix · Feature · Upkeep (optional)         (Ron, 2026-12-08: fixes and features told apart)
  size    S/M/L with + or − (honest guesses)        rank   its place in the review's order
  waits   what it waits on                          reason Claude's one-line reason for the bucket

Ron's note on a task is a visible line just below: `_Ron's note (2026-12-07):_ …`. A task's plain-words plan, when it
has one, is a `**How, in plain words**` list in its body (the page prefers it to the extracted "Decided" lines).

Usage:
  py tools/todo_review.py build OUT.html            the page (template: tools/todo_review_page.tmpl), from TODO.md
  py tools/todo_review.py apply STATE.json          the page's saved state (read back from its database) → TODO.md:
                                                    buckets, kinds, order, notes, ticks (✅); the table of contents
                                                    regenerated
  py tools/todo_review.py seed FIELDS.json          one time: write the review line onto every task listed
  py tools/todo_review.py toc                       regenerate the table of contents only
"""
import json
import os
import re
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODO = os.environ.get("RW_TODO_FILE") or os.path.join(ROOT, "TODO.md")   # a copy, for the tests
TEMPLATE = os.path.join(ROOT, "tools", "todo_review_page.tmpl")   # not .html: GitHub publishes every file, and a
#   page here would run at readerwrangler.com (commit check 12 refused it, 2026-12-07)

ID_RE = re.compile(r'^<!-- id (\d{8}-\d{4}[a-z]*)(?:\s*;\s*merged\s+([0-9a-z, \-]+))? -->\s*$')   # = check-toc.js
REVIEW_RE = re.compile(r'^<!-- review #(\d+)((?: \| [a-z]+=[^|]*)*) -->\s*$')
NOTE_RE = re.compile(r"^_Ron's note \((\d{4}-\d{2}-\d{2})\):_ (.*)$")
HEADER_RE = re.compile(r'^(#{1,6})\s+(.*?)\s*#*\s*$')
BUCKETS = ["Sprint", "Must", "Should", "After", "Close"]   # Sprint: the current sprint's tasks (Ron, 2026-12-22)
BLABEL = {"Sprint": "Current sprint", "Must": "Before launch", "Should": "Before launch, if it fits", "After": "After launch",
          "Close": "Close (done or duplicate)"}
TEST = {"a": "Loss", "b": "False or unsafe", "c": "Newcomer road", "d": "Polish", "-": "Process"}
# What kind of work (Ron, 2026-12-08: "group the after launch as Feature Additions vs Fixes and prioritize the Fixes")
KIND = {"Fix": "Fix — something wrong today", "Feature": "Feature — something new",
        "Upkeep": "Upkeep — behind the scenes, nobody sees it"}
GROUP_ORDER = ["Recovery & data safety", "Security", "Truth & words", "Hosting & operations", "Cloud Sync rename & setup",
               "Newcomer road", "Launch materials", "Site pages", "Notices & reports", "Fetcher", "Cloud & phone",
               "Dialogs & buttons", "Organizing", "Clean-up", "Process"]
UP_NEXT, AFTER_LAUNCH = "## 🔝 Up next", "## 🗄️ After launch"


def read():
    return open(TODO, encoding="utf-8").read().split("\n")


def write(lines):
    open(TODO, "w", encoding="utf-8", newline="\n").write("\n".join(lines))


def fmt_review(n, f):
    keys = ["bucket", "group", "test", "kind", "size", "rank", "waits", "reason"]
    parts = [f"{k}={str(f[k]).replace('|', '/').replace('-->', '—>')}" for k in keys if f.get(k) not in (None, "")]
    return f"<!-- review #{int(n):03d} | " + " | ".join(parts) + " -->"   # three digits: a search for #010 finds one task


def parse_review(line):
    m = REVIEW_RE.match(line)
    if not m:
        return None
    f = {"n": int(m.group(1))}
    for part in m.group(2).split(" | ")[1:]:
        k, _, v = part.partition("=")
        f[k] = v
    if "rank" in f:
        f["rank"] = int(f["rank"])
    return f


def clean(s):
    s = re.sub(r"~~.*?~~", "", s).replace("**", "")
    s = re.sub(r"(?<![\w])_([^_]+)_(?![\w])", r"\1", s)
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"\s*\((Ron|Claude|Ron \+ Claude|outside review)[^)]*\)", "", s)
    return re.sub(r"\s+", " ", s).strip(" —:;,")


def tasks(lines):
    """Every task in the launch scope (Up next), in file order: its header line, fields, note, body summary."""
    start = next(i for i, l in enumerate(lines) if l.startswith(UP_NEXT))
    end = next(i for i, l in enumerate(lines) if l.startswith(AFTER_LAUNCH))
    out, section, parent = [], None, None
    for i in range(start, end):
        m = HEADER_RE.match(lines[i])
        if not m:
            continue
        level, text = len(m.group(1)), m.group(2)
        if level == 3:
            section, parent = text, None
            continue
        if level not in (4, 5):
            continue
        idm = ID_RE.match(lines[i + 1]) if i + 1 < len(lines) else None
        t = {"hline": i, "level": level, "title": text.replace("✅", "").strip(), "done": "✅" in text,
             "section": section, "id": idm.group(1) if idm else "", "parent_hline": parent if level == 5 else None}
        if level == 4:
            parent = i
        if idm:
            r = parse_review(lines[i + 2]) if i + 2 < len(lines) else None
            t["review_line"] = i + 2 if r else None
            t["fields"] = r or {}
        out.append(t)
    # bodies: up to the next header of level 2–5
    for t in out:
        body, j = [], t["hline"] + 1
        while j < len(lines) and not re.match(r"^#{2,5} ", lines[j]):
            body.append(lines[j]); j += 1
        t["end"] = j
        t["note"], t["note_line"] = "", None
        for k, l in enumerate(body):
            nm = NOTE_RE.match(l)
            if nm:
                t["note"], t["note_line"] = nm.group(2), t["hline"] + 1 + k
                break
        why = re.search(r"_Why it matters:_\s*(.+?)(?:\n\n|\n\*\*)", "\n".join(body) + "\n\n", re.S)
        t["why"] = clean(why.group(1)) if why else ""
        t["how"], t["tech"], t["plain"] = summarize(body)
    return out


def summarize(body):
    """The plan: a "How, in plain words" list if the task has one, else the Decided/Revised lists' lead lines; plus the
    "How (technical)" bullets."""
    items, mode, cur, plain = [], None, None, False
    has_plain = any(l.startswith("**How, in plain words**") for l in body)
    for l in body:
        if l.startswith("**How, in plain words**"):
            mode = "plain"; continue
        if not has_plain and re.match(r"^\*\*(Decided|Revised)", l):
            mode = "dec"; continue
        if re.match(r"^\*\*How \(technical\)", l):
            mode = "tech"; continue
        if re.match(r"^\*\*", l) and mode:
            mode = None
        if mode is None:
            continue
        m = re.match(r"^(\d+)\. (.*)", l) if mode in ("dec", "plain") else re.match(r"^- (.*)", l)
        if m:
            cur = [mode, m.group(m.lastindex)]; items.append(cur)
        elif cur and l.startswith("   ") and not re.match(r"^\s+\d+\. ", l):
            cur[1] += " " + l.strip()
        elif not l.strip():
            cur = None
    if not any(m in ("dec", "plain") for m, _ in items):   # no Decided list: the task's own numbered steps are its plan
        cur = None
        for l in body:
            m = re.match(r"^(\d+)\. (.*)", l)
            if m:
                cur = ["dec", m.group(2)]; items.append(cur)
            elif cur and l.startswith("   ") and not re.match(r"^\s+\d+\. ", l):
                cur[1] += " " + l.strip()
            elif not l.strip():
                cur = None
    how, tech = [], []
    for mode, txt in items:
        if "superseded" in txt:
            continue
        if mode == "plain":
            how.append(clean(txt)); plain = True; continue
        bold = re.match(r"\*\*(.+?)\*\*", txt)
        lead = clean(bold.group(1)) if bold else ""
        rest = clean(txt[bold.end():] if bold else txt)
        first = re.split(r"(?<=[.;])\s", rest, maxsplit=1)[0]
        s = (lead + " — " + first) if (lead and len(lead) < 70 and first) else (lead or first)
        s = s[:220] + ("…" if len(s) > 220 else "")
        (how if mode == "dec" else tech).append(s)
    return how[:8], tech[:4], plain


def rows(lines):
    T = tasks(lines)
    by_h = {t["hline"]: t for t in T}
    R = []
    for t in T:
        if not t["id"]:
            continue                                   # a grouping header with no task of its own
        f = t["fields"]
        par = by_h.get(t["parent_hline"]) if t["parent_hline"] is not None else None
        sec = re.sub(r"[^\w ]", "", t["section"] or "").strip()
        sec = re.sub(r"\s+target.*$", "", sec).strip().replace("The launch gate", "Launch gate")
        R.append({"n": f.get("n"), "id": t["id"], "title": t["title"], "done": t["done"], "section": sec,
                  "parent": par["title"] if par else "", "parent_n": (par.get("fields") or {}).get("n") if par and par["id"] else None,
                  "why": t["why"], "how": t["how"], "tech": t["tech"], "plain": t["plain"], "note": t["note"],
                  "bucket": f.get("bucket", "Must"), "group": f.get("group", "Process"), "test": f.get("test", "-"),
                  "kind": f.get("kind", ""), "size": f.get("size", "M"), "rank": f.get("rank", 9999),
                  "waits": f.get("waits", ""),
                  "reason": f.get("reason", "")})
    missing = [r["title"] for r in R if r["n"] is None]
    if missing:
        sys.exit(f"todo_review: {len(missing)} task(s) have no review line — e.g. {missing[0]!r}")
    return R


def build(out):
    R = rows(read())
    R.sort(key=lambda r: (r["rank"], r["n"]))
    data = json.dumps({"rows": R, "groups": GROUP_ORDER, "buckets": BUCKETS, "blabel": BLABEL, "test": TEST, "kind": KIND,
                       "built": date.today().isoformat()}, ensure_ascii=False).replace("<", "\\u003c")
    page = open(TEMPLATE, encoding="utf-8").read().replace("{{DATA}}", data)
    open(out, "w", encoding="utf-8").write(page)
    print(f"todo_review: built {out} — {len(R)} tasks")


def apply(state_path):
    s = json.load(open(state_path, encoding="utf-8"))
    s = s.get("data", s)
    lines = read()
    T = [t for t in tasks(lines) if t["id"] and t.get("review_line") is not None]
    order = [int(n) for n in s.get("order", [])]
    rank = {n: i + 1 for i, n in enumerate(order)}
    bucket = {int(k): v for k, v in (s.get("bucket") or {}).items()}
    kind = {int(k): v for k, v in (s.get("kind") or {}).items()}
    notes = {int(k): v for k, v in (s.get("note") or {}).items()}
    done = {int(k): v for k, v in (s.get("done") or {}).items()}
    # Finished cards leave TODO.md (Ron, 2026-12-08: "I'd check the checkboxes… and you'd take them out of the list as
    # part of apply"). A card = a task with no parent task; its checklist goes with it — so every item must be done.
    by_h = {t["hline"]: t for t in tasks(lines)}
    is_done = lambda t: done[t["fields"]["n"]] if t["fields"]["n"] in done else t["done"]   # noqa: E731
    gone = [t for t in T if is_done(t) and not ((by_h.get(t["parent_hline"]) or {}).get("id"))]
    gone_h = {t["hline"] for t in gone}
    still_open = [f"#{c['fields']['n']:03d} {c['title']!r} (in #{by_h[c['parent_hline']]['fields']['n']:03d})"
                  for c in T if c["parent_hline"] in gone_h and not is_done(c)]
    if still_open:
        sys.exit("todo_review: NOT applied — nothing changed. A card ticked Done still has open checklist items: "
                 + "; ".join(still_open) + ". Tick them too, or untick the card.")
    changes = 0
    # edits from the bottom up, so earlier line numbers stay valid
    for t in sorted(T, key=lambda t: -t["hline"]):
        n = t["fields"]["n"]
        if t["hline"] in gone_h or t["parent_hline"] in gone_h:
            continue                                   # leaving below — nothing to edit in it
        f = dict(t["fields"])
        if n in rank: f["rank"] = rank[n]
        if n in bucket and bucket[n] in BUCKETS: f["bucket"] = bucket[n]
        if n in kind and (kind[n] in KIND or kind[n] == ""): f["kind"] = kind[n]   # "" = not labelled (left out)
        new_line = fmt_review(n, f)
        if lines[t["review_line"]] != new_line:
            lines[t["review_line"]] = new_line; changes += 1
        if n in notes:
            text = re.sub(r"\s+", " ", notes[n]).strip()
            if t["note_line"] is not None:
                if not text:
                    del lines[t["note_line"]]
                    if t["note_line"] < len(lines) and not lines[t["note_line"]].strip() and not lines[t["note_line"] - 1].strip():
                        del lines[t["note_line"]]
                    changes += 1
                elif not lines[t["note_line"]].endswith(text):
                    lines[t["note_line"]] = f"_Ron's note ({date.today().isoformat()}):_ {text}"; changes += 1
            elif text:
                lines[t["review_line"] + 1:t["review_line"] + 1] = ["", f"_Ron's note ({date.today().isoformat()}):_ {text}"]
                changes += 1
        if n in done and bool(done[n]) != t["done"]:
            hm = HEADER_RE.match(lines[t["hline"]])
            hashes, title = hm.group(1), hm.group(2).replace("✅", "").strip()
            lines[t["hline"]] = f"{hashes} ✅ {title}" if done[n] else f"{hashes} {title}"
            changes += 1
    removed = remove_tasks(lines, [t["id"] for t in gone])
    write(lines)
    toc()
    print(f"todo_review: applied — {changes} change(s); the table of contents regenerated")
    if removed:
        print(f"todo_review: {len(removed)} finished task(s) taken out — the commit message must say: done "
              + ", ".join(removed))
    return removed


def remove_tasks(lines, ids):
    """Take each task (by ID) out of `lines`, with its sub-tasks: its header up to the next header at its own level or
    higher. Returns every ID removed (the sub-tasks' too) — the commit says `done <id>` for each (check 11)."""
    removed = []
    by_id = {t["id"]: t for t in tasks(lines) if t["id"]}
    for t in sorted((by_id[i] for i in ids), key=lambda t: -t["hline"]):
        stop = re.compile(r"^#{2,%d} " % t["level"])
        j = t["hline"] + 1
        while j < len(lines) and not stop.match(lines[j]):
            j += 1
        removed += [ID_RE.match(lines[k]).group(1) for k in range(t["hline"], j) if ID_RE.match(lines[k])]
        del lines[t["hline"]:j]
    return removed


def slug(text):
    s = re.sub(r"[^\w\- ]", "", text.lower(), flags=re.UNICODE)
    return s.strip().replace(" ", "-")


def toc():
    lines = read()
    a = next(i for i, l in enumerate(lines) if l.strip() == "<!-- TOC -->")
    b = next(i for i, l in enumerate(lines) if l.strip() == "<!-- /TOC -->")
    heads, fence = [], False
    for i, l in enumerate(lines):
        if a <= i <= b:
            continue
        if re.match(r"^\s*```", l):
            fence = not fence; continue
        m = not fence and HEADER_RE.match(l)
        if m:
            heads.append((len(m.group(1)), m.group(2)))
    top = min(h[0] for h in heads)
    entries = ["", *[f"{'  ' * (lvl - top)}- [{text}](#{slug(text)})" for lvl, text in heads], ""]
    lines[a + 1:b] = entries
    write(lines)


def seed(fields_path):
    """One time: write the review line under each task's ID line (FIELDS.json: {id: {n, bucket, …}})."""
    F = json.load(open(fields_path, encoding="utf-8"))
    lines = read()
    T = [t for t in tasks(lines) if t["id"]]
    added = 0
    for t in sorted(T, key=lambda t: -t["hline"]):
        f = F.get(t["id"])
        if not f:
            continue
        line = fmt_review(f["n"], f)
        if t.get("review_line") is not None:
            lines[t["review_line"]] = line
        else:
            lines.insert(t["hline"] + 2, line)
        added += 1
    write(lines)
    print(f"todo_review: seeded {added} review line(s); {len(T) - added} task(s) without fields")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "build":
        build(sys.argv[2])
    elif cmd == "apply":
        apply(sys.argv[2])
    elif cmd == "seed":
        seed(sys.argv[2])
    elif cmd == "toc":
        toc()
    else:
        sys.exit(__doc__)
