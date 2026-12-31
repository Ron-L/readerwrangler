#!/usr/bin/env python3
"""
todo_file.py — the one reader and writer of TODO.md's shape (#141, "Make the TODO page match TODO.md exactly…",
2026-12-22). The TODO page (tools/todo_editor.py) and the release step change TODO.md only through it.

THE RULE (the task's Decided item 10): read the file and write it back with nothing changed → TODO.md byte for byte the
same; and every task in the file is in what it reads (so the page can show every one). Tested by
test/test_todo_file.py, which also runs on the real TODO.md at every commit that changes it.

The shape it reads — anything else is refused with the line number, never guessed:

    (the preamble: the table of contents, "# TODO" and the file's opening instructions — everything before the
     first ## header)
    ## A section                 its opening lines, then its tasks
    ### A task (a card)          its own text, then its sub-tasks
    #### A sub-task              moves with its card, reordered only inside it

  * A task is a header whose own text (up to the next header) has a "_Why it matters:_" line — the one rule, as
    git-hooks/check-toc.js and tools/backlog_report.py's parse — with its ID line right under the header.
  * Refused: a ### or #### header that isn't a task; a header at level 5 or 6 (or a second level-1 one); a sub-task
    with no card above it in its section; a task before the first section; mixed line endings.
  * Its labels — a task's description, not its place (Decided item 6) — are one line right under the ID line:
        <!-- review #141 | group=Process | test=- | kind=Upkeep | size=L- | waits=#043 | reason=… -->
    A task's place is only where it sits: its section and its order.
  * Gaps (blank lines and "---" lines) after a block belong to the place, not the block: a moved card never drags a
    separator with it, and the end of a section keeps its own gap.

Changes (each refuses with a plain message, changing nothing, when it can't be made): move a card to a section before
another card · move a sub-task within its card · set a label (group, kind, size) · write or clear a note · tick or
untick Done (✅ on the header, until the release) · release: take out every ✅ task (a card with its sub-tasks) and
say which IDs left (the commit message's `done <id>` list — commit check 11).
"""
import datetime as dt
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import merge_branches  # noqa: E402  (rebuild_toc: the one table-of-contents builder the merge step uses too)

HEADER_RE = re.compile(r'^(#{1,6})\s+(.*?)\s*#*\s*$')                         # = git-hooks/check-toc.js
ID_RE = re.compile(r'^<!-- id (\d{8}-\d{4}[a-z]*)(?:\s*;\s*merged\s+([0-9a-z, \-]+))? -->\s*$')   # = check-toc.js
LABEL_RE = re.compile(r'^<!-- review #(\d+)((?: \| [a-z]+=[^|]*)*) -->\s*$')
NOTE_RE = re.compile(r"^_Ron's note \((\d{4}-\d{2}-\d{2})\):_ (.*)$")
FENCE_RE = re.compile(r'^\s*```')
WHY = '_Why it matters:_'
DONE = '✅'

# What the page may set (Decided items 6 and 7 — the check-in's item 7: group and size beside kind)
KINDS = {"Fix": "Fix — something wrong today", "Feature": "Feature — something new",
         "Upkeep": "Upkeep — behind the scenes, nobody sees it"}
SIZES = ["S-", "S", "S+", "M-", "M", "M+", "L-", "L", "L+"]
# Each size as days of work for one developer (the sprint log's "S ½ · M 1½ · L 4, ± a quarter") — one table, read by
# the TODO page's section sums and the backlog report's forecast by size (#156).
SIZE_DAYS = {"S-": .375, "S": .5, "S+": .625, "M-": 1.125, "M": 1.5, "M+": 1.875, "L-": 3, "L": 4, "L+": 5}
GROUPS = ["Recovery & data safety", "Security", "Truth & words", "Hosting & operations", "Cloud Sync rename & setup",
          "Newcomer road", "Launch materials", "Site pages", "Notices & reports", "Fetcher", "Cloud & phone",
          "Dialogs & buttons", "Organizing", "Clean-up", "Process"]
TESTS = {"a": "Loss", "b": "False or unsafe", "c": "Newcomer road", "d": "Polish", "-": "Process"}
LABEL_ORDER = ["group", "test", "kind", "size", "waits", "reason"]
SETTABLE = {"kind": set(KINDS), "size": set(SIZES), "group": set(GROUPS)}


class Unreadable(Exception):
    """The file isn't in the shape above: `line` (1-based) and a plain `reason`."""

    def __init__(self, line, reason):
        super().__init__(f"line {line}: {reason}")
        self.line, self.reason = line, reason


