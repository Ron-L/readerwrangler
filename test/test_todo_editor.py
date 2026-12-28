# Tests for tools/todo_editor.py — the TODO page's server: it reads and writes TODO.md itself (#141, 2026-12-22).
# tags: backlog, tooling, tier 1
# covers: tools/todo_editor.py, tools/todo_editor_page.tmpl, tools/todo_file.py, test/todo_fixture.py
# Run: .venv/Scripts/python.exe test/test_todo_editor.py
#
# Never on the real TODO.md, never a real browser, never a push anywhere but a throwaway repository made here: every
# server edits a fixture copy in a temporary folder (RW_TODO_FILE), on a free port; the "browser" is a stand-in.
import http.client
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading

# NEVER inherit git's own variables (2026-11-18, a real incident — see test_shortcuts.py): while the commit hook runs
# this test, GIT_DIR / GIT_INDEX_FILE point at the REAL repository.
for _k in [k for k in os.environ if k.startswith("GIT_")]:
    del os.environ[_k]
os.environ["RW_TODO_QUIET"] = "1"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "test"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import todo_editor as te   # noqa: E402
import todo_file as tf   # noqa: E402
from todo_fixture import FIX, crt, toc_ok   # noqa: E402  (the shared fixture: test/todo_fixture.py)

