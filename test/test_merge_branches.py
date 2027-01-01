# Tests for tools/merge_branches.py — task branches merged into main-prime by a script.
# tags: merge-branches, tooling, tier 1
# covers: tools/merge_branches.py, tools/copies.py, tools/code_set.py, git-hooks/check-toc.js
# heavy: yes — ~350 processes a run: real git merges in throwaway repositories, the stand-in tools (counted 2026-11-17)
# Run: python test/test_merge_branches.py
#
# TODO "Faster sprints", item 4 (2026-11-16). Each test builds a throwaway repository with real git: the real
# tools/merge_branches.py, and stand-ins for the tools it calls — build.py (dist/ = the source with a header),
# message_codes.py (the table from log("CODE") calls), run_tests.py (records each tier's run on the commit; --stamp is
# PROVEN only when tiers 1 and 2 both ran on HEAD with nothing uncommitted).
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, remove_tree, said_nothing, test, wait_until   # noqa: E402

MERGE = os.path.join(ROOT, "tools", "merge_branches.py")
COPIES = os.path.join(ROOT, "tools", "copies.py")      # the merge fetches a branch from a working copy (MERGE-006)
CODE_SET = os.path.join(ROOT, "tools", "code_set.py")  # …and copies.py loads the code-set rule beside it
# git's own variables (GIT_DIR, GIT_INDEX_FILE…) point every git command at THIS repository while the commit hook runs
# (RUN-044) — everything here runs without them.
CLEAN_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}

BUILD = '''import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for name in ("readerwrangler.js", "mobile.js"):
    text = open(os.path.join(ROOT, name), encoding="utf-8").read()
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    open(os.path.join(ROOT, "dist", name), "w", encoding="utf-8", newline="\\n").write("// built\\n" + text)
'''
CODES = '''import os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = []
for name in sorted(os.listdir(ROOT)):
    if name.endswith(".js"):
        for code in re.findall(r'log\\("([A-Z]+-\\d+)"', open(os.path.join(ROOT, name), encoding="utf-8").read()):
            rows.append(f"| {code} | {name} |")
os.makedirs(os.path.join(ROOT, "docs", "design"), exist_ok=True)
open(os.path.join(ROOT, "docs", "design", "MESSAGE-CODES.md"), "w", encoding="utf-8", newline="\\n").write(
    "# Codes\\n\\n| Code | File |\\n|---|---|\\n" + "".join(r + "\\n" for r in sorted(rows)))
'''
RUNNER = '''import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()
log = os.path.join(ROOT, git("rev-parse", "--git-path", "stub-runs"))
head, clean = git("rev-parse", "HEAD"), git("status", "--porcelain") == ""
if "--stamp" in sys.argv:
    runs = open(log).read().split() if os.path.exists(log) else []
    ok = all(f"{t}:{head}:clean" in runs for t in ("1", "2"))
    print(("PROVEN" if ok else "NOT PROVEN") + f" — stand-in stamp for {head[:12]}")
    sys.exit(0 if ok else 1)
tier = sys.argv[sys.argv.index("--tier") + 1]
mode = os.environ.get("RW_STUB_FAIL")      # "1": a test fails; "3": none fails, one is NOT PROVEN (the machine's trouble)
failing = mode in ("1", "3")
open(log, "a").write(f"{tier}:{head}:{'clean' if clean and not failing else 'no'}\\n")
print(f"stand-in tier {tier} on {head[:12]}: " + ("Tests: 0 file(s) passed, 1 failed" if mode == "1" else
      "Tests: 0 file(s) passed, 0 failed, 1 not proven (the machine's trouble)" if mode == "3" else
      "Tests: 1 file(s) passed, 0 failed"))
sys.exit(int(mode) if failing else 0)
'''
FILLER = "".join(f"// line {i}\n" for i in range(12))
APP = ('// app\nconst ORGANIZER_VERSION = "7.31.0-alpha.1";  // Build version for this file\nfunction alpha() {\n'
       '    return 1;\n}\n' + FILLER + 'function omega() {\n    return 2;\n}\n')