class Refused(Exception):
    """A change that can't be made — the message says why, in plain words; nothing was changed."""


def is_gap(line):
    return not line.strip() or line.strip() == '---'


class Node:
    """One block: the preamble (level 1 — the sections are its children), a section (2), a card (3) or a sub-task (4). `lead` = its own lines, from
    its header to the last line that isn't a gap; `lead_gap` = the gap between them and its first child; `gaps[i]` = the
    gap after child i (the last one is always empty — a block's trailing gap belongs to the place above it)."""

    def __init__(self, level, lead, line):
        self.level, self.lead, self.line = level, lead, line
        self.lead_gap, self.children, self.gaps = [], [], []

    # --- what it says --------------------------------------------------------------------------------------------
    @property
    def header(self):
        m = HEADER_RE.match(self.lead[0]) if self.lead and self.level > 1 else None
        return m.group(2) if m else ''

    @property
    def done(self):
        return self.header.lstrip().startswith(DONE)

    @property
    def title(self):
        return re.sub(r'^[✅\s]+', '', self.header).strip()

    def _id_match(self):
        first = next((ln for ln in self.lead[1:] if ln.strip()), '')
        return ID_RE.match(first.strip())

    @property
    def id(self):
        m = self._id_match()
        return m.group(1) if m else None

    @property
    def merged(self):
        m = self._id_match()
        return [x.strip() for x in ((m and m.group(2)) or '').split(',') if x.strip()]

    def _id_index(self):
        return next(i for i, ln in enumerate(self.lead) if i and ln.strip())

    def label_index(self):
        i = self._id_index() + 1
        return i if i < len(self.lead) and LABEL_RE.match(self.lead[i]) else None

    @property
    def number(self):
        i = self.label_index()
        return int(LABEL_RE.match(self.lead[i]).group(1)) if i is not None else None

    @property
    def labels(self):
        i = self.label_index()
        return dict(parse_label(self.lead[i])[1]) if i is not None else {}

    def note_index(self):
        return next((i for i, ln in enumerate(self.lead) if NOTE_RE.match(ln)), None)

    @property
    def note(self):
        i = self.note_index()
        return NOTE_RE.match(self.lead[i]).group(2) if i is not None else ''

    @property
    def body(self):
        """The task's own text under its header and its ID and label lines."""
        skip = {0, self._id_index()} | ({self.label_index()} if self.label_index() is not None else set())
        return [ln for i, ln in enumerate(self.lead) if i not in skip]

    def lines(self, out):
        out += self.lead
        if self.children:
            out += self.lead_gap
            for c, g in zip(self.children, self.gaps):
                c.lines(out)
                out += g
        return out


def task_days(node):
    """(days, unsized?) — a task's OWN work as days (a card's sub-tasks carry their own sizes, so nothing counts twice).
    No size: a card holding sub-tasks counts 0 (a grouping card adds no work of its own); any other task counts as M,
    and says so (unsized = True), so a missing size is visible, not hidden."""
    size = node.labels.get("size")
    if size in SIZE_DAYS:
        return SIZE_DAYS[size], False
    return (0, False) if node.children else (SIZE_DAYS["M"], True)


def parse_label(line):
    """'<!-- review #7 | group=X | kind=Fix -->' → (7, [('group', 'X'), ('kind', 'Fix')]), the order kept."""
    m = LABEL_RE.match(line)
    fields = []
    for part in m.group(2).split(' | ')[1:]:
        k, _, v = part.partition('=')
        fields.append((k, v))
    return int(m.group(1)), fields


def format_label(n, fields):
    parts = [f"{k}={v}" for k, v in fields if v not in (None, '')]
    return f"<!-- review #{int(n):03d}" + ''.join(' | ' + p for p in parts) + ' -->'   # three digits: #010 finds one


