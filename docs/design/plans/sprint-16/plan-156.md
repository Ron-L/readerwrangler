# Plan — #156 "The backlog report counts the launch by section: two forecasts, the net change, the velocity chart"

> **Decided at the sprint-16 check-in (Ron, 2026-12-25 — all five "Agreed"; these win over the plan below):**
> 1. **"The launch" = what must ship: current sprint + Before launch** — the headline on the report AND the TODO page,
>    and the burn-up's main scope line; **"if it fits" beside it everywhere** (a second figure; a lighter band on the
>    burn-up). One definition, used the same way in every place.
> 2. **No weeks figure until 3 sprints are logged:** days of work only, with "how fast we get through it isn't measured
>    yet (N of 3 sprints logged)"; from the third, the weeks come from measured velocity.
> 3. **A numbers-only table in the sprint log** (sprint · planned days · done days · Ron's days used), filled at each
>    release from the post-mortem; the readable table stays.
> 4. **Velocity per day Ron USED**; done ÷ planned stays, for how good the size guesses are.
> 5. **The published page (claude.ai, private to Ron's account) may show** planned days, done days and velocity per
>    sprint — never the log's notes, goals or dates (a test keeps them out).
>
> **Decided at the after-build check-in (Ron, 2026-12-28):**
> 6. **No weeks figure anywhere until velocity is measured** — the count forecast's "about 13 weeks" goes too, on the
>    report AND the TODO page's line (it assumed nothing new comes in, while more came in than got done). By count, the
>    two rates side by side: _"60 tasks; lately 4.8 a week get done and 13.2 a week come in."_ ("Agreed")
> 7. **Days read as days:** _"(12 days in the current sprint, 96 in Before launch)"_; _"With "if it fits": 83 (23
>    more)"_ ("OK").
> 8. **The TODO move restated, not shown as a drop** (Ron's idea): the tasks the move (Dec 22–24) sorted OUT of the
>    launch count as never in it before the move; the ones it sorted IN count from the day each was filed. Only the move
>    is restated — any other move out stays a real step; the shaded band stays. Under the chart: _"Before the TODO move
>    (Dec 22–24), the launch is counted as that move sorted it, so the sorting doesn't show as a drop."_ ("Yes — unless
>    we can remove the drop…": we can.)
> 9. Everything else as built ("OK").


> **Added before its check-in (Ron, 2026-12-24 — "Yes to the change to #156"):** two **burn-up charts** replace the
> open-vs-done comparison, which mixed two sets (the open launch tasks against ALL tasks done — the 12-22 move then
> looked like falling behind): (1) **pre-launch** — Current sprint + Before launch + if it fits: a scope line (everything
> in the set, done or not; it steps when tasks are added or moved in or out) and a done line (finished within the set,
> only ever climbing); the gap is what's left; (2) **all tasks**, the same, below it (less useful before launch). Built
> from this plan's "came in / done / moved out" counts from main's daily history.


Phase 1 of sprint 16 (read-only), 2026-12-24. Nothing in the repository was changed. `py tools/backlog_report.py` was
**not** run: it writes `tools/backlog-report.html` into the repository folder (git-ignored, but still a write). Its
numbers below come from a scratch script that imports the report and calls its functions in memory (walk, summarize,
daily_series). It writes no file. The script is
`C:\Users\Ron\AppData\Local\Temp\claude\4eb0a1b52adc2628\514f3420-d9d9-4ec3-8389-1bb27de347f4\scratchpad\sprint16\probe_report.py`.

## 0. What is true today (verified)

- **The section names already work.** #141 left `section_of` reading the new names: "Before launch, if it fits" is
  matched before "Before launch", and the old "Up next" and "Before public launch" still map. LAUNCH_SCOPE = sprint +
  up_next + before_launch + if_it_fits, pinned by TODOFILE-007. So item 1 is mostly built. The rest is new work.
- **Today's figures** (main, 2026-12-24 17:07): 196 open. Current sprint 0 · Before launch 60 (42 cards + 18
  sub-tasks) · if it fits 23 · After launch 92 · Watching 13 · Someday 6 · Backlog 2. The launch = 83. Done since Oct 14:
  50 (4.9 a week). Launch done rate: 4.8 a week. Launch arrival rate (as counted today): 11.8 a week.
- **Sizes of the open launch tasks** (from the labels, through `todo_file`): Before launch 22 M, 13 S, 8 L, 5 L+, 4 S−,
  3 S+, 3 M+, 1 L−, 1 with no size. If it fits: 10 M, 10 S, 1 S−, 1 M+, 1 L. As days (S ½ · M 1½ · L 4, ± a quarter):
  **Before launch ≈ 110 days**. That matches 12-08's "≈ 110 working days". **If it fits ≈ 26 days.** The one task with
  no size is #202 "Fetcher work, in build order". It is a grouping card, and its three sub-tasks carry their own sizes.
- **A card's size is its own work**: #136 and #137 are S− with M, M, L sub-tasks, and #047 is L+ with M, L, S
  sub-tasks. Summing every task's own size, cards and sub-tasks alike, counts nothing twice.
- **The launch line on the hump**: 131 (Dec 15–21) → 148 (Dec 22: the grooming placed 15 Backlog tasks into the launch
  list) → 83 (Dec 24: the move reached main with #141's squash, 65 fewer).
- **Arrivals into the launch are undercounted today.** `scope_arr` counts a task by the section it was *first seen in*.
  Since 2026-12-08 (rule 1) almost every new task is first seen in the **Backlog** and is placed in the launch list later,
  at the grooming. So those arrivals never count as arriving in the launch. The existing "launch empties in N weeks" sum
  (done rate − arrival rate) is therefore too hopeful. Item 3's "how many arrived in Before launch" has the same trap.
- **Where the page goes**: `tools/backlog-report.html` is git-ignored (`.gitignore` line 77). The release checklist says
  "republish its page", and PROGRESS.md records it as a claude.ai artifact ("backlog artifact v29"): private to Ron's
  account, but it does leave this PC. Today the page holds only things the public TODO.md history already shows. The
  sprint log is private because it notes Ron's schedule (its own header).
- **The sprint log** (`.private/SPRINT-LOG.md`, its own git repo, excluded from the main one) has **one row**,
  sprint 15. Its cells are prose: "~8 planned, ~2 used", "≈ 10½–12½ days (labels said 2M + 3S ≈ 5)", "All 3 tasks",
  and Velocity "not meaningful in days yet: building took 1 h 30 min…". A program can't read numbers from that without
  guessing.
- **The TODO page's pace line** (`tools/todo_editor_page.tmpl` ~563) has "5 tasks done a week" built in. It also counts
  "the launch" as Current sprint + Before launch, with "if it fits" as a second figure. The report counts all three as
  the launch. **The two definitions differ.**

## 1. The task's list, ticked against the build

| # | How it will work (TODO.md, #156) | Covered by |
|---|---|---|
| 1 | "Current sprint", "Before launch" and "Before launch, if it fits" are the launch. | Already true (§0). Step 1 pins it in the new forecast panel, and step 2 makes "came into the launch" count moves in. |
| 2 | Two forecasts side by side: by count (open ÷ tasks done per week) and by size (size days ÷ Ron's ~6 working days a week). | Steps 3 and 4 (Question 1: which sections the headline counts) |
| 3 | The net change since last Monday: up or down, and how many arrived in Before launch. | Step 2 |
| 4 | Drop the old "Before launch" section from the report's list. | Step 1 (the section table and the printout list the 7 current sections; the old names stay only as history mappings) |
| 5 | A velocity chart (planned vs done per sprint) from `.private/SPRINT-LOG.md` once the log has a few rows; the forecast by size then uses the log's velocity (days of work per day Ron is available). | Steps 5 and 6 (Questions 2–5) |
| 6 | The move's day is shaded on the charts: the launch line drops by the tasks moved out (63 on 2026-12-22). | Step 7 |
| 7 | The TODO page's pace line reads the report's measured pace instead of "5 a week". | Step 8 |

## 2. The build list (each step: its failing test first)

All the new tests are **pure functions on made-up data**: no git history, so they take seconds. The existing BKLG tests
are the slow ones (~2 min, ~1,200 git processes). They go in `test/test_backlog_report.py` as BKLG-016 onwards. They can
also go in a new light file, `test/test_backlog_forecast.py`, so that `--changed` doesn't pay the 2 minutes for each
small edit. **Recommended: the new file**, with `covers: tools/backlog_report.py`.

1. **The section list = the seven sections.**
   *Test first (BKLG-016):* `SECTIONS` shown on the page and in the printout are exactly Current sprint · Before launch
   · Before launch, if it fits · After launch · Watching · Someday · Backlog. "Up next" is not a row, but `section_of`
   still maps "Up next" and "Before public launch" (history). `page()`'s section table has 7 rows. It fails today: there
   are 8 rows, one of them "Up next".
   *Build:* `SECTIONS` loses `up_next`. `LAUNCH_SCOPE` keeps it for the days before the move. `by_section` keeps
   counting it for history, but the table doesn't show it. The `Backlog (not yet sorted)` label becomes "Backlog", the
   file's own name.

2. **Comings and goings in the launch, by membership, not by first section** (item 3, and the undercount in §0).
   *Test first (BKLG-017):* made-up records and snapshots for one week. One task is filed in the Backlog and placed in
   Before launch on Tuesday. One is moved from After launch into the launch. One is moved out to After launch. One is
   done. One new task is filed straight into the launch. `launch_since(recs, snaps, monday)` returns
   `{before: N0, now: N1, came_in: 3, done: 1, moved_out: 1}`, and N1 − N0 = came_in − done − moved_out exactly. It
   fails today: the function doesn't exist, and `scope_arr` counts the Backlog-placed task nowhere.
   *Build:* one function. A task's launch membership on a day comes from main's snapshot sections, which `daily_series`
   already keeps per day (`secs`). "Last Monday" = the most recent Monday 00:00 local, on or before now (today's run
   → Mon Dec 22). Merged and dropped tasks are already out of every count (real_work). The report's existing "launch
   empties in N weeks" sum also switches to "came in" instead of `arrival_section`. One rule for both.

3. **The forecast by count** (item 2, first half).
   *Test first (BKLG-018):* made-up summary. 60 open, 4.8 done a week → "about 13 weeks". 0 done → says "no pace measured
   yet" and doesn't divide by zero. The done rate is the launch's own done rate over the whole measured history, and the
   page names that period.
   *Build:* `forecast_by_count(open, done_per_week)` returns weeks or None. It sits next to today's "if nothing new
   arrived" figure, which it is (`scope_weeks_no_new`), and keeps one number, not two.

4. **The forecast by size** (item 2, second half).
   *Test first (BKLG-019):* a made-up TODO text with labels. Sizes as days: S− ⅜ · S ½ · S+ ⅝ · M− 1⅛ · M 1½ ·
   M+ 1⅞ · L− 3 · L 4 · L+ 5 (the log's "± a quarter"). These are named constants in one table. An unsized task **with**
   sub-tasks counts 0 (a holder, like #202). An unsized task with none counts M, and the page names it ("1 task has no
   size yet, counted as M"). Done (✅) tasks count 0. It runs on today's TODO.md and gives ≈ 110 (Before launch).
   *Build:* the sizes come from `todo_file` (the one reader of labels), on the current TODO.md. **Imported inside the
   function, not at the top**: `git-hooks/check-removed-tasks.py` imports `backlog_report`, and a top-level import
   would pull `todo_file` → `merge_branches` into commit check 11 (the 2026-11-10 lesson: an import that a copy lacks
   refused every TODO commit). Weeks = days ÷ velocity ÷ days a week (step 6). Until velocity is measured, Question 2
   decides what the line says.

5. **Read the sprint log** (item 5).
   *Test first (BKLG-020):* made-up log texts. (a) The numbers table from Question 3, three rows → three sprints with
   planned days, done days and Ron's days. (b) A row whose cell isn't a number → that row is skipped and named in a
   note on the page ("sprint 15: 'Planned' isn't a number"), never guessed. (c) No log file (a working copy, or another
   PC) → the page says "no sprint log on this PC" and the rest is unchanged. (d) **Nothing from the log's prose
   columns** (Goal, Notes, the dates of Ron's days) appears in the page's HTML. A marker word planted in the Notes
   cell is absent from `page()`'s output.
   *Build:* `read_sprint_log(text)` is pure. The path is `.private/SPRINT-LOG.md` of the **main folder**
   (`copies.main_folder`, as the TODO page does), so a run from a working copy still finds it. It is only ever read.

6. **The velocity chart, and velocity in the forecast** (item 5).
   *Test first (BKLG-021):* fewer than 3 usable rows → no chart, and a line "The velocity chart starts at 3 sprints
   (1 logged so far)". With 3 rows → grouped bars per sprint (planned days, done days) with each sprint's velocity on
   hover. The forecast by size then reads "≈ N of your days at the measured pace ≈ W weeks at ~6 days a week".
   Velocity = Σ done days ÷ Σ Ron's days over the logged sprints (pooled, so one odd sprint doesn't swing it).
   *Build:* `svg_bars`, already there. The threshold 3 and the ~6 days a week are named constants (Question 4).

7. **Shade the move** (item 6).
   *Test first (BKLG-022):* `EVENTS` holds "The TODO move" (2026-12-22 → 2026-12-24). The hump chart and both weekly
   charts carry its band and name. Its note says the launch line drops by the tasks moved out (63, as the task says;
   main's line shows 65 on Dec 24 — the move was made Dec 22 and reached main with #141 on Dec 24). It extends BKLG-011's
   check.
   *Build:* one line in `EVENTS`.

8. **The TODO page's pace line reads the measured pace** (item 7).
   *Test first:* (a) BKLG-023: `main()`'s new helper writes `tools/backlog-pace.json` with the measured launch done rate,
   the date measured and (once measured) the velocity. It is a pure function on a summary, writing to a temporary
   folder. (b) TODOEDIT-010: `/api/todo` carries that pace when the file is there and `null` when it isn't. The template
   no longer divides by a fixed 5 (a text check on `todo_editor_page.tmpl`). (c) TODOPAGE-001 extended: with a pace
   file, the line shows its number and its date. With none, it says "Run the backlog report to see the pace." Tier 2,
   hidden Chrome, the existing test.
   *Build:* the report writes the small file beside its page (git-ignored, one more `.gitignore` line). The editor reads
   it from the **main folder's** `tools/` (the folder of the TODO.md it edits). The page's line uses the same launch
   definition as the report's headline (Question 1).

9. **Words and docs.**
   The verdict panel's launch sentence is replaced by the forecast panel (§3). The docstring says what's read, including
   the sprint log, and that `.private` is only read. HOW-WE-WORK "Later:" bullet (rule 3) → what's built.
   TODO-EDITOR.md "As built" gets one line. The release checklist is unchanged ("run it, republish its page").

## 3. Technical choices (one line of why each)

1. **The new tests are pure functions in a light test file**, so changing the report doesn't cost 2 minutes of git
   history per commit.
2. **Launch membership by day comes from main's snapshots**, not from the section a task was first seen in, because new
   tasks are first seen in the Backlog (rule 1) and would never count as arriving in the launch.
3. **The forecast by count uses the launch's own done rate over the whole measured history** (Oct 14 → now, named on
   the page), because a last-4-weeks rate swings with a vacation or a grooming. Ron can ask for a window later.
4. **Sizes come from `todo_file`, imported lazily**, because it is the one reader of labels, and a top-level import
   would put the TODO page's modules into commit check 11's path.
5. **A holder card with no size counts 0, and a lone unsized task counts M and is named**, so a grouping card adds no
   phantom work and a missing size is visible, not hidden.
6. **Velocity is pooled** (Σ done ÷ Σ Ron's days), because the mean of ratios lets one 2-day sprint dominate.
7. **The sprint log is read, never written, from the main folder**, because it lives in `.private` (its own repo),
   which working copies don't have.
8. **Odd rows are refused with their name, never guessed**, as `todo_file` does for TODO.md (Law: never guess a
   structure).
9. **The pace reaches the TODO page through a small git-ignored file**, because the report's history walk takes ~2 min
   and the page can't run it on every load.

## 4. Words Ron sees (drafts; GLOSSARY first at build time, and these are for his red pen)

The forecast panel, at the top. Figures are today's, from the in-memory probe, and the since-Monday split is
illustrative:

> **The launch: 83 open tasks** — the current sprint 0 · Before launch 60 · if it fits 23.
> **By count:** about **17 weeks** — 83 tasks at 4.8 done a week (measured Oct 14 – Dec 24), if nothing new came in.
> **By size:** about **136 days of work** as sized for one developer (Before launch 110 · if it fits 26). How fast
> we get through it isn't measured yet: the velocity chart and this forecast in weeks start at 3 sprints (1 logged so
> far). _(The wording of this last part depends on Question 2.)_
> **Since Monday Dec 22: 48 fewer** — N came in (placed from the Backlog or moved in), N done, 65 moved out (the TODO
> move).
> 1 task has no size yet, counted as M: "…".

- Grooming one-liner (printed by the script, and the TODO page's pace line): "Before launch: 60 tasks — about 13 weeks
  by count, about 110 days of work by size (measured Dec 24)." Its exact sections depend on Question 1.
- Velocity panel title: "Planned vs done, per sprint". Legend: "Planned (days of work)", "Done (days of work)", and on
  hover "velocity: N days of work per day of yours".
- Event note: "**The TODO move** (Dec 22 – Dec 24): the TODO page's one-time move put 63 tasks from the launch list in
  After launch on purpose. The drop is sorting, not work done."
- The TODO page with no pace file: "Run the backlog report to see the pace."

## 5. Questions for Ron

1. **Which sections the headline forecast counts.** The report already treats the current sprint, Before launch and
   "if it fits" together as the launch (83 tasks today). Your 12-08 figures ("58 tasks ≈ 11 weeks") and the TODO page's
   pace line count only the current sprint + Before launch (60 today), with "if it fits" as a second figure. Today the
   two pages give different launch numbers.
   Recommend: the headline counts the current sprint + Before launch (what must ship), with "if it fits too: 83 tasks,
   about N weeks" beside it, on both the report and the TODO page. The hump chart's orange line keeps all three, named
   as such.

2. **What the forecast by size says until velocity is measured.** Sprint 15 did about 11½ days of sized work in about 2
   of your days: the sizes measure a human developer's work, not ours. Your 12-08 rule (days ÷ ~6 working days a week)
   would say "Before launch ≈ 18 weeks". Sprint 15's pace alone would say about 3 weeks. Neither is a forecast yet.
   Recommend: until 3 sprints are logged, give the days of work only, with "how fast we get through it isn't measured
   yet (1 of 3 sprints logged)", and no weeks figure. From the third sprint on, the weeks come from the measured
   velocity.

3. **A numbers table in the sprint log.** The log's cells are written for reading ("~8 planned, ~2 used", "≈ 10½–12½
   days"). A program can't take numbers from them without guessing. The log is your private file.
   Recommend: under the existing table, a second small table, "Numbers for the backlog report": Sprint · Planned days ·
   Done days · Your days used, plain numbers only (sprint 15: 11.5 · 11.5 · 2). The release checklist step that copies
   the post-mortem's "Planned vs done" fills it in, and the prose table stays as it is.

4. **Velocity per day you planned, or per day you used.** Sprint 15: you planned ~8 days and used ~2, because it
   released early (rule 3: done early → release). Per planned day, velocity ≈ 1.4. Per used day, ≈ 5.8.
   Recommend: per day used. The days not used went to the next sprint, not to this one's work. Done ÷ planned stays in
   the log for how good the guesses are.

5. **The sprint figures on the published page.** The report page is republished as a claude.ai artifact (private to your
   account, but off this PC). The velocity chart would show each sprint's planned and done days and its velocity, and
   your days per sprint can be worked out from those.
   Recommend: the page shows planned days, done days and velocity per sprint, never the log's dates of your days, its
   goals or notes (a test keeps the notes out). The artifact stays private. If you'd rather nothing of the log leave the
   PC, the chart stays in the local page only and the republished copy says "velocity: see the local page".

## 6. Risks

1. **The report's runtime**: step 2's per-day membership reuses `daily_series`' snapshots, so no extra git calls. If a
   build adds a git call per day, the slow test grows. Watch the BKLG-014 run time.
2. **Counting sub-tasks and holder cards as tasks.** "By count" counts 60, not 42 cards. Grouping cards (#202–#205) are
   tasks to the reader. That is consistent with history (the report always counted every task with a "why" line), but
   say it on the page.
3. **The move's numbers**: the task says 63, and main's line drops 65 on Dec 24 (two tasks finished or moved the same
   day). The note should say "about 63 moved out" or give the split from step 2's function. Don't hard-code 63.
4. **Last Monday on a Monday**: the grooming runs on Monday, so "since last Monday" on a Monday is 0 days. Rule: on a
   Monday it compares with the Monday before. Test it.
5. **A working copy without `.private`**: covered by step 5(c) and the main-folder path. If `copies.main_folder` fails
   (a folder that isn't a copy), fall back to "no sprint log on this PC".
6. **The pace file goes stale**: the TODO page shows the date it was measured.
7. **Shared file with the "merged IDs" task**: that task's recommended fix also edits `backlog_report.py` (`walk`, the
   declared-done evidence). Build the two in order in one copy, or that one first.

## 7. Size

For a human developer: section list ¼ day · launch comings and goings ½ day · two forecasts ½ day · sprint log reader +
chart ½ day · pace file + TODO page ¼–½ day · shading, words, docs ¼ day. **About 2–2½ days: M+** (labelled M). By
rule 3 that's close to "twice its guess" only if it passes ~3 days. If Ron's answer to Question 5 keeps the chart local,
nothing changes in size.

## Noticed, not in scope

1. `backlog_report.py`'s docstring says "nothing is changed unless you ask for --stamp", but every run writes
   `tools/backlog-report.html`. One word to fix with step 9.
2. The 2026-12-22 grooming moved 15 Backlog tasks into the launch list (d7664da). Today's report counts none of them as
   launch arrivals (§0). Step 2 fixes the count from now on. The figures on earlier pages were too hopeful.
3. The "Current sprint" section is empty in TODO.md right now (sprint 16 not yet filled), so the headline will read
   "the current sprint 0" until it is.