FIXTURE = tf.with_toc(FIX)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Running:
    """A server on a fixture copy, serving in a thread."""

    def __init__(self, text=FIXTURE):
        self.dir = tempfile.mkdtemp(prefix="rw-todo-editor-")
        self.path = os.path.join(self.dir, "TODO.md")
        self.put(text)
        self.port = free_port()
        self.server = te.start(self.path, self.port)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        page = self.request("GET", "/")[1].decode("utf-8")
        self.key = re.search(r'data-key="([^"]+)"', page).group(1)

    def put(self, text):
        with open(self.path, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def text(self):
        with open(self.path, encoding="utf-8", newline="") as f:
            return f.read()

    def request(self, method, path, body=None, headers=None, host=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        h = {"Host": host or f"127.0.0.1:{self.port}"}
        h.update(headers or {})
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            h.setdefault("Content-Type", "application/json")
        c.request(method, path, body=data, headers=h)
        r = c.getresponse()
        out = r.status, r.read()
        c.close()
        return out

    def api(self, method, path, body=None):
        code, data = self.request(method, path, body, {"X-TODO-Key": self.key})
        return code, json.loads(data.decode("utf-8"))

    def change(self, change, version=None):
        version = version or self.api("GET", "/api/version")[1]["version"]
        return self.api("POST", "/api/change", {"version": version, "change": change})

    def stop(self):
        self.server.shutdown()
        self.server.server_close()


def only_this_pc():
    r = Running()
    try:
        check(r.server.server_address[0] == "127.0.0.1" and te.Server.allow_reuse_address is False,
              "it listens on 127.0.0.1 only, with Python's reuse-address off")
        try:
            te.start(r.path, r.port)
            check(False, "a second server can't open the same port")
        except SystemExit as e:
            check("can't start on port" in str(e), f"a second server on the port is refused: {e}")
        check(te.whats_on_port(r.port) == "todo", "a second start finds the first")
        opened = []
        te.webbrowser_open = opened.append
        os.environ["RW_TODO_FILE"] = r.path
        code = te.main(["--port", str(r.port)])
        check(code == 0 and opened == [f"http://127.0.0.1:{r.port}/"], f"…and opens its page instead: {opened}")
        other = socket.socket()
        other.bind(("127.0.0.1", 0))
        other.listen()
        try:
            te.main(["--port", str(other.getsockname()[1])])
            check(False, "another program on the port: said so")
        except SystemExit as e:
            check("another program is using port" in str(e), f"another program on the port: said so ({e})")
        finally:
            other.close()
        doc = te.__doc__
        check("THE RULE" in doc and "byte for byte the same" in doc and "every task" in doc,
              "the tool's top states the rule (Decided item 10)")
    finally:
        r.stop()
test("TODOEDIT-001", "only this PC: 127.0.0.1, one server per port; a second start opens the first's page", only_this_pc)


def refuses_strangers():
    r = Running()
    try:
        code, _ = r.request("GET", "/api/todo", headers={"X-TODO-Key": r.key}, host=f"evil.example:{r.port}")
        check(code == 403, "a request naming another host is refused")
        code, _ = r.request("GET", "/api/todo")
        check(code == 403, "a request without this start's key is refused")
        before = r.text()
        code, _ = r.request("POST", "/api/change", {"version": "x", "change": {"op": "done", "id": "20261201-0004",
                            "done": True}}, {"X-TODO-Key": r.key, "Origin": "https://evil.example"})
        check(code == 403 and r.text() == before, "a change sent from another site's page is refused")
        code, _ = r.request("POST", "/api/change", None, {"X-TODO-Key": r.key, "Content-Type": "text/plain"})
        check(code == 415, "a request that isn't JSON is refused")
        code, data = r.request("GET", "/api/hello")
        check(code == 200 and json.loads(data)["app"] == te.APP, "only the hello answers without the key")
    finally:
        r.stop()
test("TODOEDIT-002", "a request from another host, another site or without the key is refused", refuses_strangers)


def reads_and_watches():
    r = Running()
    try:
        code, st = r.api("GET", "/api/todo")
        names = [s["name"] for s in st["sections"]]
        check(code == 200 and names == ["Current sprint", "Before launch", "Someday", "Backlog"], f"the sections: {names}")
        ids = [t["id"] for s in st["sections"] for c in s["cards"] for t in [c, *c["subs"]]]
        check(ids == [t.id for t in tf.parse(FIXTURE).tasks()] and st["tasks"] == 7, f"every task, in file order: {ids}")
        check(st["sections"][1]["opening"] == "**Target: January 2027.**\n\nGate text.", "each section's opening lines")
        a = st["sections"][0]["cards"][0]
        check(a["n"] == 1 and a["labels"]["kind"] == "Fix" and a["why"] == "Why Card A." and a["subs"][0]["n"] == 2,
              f"a card's number, labels, why and sub-tasks: {a['n']} {a['labels']}")
        v1 = st["version"]
        r.put(FIXTURE.replace("Gate text.", "Gate text, changed in VS Code."))
        v2 = r.api("GET", "/api/version")[1]["version"]
        check(v1 != v2, "the version changes when the file changes on disk")
        bad = FIXTURE.replace("#### Sub A2", "##### Sub A2")
        r.put(bad)
        code, st = r.api("GET", "/api/todo")
        line = bad.split("\n").index("##### Sub A2") + 1
        check(st["problem"] and st["problem"]["line"] == line and st["sections"] == [],
              f"a file it can't read: the line named, nothing shown to change: {st['problem']}")
        code, st = r.change({"op": "done", "id": "20261201-0004", "done": True}, st["version"])
        check(code == 409 and r.text() == bad and f"line {line}" in st["refused"],
              f"…and no change is written to it: {st['refused']}")
    finally:
        r.stop()
test("TODOEDIT-003", "the page reads every section, opening and task; the version follows the file on disk",
     reads_and_watches)


def changes_write_the_file():
    r = Running()
    try:
        steps = [({"op": "move", "id": "20261201-0004", "to": "Before launch", "before": "20261201-0006"},
                  'moved #004 "Card B" to Before launch, after #005 "Card C"'),
                 ({"op": "move", "id": "20261201-0007", "to": "Current sprint", "before": "20261201-0001"},
                  'moved #007 "Card E" to Current sprint, at the top'),
                 ({"op": "move_sub", "id": "20261201-0003", "before": "20261201-0002"},
                  'moved #003 "Sub A2" inside #001 "Card A", first'),
                 ({"op": "label", "id": "20261201-0005", "key": "kind", "value": "Feature"}, 'kind of #005 "Card C": Feature'),
                 ({"op": "label", "id": "20261201-0005", "key": "size", "value": "L+"}, 'size of #005 "Card C": L+'),
                 ({"op": "label", "id": "20261201-0005", "key": "group", "value": "Process"}, 'group of #005 "Card C": Process'),
                 ({"op": "note", "id": "20261201-0005", "text": "Ask Ron"}, 'a note on #005 "Card C"'),
                 ({"op": "done", "id": "20261201-0002", "done": True}, 'Done: #002 "Sub A1"')]
        for ch, words in steps:
            before = r.text()
            code, st = r.change(ch)
            after = r.text()
            ok, out = toc_ok(after)
            check(code == 200 and st["refused"] is None and after != before, f"{ch['op']} {ch['id']}: written ({st['refused']})")
            check(ok and tf.parse(after).text() == after and not crt.removal_problems(before, after, ""),
                  f"{ch['op']}: the file still passes check-toc, the round trip and check 11 {out}")
            if words:
                check(r.server.editor.actions[-1][0] == words, f"said as: {r.server.editor.actions[-1][0]!r}")
        t = tf.parse(r.text())
        check([c.id for c in t.section("Current sprint").children] == ["20261201-0007", "20261201-0001"]
              and [c.id for c in t.section("Before launch").children] == ["20261201-0005", "20261201-0004", "20261201-0006"],
              "the cards sit where they were moved")
        check("<!-- review #005 | group=Process | kind=Feature | size=L+ | reason=Because. -->" in r.text()
              and "):_ Ask Ron" in r.text() and "#### ✅ Sub A1" in r.text(), "labels, note and Done are in the file")
        # a change carrying an old version: refused, the file untouched — two tabs
        old_v = r.api("GET", "/api/version")[1]["version"]
        code, st = r.change({"op": "label", "id": "20261201-0004", "key": "kind", "value": "Fix"}, old_v)   # tab 1
        mid = r.text()
        code, st = r.change({"op": "label", "id": "20261201-0004", "key": "kind", "value": "Upkeep"}, old_v)  # tab 2
        check(code == 409 and r.text() == mid and "changed on disk" in st["refused"] and st["todo"]["version"] != old_v,
              f"the second tab's change, made on the older version, is refused — file untouched: {st['refused']}")
        before = r.text()
        for bad in [{"op": "move_sub", "id": "20261201-0003", "before": "20261201-0005"},
                    {"op": "move", "id": "20261201-0001", "to": "Someday", "before": "20261201-0003"},
                    {"op": "done", "id": "20261201-0001", "done": True}, {"op": "nonsense", "id": "20261201-0001"}]:
            code, st = r.change(bad)
            check(code == 409 and r.text() == before and st["refused"], f"refused, nothing written: {st['refused']}")
    finally:
        r.stop()
test("TODOEDIT-004", "each change writes exactly its own lines; one made on an older version is refused",
     changes_write_the_file)


def undo():
    r = Running()
    try:
        start = r.text()
        r.change({"op": "move", "id": "20261201-0004", "to": "Someday"})
        r.change({"op": "done", "id": "20261201-0005", "done": True})
        v = r.api("GET", "/api/version")[1]["version"]
        code, st = r.api("POST", "/api/undo", {"version": v})
        check(code == 200 and st["todo"]["undo"].startswith("moved #004"), f"undo the last change; the next is named: {st}")
        code, st = r.api("POST", "/api/undo", {"version": st["todo"]["version"]})
        check(code == 200 and r.text() == start, "two undos: the exact bytes from before both changes")
        r.change({"op": "move", "id": "20261201-0004", "to": "Someday"})
        r.put(r.text().replace("Gate text.", "Gate text, edited in VS Code."))
        edited = r.text()
        v = r.api("GET", "/api/version")[1]["version"]
        code, st = r.api("POST", "/api/undo", {"version": v})
        check(code == 409 and r.text() == edited and "changed since" in st["refused"],
              f"undo after an outside change is refused — that change is never lost: {st['refused']}")
    finally:
        r.stop()
test("TODOEDIT-005", "Undo puts back the page's own change exactly — refused if the file changed since", undo)


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True).stdout


def commit_and_backup():
    # a throwaway repository with a throwaway "dev" to push to — never a real remote
    base = tempfile.mkdtemp(prefix="rw-todo-commit-")
    repo, dev = os.path.join(base, "repo"), os.path.join(base, "dev.git")
    git(base, "init", "-q", "--bare", dev)
    git(base, "init", "-q", "-b", "sprint-x", repo)
    git(repo, "config", "user.name", "Test")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "core.autocrlf", "false")
    git(repo, "remote", "add", "dev", dev)
    with open(os.path.join(repo, "TODO.md"), "w", encoding="utf-8", newline="") as f:
        f.write(FIXTURE)
    with open(os.path.join(repo, "other.txt"), "w") as f:
        f.write("one\n")
    git(repo, "add", "TODO.md", "other.txt")
    git(repo, "commit", "-q", "-m", "start")
    r = Running.__new__(Running)
    r.dir, r.path, r.port = repo, os.path.join(repo, "TODO.md"), free_port()
    r.server = te.start(r.path, r.port)
    threading.Thread(target=r.server.serve_forever, daemon=True).start()
    r.key = re.search(r'data-key="([^"]+)"', r.request("GET", "/")[1].decode("utf-8")).group(1)
    try:
        code, m = r.api("GET", "/api/commit-message")
        check(not m["anything"] and m["branch"] == "sprint-x", "nothing to commit yet: said so")
        r.change({"op": "move", "id": "20261201-0004", "to": "Before launch", "before": "20261201-0006"})
        r.change({"op": "done", "id": "20261201-0005", "done": True})
        code, m = r.api("GET", "/api/commit-message")
        check(m["anything"] and m["message"] == ('TODO, from the TODO page: 2 changes\n\n- moved #004 "Card B" to Before '
                                                 'launch, after #005 "Card C"\n- Done: #005 "Card C"'),
              f"the message, in plain words, from the page's own changes: {m['message']!r}")
        r.put(r.text().replace("Gate text.", "Gate text, edited in VS Code."))
        code, m = r.api("GET", "/api/commit-message")
        check(m["message"].endswith("\n\nTODO.md also holds changes made outside the page."),
              f"a line for the changes made outside the page: {m['message']!r}")
        with open(os.path.join(repo, "other.txt"), "w") as f:
            f.write("two\n")
        git(repo, "add", "other.txt")                       # something else staged: never swept into the commit
        code, res = r.api("POST", "/api/commit", {"message": "TODO: Ron's own words"})
        check(code == 200 and res["ok"] and "copied to dev" in res["said"], f"committed and copied to dev: {res['said']}")
        check(git(repo, "log", "-1", "--format=%B").strip() == "TODO: Ron's own words"
              and git(repo, "show", "--name-only", "--format=", "HEAD").split() == ["TODO.md"],
              "the edited message, and TODO.md alone in the commit")
        check("other.txt" in git(repo, "diff", "--cached", "--name-only"), "the other staged file is still staged, untouched")
        check(git(dev, "rev-parse", "sprint-x").strip() == git(repo, "rev-parse", "HEAD").strip(),
              "the branch is on dev (the backup push)")
        code, m = r.api("GET", "/api/commit-message")
        check(not m["anything"], "after the commit: nothing to commit")
        code, res = r.api("POST", "/api/commit", {"message": "  "})
        check(code == 409 and not res["ok"] and "empty" in res["said"], "an empty message isn't committed")
    finally:
        r.stop()
