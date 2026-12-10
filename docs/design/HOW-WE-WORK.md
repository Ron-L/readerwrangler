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
2. **Every Monday, a short grooming** — 15 to 30 minutes on the review page:
   1. place each Backlog task: its bucket, kind, group and spot in the order;
   2. **decide what NOT to do** — drop it, move it after launch, or to Someday. About 18 tasks arrive a week and about
      5 get done; placing alone never shrinks "Before launch";
   3. glance at the top of the order — does it still look right?
   4. pick what's next: the top of the order is the next sprint;
   5. read the forecast — "Before launch: N tasks, about X weeks at this pace".
3. **A sprint is one release** — a few tasks, sized by scope, not by the calendar (your hours vary, and a release ends
   when it's ready). **One sprint at a time.**
4. **The expedite lane** — the one way around "one at a time": a fix that's quicker to do and test than to write up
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
| Reading and steering the order | the TODO review page (built from TODO.md; "apply" writes back) | you |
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
| One sprint at a time + the expedite lane | work-in-progress limit, classes of service (Kanban) | the structural version of "no squirrels" |
| "Ready" = every test tier passing + CHANGELOG wording | definition of done | already in CLAUDE.md |
| A task's numbered "Decided" list | acceptance criteria | every agent brief copies it; review ticks each item |
| Sizes S / M / L, with + and − | estimates | honest guesses — no story points |
| Post-mortems + BETTER-IDEAS | retrospectives | after every release |
| The forecast line | release planning | how scope trades against your date |
| Time-limited investigations | spikes | "no rabbit holes" |

## The tools we don't use — and why

- **Daily standups** — we talk all day; a ritual adds nothing.
- **Story points, velocity charts** — S/M/L and the backlog report's done-per-week say as much.
- **Fixed-length sprints** — your hours vary, and a release ends when it's ready.
- **An MVP** — Rule 0: there is no MVP; get it right before announcing it.

## Decided, and still open

1. **Grooming day: Monday** (Ron, 2026-12-08: "Monday is fine"). With the vacation (12-11 to 12-19), the first is
   12-22 — only a couple of days' arrivals to place.
2. **The expedite lane: Ron's word each time for the first few;** after that Claude may predict it from RON-PROFILE.md
   and Ron reviews after (Ron, 2026-12-08: "Yes you may predict per your suggestion").
3. **The forecast — open:** the backlog report must learn the review's buckets. Today it counts all of "Up next" as the
   launch, After-launch tasks included (the Backlog task "How we work, written down", item 2).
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
3. A sprint is one release; one sprint at a time.
4. The expedite lane: a fix that's quicker to do and test than to write up ships as its own small release, with Ron's word.
5. Every investigation gets a time limit before it starts; at the limit, write down what's known and check in.
6. Words about the future say what's planned, never when.