class Todo:
    """The whole file: `root` (the preamble, with the sections as its children), the line ending, and the ops."""

    def __init__(self, root, newline):
        self.root, self.newline = root, newline

    @property
    def sections(self):
        return self.root.children

    def text(self):
        out = list(self.root.lead) + list(self.root.lead_gap)
        for c, g in zip(self.root.children, self.root.gaps):
            c.lines(out)
            out += g
        return self.newline.join(out)

    def tasks(self):
        """Every task, cards and their sub-tasks, in file order."""
        return [t for s in self.sections for c in s.children for t in [c, *c.children]]

    def find(self, tid):
        for s in self.sections:
            for i, c in enumerate(s.children):
                if c.id == tid:
                    return c, s, i
                for j, k in enumerate(c.children):
                    if k.id == tid:
                        return k, c, j
        raise Refused(f"There's no task with the ID {tid} in TODO.md any more.")

    def section(self, name):
        hits = [s for s in self.sections if section_name(s) == name]
        if len(hits) != 1:
            raise Refused(f'TODO.md has {"no" if not hits else "more than one"} section called "{name}".')
        return hits[0]

    # --- the changes ---------------------------------------------------------------------------------------------
    def move_card(self, tid, to, before=None):
        """Move card `tid` into section `to`, before card `before` (None: at the end). Its sub-tasks go with it."""
        node, parent, i = self.find(tid)
        if node.level != 3:
            raise Refused("A sub-task moves only inside its card.")
        target = self.section(to)
        if before is not None:
            b, bparent, _ = self.find(before)
            if b.level != 3 or bparent is not target:
                raise Refused("A card goes between cards of a section, never inside another card.")
            if b is node:
                return
        _take(parent, i)
        j = len(target.children) if before is None else target.children.index(self.find(before)[0])
        _put(target, j, node)

    def move_sub(self, tid, before=None):
        """Move sub-task `tid` inside its own card, before sub-task `before` (None: at the end of the card)."""
        node, card, i = self.find(tid)
        if node.level != 4:
            raise Refused("Only a sub-task moves inside a card.")
        if before is not None:
            b, bcard, _ = self.find(before)
            if bcard is not card:
                raise Refused("A sub-task stays in its own card.")
            if b is node:
                return
        _take(card, i)
        _put(card, len(card.children) if before is None else card.children.index(self.find(before)[0]), node)

    def set_label(self, tid, key, value):
        node = self.find(tid)[0]
        value = (value or '').strip()
        if key not in SETTABLE:
            raise Refused(f'The page sets only {", ".join(sorted(SETTABLE))}.')
        if value and value not in SETTABLE[key]:
            raise Refused(f'"{value}" isn\'t one of the {key} choices.')
        i = node.label_index()
        if i is None:                                  # a task with no labels yet: it gets the next number
            n = 1 + max((t.number or 0 for t in self.tasks()), default=0)
            i = node._id_index() + 1
            node.lead.insert(i, format_label(n, []))
        n, fields = parse_label(node.lead[i])
        keys = [k for k, _ in fields]
        if key in keys:
            fields = [(k, value if k == key else v) for k, v in fields]
        elif value:
            at = next((p for p, k in enumerate(keys) if k in LABEL_ORDER and
                       LABEL_ORDER.index(k) > LABEL_ORDER.index(key)), len(fields))
            fields.insert(at, (key, value))
        node.lead[i] = format_label(n, fields)

    def set_note(self, tid, text, today=None):
        node = self.find(tid)[0]
        text = re.sub(r'\s+', ' ', text or '').strip()
        i = node.note_index()
        if i is not None:
            if not text:
                del node.lead[i]
                if i < len(node.lead) and not node.lead[i].strip() and not node.lead[i - 1].strip():
                    del node.lead[i]
                elif i == len(node.lead) and not node.lead[i - 1].strip():
                    del node.lead[i - 1]
            elif NOTE_RE.match(node.lead[i]).group(2) != text:
                node.lead[i] = f"_Ron's note ({today or dt.date.today().isoformat()}):_ {text}"
        elif text:
            at = (node.label_index() if node.label_index() is not None else node._id_index()) + 1
            node.lead[at:at] = ['', f"_Ron's note ({today or dt.date.today().isoformat()}):_ {text}"]

    def set_done(self, tid, done):
        node = self.find(tid)[0]
        if bool(done) == node.done:
            return
        if done:
            still = [k for k in node.children if not k.done]
            if still:
                raise Refused('Tick its sub-tasks first — still open: ' +
                              '; '.join(f'{num(k.number)} "{k.title}"' for k in still) + '.')
        m = re.match(r'^(#+\s+)(.*)$', node.lead[0])
        node.lead[0] = (m.group(1) + DONE + ' ' + m.group(2)) if done else \
            (m.group(1) + re.sub(r'^✅\s*', '', m.group(2)))

    def release(self):
        """Take out every ✅ task — a card with its sub-tasks, a ✅ sub-task from its open card. Returns every ID that
        left, in file order (the release commit says `done <id>` for each — check 11). Refused, changing nothing, while
        a ✅ card still holds an open sub-task."""
        open_in_done = [f'{num(k.number)} "{k.title}" (in "{c.title}")' for s in self.sections for c in s.children
                        if c.done for k in c.children if not k.done]
        if open_in_done:
            raise Refused('Nothing taken out — a card marked done still has open sub-tasks: ' + '; '.join(open_in_done)
                          + '. Tick them too, or untick the card.')
        gone = []
        for s in self.sections:
            for c in list(s.children):
                if c.done:
                    gone += [t.id for t in [c, *c.children]]
                    _take(s, s.children.index(c))
                    continue
                for k in list(c.children):
                    if k.done:
                        gone.append(k.id)
                        _take(c, c.children.index(k))
        return gone


