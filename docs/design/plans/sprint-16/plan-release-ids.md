# Plan — "The release command lists a task's merged IDs too" (id 20261224-1555, Backlog)

> **Not in sprint 16** (Ron, 2026-12-25: the sprint filled at about 12 days). Planned against main at 7.37.0 — **re-check
> against the code before its check-in**; sprint 16's changes may move it.


Phase 1 of sprint 16 (read-only), 2026-12-24. Nothing in the repository was changed. Two scratch probes ran in memory
against the real history. Neither writes anything:
`C:\Users\Ron\AppData\Local\Temp\claude\4eb0a1b52adc2628\514f3420-d9d9-4ec3-8389-1bb27de347f4\scratchpad\sprint16\probe_check11.py`
and `…\probe_report.py`.

## 0. What is true today (verified). The task's premise doesn't hold

The task says: `--release` printed `done <id>` but missed the ID #141 carried from a merge (`<!-- id 20261210-1805;
merged 20261208-1900 -->`), and "commit check 11 would refuse the commit". Both halves were checked:

1. **Commit check 11 would not have refused it.** `git-hooks/check-removed-tasks.py` `removal_problems()` builds its
   "old tasks" from each task's **own** ID only (`{t['id']: t for t in parse(old)}`). An ID that sits in a `merged` list
   is never one of them, so its leaving is never checked. On top of that, a task that had a ✅ needs no word in the
   message at all (rule 1 of the check). Replayed on the real 7.37.0 release commit (6b64134, its parent's TODO.md →
   its own):
   - with the message `done 20261210-1805, 20261210-1418, 20261108-1800b` (**without** 20261208-1900): **no problems,
     accepted**;
   - with an empty message: refused only for #150 and 20261108-1800b, which were ticked and taken out in the same
     commit (no ✅ in HEAD). The merged ID is not among them.
2. **Adding the merged ID did harm.** `backlog_report.walk` reads `done <id>` from every commit message as evidence
   that a task was finished. It checks that evidence **before** it checks the merged lists. "The launch forecast for
   Monday grooming" (20261208-1900) was merged into #141 on 2026-12-22 (9b72f37, "merged 20261208-1900"). It never had
   a ✅ on any branch (`git log -S"✅ The launch forecast"`: nothing). Because 7.37.0's message says `done
   20261208-1900`, **the report now counts it as done work on 2026-12-22** instead of merged (probe: `end='done'`,
   `done_at=2026-12-22 11:32`). One task too many in "done", and its work counted twice: #141 already counts from
   its date.
3. So doing what the task asks (print merged IDs in the `done` line at every release) would repeat that miscount at
   every release where a finished task had absorbed others.

What the `done` line is really for: (a) check 11, when a task is ticked and taken out **in the same commit** (no ✅ in
HEAD yet; the 6b64134 case); (b) the backlog report's evidence. Merged IDs need neither.

## 1. The task's list

The task has no numbered list. Its one sentence: "print every ID that leaves, merged ones included, with a test".

| Asked | Covered by |
|---|---|
| print every ID that leaves, merged ones included | **Not as asked:** Question 1 (recommend: don't, §0). Step 1 pins that the line as printed already satisfies check 11 for a card carrying a merged list. |
| with a test | Steps 1 and 2 |

## 2. The build list (recommended form: the answer to Question 1 is "don't print them, fix the miscount")

1. **Pin the truth about check 11.**
   *Test first (TODOFILE-006 extended, or TODOFILE-009):* a fixture card `<!-- id A; merged B -->`, ticked ✅ in HEAD's
   text and released. `release()` returns `[A]` (and its sub-tasks). `crt.removal_problems(before, after, "done A")` is
   empty. A second case: the same card ticked and taken out **in the same change** (no ✅ in "before") is also accepted
   with `done A` alone. This one passes today. It is a guard, so its mutation check is to drop A from the line and see
   it fail.
   *Build:* none. Optionally one line in `release()`'s docstring: "merged IDs aren't listed: they left the count when
   they were merged, and check 11 never asks for them".
2. **A `done <id>` never turns a merge into done work** (the 7.37.0 miscount).
   *Test first (BKLG-024, a light pure test, no git):* made-up main versions. Version 1 has tasks A and B. Version 2 has
   A with `; merged B`, and B gone. Version 3 has A with ✅. Version 4 has A gone. The marks come from
   `declared_done([(…, "done A, B")])`. `walk()` must give **B merged** (into A) and **A done**. It fails today: B comes
   out done.
   *Build:* `all_marks()` keeps the two kinds of evidence apart: a ✅ mark versus a `done <id>` in a message. In `walk`'s
   "gone" loop, a task whose ID is in a current `merged` list is **merged** unless it had a ✅ of its own (on main or a
   branch). A message's `done <id>` alone no longer beats a merge. About 10 lines. One reader is kept: check 11 still
   uses `declared()` unchanged.
3. **The real case** (BKLG-025, on the real history, in the existing slow file next to BKLG-015): 20261208-1900 ends
   **merged** into 20261210-1805, and the done count drops by one (50 → 49 today). Today it fails.
4. **Words:** the task's own text in TODO.md is corrected when it is closed (its "Commit check 11 would refuse the
   commit" isn't so). The 7.37.0 post-mortem's item 6 gets a one-line correction ("not needed: check 11 never asks
   for merged IDs, and the added one made the report count a merge as done"). Ron decides whether a post-mortem is
   amended (Question 2).

Not touched: `git-hooks/` (check 11 is right as it is). `tools/todo_editor.py`'s output doesn't change.

## 3. Technical choices

1. **Fix the reader, not the release line**: the miscount is in how `walk` weighs a message's `done <id>` against a
   merged list. Any hand-written `done <merged id>` (as 7.37.0's was) hits it too, so the reader is the chokepoint.
2. **A ✅ still wins over a merge** (a task ✅'d on a branch and then folded into another is real work done), but a
   message's word alone does not, because a merged list is the more specific, structural evidence.
3. **The pure test drives `walk` with made-up versions and marks**, as BKLG-001–013 do, so it costs no git history.

## 4. Words Ron sees

None in the app or the tools. Possibly the console line of `--release`: today "Put this line in the release commit's
message:", unchanged. The post-mortem correction (if Question 2 says yes): "Correction (2026-12-2x): the merged ID
wasn't needed — check 11 never asks for merged IDs — and adding it made the backlog report count the merged task as
done; fixed in …".

## 5. Questions for Ron

1. **The task asks for something that would make the counts wrong.** At the 7.37.0 release I added the ID that #141 had
   absorbed ("The launch forecast for Monday grooming") to the "done" line, believing commit check 11 needed it. It
   didn't: replayed on that commit, check 11 accepts the line without it. And because the backlog report reads "done"
   in a commit message as "this task was finished", it now counts that merged task as finished work (one too many in
   "done"). Printing merged IDs at every release would repeat that.
   Recommend: don't print merged IDs. Keep a test proving the printed line is enough for check 11, and fix the report
   so a "done" word never turns a merged task into finished work. The task is renamed accordingly ("A 'done' in a
   commit message never counts a merged task as finished").

2. **Correct the 7.37.0 post-mortem?** Its item 6 says the release command "missed a merged ID". That's the same
   mistaken belief.
   Recommend: one correction line under item 6, dated, so the post-mortem stays the record and doesn't mislead the
   next reader.

## 6. Risks

1. **The same file as #156** (`tools/backlog_report.py`): build this first (it's small), then #156 on top, in one copy
   or in order. Otherwise the two edits to `walk`/`all_marks` collide.
2. **Other hand-written `done <id>` lines for merged tasks in older history.** Checked: across every branch's
   messages and every `merged` list ever written to TODO.md, **20261208-1900 is the only one**. So the done count
   drops by exactly one. The build still prints the before and after figures.
3. **BKLG-015** (a task declared `done <id>` on a release branch counts as done) must still pass. The new rule changes
   only tasks that are also in a merged list.

## 7. Size

**S− (an hour or two for a human developer)**: one guard test, about 10 lines in `walk`/`all_marks` with a pure test,
one slow real-history check, two text corrections. If Ron answers Question 1 with "print them anyway", it is still S−,
but step 2's report fix becomes required (not optional), or every release adds a miscount.

## Noticed, not in scope

1. For a task whose ✅ is already committed, the `done` line is redundant for check 11 (rule 1 of the check accepts it).
   It matters only when ticking and taking out happen in one commit, as 7.37.0 did. That's fine: no change proposed,
   noted so nobody "simplifies" the line away.
