# The TODO editor — #141 "Make the TODO page match TODO.md exactly…"

_Phase 1 of sprint 15 (2026-12-22): a read-only planning agent read the review tool and TODO.md's real structure and
wrote the build list below; Claude spot-checked its counts; Ron answered its questions the same evening. **The
decisions come first; the plan as written follows, unchanged** — where they differ, the decisions win. The task's own
Decided list (11 points) is in TODO.md._

## Decided at the check-in (Ron, 2026-12-22)

1. **Done:** ticking puts ✅ on the task (struck through on the page, can be unticked) until the release; **one command
   the release step runs** removes every ✅ task with its sub-tasks and writes the `done <id>` list into the release
   commit (commit check 11) — no hand work.
2. **Sub-tasks you placed in another bucket than their card** (#133, #050, #051, #064, #066) become cards of their own
   where you placed them, each with a line "Was part of '…'".
3. **Grouping headings:** "The left pane, one release", "Tag lists and long lists, one release" and "Search
   improvements" become cards holding their tasks (their text kept); "Small fixes", "Everyday organizing", "Moving and
   selecting" and the four After-launch headings dissolve (the page's filters sort); "Fetcher work, in build order"
   stays a card for its three Before-launch tasks and the build-order text, and each of its other tasks gets a line
   "Fetcher build order: step N — see 'Fetcher work, in build order'".
4. **Order after the move:** cards in the page's order; tasks inside a card in their written order; the After-launch
   section's tasks the page never showed at the end of After launch, in file order; Watching and Someday as they are.
5. **Opening texts:** the launch gate's text becomes Before launch's opening, word for word, the target in its first
   line; "Up next"'s paragraph is rewritten for the new sections; "High priority" and "Polish" go.
6. **Every section is on the page** — Watching and Someday too — each a bucket with its own filter button; the page
   remembers which you've hidden. The tasks the page never showed get numbers (#157 on — #156 is the backlog report's
   task, split off below); their group, kind and size stay empty ("not labelled yet") until a grooming fills them.
7. **The page sets group and size** too, beside kind; what a task waits on, its reason and its text stay for VS Code.
8. **Undo** for the page's own last changes — refused, with a message, if the file has changed since.
9. **Commit… :** a button "Commit…" opens a box with the message already written, in plain words, from the page's own
   actions (moved X to Y after Z · Done: X · a note on X), with a line if TODO.md also holds changes made outside the
   page; Ron can edit it; **Commit** commits TODO.md and pushes it to dev (the backup push), **Cancel** does nothing.
   Starts from a Start-menu shortcut "ReaderWrangler TODO" (or a double-click on the script).