def _take(parent, i):
    """Remove child i; the gap after it goes too — unless it was the last, whose gap is the place's own (the end of the
    section): then the gap before it goes, and the end gap stays."""
    n = len(parent.children)
    del parent.children[i]
    if i == n - 1:
        del parent.gaps[i]
        if i:
            parent.gaps[i - 1] = []
    else:
        del parent.gaps[i]


def _put(parent, j, node, sep=('',)):
    """Insert `node` as child j, one blank line between it and its neighbours."""
    n = len(parent.children)
    if n == 0:
        parent.lead_gap = parent.lead_gap or list(sep)
        parent.children, parent.gaps = [node], [[]]
    elif j >= n:
        parent.gaps[-1] = list(sep)
        parent.children.append(node)
        parent.gaps.append([])
    else:
        parent.children.insert(j, node)
        parent.gaps.insert(j, list(sep))


def num(n):
    return f'#{n:03d}' if n is not None else '(no number yet)'


def section_name(section):
    """A section's name without its emoji: '## 🗄️ After launch' → 'After launch'."""
    return re.sub(r'^[^\w]+', '', section.header).strip()


def newline_of(text):
    crlf = text.count('\r\n')
    if crlf and crlf != text.count('\n'):
        line = next(i for i, ln in enumerate(text.split('\n')) if not ln.endswith('\r')) + 1
        raise Unreadable(line, 'the file mixes two kinds of line endings — save it once in VS Code to make them one')
    return '\r\n' if crlf else '\n'


def parse(text):
    """TODO.md's text → a Todo. Raises Unreadable (with the line) for anything not in the shape at the top."""
    nl = newline_of(text)
    lines = text.split(nl)
    heads, fence = [], False
    for i, ln in enumerate(lines):
        if FENCE_RE.match(ln):
            fence = not fence
            continue
        m = not fence and HEADER_RE.match(ln)
        if m:
            heads.append((i, len(m.group(1))))
    todo_line = next((i for i, lv in heads if lv == 1 and HEADER_RE.match(lines[i]).group(2).startswith('TODO')), None)
    if todo_line is None:
        raise Unreadable(1, 'there is no "# TODO" header')
    heads = [(i, lv) for i, lv in heads if i > todo_line]
    first = next((k for k, (i, lv) in enumerate(heads) if lv == 2), len(heads))
    for i, lv in heads[:first]:
        raise Unreadable(i + 1, f'a header before the first section ("## …"): {lines[i].strip()}')
    start = heads[0][0] if heads else len(lines)
    lead, gap = _split(lines[:start])
    root = Node(1, lead, line=1)                  # the preamble: level 1, so a section (##) is its child
    root.lead_gap = gap
    stack, pending = [root], None
    for k, (i, lv) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        if lv == 1 or lv > 4:
            raise Unreadable(i + 1, f'a header at level {lv} — a section is ##, a task ###, a sub-task ####: '
                                    f'{lines[i].strip()}')
        lead, gap = _split(lines[i:end])
        node = Node(lv, lead, line=i + 1)
        if lv >= 3:
            if not any(WHY in ln for ln in lead):
                raise Unreadable(i + 1, f'"{lines[i].strip()}" isn\'t a task (no "{WHY}" line under it) — '
                                        'a ### or #### header must be a task')
            if node.id is None:
                raise Unreadable(i + 1, f'the task "{node.title}" has no ID line right under its header')
        _place_gap(stack, pending, lv)
        while stack[-1].level >= lv:
            stack.pop()
        parent = stack[-1]
        if parent.level != lv - 1:
            what = {3: 'a task outside a section', 4: 'a sub-task with no card (a ### task) above it'}[lv]
            raise Unreadable(i + 1, f'{what}: {lines[i].strip()}')
        parent.children.append(node)
        parent.gaps.append([])
        stack.append(node)
        pending = (node, gap)
    _place_gap(stack, pending, 2)
    return Todo(root, nl)


