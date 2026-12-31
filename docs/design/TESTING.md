# Testing — the regression library, and how it grows

_Decided 2026-11-04 (Ron + Claude). The umbrella over every test in ReaderWrangler: what kinds there are, when each
runs, how the library grows task by task, and the rules that keep it trustworthy. Supersedes the "out of scope —
permanently" line of PRELAUNCH-TEST-GATE.md for screens, dialogs, drag-and-drop and menus: the browser driver makes
them testable, and with Claude writing the tests the cost that justified skipping them is gone. That doc's suites stay
the pre-launch data gate (task "All the pre-launch data tests pass")._

---

## 1. The rule

> **"If you don't have a test case, you can't prove you fixed it."** — Ron

The regression library is built **gradually, from the work** — never written all up front. Each task adds the tests
that prove it; each bug fix adds the test that would have caught it. Over time the library becomes the guarantee that
nothing that once worked silently stops working.

**When a test covers one case of a class** (one ownership kind, one filter), **it covers the whole class if that's
cheap** — one test with a row per case, the rows taken from **the same list the code uses**, so a new case is tested
the day it's added. Each row needs its expected result; **a case with no expected result written fails the test**
(a default "missing — write its expectation" failure), so nobody can add an ownership kind or a filter without saying
how it should behave. (Ron + Claude, 2026-11-04 — the fetcher's hand-kept list once missed library loans and Audible
Plus for exactly want of this.)

## 2. Two levels — test at the lowest one that can catch the problem

1. **Function tests** — fast, sturdy, most of the library. For logic: merging, the book-field table, the ownership
   rules, date labels, the key format and its check characters, Auto-Organize, the overlay stack. Plain Node files in
   `test/` (the five that exist today).
2. **Screen tests** — through the browser driver (Playwright for Python, the installed Chrome — Ron's browser — a throwaway profile, scrollbars shown).
   Only for what only the screen can show: what the Delete key targets, focus staying inside a window, drag labels,
   two tabs catching up, a menu item disabled rather than missing.

A bug in a function caught by a screen test costs a hundred times the runtime and breaks whenever a button moves. When
a screen test is the only way to catch something, consider first whether the logic should be lifted into a function
that a function test can reach.

**Free with every screen test:** the logging module (7.26.0, docs/design/LOGGING.md) is switched on in the
driver's browser, so **any unexpected error fails the run** — every screen test also checks "nothing went wrong
underneath".

## 3. Tiers — when each runs

| Tier | What | When | Budget |
|---|---|---|---|
| **1** | Function tests + the commit checks (names, parse, versions, private values, TOC…) | **Every commit, automatically** — only the tests covering the staged files | seconds (≤ ~10 s) |
| **2** | Screen tests | **Before anything reaches Ron to test** — Ron is never the first to find a regression. While building: only the tests for the change; the full run once per task, at its merge (below) | a few minutes (≤ ~5 min) |
| **3** | Relay tests — against a local relay **the runner starts and stops itself** (dev only as a final check, by `--relay-url`) | When relay code changes; before any worker deploy | ~1½ min |
| **all** | Every tier — `py tools/run_tests.py --tier all --release`: **a skipped or set-aside file fails a release run**, named with why | **Before every release** (release checklist step) | |

Plus a short **manual list per release** (§8) for what can't be automated.

**While building — only the tests for the change** (Ron, 2026-11-13: "that speedup makes perfect sense"; narrowed
2026-11-18: "a full regression only at the end makes sense … normal procedure with human test teams"): each fix → test
round, and each alpha, runs only the tests for what's being built — its own IDs (`--id`; in a file split into shards,
`--id CELL-005 --id CELL-019` runs just those cells, as `RW_CELLS=CELL-005,CELL-019` does — §4), the function tests that
cover the files it changed (`--changed`). **An agent runs no full run. The full tier 1 + tier 2 runs once per task, at
its merge into the sprint's branch** (Ron, 2026-11-18: "1 full regression after each task") — so a break points at one
task. One more full run before the sprint's branch (`sprint-N`) goes to main, only if something was committed after the
last merge.