10. **Split:** the backlog report's part (the Decided list's item 11 — section names, the two forecasts, the net
    change, the velocity chart) becomes its own task (#156), after this one.

## As built (phase 2, 2026-12-22, branch feature/todo-editor)

- `tools/todo_file.py` — the reader and writer (step 1); the table of contents from `merge_branches.rebuild_toc`, the
  builder the merge step already uses (no third copy). `tools/todo_editor.py` + `tools/todo_editor_page.tmpl` — the
  server and the page (steps 3–6), `--release` the release command (item 1). The one-time move ran as its own commit
  (82a85cf); its script was deleted after. The claude.ai page's tool (`todo_review.py`, its template and test) is gone.
- Where it differs from the plan below: the converted grouping headings are tasks #202–#205 (new IDs `20261222-1930a…d`,
  a drafted "why it matters" line each — the plan's risk 8); ticking a card Done is refused while a sub-task is open
  (as the old "apply" refused it), so the release command never removes an open task; the backlog report got only the
  new section names (so it counts the launch right after the move) — the forecasts stay #156.
- **#156 (sprint 16):** the pace line reads the backlog report's measured pace (`tools/backlog-pace.json` in the main
  folder's `tools/`, written by each report run; "Run the backlog report to see the pace." without it) and counts the
  launch as the report does — open tasks in the current sprint + Before launch, "if it fits" beside it. Each task's
  days come from `todo_file.SIZE_DAYS` / `task_days` (the page's own size table is gone).
- Tests: `test/test_todo_file.py` (TODOFILE, also on the real TODO.md at every commit that changes it),
  `test/test_todo_editor.py` (TODOEDIT), `test/ui/test_todo_editor_page.py` (TODOPAGE, hidden Chrome),
  `test/test_shortcuts.py` SHORTCUT-004.

---

# Plan — #141 "Make the TODO page match TODO.md exactly: same sections, same order, dragging moves the task"

Phase 1 (read-only), 2026-12-22. Nothing in the repository was changed. Every count below was taken from TODO.md as it
is on `main` today (f3b633c), by reading it in memory.

---

## 0. What the file looks like today (verified)

- 577,945 bytes, LF only, no BOM, ends with a newline, no tabs, no trailing spaces, no code fences.
- **191 tasks** (a header whose own text has `_Why it matters:_`, the same rule as `check-toc.js` and
  `backlog_report.parse`), 191 `<!-- id … -->` lines, **146 `<!-- review #n … -->` lines**: every review line sits
  directly under its ID line; numbers #002–#155, no repeats; ranks 1–146, no repeats.
- Where the tasks are:

| Section today | Level | Tasks | Labels |
|---|---|---|---|
| `## 🔝 Up next` → `### 🚦 The launch gate` | #### / ##### | 59 / 32 | all labelled |
| `## 🔝 Up next` → `### High priority` | #### / ##### | 8 / 9 | all labelled |
| `## 🔝 Up next` → `### Polish` | #### / ##### | 17 / 21 | all labelled |
| `## 🗄️ After launch` → `### Speed`, `Relay and sync`, `Features`, `Technical clean-up` | #### | 2 + 6 + 12 + 6 = 26 | **none** |
| `## 👀 Watching` | ### | 13 | **none** |
| `## 🧊 Someday` | ### | 6 | **none** |
| `## 📥 Backlog` | ### | 0 | — |

- The labels inside Up next: **Sprint 5 · Must 55 · Should 23 · After 63** (Close 0). So 63 tasks labelled "After launch"
  still sit in the launch list (the task text says 58), and 45 tasks are not on the page (the task text says about 78).
- **Seven headings inside Up next group tasks but aren't tasks** (no ID): "Fetcher work, in build order" (28 lines of
  build-order text; its tasks: 3 Must, 2 Should, 7 After), "Search improvements" (2 After), "The left pane, one
  release" (3 After), "Everyday organizing" (1 After, 1 Should), "Moving and selecting" (3 After), "Tag lists and long
  lists, one release" (4 After), "Small fixes" (12 After, 2 Must).
- **Five sub-tasks are labelled for a different section than their card:** #133 "Decide whether the dev site moves
  too" (Should; card #026 Must) · #050 "Relay Setup: smoother sections…" and #051 "Relay Setup: disconnect, or reset
  credentials" (Should; card #047 Must) · #064 "Site pages use the shared named colors…" (Should; card #063 Must) ·
  #066 "A glossary page on the site…" (After; card #065 Must).
- **The file order and the page order disagree**, even in the sprint: the Current sprint tasks sit in the file in page
  order 5, 4, 3, 1, 2 (#018, #019, #043, #141, #150) — the page order is the one that matches the 2026-12-22 decision
  (commit ed250a2). In four cards the sub-tasks' page order differs from their file order (#137, #136 "Restore, made
  whole", #026, #047).
- Four stray `---` lines sit between tasks (before "Pay the readerwrangler.com domain…" and before "If a volunteer
  ever tries…"), besides the ones before `## After launch` and `## Watching`.
- `todo_review.toc()` regenerates today's table of contents **byte for byte** (checked in memory) — so its link rules
  match the VS Code extension's for every header there is today.

---

## 1. The Decided list, and where the build list covers each item

| # | Decided (Ron + Claude, 2026-12-10 and 2026-12-22) | Covered by |
|---|---|---|
| 1 | **A real editor on this PC.** A small Python script (double-click to start, through pytools `keepopen`; only what comes with Python) serves the page on localhost. The page reads and writes TODO.md itself; every change is saved to the file at once. No phone support. | Steps 3, 4, 5 (127.0.0.1 only = no phone) |
| 2 | **The file is watched.** Every couple of seconds the page checks whether TODO.md changed on disk and reloads its view. A change that would land on a newer file is refused with a message, never written over it. | Step 4 (the watch), step 5 (the refusal) |
| 3 | **The claude.ai page is retired:** no saved state there, no "apply" step. (Its last copy stays readable.) | Step 0 (its saved state emptied first), step 7 |
| 4 | **One section list, the same in both:** Current sprint · Before launch · Before launch, if it fits · After launch · Watching · Someday · Backlog. "The launch gate", "High priority" and "Polish" go. "Close" isn't a place — it's the Done box; a finished task leaves the file as today. | Step 2 (the sections), step 5 (the Done box — Question 1) |
| 5 | **Every task at one heading level**, settled in the one-time move. | Step 2 (tasks `###`, sub-tasks `####`) |
| 6 | **A task's place lives only in the structure; its description stays as labels** — group, kind, size, waits, reason. The bucket and rank labels go. (The page's groups are a filter.) | Step 2 (bucket= and rank= removed), step 4 (group filter) |
| 7 | **Everything in TODO.md is on the page:** every task, and each section's opening lines — except the table of contents and the file's opening instructions. The page adds collapsing, Done boxes, notes. | Step 1 (the model holds every line), step 4 (shown), the "every task" test |
| 8 | **Sub-tasks move with their card**, reordered only within it. | Step 1 (a card's block includes its sub-tasks), step 5 (move ops) — Question 2 for the five that disagree |
| 9 | **A one-time move** puts each task where its bucket label says, which settles the two "After launch" places. | Step 2 |
| 10 | **Two tests:** a round trip (open and save with nothing changed → TODO.md byte for byte the same), and every task in TODO.md shown on the page. The rule is also stated at the top of the tool. | Step 1 (round trip + every task in the model), step 4 (every task on the screen), step 3 (the rule in the docstring) |
| 11 | **The backlog report** counts the launch by section ("Current sprint", "Before launch", "Before launch, if it fits"); kept: (1) two forecasts side by side, by count and by size; (2) the net change since last Monday; (3) drop the old "Before launch" from the report's list; (4) a velocity chart from `.private/SPRINT-LOG.md` once it has a few rows, and the forecast by size uses its velocity. | Step 8 (recommended as its own task — Question 10) |

---

## 2. The build list

Each step starts with its failing test. "Ron sees" marks the steps that change what he sees. Steps 1, 3 and 8 can merge
on their own; step 2 (the move) is one commit at a quiet moment; 4 → 5 → 6 build on each other; 7 comes last.

**Step 0 — Empty the old page's saved state (no code).**
Read the claude.ai page's database (`review/state`) and compare it with TODO.md. If it holds anything not yet applied
(moves, kinds, notes, ticks), Ron says whether to apply it with today's `apply` *before* the move; otherwise note "empty"
in the sprint's decisions log. (Unverified today: I didn't read it.)

**Step 1 — One reader of TODO.md that keeps every byte (`tools/todo_file.py`, not seen by Ron).**
- Failing tests first (new `test/test_todo_file.py`, tier 1): (a) `serialize(parse(text)) == text` on fixtures for the
  new shape — sections with opening lines, cards, sub-tasks, a `---` gap, a task without labels, no final newline, CRLF;
  (b) the model's task IDs equal `backlog_report.parse`'s IDs for the same text (two independent readers); (c) a file
  it can't place (a task at the wrong level, a task outside a section) is refused with the line number — never guessed.
- Build: the file = preamble (everything up to and including the first `##` — table of contents and the opening
  instructions) + sections (`##` header, opening lines) + cards (`###`, its lines, its sub-tasks `####`) + the gaps
  between blocks, each holding its exact original lines. A block ends at its last line that isn't blank or `---`; the
  gap after it belongs to the place, not the block (so a moved card doesn't drag a separator with it).
- "What is a task" stays the one rule: a header with `_Why it matters:_` in its own text (as check-toc and the backlog
  report).

**Step 2 — The one-time move (`tools/todo_move_once.py`, run once, then deleted in the same branch). Ron sees: TODO.md's
new shape, as an uncommitted change in VS Code before it is committed.**
- Failing tests first: on a fixture copy of today's shape, the move produces the new shape; and the checks below as
  functions, run on the real file by the script itself before it writes anything.
- What it does (the open choices are Questions 2–6):
  1. Seven `##` sections in the decided order. Existing emoji kept on the four that stay (🗄️ After launch, 👀 Watching,
     🧊 Someday, 📥 Backlog); the three new ones plain.
  2. Each card to the section its label names; cards in page order; sub-tasks with their card.
  3. Tasks at `###`, sub-tasks at `####` (+/- one `#` on 191 headers; links into TODO.md don't change — a link is
     made from the words, not the level).
  4. The `bucket=` and `rank=` parts taken out of the 146 label lines; every other label left exactly as it was.
  5. The group headings handled as Ron decides (Question 3); the stray `---` lines between tasks dropped.
  6. The section opening lines (Question 5); the file's opening instructions updated where they name "the launch gate,
     then High priority, then Polish".
  7. The table of contents regenerated.
- **How it's checked (the script refuses to write if any fails):**
  1. The set of task IDs (merged lists included) before = after; 191 before, 191 (+ any new card IDs Ron's answer to
     Question 3 creates) after.
  2. Each task's own text identical before and after, line for line, except its header's `#` count and its label line.
  3. Every line of the old file is in the new one, except a printed list of exactly what was removed (old section
     headers, group headings, `bucket=`/`rank=` parts, `---` separators, the old table of contents).
  4. `check-toc.js` passes on the result; `check-removed-tasks.removal_problems(old, new, "")` returns nothing.
  5. Counts per section match the labels: Current sprint 5 · Before launch 55 · if it fits 23 · After launch 63 + 26 ·
     Watching 13 · Someday 6 (adjusted by Questions 2 and 3, the script prints the adjusted figures).
  6. The step-1 round trip passes on the new file, and step 1's reader finds all its tasks.
- Before running: `git diff main...<branch> -- TODO.md` for every open branch (sprint-15, design/backup-markers, the
  #019/#018 branches). Their TODO edits are redone by hand after the move rather than merged across it (git can't follow
  a moved block).

**Step 3 — The server, read-only (`tools/todo_editor.py`). Ron sees: nothing yet.**
- Failing tests first (`test/test_todo_editor.py`, tier 1, on a fixture copy in a temp folder, free port): it listens on
  127.0.0.1 only; a second start on the same port finds the first and opens the page instead of starting a second
  server, and says so if another program holds the port; a request naming a different host is refused; the version it
  reports changes when the file changes on disk; the docstring states the round-trip rule (item 10).
- Build: standard library only; `ThreadingHTTPServer` with `allow_reuse_address = False`; `keepopen.run(main)` through the
  same guarded import as `backlog_report.py`; opens the page in the browser (a stand-in in the tests — never a real
  browser); edits the **main folder's** TODO.md even when started from a working copy (`copies.main_folder`, as
  `shortcuts.py` does); `RW_TODO_FILE` for the tests. GET `/` → the page; GET `/api/todo` → every section, card,
  sub-task and opening line, plus the file's version and the folder's current branch.

**Step 4 — The page, read-only (`tools/todo_editor_page.tmpl`, adapted from today's template). Ron sees: the new page,
every section and every task, watching the file.**
- Failing test first: a screen test (tier 2, hidden Chrome through Playwright, as `test/ui/` does): load the page on a
  fixture file → the cards and sub-tasks on screen are exactly the file's task IDs, in file order, in the right
  sections; each section's opening lines are there; change the file on disk → the page shows the change within ~3 s.
- Build: keeps today's look (section colours, collapse, Collapse all/Expand all, filters by group/test/kind, three-digit
  numbers); the section is the bucket; the "today: …" and "in TODO.md: …" chips go (the place is the place); opening
  lines and task text shown through a small renderer that escapes everything first and then knows only bold, italic,
  code, links and lists — never raw HTML from the file; fonts from the system (no outside requests); the pace line
  counts by section; the "How to answer" text rewritten (no "apply"). Polls every 2 s; on a new version re-renders,
  keeping scroll position, what's folded and the filters. A file it can't read → a plain message naming the line, the
  page read-only until the file is fixed.

**Step 5 — Changes write the file. Ron sees: dragging, the section menu, Kind (and group/size — Question 7), notes and
Done write TODO.md at once; a change on a newer file is refused with a message.**
- Failing tests first (tier 1 on the server's change function; one tier-2 drag test):
  1. each change (move a card to a section before another card; move a sub-task within its card; kind; note; Done)
     changes exactly the lines it should — the moved block and the table of contents, nothing else — and the result
     passes check-toc, the round trip and `removal_problems`;
  2. a change sent with an old version is refused, the file byte for byte unchanged, and the message says what happened;
  3. two "tabs": the second one's change, made on the version before the first one's, is refused;
  4. a sub-task can't be moved out of its card; a card can't be dropped inside another card;
  5. a request without the page's key, or from another site, is refused.
- Build: one change per request, naming tasks by ID (never by line number). Under one lock: read the file, compare its
  version with the one the page had, refuse on a mismatch; else apply to the model, regenerate the table of contents,
  write to a temporary file beside it and swap it in (retrying a moment if Windows reports it busy), return the new
  version. Notes save after a pause in typing or on leaving the box; a refused note keeps its text in the box.

**Step 6 — Undo (if Ron says yes to Question 8). Ron sees: an Undo button.**
- Failing test first: undo after a move puts back the exact previous bytes; undo after an outside change is refused.
- Build: the server keeps the bytes from before each of the page's own last ~20 changes, each tied to the version it
  produced; undo only while the file is still at that version.

**Step 7 — Retire the claude.ai page and "apply". Ron sees: the docs say the new way.**
- Failing test first: the test file for the old tool goes; `test_todo_editor.py` carries over what still holds (every
  section has its colour, from the section it sits in — today's TODOREVIEW-005).
- Remove `tools/todo_review.py` (build / apply / seed; `toc` moves into step 1's module) and `tools/todo_review_page.tmpl`.
  HOW-WE-WORK's "Where things live" row and grooming steps 2 and 4 ("the review page", "bucket"); the TODO's own task
  text; nothing published to claude.ai (its last copy stays as it is). A Start-menu shortcut "ReaderWrangler TODO"
  through `tools/shortcuts.py` (Question 9). `.private/AUTONOMY.md` says "the review page's first bucket" — Ron's file,
  flagged for him, not edited.

**Step 8 — The backlog report by section, with item 11's parts (recommended as its own task). Ron sees: the report's
launch figures change; new forecasts and chart.**
- Failing tests first (pure functions, no git history — the existing BKLG tests are the slow ones):
  1. `section_of` maps the new names — "Before launch, if it fits" must be tested before "Before launch" — and still
     maps the old ones ("Up next", "Before public launch") for history. This is not quite "a rename only":
     today "Current sprint" and "Before launch, if it fits" would come out as "unknown".
  2. The launch = Current sprint + Before launch + if it fits (+ old Up next, for the days before the move).
  3. The forecast by count and by size, side by side (sizes as days: S ½ · M 1½ · L 4, with + and −, as the page's
     table; tasks with no size counted at M and said so).
  4. The net change since last Monday: open launch tasks now vs at the last version on or before Monday 00:00, and how
     many arrived in the launch sections that week.
  5. The section table lists the seven sections only.
  6. The sprint log's table read into rows; the velocity chart appears once ≥ 3 rows have "Done"; the forecast by size
     then uses its velocity (days of work per day Ron was available) instead of the guessed ~6 days a week.
- A shaded period on the charts for the move day: 63 tasks leave the launch scope at once, which is the list being
  sorted, not work done — without it the launch line shows a cliff.

**Optional — the same change function from the command line** (`py tools/todo_editor.py move <id> --to "After launch"
--before <id>`), so Claude's own moves go through the one implementation instead of hand edits. Small; only if wanted.

---

## 3. Technical choices (one line of why each)

1. **The file's version = a fingerprint of its whole content**, not its modified time — times on Windows can miss two
   quick saves or change with nothing changed; reading 580 KB every 2 s costs about a millisecond.
2. **Every change carries the version the page last saw; the server refuses on a mismatch** — the same rule as VS Code
   and as Claude's own Edit tool (read before write), so all three writers guard each other.
3. **The server keeps no copy of the file between requests** — it re-reads TODO.md for every request, so there is nothing
   to drift.
4. **127.0.0.1 only, a fixed port (e.g. 8141), `allow_reuse_address` off** — no phone, no home-network devices; a fixed
   port keeps what the browser remembers (folded cards) between starts; a second start can't silently share the port.
5. **Refuse requests that name another host, that lack the page's per-start key, or that aren't JSON** — a web page open
   in another tab could otherwise send changes to a local server (the server writes a file in the repository).
6. **A separate script, not a route in `serve.py`** — `serve.py` listens on the whole home network on purpose; an editor
   that writes files must not.
7. **Edits by task ID, never by line number** — line numbers move with every outside edit.
8. **Write to a temporary file, then swap it in** — a crash mid-write can't leave half a TODO.md.
9. **The table of contents regenerated on every write** with today's function — byte-identical today (checked), so the
   commit check passes without a VS Code save.
10. **Two tabs:** nothing special — each carries its own version; the stale one is refused, shows the message, reloads.
11. **Claude's edits:** Claude keeps editing TODO.md as now; the page notices within ~2 s. A change Ron makes in the
    second before Claude's lands is refused, never lost silently. The editor works on the main folder's TODO.md, never a
    working copy's (agents' copies stay theirs).
12. **The page shows which branch the folder is on** — a move made while the folder is on a sprint branch lands there.
13. **Never write a file it couldn't read** — a broken structure makes the page read-only, with the line to fix.
14. **Collapse state remembered per task ID** in the browser (not by number: new tasks may not have one yet).
15. **Keep the label line's name `<!-- review #n | … -->`** — renaming it would touch 146 lines for nothing.
16. **The round-trip and every-task tests name TODO.md in their `covers:` line** — so every commit that changes TODO.md
    runs them (seconds), and a hand edit that breaks the structure is caught at the commit, without new enforcement code.

---

## 4. Questions for Ron

1. **What ticking "Done" does.** Today a ticked card stays until "apply", which then deletes it from TODO.md. With no
   apply step there are two ways: the tick puts ✅ on the task's heading at once, and it stays (struck through on the
   page) until the next release clears every ✅ task, as TODO.md's own rule says; or the tick deletes the task from
   TODO.md at once.
   Recommend: the ✅ that stays until the release — you can untick a slip, it follows the file's rule and the release
   checklist, and the backlog report counts it done the moment the ✅ appears.

2. **Five tasks inside a card that you placed in a different section from their card.** A task inside a card moves with
   the card, so each must either go where its card goes or come out as a card of its own: "Decide whether the dev site
   moves too" (you: if it fits; its card "Move the site to Cloudflare…": before launch); "Relay Setup: smoother
   sections…" and "Relay Setup: disconnect, or reset credentials" (if it fits; card "Cloud Sync: rename Relay…": before
   launch); "Site pages use the shared named colors…" (if it fits; card "Dark theme…": before launch); "A glossary page
   on the site…" (after launch; card "User Guide: rewrite it…": before launch).
   Recommend: each comes out as its own card in the section you chose, with one line "Was part of '…'" — your
   placement is the latest word.

3. **Headings that gather tasks but aren't tasks themselves.** In the launch list: "Fetcher work, in build order",
   "Search improvements", "The left pane, one release", "Everyday organizing", "Moving and selecting", "Tag lists and long
   lists, one release", "Small fixes". In After launch: "Speed", "Relay and sync", "Features", "Technical clean-up". With
   one level for every task, each heading either becomes a card with its tasks inside, or goes and its tasks become
   cards of their own.
   Recommend: (a) "The left pane, one release", "Tag lists and long lists, one release" and "Search improvements" — each
   decided as one build, all their tasks in After launch — become cards with their tasks inside, their text kept;
   (b) "Small fixes", "Everyday organizing", "Moving and selecting" and the four After-launch headings go — collections,
   not builds; the page's filters do their sorting; (c) "Fetcher work, in build order" spreads over three sections
   (3 before launch, 2 if it fits, 7 after), so a single card can't hold it: it becomes a card in Before launch holding
   its 3 before-launch tasks and the build-order text, and each of the other 9 becomes a card in its own section with a
   line "Fetcher build order: step N — see 'Fetcher work, in build order'".

4. **The order inside each section after the move.** The file and the page disagree today (even the sprint: the file
   has #018, #019, #043, #141, #150; your page order is #141, #150, #043, #019, #018).
   Recommend: cards in your page order; tasks inside a card in the file's order (a card's text often numbers its steps
   — four cards would change otherwise, e.g. "Restore, made whole" would list "Restore from Cloud Sync" first); the 26
   tasks already in After launch, which the page never showed, at the end of After launch in their file order; Watching
   and Someday as they are.

5. **The opening texts.** The launch gate's heading carries the target (January 2027) and four paragraphs — "Why a
   gate", "Ready to launch means all four", "Law 23 applies inside these tasks", "Ron's hands are the scarce resource".
   "Up next" has a paragraph saying the order is "the launch gate, then High priority, then Polish".
   Recommend: the launch gate's text becomes Before launch's opening, word for word, with the target in its first line;
   "Up next"'s paragraph is rewritten for the new sections; "High priority" and "Polish" have no text and simply go;
   I draft one line each for Current sprint and "if it fits" — all of it for your red pen in the uncommitted change.

6. **The 45 tasks the page has never shown** (After launch 26, Watching 13, Someday 6) have no number and no labels.
   Recommend: each gets the next number in the move (#156 on); their group, kind and size stay empty, shown as "not
   labelled yet", until a grooming fills them — I don't guess them.

7. **What the page can change on a task.** Today: its place, its section, its kind, a note, Done. Monday's grooming also
   sets each new task's group, and the forecast by size needs its size.
   Recommend: menus for group and size beside Kind; what it waits on, the reason and the task's text stay for VS Code
   or me.

8. **Undo.** Every change goes into TODO.md at once, so a slip of the mouse is in the file at once.
   Recommend: an Undo button for the page's own last changes — it puts back exactly what the page changed, and is
   refused (with the message) if the file has changed since; beyond that, VS Code's view of uncommitted changes.

9. **Committing, and starting it.** Recommend: the page saves to the file only and shows "TODO.md has changes not yet
   committed"; I commit when you say, as with any TODO change today. It starts from a Start-menu shortcut
   "ReaderWrangler TODO" (like "ReaderWrangler (local)") or by double-clicking the script, and opens in your browser.

10. **The size.** The task is labelled M (a day or two); the honest size is L (several days — see section 6). By the
    sprint rule, a task past twice its guess gets a check-in, so it's better decided now.
    Recommend: split the backlog report's part (item 11) into its own task, after this one in the sprint or the next;
    the editor and the move stay #141.

---

## 5. Risks, and what the Decided list doesn't cover

1. **Open branches with TODO.md edits** can't be merged across the move (moved blocks). Mitigation: the move runs when
   no branch holds TODO edits that aren't on main, or those edits are redone by hand right after (step 2's pre-check).
   Autonomous agents file tasks into TODO.md in their copies — the sprint shouldn't start building on branches until
   the move is on main.
2. **A tiny window remains** between the server's version check and its swap: an outside save landing in that
   millisecond would be overwritten. Windows has no compare-and-swap for files; re-checking just before the swap shrinks
   it. Accepted, said here.
3. **Windows may briefly refuse the swap** if another program holds TODO.md open (virus scanner, indexer). Retry a few
   times, then refuse with a message. Unverified whether VS Code ever holds it.
4. **The table of contents' links** match the VS Code extension's today; a future header with unusual characters might
   get a different link. Harmless (the commit check compares only the words), but a VS Code save would then rewrite
   that line.
5. **The "test" label** (Loss / False or unsafe / Newcomer road / Polish / Process) isn't named in item 6's list. I
   assume it stays, as a description — it's a filter on the page.
6. **The 🚧 rule** ("sits at the top of its section") isn't covered — the two 🚧 tasks are mid-list today; the editor
   neither enforces nor breaks it.
7. **Full task text on the page** — item 7 says every task is on the page; today's page shows extracted "How" and "Why"
   summaries. I'd keep those and add a "Full text" fold showing the whole task (safely rendered).
8. **Converted group headings become tasks** (Question 3a/3c): each needs an ID and a "why it matters" line, so the
   backlog report counts 4 new tasks; they arrive on the move's date. Small, and true.
9. **The backlog report's history:** the launch line drops by 63 the day of the move; without the shaded period it
   reads as a cliff (step 8).
10. **The sprint log is private** — the report reads `.private/SPRINT-LOG.md` locally; the report page is already
    ignored by git, so nothing private is published. Only the velocity figures are read.
11. **The claude.ai page's saved state** may hold changes not yet applied — step 0, before anything else. Unverified.

---

## 6. Size

For a human developer: the reader and its round trip ½ day; the move with its checks and the text decisions 1 day;
the server ½ day; the page 1–1½ days; writing changes with the refusal ½–1 day; the screen tests ½ day; retiring and
docs ¼ day; the backlog report's forecasts and chart about 1 day. **About 5½–6 days: L.**
**Split:** #141 = steps 0–7 (the editor and the move, about 5 days, L−); the backlog report's part (step 8, about 1 day,
M) as its own task — it needs only the new section names, so it can follow at any time.

---

## Noticed, not in scope

1. HOW-WE-WORK's "The tools we don't use" still lists "velocity charts" — decided otherwise on 2026-12-22 (rule 3,
   item 11.4).
2. HOW-WE-WORK's "Fixed-length sprints — a release ends when it's ready" sits awkwardly with rule 3's "about a week's
   work".
3. The task's own "How it works now" counts are stale (58 → 63 placed After launch; 131 → 146 on the page; ~78 → 45
   missing).
4. The two 🚧 tasks (#018, #019) aren't at the top of their section, against TODO.md's own rule.
5. Today's page hard-codes "about 5 tasks done a week" in its pace line.
6. `.private/AUTONOMY.md` names "the review page's first bucket" — Ron's file to update after the move.