def _split(chunk):
    """A block's lines → (its own lines, its trailing gap: the blank and "---" lines after its last real line)."""
    j = len(chunk)
    while j > 0 and is_gap(chunk[j - 1]):
        j -= 1
    return chunk[:j], chunk[j:]


def _place_gap(stack, pending, level):
    """The previous block's trailing gap, now that the next header (at `level`) is known: between the block and its
    first child when the next header is inside it; else after the block at that level — the place's own gap."""
    if pending is None:
        return
    node, gap = pending
    if level > node.level:
        node.lead_gap = gap
    else:
        holder = next(s for s in stack if s.level == level - 1)
        holder.gaps[-1] = gap


def version(data):
    """The file's version: a fingerprint of its whole content (never its time — Windows times miss quick saves)."""
    return hashlib.sha256(data).hexdigest()[:16]


def with_toc(text):
    """The text with its table of contents rebuilt — merge_branches' builder, the one the merge step uses."""
    new = merge_branches.rebuild_toc(text)
    return text if new is None else new


# --- Links between tasks (Ron, 2026-12-30: "any links between tasks should be bidirectional so dependencies are not
# missed even after re-ordering of tasks") — a task names another by its #number or by its quoted title. A sub-task
# naming its own card (or a card its sub-task) moves with it, so it isn't a link; a Backlog entry is placed at grooming,
# where its links are written both ways, so links FROM the Backlog aren't checked.
NOT_LINKS = {   # a quoted name that reads like a task's title but is something on screen — (from id, to id): why
    ("20260928-0000a", "20261129-1045"): 'Relay Setup\'s "Enter Credentials Manually" section, not the task',
    ("20261014-1714", "20261014-1030d"): 'the menu item "✨ Auto-Organize…", not the task',
}
_QUOTE_RE = re.compile(r'["“]([^"”]{8,200})["”]')
_NUM_RE = re.compile(r'(?<![\w&])#(\d{3})\b')


def _norm(s):
    s = re.sub(r'\s+', ' ', s)     # a quote that wraps onto the next line: the break is a space, not glue
    return re.sub(r'[^a-z0-9 ]', '', s.lower().replace('’', "'")).strip()


def _title_key(title):
    """A title's name part — before its first ':', '—' or '(' — the words a quote of it starts with."""
    return _norm(re.split(r'[:—(]', title)[0])


def task_links(todo):
    """[(from node, to node, how, from's section)] — every link one task makes to another in its own lines (not its
    sub-tasks'), each pair once; `how` is the #number or the quote that makes it. A sub-task and its card don't link
    each other."""
    tasks, card, section_of = [], {}, {}

    def walk(n, sec, top):
        if n.level == 2:
            sec = n
        if n.level >= 3:
            tasks.append(n)
            top = n if n.level == 3 else top
            card[id(n)], section_of[id(n)] = id(top), sec
        for c in n.children:
            walk(c, sec, top)
    walk(todo.root, None, None)
    by_num = {t.number: t for t in tasks if t.number is not None}
    keys = [(k, t) for t in tasks for k in [_title_key(t.title)] if len(k) >= 12]
    out, seen = [], set()
    for a in tasks:
        body = '\n'.join(a.lead[1:])
        found = [(by_num[int(m.group(1))], m.group(0)) for m in _NUM_RE.finditer(body) if int(m.group(1)) in by_num]
        for m in _QUOTE_RE.finditer(body):
            q = _norm(m.group(1))
            if len(q) >= 12:
                found += [(t, f'"{m.group(1)[:60]}"') for k, t in keys
                          if q.startswith(k[:max(12, min(len(k), 30))]) or (len(q) >= 15 and k.startswith(q[:30]))]
        for b, how in found:
            if b is a or card[id(a)] == card[id(b)] or (id(a), id(b)) in seen:
                continue
            seen.add((id(a), id(b)))
            out.append((a, b, how, section_of[id(a)]))
    return out


def one_way_links(todo):
    """[(from node, to node, how)] — the links with no link back, in file order. Links from the Backlog and NOT_LINKS'
    pairs aren't counted (above)."""
    links = task_links(todo)
    back = {(id(a), id(b)) for a, b, _, _ in links}
    return [(a, b, how) for a, b, how, sec in links
            if (id(b), id(a)) not in back and not (sec is not None and section_name(sec) == 'Backlog')
            and (a.id, b.id) not in NOT_LINKS]