test("TODOEDIT-006", "Commit…: the message from the page's own changes; TODO.md alone committed, then to dev",
     commit_and_backup)


def release_command():
    d = tempfile.mkdtemp(prefix="rw-todo-release-")
    p = os.path.join(d, "TODO.md")
    t = tf.parse(FIXTURE)
    t.set_done("20261201-0005", True)
    t.set_done("20261201-0007", True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(tf.with_toc(t.text()))
    before = open(p, encoding="utf-8").read()
    os.environ["RW_TODO_FILE"] = p
    import contextlib
    import io
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = te.main(["--release"])
    after = open(p, encoding="utf-8").read()
    check(code == 0 and "done 20261201-0005, 20261201-0007" in out.getvalue(), f"the done line printed: {out.getvalue()!r}")
    check("Card C" not in after and "Card E" not in after and not crt.removal_problems(before, after,
          "done 20261201-0005, 20261201-0007") and toc_ok(after)[0], "the ✅ tasks left; check 11 and check-toc pass")
test("TODOEDIT-007", "--release takes out every ✅ task and prints the done list for the release commit", release_command)


def every_section_its_colour():
    # carried over from the review page (TODOREVIEW-005, Ron 2026-12-22: "really easy to see when I pass from 1
    # bucket to the next"): the colour comes from the section a card sits in, so a moved card changes colour by itself
    css = open(te.TEMPLATE, encoding="utf-8").read()
    for name, var in te.COLOURS.items():
        rule = re.search(r'\.section\[data-colour="%s"\] \.task \{[^}]*background: var\(--%s-bg\)[^}]*border-left: 4px '
                         r'solid var\(--%s\)' % (var, var, var), css)
        check(rule is not None, f"cards in {name} wear its colours, from the section")
    check(list(te.COLOURS) == ["Current sprint", "Before launch", "Before launch, if it fits", "After launch", "Watching",
                               "Someday", "Backlog"], "every decided section has a colour, in the decided order")
    check("fonts.googleapis" not in css and "https://" not in css, "the page asks nothing of any other site")
test("TODOEDIT-008", "every section has its colour, from the section a card sits in", every_section_its_colour)


def help_prints_on_windows():
    # 2026-12-24 (found starting it for Ron): `--help` crashed — its text has a ✅, and the window's output only learned
    # to print one AFTER the options were read. Run as Windows runs it from a double-click: the plain code page.
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "todo_editor.py"), "--help"], capture_output=True,
                       env={**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}, timeout=30)
    out = r.stdout.decode("utf-8", errors="replace")
    check(r.returncode == 0 and "--release" in out and "Traceback" not in r.stderr.decode("utf-8", "replace"),
          f"--help prints its options and exits cleanly (code {r.returncode}): {r.stderr[-200:]!r}")
