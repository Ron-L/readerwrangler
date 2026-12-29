# How we work — Ron and Claude on ReaderWrangler

_DRAFT 2026-12-08, for Ron's red pen. Written right after the TODO re-review closed. Ron: "Agile is a toolbox, not a
process. We should take what makes sense." This page is the why and the how; the rules themselves are the numbered list
in "The rules" below, and CLAUDE.md repeats them word for word for Claude._

---

## The cycle

1. **A new task lands in the Backlog** — the section at the end of TODO.md — with its ID line and a "why it matters"
   line. Never straight into its place in the order: about 18 tasks arrive a week, and placing each on arrival is how
   the order drifted before. **Two exceptions, each a judgment** (Ron, 2026-12-09 — "the rules are to serve us, not
   bind us"): work that fixes something we just broke or blocks work in progress goes straight in (sprint 13's hard stop
   on a stalled Import); and work that is the same as an existing task may join it — the same code or the same decision
   — but only if joining doesn't hold that task back (the demo marker and the backup markers looked like the same work,
   yet joining would have held the demo marker waiting on a design). When it's a question with Ron here, it's his;
   working alone, Claude predicts and logs it in DECISIONS.md. **A pointer keeps the grooming honest:** if the task isn't
   in the current sprint, one line in the Backlog ("Added to #043: … size M → L?") — so a task can't grow quietly; a task
   in the sprint needs none (Ron sees it at the sprint review).
   **The shape of a task** (Ron, 2026-12-10 — "the primary line is often not written as what to do"): its title says
   **what to do**; then **"How it works now"** (what a person sees today — the problem, made explicit, not left to "Why it
   matters" to imply) and **"How it will work"** (what they'll see after). Every new task from 2026-12-10; the older
   ones are rewritten as each is groomed or picked up — the "Before launch" ones in one overnight pass after Ron's trip.
2. **Every Monday, a short grooming** — 15 to 30 minutes on the TODO page:
   1. place each Backlog task: its section, kind, group, size and spot in the order;
   2. **decide what NOT to do** — drop it, move it after launch, or to Someday. About 18 tasks arrive a week and about
      5 get done; placing alone never shrinks "Before launch";
   3. glance at the top of the order — does it still look right?
   4. pick what's next: fill the **Current sprint** section (the first on the TODO page, in its own colour — Ron,
      2026-12-22) from the top of the order, by rule 3;
   5. read the forecast — "The launch: N tasks; on average since <day>, X a week get done and Y a week come in;
      about D days of work by size" (the launch = the current sprint + Before launch; "if it fits" beside it). No weeks figure until the
      pace is measured from 3 sprints (Ron, 2026-12-28).