MOBILE = "// phone\nconst MOBILE_VERSION = '1.12.2';\n" + FILLER + "function phone() {}\n"
PAGE = ('<html>\n<link rel="stylesheet" href="readerwrangler.css?v=7.30.0">\n<script src="storage.js?v=7.30.0"></script>\n'
        '<script src="uiHelpers.js?v=7.30.0"></script>\n</html>\n')


def task(title, tid):
    return f"### {title}\n<!-- id {tid} -->\n\n_Why it matters:_ {title.lower()}.\n\nDetails.\n\n"


def todo(tasks):
    def link(t):
        return re.sub(r"[^a-z0-9 -]", "", t.lower()).strip().replace(" ", "-")
    toc = ["- [TODO](#todo)", "  - [High](#high)"] + [f"    - [{t}](#{link(t)})" for t, _ in tasks]
    return ("<!-- TOC -->\n\n" + "\n".join(toc) + "\n\n<!-- /TOC -->\n\n# TODO\n\n## High\n\n"
            + "".join(task(t, i) for t, i in tasks))


def git(cwd, *args, ok=True):
    """ok: the step must succeed — one that failed without a word (a git that never got going under load, as MERGE-005's
    and COPY-005's did, 2026-12-08) is run again until it works or harness.wait_until's time is up; then its error
    stands."""
    def run():
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, env=CLEAN_ENV,
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
    r = wait_until(run, f"git {' '.join(args)} to run", done=lambda r: not said_nothing(r), last=True) if ok else run()
    if ok and r.returncode:
        raise AssertionError(f"git {' '.join(args)} failed (exit {r.returncode}): {r.stdout}{r.stderr}")
    return r.stdout.strip()


# The merge stopped on one of ITS git steps that failed without a word ("git rev-parse HEAD failed:" and nothing after —
# MERGE-005, 2026-12-08: a git that never got going under load) before the merge began (no merge state left behind:
# nothing was touched) — run again until it doesn't, or harness.wait_until's time is up; then that output stands.
SILENT_GIT = re.compile(r"^git [^\n]* failed:\s*\Z", re.M)