test("TODOEDIT-009", "--help prints, even in a plain Windows window", help_prints_on_windows)


def pace_from_the_report():
    # #156 item 7: the pace line read "about 5 tasks done a week", fixed in the template; now the backlog report's
    # measured pace, from the small file it writes beside its page — in the MAIN folder's tools/ (the TODO.md's folder)
    r = Running()
    try:
        code, st = r.api("GET", "/api/todo")
        check(code == 200 and st["pace"] is None, f"no pace file: the pace is null: {st.get('pace')!r}")
        os.makedirs(os.path.join(r.dir, "tools"))
        pace = {"measured": "2026-12-25", "since": "2026-10-14", "launch_done_per_week": 4.76,
                "launch_came_per_week": 13.2, "fits_done_per_week": 4.76, "velocity": None, "sprints_logged": 1}
        with open(os.path.join(r.dir, "tools", "backlog-pace.json"), "w", encoding="utf-8") as f:
            json.dump(pace, f)
        code, st = r.api("GET", "/api/todo")
        check(st["pace"] == pace, f"with the report's file, the page gets its pace: {st['pace']}")
        with open(os.path.join(r.dir, "tools", "backlog-pace.json"), "w", encoding="utf-8") as f:
            f.write("{not json")
        check(r.api("GET", "/api/todo")[1]["pace"] is None, "a damaged file: null, not a broken page")
        a = st["sections"][0]["cards"][0]
        check(a["days"] == tf.SIZE_DAYS["S"] and a["subs"][1]["days"] == tf.SIZE_DAYS["M"],
              f"each task's days come from todo_file's one table (an unsized task as M): {a['days']}, {a['subs'][1]['days']}")
        page = open(te.TEMPLATE, encoding="utf-8").read()
        check("/ 5)" not in page and "about 5 tasks" not in page and "var W =" not in page,
              "the page no longer divides by a fixed 5, nor keeps its own size table")
        check("Run the backlog report to see the pace." in page, "with no pace file, it says how to get one")
        line = page[page.index("function paceLine"):page.index("function render")]
        check("weeks" not in line and "launch_came_per_week" in line,
              "the pace line gives no weeks figure, and the rate tasks come in at (Ron, 2026-12-28)")
    finally:
        r.stop()
test("TODOEDIT-010", "the TODO page's pace comes from the backlog report's file; each task's days from todo_file",
     pace_from_the_report)

done()