**A test waits for a condition, never a moment** (2026-11-18, sprint 7's post-mortem): a fixed sleep is a guess about how
fast this PC is today — too short on a loaded PC (a fail), too long on a quiet one (wasted time). Wait for the thing
itself: the element, the text, the color settled (`app.amber_look`), the file written — with a generous upper limit
that only a real failure reaches (the waits, one set in `rw.App`, and their one limit `rw.LIMIT_MS`: §4).

**At review, the proof is the merge's stamp** (TODO "Faster sprints", 2026-11-16; 2026-11-18): every run leaves a record
of the commit it ran on (§4) — `py tools/run_tests.py --stamp <commit>` says PROVEN only for a full tier 1 + tier 2 pass
on exactly that commit with nothing uncommitted (tier 3's latest run is shown beside them, for information — §4). NOT
PROVEN means the run is read (a failure, §7) or done — not taken on trust. `tools/merge_branches.py` makes the full run
part of the merge (2026-11-16): branches built in parallel are merged on a scratch branch, tier 1 + tier 2 run on the
merged result, and the target moves only when its stamp is PROVEN — two changes can merge cleanly and break together
(docs/design/SESSION-TOOLING.md). An agent's own report is its narrow tests' output; review reads it with the diff.

## 4. The library — layout, IDs, tags, the runner

- **Files:** `test/*.test.js` (function, Node), `test/ui/test_*.py` (screen, Playwright for Python), `relay/test-*.mjs`
  (relay). Shared fixtures in `test/fixtures/`.
- **Every test has a stable ID** in its name — `AREA-NNN` (e.g. `MERGE-012`, `DELKEY-003`, `TABS-001`): failures,
  TODO tasks and post-mortems can name a test, and an ID never changes when its wording does.
- **Every test file declares, in its header:**
  - `tags:` — its areas (e.g. `merge, import`) and its tier;
  - `covers:` — the source files it tests (e.g. `bookMerge.js, storage.js`).
  The `covers:` lines are the **one source** for "which tests does this change need?" — tier 1 picks its tests from
  them, and nothing else keeps a separate list.
- **The runner — one command, in Python** (`tools/run_tests.py`; Ron's scripts rule): `--tier 1|2|3|all`,
  `--tag <area>`, `--id <ID>`, `--changed` (the tests covering what changed). With no `--tier`: tier 1 — except `--id`
  and `--tag`, which look in every tier (2026-11-12: a screen test's ID said "No tests match"; RUN-025–029); `--changed`
  stays tier 1. One summary at the end; a failing screen test saves a screenshot of its page (the harness asks `rw.App`,
  2026-11-17 — the path printed under the failure: `screenshot: <path>`, in `%TEMP%\rw-test-artifacts[-<copy name>]`),
  and a failed file's whole output is kept (below). The commit hook calls it with `--changed`.
- **A failed file's WHOLE output is kept** (2026-11-17, TODO tooling item 9 — five one-time failures in one week, the
  last two unreadable: the runner printed only a failing file's filtered lines). Every failed file's output — stdout and
  stderr, every line — is saved beside the run's record, in a folder named as the record
  (`<git-path rw-test-results>\<record name>\<file>.txt`); its failure lines end with `full output: <path>`, the end of
  the run lists each again, and the record holds the path (`output`) and the screenshots the output named
  (`screenshots`). A failed file on the stamp's NOT PROVEN line names it too. Old outputs go with their old records (the
  newest 300 kept). Every run leaves a record since 2026-11-18 — a narrowed one on the quick shelf, its kept outputs beside it
  there (below). Tests: `RUN-072`, `073`.
- **The machine's or the browser's trouble (ENVIRONMENT) is told from a TEST failure — by the screen-test driver, where
  it's known** (2026-11-17; Ron: "Detect that is what it is, back off and slow down and repeat"). `test/ui/rw.py` raises
  `harness.EnvironmentTrouble` — or notes it with `harness.environment()` — when: our web server (serve.py) or our local
  relay didn't start; the browser didn't start; **the page never loaded** (the start screen still up after 180 s, or the
  page's load never finished) **and the page reported no error of its own** — with one, it's a test failure naming the
  error (ENV-002); the browser disconnected or a tab crashed; **a request to our own server failed for the machine's
  reasons** — short of network buffers or memory (`net::ERR_NO_BUFFER_SPACE`, `ERR_INSUFFICIENT_RESOURCES`,
  `ERR_OUT_OF_MEMORY`) on the way to our web server or local relay, or a refused / reset / empty connection to our web
  server (only to it: to the relay that may be the relay code under test). A request a test refuses on purpose
  (`ERR_FAILED`), one a page change cut short (`ERR_ABORTED`) and one to anywhere else never count. **And a library the
  page loads that failed to DOWNLOAD** (2026-11-17 — a lab run's start-up failed on "ReactDOM is not defined"): a script
  or stylesheet from a library host (`LIBRARY_HOSTS` — unpkg.com, cdnjs.cloudflare.com, cdn.jsdelivr.net,
  fonts.googleapis.com) whose request failed or timed out (any `net::` error but `ERR_ABORTED`, `ERR_FAILED`,
  `ERR_BLOCKED_BY_CLIENT`), whose host answered 5xx, or that came back **empty** (the only loss that reproduced the lab's
  case exactly: no failed request in the console at all) — and a start-up whose **only** errors are "`<Name>` is not
  defined" for a library whose script didn't arrive (`LIBRARY_GLOBALS`: React, ReactDOM, QRCode). One that downloaded and
  then threw is the app's (a test failure, its error named — and the start-up failure lists what each library download
  did). A 4xx is never the network's (a wrong address is ours). **The console check
  (`app.unexpected_console()`) reports such a network error as the machine's trouble, never as a test failure** (RENAME-006,
  2026-11-15). The harness (`test/ui/harness.py`) then decides the file's exit code: **3 — with a line
  `ENVIRONMENT FAILURE: <reason>` — when the trouble came before any test failed** (a failure after it counts as the
  trouble's); **1 when a test failed first** (it failed while the machine was fine) or there was no trouble; 0 when
  nothing failed (trouble that failed nothing is only noted: `! machine or browser trouble: …`). An assertion can never
  give 3. The code, the line and that rule (`exit_code`) live in one place, `tools/environment_trouble.py`, read by both
  sides. Tests: `ENV-001`–`007` (a real browser: a page that never loads → 3; one that never loads because it failed → 1;
  our server stopped mid-session → 3; a failure's screenshot; ReactDOM's script cut off → 3, answered empty → 3, loaded
  and threw → 1), `RUN-080`–`082`, `090`, `091`.
- **A test's own fixed wait running out is NOT the machine's trouble** (Ron, 2026-11-17 — it could hide a real hang).
  Waits are conditions with generous limits instead (§7). test_reset.py's Tools click gave up after Playwright's 30 s
  seven times in a day, always right after opening a second tab: **Chrome slows the tabs behind the one in front** —
  measured under a lab load, the tab behind took 8-44 s to answer anything and the click 122-222 s; brought to the front
  first, 0.1 s. So `rw.App`'s `menu()` and `reload()` bring the app's tab to the front first, as a person switches to
  it, and a test acting on another tab brings that one forward (`page.bring_to_front()`). test_reset.py waits for
  conditions only (the reset's own last line, the tab having drawn what it was given, the Welcome screen — shown only
  once the load is done), each under one limit (`LIMIT_MS` = the driver's 180 s); proven both ways under the same lab
  load (before: 2 of 2 failed at that click; after: passed), and RESET-003 still caught the bug's effect planted on
  purpose. **The waits — one set, in `rw.App`, under one limit** (sprint 8 replaced the screen tests' fixed sleeps;
  sprint 9, 2026-11-18, gathered the helpers it grew in three files into one place — Law 22): `app.wait_loaded()` — the
  library's load has finished after a reload (its folders set, or the critical box up; the start screen leaving means
  only that the app is drawn); `app.wait_console(pattern, since=n0)` — a console line came (`AFTER_CHECK`: the check
  after an Import or Restore has run, that operation's last step); `app.heard(pattern, n0)` — the same, but False
  instead of raising, so the checks after it still say what went wrong; `app.until(cond)` — any condition Python can
  ask, polled; `app.caught_up()` — the page has run every task it queued (a task-queue flush, NOT idle callbacks: after
  an Escape Chrome gave no idle time for 3–5 s); `app.settled(read_js)` — a reading that stays the same with the page
  caught up between; `app.toast(*words)` — a toast holding those words; `app.amber_look(words)` — a warning toast's
  look once it has reached amber; `app.held(text, words, ms)` — a toast still where it appeared `ms` after it was shown
  (a duration, timed on purpose, on the page's clock). **One limit for a step: `rw.LIMIT_MS`, 60 s** — every screen
  test's (it was 30 s in test_cells.py, 60 s in the two key files, 3–10 s at ~120 waits elsewhere). Generous: a step
  answers in well under a second, 2–5× slower on a loaded PC — and far under the runner's 10-minute limit for a whole
  file (below), so a wait that runs out is reported as the test failure it is, naming the step.
  The app opening or a load (a reload, a reset) has its own: `rw.APP_TIMEOUT_MS`, 180 s (test_reset.py, test_boot.py
  and three files' relay / restore / reset waits use it). A sleep that stays proves something does NOT happen (a
  window, measured from the right moment) and says so: `# timed on purpose: …`.
- **Heavy tier-1 files** (2026-11-17: the merge's full run failed a different timing test of test_run_tests.py twice
  under 4 tier-1 files at once). A tier-1 file whose header says
  **`heavy: yes`** (optionally `— why`; `heavy: no` or no line = light; anything else is a header problem) starts many
  processes of its own. It **holds one of the PC's test slots while it runs**, as a screen test does — so the PC's
  limit covers heavy work of both tiers — and `--list` marks it. Counted 2026-11-17 (each run alone, every process
  it started): `test_backlog_report.py` ~1,200 git processes one after another for ~2 min; `test_copies.py` ~400, up to
  9 at once; `test_merge_branches.py` ~350; `test_run_tests.py` ~300, up to 8 at once (sample runs in parallel, stand-in
  relays); `test_sync_remotes.py` ~220, up to 5 at once — the five marked. The next, `test_gate_check.py`, ~75 (2 at
  once); every other tier-1 file under 15. **Light tier-1 files run beside them, outside the slots, as before**: each of
  the `--jobs` workers takes the first file in order that may start now — a light one always, a slotted one only with
  room — so a light file never waits behind a slotted one. **Its machine trouble is rerun once, alone**, as a screen
  test's is, said loudly — only when the file itself says so (exit 3 and the marked line), never guessed. What a heavy
  file can tell reliably: **test_run_tests.py's stand-in relay wasn't
  ready within its time** — only when the stand-in's last try never reached its own ready line (each try leaves a note)
  AND the runner waited its whole time; if the stand-in said "Ready", whatever followed is the runner's — a failure
  (`standin_late`; RUN-016–020, 052, 057). The others have no time limits of their own: they only get slower. A light
  tier-1 file's exit 3 is a failure like any other. test_run_tests.py ends through `environment_trouble.tally` (its
  summary — a check the machine's trouble stopped counted apart, `N passed, M failed, K stopped by the machine's trouble`
  — the exit rule and the marked line), and `RUN-093` runs a stand-in that ends the same way through the real runner,
  the whole path end to end: exit 3 → said → rerun alone, passed → the summary's counts and the record. Tests:
  `RUN-077`, `087`–`090`, `093`.
- **Rerun once, ALONE — never silently** (2026-11-17): a screen-test file — or a heavy tier-1 file (above) — that exits 3
  with that line (both needed; a light tier-1 file and tier 3 never) is not reported yet; when every other file of the
  run is done, the runner waits 10 s, takes **every**
  test slot on the PC (in order — two runs doing it can't deadlock; no other run's screen test beside it either) and
  reruns it once. A file split into shards reruns only the shard that met the trouble. The summary says so loudly,
  every time:

      ! 1 file retried after the page never loaded — … — its first output: <path>
          test/ui/test_x.py — rerun alone: passed — the rerun's output: <path>

  and the file's own line ends `; rerun alone after <reason>`. The record notes it (`retried`: the reason, both outputs,
  how the rerun went). **Passed on its rerun, it counts as passed** — and the stamp says so under its tier, on a `·` line
  (`· test/ui/test_x.py was rerun alone after … — passed — its first output: <path>`), still PROVEN. **Its rerun meeting
  the machine's trouble AGAIN is NOT PROVEN — never a failure** (2026-11-18, TODO tooling 13.13 — Ron: "I think not
  proven"; it was a failure until then): `? test/ui/test_x.py  not proven — the machine was too busy (it met its trouble
  again on its rerun alone — one rerun a run) — <why>`, both outputs kept, the rerun's note `not proven — the machine's
  trouble again: <why>`. **One run never retries more than once**; across runs, a file that keeps being not proven is held
  (below). Any other failure of the rerun is a failure. **A test failure is never rerun.** More than 4 files meeting the trouble in one run
  aren't rerun (`MAX_RETRIES`: that many points at something broken) — **and each one past the 4 is NOT PROVEN, never a
  failure** (2026-11-18 lab, 12 of 16 CPUs kept busy by other programs: the fifth file past its limit,
  test_backlog_report.py, was reported `✗ … timed out after 281.747 s` — a slow-but-healthy test called broken). Its
  line starts `?`:

      ? test/x.py  not proven — the machine was too busy (5 files met its trouble this run; only 4 are rerun) — <why>
          full output: <path>

  its whole output is kept, the summary counts it apart — `Tests: 58 file(s) passed, 0 failed, 1 not proven (the
  machine's trouble)` — and says loudly, right under it, `! 5 files met the machine's or the browser's trouble this run
  — only 4 are rerun alone; that many points at something broken, not a passing hiccup — look at what else the PC is
  doing`, naming them. The record marks the file (`result: "not proven"`, `not_proven`: why) and the run (`result:
  "not proven"`). **The run's exit is 3** (the
  machine's trouble, `environment_trouble.EXIT_CODE`) when nothing failed — **a real failure still wins: 1**. Nothing
  treats it as a pass: the stamp is NOT PROVEN (the file named under its tier: `<file> not proven — the machine was
  too busy: <why> — 5 files met its trouble this run; only 4 are rerun — full output: <path>`), so the merge script
  doesn't land on it (and says `tier 1 not proven — the machine was too busy`, never "failed"); the commit hook's
  `--changed` refuses the commit (any exit but 0). A sharded file is failed if a shard failed, else not proven if a shard
  was. Tests: `RUN-095`–`097`, `MERGE-005`.
- **A file that can't be proven is HELD** (2026-11-18, TODO tooling 13.13 — Ron: "we don't want to go into an infinite
  try loop if a file is never going to run under current resources and loading … Give up after say 3 failures of same file
  and report it and await instruction from me"; the proposal approved the same day; `tools/held_tests.py`). Counted **per
  PC**, in this PC's test-state folder (`%LOCALAPPDATA%\ReaderWrangler-tests\held-tests.json`, or `RW_TEST_SLOTS_DIR`'s)
  — so the runs of every working copy and of every merge on this PC add up — over
  **full runs only**: a run narrowed by `--changed`, `--id`, `--tag` or `RW_CELLS` is passed over. For each file, the full
  runs in a row in which it met the machine's or the browser's trouble — `rerun alone` (passed on its rerun) or `not
  proven`; a full run that passed it the first time, or failed it (a test failure — a definite answer), ends its streak.
  - **2 in a row → said loudly** (TODO tooling 11.7; Ron: "it may truly need to run alone"), at the end of the run:

        ! test/ui/test_x.py met the machine's or the browser's trouble 2 full runs in a row on this PC — it may truly need
        to run alone (TESTING.md §7); not proven 3 runs in a row would hold it; its runs, newest first:
            2026-11-18 11:00 in s9-runner — the page never loaded — rerun alone: passed — first output: <path> — the rerun's: <path>
            2026-11-18 10:59 in ReaderWrangler — the page never loaded — rerun alone: passed — first output: <path> — …

  - **3 in a row NOT PROVEN → held** (a rerun alone that passed proved the file: it never counts toward a hold —
    `HOLD_ON`), said loudly with Ron's ways out and the 3 runs:

        ! test/ui/test_x.py couldn't be proven in 3 runs in a row on this PC — held for Ron's decision: later runs won't
        run it (each says 'held — not run', so none can be proven and nothing merges past it). Ron's ways out: py
        tools/run_tests.py --release-held test/ui/test_x.py  (try again — the hold and its streak cleared) · an 'alone:
        yes — <why>' line in its header (…; that lifts the hold too) · a 'skip: <TODO id> — <why>' line (set aside). Its
        runs, newest first: …

  - **Later runs don't run a held file** — every run, narrowed ones and the commit hook's too: `? test/ui/test_x.py  held —
    not run: it couldn't be proven in 3 runs in a row on this PC (held since …) — held for Ron's decision`, counted as not
    proven (`Tests: 25 file(s) passed, 0 failed, 1 not proven (the machine's trouble — 1 held, not run)`, exit 3), a loud
    `! held — not run: …` line with the ways out at the end, and in the record `result: "not proven"` with the hold — so
    the stamp is NOT PROVEN and the merge script lands nothing past it. That block IS the "await instruction"; in a
    sprint it goes to the review queue and its task parks. (A held file covering staged files also refuses the commit,
    as any not-proven file does.) `--list` shows it held.
  - **Ron's ways out:** `py tools/run_tests.py --release-held <file>` — try again: the hold and its streak cleared, runs
    nothing (a file that isn't held: said, with what is, exit 1); **`alone: yes — <why>`** in its header — run it alone
    every time: the file runs only while it holds EVERY test slot on the PC, after the others (its machine trouble then
    handled as anywhere: rerun once, alone; again → not proven); the why is required (`alone: no` or no line = beside the
    others; anything else is a header problem); a hold taken while it ran beside others is lifted by it, said (`the hold
    is lifted and its streak starts over`); or **`skip: <TODO id> — <why>`** (set aside, below).
  Tests: `RUN-074`–`078`, `092`, `098`–`101`.
- **How many at once, how long, and what each file cost** (sprint 10 replaced a number the runner chose and saved, a
  time limit learned from running averages, and a list of started processes — Law 23: they cost more than they saved):
  - **4 browsers at once, fixed.** A run runs 4 files at once (`--jobs N` for another number); each screen test or heavy
    file holds one of the first 4 of the PC's test slots, so every run on the PC together stays at 4 browsers.
    `--jobs N` or `RW_TEST_SLOTS=N` choose another number for one run. Nothing is learned or saved; each run says its
    number (`· browsers at once: 4 · 18.2 GB of memory free`) and records the free memory as evidence. Tests: `RUN-083`,
    `079`.
  - **A flat 10-minute limit.** A file (or shard) still running after 600 s (`TIME_LIMIT_S`) is stopped with everything
    it started and reported `✗ timed out after 600 s` — a failure, never rerun (`RUN-106`).
  - **Windows ends what a test started.** Each file (or shard) runs in a Windows job (`tools/job.py`) set to end every
    process in it when the job closes: when the file ends, and when the runner itself is stopped — a crash, a closed
    window. A process can't leave its job, so nothing a test starts can outlive it; nothing is listed or stopped by hand.
    The relay tests' local relay and each screen test's web server (`rw.App`) run in jobs of their own the same way.
    Tests: `JOB-004`–`007`.
  - **What each file cost, in its record** — for its whole process tree, exited processes included, beside its seconds
    (`measures`): `committed_peak_bytes` (the most private memory the tree held at once — RAM or page file, **not** RAM
    in use), `ram_peak_sampled_bytes` (the highest sum of the processes' private working sets, sampled about once a
    second — what the test adds to the PC's RAM; `ram_kind` says `private`, or `shared included` on an older Windows),
    `cpu_seconds`, `io_read_bytes` / `io_written_bytes` (files, pipes and network), `processes` (how many it started)
    and `left_running` (how many were still running when its own process ended — ended with its job). A sharded file
    adds CPU, I/O and processes over its shards and takes the largest shard's peaks; a file rerun alone keeps its first
    run's too (`first_measures`); the relay tests' relay has its own (`relay`). Not on Windows, or if the job can't be
    made: every measure `None`, and why — the test runs as before. Tests: `JOB-001`–`003`, `008`.
  - **Longest first**, by each file's time in this working copy's latest full-run record (a shard: its file's longest
    shard then, or its time split N ways); with none, 60 s for a screen test, 5 s for any other (`RUN-105`).
  - **This PC's test state** — the slot files and the held files — lives in **`%LOCALAPPDATA%\ReaderWrangler-tests`**
    (`test_slots.FOLDER`), not the temp folder, which Windows may clear (a held file's record would vanish with it).
    `RW_TEST_SLOTS_DIR` chooses another folder (recorded with the run; it doesn't narrow it); every run that should
    share the PC's limit must use the same folder. The runner's own self-tests set a throwaway one at their top. Tests:
    `JOB-009`, `RUN-085`.
  - **The repository's shared git settings are checked** before and after each run — not bare (`core.bare`), the commit
    checks on (`core.hooksPath`). Every working copy shares them; a test once set the repository bare through the commit
    hook's variables and git stopped working everywhere. A run that changed one says so loudly, quiet or not, with the
    command that puts it back (`!! THIS RUN CHANGED THE REPOSITORY'S GIT SETTING core.bare: false → true — … Put it
    back:  git config --file "…\.git\config" core.bare false`), and the record notes it. Test: `RUN-104`.
- **`--id` picks a file only where it names the ID as a test** (2026-11-16; it picked any file whose text held the ID —
  `--id CELL-005` also ran `test/test_run_tests.py`, ~25 s, where it is sample data, and `--id CELL-001`
  `test/gestureTable.test.js`, where a comment names it). Every file names a test by its ID as a whole quoted string,
  first in what follows: **the first argument of the call that runs it** — `test("ID", …)` / `t('ID', …)` (both
  harnesses), `differs_today("ID", …)`, `add("ID", …)` (test_cells.py), `row("ID", …)` / `check("ID", …)` (files with
  their own helper) — **or the first item of its row in a table**, `("ID", …)` (test_check_parse.py,
  test_message_codes.py, test_layout.py). A comment, a message or data naming it doesn't count. One lookup
  (`test_names` in the runner), used by `--id` and by its narrowing of a sharded file. A new test file keeps to it — a
  table of IDs puts each ID first in its row (test_layout.py, 2026-11-16). Checked against every file: for each tier-1
  file, the IDs found are exactly the IDs it prints (`test_run_tests.py` also names the sample tests it writes); for
  tier 2, exactly the quoted IDs each holds. `py tools/run_tests.py --id CELL-005 --list` → test_cells.py alone. Tests:
  `RUN-063`, `064`.
- **In parallel, under a machine-wide limit** (2026-11-16): tier 1 and tier 2 files run several at once — `--jobs N`
  (default 4; `--jobs 1` = one at a time), the longest first (above). **Every screen-test file — and every heavy tier-1
  file (above) — holds one of the PC's test slots while it runs** (`tools/test_slots.py`): a run uses the first 4 (its
  `--jobs N`: the first N; the PC has 6 — the most any run may use, and what a rerun alone holds), whatever working copy
  it's in (`RW_TEST_SLOTS` overrides — every run should use the same number). A slot is a file in this PC's test-state
  folder (above) held with an OS file lock, so a run that crashes or is stopped frees its slot by itself. A run waiting
  for one prints `· <file> waits for a test slot — the first 4 of the 6 on this PC (its browsers at once: 4) are in
  use` and who holds each (process id, folder, file, since when). Tier 3 stays one file at a time (its own local relay).
  Output: one line per file as it finishes, with its time; a failing file's details together, never interleaved; the
  same `Tests: N file(s) passed, M failed` line at the end. Before the screen tests start, the runner builds `dist/`
  once — otherwise each test's own serve.py would rebuild the same stale files at the same time.
- **One file split across processes — `shards: N`** (2026-11-16): `test/ui/test_cells.py` alone set tier 2's time
  (~5½ min, the 24 other files finishing alongside it). A file whose header says `shards: N` answers `--list-cells` with
  its cell IDs (one a line, nothing started) and runs only the cells named in `RW_CELLS`; the runner runs it as N
  processes at once — every Nth cell each — **each holding its own test slot**. It is still one file: passed only if
  every shard passed, one line with the counts summed (`… — 3 shards`, and each shard's time), a failing shard's lines
  together under it with its `RW_CELLS=…` to rerun just that shard, one entry in the record (each shard's cells, time and
  result inside it) — so `--stamp` judges it as one file. A file that can't list its cells fails loud; more shards than
  cells → one process per cell; `RW_CELLS` already set (a narrow run) → one process, as asked. **`--id` naming cells of
  a sharded file** (2026-11-16; it ran the whole file before) → one process with `RW_CELLS` = exactly those cells, in the
  file's order — `py tools/run_tests.py --id TOAST-006` runs that one cell (and CELL-058, the console check every
  process of test_cells.py runs); `--list` shows `· only TOAST-006 (--id), one process`. `--id` picks the file as it
  picks every file — where it names the ID as a test (above); a sharded file naming the ID as a test that is no cell of
  it (CELL-058, the console check) is left out, with a line saying so; one naming it only in a comment isn't picked at
  all. With `RW_CELLS` already set, `--id` leaves the file's cells as given.
  A sharded file's cells must not depend on each other (test_cells: each cell restores the fixture). Tests:
  `RUN-054`–`056`, `060`–`062`, `064`.
  Isolation (checked 2026-11-16): each screen-test file has its own serve.py on its own free port (in a Windows job of
  its own, above) — and checks the port
  is served by ITS server (a process in that job), trying another if a parallel file's server took it in between — its own
  throwaway browser profile, its own local relay (free ports, a throwaway store) when it uses one, and files only in
  folders of its own (`tempfile.mkdtemp`); screenshot names are distinct per file. **No test process sees git's own
  variables** (2026-11-18): every process the runner starts for a test file — the file and its `--list-cells` — gets the
  runner's environment WITHOUT any `GIT_*` variable (`test_env` in the runner). Under the commit hook git sets
  `GIT_DIR`, `GIT_INDEX_FILE`… to the REAL repository; that day a test run there set `core.bare = true` in the shared
  `.git/config`, and every working copy failed "must be run in a work tree" for 13 minutes. RUN-044 had left it to each
  test file; the runner is the chokepoint now. Test: `RUN-103`.
- **Working copies** (`tools/copies.py`, 2026-11-16; its own clone since 2026-11-19): a folder beside the main folder, with `.venv` and the
  `node_modules` folders linked in from the main folder — every tier runs there as here, with the copy's own `dist/`, its
  own run records (so its own stamp), and its own screenshots folder: `%TEMP%\rw-test-artifacts-<copy name>` (or
  `RW_TEST_ARTIFACTS-<copy name>`), so two copies running the same file don't overwrite each other's. The machine-wide
  test slots are shared by every copy. Details: docs/design/SESSION-TOOLING.md.
- **Results stamped with their commit** (2026-11-16): every run except `--list` leaves a record (the commit hook's
  `--changed` too, since 2026-11-18 — below) — the commit it ran on (and again at the end: a commit made during the run is caught), what was
  uncommitted before and after (changed tracked files, and untracked files git doesn't ignore), what ran (tier, `--id`,
  `--tag`, `--release`, jobs), **the environment variables that change a run, each with its value** (`RUN_ENV` in the
  runner — found by searching the tests, their helpers and the runner for `os.environ` / `process.env`; a new one is
  added there), each file's result, counts and time, start and end, the overall result. Kept OUTSIDE the
  working tree, per working copy: `git rev-parse --git-path rw-test-results` (`.git/rw-test-results` here and in a clone
  copy; an older worktree copy has its own, under `.git/worktrees/<name>/`). The newest 300 are kept.
  **Every run is recorded — a narrowed one on the quick shelf** (2026-11-18; Ron: "Absolutely record them. Why would you
  not???" — the commit hook's `--changed` runs left none, so an agent's own test time landed in "everything else" in a
  copy's time report, TODO tooling 13.1): a run narrowed by `--changed`, `--id`, `--tag` or a narrowing variable writes its
  record (and its failed files' outputs) in **`rw-test-results\quick\`** (`QUICK_SHELF`), which keeps its own newest 300
  (`KEEP_QUICK`) — so quick runs never push the full runs' records out. **The full-run logic never reads it**:
  `read_records` reads only its folder's own `.json` files — the stamp and the longest-first estimates (`latest_times`)
  see the full runs alone, and the held streak isn't read from records at all (per PC, full runs only — above). A
  `--changed` record also says `ran.changed: true`, and `narrowed_by` names it (`--changed`), so it could never count as a
  full run wherever it's read. A narrowed run's NOT PROVEN line on the stamp ("its latest tier 2 run … was narrowed by
  --id …") is gone with it: the stamp now says only `no full tier 2 run recorded on this commit`. It costs the commit hook
  about 0.3 s (the commit and git status, before and after). `tools/copies.py` counts the shelf in a copy's time report,
  labelled `quick` (COPY-010). Tests: `RUN-042`, `059`, `060`, `102`.
  `py tools/run_tests.py --stamp [<commit>]` (default HEAD) runs nothing; it prints **PROVEN** (exit 0) only if tier 1
  AND tier 2 each ran in full on exactly that commit (`--tier 1` and `--tier 2`, or `--tier all`; a run narrowed by
  `--id` / `--tag` doesn't count, nor one with a file of that tier set aside — below), every file passed (a file NOT
  PROVEN — the machine's trouble past the reruns, above — never did), nothing
  skipped, nothing uncommitted — the LATEST run of each tier counts, so a later failure isn't outvoted by an earlier
  pass. Otherwise **NOT PROVEN**, with why (exit 1). **Tier 3 is shown too** (2026-11-16: after a `--tier all --release`
  run the stamp showed only tiers 1 and 2): one line for tier 3's latest run on that commit — `· tier 3: passed` /
  `failed` (each failing file, or the local relay's problem, under it) / `not run` — **information only**: PROVEN still
  means tiers 1 and 2 (tier 3 needs a relay and isn't part of every review), so a release run's stamp shows all three:

      Test results for 3f2a9c1d7e40 (7.31.0: release stamps …)  — records: …\.git\rw-test-results
        ✓ tier 1: 29 of 29 file(s) passed — run 2026-11-16 14:02:11 → 14:09:40 (--tier all)
        ✓ tier 2: 26 of 26 file(s) passed — run 2026-11-16 14:02:11 → 14:09:40 (--tier all)
        · tier 3: passed — 2 of 2 file(s) passed — run 2026-11-16 14:02:11 → 14:09:40 (--tier all --release) — information only — the stamp proves tiers 1 and 2
      PROVEN — tier 1 and tier 2 passed in full on exactly this commit, with nothing uncommitted.

  The tier 3 line starts with `·`, never `✗` — `tools/copies.py` lists a NOT PROVEN stamp's `✗` lines as its why.
  **A commit that changes only files the app doesn't use is proven by the proven commit before it** (Ron, 2026-12-30:
  "If it doesn't affect the app, we don't need to run a test after changing it") — `app_unused()`: TODO.md, CLAUDE.md,
  `docs/`, `post-mortems/`; never a page, a script, a test, the CHANGELOG or the README (site pages show those two). The
  stamp walks back (first parent, at most 50 commits) to the newest proven commit whose difference holds only such
  files, and says so on its first line: `✓ proved by <commit>: since then only files the app doesn't use changed — …`.
  The tier 1 tests that read those files (the TODO's shape, the How-we-work rules, the Glossary) name them in their
  covers line, so they still run at the commit (`--changed`). Tests: `RUN-107`, `RUN-108`.
  Tests: `RUN-070`, `071`.
  **A narrowing variable counts like `--id`** (2026-11-16: a run with `RW_CELLS` set ran a few cells and the stamp said
  PROVEN): `RW_CELLS` (test_cells.py runs only the cells it names) makes the whole run narrowed — it counts for neither
  tier, and NOT PROVEN names it with its value; the run itself says so at its end. (`RW_CELLS` the runner sets itself —
  a shard's share, or the cells `--id` named — goes only to that file's process, never in the record's variables: an
  `--id` run is already narrowed by `--id`, RUN-060.) The others are recorded and shown on
  the stamp's line but don't narrow — every test still runs: `RW_HEADED` (the browser shown, slowed), `RW_BROWSER`
  (chrome or msedge), `RW_TEST_ARTIFACTS` (where screenshots go), `RW_TEST_SLOTS` (the PC's slots, and this run's
  browsers at once), `RW_TEST_SLOTS_DIR` (the folder of this PC's test state),
  `RELAY_URL` (tier 3's relay; tier 3 isn't part of the stamp's verdict). Records written before this have no variables and are read as full
  runs.
  Tests: `RUN-035`–`051`, `058`, `059`.
- **Tier 3 brings its own relay** (`tools/local_relay.py`, 2026-11-12): with no `--relay-url`, the runner starts
  relay-worker.js in wrangler's local emulator (`wrangler dev --env dev --local`) on a free port with an empty,
  throwaway store, waits for its "Ready on" line (60 s, else it fails with the end of wrangler's output), runs the relay
  files against it, then stops every process in its job (the whole tree, by the job's handle) and **checks**: each one
  gone, both its ports no longer listening. Anything left fails the run. `--relay-url <address>` runs against a relay
  you started instead (no start, no stop). Never the dev or production relay by default. **The screen tests' relay is
  the same one** (`App(relay=True)` — Law 22). **"Ready" is proven against its own processes:** its ready line must
  name its port and only processes in its job may listen there — with files in parallel another run's relay could
  answer for it. Anything else on its port is not its own: left alone, and the relay starts again on new ports (3 tries),
  as it does when wrangler stops before it's ready (what a taken port does to wrangler). A child that outlived its own
  parent is still in the job, so it is still the relay's — and ended with it. What the relay cost is in the run's
  record (`relay`). Tests: `RUN-016`–`021`, `052`, `053`, `057`.
- **`--release` — skipped is not passed** (2026-11-12; 7.28.0: "31 passed, 2 skipped" read as a pass): with it, any
  file that didn't run fails the run, each named with why. One function decides a skip (`skip_reason` in the runner);
  nothing skips today — tier 3 brings its own relay, and a missing tool fails loud — so this guards any skip added later.
  **And a test still marked "differs today" fails a release run** (7.30.0, sprint 4): `differs_today` (test/ui/harness.py)
  marks a decided behavior that isn't built yet — expected while building, never in a release. The run names each such
  test and its file (`RUN-033`, `034`). **And so does a file set aside** (below).
- **A test file set aside on purpose — `skip: <TODO id> — why`** (2026-11-16; Ron, 2026-11-12: "a good idea, used
  judiciously"): §7 says a flaky test is fixed — or set aside, with a TODO — the same day; this is how the runner
  understands "set aside". A header line beside `tags:` / `covers:` / `shards:`:

      # skip: 20261116-0900 — fails one time in ten (the File menu not found); set aside until fixed

  The runner doesn't run the file and says so plainly at the end of every run — the commit hook's too:
  `Tests: 30 file(s) passed, 0 failed, 1 set aside` then `set aside: test/ui/test_x.py — 20261116-0900 — why`
  (`--list`: `- tier 2  set aside: …`). **The TODO id must be a task in TODO.md** (the id on the line under its header,
  read by tools/backlog_report.py's reader) — the task that fixes it; a `skip:` line naming no task, or without both the
  id and the why, is a header problem: the file fails, loud. **A `--release` run refuses** while any file is set aside,
  naming each with its TODO id — a set-aside test blocks the next release until it's fixed and its `skip:` line is
  gone. **The stamp counts the run as not a full run of that file's tier** — NOT PROVEN, naming the file and its task
  (`its latest tier 2 run … was narrowed by set aside: test/ui/test_x.py (TODO 20261116-0900 — why)`); the other tier
  is judged on its own. Without `--release` the run itself passes. Tests: `RUN-065`–`070`.
- **The project's own Python for screen tests** (Ron, 2026-11-04): Playwright lives in a venv at the repo root
  (`.venv/`, ignored by git), pinned in `requirements-dev.txt` — set up once with `py -m venv .venv` then
  `.venv\Scripts\pip install -r requirements-dev.txt`. The runner starts tier-2 files with that Python and fails loud
  with that command if it's missing; tier 1 and the commit hook need no venv. Playwright drives the **installed Chrome**
  (`channel="chrome"`; Edge until 2026-11-06 — `RW_BROWSER=msedge` still runs it), so no browser download. Scrollbars are
  shown (Playwright hides them in a hidden browser by default, which hid a covered scrollbar); `App(zoom=, size=)`
  emulates browser zoom and window size. Claude's ad-hoc looks use Playwright's command-line tool through
  `npx @playwright/cli@<exact version>` — nothing installed system-wide.

## 5. Test data — three kinds

1. **A small, frozen, made-up library** (`test/fixtures/`, committed — no personal data). Built **on purpose to hold
   the awkward cases**: an omnibus at several positions, a sample and a loan of a wishlisted book, books in the Trash,
   deep and pinned folders, a book in no folder, a Book List with repeats, Amazon tags and your own tags, a book with no
   description. **Exact checks run against this.** It grows as tests need new cases.
2. **The demo library** (`readerwrangler-demo-library-ORGANIZED.json`, 118 books, and its unorganized twin with 119 —
   already public, keys removed by Ron on purpose): real Amazon-shaped data at a realistic small size — for tests that
   need believable books without the awkward cases spelled out.
3. **Ron's real library at scale** — `large-sample-private.json.gz` in the **private** repo's `test/` folder
   (3,270 books, from his 2026-11-04 backup; Cloud Sync Key removed and verified; compressed). For scale and speed —
   load time, drag with thousands of covers, "does it hold up" — not exact answers. **Committed in the private repo so
   it's backed up** (Ron): a test tied to that exact data set can always get it back, and made-up sets holding anything
   personal live there too (its README has the rules). The test loader refuses any file that still carries a key.

**The relay's stored data** (Ron, 2026-11-12 — review queue Q-021): every relay test run starts from a **fresh, empty
store, thrown away afterwards** (tier 3's own local relay, `tools/local_relay.py`), so a test never depends on what an
earlier run left — or it isn't repeatable. A test that NEEDS history (a mailbox with old runs, a channel mid-change) gets
it from a **frozen, labelled snapshot**: built once on purpose, saved as `relay/.wrangler/state-<what it holds>` (a
meaningful label, not a number), with an index listing each snapshot and what it's for; a run COPIES it into place, so
the frozen copy is always there for the next run. None exists yet — the first test that needs one makes it.

Screen tests never use Amazon's pages and never Ron's real cloud library: the test app has no Cloud Sync (or a
throwaway test channel on a local relay). Whatever the driver shows Claude goes to Anthropic — so the demo-style
fixture, never anything sensitive on screen.

## 6. The per-task routine

1. **A bug fix starts with a failing test** that reproduces the bug — then the fix makes it pass. (The utilities
   project's Law 18: reproduce with real input before explaining.)
2. **A feature's tests are its acceptance criteria**, written with it — the task's "What you'd get" made checkable.
   **A test that passes on its very first run is shown it can fail** — feed its check a deliberate problem (a wrong
   expected value, an injected error) and see it refuse — or it may be checking nothing (2026-11-04: APP-001–004's
   detectors were each shown a wrong count, a console error, a relay request and a crash). **For a fix's test, that
   means failing under its own bug** — remove the fix, or make the bug happen — since a wrong expected value proves
   only the assertion. **A test checks its own setup** before the outcome, and asserts after the screen settles, not
   when the call returns (7.26.0: DIAG-008's planted line was overwritten before it was read; IMPORT-004 passed with
   the fix removed; the Import tests checked "no repair" before the second check had run).
3. **At the task's end:**
   - **promote** its tests into the library (almost always — a test that passed once costs nothing to keep); a test
     left out says why;
   - **gaps** found next to it (things the task touched that nothing tests) — **finish the class** while you're in the
     area if it's cheap (the question is "are the remaining rows cheap now?", not a percentage); **file it as a TODO**
     if it's its own project (new fixtures, real time).
4. **The mechanisms (not memory):**
   - each task in work gets a short **Tests** section — the IDs it added, and gaps filed;
   - the **release checklist** asks "every task in this release: tests promoted, gaps filed?";
   - the **post-mortem** asks which bug of the release no test would have caught — and that test is written.

## 7. Trust — the flakiness rules

A test that fails sometimes teaches everyone to ignore failures (Law 12: an alarm on the normal path is noise). So:
- **fixed data** (§5.1) and **a fixed clock** where dates matter (the "today / yesterday" labels);
- **wait for conditions, never fixed sleeps** ("the toast appeared", not "wait 2 seconds") — **under generous limits**:
  a limit only matters when something's wrong, and a busy machine is no hang (2026-11-17, test_reset.py; §4). A test's
  own wait running out is a test failure, never the machine's trouble — it could hide a real hang. **Act on the tab in
  front**: with two tabs open, Chrome slows the one behind (§4) — bring a tab forward before acting on it, as a person
  switches tabs. The one exception is a wait the test can prove was the machine's: test_run_tests.py's stand-in relay
  (`standin_late`, §4) and its pair of files that must run together (RUN-049, 2026-11-18 — it waited a fixed 20 s for
  its partner; now each waits for the other's mark, up to 180 s): a partner the runner started with it that never
  reached its mark in that time is the machine's (`partner_late` — the check is stopped, the file exits 3 and is rerun
  alone); a pair the runner ran one after the other is a failure (RUN-094);
- **a fresh browser profile** for each run; what a test started runs in its job and is stopped by the job's handle,
  never by a name (Law 5) — **and checked stopped** (each process gone, its port free: Law 12, 7.28.0);
- **a flaky test is fixed — or set aside, with a TODO — the same day.** Never tolerated, never "just re-run it". Set
  aside = a `skip: <TODO id> — why` line in the file's header (§4): every run then says so, and the next release is
  blocked until it's fixed.
- **A failing test is read first, not fixed first** (Law 3, 7.25.0): it may be the protection working.
- **A one-time failure — how it's handled now** (2026-11-17, TODO tooling item 9; §4): it is **kept** (the failed file's
  whole output beside the run's record, and its screenshot — `full output: <path>`), **read** before anything else, and
  **rerun only if it is the machine's or the browser's trouble** — which the screen-test driver itself recognizes and
  (or a heavy tier-1 file, for its own stand-ins — §4) says with exit 3, never a guess at the output afterwards: once,
  alone, after a wait, said loudly in the summary and
  noted in the record and on the stamp (`1 file retried after <reason> — its first output: <path>`). That rerun is the
  machine's hiccup being waited out, not "just re-run it": a TEST failure is never rerun — it is read, and fixed or set
  aside the same day. **Its rerun meeting the trouble again is NOT PROVEN, not a failure** — one run never retries more
  than once (2026-11-18). A file rerun after the trouble that keeps coming back is a flaky environment to look into — the
  first outputs say what happened — or a file that truly needs to run alone: **2 full runs in a row on this PC and the
  run says so, loudly**, with each run's kept outputs; **not proven 3 full runs in a row on this PC and it is HELD** —
  later runs don't run it ("held — not run", not proven) until Ron decides: `--release-held` (try again), `alone: yes —
  <why>` (run it alone every time) or `skip:` (§4).
- **A file still running after 10 minutes is a hang — a failure** (`✗ timed out after 600 s`), stopped with everything
  it started, read as any failure (§4).
- **"Not proven" is the machine's trouble, not a failure — and not a pass** (2026-11-18 lab; §4): when more files meet
  the machine's or the browser's trouble in one run than are rerun (4), each one past that is reported `? <file>  not
  proven — the machine was too busy (N files met its trouble this run; only 4 are rerun) — <why>`, counted apart in
  the summary (`…, 0 failed, 2 not proven (the machine's trouble)`), its whole output kept; the run exits 3 (1 if a test
  also failed). Read it as the PC, not the test: look at what else the PC was doing (the loud `! N files met …` line
  says that many points at something broken), then run again when it's quieter — a not-proven file is never fixed as
  a failing test, and never counted as passed: the stamp stays NOT PROVEN and the merge script won't land on it. The
  same holds for a file whose rerun alone met the trouble again (`… (it met its trouble again on its rerun alone — one
  rerun a run) …`) — and for a HELD file (`held — not run`): not proven 3 full runs in a row on this PC, it waits for
  Ron's decision (§4).

## 8. What stays manual (a short list per release)

- **Amazon's live pages** — the fetchers against the real site (fetcher *logic* can be tested against saved pages kept
  privately; the live run stays a release step).
- **Taste** — how it looks and reads.
- **A real phone** (Android, and an iPhone — Ron has access to one) until device testing is automated.

### 8.1 Testing on a real phone — what it can reach (read before writing phone test steps)

_Ron, 2026-12-01 (7.31.5 post-mortem): three rounds of phone steps failed on facts the code already held. Look them up
here, not from memory._

1. **Test a phone on the dev site:** `https://ron-l.github.io/readerwranglerdev/readerwrangler.html`. It is https, the
   sync servers allow it, and it uses the **dev** server by itself. An alpha gets there by **squashing onto main and
   pushing main to dev** — never a branch pushed over dev's `main` (undoing that needs a force-push). Prod is
   untouched until "push to prod".
2. **The PC's home-network address (`http://192.168.x.x:8000`) can't test sync,** for three reasons:
   - **Not a secure page:** the browser offers the encryption (`crypto.subtle`) and the camera (QR pairing) only on
     https or `localhost`. Chrome's `chrome://flags` → "Insecure origins treated as secure" can list the address to get
     both.
   - **Not on the sync servers' allowed list** (`relay/wrangler.toml` `ALLOWED_ORIGINS`: www.amazon.com,
     readerwrangler.com, ron-l.github.io, `http://localhost:8000`) — every request is refused ("Failed to fetch" →
     "Couldn't reach the cloud"), flag or not.
   - **The production server:** a local copy uses the dev server only when it runs the dev code set — `serve.py` answers
     `codeset.js` from the folder's remotes (a readerwranglerdev remote → dev), and the phone asks
     `cloudServerFor(codeSet())` (copy-rules.js) like the computer (7.41.0; it was contributor mode, set per address).
   It's fine for looks and layout with nothing to sync.
3. **Check the build first:** ⋮ → **Copy diagnostics** names it ("Phone app 1.12.3-alpha.2"). Scripts are cached up to
   10 minutes and the page's version only moves at release, so a phone can run the previous alpha for a while.
4. **"No connection" can't be shown on a real phone:** the app keeps no offline copy of its page, so with no connection
   a reload fails before the app starts. The "Couldn't reach the cloud" states are proven by
   `test/ui/test_phone_start.py`. (No connection means airplane mode **and** Wi-Fi off — airplane mode can leave Wi-Fi
   on.)
5. **Typing an address:** Chrome may turn `http://` into `https://` when you edit it — check the start of the address.

## 9. Where it starts

- **Before 2026-11-04:** five function-test files (~87 checks), each run by hand with `node test/<file>`, each with its
  own copy of a `test()` helper whose first failure stopped the file; the two relay scripts; nothing ran on commit.
- **Built 2026-11-04 (branch `feature/carry-over`):** the parse check (`PARSE-001`–`010`); **`test/harness.js`** — the one
  shared helper (stable IDs, a failure is counted and the file carries on); the five files moved onto it with headers
  and IDs (`BFIELD-`, `MERGE-`, `DATE-`, `ORG-`, `OVERLAY-`); **`tools/run_tests.py`** (`RUN-001`–`013`); headers on the
  relay scripts (tier 3 — skipped unless `--relay-url` names a relay: `test-phase1.mjs` defaults to the dev relay
  otherwise); **the commit hook runs tier 1 for what changed** (pre-commit step 7). 9 files, ~110 checks.
- **Step 2 of the order of work** ("Carry over the utilities project's improvements…") builds:
  1. ✅ the parse check (tier 1);
  2. ✅ `tools/run_tests.py` with tiers, tags, IDs and `--changed`; the existing files get `tags:` / `covers:` headers and
     IDs; the commit hook runs `--changed`;
  3. ✅ the browser driver (Playwright for Python + Edge) and the small fixture library's first version — `test/ui/rw.py`
     (the shared setup: serve.py on a free port, a fresh Edge profile, Restore through the real menu, console / crash /
     relay-and-Amazon request detectors, GoatCounter answered empty, and `hover()` / `click_reachable()` — the real
     pointer, refusing a covered or zero-size target and naming the cover: PRINCIPLES Law 8), `test/ui/harness.py`, the fixture
     (`test/fixtures/make-small-fixture.js` → `small-fixture.json`: 23 books, every ownership kind), and
     `APP-001`–`004` (the app opens cleanly; the fixture restores; every left-pane count; still clean after) and
     `DRV-001`–`003` (the driver's own reachability checks). ~50 s a
     run today — the in-browser compile; the precompile cuts it;
  4. the first screen tests — from anomaly reporting and the Delete key fix (step 4), each starting from a failing test.
- **Built 2026-11-05 (branch `feature/logging`):** **Cloud Sync in screen tests** — `App(relay=True)` starts a **local
  relay** (since 2026-11-16 the runner's own `tools/local_relay.py` — one launcher, Law 22; it was `rw.LocalRelay`:
  Cloudflare's own emulator, `wrangler dev --local`, running relay-worker.js with an empty
  store made for the run and deleted after; the test page's address allowed for that run only, wrangler.toml untouched;
  stopped by its exact process tree), points the app at it and gives the fresh profile a made-up test channel (planted at
  run time — never in a data file). `app.upload_fetch(items)` sends books as the library fetcher does;
  `app.import_from_relay()` runs File → Import from Relay. First use: `IMPORT-001`–`005`
  (`test/ui/test_import_from_relay.py`), whose `IMPORT-004` reproduces the Import's false "repair" (LOGGING.md F5)
  before its fix. Adds ~5 s to a run. Known noise gained one entry: a new, empty channel's two "not found" answers.
- **Built 2026-11-12 (branch `tooling/relay-tests-own-relay`):** tier 3 starts and stops its own local relay
  (`tools/local_relay.py`; §4) — no more skipping without `--relay-url`, and no more hand-stopped relays: on 2026-11-11
  ending the shell that started one left workerd and three node processes serving its port (7.28.0 post-mortem).
  `RUN-016`–`021` prove it with a stand-in relay: the files get its address; the relay AND its child are gone after and
  the port free; one that never says "ready" fails loud and is stopped; a child that escaped the tree and still holds
  the port is named by id; `--relay-url` still starts nothing; the real command is wrangler's local emulator.
- **Built 2026-11-12 (branch `tooling/release-fails-on-skip`):** `--release` (§4) — a skipped file fails a release
  run; `RUN-022`–`024` (fails it naming file and why; without the flag a skip still passes, as before; with nothing
  skipped the flag passes).
- **Built 2026-11-16 (branch `feature/faster-sprints`, TODO "Faster sprints" items 1–2):** screen tests in parallel under
  a machine-wide limit, and every run's record with its commit (`--stamp`) — §3, §4. Tier 2 went from 594 s (one at a
  time) to ~295 s; it is now as long as its longest file, `test_cells.py` (129 cells, ~250–295 s) — splitting that file's
  cells across processes is the next step. Tier 1: 119 s → ~90 s, likewise its longest file (`test_backlog_report.py`).
- **Built 2026-11-17 (branch `tooling/failed-output-graceful`, TODO tooling item 9):** a failed file's whole output kept;
  the machine's or the browser's trouble told from a test failure by the driver (exit 3) and rerun once, alone; fewer
  browsers when memory is low — §4, §7. `tools/environment_trouble.py`; `test/ui/test_environment.py` (ENV-001–004);
  RUN-072–082.
- **Built 2026-11-17 (branch `tooling/adaptive-browsers`, sprint 7):** the runner chooses how many browsers to run at
  once by itself, 1 to 6, saved per PC — halved at once on the machine's trouble, one more after a clean full run, back
  down when one more gained nothing (§4); the fixed low-memory rule removed; the PC's slots 4 → 6.
  `tools/browser_level.py`; `test/test_browser_level.py` (LEVEL-001–016); RUN-079 (reworded), 083, 084.
- **Built 2026-11-17 (branch `tooling/tier1-load`, sprint 7):** heavy tier-1 files hold a test slot within the browsers'
  level and back it off on their machine trouble (`heavy: yes`; five files marked); a light tier-1 file never waits
  behind a slotted one; test_run_tests.py tells a late stand-in relay (the machine's) from the runner's failure; a
  library script that failed to download is the network's trouble; test_reset.py's waits are conditions, on the tab in
  front — §4, §7. RUN-087–091, ENV-005–007, LEVEL-022.
- **Built 2026-11-18 (branch `tooling/measure-tests`, sprint 8):** what each test costs, measured per unit for its whole
  process tree (a Windows job object) — memory committed, RAM private (sampled), CPU, I/O — in each run's record, averaged per PC
  (RFC 6298) by full passing runs only, and shown by `--costs` — §4. `tools/test_costs.py`; `test/test_test_costs.py`
  (COST-001–013). Measuring only; scheduling unchanged.
- **Built 2026-11-18 (branch `tooling/one-starter`, sprint 9):** one starter for every process our tools start
  (`tools/starter.py` — the screen tests' web server moved onto it), a list of every process it started kept until each
  is confirmed gone, leftovers shown loudly at a run's start and end with a `NEEDS YOUR ATTENTION:` line; what a test unit
  leaves running stopped by its job; the relay tests' relay measured — §4. `test/test_starter.py` (START-001–013);
  COST-024 (a run narrowed by `--id` with a screen test no longer teaches the averages).
- **Removed 2026-11-19 (sprint 10, after an outside review — Law 23):** the browsers-at-once level (4, fixed, instead),
  the running averages, `--costs` and the stuck limits learned from them (a flat 10 minutes instead), the starter's list
  of started processes and its banners (Windows ends what a test started: a job with kill-on-close, `tools/job.py`), and
  the joined-line commit check. Kept: the measures in each run's record, the rerun once alone, held files, the kept
  output, the stamp, parallel runs. The per-PC test state moved to `%LOCALAPPDATA%\ReaderWrangler-tests`; the runner
  checks the repository's shared git settings before and after each run. `test/test_job.py` (JOB-001–009); RUN-083,
  104–106.
- From then on, every task follows §6.