class Repo:
    """A throwaway repository on main-prime, its dist/ and codes table generated; removed at the end."""

    def __enter__(self):
        self.tmp = tempfile.mkdtemp(prefix="rw-merge-test-")
        self.dir = d = os.path.join(self.tmp, "RW")
        files = {"tools/merge_branches.py": open(MERGE, encoding="utf-8").read(),
                 "tools/copies.py": open(COPIES, encoding="utf-8").read(), "tools/build.py": BUILD,
                 "tools/code_set.py": open(CODE_SET, encoding="utf-8").read(),     # copies.py reads it (2026-12-31)
                 "tools/message_codes.py": CODES, "tools/run_tests.py": RUNNER, "readerwrangler.js": APP,
                 "mobile.js": MOBILE, "readerwrangler.html": PAGE, "storage.js": "// storage\n",
                 "readerwrangler.css": "/* css */\n", ".gitignore": "__pycache__/\n",
                 "TODO.md": todo([("Task X", "20261116-0001"), ("Task W", "20261116-0002")])}
        for rel, text in files.items():
            self.write(rel, text)
        git(d, "init", "-q", "-b", "main-prime")
        self.tools()
        git(d, "add", *files, "dist/readerwrangler.js", "dist/mobile.js", "docs/design/MESSAGE-CODES.md")
        git(d, "commit", "-q", "-m", "start")
        return self

    def write(self, rel, text):
        p = os.path.join(self.dir, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)

    def read(self, rel):
        with open(os.path.join(self.dir, rel), encoding="utf-8") as f:
            return f.read()

    def tools(self):
        for t in ("build.py", "message_codes.py"):
            subprocess.run([sys.executable, os.path.join(self.dir, "tools", t)], cwd=self.dir, env=CLEAN_ENV, check=True)

    def branch(self, name, edits):
        """A task branch off main-prime: each edit is (file, old, new); the build and codes table regenerated, as the
        commit checks would demand."""
        git(self.dir, "switch", "-q", "-c", name, "main-prime")
        for rel, old, new in edits:
            text = self.read(rel)
            if old not in text:
                raise AssertionError(f"{rel}: {old!r} not found")
            self.write(rel, text.replace(old, new, 1))
        self.tools()
        git(self.dir, "add", "-A")
        git(self.dir, "commit", "-q", "-m", f"7.31.0-alpha.9: {name}'s work")
        git(self.dir, "switch", "-q", "main-prime")

    def merge(self, *args, fail_tests=False):
        """fail_tests: True — the stand-in runner's tests fail (exit 1); "3" — none fails, but one is NOT PROVEN (the
        machine's trouble past the reruns: exit 3)."""
        env = dict(CLEAN_ENV, RW_STUB_FAIL="3" if fail_tests == "3" else "1" if fail_tests else "0")

        def run():
            r = subprocess.run([sys.executable, os.path.join(self.dir, "tools", "merge_branches.py"), *args],
                               cwd=self.dir, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
            return r.returncode, r.stdout + r.stderr

        # merge_branches.py's state file: written as it switches to its scratch branch — before that it has only read, and
        # fetched from working copies (the same again on a rerun)
        def began():
            return os.path.exists(os.path.join(self.dir, ".git", "rw-merge-state.json"))
        return wait_until(run, f"merge_branches.py {' '.join(args)}: its git steps to run",
                          done=lambda got: not SILENT_GIT.search(got[1]) or began(), last=True)

    def head(self, ref="HEAD"):
        return git(self.dir, "rev-parse", ref)

    def __exit__(self, *exc):
        remove_tree(self.tmp)


def stamp_of(text, key):
    m = re.search(re.escape(key) + r'\s*=\s*["\']([^"\']+)', text) or re.search(re.escape(key) + r'\?v=([^"]+)', text)
    return m.group(1) if m else None


def two_branches_no_person():
    with Repo() as r:
        r.branch("task-a", [("readerwrangler.js", '"7.31.0-alpha.1"', '"7.31.0-alpha.2"'),
                            ("readerwrangler.js", "    return 1;", '    log("ALPHA-01");\n    return 1;'),
                            ("storage.js", "// storage", "// storage, changed by A"),
                            ("readerwrangler.html", "storage.js?v=7.30.0", "storage.js?v=7.31.0-alpha.2")])
        r.branch("task-b", [("readerwrangler.js", '"7.31.0-alpha.1"', '"7.31.0-alpha.3"'),
                            ("readerwrangler.js", "    return 2;", '    log("OMEGA-01");\n    return 2;'),
                            ("readerwrangler.css", "/* css */", "/* css, changed by B */"),
                            ("readerwrangler.html", "readerwrangler.css?v=7.30.0", "readerwrangler.css?v=7.31.0-alpha.3"),
                            ("mobile.js", "'1.12.2'", "'1.12.3-alpha.3'"),
                            ("mobile.js", "function phone() {}", "function phone() { return 'B'; }")])
        start = r.head("main-prime")
        code, out = r.merge("task-a", "task-b")
        check(code == 0 and "LANDED" in out, f"merged with no person needed (exit {code}):\n{out}")
        app, page, phone = r.read("readerwrangler.js"), r.read("readerwrangler.html"), r.read("mobile.js")
        check('log("ALPHA-01")' in app and 'log("OMEGA-01")' in app, "both branches' code is in")
        check(stamp_of(app, "ORGANIZER_VERSION") == "7.31.0-alpha.5", "ONE fresh version above every branch's (alpha.3 "
              f"→ .4 for A's commit, .5 for B's): {stamp_of(app, 'ORGANIZER_VERSION')}")
        check(stamp_of(page, "storage.js") == "7.31.0-alpha.4" and stamp_of(page, "readerwrangler.css") == "7.31.0-alpha.5"
              and stamp_of(page, "uiHelpers.js") == "7.30.0",
              f"each moved ?v= stamp is a fresh alpha; one nobody moved stays:\n{page}")
        check(stamp_of(phone, "MOBILE_VERSION") == "1.12.3-alpha.5", f"MOBILE_VERSION: its own X.Y.Z, the fresh suffix: {phone}")
        check(r.read("dist/readerwrangler.js") == "// built\n" + app and r.read("dist/mobile.js") == "// built\n" + phone,
              "dist/ is the build of the merged sources")
        codes = r.read("docs/design/MESSAGE-CODES.md")
        check("ALPHA-01" in codes and "OMEGA-01" in codes, f"the codes table regenerated with both: {codes}")
        everything = "".join(r.read(p) for p in git(r.dir, "ls-files").splitlines() if not p.startswith("tools/"))
        check("<<<<<<<" not in everything and "@@RW-STAMP@@" not in everything, "no conflict marker anywhere")
        subjects = git(r.dir, "log", "--format=%s", f"{start}..main-prime").splitlines()
        check(len(subjects) == 2 and subjects[1].startswith("7.31.0-alpha.4: task-a's work (squashed from task-a")
              and subjects[0].startswith("7.31.0-alpha.5: task-b's work (squashed from task-b"),
              f"one squash commit per branch, each with its version: {subjects}")
        check(git(r.dir, "rev-parse", "--abbrev-ref", "HEAD") == "main-prime" and git(r.dir, "status", "--porcelain") == ""
              and not git(r.dir, "branch", "--list", "merging/*"), "back on main-prime, clean, the scratch branch gone")
        check("stand-in tier 1" in out and "stand-in tier 2" in out and "PROVEN" in out,
              f"tier 1 and tier 2 ran on the merged result and its stamp was reported:\n{out}")
test("MERGE-001", "two branches that both bump the version and change dist/ and the codes table, in different code: "
     "merged with no person, one fresh version", two_branches_no_person)


def same_lines_stop():
    with Repo() as r:
        r.branch("task-c", [("readerwrangler.js", '"7.31.0-alpha.1"', '"7.31.0-alpha.2"'),
                            ("readerwrangler.js", "    return 1;", "    return 10;")])
        r.branch("task-d", [("readerwrangler.js", '"7.31.0-alpha.1"', '"7.31.0-alpha.2"'),
                            ("readerwrangler.js", "    return 1;", "    return 20;")])
        start = r.head("main-prime")
        code, out = r.merge("task-c", "task-d")
        check(code == 2 and "STOPPED" in out and "readerwrangler.js" in out.split("STOPPED", 1)[1],
              f"stops, naming the file:\n{out}")
        check("dist/" not in out.split("STOPPED", 1)[1].split("The merge")[0],
              f"…and only the real conflict — not the generated files:\n{out}")
        check(r.head("main-prime") == start, "main-prime hasn't moved")
        check(git(r.dir, "rev-parse", "--abbrev-ref", "HEAD") == "merging/main-prime", "the folder is on the scratch branch")
        app = r.read("readerwrangler.js")
        check("<<<<<<<" in app and "return 10;" in app and "return 20;" in app, "the merge is left in place, both sides")
        code, out = r.merge("--continue")
        check(code != 0 and "still unresolved" in out, f"--continue before resolving: refused:\n{out}")
        # a person's resolution: the first side (the hunk holds the version line too), with the line decided
        r.write("readerwrangler.js", re.sub(r"<<<<<<<[^\n]*\n(.*?)=======\n(.*?)>>>>>>>[^\n]*\n",
                                            lambda m: m.group(1).replace("return 10;", "return 30;"), app, flags=re.S))
        git(r.dir, "add", "readerwrangler.js")
        code, out = r.merge("--continue")
        app = r.read("readerwrangler.js")
        check(code == 0 and "LANDED" in out and "return 30;" in app, f"resolved by a person, --continue lands it:\n{out}")
        check(stamp_of(app, "ORGANIZER_VERSION") == "7.31.0-alpha.4" and r.read("dist/readerwrangler.js") == "// built\n" + app,
              f"with its fresh version and its build: {stamp_of(app, 'ORGANIZER_VERSION')}")

        r.branch("task-e", [("readerwrangler.js", "    return 2;", "    return 40;")])
        r.branch("task-f", [("readerwrangler.js", "    return 2;", "    return 50;")])
        start = r.head("main-prime")
        code, out = r.merge("task-e", "task-f")
        check(code == 2, f"a second conflict stops too:\n{out}")
        code, out = r.merge("--abort")
        check(code == 0 and "ABORTED" in out and r.head() == start and r.head("main-prime") == start,
              f"--abort: back on main-prime, exactly as it was:\n{out}")
        check(git(r.dir, "status", "--porcelain") == "" and not git(r.dir, "branch", "--list", "merging/*")
              and not os.path.exists(os.path.join(r.dir, ".git", "SQUASH_MSG")), "clean, the scratch branch gone")
test("MERGE-002", "two branches editing the same lines: stops, names the file, leaves the merge for a person; "
     "--continue lands it, --abort undoes it", same_lines_stop)


def todo_tasks_kept():
    with Repo() as r:
        r.branch("task-done", [("TODO.md", "### Task X\n", "### ✅ Task X\n"),
                               ("TODO.md", "    - [Task X](#task-x)", "    - [✅ Task X](#-task-x)")])
        r.branch("task-new", [("TODO.md", "### Task W\n", task("Task Y", "20261116-0003") + "### Task W\n"),
                              ("TODO.md", "    - [Task X](#task-x)\n", "    - [Task X](#task-x)\n    - [Task Y](#task-y)\n")])
        code, out = r.merge("task-done", "task-new")
        check(code == 0 and "LANDED" in out, f"merged with no person (only the table of contents collided):\n{out}")
        text = r.read("TODO.md")
        check("### ✅ Task X" in text and "### Task Y" in text and "### Task W" in text, "both branches' tasks are kept")
        toc = text.split("<!-- /TOC -->")[0]
        check(toc.index("[✅ Task X](#task-x)") < toc.index("[Task Y](#task-y)") < toc.index("[Task W](#task-w)"),
              f"the table of contents is rebuilt from the merged headers, in order:\n{toc}")
        r2 = subprocess.run(["node", os.path.join(ROOT, "git-hooks", "check-toc.js"), os.path.join(r.dir, "TODO.md")],
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
        check(r2.returncode == 0, f"and the real TOC check passes it: {r2.stdout}{r2.stderr}")
test("MERGE-003", "a TODO task from each branch (one marked done, one new right after it): the table of contents "
     "regenerated, both kept", todo_tasks_kept)


def failing_tests_dont_land():
    with Repo() as r:
        r.branch("task-g", [("storage.js", "// storage", "// storage, changed by G")])
        start = r.head("main-prime")
        code, out = r.merge("task-g", fail_tests=True)
        check(code != 0 and "NOT LANDED" in out and r.head("main-prime") == start,
              f"tier 1 fails on the merged result: main-prime untouched:\n{out}")
        check("tier 2 not run" in out, f"tier 2 isn't run after tier 1 failed:\n{out}")
        code, out = r.merge("--abort")
        check(code == 0 and r.head() == start, f"--abort after a failed run: back as it was:\n{out}")
        code, out = r.merge("task-g", "--no-test")
        check(code == 0 and "NOTHING WAS PROVEN" in out and r.head("main-prime") != start,
              f"--no-test lands, and says loudly that nothing was proven:\n{out}")
        code, out = r.merge("task-g")
        check(code == 0 and "nothing to merge" in out, f"a branch already in: nothing to merge:\n{out}")
        git(r.dir, "switch", "-q", "task-g")
        code, out = r.merge("main-prime", "--into", "main-prime")
        check(code != 0 and "not main-prime" in out, f"a folder not on the target it names is refused:\n{out}")
        # 2026-11-16: the target defaults to the folder's branch (the sprint's, sprint-N) — and is never main
        git(r.dir, "switch", "-q", "-c", "main", "main-prime")
        code, out = r.merge("task-g")
        check(code != 0 and "not merging into main" in out and r.head("main") == r.head("main-prime"),
              f"a folder on main is refused (main gets a sprint as one squash at release):\n{out}")
test("MERGE-004", "the merged result must pass tier 1 and tier 2 to land; --no-test lands and says nothing was proven",
     failing_tests_dont_land)


def not_proven_doesnt_land():
    """2026-11-18 lab: the machine's trouble past the runner's reruns is NOT PROVEN (its exit 3), never a failure — and
    never a pass: nothing lands on it, and the merge says what it was."""
    with Repo() as r:
        r.branch("task-h", [("storage.js", "// storage", "// storage, changed by H")])
        start = r.head("main-prime")
        code, out = r.merge("task-h", fail_tests="3")
        check(code != 0 and "NOT LANDED" in out and r.head("main-prime") == start,
              f"tier 1 not proven on the merged result: main-prime untouched:\n{out}")
        check("tier 1 not proven — the machine was too busy" in out and "tier 2 not run" in out
              and "tier 1 failed" not in out, f"said as not proven, not failed — tier 2 not run:\n{out}")
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import environment_trouble      # the runner's code for the machine's trouble — the merge script's literal matches it
    m = re.search(r"^NOT_PROVEN_EXIT = (\d+)", open(MERGE, encoding="utf-8").read(), re.M)
    check(m and int(m.group(1)) == environment_trouble.EXIT_CODE,
          f"merge_branches.py's NOT_PROVEN_EXIT is environment_trouble.EXIT_CODE: {m and m.group(1)}")
test("MERGE-005", "a tier run NOT PROVEN (the runner's exit 3: the machine's trouble past its reruns, no test failed) "
     "doesn't land — said as not proven, never as failed; tier 2 not run", not_proven_doesnt_land)


def branch_fetched_from_a_copy():
    """2026-11-19 (TODO "Working copies that can't break each other", item 1): a working copy is its own clone, so an
    agent's commits live in the copy — the merge gets the branch from there first."""
    with Repo() as r:
        def copies(*args):
            p = subprocess.run([sys.executable, os.path.join(r.dir, "tools", "copies.py"), *args], cwd=r.dir,
                               env=CLEAN_ENV, capture_output=True, text=True, encoding="utf-8", errors="replace")
            return p.returncode, p.stdout + p.stderr

        def work(name, old, new):
            c = os.path.join(r.tmp, "RW-copies", name)
            text = open(os.path.join(c, "storage.js"), encoding="utf-8").read()
            with open(os.path.join(c, "storage.js"), "w", encoding="utf-8", newline="\n") as f:
                f.write(text.replace(old, new))
            git(c, "commit", "-q", "-am", f"7.31.0-alpha.9: {name}'s work")
            return c
        code, out = copies("new", "task-k", "--from", "main-prime")
        check(code == 0 and "READY" in out, f"(setup: a copy made — exit {code}:\n{out})")
        work("task-k", "// storage", "// storage, changed in the copy")
        check(git(r.dir, "branch", "--list", "task-k") == "", "(setup: the branch is only in the copy)")
        start = r.head("main-prime")
        code, out = r.merge("task-k")
        check(code == 0 and "LANDED" in out and "task-k: fetched from the copy task-k" in out,
              f"the branch is fetched from the copy, then merged:\n{out}")
        check("changed in the copy" in r.read("storage.js") and r.head("main-prime") != start, "its work is in")
        code, out = copies("remove", "task-k")
        check(code == 0 and "REMOVED" in out, f"…and the copy can be removed: nothing in it is only there now:\n{out}")

        # the same branch moved on both in a copy and here: not merged — named, nothing touched
        copies("new", "task-n", "--from", "main-prime")
        work("task-n", "// storage", "// storage, the copy's way")
        r.branch("task-n", [("storage.js", "// storage", "// storage, this folder's way")])
        start = r.head("main-prime")
        code, out = r.merge("task-n")
        check(code != 0 and "task-n" in out and "copy task-n" in out and r.head("main-prime") == start
              and git(r.dir, "rev-parse", "--abbrev-ref", "HEAD") == "main-prime",
              f"a branch that moved on both sides stops the merge before anything is touched:\n{out}")
test("MERGE-006", "a branch built in a working copy (its own clone) is fetched from the copy before merging; the copy "
     "can then be removed; a branch that moved on both sides stops the merge", branch_fetched_from_a_copy)

done()