3. **A sprint is one release, about a week's work** (Ron, 2026-12-22). Filled from the top in order; when the next task
   won't fit the week, the first one below it that does ("2 large and 1 small"). **Done early:** release — holding
   finished work to fill a week gains nothing — then take the next task that fits; it starts the next sprint. **Late:**
   release what's finished (each task has its own branch) and carry the rest; a task at twice its size guess stops for
   a check-in — split it, cut it back, or keep going (rule 5, applied to building). Waiting on Ron's testing isn't late:
   it's what the capacity is. ("One sprint at a time" dropped from the rule — Ron, 2026-12-22.)
   - **The week is measured, not guessed:** sizes as days (S ≈ ½, M ≈ 1½, L ≈ 4) are human-developer guesses, and the
     real limits are Ron's review and testing time and the weekly usage budget. Ron's schedule varies (company, travel),
     so **velocity is work done per day Ron used** — any day he worked on the sprint, its planning included (Ron,
     2026-12-28) — not per week: a short week doesn't look slow.
   - **Planning a candidate (rule 7) checks two things before its questions** (Ron, 2026-12-28 — the 12-25 plan bundled
     #138's strips "together with #139", which pulled #139 forward from late in Before launch without saying so, and
     left #138 and #063 half-open):
     1. **A tie to another task names that task's place in the TODO order** and says whether the tie pulls it forward —
        a tie never moves a task up silently.
     2. **A split leaves only whole tasks:** the rest moves to a task of its own, or into the task it belongs with — as
        #043 → #206 did (Ron, 2026-12-24: a sprint counts whole tasks).
   - **The sprint log** (`.private/SPRINT-LOG.md` — private, since it notes Ron's schedule): one row per sprint — the
     dates, Ron's available days (his estimate at the start), the one-line goal, planned (the mix, e.g. 2M + 3S, and its
     days), done, carried over, done ÷ planned, velocity, notes; and one line for any task past twice its guess. Kept by
     a mechanism, not by memory: each post-mortem has a "Planned vs done" section, and the release checklist copies it
     into the log.
   - **Built (#156, sprint 16):** the backlog page's velocity chart (planned vs done per sprint, from the log's numbers
     table: Sprint · Planned days · Done days · Ron's days used — plain numbers, filled at each release) starts at 3
     sprints; from then the forecast by size gives weeks — launch work remaining ÷ velocity (per day Ron used, pooled)
     ÷ ~6 days a week; until then, days of work only. Two burn-ups (the launch, all tasks) show the scope and what's
     done. A daily burndown per sprint is left out on purpose: short sprints, and the bookkeeping would cost more than
     it tells.
4. **The expedite lane** — the way around the sprint: a fix that's quicker to do and test than to write up
   ships as its own small release (7.34.3 was the first by that name). Its edges: no design question in it, its own
   branch, the full tests, a CHANGELOG entry that says why — and your word each time.
5. **The release** — the release checklist (CLAUDE.md), your "push to prod".
6. **The post-mortem** after every release — what worked, what didn't, and "did a discussion change the answer?"
   (a yes goes to BETTER-IDEAS.md, in the Projects folder).

Alongside the cycle:
- **Investigations get a time limit before they start** — e.g. "an hour, then a written answer". At the limit: write
  down what's known and check in. (Your "don't go down rabbit holes", made explicit per task.)
- **Words about the future say what's planned, never when** — no "soon", no dates. Every "planned" in the User Guide
  names a live task, checked at each release.

## Where things live

| What | Where | For |
|---|---|---|
| Every task — the record | TODO.md | both (you read it through the page) |
| Reading and steering the order | the TODO page — TODO.md itself, a change saved at once (Start menu: "ReaderWrangler TODO"; `tools/todo_editor.py`) | you |
| Arrivals vs. done, the forecast | the backlog report page | both |
| Claude's rules | CLAUDE.md | Claude |
| The why and the how | this page | you |
| Working while you're away | AUTONOMOUS-SPRINTS.md, and CLAUDE.md's "Autonomous mode" | both |
| Tests, commit checks | TESTING.md, COMMIT-CHECKS.md | Claude |

## The Agile tools we use — under our own names

| Ours | Agile's name | Notes |
|---|---|---|
| The Backlog and Monday grooming | backlog refinement | new tasks wait; one short session places them |
| A sprint = one release | iteration | sized by scope, not time |
| The sprint + the expedite lane | work-in-progress limit, classes of service (Kanban) | the structural version of "no squirrels" |
| "Ready" = every test tier passing + CHANGELOG wording | definition of done | already in CLAUDE.md |
| A task's numbered "Decided" list | acceptance criteria | every agent brief copies it; review ticks each item |
| Sizes S / M / L, with + and − | estimates | honest guesses — no story points |
| Post-mortems + BETTER-IDEAS | retrospectives | after every release |
| The forecast line | release planning | how scope trades against your date |
| Time-limited investigations | spikes | "no rabbit holes" |

## The tools we don't use — and why

- **Daily standups** — we talk all day; a ritual adds nothing.
- **Story points** — S/M/L says as much. (Velocity IS kept since 2026-12-22 — per day Ron was available, in the sprint
  log; rule 3.)
- **Fixed-length sprints** — your hours vary, and a release ends when it's ready.
- **An MVP** — Rule 0: there is no MVP; get it right before announcing it.

## Decided, and still open

1. **Grooming day: Monday** (Ron, 2026-12-08: "Monday is fine"). With the vacation (12-11 to 12-19), the first is
   12-22 — only a couple of days' arrivals to place.
2. **The expedite lane: Ron's word each time for the first few;** after that Claude may predict it from RON-PROFILE.md
   and Ron reviews after (Ron, 2026-12-08: "Yes you may predict per your suggestion").
3. **The forecast — decided 2026-12-22, refined 2026-12-25 (#156):** the backlog report counts the launch by section —
   the launch is the current sprint + Before launch, with "if it fits" beside it, on the report and the TODO page
   alike; the forecast by size and the velocity chart come from the sprint log (rule 3), velocity per day Ron used.
4. **Autonomous mode — open:** tonight's experiment will say what to add here.

## Keeping this page and CLAUDE.md in step

Each rule is written once, below, numbered. CLAUDE.md's "How we work" section repeats the same sentences, word for
word. A tier-1 test fails if any rule line in CLAUDE.md isn't found exactly here — so a rule can't change in one place
and not the other, and a commit that tries is refused. (Built with the CLAUDE.md section, once you've approved the
wording.) Everything else on this page — the why, the tables — is explanation and lives only here.

## The rules

1. New work goes to the Backlog, the section at the end of TODO.md — never straight into place. Exceptions, judged case
   by case: work that fixes something we just broke or blocks work in progress goes straight in; work that is the same
   as an existing task may join it, if joining doesn't hold that task back. Either way, if the task isn't in the current
   sprint, a one-line pointer in the Backlog lets the next grooming see it.
2. Every Monday, a short grooming places the Backlog, decides what not to do, and picks what's next.
3. A sprint is one release, about a week's work: tasks from the top in order — when the next won't fit, the first below
   it that does. Done early: release, then take the next that fits. Late: release what's finished and carry the rest; a
   task at twice its size gets a check-in.
4. The expedite lane: a fix that's quicker to do and test than to write up ships as its own small release, with Ron's word.
5. Every investigation gets a time limit before it starts; at the limit, write down what's known and check in.
6. Words about the future say what's planned, never when.
7. Before a sprint, its candidates are planned read-only; Ron answers each one's questions in turn, in TODO order, until
   the sprint is full; the sprint is then built.
8. A critical item found mid-sprint is groomed in at once: it goes into the sprint at the top, and if the sprint no longer
   fits, the tasks at its bottom drop back to the TODO. When the sprint's tasks are all done, this is simply an early
   grooming.
