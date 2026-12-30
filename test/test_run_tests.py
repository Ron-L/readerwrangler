# Tests for tools/run_tests.py — the one test runner (docs/design/TESTING.md §4).
# tags: test-runner, tier 1
# covers: tools/run_tests.py, tools/held_tests.py, tools/local_relay.py, tools/test_slots.py, tools/environment_trouble.py, tools/job.py, test/harness.js, test/ui/rw.py, test/ui/harness.py
# heavy: yes — ~300 processes a run, up to 8 at once: sample runs in parallel, stand-in relays (counted 2026-11-17)
# Run: python test/test_run_tests.py
#
# Sample test files are written to a temporary folder; each row checks one thing the runner must do.
import atexit
import contextlib
import glob
import importlib.util
import io
import os
import re
import shutil
import socket
import subprocess
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # print ✓ even when piped (2026-11-12; as harness.py)
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Every run of the runner started here — main() called in this process, or any process started from it — uses a
# test-state folder of its OWN (the slots, the held files), never the PC's real one. test_slots.slots_folder() reads it at
# each call; a row that needs another folder sets its own and puts this one back (RUN-085).
SELF_SLOTS = tempfile.mkdtemp(prefix="rw-selftest-slots-")
os.environ["RW_TEST_SLOTS_DIR"] = SELF_SLOTS
atexit.register(shutil.rmtree, SELF_SLOTS, True)       # gone when this file ends (ignore_errors)
spec = importlib.util.spec_from_file_location("run_tests", os.path.join(ROOT, "tools", "run_tests.py"))
rt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rt)
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import wait_until   # noqa: E402 — the tool tests' one wait for something busy a moment (TOOL_SETTLE_S)

HARNESS = os.path.join(ROOT, "test", "harness.js").replace("\\", "/")
results = []
events = []     # ("fail", id) / ("env", reason), in order — the exit code (tools/environment_trouble.py exit_code)


def row(tid, name, ok, detail=""):
    results.append((tid, name, ok, detail))
    if not ok:
        events.append(("fail", tid))
    print(f"  {'✓' if ok else '✗'} {tid} {name}" + ("" if ok else f" — {detail}"))


def stopped(tid, name, reason):
    """A check the MACHINE's trouble stopped — not a pass, not a failure (2026-11-17: under load a stand-in relay wasn't
    ready within its 20 s, RUN-057, and the merge's run failed on it). If no check failed before the first such trouble,
    the file exits 3 with the marked line, and the runner reruns it once, alone (this file is heavy: its header)."""
    results.append((tid, name, None, reason))
    events.append(("env", reason))
    print(f"  ! {tid} {name}\n      stopped by the machine's trouble, not a test failure: {reason}")


def judged_row(tid, name, ok, detail, late=None):
    """row() — unless it failed only because a stand-in was late (late: the machine's trouble, in words): stopped()."""
    if not ok and late:
        stopped(tid, name, late)
    else:
        row(tid, name, ok, detail)


def standin_late(text, pids, limit):
    """The machine's trouble, in words, when a stand-in relay didn't come up in its time — never a verdict on the runner:
    only when the stand-in's LAST try never got as far as its ready line (each try leaves a note when it does — a file
    of its own, <pids>.ready-<its id>) AND the runner waited its whole time for it ("didn't say it was ready within
    <limit>"), or the stand-in's own server never came up. Otherwise None: what went wrong is the runner's — a failure."""
    tries = [ln.split()[1] for ln in (open(pids).read().splitlines() if os.path.exists(pids) else [])
             if ln.startswith("relay ")]
    if tries and os.path.exists(f"{pids}.ready-{tries[-1]}"):
        return None             # it said "Ready" — whatever happened after is the runner's to answer for
    if f"didn't say it was ready within {limit}" in (text or ""):
        return f"a stand-in relay wasn't ready within {limit} — the machine was too slow to start it"
    if "the stand-in's server never came up" in (text or ""):
        return "a stand-in relay's own server never came up — the machine was too slow to start it"
    return None


def partner_late(text, launched, limit):
    """The machine's trouble, in words, when one of two files that must run together (RUN-049) gave up waiting for the
    other — standin_late's rule, for a pair: only when it waited its WHOLE time ("waited <limit> s") AND the runner had
    started both within that time of each other (launched: {file: when the runner started it}) — the partner was running
    all along, the machine too slow to bring it to its mark. Started further apart, the runner ran them one after the
    other (their overlap broken): None — what went wrong is the runner's, a failure. (2026-11-18, TODO tooling 11.4.)"""
    if f"waited {limit:g} s" not in (text or "") or len(launched) < 2:
        return None
    if max(launched.values()) - min(launched.values()) < limit:
        return (f"a file of the pair waited its whole {limit:g} s for the other, which the runner had started with it — "
                "the machine was too slow to run it")
    return None


with tempfile.TemporaryDirectory() as d:
    def write(name, text):
        p = os.path.join(d, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return p

    js_ok = write("a.test.js", f"""// sample
// tags: merge, import, tier 1
// covers: bookMerge.js, storage.js
const {{ test, done }} = require('{HARNESS}');
test('SAMPLE-001', 'passes', () => {{}});
done();
""")
    js_bad = write("b.test.js", f"""// sample
// tags: dates, tier 1
// covers: uiHelpers.js
const {{ test, done }} = require('{HARNESS}');
test('SAMPLE-002', 'fails', () => {{ throw new Error('boom'); }});
test('SAMPLE-003', 'still runs after a failure', () => {{}});
done();
""")
    py_ok = write("test_c.py", """# sample
# tags: commit-checks, tier 1
# covers: git-hooks/check-parse.py
print("1 passed, 0 failed")
""")
    no_header = write("d.test.js", "// no header at all\nconsole.log('hi');\n")
    ui = write("test_e.py", "# sample\n# tags: delete-key, tier 2\n# covers: readerwrangler.js\n")

    h = rt.read_header(js_ok)
    row("RUN-001", "reads tags, tier and covers from a // header",
        h["tags"] == ["merge", "import"] and h["tier"] == 1 and h["covers"] == ["bookMerge.js", "storage.js"], str(h))
    h = rt.read_header(py_ok)
    row("RUN-002", "reads a # header (Python files)",
        h["tags"] == ["commit-checks"] and h["tier"] == 1 and h["covers"] == ["git-hooks/check-parse.py"], str(h))
    h = rt.read_header(no_header)
    row("RUN-003", "a file with no header is reported as missing one (headers are required)",
        h["problem"] is not None, str(h))

    files = [rt.TestFile(p) for p in (js_ok, js_bad, py_ok, ui)]
    def pick(**kw):
        return sorted(os.path.basename(f.path) for f in rt.select(files, **kw))
    row("RUN-004", "--changed picks the tests that cover a changed file",
        pick(changed=["bookMerge.js"]) == ["a.test.js"], str(pick(changed=["bookMerge.js"])))
    row("RUN-005", "--changed picks nothing for a file no test covers",
        pick(changed=["readme.txt"]) == [], str(pick(changed=["readme.txt"])))
    own = [os.path.relpath(js_bad, d)]
    row("RUN-006", "--changed picks a test file that itself changed",
        pick(changed=own, base=d) == ["b.test.js"], str(pick(changed=own, base=d)))
    row("RUN-007", "--tag picks by area", pick(tags=["dates"]) == ["b.test.js"], str(pick(tags=["dates"])))
    row("RUN-008", "--tier 1 leaves out tier 2", pick(tier=1) == ["a.test.js", "b.test.js", "test_c.py"], str(pick(tier=1)))
    row("RUN-009", "--tier all keeps every tier", pick(tier="all") == ["a.test.js", "b.test.js", "test_c.py", "test_e.py"],
        str(pick(tier="all")))

    ok, out = rt.run_file(rt.TestFile(js_ok))
    row("RUN-010", "a passing JS file reports success", ok and "1 passed, 0 failed" in out, out[-200:])
    ok, out = rt.run_file(rt.TestFile(js_bad))
    row("RUN-011", "a failing JS file reports failure", not ok and "SAMPLE-002" in out, out[-200:])
    row("RUN-012", "a failure doesn't stop the file — the next test still ran", "SAMPLE-003" in out, out[-200:])
    ok, out = rt.run_file(rt.TestFile(py_ok))
    row("RUN-013", "a passing Python file reports success", ok, out[-200:])

    # 7.29.1 (TODO 20261112-1755): the copy routine answers later (a promise), so a test may return one — the harness waits
    # for it. Before, a test's promise was ignored: it "passed" at once, and its later failure never reached the count.
    js_async = write("g.test.js", f"""// sample
// tags: dates, tier 1
// covers: uiHelpers.js
const {{ test, done }} = require('{HARNESS}');
test('SAMPLE-004', 'passes later', () => new Promise(r => setTimeout(r, 20)));
test('SAMPLE-005', 'fails later', () => new Promise((_, no) => setTimeout(() => no(new Error('late boom')), 20)));
test('SAMPLE-006', 'a plain test after them', () => {{}});
done();
""")
    ok, out = rt.run_file(rt.TestFile(js_async))
    row("RUN-030", "a test that returns a promise is waited for: its later failure is counted (2 passed, 1 failed)",
        not ok and "late boom" in out and "2 passed, 1 failed" in out, out[-300:])
    lines = [ln for ln in out.strip().splitlines() if ln.strip()]
    row("RUN-031", "the summary is the last line — printed after every test has finished",
        bool(lines) and lines[-1].strip() == "2 passed, 1 failed", out[-300:])
    js_hang = write("h.test.js", f"""// sample
// tags: dates, tier 1
// covers: uiHelpers.js
const {{ test, done }} = require('{HARNESS}');
test('SAMPLE-007', 'never finishes', () => new Promise(() => {{}}));
done();
""")
    ok, out = rt.run_file(rt.TestFile(js_hang))
    row("RUN-032", "a test whose promise never settles fails the file, by name — never a pass by not finishing",
        not ok and "SAMPLE-007" in out, out[-300:])

    ui_py = write("test_f.py", "# sample\n# tags: screen, tier 2\n# covers: readerwrangler.js\n"
                               "import sys\nprint('ran with', sys.executable)\n")
    ok, out = rt.run_file(rt.TestFile(ui_py))
    row("RUN-014", "a screen test (tier 2) runs with the project's venv Python",
        ok and ".venv" in out.replace("\\", "/"), out[-200:])
    saved, rt.VENV_PY = rt.VENV_PY, os.path.join(d, "no-such-venv", "python.exe")
    ok, out = rt.run_file(rt.TestFile(ui_py))
    rt.VENV_PY = saved
    row("RUN-015", "no venv → the screen test fails loud with the setup command (never skipped quietly)",
        not ok and "py -m venv .venv" in out, out[-200:])

    # --- Tier 3: the runner starts and stops its own local relay (7.28.0 post-mortem: stopping a relay by hand left four
    # processes serving its port). No real wrangler here (tier 1): a stand-in "relay" — a Python script that starts a
    # CHILD which serves the port (as wrangler's workerd does), then prints wrangler's ready line. Every process it starts
    # writes "<role> <id>" to a list, so the test can check each one is gone afterwards — by its own look, not the
    # runner's.
    standin = write("standin_relay.py", r'''import http.server, os, socket, subprocess, sys, time
mode, port, pids = sys.argv[1], int(sys.argv[2]), sys.argv[3]
def note(role):
    with open(pids, "a") as f:
        f.write(f"{role} {os.getpid()}\n")
def me(m):
    return [sys.executable, __file__, m, str(port), pids]
def child(m):
    return subprocess.Popen(me(m), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
def wait_served():
    for _ in range(100):
        try:
            socket.create_connection(("127.0.0.1", port), 0.2).close()
            return
        except OSError:
            time.sleep(0.1)
    sys.exit("the stand-in's server never came up")
if mode in ("serve", "serve-strict"):
    note("server")
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.end_headers(); self.wfile.write(b"stand-in relay")
        def log_message(self, *a):
            pass
    class Strict(http.server.HTTPServer):
        allow_reuse_address = False   # a taken port is refused, as wrangler's runtime refuses it
    srv = (Strict if mode == "serve-strict" else http.server.HTTPServer)(("127.0.0.1", port), H)
    open(pids + ".bound-" + os.environ.get("STANDIN_BOUND", str(os.getpid())), "w").close()
    srv.serve_forever()
elif mode == "strict":                # like wrangler on a taken port: its server can't start, so it stops, never ready
    note("relay")
    # The server's "bound" note is named by a token chosen HERE, never by the server's process id: a venv's
    # python.exe is a launcher that starts the real interpreter as a second process, so the id Popen returns isn't
    # the server's own os.getpid() — waiting on it hung 20 s every time under the venv (2026-11-23, RUN-057).
    bound = pids + ".bound-" + f"{os.getpid()}-{time.time_ns()}"
    os.environ["STANDIN_BOUND"] = bound.rsplit(".bound-", 1)[1]
    srv = child("serve-strict")
    while not os.path.exists(bound):
        if srv.poll() is not None:
            sys.exit("the stand-in's server couldn't take the port — stopping, as wrangler does")
        time.sleep(0.05)
    open(pids + ".ready-" + str(os.getpid()), "w").close()   # it got this far (standin_late: not the machine's then)
    print(f"[wrangler:info] Ready on http://127.0.0.1:{port}", flush=True)
    time.sleep(600)
elif mode == "middle":
    note("middle")
    child("serve")
    wait_served()                     # then exit: the server is left with no parent — it has escaped the tree
else:
    note("relay")
    if mode == "orphan":
        subprocess.run(me("middle"), stdin=subprocess.DEVNULL)
    else:
        child("serve")
    wait_served()
    if mode != "never":
        open(pids + ".ready-" + str(os.getpid()), "w").close()   # it got this far (standin_late)
        print(f"[wrangler:info] Ready on http://127.0.0.1:{port}", flush=True)
    time.sleep(600)
''')
    relay_test = write("test-relay-sample.py", "# sample\n# tags: relay, tier 3\n# covers: relay/relay-worker.js\n"
                       "import os, sys, urllib.request\nurl = os.environ.get('RELAY_URL', '')\n"
                       f"open({os.path.join(d, 'seen-url.txt')!r}, 'w').write(url)\n"
                       "print('answer:', urllib.request.urlopen(url, timeout=5).read().decode())\n")
    lr = rt.local_relay      # the runner's own copy (tools/local_relay.py), so its errors are the ones it catches

    def alive(pid):
        """Is a process with this id running? Asked of Windows directly (not the runner's stop-and-check code)."""
        import ctypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.restype = ctypes.c_void_p
        h = k32.OpenProcess(0x1000, False, int(pid))          # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            code = ctypes.c_ulong()
            return bool(k32.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(code))) and code.value == 259
        finally:
            k32.CloseHandle(ctypes.c_void_p(h))

    def running(pids=None):
        """Of these ids (default: every one a stand-in wrote), the ones still running — waited for up to 5 s, as a process
        its job ended may take a moment to leave. It must see this test's own id, or "nothing left running" would prove
        nothing (setup check)."""
        if not alive(os.getpid()):
            raise AssertionError(f"this test's own id {os.getpid()} reads as not running — can't check")
        end = time.monotonic() + 5
        while True:
            now = {int(p) for p in (pids or []) if alive(p)}
            if not now or time.monotonic() > end:
                return now
            time.sleep(0.1)

    def run_main(argv, mode=None, start_s=20):
        """main() on the sample tier-3 file, with the stand-in relay in `mode`. (exit code, printed text, {role: id})"""
        pids = os.path.join(d, f"pids-{mode}.txt")
        for p in [pids, os.path.join(d, "seen-url.txt")] + glob.glob(pids + ".ready-*"):
            if os.path.exists(p):
                os.remove(p)
        relay = (lambda: lr.LocalRelay(command=[sys.executable, standin, mode, "{port}", pids], cwd=d, start_s=start_s,
                                       stop_s=1)) if mode else None
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = rt.main(argv, files=[rt.TestFile(relay_test)], relay=relay)
        started = {}
        if os.path.exists(pids):
            for ln in open(pids).read().split("\n"):
                if ln.strip():
                    role, pid = ln.split()
                    started[role] = int(pid)
        seen = open(os.path.join(d, "seen-url.txt")).read() if os.path.exists(os.path.join(d, "seen-url.txt")) else None
        return code, buf.getvalue(), started, seen

    code, out, started, seen = run_main(["--tier", "3"], mode="ok")
    late = standin_late(out, os.path.join(d, "pids-ok.txt"), "20 s")
    judged_row("RUN-016", "with no --relay-url, tier 3 runs against a local relay the runner started — the file gets its "
               "address and the relay answers there",
               code == 0 and seen is not None and seen.startswith("http://127.0.0.1:") and "relay" in started
               and "server" in started,     # the sample file passes only when the address it was given answered
               f"exit {code}, url seen {seen!r}, started {started}: {out[-400:]}", late)
    port = int(seen.rsplit(":", 1)[1]) if seen and seen.startswith("http://127.0.0.1:") else None
    with socket.socket() as s:
        s.settimeout(0.5)
        port_free = port is not None and s.connect_ex(("127.0.0.1", port)) != 0
    now = running(started.values())
    left = [f"{role} {pid}" for role, pid in started.items() if pid in now]
    judged_row("RUN-017", "afterwards every process the relay started is gone — the relay AND its child — and the port is "
               "free", set(started) == {"relay", "server"} and not left and port_free,
               f"started {started}; still running {left}; port {port} free: {port_free}", late)   # (RUN-016's run)

    code, out, started, _ = run_main(["--tier", "3"], mode="never", start_s=1.5)
    now = running(started.values())
    left = [f"{role} {pid}" for role, pid in started.items() if pid in now]
    # The check needs the stand-in's server started within the 1.5 s (a tree to stop): one that wasn't is the machine's.
    late = ("the stand-in relay hadn't started its own server within 1.5 s — the machine was too slow; there was no "
            "tree to check the stop against") if "server" not in started and "within 1.5 s" in out else None
    judged_row("RUN-018", "a relay that never says it's ready fails the run loud — and what it started is stopped",
               code == 1 and "didn't say it was ready within 1.5 s" in out and set(started) == {"relay", "server"}
               and not left, f"exit {code}, started {started}, still running {left}: {out[-400:]}", late)

    code, out, started, _ = run_main(["--tier", "3"], mode="orphan")
    escaped = started.get("server")
    now = running(started.values())
    judged_row("RUN-019", "a child that escaped its parent (its parent exited) is still in the relay's job: it counts as "
               "the relay's own, the relay tests run against it — and the stop ends it with the rest",
               code == 0 and escaped is not None and escaped not in now and "middle" in started
               and open(os.path.join(d, "pids-orphan.txt")).read().count("relay ") == 1,   # one try
               f"exit {code}, started {started}, still running {now}: {out[-600:]}",
               standin_late(out, os.path.join(d, "pids-orphan.txt"), "20 s"))
    for pid in now:      # the test's own cleanup when that failed — by exact id, processes this test started
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)   # one process each — never /T

    def no_relay():
        raise AssertionError("a relay was started although --relay-url named one")
    if os.path.exists(os.path.join(d, "seen-url.txt")):
        os.remove(os.path.join(d, "seen-url.txt"))      # never read the previous test's address
    given_port = lr.free_port()
    given = f"http://127.0.0.1:{given_port}"
    srv = subprocess.Popen([sys.executable, standin, "serve", str(given_port), os.path.join(d, "pids-given.txt")],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        up = False
        for _ in range(100):
            try:
                socket.create_connection(("127.0.0.1", given_port), 0.2).close()
                up = True
                break
            except OSError:
                time.sleep(0.1)
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                code = rt.main(["--tier", "3", "--relay-url", given], files=[rt.TestFile(relay_test)], relay=no_relay)
        except AssertionError as e:
            code = str(e)
        seen = open(os.path.join(d, "seen-url.txt")).read() if os.path.exists(os.path.join(d, "seen-url.txt")) else None
        judged_row("RUN-020", "--relay-url given → no relay is started, and the file gets that address (as before)",
                   code == 0 and seen == given, f"exit {code}, url seen {seen!r}, given {given}: {buf.getvalue()[-300:]}",
                   None if up else "the stand-in relay this test started itself never answered on its port — the machine "
                                   "was too slow to start it")
    finally:
        srv.kill()      # the one process this test started (no children here)
        srv.wait(10)

    a = lr.WRANGLER_ARGS
    row("RUN-021", "the real relay is wrangler's LOCAL emulator on 127.0.0.1 — never the dev or production relay",
        "--local" in a and a[a.index("--ip") + 1] == "127.0.0.1" and "--remote" not in a and "{port}" in a, str(a))

    # --- "Ready" is proven against the relay's OWN process (2026-11-16, TODO "Faster sprints"): the free port is chosen,
    # then taken a moment later — and with screen tests in parallel, another run's relay can take it in between. The
    # screen tests' old relay took ANY answer on the port as "up" (the same race as the app server's — rw.py
    # App._server_is_ours). Here this test squats the first port the relay is given (this process listens there).
    def all_started(pids_file):
        """Every id the stand-in wrote — all tries — as [(role, id)]."""
        return ([tuple(ln.split()) for ln in open(pids_file).read().splitlines() if ln.strip()]
                if os.path.exists(pids_file) else [])

    def squatted_relay(mode, name):
        """Start the stand-in relay in `mode` with its FIRST port already taken by this process; (url or error, its
        LocalRelay, what served the url, the answer there, what stop() left, every (role, id) it started, the port)."""
        squat = socket.socket()
        squat.bind(("127.0.0.1", 0))
        squat.listen(16)
        squatted = squat.getsockname()[1]
        real_free_port, handed = lr.free_port, []

        def squatted_first():
            handed.append(1)
            return squatted if len(handed) == 1 else real_free_port()
        pids = os.path.join(d, f"pids-{name}.txt")
        url, served, answer, left, relay = None, set(), None, ["(not stopped)"], None
        lr.free_port = squatted_first
        try:
            relay = lr.LocalRelay(command=[sys.executable, standin, mode, "{port}", pids], cwd=d, start_s=20,
                                  stop_s=1, extra_args=["--var", "ALLOWED_ORIGINS:http://localhost:1"])
            url = relay.start()
            served = lr.port_owners(int(url.rsplit(":", 1)[1]))
            import urllib.request
            answer = urllib.request.urlopen(url, timeout=5).read()
        except Exception as e:      # noqa: BLE001 — a refusal (or, before the build, a TypeError): reported in the row
            url = f"{type(e).__name__}: {e}"
        finally:
            lr.free_port = real_free_port
            if relay is not None:
                left = relay.stop()
            still_squatting = os.getpid() in lr.port_owners(squatted)
            squat.close()
        return url, relay, served, answer, left, all_started(pids), squatted, still_squatting

    url, relay, served, answer, left, started, squatted, untouched = squatted_relay("ok", "squat")
    now = running([pid for _, pid in started])
    ours_left = [f"{role} {pid}" for role, pid in started if int(pid) in now]
    judged_row("RUN-052", "the local relay's ready line isn't taken on trust: it printed 'Ready' on its port while "
               "another process (here: this test — not in the relay's job, so not one of its own) listened there → "
               "not accepted; that process left alone; started again on new ports — the address it gives is served by "
               "processes in its job and nothing else; nothing it started is left running",
               url.startswith("http://127.0.0.1:") and not url.endswith(f":{squatted}") and served and relay is not None
               and served <= set(relay.ours) and answer == b"stand-in relay" and not left
               and sum(1 for r, _ in started if r == "relay") == 2 and not ours_left and untouched,
               f"url {url[:400]}, served by {served}, ours {sorted(relay.ours) if relay else None}, answer {answer!r}, "
               f"left {left}, started {started}, still running {ours_left}, squatter untouched {untouched}",
               standin_late(url, os.path.join(d, "pids-squat.txt"), "20 s"))
    url, relay2, served, answer, left, started, squatted, _ = squatted_relay("strict", "strict")
    now = running([pid for _, pid in started])
    ours_left = [f"{role} {pid}" for role, pid in started if int(pid) in now]
    # (2026-11-17: in the merge's run on the merged result this failed once — "the local relay didn't say it was ready
    # within 20 s" — a busy machine, the stand-in not yet at its ready line: now told apart by standin_late)
    judged_row("RUN-057", "a relay that stops before it's ready (wrangler on a taken port: 'The Workers runtime failed to "
               "start') is started again on new ports — the address it gives is served by processes it started and "
               "nothing else; every try's processes are gone afterwards",
               url.startswith("http://127.0.0.1:") and not url.endswith(f":{squatted}") and served and relay2 is not None
               and served <= set(relay2.ours) and answer == b"stand-in relay" and not left
               and sum(1 for r, _ in started if r == "relay") == 2 and not ours_left,
               f"url {url[:300]}, served by {served}, ours {sorted(relay2.ours) if relay2 else None}, answer {answer!r}, "
               f"left {left}, started {started}, still running {ours_left}",
               standin_late(url, os.path.join(d, "pids-strict.txt"), "20 s"))
    rw_src = open(os.path.join(ROOT, "test", "ui", "rw.py"), encoding="utf-8").read()
    row("RUN-053", "one relay launcher (Law 22): extra arguments reach the relay after its own (the screen tests' "
        "ALLOWED_ORIGINS), and the screen tests start theirs through tools/local_relay.py — rw.py has no copy of its own "
        "(no relay class, no taskkill)",
        relay is not None and getattr(relay, "args", [])[-2:] == ["--var", "ALLOWED_ORIGINS:http://localhost:1"]
        and "class LocalRelay" not in rw_src and "taskkill" not in rw_src and "local_relay.LocalRelay(" in rw_src,
        f"args {getattr(relay, 'args', None)}; rw.py has a relay class: {'class LocalRelay' in rw_src}, taskkill: "
        f"{'taskkill' in rw_src}")

    # --- A release run counts "skipped" as failed (TODO "Turn more of our working rules…", item 4; 7.28.0 post-mortem:
    # "31 passed, 2 skipped" read as a pass). Nothing skips today, so the test plants a reason through the runner's one
    # place that decides a skip (skip_reason) — keeping the original to put back.
    def run_with_skip(argv):
        saved = getattr(rt, "skip_reason", None)
        rt.skip_reason = lambda f: "SAMPLE-SKIP: the sample says it can't run here" if f.path == py_ok else None
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                code = rt.main(argv, files=[rt.TestFile(js_ok), rt.TestFile(py_ok)])
        except SystemExit as e:          # an unknown flag: argparse exits
            code = f"SystemExit {e.code}"
        finally:
            if saved is None:
                del rt.skip_reason
            else:
                rt.skip_reason = saved
        return code, buf.getvalue()

    code, out = run_with_skip(["--tier", "1", "--release"])
    row("RUN-022", "--release: a skipped file fails the run, naming the file and why",
        code == 1 and "test_c.py" in out and "SAMPLE-SKIP: the sample says it can't run here" in out
        and "a.test.js" in out, f"exit {code}: {out[-400:]}")
    code, out = run_with_skip(["--tier", "1"])
    row("RUN-023", "without --release a skip is reported as skipped and the run still passes (as before)",
        code == 0 and "1 skipped" in out and "test_c.py: skipped" in out, f"exit {code}: {out[-400:]}")
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            code = rt.main(["--tier", "1", "--release"], files=[rt.TestFile(js_ok), rt.TestFile(py_ok)])
    except SystemExit as e:
        code = f"SystemExit {e.code}"
    row("RUN-024", "--release with nothing skipped passes (the flag isn't a blanket failure)",
        code == 0 and "2 file(s) passed" in buf.getvalue(), f"exit {code}: {buf.getvalue()[-300:]}")

    # --- With no --tier: --id and --tag look in EVERY tier (2026-11-12, sprint 2: a screen test's ID said "No tests
    # match" because the default tier 1 was applied first); --changed stays tier 1 (the commit hook's budget is seconds);
    # nothing at all stays tier 1 (the default).
    ui_id = write("test_g.py", "# sample\n# tags: screen-sample, tier 2\n# covers: readerwrangler.js\n"
                               "test(\"SCREENSAMPLE-001\", \"this file's test\", lambda: None)\n")   # named as a test (RUN-063)
    tier3 = write("test-h.mjs", "// sample\n// tags: screen-sample, tier 3\n// covers: relay/relay-worker.js\n")
    pool = [rt.TestFile(p) for p in (js_ok, py_ok, ui_id, tier3)]

    def listed(argv, changed=None):
        saved_changed = rt.changed_files
        if changed is not None:
            rt.changed_files = lambda: changed
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rt.main(argv + ["--list"], files=pool)
        finally:
            rt.changed_files = saved_changed
        return sorted(os.path.basename(ln.split()[2]) for ln in buf.getvalue().splitlines()
                      if ln.strip().startswith("tier "))

    got = listed(["--id", "SCREENSAMPLE-001"])
    row("RUN-025", "--id with no --tier finds a screen test's ID (it said \"No tests match\")",
        got == ["test_g.py"], str(got))
    got = listed(["--tag", "screen-sample"])
    row("RUN-026", "--tag with no --tier looks in every tier", got == ["test-h.mjs", "test_g.py"], str(got))
    got = listed(["--id", "SCREENSAMPLE-001", "--tier", "1"])
    row("RUN-027", "--id with --tier 1 still looks in tier 1 only", got == [], str(got))
    got = listed(["--changed"], changed=["readerwrangler.js", "bookMerge.js"])
    row("RUN-028", "--changed with no --tier stays tier 1 (the commit hook's budget is seconds)",
        got == ["a.test.js"], str(got))
    got = listed([])
    row("RUN-029", "no flags at all still means tier 1", got == ["a.test.js", "test_c.py"], str(got))

    # --- --release refuses while any test still "differs today" (7.30.0, sprint 4): a differs_today mark (test/ui/
    # harness.py) is a decided behavior not built yet — fine while building, never in a release. The sample uses the REAL
    # harness, so the runner reads the very lines a screen test prints.
    ui_harness = os.path.join(ROOT, "test", "ui").replace("\\", "/")
    differs = write("test_i.py", f"""# sample
# tags: cells-sample, tier 1
# covers: readerwrangler.js
import sys
sys.path.insert(0, r"{ui_harness}")
from harness import differs_today, done, test
test("SAMPLE-010", "built", lambda: None)
def today():
    raise AssertionError("today it says the old words")
differs_today("SAMPLE-011", "decided, not built yet", today, "the old words")
differs_today("SAMPLE-012", "decided, not built yet either", today, "the old words")
done()
""")

    def run_differs(argv):
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                code = rt.main(argv, files=[rt.TestFile(js_ok), rt.TestFile(differs)])
        except SystemExit as e:
            code = f"SystemExit {e.code}"
        return code, buf.getvalue()

    code, out = run_differs(["--tier", "1", "--release"])
    row("RUN-033", "--release: a test that still differs from what was decided fails the run, naming each test and its file",
        code == 1 and "SAMPLE-011" in out and "SAMPLE-012" in out and "test_i.py" in out and "SAMPLE-010" not in out.split("release run")[-1],
        f"exit {code}: {out[-500:]}")
    code, out = run_differs(["--tier", "1"])
    row("RUN-034", "without --release the same run passes (while building, a 'differs today' mark is expected)",
        code == 0 and "2 differ today" in out, f"exit {code}: {out[-400:]}")

    # --- Results stamped with their commit (TODO "Faster sprints", item 2; 2026-11-16): every --tier run leaves a
    # record — the commit, anything uncommitted, what ran, each file's result — and --stamp says PROVEN only for a commit
    # whose tier 1 AND tier 2 passed in full, nothing skipped, on a clean tree. At review that check replaces a rerun.
    # Made-up records first (the judging alone), then the runner writing and reading real ones.
    A, B = "a" * 40, "b" * 40

    def rec(commit=A, tier="all", files=None, dirty=(), after=None, tags=(), ids=(), ended="2026-11-16T10:00:00",
            env=None):
        files = files if files is not None else [
            {"file": "test/x.test.js", "tier": 1, "result": "passed", "counts": "3 passed, 0 failed"},
            {"file": "test/ui/test_y.py", "tier": 2, "result": "passed", "counts": "5 passed, 0 failed"}]
        ok = all(f["result"] == "passed" for f in files)
        return {"commit": commit, "commit_after": after or commit, "uncommitted": {"before": list(dirty), "after": []},
                "ran": {"tier": tier, "tags": list(tags), "ids": list(ids), "release": False, "jobs": 4},
                "files": files, "problems": [], "started": "2026-11-16T09:55:00", "ended": ended,
                "result": "passed" if ok else "failed", **({"env": env} if env is not None else {})}

    def judged(records, commit=A):
        try:
            proven, lines = rt.judge(records, commit)
            return proven, "\n".join(lines)
        except Exception as e:      # noqa: BLE001 — not built yet: the row fails, naming why
            return None, f"{type(e).__name__}: {e}"

    t1 = [{"file": "test/x.test.js", "tier": 1, "result": "passed", "counts": "3 passed, 0 failed"}]
    t2 = [{"file": "test/ui/test_y.py", "tier": 2, "result": "passed", "counts": "5 passed, 0 failed"}]
    p, why = judged([rec()])
    p2, why2 = judged([rec(tier="1", files=t1), rec(tier="2", files=t2)])
    row("RUN-035", "--stamp: tiers 1 and 2 passed in full on exactly this commit, tree clean → PROVEN (one 'all' run, "
        "or a tier 1 run and a tier 2 run)", p is True and p2 is True, f"{p}: {why} | {p2}: {why2}")
    p, why = judged([rec(dirty=["M readerwrangler.js"])])
    p2, why2 = judged([rec(after=B)])
    row("RUN-036", "--stamp: anything uncommitted while it ran → NOT PROVEN, naming it (and so is a commit made "
        "during the run)", p is False and "readerwrangler.js" in why and p2 is False, f"{p}: {why} | {p2}: {why2}")
    p, why = judged([rec(commit=B)])
    row("RUN-037", "--stamp: a run on another commit proves nothing for this one → NOT PROVEN",
        p is False and "tier 1" in why, f"{p}: {why}")
    p, why = judged([rec(tier="2", files=t2)])
    p2, why2 = judged([rec(tier="1", files=t1), rec(tier="2", files=t2, ids=["CELL-005"])])
    row("RUN-038", "--stamp: tier 2 alone → NOT PROVEN (tier 1 never ran); a run narrowed by --id / --tag doesn't count "
        "as its tier", p is False and "tier 1" in why and p2 is False and "tier 2" in why2, f"{p}: {why} | {p2}: {why2}")
    bad = [dict(t1[0]), {"file": "test/ui/test_y.py", "tier": 2, "result": "failed", "counts": "4 passed, 1 failed"}]
    p, why = judged([rec(files=bad)])
    p2, why2 = judged([rec(ended="2026-11-16T09:00:00"), rec(files=bad, ended="2026-11-16T11:00:00")])
    row("RUN-039", "--stamp: a failed file → NOT PROVEN, naming it — and a later failure on the same commit beats an "
        "earlier pass (a one-time failure is read, not rerun away)",
        p is False and "test_y.py" in why and p2 is False, f"{p}: {why} | {p2}: {why2}")
    sk = [dict(t1[0]), {"file": "test/ui/test_y.py", "tier": 2, "result": "skipped", "why": "no browser"}]
    p, why = judged([rec(files=sk)])
    row("RUN-040", "--stamp: a skipped file → NOT PROVEN, naming it", p is False and "test_y.py" in why, f"{p}: {why}")
    # A run with RW_CELLS set ran only some cells (2026-11-16): its record looked like a full run and the stamp said
    # PROVEN. The record notes the variables that change a run; a narrowing one makes it narrowed, like --id / --tag.
    p, why = judged([rec(env={"RW_CELLS": "CELL-005,CELL-019"})])
    p2, why2 = judged([rec(env={"RW_HEADED": "1", "RW_BROWSER": "msedge", "RW_TEST_SLOTS": "2"})])
    p3, why3 = judged([rec(), rec(env={"RW_CELLS": "CELL-005"}, ended="2026-11-16T11:00:00")])
    row("RUN-058", "--stamp: a run with RW_CELLS set (only some cells ran) doesn't count as its tier's full run → NOT "
        "PROVEN, naming the variable and its value; a run with only variables that don't narrow (RW_HEADED, RW_BROWSER, "
        "RW_TEST_SLOTS) is still PROVEN and shows them; a full run on the same commit still counts",
        p is False and "tier 2" in why and "RW_CELLS=CELL-005,CELL-019" in why
        and p2 is True and "RW_BROWSER=msedge" in why2 and p3 is True,
        f"{p}: {why} | {p2}: {why2} | {p3}: {why3}")

    # A commit that changes only files the app doesn't use (Ron, 2026-12-30: "If it doesn't affect the app, we don't
    # need to run a test after changing it") is proven by the proven commit before it — TODO.md, CLAUDE.md, docs/,
    # post-mortems/; the tier 1 tests that read those files still run at its commit (--changed, their covers lines).
    C = "c" * 40
    changes = {B: ["TODO.md", "docs/design/HOW-WE-WORK.md"], C: ["TODO.md", "readerwrangler.js"]}

    def judged_docs(records, commit, ancestors):
        try:
            proven, lines = rt.judge_docs_only(records, commit, ancestors, lambda a: changes[a])
            return proven, "\n".join(lines)
        except Exception as e:      # noqa: BLE001 — not built yet: the row fails, naming why
            return None, f"{type(e).__name__}: {e}"
    p, why = judged_docs([rec(commit=B)], A, [B])
    p2, why2 = judged_docs([rec(commit=C)], A, [C])
    p3, why3 = judged_docs([rec(commit=C)], A, [B, C])
    p4, why4 = judged_docs([rec(commit=B, files=bad)], A, [B])
    row("RUN-107", "--stamp: a commit whose only changes since a PROVEN commit are in files the app doesn't use (TODO.md, "
        "CLAUDE.md, docs/, post-mortems/) → PROVEN, naming that commit and the files; an app file changed since → NOT "
        "PROVEN (also when it changed further back); the earlier commit NOT PROVEN → NOT PROVEN",
        p is True and B[:12] in why and "HOW-WE-WORK.md" in why and p2 is False and p3 is False and p4 is False,
        f"{p}: {why} | {p2}: {why2} | {p3}: {why3} | {p4}: {why4}")
    row("RUN-108", "the files the app doesn't use: TODO.md, CLAUDE.md, docs/…, post-mortems/… — never a page, a script, "
        "a test, the CHANGELOG or the README (a page shows them)",
        all(rt.app_unused(f) for f in ["TODO.md", "CLAUDE.md", "docs/design/GLOSSARY.md", "post-mortems/v7.40.0.md"])
        and not any(rt.app_unused(f) for f in ["readerwrangler.js", "security.html", "test/test_x.py", "CHANGELOG.md",
                                                 "README.md", "docs.html", "tools/run_tests.py"])
        if hasattr(rt, "app_unused") else False, "app_unused missing" if not hasattr(rt, "app_unused") else "")

    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    rdir = os.path.join(d, "results")
    os.makedirs(rdir)

    def records_in(folder):
        try:
            return rt.read_records(folder)
        except Exception as e:      # noqa: BLE001
            return f"{type(e).__name__}: {e}"

    def quiet_main(argv, **kw):
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                code = rt.main(argv, **kw)
        except SystemExit as e:
            code = f"SystemExit {e.code}"
        except TypeError as e:      # main() without the new parameters yet
            code = f"TypeError {e}"
        return code, buf.getvalue()

    code, out = quiet_main(["--tier", "1"], files=[rt.TestFile(js_ok), rt.TestFile(js_bad)], results=rdir)
    got = records_in(rdir)
    r0 = got[0] if isinstance(got, list) and len(got) == 1 else {}
    res = {f.get("file", "").rsplit("/", 1)[-1]: f.get("result") for f in r0.get("files", [])}
    row("RUN-041", "a --tier run leaves one record: the commit it ran on, what was uncommitted, what ran, each file's "
        "result, start and end, the overall result",
        r0.get("commit") == head and isinstance(r0.get("uncommitted", {}).get("before"), list)
        and r0.get("ran", {}).get("tier") == "1" and res == {"a.test.js": "passed", "b.test.js": "failed"}
        and r0.get("result") == "failed" and r0.get("started") and r0.get("ended"),
        f"exit {code}; records: {str(got)[:500]}")
    # The same through the path a real run takes — files discovered, the record in this copy's folder (results_dir) —
    # with both swapped for the test (originals kept): the first build checked "were files given?" AFTER discovery had
    # filled them in, so a real run left no record while the sample runs above did.
    real_dir = os.path.join(d, "real-results")
    saved_discover, saved_results_dir = rt.discover, rt.results_dir
    rt.discover, rt.results_dir = (lambda root=None: [rt.TestFile(js_ok)]), (lambda root=None: real_dir)
    try:
        code, out = quiet_main(["--tier", "1"])
    finally:
        rt.discover, rt.results_dir = saved_discover, saved_results_dir
    got = records_in(real_dir)
    row("RUN-051", "a real run (its files found by the runner, no folder given) leaves its record in this working copy's "
        "folder and says so", isinstance(got, list) and len(got) == 1 and "· recorded for" in out,
        f"exit {code}; {str(got)[:200]}: {out[-300:]}")
    saved_changed = rt.changed_files
    rt.changed_files = lambda: ["bookMerge.js"]
    try:
        quiet_main(["--changed"], files=[rt.TestFile(js_ok)], results=rdir)
        quiet_main(["--tier", "1", "--list"], files=[rt.TestFile(js_ok)], results=rdir)
    finally:
        rt.changed_files = saved_changed
    got2 = records_in(rdir)
    quick2 = records_in(os.path.join(rdir, rt.QUICK_SHELF)) if hasattr(rt, "QUICK_SHELF") else "no QUICK_SHELF yet"
    # (2026-11-18, Ron: "Absolutely record them. Why would you not???" — a --changed run left no record until then; it
    # goes on its own shelf, which the full-run logic never reads: RUN-102.)
    row("RUN-042", "--list leaves no record; the commit hook's --changed run leaves one — on the quick shelf "
        "(rw-test-results/quick/), never among the full runs' records",
        isinstance(got2, list) and len(got2) == 1 and isinstance(quick2, list) and len(quick2) == 1
        and (quick2[0].get("ran") or {}).get("changed") is True, f"{str(got2)[:300]} | quick: {str(quick2)[:300]}")
    # The record notes every variable that changes a run, with its value (RUN-058 judges them) — and says at once that a
    # narrowed run proves nothing. One set (RW_CELLS) and one that doesn't narrow (RW_BROWSER); both put back after.
    edir = os.path.join(d, "env-results")
    saved_env = {k: os.environ.get(k) for k in ("RW_CELLS", "RW_BROWSER")}
    os.environ.update({"RW_CELLS": "CELL-005", "RW_BROWSER": "msedge"})
    try:
        code, out = quiet_main(["--tier", "1"], files=[rt.TestFile(js_ok)], results=edir)
    finally:
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    got3 = records_in(os.path.join(edir, getattr(rt, "QUICK_SHELF", "quick")))    # narrowed: on the quick shelf (RUN-102)
    env3 = got3[0].get("env") if isinstance(got3, list) and len(got3) == 1 else None
    row("RUN-059", "a run's record notes the variables that change a run, with their values (RW_CELLS=CELL-005, "
        "RW_BROWSER=msedge), and the run says it was narrowed",
        # (and this file's own slots folder, set at its top — every run here has it)
        env3 == {"RW_CELLS": "CELL-005", "RW_BROWSER": "msedge", "RW_TEST_SLOTS_DIR": SELF_SLOTS}
        and "RW_CELLS=CELL-005" in out,
        f"exit {code}; env {env3}; {out[-300:]}")

    sdir = os.path.join(d, "stamp-results")
    os.makedirs(sdir)

    def stamp_with(records):
        for name in os.listdir(sdir):
            os.remove(os.path.join(sdir, name))
        for i, r in enumerate(records):
            with open(os.path.join(sdir, f"made-up-{i}.json"), "w", encoding="utf-8") as f:
                f.write(__import__("json").dumps(r))
        return quiet_main(["--stamp"], results=sdir)

    code, out = stamp_with([rec(commit=head)])
    code2, out2 = stamp_with([rec(commit=head, dirty=["?? scratch.txt"])])
    row("RUN-043", "py tools/run_tests.py --stamp (HEAD by default): PROVEN and exit 0 — or NOT PROVEN, why, and exit 1",
        code == 0 and "PROVEN" in out and "NOT PROVEN" not in out
        and code2 == 1 and "NOT PROVEN" in out2 and "scratch.txt" in out2,
        f"exit {code}: {out[-300:]} | exit {code2}: {out2[-300:]}")

    # Per working copy, outside the working tree: git's own folder for that copy (a worktree has its own).
    repo, wt = os.path.join(d, "repo"), os.path.join(d, "wt")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.hooksPath=" + os.path.join(d, "no-hooks")]
    os.makedirs(repo)
    # Run from the commit hook, git's own variables (GIT_DIR, GIT_INDEX_FILE…) would point every git command here at
    # THIS project's repository — so the throwaway repo's commands run without them (found 2026-11-16, first commit).
    git_vars = {k: v for k, v in os.environ.items() if k.startswith("GIT_")}
    for k in git_vars:
        del os.environ[k]
    try:
        for args in (["init", "-q"], ["commit", "-q", "--allow-empty", "-m", "one"], ["worktree", "add", "-q", wt]):
            subprocess.run(git + args, cwd=repo, capture_output=True)
        dm, dw = rt.results_dir(repo), rt.results_dir(wt)
    except Exception as e:      # noqa: BLE001
        dm, dw = None, f"{type(e).__name__}: {e}"
    finally:
        os.environ.update(git_vars)
    norm = lambda p: os.path.normcase(os.path.abspath(p)) if isinstance(p, str) else ""   # noqa: E731
    in_git = lambda p: os.sep + ".git" + os.sep in norm(p) + os.sep                        # noqa: E731
    row("RUN-044", "the records live in git's folder for each working copy — one for the main folder, another for a "
        "worktree — never in the working tree",
        dm and dw and norm(dm) != norm(dw) and in_git(dm) and in_git(dw) and not norm(dw).startswith(norm(wt) + os.sep),
        f"main: {dm} | worktree: {dw}")

    # --- Screen tests in parallel, under a machine-wide limit (item 1). The slots: an OS file lock per slot, so a run
    # that dies frees its slot; a run waiting for one says so, naming the holders.
    import importlib
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    ts = importlib.import_module("test_slots")
    sl = ts.Slots(count=1, folder=os.path.join(d, "slots"))
    first = sl.acquire("first-holder")
    waits = []
    second = sl.try_acquire("second")
    holder = subprocess.Popen([sys.executable, "-c", "import sys,time; sys.path.insert(0, sys.argv[1]); import test_slots as t; "
                               "s = t.Slots(count=1, folder=sys.argv[2]).acquire('crash-holder'); print('held', flush=True); "
                               "time.sleep(600)", os.path.join(ROOT, "tools"), os.path.join(d, "slots2")],
                              stdout=subprocess.PIPE, text=True)
    first.release()
    third = sl.acquire("third", on_wait=waits.append, poll_s=0.05)
    row("RUN-045", "a slot is held: with 1 slot a second run can't take it; released, it's free again",
        second is None and third is not None, f"second {second}, third {third}")
    third.release()
    import threading
    t_hold = sl.acquire("holder-A")
    threading.Timer(0.5, t_hold.release).start()
    sl.acquire("waiter", on_wait=waits.append, poll_s=0.05).release()
    row("RUN-046", "a run waiting for a slot says so once, naming who holds it",
        len(waits) == 1 and "waits for a test slot" in waits[0] and "holder-A" in waits[0], str(waits))
    held = holder.stdout.readline().strip() == "held"
    sl2 = ts.Slots(count=1, folder=os.path.join(d, "slots2"))
    taken = sl2.try_acquire("while-held")
    holder.kill()           # the one process this test started, by its exact id (no children)
    holder.wait(10)
    # The venv's python.exe is a launcher: its real child — the one holding the lock — ends a moment after it (the
    # RUN-057 lesson; under load the slot was still held at the one check, 2026-12-06). Waited for, never a moment.
    freed = wait_until(lambda: sl2.try_acquire("after-crash"), "the dead holder's slot to free", last=True)
    row("RUN-047", "a holder that dies frees its slot by itself — nothing stale to clean up",
        held and taken is None and freed is not None, f"held {held}, taken while held {taken}, after {freed}")
    for s in (freed,):
        if s:
            s.release()
    saved_env = os.environ.get("RW_TEST_SLOTS")
    os.environ["RW_TEST_SLOTS"] = "7"
    n7 = ts.slot_count()
    os.environ["RW_TEST_SLOTS"] = "nonsense"
    nbad = ts.slot_count()
    if saved_env is None:
        del os.environ["RW_TEST_SLOTS"]
    else:
        os.environ["RW_TEST_SLOTS"] = saved_env
    row("RUN-048", "6 slots on the PC by default (the most browsers at once a run may choose); RW_TEST_SLOTS overrides",
        n7 == 7 and nbad == 6 and ts.DEFAULT_SLOTS == 6, f"{n7}, {nbad}")

    # Two files that can only pass TOGETHER: each waits for the other's mark — run one after the other, the first gives
    # up. A CONDITION under a generous limit, never a moment (TESTING.md §3; TODO tooling 11.4, 2026-11-18 — the wait was
    # a fixed 20 s, which a busy machine starting the partner late could fail): only a real failure waits PAIR_LIMIT_S.
    # A file that gives up says how long it waited, and partner_late() tells a partner the runner started with it but the
    # machine made too slow (the machine's: stopped) from a pair the runner ran one after the other (a failure). The
    # failing one prints several detail lines, which must come out together, never interleaved.
    PAIR_LIMIT_S = 180

    def pair_file(name, me, other, fail=False, limit=PAIR_LIMIT_S, mark_after=None):
        """mark_after: a file this one waits for (up to PAIR_LIMIT_S) before putting down its own mark — a partner slower
        than the other's whole wait, on purpose (RUN-094)."""
        return write(name, f"""# sample
# tags: parallel-sample, tier 1
# covers: tools/run_tests.py
import os, sys, time
def appears(path, limit):
    end = time.time() + limit
    while not os.path.exists(path):
        if time.time() > end:
            return False
        time.sleep(0.05)
    return True
{f'appears({mark_after!r}, {PAIR_LIMIT_S})' if mark_after else ''}
open(os.path.join({d!r}, {me!r}), "w").close()
if not appears(os.path.join({d!r}, {other!r}), {limit}):
    open(os.path.join({d!r}, {me!r} + ".gave-up"), "w").close()
    print("  ✗ PAIR-001 the other file never ran at the same time — waited {limit:g} s"); print("0 passed, 1 failed")
    sys.exit(1)
for i in range(5):
    print("  {'✗' if fail else '✓'} {me}-line", i, flush=True)
    time.sleep(0.05)
print("{'0 passed, 1 failed' if fail else '1 passed, 0 failed'}")
sys.exit({1 if fail else 0})
""")

    def pair_run(argv, pair):
        """quiet_main() on a pair, noting when the runner started each file (its run_process — the original kept and put
        back): (exit code, printed text, {file name: when})."""
        launched, real_run_process = {}, rt.run_process

        def noting(tf, *args, **kw):
            launched[os.path.basename(tf.path)] = time.time()
            return real_run_process(tf, *args, **kw)
        rt.run_process = noting
        try:
            code, out = quiet_main(argv, files=[rt.TestFile(p) for p in pair])
        finally:
            rt.run_process = real_run_process
        return code, out, launched
    pa, pb = pair_file("pa.test_pair.py", "PA", "PB"), pair_file("pb.test_pair.py", "PB", "PA", fail=True)
    code, out, launched = pair_run(["--tier", "1", "--jobs", "2"], [pa, pb])
    pb_lines = [i for i, ln in enumerate(out.splitlines()) if "PB-line" in ln]
    judged_row("RUN-049", "--jobs 2 runs two files at the same time; the failing one's lines come out together; the summary "
               "line is the same as ever",
               "Tests: 1 file(s) passed, 1 failed" in out and code == 1 and len(pb_lines) == 5
               and pb_lines == list(range(pb_lines[0], pb_lines[0] + 5)) and "PAIR-001" not in out,
               f"exit {code}, started {launched}: {out[-700:]}", partner_late(out, launched, PAIR_LIMIT_S))
    # partner_late both ways, for real, with a 1 s wait: a partner the runner started with its pair but that puts its mark
    # down only once the other has given up (the machine's slowness, made on purpose) → the machine's; a pair run one after
    # the other (--jobs 1: the overlap broken) → the runner's. And made-up cases (a wait cut short, one file).
    qa = pair_file("qa.test_pair.py", "QA", "QB", limit=1)
    qb = pair_file("qb.test_pair.py", "QB", "QA", limit=1, mark_after=os.path.join(d, "QA.gave-up"))
    q_code, q_out, q_launched = pair_run(["--tier", "1", "--jobs", "2"], [qa, qb])
    sa, sb = pair_file("sa.test_pair.py", "SA", "SB", limit=1), pair_file("sb.test_pair.py", "SB", "SA", limit=1)
    s_code, s_out, s_launched = pair_run(["--tier", "1", "--jobs", "1"], [sa, sb])
    gave = "  ✗ PAIR-001 the other file never ran at the same time — waited 180 s"
    made_up = [partner_late(gave, {"a": 0.0, "b": 0.4}, 180), partner_late(gave, {"a": 0.0, "b": 181.0}, 180),
               partner_late(gave.replace("180 s", "20 s"), {"a": 0.0, "b": 0.4}, 180),
               partner_late(gave, {"a": 0.0}, 180)]
    row("RUN-094", "RUN-049's judge (partner_late): a file that waited its whole time for a partner the runner started with "
        "it is the machine's slowness; a pair the runner ran one after the other is the runner's failure; a wait cut short, "
        "or one file, is no lateness",
        q_code == 1 and "waited 1 s" in q_out and bool(partner_late(q_out, q_launched, 1))
        and s_code == 1 and "waited 1 s" in s_out and len(s_launched) == 2 and partner_late(s_out, s_launched, 1) is None
        and bool(made_up[0]) and made_up[1:] == [None, None, None],
        f"late: exit {q_code}, started {q_launched}: {q_out[-300:]} | one after the other: exit {s_code}, started "
        f"{s_launched}: {s_out[-300:]} | made up: {made_up}")

    # Screen tests (tier 2) each hold a slot: with 1 slot on the PC, two tier-2 files never overlap — even with --jobs 2.
    def timed_file(name):
        # 2026-11-17: ONE file per process (two processes appending to one file can lose a line on Windows — RUN-079
        # failed so under a busy merge run), and a handshake instead of a fixed window: each waits (up to 5 s) until
        # another stand-in has started, so two files that really run side by side always overlap, and a busy machine
        # starting the second late can't make them look apart. Run one after the other, the first waits out the 5 s.
        return write(name, f"""# sample
# tags: slot-sample, tier 2
# covers: tools/run_tests.py
import glob, os, time
mine = os.path.join({d!r}, "times-{name}-%d.txt" % os.getpid())
with open(mine, "w") as f:
    f.write(f"{name} start {{time.time()}}\\n")
deadline = time.time() + 5
while time.time() < deadline and not [p for p in glob.glob(os.path.join({d!r}, "times-*.txt"))
                                      if not os.path.basename(p).startswith("times-{name}-")]:
    time.sleep(0.05)
time.sleep(0.2)
with open(mine, "a") as f:
    f.write(f"{name} end {{time.time()}}\\n")
print("1 passed, 0 failed")
""")

    def read_spans():
        spans = {}
        for p in glob.glob(os.path.join(d, "times-*.txt")):
            for ln in open(p).read().split("\n"):
                if ln.strip():
                    n_, what, t = ln.split()
                    spans.setdefault(n_, {})[what] = float(t)
        return spans

    def clear_spans():
        for p in glob.glob(os.path.join(d, "times-*.txt")):
            os.remove(p)
    ta, tb = timed_file("test_ta.py"), timed_file("test_tb.py")
    one = ts.Slots(count=1, folder=os.path.join(d, "slots3"))
    clear_spans()
    code, out = quiet_main(["--tier", "2", "--jobs", "2"], files=[rt.TestFile(ta), rt.TestFile(tb)], slots=one)
    spans = read_spans()
    s = sorted(spans.values(), key=lambda x: x.get("start", 0))
    apart = len(s) == 2 and all("start" in x and "end" in x for x in s) and s[0]["end"] <= s[1]["start"]
    row("RUN-050", "screen-test files each hold a slot: with 1 slot two tier-2 files run one after the other, and the "
        "waiting one says so", code == 0 and apart and "waits for a test slot" in out, f"exit {code}, spans {spans}: {out[-400:]}")

    # --- One file split across processes (2026-11-16, TODO "Faster sprints"): test_cells.py alone set tier 2's time. A
    # file whose header says `shards: N` lists its cells (--list-cells, running nothing) and runs as N processes, each
    # with RW_CELLS set to its share and each holding a test slot; the file's result is the sum, its lines together.
    def shard_file(name, fail_cell=None, n=3, cells=7, lists=True):
        # Its cell IDs written out in the file as test names, as test_cells.py's add(<its ID>, …) calls are — --id finds a
        # file where it names the ID as a test (RUN-063). Each sample also names SHARD-099 as a test that is no cell (as
        # test_cells.py's CELL-058, the console check every process runs), and SHARD-098 only in a comment.
        cell_rows = "".join(f'    ("SHARD-{i:03d}", "a cell"),\n' for i in range(1, cells + 1))
        return write(name, f"""# sample
# tags: shard-sample, tier 2
# covers: tools/run_tests.py
# shards: {n}
# SHARD-098 is named here, in a comment only — it is no test of this file
import os, sys, time
ROWS = [
{cell_rows}]
NOT_A_CELL = ("SHARD-099", "a test every process runs — not one of the cells")
CELLS = [r[0] for r in ROWS]
if "--list-cells" in sys.argv:
    {'print(chr(10).join(CELLS))' if lists else 'print("no list here"); sys.exit(1)'}
    sys.exit(0)
only = [x for x in os.environ.get("RW_CELLS", "").split(",") if x]
mine = [c for c in CELLS if not only or c in only]
# one note per process (2026-11-16: three processes appending to ONE file lost a line under load — on Windows an
# append from separate processes can overwrite another's), its start time now and its end time after the work
note = os.path.join({d!r}, {name!r} + ".%d.log" % os.getpid())
with open(note, "w") as f:
    f.write(f"{{os.getpid()}} {{','.join(mine)}} {{time.time()}}")
time.sleep(0.4)
with open(note, "a") as f:
    f.write(f" {{time.time()}}\\n")
bad = [c for c in mine if c == {fail_cell!r}]
for c in mine:
    print(("  ✗ " if c in bad else "  ✓ ") + c + " a cell")
    if c in bad:
        print("      the detail of " + c)
print(f"{{len(mine) - len(bad)}} passed, {{len(bad)}} failed")
sys.exit(1 if bad else 0)
""")

    def shard_runs(name):
        notes = [os.path.join(d, f) for f in os.listdir(d) if f.startswith(name + ".") and f.endswith(".log")]
        return [open(p).read().split() for p in sorted(notes)]

    def all_at_once(runs):
        """Every shard started before any shard finished — they overlapped (no fixed time limit, so load can't break it)."""
        return len(runs) > 1 and all(len(r) == 4 for r in runs) and max(float(r[2]) for r in runs) < min(float(r[3]) for r in runs)

    sh_ok = shard_file("test_shards_ok.py")
    four = ts.Slots(count=4, folder=os.path.join(d, "slots4"))
    shard_rec = os.path.join(d, "shard-results")
    code, out = quiet_main(["--tier", "2", "--jobs", "4"], files=[rt.TestFile(sh_ok)], slots=four, results=shard_rec)
    runs = shard_runs("test_shards_ok.py")
    shares_seen = sorted(r[1] for r in runs)
    every = sorted(c for r in runs for c in r[1].split(","))
    starts = sorted(float(r[2]) for r in runs)
    got = records_in(shard_rec)
    entries = [f for r in got for f in r.get("files", [])] if isinstance(got, list) else []
    row("RUN-054", "a file with 'shards: 3' runs as 3 processes at once, each with its share of the cells in RW_CELLS (all "
        "of them, none twice); one line for the file with the summed counts; one entry in the record",
        code == 0 and len(runs) == 3 and every == [f"SHARD-{i:03d}" for i in range(1, 8)] and len(set(every)) == 7
        and all_at_once(runs) and out.count("test_shards_ok.py") == 1 and "7 passed, 0 failed" in out
        and len(entries) == 1 and entries[0].get("result") == "passed" and len(entries[0].get("shards") or []) == 3,
        f"exit {code}, shares {shares_seen}, starts {starts}, entries {str(entries)[:300]}: {out[-500:]}")

    sh_bad = shard_file("test_shards_bad.py", fail_cell="SHARD-005")
    code, out = quiet_main(["--tier", "2", "--jobs", "4"], files=[rt.TestFile(sh_bad), rt.TestFile(sh_ok)], slots=four,
                           results=shard_rec)
    lines = out.splitlines()
    head = next((i for i, ln in enumerate(lines) if "test_shards_bad.py" in ln), None)
    block = lines[head:head + 4] if head is not None else []
    got = records_in(shard_rec)
    last = got[-1] if isinstance(got, list) and got else {}
    res = {f.get("file", "").rsplit("/", 1)[-1]: f.get("result") for f in last.get("files", [])}
    row("RUN-055", "a failing shard fails its file: the file's line shows the sum (6 passed, 1 failed), the failing "
        "shard's lines come right under it, together, naming the shard; the record and the stamp see one failed file",
        code == 1 and head is not None and "6 passed, 1 failed" in lines[head] and any(" of 3" in ln for ln in block)
        and any("SHARD-005" in ln for ln in block) and any("the detail of SHARD-005" in ln for ln in block)
        and "Tests: 1 file(s) passed, 1 failed" in out
        and res == {"test_shards_bad.py": "failed", "test_shards_ok.py": "passed"},
        f"exit {code}, record {res}: {out[-700:]}")

    sh_nolist = shard_file("test_shards_nolist.py", lists=False)
    code, out = quiet_main(["--tier", "2"], files=[rt.TestFile(sh_nolist)], slots=four)
    nolist_runs = shard_runs("test_shards_nolist.py")
    sh_small = shard_file("test_shards_small.py", n=5, cells=2)
    code2, out2 = quiet_main(["--tier", "2"], files=[rt.TestFile(sh_small)], slots=four)
    small_runs = shard_runs("test_shards_small.py")
    saved_cells = os.environ.get("RW_CELLS")
    os.environ["RW_CELLS"] = "SHARD-002"
    try:
        code3, out3 = quiet_main(["--tier", "2"], files=[rt.TestFile(shard_file("test_shards_narrow.py"))], slots=four)
    finally:
        if saved_cells is None:
            del os.environ["RW_CELLS"]
        else:
            os.environ["RW_CELLS"] = saved_cells
    narrow_runs = shard_runs("test_shards_narrow.py")
    bad_header = write("test_shards_header.py", "# sample\n# tags: shard-sample, tier 2\n# covers: tools/run_tests.py\n"
                                                "# shards: many\nprint('1 passed, 0 failed')\n")
    row("RUN-056", "shards, the edges: a file that can't list its cells fails loud (never run whole, quietly); more shards "
        "than cells → one process per cell; RW_CELLS already set (a narrow run) → one process, as asked; a shards: line "
        "that isn't a number is a header problem",
        code == 1 and "list" in out and not nolist_runs and code2 == 0 and len(small_runs) == 2
        and code3 == 0 and len(narrow_runs) == 1 and narrow_runs[0][1] == "SHARD-002"
        and rt.TestFile(bad_header).problem and "shards" in rt.TestFile(bad_header).problem,
        f"no list: exit {code}, runs {nolist_runs}: {out[-200:]} | small: exit {code2}, runs {small_runs} | narrow: exit "
        f"{code3}, runs {narrow_runs} | header problem: {rt.TestFile(bad_header).problem}")

    # --- --id narrows a sharded file to the cells it names (2026-11-16, TODO tooling item 6): an --id naming one cell ran
    # all of test_cells.py (3 shards, ~132 cells) — only RW_CELLS narrowed it. (No real test ID is written here: --id
    # picks every file whose text names it, this one included.) Now an --id naming cells of a sharded file runs
    # that file as ONE process with RW_CELLS = exactly those cells; the run is narrowed by --id (its record says so — and
    # notes no RW_CELLS of its own: the runner set it for that one process, not in its environment).
    id_rec = os.path.join(d, "id-results")
    sh_id1 = shard_file("test_shards_id1.py")
    code, out = quiet_main(["--id", "SHARD-005"], files=[rt.TestFile(sh_id1), rt.TestFile(js_ok)], slots=four,
                           results=id_rec)
    id1_runs = shard_runs("test_shards_id1.py")
    got = records_in(os.path.join(id_rec, getattr(rt, "QUICK_SHELF", "quick")))   # narrowed: on the quick shelf (RUN-102)
    r1 = got[-1] if isinstance(got, list) and got else {}
    row("RUN-060", "--id naming one cell of a sharded file: ONE process, RW_CELLS = that cell, only it ran; the record "
        "says narrowed by --id (no RW_CELLS of its own in the environment noted) — so it proves nothing for its tier",
        code == 0 and len(id1_runs) == 1 and id1_runs[0][1] == "SHARD-005" and "1 passed, 0 failed" in out
        and "a.test.js" not in out and (r1.get("ran") or {}).get("ids") == ["SHARD-005"]
        and "RW_CELLS" not in (r1.get("env") or {}) and rt.narrowed_by(r1) == ["--id SHARD-005"]
        and "narrowed by --id SHARD-005" in out and "RW_CELLS" not in os.environ,
        f"exit {code}, runs {id1_runs}, record ran {r1.get('ran')} env {r1.get('env')}: {out[-500:]}")

    sh_id2 = shard_file("test_shards_id2.py")
    code, out = quiet_main(["--id", "SHARD-006", "--id", "SHARD-002"], files=[rt.TestFile(sh_id2)], slots=four)
    id2_runs = shard_runs("test_shards_id2.py")
    row("RUN-061", "--id naming two cells of a sharded file: both, in the file's order, in ONE process",
        code == 0 and len(id2_runs) == 1 and id2_runs[0][1] == "SHARD-002,SHARD-006" and "2 passed, 0 failed" in out,
        f"exit {code}, runs {id2_runs}: {out[-400:]}")

    sh_id3 = shard_file("test_shards_id3.py")
    code, out = quiet_main(["--id", "NOPE-001"], files=[rt.TestFile(sh_id3), rt.TestFile(js_ok)], slots=four)
    code2, out2 = quiet_main(["--id", "SHARD-099"], files=[rt.TestFile(sh_id3)], slots=four)
    id3_runs = shard_runs("test_shards_id3.py")
    row("RUN-062", "--id naming no test anywhere: nothing runs and it says so (as before); an --id naming a test of a "
        "sharded file that is no cell of it (SHARD-099, as CELL-058 in test_cells.py) leaves the file out, saying why — "
        "never runs it whole",
        code == 0 and "No tests match." in out and code2 == 0 and "No tests match." in out2 and "SHARD-099" in out2
        and not id3_runs,
        f"exit {code}: {out[-200:]} | exit {code2}: {out2[-300:]} | runs {id3_runs}")

    # --- --id picks a file only where it names the ID as a TEST (2026-11-16, TODO tooling item 7): --id picked any file
    # whose text held the ID — `--id CELL-001` also ran test/gestureTable.test.js (a comment names it), `--id CELL-005`
    # also this file (~25 s; CELL-005 is sample data here). A test is named as the first argument of the call that runs
    # it — test("ID", …) / t('ID', …) (test/harness.js, test/ui/harness.py), add("ID", …) (test_cells.py),
    # differs_today("ID", …), row("ID", …) / check("ID", …) (files with their own helper) — or as the first item of its
    # row in a table: ("ID", …). Not in a comment, a message, or as data.
    def idrule_file(name, body, js=False):
        c = "//" if js else "#"
        return write(name, f"{c} sample\n{c} tags: idrule-sample, tier 1\n{c} covers: tools/run_tests.py\n" + body)
    by_comment = idrule_file("test_idrule_comment.py",
                             "# IDRULE-001 is tested in test_idrule_call.py — here a comment names it: test(\"IDRULE-001\", …)\n"
                             "ids = [\"IDRULE-001\"]                 # as data\n"
                             "settings = {\"RW_CELLS\": \"IDRULE-001\"}  # as data\n"
                             "print(\"IDRULE-001\" in \"a message naming IDRULE-001\")\n")
    by_call = idrule_file("test_idrule_call.py", "test(\"IDRULE-001\", \"its test\", lambda: None)\n")
    by_row = idrule_file("test_idrule_row.py", "CASES = [\n    (\"IDRULE-002\", \"a row in a table\", True),\n]\n")
    by_alias = idrule_file("idrule.test.js", "// IDRULE-001 in a comment\nt(\n    'IDRULE-003', 'the harness under another "
                           "name, its ID on the next line', () => {});\n", js=True)
    rule_files = [rt.TestFile(p) for p in (by_comment, by_call, by_row, by_alias)]

    def picked(*ids):
        return sorted(os.path.basename(f.path) for f in rt.select(rule_files, ids=list(ids)))
    got = (picked("IDRULE-001"), picked("IDRULE-002"), picked("IDRULE-003"))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rt.main(["--id", "IDRULE-001", "--list"], files=rule_files)
    row("RUN-063", "--id picks a file only where it names the ID as a test — the first argument of a test call "
        "(test(\"ID\", …), t('ID', …) on the next line too) or the first item of a table row ((\"ID\", …)) — never a "
        "file that names it only in a comment, a message or as data",
        got == (["test_idrule_call.py"], ["test_idrule_row.py"], ["idrule.test.js"])
        and "test_idrule_comment.py" not in buf.getvalue() and "1 file(s) would run" in buf.getvalue(),
        f"picked {got}; --list: {buf.getvalue()[-300:]}")

    sh_id4 = shard_file("test_shards_id4.py")
    code, out = quiet_main(["--id", "SHARD-098"], files=[rt.TestFile(sh_id4)], slots=four)
    code2, out2 = quiet_main(["--id", "SHARD-003"], files=[rt.TestFile(sh_id4)], slots=four)
    id4_runs = shard_runs("test_shards_id4.py")
    row("RUN-064", "the same rule for a sharded file: an ID only in its comments (SHARD-098) doesn't pick it at all — no "
        "process, no 'left out' line; one of its cells still runs alone (SHARD-003, one process)",
        code == 0 and "No tests match." in out and "SHARD-098" not in out and code2 == 0 and len(id4_runs) == 1
        and id4_runs[0][1] == "SHARD-003" and "1 passed, 0 failed" in out2,
        f"exit {code}: {out[-300:]} | exit {code2}, runs {id4_runs}: {out2[-300:]}")

    # --- A test file set aside on purpose: a `skip: <TODO id> — why` header line (2026-11-16, TODO tooling item 5;
    # TESTING.md §7: a flaky test is fixed — or set aside, with a TODO — the same day). The runner doesn't run it and says
    # so plainly; the TODO id must be a task in TODO.md (here a sample TODO file); a release run refuses; the stamp
    # counts the run as not a full run of that file's tier.
    todo_sample = write("TODO-sample.md", "# TODO\n\n## Up next\n\n#### A sample test that fails one time in ten\n"
                        "<!-- id 20261116-0900 -->\n\n_Why it matters:_ a sample.\n")
    aside_ran = os.path.join(d, "aside-ran.txt")

    def aside_file(name, skip_line, tier=1):
        return write(name, f"# sample\n# tags: aside-sample, tier {tier}\n# covers: tools/run_tests.py\n{skip_line}"
                           f"import sys\nopen({aside_ran!r}, 'w').write('ran')\nprint('0 passed, 1 failed')\nsys.exit(1)\n")
    aside = aside_file("test_aside.py", "# skip: 20261116-0900 — fails one time in ten; set aside until fixed\n")
    h = rt.read_header(aside)
    bad_lines = [rt.read_header(aside_file(f"test_aside_bad{i}.py", ln)).get("problem") for i, ln in enumerate(
        ["# skip: soon\n", "# skip: 20261116-0900\n", "# skip: someday — no task named\n"])]
    row("RUN-065", "a 'skip: <TODO id> — why' header line is read (the task's id and why); a skip: line without both is "
        "a header problem",
        h.get("skip") == {"todo": "20261116-0900", "why": "fails one time in ten; set aside until fixed"}
        and h.get("problem") is None and all(p and "skip:" in p for p in bad_lines),
        f"{h} | problems {bad_lines}")

    aside_rec = os.path.join(d, "aside-results")
    code, out = quiet_main(["--tier", "1"], files=[rt.TestFile(js_ok), rt.TestFile(aside)], results=aside_rec,
                           todo=todo_sample)
    got = records_in(aside_rec)
    entry = next((f for r in got for f in r.get("files", []) if "test_aside.py" in f.get("file", "")), {}) \
        if isinstance(got, list) else {}
    said = [ln for ln in out.splitlines() if ln.startswith("set aside: ")]
    row("RUN-066", "a set-aside file isn't run; the run still passes and its summary says, plainly, "
        "'set aside: <file> — <TODO id> — why' (and '1 set aside'); the record notes it as set aside",
        code == 0 and not os.path.exists(aside_ran) and len(said) == 1 and "test_aside.py — 20261116-0900 — fails one "
        "time in ten; set aside until fixed" in said[0] and "1 file(s) passed, 0 failed, 1 set aside" in out
        and entry.get("result") == "set aside" and entry.get("todo") == "20261116-0900",
        f"exit {code}, ran {os.path.exists(aside_ran)}, entry {entry}: {out[-500:]}")

    unknown = aside_file("test_aside_unknown.py", "# skip: 20261116-0999 — names a task TODO.md doesn't have\n")
    if os.path.exists(aside_ran):
        os.remove(aside_ran)        # each row sees only its own run
    code, out = quiet_main(["--tier", "1"], files=[rt.TestFile(js_ok), rt.TestFile(unknown)], todo=todo_sample)
    row("RUN-067", "a skip: line naming a TODO id that TODO.md doesn't have is a header problem: the file fails, loud, "
        "naming the id — never set aside quietly",
        code == 1 and any(ln.startswith("✗") and "test_aside_unknown.py" in ln and "20261116-0999" in ln
                          for ln in out.splitlines()) and not os.path.exists(aside_ran),
        f"exit {code}: {out[-400:]}")

    if os.path.exists(aside_ran):
        os.remove(aside_ran)
    code, out = quiet_main(["--tier", "1", "--release"], files=[rt.TestFile(js_ok), rt.TestFile(aside)], todo=todo_sample)
    refusal = out.split("✗ release run", 1)[-1] if "✗ release run" in out else ""
    row("RUN-068", "--release refuses while a file is set aside, naming it with its TODO id (a set-aside test blocks the "
        "next release until it's fixed)",
        code == 1 and "set aside" in refusal and "test_aside.py" in refusal and "20261116-0900" in refusal
        and not os.path.exists(aside_ran), f"exit {code}: {out[-500:]}")

    code, out = quiet_main(["--tier", "1", "--list"], files=[rt.TestFile(js_ok), rt.TestFile(aside)], todo=todo_sample)
    row("RUN-069", "--list shows a set-aside file as set aside, with its TODO id, and doesn't count it as would-run",
        code == 0 and "1 file(s) would run" in out
        and any("test_aside.py" in ln and "set aside" in ln and "20261116-0900" in ln for ln in out.splitlines()),
        f"exit {code}: {out[-400:]}")

    aside2 = {"file": "test/ui/test_z.py", "tier": 2, "result": "set aside", "todo": "20261116-0900", "why": "flaky"}
    # (a run with a file set aside passes without --release, so its record says "passed")
    p, why = judged([dict(rec(files=t1 + t2 + [aside2]), result="passed")])
    p2, why2 = judged([dict(rec(files=t1 + t2 + [dict(aside2, file="test/x2.test.js", tier=1)]), result="passed")])
    row("RUN-070", "--stamp: a run with a set-aside file isn't a full run of that file's tier → NOT PROVEN, naming the "
        "file and its TODO id; the other tier is judged on its own (tier 2 set aside: tier 1 still ✓)",
        p is False and "tier 2" in why and "test_z.py" in why and "20261116-0900" in why and "✓ tier 1" in why
        and p2 is False and "x2.test.js" in why2 and "✓ tier 2" in why2,
        f"{p}: {why} | {p2}: {why2}")

    # --- The stamp shows tier 3 too (2026-11-16): after a --tier all --release run that passed tier 3, the stamp showed
    # only tiers 1 and 2. Tier 3's latest run on the commit is a line — passed / failed / not run — information only:
    # PROVEN still means tiers 1 and 2 (tier 3 needs a relay and isn't part of every review).
    here = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    t3 = {"file": "relay/test-x.mjs", "tier": 3, "result": "passed", "counts": "9 passed, 0 failed"}
    t3bad = dict(t3, result="failed", counts="8 passed, 1 failed")
    code, out = stamp_with([rec(commit=here, files=t1 + t2 + [t3])])
    code2, out2 = stamp_with([rec(commit=here, files=t1 + t2 + [t3]),
                              rec(commit=here, tier="3", files=[t3bad], ended="2026-11-16T11:00:00")])
    code3, out3 = stamp_with([rec(commit=here, tier="1", files=t1), rec(commit=here, tier="2", files=t2)])

    def t3_line(o):
        return next((ln for ln in o.splitlines() if "tier 3" in ln and "PROVEN" not in ln), "")
    row("RUN-071", "--stamp shows tier 3's latest run on the commit as a line — passed / failed (naming the file) / not "
        "run — information only: PROVEN is still tiers 1 and 2",
        code == 0 and "passed" in t3_line(out) and "1 of 1" in t3_line(out)
        and code2 == 0 and "failed" in t3_line(out2) and "test-x.mjs" in out2
        and code3 == 0 and "not run" in t3_line(out3) and all("PROVEN —" in o for o in (out, out2, out3)),
        f"exit {code}: {t3_line(out)!r} | exit {code2}: {t3_line(out2)!r} {out2[-300:]} | exit {code3}: {t3_line(out3)!r}")

    # --- A failed file's whole output kept; the machine's or the browser's trouble (ENVIRONMENT) told from a test failure
    # and rerun once, alone; fewer browsers when memory is low (2026-11-17, TODO tooling item 9 — five one-time failures in
    # one week, the last two unreadable: the runner kept only a failing file's filtered lines). The screen-test stand-ins
    # use the REAL harness (test/ui/harness.py), so the runner reads the very lines and exit code a screen test gives.
    def harness_file(name, body, tier=2, extra=""):
        return write(name, f"# sample\n# tags: env-sample, tier {tier}\n# covers: tools/run_tests.py\n{extra}"
                           f"import os, sys, time\nsys.path.insert(0, {ui_harness!r})\n"
                           "from harness import EnvironmentTrouble, check, done, environment, test\n" + body)

    def count_runs(name):
        """A stand-in's own count of how many times it ran (each run adds one)."""
        return (f"count = os.path.join({d!r}, {name!r} + '.count')\n"
                "n = int(open(count).read()) if os.path.exists(count) else 0\n"
                "open(count, 'w').write(str(n + 1))\n")

    def runs_of(name):
        p = os.path.join(d, name + ".count")
        return int(open(p).read()) if os.path.exists(p) else 0

    def entry_of(folder, name):
        got = records_in(folder)
        last = got[-1] if isinstance(got, list) and got else {}
        return next((f for f in last.get("files", []) if f.get("file", "").endswith(name)), {}), last

    def text_of(path):
        return open(path, encoding="utf-8").read() if isinstance(path, str) and os.path.exists(path) else ""

    loud = write("test_loud.py", "# sample\n# tags: env-sample, tier 1\n# covers: tools/run_tests.py\nimport sys\n"
                 "for i in range(40):\n    print(f'plain line {i} — no mark the filter keeps')\n"
                 "print('  ✗ LOUD-001 fails')\nprint('      screenshot: C:/nowhere/LOUD-001.png')\n"
                 "print('a line on stderr', file=sys.stderr)\nprint('0 passed, 1 failed')\nsys.exit(1)\n")
    out_rec = os.path.join(d, "output-results")
    code, out = quiet_main(["--tier", "1"], files=[rt.TestFile(loud)], results=out_rec)
    entry, _ = entry_of(out_rec, "test_loud.py")
    path = entry.get("output")
    kept = text_of(path)
    under = isinstance(path, str) and os.path.normcase(os.path.abspath(path)).startswith(
        os.path.normcase(os.path.abspath(out_rec)) + os.sep)
    row("RUN-072", "a failed file's WHOLE output (stdout and stderr, every line — not just the lines the summary shows) is "
        "kept beside the run's record, in its folder; the summary says 'full output: <path>'; the record holds the path "
        "and the screenshot the file named",
        code == 1 and bool(path) and f"full output: {path}" in out and under
        and all(f"plain line {i} —" in kept for i in range(40)) and "a line on stderr" in kept
        and entry.get("screenshots") == ["C:/nowhere/LOUD-001.png"],
        f"exit {code}, entry {str(entry)[:300]}, kept {len(kept)} chars: {out[-400:]}")

    bound_rec = os.path.join(d, "bounded-results")
    saved_keep = rt.KEEP_RECORDS
    rt.KEEP_RECORDS = 2
    try:
        for _ in range(3):
            quiet_main(["--tier", "1"], files=[rt.TestFile(loud)], results=bound_rec)
            time.sleep(1.1)      # a record's name carries the second its run started
    finally:
        rt.KEEP_RECORDS = saved_keep
    names = sorted(os.listdir(bound_rec)) if os.path.isdir(bound_rec) else []
    jsons = [n[:-5] for n in names if n.endswith(".json")]
    folders = [n for n in names if os.path.isdir(os.path.join(bound_rec, n))]
    outs = [f.get("output") for r in (records_in(bound_rec) or []) if isinstance(r, dict) for f in r.get("files", [])]
    row("RUN-073", "the kept outputs are bounded: an old record's outputs go with it (records kept: 2 → 2 output folders, "
        "each beside its record, each output still there)",
        len(jsons) == 2 and folders == jsons and len(outs) == 2 and all(text_of(p) for p in outs),
        f"records {jsons}, output folders {folders}, outputs {outs}")

    # Screen-test stand-ins (tier 2): one that meets machine trouble the first time only, one that runs beside it.
    env_slots = os.path.join(d, "slots-env")
    times = os.path.join(d, "env-times.txt")
    tools_dir = os.path.join(ROOT, "tools")
    envonce = harness_file("test_envonce.py", count_runs("envonce") + f"""sys.path.insert(0, {tools_dir!r})
import test_slots
probe = test_slots.Slots(count=2, folder={env_slots!r}).try_acquire("probe")    # None: every slot on the PC is held
if probe:
    probe.release()
with open({times!r} + ".%d" % os.getpid(), "a") as f:
    f.write(f"envonce{{n}} start {{time.time()}} {{'free-slot' if probe else 'all-held'}}\\n")
def first_time():
    if n == 0:
        raise EnvironmentTrouble("the page never loaded (a sample)")
test("ENVS-001", "a sample test", first_time)
with open({times!r} + ".%d" % os.getpid(), "a") as f:
    f.write(f"envonce{{n}} end {{time.time()}} -\\n")
done()
""")
    steady = harness_file("test_steady.py", f"""with open({times!r} + ".%d" % os.getpid(), "a") as f:
    f.write(f"steady0 start {{time.time()}} -\\n")
time.sleep(1.5)
test("ENVS-002", "a sample test beside it", lambda: None)
with open({times!r} + ".%d" % os.getpid(), "a") as f:
    f.write(f"steady0 end {{time.time()}} -\\n")
done()
""")
    env_rec = os.path.join(d, "env-results")
    code, out = quiet_main(["--tier", "2", "--jobs", "2"], files=[rt.TestFile(envonce), rt.TestFile(steady)],
                           slots=ts.Slots(count=2, folder=env_slots), results=env_rec, retry_wait=0.3)
    seen = {}
    # one file per process (2026-11-17 — appends from two processes to one file can lose a line on Windows)
    for ln in [x for p in glob.glob(times + ".*") for x in open(p).read().splitlines()]:
        who, what, t, probe = ln.split()
        seen[(who, what)] = (float(t), probe)
    rerun = seen.get(("envonce1", "start"), (0, ""))
    entry, _ = entry_of(env_rec, "test_envonce.py")
    tries = entry.get("retried") or [{}]
    first = tries[0].get("first_output")
    said = f"1 file retried after the page never loaded (a sample) — its first output: {first}"
    row("RUN-074", "a screen test that meets machine or browser trouble (the harness's exit 3 and its marked line) is "
        "rerun ONCE, ALONE — after the others are done and a wait, holding every test slot on the PC — and passes: the "
        "file counts as passed, the summary says '1 file retried after <reason> — its first output: <path>', the record "
        "notes the retry with both outputs",
        code == 0 and runs_of("envonce") == 2 and "Tests: 2 file(s) passed, 0 failed" in out and said in out
        and "ENVIRONMENT FAILURE" in text_of(first) and text_of(tries[0].get("rerun_output"))
        and rerun[1] == "all-held" and rerun[0] >= seen.get(("steady0", "end"), (1e12,))[0] + 0.29
        and rerun[0] >= seen.get(("envonce0", "end"), (1e12,))[0] + 0.29
        and entry.get("result") == "passed" and tries[0].get("reason") == "the page never loaded (a sample)",
        f"exit {code}, runs {runs_of('envonce')}, times {seen}, entry {str(entry)[:400]}: {out[-700:]}")

    t2_retried = dict(t2[0], retried=[dict(tries[0])]) if entry else dict(t2[0])
    p, why = judged([rec(files=t1 + [t2_retried])])
    row("RUN-075", "--stamp: a file that passed on its rerun alone still PROVES the commit, and the stamp says so — the "
        "reason and its first output — on a line that starts with '·' (never '✗')",
        p is True and any(ln.strip().startswith("·") and "rerun" in ln and "the page never loaded (a sample)" in ln
                          and str(first) in ln for ln in why.splitlines()),
        f"{p}: {why}")

    envalways = harness_file("test_envalways.py", count_runs("envalways") + """def trouble():
    raise EnvironmentTrouble("the browser closed (a sample)")
test("ENVS-003", "a sample test", trouble)
done()
""")
    always_rec = os.path.join(d, "always-results")
    code, out = quiet_main(["--tier", "2"], files=[rt.TestFile(envalways)], slots=ts.Slots(count=2, folder=env_slots),
                           results=always_rec, retry_wait=0.1)
    entry, _ = entry_of(always_rec, "test_envalways.py")
    tries = entry.get("retried") or [{}]
    # (2026-11-18, TODO tooling 13.13 — Ron: "I think not proven": the machine's trouble is never a test failure, and one
    # run never retries more than once. It was a failure until then.)
    row("RUN-076", "machine or browser trouble TWICE — its rerun alone met it again: the file is NOT PROVEN, never failed "
        "(run twice, no more — one run never retries more than once): its line starts '?', both outputs kept and named in "
        "the record, the summary counts it apart and says it was retried and met the trouble again, the run's exit 3",
        code == 3 and runs_of("envalways") == 2 and entry.get("result") == "not proven"
        and "again on its rerun alone" in str(entry.get("not_proven"))
        and "the browser closed (a sample)" in str(entry.get("not_proven"))
        and "ENVIRONMENT FAILURE" in text_of(tries[0].get("first_output"))
        and "ENVIRONMENT FAILURE" in text_of(tries[0].get("rerun_output")) and text_of(entry.get("output"))
        and str(tries[0].get("rerun")).startswith("not proven — the machine's trouble again")
        and "1 file retried after the browser closed (a sample)" in out
        and "Tests: 0 file(s) passed, 0 failed, 1 not proven (the machine's trouble)" in out
        and any(ln.startswith("? ") and "test_envalways.py" in ln and "again on its rerun alone" in ln
                for ln in out.splitlines())
        and not any(ln.lstrip().startswith("✗") for ln in out.splitlines()),
        f"exit {code}, runs {runs_of('envalways')}, entry {str(entry)[:400]}: {out[-700:]}")

    asserts = harness_file("test_asserts.py", count_runs("asserts")
                           + 'test("ENVS-004", "a real failure", lambda: check(False, "an assertion"))\ndone()\n')
    tier1_env = harness_file("test_tier1env.py", count_runs("tier1env") + """def trouble():
    raise EnvironmentTrouble("a sample")
test("ENVS-005", "a function test", trouble)
done()
""", tier=1)
    unmarked = write("test_unmarked.py", "# sample\n# tags: env-sample, tier 2\n# covers: tools/run_tests.py\n"
                     "import os, sys\n" + count_runs("unmarked") + "print('0 passed, 1 failed')\nsys.exit(3)\n")
    code, out = quiet_main(["--tier", "all", "--jobs", "1"], files=[rt.TestFile(p) for p in (asserts, tier1_env, unmarked)],
                           slots=ts.Slots(count=2, folder=env_slots), results=os.path.join(d, "never-results"),
                           retry_wait=0.1)
    row("RUN-077", "a TEST failure is never rerun: an assertion that failed; a LIGHT tier-1 file's exit 3 (only a screen "
        "test or a heavy tier-1 file can meet the machine's trouble — RUN-088); exit 3 without the harness's marked "
        "line — each ran once and failed",
        code == 1 and (runs_of("asserts"), runs_of("tier1env"), runs_of("unmarked")) == (1, 1, 1)
        and "retried" not in out and "Tests: 0 file(s) passed, 3 failed" in out,
        f"exit {code}, runs {(runs_of('asserts'), runs_of('tier1env'), runs_of('unmarked'))}: {out[-500:]}")

    env_mark = os.path.join(d, "envcell.ran")
    sh_env = harness_file("test_shards_env.py", f"""CELLS = ["ENVC-001", "ENVC-002", "ENVC-003", "ENVC-004"]
if "--list-cells" in sys.argv:
    print(chr(10).join(CELLS))
    sys.exit(0)
only = [x for x in os.environ.get("RW_CELLS", "").split(",") if x]
def cell(c):
    def run():
        if c == "ENVC-003":
            first = not os.path.exists({env_mark!r})
            open({env_mark!r}, "a").write(os.environ.get("RW_CELLS", "") + chr(10))
            if first:
                raise EnvironmentTrouble("a request to our own server failed: net::ERR_NO_BUFFER_SPACE (a sample)")
    return run
for c in CELLS:
    if not only or c in only:
        test(c, "a cell", cell(c))
done()
""", extra="# shards: 2\n")
    shard_env_rec = os.path.join(d, "shard-env-results")
    code, out = quiet_main(["--tier", "2"], files=[rt.TestFile(sh_env)], slots=ts.Slots(count=2, folder=env_slots),
                           results=shard_env_rec, retry_wait=0.1)
    entry, _ = entry_of(shard_env_rec, "test_shards_env.py")
    ran = open(env_mark).read().split() if os.path.exists(env_mark) else []
    tries = entry.get("retried") or [{}]
    row("RUN-078", "a file split into shards: only the shard that met the trouble is rerun alone (the same cells); the file "
        "passes as one file — one line with the counts summed, one entry noting which shard was retried",
        code == 0 and ran == ["ENVC-001,ENVC-003", "ENVC-001,ENVC-003"] and "4 passed, 0 failed" in out
        and entry.get("result") == "passed" and len(entry.get("retried") or []) == 1 and tries[0].get("shard") == 1
        and "1 file retried after a request to our own server failed" in out,
        f"exit {code}, ran {ran}, entry {str(entry)[:400]}: {out[-600:]}")

    # More files meeting the machine's trouble than are rerun (2026-11-18 lab, 12 of 16 CPUs busy: the fifth file past
    # its limit was reported "✗ … timed out", a slow-but-healthy test called broken). Past the rerun cap the trouble is
    # NOT PROVEN — never a failure. Stand-ins that meet it once each; the cap made 1 (rt.MAX_RETRIES, read at each run).
    def cap_run(names, extra=(), folder="cap"):
        once = [harness_file(f"{n}.py", count_runs(n) + f"""def first_time():
    if n == 0:
        raise EnvironmentTrouble("the page never loaded ({n})")
test("CAP-{i:03d}", "a sample test", first_time)
done()
""") for i, n in enumerate(names, 1)]
        saved = rt.MAX_RETRIES
        rt.MAX_RETRIES = 1
        try:
            code, out = quiet_main(["--tier", "2", "--jobs", "2"], files=[rt.TestFile(p) for p in once + list(extra)],
                                   slots=ts.Slots(count=2, folder=os.path.join(d, f"slots-{folder}")),
                                   results=os.path.join(d, f"{folder}-results"), retry_wait=0.1)
        finally:
            rt.MAX_RETRIES = saved
        got = records_in(os.path.join(d, f"{folder}-results"))
        last = got[-1] if isinstance(got, list) and got else {}
        return code, out, last, {n: next((f for f in last.get("files", []) if f.get("file", "").endswith(f"{n}.py")), {})
                                 for n in names}

    names = ["test_capa", "test_capb", "test_capc"]
    code, out, cap_rec, by = cap_run(names)
    unproven = [n for n in names if by[n].get("result") == "not proven"]
    rerun = [n for n in names if by[n].get("result") == "passed" and by[n].get("retried")]
    row("RUN-095", "more files meeting the machine's trouble than are rerun (the cap made 1): the one rerun alone passes; the "
        "others are NOT PROVEN — never a failure: run once, no ✗ line, counted apart in the summary, said plainly with "
        "how many met the trouble, their whole output kept, the record marking each (and the run) 'not proven', a loud "
        "warning that that many points at something broken — and the run's exit is the machine's trouble (3)",
        code == 3 and sorted(runs_of(n) for n in names) == [1, 1, 2] and len(unproven) == 2 and len(rerun) == 1
        and "Tests: 1 file(s) passed, 0 failed, 2 not proven (the machine's trouble)" in out
        and not any(ln.lstrip().startswith("✗") for ln in out.splitlines())
        and out.count("not proven — the machine was too busy (3 files met its trouble this run; only 1 is rerun)") == 2
        and all("the page never loaded" in str(by[n].get("not_proven")) and "ENVIRONMENT FAILURE" in text_of(
            by[n].get("output")) and f"{by[n].get('output')}" in out for n in unproven)
        and cap_rec.get("result") == "not proven" and "that many points at something broken" in out
        and "! 3 files met the machine's or the browser's trouble this run" in out,
        f"exit {code}, runs {[runs_of(n) for n in names]}, entries {str(by)[:600]}: {out[-1200:]}")

    cap_fail = harness_file("test_capfail.py", 'test("CAP-009", "a real failure", lambda: check(False, "an assertion"))\n'
                            "done()\n")
    names2 = ["test_capd", "test_cape", "test_capf"]
    code2, out2, _, by2 = cap_run(names2, extra=[cap_fail], folder="capfail")
    row("RUN-096", "the same with one real failure among them: the failure wins — exit 1, '1 failed', and the files past "
        "the cap are still not proven, not failed",
        code2 == 1 and "Tests: 1 file(s) passed, 1 failed, 2 not proven (the machine's trouble)" in out2
        and sum(1 for n in names2 if by2[n].get("result") == "not proven") == 2,
        f"exit {code2}, entries {str(by2)[:500]}: {out2[-800:]}")

    np_entry = dict(by[unproven[0]]) if unproven else {"file": "test/ui/test_capa.py", "tier": 2,
                                                       "result": "not proven", "not_proven": "(not built yet)"}
    np_entry.update(file="test/ui/test_capa.py", tier=2)
    p, why = judged([dict(rec(files=t1 + t2 + [np_entry]), result="not proven")])
    row("RUN-097", "--stamp on a run with a file NOT PROVEN (the machine's trouble past the rerun cap) → NOT PROVEN, naming "
        "the file, why and its kept output — never PROVEN",
        p is False and any(ln.strip().startswith("✗ tier 2") for ln in why.splitlines())
        and any("test/ui/test_capa.py not proven — the machine was too busy" in ln
                and str(np_entry.get("not_proven")) in ln for ln in why.splitlines()),
        f"{p}: {why}")

    # The same file rerun alone run after run is said loudly (TODO tooling 11.7; Ron, 2026-11-18: "it may truly need to
    # run alone") — told, never acted on; read from the records, where only WHOLE runs of the file count. A stand-in that
    # meets the trouble once in each run its control file says so ("trouble" — it writes "fine" as it meets it), and one
    # beside it.
    ctl = os.path.join(d, "streak.ctl")
    streaky = harness_file("test_streaky.py", f"""def maybe():
    if open({ctl!r}).read() == "trouble":
        open({ctl!r}, "w").write("fine")
        raise EnvironmentTrouble("the page never loaded (a streak sample)")
test("STRK-001", "a sample test", maybe)
done()
""")
    beside = harness_file("test_streakbeside.py", 'test("STRK-002", "a sample test beside it", lambda: None)\ndone()\n')
    strk_slots, strk_started = os.path.join(d, "slots-streak"), [""]
    # Two records folders — a working copy's and the merge's — and one PC (one slots folder): the count lives per PC, so
    # runs in both add up (2026-11-18, TODO tooling 13.10 — it read only the folder's own records until then).
    strk_recs = [os.path.join(d, "streak-results-copy"), os.path.join(d, "streak-results-merge")]

    def streak_run(trouble, argv=("--tier", "2"), env=None, folder=0):
        open(ctl, "w").write("trouble" if trouble else "fine")
        while rt._now()[:19] == strk_started[0]:    # a record is named by the second its run started: one run a second
            time.sleep(0.05)
        strk_started[0] = rt._now()[:19]
        saved_env = {k: os.environ.get(k) for k in (env or {})}
        os.environ.update(env or {})
        try:
            return quiet_main(list(argv), files=[rt.TestFile(streaky), rt.TestFile(beside)],
                              slots=ts.Slots(count=2, folder=strk_slots), results=strk_recs[folder], retry_wait=0.1)
        finally:
            for k, v in saved_env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    said = "test_streaky.py met the machine's or the browser's trouble {} full runs in a row on this PC"
    runs = [streak_run(True, folder=0), streak_run(True, folder=1),     # 1 (a copy), 2 (the merge) → said: 2 in a row
            streak_run(False, argv=("--tier", "2", "--id", "STRK-002")),  # narrowed, didn't run it: passed over
            streak_run(True, env={"RW_CELLS": "STRK-001"}),             # narrowed (RW_CELLS): passed over, not said
            streak_run(True, folder=1),                                 # 3 in a row (runs 1, 2, 5)
            streak_run(False),                                          # a full run without trouble ends it
            streak_run(True)]                                           # 1 again: not said

    def first_of(o):
        m = re.search(r"1 file retried after [^\n]*? — its first output: (\S+)", o)
        return m.group(1) if m else None
    firsts = [first_of(o) for _, o in runs]
    out5 = runs[4][1]
    row("RUN-092", "a file met by the machine's trouble in 2 full runs in a row ON THIS PC — counted per PC (in the slots "
        "folder), so a working copy's run and the merge's add up — is said loudly at the end: the file, how many runs, "
        "each run's kept outputs; a narrowed run (--id, RW_CELLS) is passed over; a full run without trouble ends the "
        "streak; a rerun alone that passes never holds the file; what runs is unchanged",
        all(c == 0 and "Tests: 2 file(s) passed, 0 failed" in o for c, o in runs[:2] + runs[3:])
        and runs[2][0] == 0 and "Tests: 1 file(s) passed, 0 failed" in runs[2][1]
        and all(firsts[i] for i in (0, 1, 3, 4, 6)) and firsts[2] is None and firsts[5] is None
        and "runs in a row" not in runs[0][1] and said.format(2) in runs[1][1]
        and all(firsts[i] in runs[1][1] for i in (0, 1))
        and "runs in a row" not in runs[2][1] + runs[3][1] and "1 file retried after" in runs[3][1]
        and said.format(3) in out5 and all(firsts[i] in out5 for i in (0, 1, 4)) and firsts[3] not in out5
        and "runs in a row" not in runs[5][1] + runs[6][1] and "1 file retried after" in runs[6][1]
        and not any("held" in o for _, o in runs),
        f"firsts {firsts} | " + " || ".join(f"exit {c}: {o[-400:]}" for c, o in runs))

    # --- A file that can't be proven is HELD (2026-11-18, TODO tooling 13.13 — Ron: "I think not proven. But we don't want
    # to go into an infinite try loop … Give up after say 3 failures of same file and report it and await instruction from
    # me"; the proposal approved the same day). Within a run: rerun alone once; its rerun meeting the trouble again → not
    # proven (RUN-076). Across runs: 3 FULL runs in a row not proven on this PC → held; later runs don't run it ("held —
    # not run", not proven); Ron's ways out: --release-held, 'alone: yes — why', a skip: line.
    never = harness_file("test_neverproven.py", count_runs("neverproven") + """def trouble():
    raise EnvironmentTrouble("the page never loaded (never proven)")
test("NEVR-001", "a sample test", trouble)
done()
""")
    calm = harness_file("test_calm.py", 'test("NEVR-002", "a sample test beside it", lambda: None)\ndone()\n')
    held_slots, held_other = os.path.join(d, "slots-held"), os.path.join(d, "slots-held-other-pc")
    held_recs = [os.path.join(d, "held-results-copy"), os.path.join(d, "held-results-merge")]
    held_started = [""]

    def held_run(argv=("--tier", "2"), folder=0, slots_dir=None, files=None):
        while rt._now()[:19] == held_started[0]:    # one run a second (a record is named by the second it started)
            time.sleep(0.05)
        held_started[0] = rt._now()[:19]
        return quiet_main(list(argv), files=files or [rt.TestFile(never), rt.TestFile(calm)],
                          slots=ts.Slots(count=2, folder=slots_dir or held_slots), results=held_recs[folder],
                          retry_wait=0.1)

    def held_state(folder=None):
        p = os.path.join(folder or held_slots, getattr(rt, "held_tests", None) and rt.held_tests.FILE_NAME
                         or "held-tests.json")
        try:
            return __import__("json").load(open(p, encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def held_entry(folder=None):
        return next((v for k, v in (held_state(folder).get("files") or {}).items() if k.endswith("test_neverproven.py")),
                    {})

    held_said = "test_neverproven.py couldn't be proven in 3 runs in a row on this PC — held for Ron's decision"
    rel_never = os.path.relpath(never, ROOT).replace("\\", "/")
    h1 = held_run(folder=0)                                             # not proven 1 (in a copy)
    h2 = held_run(folder=1)                                             # not proven 2 (in the merge)
    hq = held_run(argv=("--tier", "2", "--id", "NEVR-001"), folder=0)   # narrowed: passed over
    after_two = runs_of("neverproven")
    h3 = held_run(folder=0)                                             # not proven 3 → held
    hold = held_entry().get("held") or {}
    row("RUN-098", "3 FULL runs in a row NOT PROVEN for the same file on this PC (a working copy's runs and the merge's add "
        "up; a narrowed run is passed over) → the file is HELD: said loudly — 'couldn't be proven in 3 runs in a row on "
        "this PC — held for Ron's decision' — with Ron's ways out, kept per PC in the slots folder with the 3 runs; "
        "before the third, nothing is held",
        all(c == 3 for c, _ in (h1, h2, hq, h3)) and after_two == 6 and runs_of("neverproven") == 8
        and not any(held_said in o for _, o in (h1, h2, hq)) and held_said in h3[1]
        and f"--release-held {rel_never}" in h3[1] and "alone: yes" in h3[1] and "skip:" in h3[1]
        and len(hold.get("runs") or []) == 3 and all(r.get("outcome") == "not proven" for r in hold.get("runs") or [])
        and not held_entry(held_other).get("held"),
        f"exits {[c for c, _ in (h1, h2, hq, h3)]}, runs {after_two}/{runs_of('neverproven')}, held {str(hold)[:300]}: "
        f"{h3[1][-1200:]}")

    h4 = held_run(folder=1)
    e4, r4 = entry_of(held_recs[1], "test_neverproven.py")
    p4, why4 = judged([dict(rec(commit=A, files=t1 + [dict(e4, file="test/ui/test_neverproven.py", tier=2)]),
                            result="not proven")])
    hl = held_run(argv=("--tier", "2", "--list"), folder=1)
    hid = held_run(argv=("--id", "NEVR-001"), folder=1)
    not_run = runs_of("neverproven")                       # still 8: none of these ran it
    hother = held_run(folder=1, slots_dir=held_other)      # another PC (another slots folder): not held there — it runs
    row("RUN-099", "a held file isn't run — 'held — not run', counted as NOT PROVEN (exit 3; the record's result 'not "
        "proven', so the stamp is NOT PROVEN and nothing merges past it), its line starts '?'; --list and an --id run "
        "say it's held too; on another PC (its own slots folder) it isn't held",
        h4[0] == 3 and not_run == 8 and runs_of("neverproven") == 10
        and "Tests: 1 file(s) passed, 0 failed, 1 not proven (the machine's trouble — 1 held, not run)" in h4[1]
        and any(ln.startswith("? ") and "test_neverproven.py" in ln and "held — not run" in ln
                for ln in h4[1].splitlines())
        and e4.get("result") == "not proven" and "held — not run" in str(e4.get("not_proven"))
        and r4.get("result") == "not proven" and p4 is False and "held — not run" in why4
        and "held — not run" in hl[1] and hid[0] == 3 and "held — not run" in hid[1]
        and hother[0] == 3 and "held — not run" not in hother[1],
        f"exit {h4[0]}, runs {runs_of('neverproven')}, entry {str(e4)[:300]}, stamp {why4[-300:]}: {h4[1][-900:]} || "
        f"list: {hl[1][-300:]} || id: {hid[1][-300:]} || other PC: {hother[1][-300:]}")

    rel_code, rel_out = quiet_main(["--release-held", rel_never], slots=ts.Slots(count=2, folder=held_slots))
    after_release = held_entry()
    again = held_run(folder=0)
    nope_code, nope_out = quiet_main(["--release-held", "test/ui/test_not_held.py"],
                                     slots=ts.Slots(count=2, folder=held_slots))
    row("RUN-100", "py tools/run_tests.py --release-held <file> — Ron's 'try again': the hold AND its streak cleared, said, "
        "nothing run (exit 0); the next run runs it again (not proven 1 — not held); a file that isn't held: said, with "
        "what is held, exit 1",
        rel_code == 0 and "released" in rel_out and rel_never in rel_out and not after_release.get("held")
        and not after_release.get("streak") and again[0] == 3 and runs_of("neverproven") == 12
        and "held — not run" not in again[1] and held_said not in again[1]
        and len(held_entry().get("streak") or []) == 1
        and nope_code == 1 and "isn't held" in nope_out,
        f"release: exit {rel_code}: {rel_out[-300:]} | after {after_release} | again: exit {again[0]}, runs "
        f"{runs_of('neverproven')}: {again[1][-400:]} | nope: exit {nope_code}: {nope_out[-300:]}")

    # 'alone: yes — why' — Ron's "run it alone every time": the file runs only while it holds EVERY test slot on the PC,
    # after the others. And a hold taken while it ran beside others is lifted once its header says so.
    alone_probe = os.path.join(d, "alone-probe.txt")
    alone_slots = os.path.join(d, "slots-alone")
    alone_times = os.path.join(d, "alone-times.txt")
    alone_file = harness_file("test_alonefile.py", f"""sys.path.insert(0, {tools_dir!r})
import test_slots
probe = test_slots.Slots(count=2, folder={alone_slots!r}).try_acquire("probe")    # None: every slot is held
if probe:
    probe.release()
open({alone_probe!r}, "w").write("free-slot" if probe else "all-held")
open({alone_times!r} + ".alone", "w").write(str(time.time()))
test("ALON-001", "a sample test", lambda: None)
done()
""", extra="# alone: yes — a sample that must run alone\n")
    partner = harness_file("test_alonepartner.py", f"""time.sleep(1.0)
open({alone_times!r} + ".partner", "w").write(str(time.time()))
test("ALON-002", "a sample test beside it", lambda: None)
done()
""")
    hdr = {v: rt.read_header(write(f"alone_{i}.test.js", f"// tags: x, tier 1\n// covers: y.js\n// alone: {v}\n"))
           for i, v in enumerate(("yes — it can't share the PC", "no", "yes", "maybe"))}
    al_code, al_out = quiet_main(["--tier", "2", "--jobs", "2"], files=[rt.TestFile(alone_file), rt.TestFile(partner)],
                                 slots=ts.Slots(count=2, folder=alone_slots), results=os.path.join(d, "alone-results"),
                                 retry_wait=0.1)
    al_list = quiet_main(["--tier", "2", "--list"], files=[rt.TestFile(alone_file)],
                         slots=ts.Slots(count=2, folder=alone_slots))[1]
    t_alone = float(open(alone_times + ".alone").read()) if os.path.exists(alone_times + ".alone") else 0
    t_partner = float(open(alone_times + ".partner").read()) if os.path.exists(alone_times + ".partner") else 1e12
    probed = open(alone_probe).read() if os.path.exists(alone_probe) else None    # (the lift run below writes it again)
    # A hold taken while it ran beside others (planted): its header now says alone: yes → lifted, said, and it runs.
    lift_slots = os.path.join(d, "slots-lift")
    os.makedirs(lift_slots, exist_ok=True)
    rel_alone = os.path.relpath(alone_file, ROOT).replace("\\", "/")
    with open(os.path.join(lift_slots, getattr(getattr(rt, "held_tests", None), "FILE_NAME", "held-tests.json")), "w",
              encoding="utf-8") as fh:
        fh.write(__import__("json").dumps({"version": 1, "files": {rel_alone: {
            "streak": [], "held": {"since": "2026-11-18T10:00:00+00:00", "alone": False, "runs": []}}}}))
    lift_code, lift_out = quiet_main(["--tier", "2"], files=[rt.TestFile(alone_file)],
                                     slots=ts.Slots(count=2, folder=lift_slots), results=os.path.join(d, "lift-results"),
                                     retry_wait=0.1)
    row("RUN-101", "'alone: yes — why' in a file's header (Ron's 'run it alone every time'): read ('yes' needs its why; "
        "anything else but 'no' is a header problem); --list marks it; the file runs only while it holds EVERY test slot "
        "on the PC, after the others; a hold taken while it ran beside others is lifted once its header says so — said, "
        "and it runs",
        hdr["yes — it can't share the PC"].get("alone") is True and not hdr["yes — it can't share the PC"]["problem"]
        and hdr["no"].get("alone") is False and not hdr["no"]["problem"]
        and hdr["yes"]["problem"] and hdr["maybe"]["problem"]
        and "· alone (" in al_list and al_code == 0 and "Tests: 2 file(s) passed, 0 failed" in al_out
        and probed == "all-held" and t_alone > t_partner
        and lift_code == 0 and "the hold is lifted" in lift_out and "held — not run" not in lift_out,
        f"headers {hdr} | exit {al_code}: {al_out[-600:]} | list {al_list[-300:]} | probe {probed} | times {t_alone} "
        f"{t_partner} | lift: "
        f"exit {lift_code}: {lift_out[-900:]}")

    # Every run leaves a record (Ron, 2026-11-18: "Absolutely record them. Why would you not???") — a narrowed one (the
    # commit hook's --changed, --id, --tag, RW_CELLS) on the QUICK shelf, rw-test-results/quick/: its own keep-limit, so
    # it never pushes out the full runs, and never read for the stamp, the longest-first estimates or the held streak.
    qdir = os.path.join(d, "quick-results")
    saved_changed, saved_kq = rt.changed_files, getattr(rt, "KEEP_QUICK", None)
    rt.changed_files = lambda: ["bookMerge.js"]
    rt.KEEP_QUICK = 2
    qruns = []
    try:
        qruns.append(quiet_main(["--tier", "1"], files=[rt.TestFile(js_ok)], results=qdir))           # a full run
        for argv in (["--changed"], ["--id", "SAMPLE-001"], ["--changed"]):
            time.sleep(1.05)            # a record is named by the second its run started
            qruns.append(quiet_main(argv, files=[rt.TestFile(js_ok)], results=qdir))
    finally:
        rt.changed_files = saved_changed
        if saved_kq is None:
            del rt.KEEP_QUICK
        else:
            rt.KEEP_QUICK = saved_kq
    shelf = os.path.join(qdir, getattr(rt, "QUICK_SHELF", "quick"))
    main_recs, quick_recs = records_in(qdir), records_in(shelf)
    qr = quick_recs if isinstance(quick_recs, list) else []
    narrowed_q = [rt.narrowed_by(r) for r in qr]
    p_changed, _ = judged([dict(rec(commit=A), ran={"tier": "1", "tags": [], "ids": [], "changed": True})])
    # A made-up record on the quick shelf that WOULD prove the commit if it were read (tiers 1 and 2, all passed, not
    # narrowed): the stamp must not see it.
    fake = os.path.join(d, "quick-stamp")
    os.makedirs(os.path.join(fake, getattr(rt, "QUICK_SHELF", "quick")))
    with open(os.path.join(fake, getattr(rt, "QUICK_SHELF", "quick"), "would-prove.json"), "w", encoding="utf-8") as fh:
        fh.write(__import__("json").dumps(rec(commit=head)))
    st_code, st_out = quiet_main(["--stamp"], results=fake)
    row("RUN-102", "a --changed run (the commit hook) and an --id run leave their records on the quick shelf "
        "(rw-test-results/quick/) with its own keep-limit (made 2 here: the newest 2 of 3 kept) — the full run's record "
        "is never pushed out; the full-run logic never reads the shelf (read_records — the stamp, the longest-first "
        "estimates: a record there that would prove the commit doesn't); a --changed record is narrowed ('--changed') "
        "wherever it's read",
        all(c == 0 for c, _ in qruns) and isinstance(main_recs, list) and len(main_recs) == 1
        and rt.narrowed_by(main_recs[0]) == [] and len(qr) == 2
        and [(r.get("ran") or {}).get("changed") for r in qr] == [False, True]
        and narrowed_q == [["--id SAMPLE-001"], ["--changed"]] and p_changed is False
        and st_code == 1 and "NOT PROVEN" in st_out and rt.read_records(fake) == [],
        f"exits {[c for c, _ in qruns]}, main {str(main_recs)[:200]}, quick {str(quick_recs)[:400]}, narrowed "
        f"{narrowed_q}, a --changed record proves: {p_changed}, stamp: exit {st_code}: {st_out[-300:]}")

    # No test process ever sees git's own variables (2026-11-18: a test run under the commit hook, with GIT_DIR / GIT_INDEX_
    # FILE… pointing at the REAL repository, set core.bare = true in the shared .git/config — every working copy then
    # failed "must be run in a work tree" for 13 minutes). RUN-044 left it to each test file; the runner is the chokepoint
    # now: every process it starts for a test file — the file itself and its --list-cells — gets an environment without
    # any GIT_* variable. Here the runner runs under a GIT_DIR that points at a throwaway repository.
    gitvars_seen = os.path.join(d, "gitvars-seen")
    gitvars = write("test_gitvars.py", f"""# sample
# tags: git-vars, tier 1
# covers: tools/run_tests.py
# shards: 2
import os, sys
seen = sorted(k for k in os.environ if k.startswith("GIT_"))
open({gitvars_seen!r} + (".list" if "--list-cells" in sys.argv else ".%d" % os.getpid()), "w").write(",".join(seen))
if "--list-cells" in sys.argv:
    print("GITV-001" + chr(10) + "GITV-002")
    sys.exit(0)
print(("  ✓ " if not seen else "  ✗ ") + "GITV-001 no git variables: " + ",".join(seen))
print(f"{{0 if seen else 1}} passed, {{1 if seen else 0}} failed")
sys.exit(1 if seen else 0)
""")
    throwaway = os.path.join(d, "throwaway-repo")
    os.makedirs(throwaway)
    subprocess.run(["git", "init", "-q", throwaway], capture_output=True)
    planted = {"GIT_DIR": os.path.join(throwaway, ".git"), "GIT_WORK_TREE": throwaway,
               "GIT_INDEX_FILE": os.path.join(throwaway, ".git", "index")}
    before = {k: os.environ.get(k) for k in planted}
    os.environ.update(planted)
    try:
        gv_code, gv_out = quiet_main(["--tier", "1"], files=[rt.TestFile(gitvars)])
    finally:
        for k, v in before.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    seen_by = {os.path.basename(p): open(p).read() for p in glob.glob(gitvars_seen + ".*")}
    row("RUN-103", "no test process sees git's own variables: run under a GIT_DIR, GIT_WORK_TREE and GIT_INDEX_FILE "
        "pointing at a throwaway repository, a test file's shards and its --list-cells see no GIT_* variable at all "
        "(the runner is the chokepoint — a test can't reach the real repository through the commit hook's variables)",
        gv_code == 0 and len(seen_by) == 3 and all(v == "" for v in seen_by.values()),
        f"exit {gv_code}, seen {seen_by}: {gv_out[-400:]}")

    # The repository's shared git settings, checked before and after each run: a run that changed one (here a stand-in
    # test sets a TEMPORARY repository bare and moves its commit checks) is said loudly, quiet or not, naming each setting
    # and the command that puts it back. The runner is pointed at that repository (main's repo=).
    no_git_env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    shared_repo = os.path.join(d, "shared-settings-repo")
    subprocess.run(["git", "init", "-q", shared_repo], capture_output=True, env=no_git_env)
    shared_cfg = os.path.join(shared_repo, ".git", "config")
    subprocess.run(["git", "config", "--file", shared_cfg, "core.hooksPath", "git-hooks"], capture_output=True,
                   env=no_git_env)

    def cfg(key):
        r = subprocess.run(["git", "config", "--file", shared_cfg, "--get", key], capture_output=True, text=True,
                           env=no_git_env)
        return r.stdout.strip()
    breaker = write("test_breaks_settings.py", "# sample\n# tags: settings-sample, tier 1\n# covers: tools/run_tests.py\n"
                    "import subprocess\n"
                    f"subprocess.run(['git', 'config', '--file', {shared_cfg!r}, 'core.bare', 'true'])\n"
                    f"subprocess.run(['git', 'config', '--file', {shared_cfg!r}, 'core.hooksPath', 'elsewhere'])\n"
                    "print('1 passed, 0 failed')\n")
    before_cfg = (cfg("core.bare"), cfg("core.hooksPath"))
    calm_code, calm_out = quiet_main(["--tier", "1", "--quiet"], files=[rt.TestFile(py_ok)], repo=shared_repo)
    br_code, br_out = quiet_main(["--tier", "1", "--quiet"], files=[rt.TestFile(breaker)], repo=shared_repo)
    after_cfg = (cfg("core.bare"), cfg("core.hooksPath"))
    fixes = re.findall(r"Put it back:  (git config .*)$", br_out, re.M)
    for fix in fixes:           # the commands it gave, run as given (shell words: the quoted path)
        subprocess.run(fix, shell=True, capture_output=True, env=no_git_env)
    repaired = (cfg("core.bare"), cfg("core.hooksPath"))
    row("RUN-104", "the repository's shared git settings are checked before and after each run: a test that set the "
        "repository bare and moved its commit checks is said loudly (even with --quiet) — each setting, before → after, "
        "and the command that puts it back, which does; a run that changed nothing says nothing",
        before_cfg == ("false", "git-hooks") and after_cfg == ("true", "elsewhere") and br_code == 0
        and "!! THIS RUN CHANGED THE REPOSITORY'S GIT SETTING core.bare: false → true" in br_out
        and "!! THIS RUN CHANGED THE REPOSITORY'S GIT SETTING core.hooksPath: git-hooks → elsewhere" in br_out
        and len(fixes) == 2 and repaired == before_cfg and calm_code == 0 and "!!" not in calm_out,
        f"before {before_cfg}, after {after_cfg}, repaired {repaired}, fixes {fixes}: {br_out[-600:]} | calm: {calm_out}")

    # Longest first, by each file's time in this copy's latest record (else 60 s for a screen test, 5 s for any other).
    marks = os.path.join(d, "order-marks")
    os.makedirs(marks)
    order_names = ["test_order_a.py", "test_order_b.py", "test_order_c.py", "test_order_d.py"]
    order_paths = [write(n, "# sample\n# tags: order-sample, tier 1\n# covers: tools/run_tests.py\nimport os, time\n"
                            f"open(os.path.join({marks!r}, {n!r}), 'w').write(repr(time.time()))\n"
                            "print('1 passed, 0 failed')\n") for n in order_names]
    order_rec = os.path.join(d, "order-results")
    os.makedirs(order_rec)
    with open(os.path.join(order_rec, "0000-earlier.json"), "w", encoding="utf-8") as fh:
        fh.write(__import__("json").dumps({"ended": "2026-11-18T00:00:00", "files": [
            {"file": rt.TestFile(order_paths[0]).rel(), "seconds": 1.0},
            {"file": rt.TestFile(order_paths[1]).rel(), "seconds": 20.0},
            {"file": rt.TestFile(order_paths[3]).rel(), "seconds": 30.0}]}))
    o_code, o_out = quiet_main(["--tier", "1", "--jobs", "1"], files=[rt.TestFile(p) for p in order_paths],
                               results=order_rec)
    when = {n: float(open(os.path.join(marks, n)).read()) for n in order_names if os.path.exists(os.path.join(marks, n))}
    order = sorted(when, key=when.get)
    row("RUN-105", "longest first, by each file's time in this copy's latest record — a file with none counts as 5 s (60 s "
        "for a screen test)",
        o_code == 0 and order == ["test_order_d.py", "test_order_b.py", "test_order_c.py", "test_order_a.py"],
        f"exit {o_code}, order {order}: {o_out[-300:]}")

    # A file still running after the time limit (10 minutes; made 2 s here) is stopped with everything it started — a
    # failure, never rerun.
    hang_child = os.path.join(d, "hang-child.pid")
    hang = write("test_hangs.py", "# sample\n# tags: hang-sample, tier 1\n# covers: tools/run_tests.py\n"
                 "import os, subprocess, sys, time\n" + count_runs("hangs")
                 + "c = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], stdin=subprocess.DEVNULL, "
                   "stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
                 f"open({hang_child!r}, 'w').write(str(c.pid))\nprint('hanging', flush=True)\ntime.sleep(60)\n")
    saved_limit = rt.TIME_LIMIT_S
    rt.TIME_LIMIT_S = 2
    try:
        h_code, h_out = quiet_main(["--tier", "1"], files=[rt.TestFile(hang)], retry_wait=0)
    finally:
        rt.TIME_LIMIT_S = saved_limit
    h_pid = int(open(hang_child).read()) if os.path.exists(hang_child) else None
    h_left = running([h_pid] if h_pid else [])
    for pid in h_left:
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)   # this test's own cleanup, exact id
    row("RUN-106", "a file still running at the time limit is stopped WITH what it started, reported 'timed out' — a "
        "failure, run once (never rerun)",
        h_code == 1 and "✗ timed out after 2 s" in h_out and "Tests: 0 file(s) passed, 1 failed" in h_out
        and runs_of("hangs") == 1 and h_pid is not None and not h_left,
        f"exit {h_code}, runs {runs_of('hangs')}, child {h_pid} still running {h_left}: {h_out[-400:]}")

    # Free memory: recorded with every screen-test run, as evidence — never a threshold. The free memory injectable; the
    # real reading checked to give a number.
    GB = 2 ** 30
    ma, mb = timed_file("test_ma.py"), timed_file("test_mb.py")

    def mem_run(free):
        clear_spans()
        folder = os.path.join(d, f"mem-results-{free}")
        code, out = quiet_main(["--tier", "2"], files=[rt.TestFile(ma), rt.TestFile(mb)],
                               slots=ts.Slots(count=6, folder=os.path.join(d, f"slots-mem-{free}")),
                               results=folder, free_memory=lambda: None if free is None else free * GB)
        spans = read_spans()
        s = sorted(spans.values(), key=lambda x: x.get("start", 0))
        together = len(s) == 2 and all("start" in x and "end" in x for x in s) and s[1]["start"] < s[0]["end"]
        got = records_in(folder)
        return code, out, together, (got[-1].get("memory") if isinstance(got, list) and got else None)

    c1, o1, together1, m1 = mem_run(1.5)
    c2, o2, _, m2 = mem_run(None)
    try:
        real = ts.free_memory()
    except Exception as e:      # noqa: BLE001 — not built yet
        real = f"{type(e).__name__}: {e}"
    row("RUN-079", "free memory is recorded with every screen-test run (as evidence) and shown on its browsers line — "
        "never a threshold: 1.5 GB free still runs the two files together; memory unknown → recorded as unknown; "
        "RW_TEST_LOW_MEMORY_GB is gone; the PC's own reading is a number",
        c1 == c2 == 0 and together1 and (m1 or {}).get("free_gb") == 1.5 and m2 == {"free_gb": None}
        and "1.5 GB of memory free" in o1 and "running 1 browser" not in o1 and "RW_TEST_LOW_MEMORY_GB" not in rt.RUN_ENV
        and not hasattr(ts, "memory_slots") and isinstance(real, (int, float)) and real > 0,
        f"1.5: exit {c1}, together {together1}, {m1}: {o1[-300:]} | unknown: {m2} | real: {real}")

    # --- How many browsers at once: a fixed number, 4 — --jobs N or RW_TEST_SLOTS=N choose another for one run; nothing
    # is learned or saved. Six screen-test stand-ins: each, once started, waits (up to 20 s) until `want` of them have
    # started — so the ones that may run together surely overlap — then holds on a moment. The most ever running at once
    # must be exactly the number asked for. Each process writes its times to files of its own (appends from several
    # processes to one file can lose lines on Windows).
    fx_times = os.path.join(d, "fixed-times")

    def fixed_file(name):
        mark = f"open(os.path.join({fx_times!r}, {name!r} + '.' + what), 'w').write(str(time.time()))\n"
        return harness_file(f"test_{name}.py", f"""want = int(open(os.path.join({fx_times!r}, "want")).read())
what = "start"
{mark}end = time.time() + 20
while time.time() < end and sum(1 for x in os.listdir({fx_times!r}) if x.endswith(".start")) < want:
    time.sleep(0.05)
time.sleep(0.3)
what = "end"
{mark}test("FIXD-001", "a sample test", lambda: None)
done()
""")

    fx_files = [fixed_file(f"fixed{i}") for i in range(6)]

    def fixed_run(want, argv=(), env=None):
        """(exit code, printed text, the most running at once, the slots folder's files) — a fresh slots folder each."""
        shutil.rmtree(fx_times, ignore_errors=True)
        os.makedirs(fx_times)
        open(os.path.join(fx_times, "want"), "w").write(str(want))
        folder = os.path.join(d, f"slots-fixed-{want}-{len(env or {})}")
        saved_env = {k: os.environ.get(k) for k in (env or {})}
        os.environ.update(env or {})
        try:
            code, out = quiet_main(["--tier", "2"] + list(argv), files=[rt.TestFile(p) for p in fx_files],
                                   slots=ts.Slots(folder=folder))
        finally:
            for k, v in saved_env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        spans = {}
        for x in os.listdir(fx_times):
            if x != "want":
                who, what = x.rsplit(".", 1)
                spans.setdefault(who, {})[what] = float(open(os.path.join(fx_times, x)).read())
        done_ = [v for v in spans.values() if "start" in v and "end" in v]
        most = max((sum(1 for w in done_ if w["start"] <= v["start"] < w["end"]) for v in done_), default=0)
        return code, out, most, sorted(os.listdir(folder)) if os.path.isdir(folder) else []

    f4, f2, f3 = fixed_run(4), fixed_run(2, ["--jobs", "2"]), fixed_run(3, env={"RW_TEST_SLOTS": "3"})
    row("RUN-083", "4 browsers at once, fixed: six screen tests run at most 4 at a time (and do reach 4); --jobs 2 → 2; "
        "RW_TEST_SLOTS=3 → 3; the run says its number; no number is saved (only the slot files and the held files)",
        all(r[0] == 0 for r in (f4, f2, f3)) and (f4[2], f2[2], f3[2]) == (4, 2, 3)
        and "· browsers at once: 4" in f4[1] and "· browsers at once: 2" in f2[1] and "· browsers at once: 3" in f3[1]
        and all(n.startswith(("slot-", "held-tests.json")) for r in (f4, f2, f3) for n in r[3]),
        " || ".join(f"exit {r[0]}, most at once {r[2]}, slots folder {r[3]}: {r[1][-300:]}" for r in (f4, f2, f3)))

    la, lb = timed_file("test_la.py"), timed_file("test_lb.py")

    # A folder of its own for this PC's test state (RW_TEST_SLOTS_DIR). The runner given no slots, as on the PC.
    own_dir = os.path.join(d, "own-slots-dir")
    saved_dir = os.environ.pop("RW_TEST_SLOTS_DIR", None)
    try:
        default_folder = ts.Slots().folder
        os.environ["RW_TEST_SLOTS_DIR"] = own_dir
        moved_folder = ts.Slots().folder
        own_rec = os.path.join(d, "own-dir-results")
        # Run only if the folder really moved: otherwise this run would use the PC's real state.
        code, out = quiet_main(["--tier", "2"], files=[rt.TestFile(la), rt.TestFile(lb)], results=own_rec) \
            if os.path.normcase(moved_folder) == os.path.normcase(own_dir) else ("not run — the folder didn't move", "")
    finally:
        if saved_dir is None:
            os.environ.pop("RW_TEST_SLOTS_DIR", None)
        else:
            os.environ["RW_TEST_SLOTS_DIR"] = saved_dir
    in_own = sorted(os.listdir(own_dir)) if os.path.isdir(own_dir) else []
    got = records_in(own_rec)
    own_env = (got[-1].get("env") if isinstance(got, list) and got else None) or {}
    row("RUN-085", "RW_TEST_SLOTS_DIR holds this PC's test state (the slot files) instead of "
        "%LOCALAPPDATA%\\ReaderWrangler-tests; unset → that folder; recorded with the run and not narrowing it",
        code == 0 and os.path.normcase(default_folder) == os.path.normcase(ts.FOLDER)
        and os.path.normcase(moved_folder) == os.path.normcase(own_dir)
        and "slot-1.lock" in in_own and own_env.get("RW_TEST_SLOTS_DIR") == own_dir
        and rt.RUN_ENV.get("RW_TEST_SLOTS_DIR", (True,))[0] is False
        and rt.narrowed_by({"env": {"RW_TEST_SLOTS_DIR": own_dir}}) == [],
        f"exit {code}, default {default_folder}, moved {moved_folder}, in it {in_own}, env {own_env}: {out[-400:]}")

    # --- Heavy tier-1 files hold a test slot: a tier-1 file whose header says `heavy: yes` (it starts many processes of
    # its own) holds one of the PC's test slots while it runs, as a screen test does; its machine trouble is rerun once,
    # alone; a light tier-1 file runs beside them, outside the slots. Each case has its own slots folder.
    hv_times = os.path.join(d, "heavy-times")
    os.makedirs(hv_times)
    hv_slots = ts.Slots(count=1, folder=os.path.join(d, "slots-heavy"))     # one slot on this "PC"

    def heavy_sample(name, heavy=True):
        """A tier-1 stand-in. Heavy: notes whether slot 1 of its slots folder was held while it ran (by its run — the PC
        has one slot), and runs 1 s. Light: waits (up to 20 s) until a heavy one has started, then notes whether one is
        running."""
        head = ("# heavy: yes — a stand-in for a file that starts many processes of its own\n" if heavy else "")
        body = (f"""probe = test_slots.Slots(count=6, folder={hv_slots.folder!r}).try_acquire("probe", upto=1)
held = "free" if probe else "held"
if probe:
    probe.release()
open(os.path.join(T, {name!r} + ".start"), "w").write(f"{{time.time()}} {{held}}")
time.sleep(1.0)
open(os.path.join(T, {name!r} + ".end"), "w").write(f"{{time.time()}} {{held}}")
""" if heavy else f"""end = time.time() + 20
while time.time() < end and not glob.glob(os.path.join(T, "hv*.start")):
    time.sleep(0.05)
running = [p for p in glob.glob(os.path.join(T, "hv*.start")) if not os.path.exists(p[:-len(".start")] + ".end")]
open(os.path.join(T, {name!r} + ".start"), "w").write(f"{{time.time()}} {{'beside' if running else 'alone'}}")
""")
        return write(f"test_{name}.py", f"# sample\n# tags: heavy-sample, tier 1\n# covers: tools/run_tests.py\n{head}"
                     f"import glob, os, sys, time\nsys.path.insert(0, {tools_dir!r})\nimport test_slots\nT = {hv_times!r}\n"
                     + body + "print('1 passed, 0 failed')\n")

    hv_files = [heavy_sample("hva"), heavy_sample("hvb"), heavy_sample("lightc", heavy=False)]
    code, out = quiet_main(["--tier", "1"], files=[rt.TestFile(p) for p in hv_files], slots=hv_slots,
                           results=os.path.join(d, "heavy-results"))

    def mark(name, what):
        p = os.path.join(hv_times, f"{name}.{what}")
        t, word = open(p).read().split() if os.path.exists(p) else (0, None)
        return float(t), word
    (a0, ah), (a1, _), (b0, bh), (b1, _) = mark("hva", "start"), mark("hva", "end"), mark("hvb", "start"), mark("hvb", "end")
    apart = (a1 and b0 >= a1) or (b1 and a0 >= b1)
    row("RUN-087", "a heavy tier-1 file (its header: heavy: yes) holds one of the PC's test slots while it runs — with one "
        "slot on the PC two heavy files run one after the other, each holding slot 1 — while a light tier-1 file runs "
        "beside them, outside the slots; the run names the heavy files",
        code == 0 and ah == bh == "held" and apart and mark("lightc", "start")[1] == "beside"
        and "heavy tier-1 files hold a test slot too" in out,
        f"exit {code}, hva {mark('hva', 'start')}→{a1}, hvb {mark('hvb', 'start')}→{b1}, light "
        f"{mark('lightc', 'start')}: {out[-500:]}")

    hv2_slots = ts.Slots(count=6, folder=os.path.join(d, "slots-heavy2"))
    hvtrouble = harness_file("test_hvtrouble.py", count_runs("hvtrouble") + """def first_time():
    if n == 0:
        raise EnvironmentTrouble("a stand-in relay wasn't ready within 20 s (a sample)")
test("HVS-001", "a sample heavy function test", first_time)
done()
""", tier=1, extra="# heavy: yes — a sample\n")
    code, out = quiet_main(["--tier", "1"], files=[rt.TestFile(hvtrouble), rt.TestFile(js_ok)], slots=hv2_slots,
                           results=os.path.join(d, "heavy2-results"), retry_wait=0.1)
    row("RUN-088", "machine trouble in a heavy tier-1 file (its exit 3 and the marked line) is said, and the file is rerun "
        "once, alone, and passes, as a screen test's is; the light file beside it is untouched",
        code == 0 and runs_of("hvtrouble") == 2
        and "test_hvtrouble.py: the machine's or the browser's trouble — a stand-in relay wasn't ready" in out
        and "1 file retried after a stand-in relay wasn't ready within 20 s (a sample)" in out
        and "Tests: 2 file(s) passed, 0 failed" in out,
        f"exit {code}, runs {runs_of('hvtrouble')}: {out[-600:]}")

    # The whole path of a heavy tier-1 file's trouble, end to end: a stand-in that ends as this file does
    # (environment_trouble.tally: its rows, a check the machine's trouble stopped counted apart) — the first time a check
    # is stopped by a late stand-in relay, then it passes — through the real main(), with slots of its own and a record.
    e2e_slots = ts.Slots(count=6, folder=os.path.join(d, "slots-heavy3"))
    e2e_rec = os.path.join(d, "heavy3-results")
    late_why = "a stand-in relay wasn't ready within 20 s — the machine was too slow to start it (a sample)"
    hv_e2e = write("test_hve2e.py", f"""# sample
# tags: heavy-sample, tier 1
# covers: tools/run_tests.py
# heavy: yes — a stand-in for test/test_run_tests.py
import os, sys
sys.path.insert(0, {tools_dir!r})
import environment_trouble
{count_runs("hve2e")}results, events = [("HVE-001", "a check", True, "")], []
if n == 0:
    results.append(("HVE-002", "a check a late stand-in relay stopped", None, {late_why!r}))
    events.append(("env", {late_why!r}))
    print("  ! HVE-002 stopped by the machine's trouble, not a test failure: " + {late_why!r})
else:
    results.append(("HVE-002", "the same check", True, ""))
lines, code = environment_trouble.tally(results, events)
print(chr(10).join(lines))
sys.exit(code)
""")
    code, out = quiet_main(["--tier", "1"], files=[rt.TestFile(hv_e2e), rt.TestFile(js_ok)], slots=e2e_slots,
                           results=e2e_rec, retry_wait=0.1)
    entry, e2e_last = entry_of(e2e_rec, "test_hve2e.py")
    tries = entry.get("retried") or [{}]
    row("RUN-093", "a heavy tier-1 file that ends as this one does, end to end through the runner: its first run says '1 "
        "passed, 0 failed, 1 stopped by the machine's trouble' and the marked line, exits 3 — said; the file is rerun "
        "once, alone, and passes; the summary says 2 passed, 0 failed, 1 retried; the record notes the retry (its reason, "
        "both outputs, 'passed') and the file passed with its rerun's counts",
        code == 0 and runs_of("hve2e") == 2
        and f"test_hve2e.py: the machine's or the browser's trouble — {late_why}" in out
        and "Tests: 2 file(s) passed, 0 failed" in out and out.count("file retried after") == 1
        and f"1 file retried after {late_why} — its first output: {tries[0].get('first_output')}" in out
        and [ln.strip() for ln in text_of(tries[0].get("first_output")).splitlines() if ln.strip()][-2:]
        == ["1 passed, 0 failed, 1 stopped by the machine's trouble", f"ENVIRONMENT FAILURE: {late_why}"]
        and "2 passed, 0 failed" in text_of(tries[0].get("rerun_output"))
        and entry.get("result") == "passed" and entry.get("heavy") is True and entry.get("counts") == "2 passed, 0 failed"
        and len(entry.get("retried") or []) == 1 and tries[0].get("reason") == late_why and tries[0].get("rerun") == "passed"
        and e2e_last.get("result") == "passed",
        f"exit {code}, runs {runs_of('hve2e')}, entry {str(entry)[:500]}: {out[-700:]}")

    hp = {v: rt.read_header(write(f"test_hp_{i}.py", f"# sample\n# tags: hp-sample, tier 1\n# covers: a.js\n# heavy: {v}\n"))
          for i, v in enumerate(["yes", "yes — it starts many processes", "no", "maybe"])}
    plain = rt.read_header(py_ok)
    lst_code, lst = quiet_main(["--tier", "1", "--list"], files=[rt.TestFile(hv_files[0]), rt.TestFile(py_ok)])
    row("RUN-089", "the heavy: header line — 'yes' (or 'yes — why') marks a file heavy, 'no' or no line leaves it light, "
        "anything else is a header problem naming the line; --list shows which files are heavy",
        hp["yes"].get("heavy") is True and hp["yes — it starts many processes"].get("heavy") is True
        and not hp["yes"]["problem"] and hp["no"].get("heavy") is False and plain.get("heavy") is False
        and "heavy" in str(hp["maybe"].get("problem")) and "maybe" in str(hp["maybe"].get("problem"))
        and any("test_hva.py" in ln and "heavy" in ln for ln in lst.splitlines())
        and not any("test_c.py" in ln and "heavy" in ln for ln in lst.splitlines()),
        f"{ {k: (v.get('heavy'), v['problem']) for k, v in hp.items()} }, plain {plain.get('heavy')}: {lst[-300:]}")

    # This file's own judgment of a late stand-in (standin_late) and the exit rule it shares with the harness.
    lp = os.path.join(d, "pids-late.txt")
    with open(lp, "w") as f:
        f.write("relay 111\nserver 112\nrelay 222\n")
    open(lp + ".ready-111", "w").close()            # the first try said "Ready"; the last one (222) didn't
    late_last = standin_late("the local relay couldn't start in 2 tries: 1) …; 2) didn't say it was ready within 20 s.",
                             lp, "20 s")
    late_runner = standin_late("the local relay said it was ready on port 1, not on its own port 2.", lp, "20 s")
    open(lp + ".ready-222", "w").close()
    late_ready = standin_late("the local relay didn't say it was ready within 20 s.", lp, "20 s")
    try:
        et = rt.environment_trouble
        codes = [et.exit_code([]), et.exit_code([("env", "late")]), et.exit_code([("env", "late")], stopped=1),
                 et.exit_code([("env", "late"), ("fail", "X-1")]), et.exit_code([("fail", "X-1"), ("env", "late")]),
                 et.exit_code([("fail", "X-1")])]
        line = et.mark_line([("fail", "X-1"), ("env", "late (a sample)"), ("env", "again")])
    except Exception as e:      # noqa: BLE001 — not built yet
        codes, line = f"{type(e).__name__}: {e}", None
    row("RUN-090", "a stand-in relay's lateness is the machine's only when its LAST try never reached its ready line and "
        "the runner waited its whole time; anything else is the runner's. The exit rule, one function shared with the "
        "harness: nothing failed → 0 (trouble only noted), the trouble first and something stopped or failed → 3, a "
        "failure first → 1; the marked line names the first trouble",
        bool(late_last) and late_runner is None and late_ready is None and codes == [0, 0, 3, 3, 1, 1]
        and line == "ENVIRONMENT FAILURE: late (a sample)",
        f"last {late_last!r}, runner {late_runner!r}, ready {late_ready!r}, codes {codes}, line {line!r}")

    # A script the page loads from a library host (React from unpkg.com…) that failed to DOWNLOAD is the network's (or
    # the host's) trouble — the lab of 2026-11-17 failed a start-up on "ReactDOM is not defined" — never one that
    # loaded and then threw. tools/environment_trouble.py decides; rw.py gathers what the browser said.
    rd = "https://unpkg.com/react-dom@18/umd/react-dom.production.min.js"
    try:
        fails = [et.library_download_failed(rd, "script", failure="net::ERR_CONNECTION_RESET"),
                 et.library_download_failed(rd, "script", failure="net::ERR_TIMED_OUT"),
                 et.library_download_failed(rd, "script", status=503),
                 et.library_download_failed(rd, "script", status=200, body_size=0),
                 et.library_download_failed("https://fonts.googleapis.com/css2?family=Lato", "stylesheet",
                                            failure="net::ERR_NAME_NOT_RESOLVED")]
        fine = [et.library_download_failed(rd, "script", status=200, body_size=130_000),
                et.library_download_failed(rd, "script", failure="net::ERR_ABORTED"),       # a page change cut it short
                et.library_download_failed(rd, "script", failure="net::ERR_FAILED"),        # a test refusing it
                et.library_download_failed(rd, "script", status=404),                       # a wrong address: ours
                et.library_download_failed(rd, "script", status=302, body_size=0),          # a redirect has no body
                et.library_download_failed("http://localhost:8123/dist/readerwrangler.js", "script",
                                           failure="net::ERR_CONNECTION_RESET"),            # ours: net_error's to judge
                et.library_download_failed("https://unpkg.com/x/logo.png", "image", failure="net::ERR_TIMED_OUT")]
        said = [et.library_failure_in_console("Failed to load resource: net::ERR_CONNECTION_RESET", rd),
                et.library_failure_in_console("Failed to load resource: the server responded with a status of 503 "
                                              "(Service Unavailable)", rd)]
        unsaid = [et.library_failure_in_console("Failed to load resource: the server responded with a status of 404 "
                                                "(Not Found)", rd),
                  et.library_failure_in_console("Failed to load resource: net::ERR_CONNECTION_RESET",
                                                "http://localhost:8123/x.js")]
        own = ["error: error · UI-03 · Uncaught error: Uncaught ReferenceError: ReactDOM is not defined "
               "(readerwrangler.js?v=1:20474)", "crash: ReactDOM is not defined"]
        nd = [et.library_not_defined(own, [rd]), et.library_not_defined(own, ["https://unpkg.com/react@18/umd/x.js"]),
              et.library_not_defined(own + ["crash: cdn script threw"], [rd]), et.library_not_defined([], [rd]),
              et.library_not_defined(["crash: fooBar is not defined"], [rd])]
        html = open(os.path.join(ROOT, "readerwrangler.html"), encoding="utf-8").read() \
            + open(os.path.join(ROOT, "reset.html"), encoding="utf-8").read()
        srcs = re.findall(r'<script[^>]*\ssrc="(https://[^"]+)"', html) \
            + re.findall(r'<link[^>]*href="(https://[^"]+)"[^>]*rel="stylesheet"', html) \
            + re.findall(r'<link[^>]*rel="stylesheet"[^>]*href="(https://[^"]+)"', html)
        unknown_hosts = sorted({et.host_of(u) for u in srcs} - set(et.LIBRARY_HOSTS) - set(et.NOT_LIBRARY_HOSTS))
        unused = [g for g, part in et.LIBRARY_GLOBALS.items() if not any(part in u for u in srcs)]
    except Exception as e:      # noqa: BLE001 — not built yet
        fails, fine, said, unsaid, nd, unknown_hosts, unused = f"{type(e).__name__}: {e}", [], [], [], [], ["?"], ["?"]
    row("RUN-091", "a library script or stylesheet (unpkg.com, cdnjs, Google Fonts…) failed to download — refused, reset, "
        "timed out, answered 5xx or with nothing — is the network's trouble; never a request cut short (ERR_ABORTED), "
        "refused by a test (ERR_FAILED), a 404, an image, or our own server's; the console's words for it are read the "
        "same; a start-up whose ONLY errors are 'X is not defined' for a library whose script failed is told apart from "
        "one with an error of its own; every library host and global the pages use is in the table",
        isinstance(fails, list) and all(fails) and "ERR_CONNECTION_RESET" in fails[0] and "503" in fails[2]
        and fine == [None] * 7 and all(said) and unsaid == [None, None]
        and nd == [["ReactDOM"], None, None, None, None] and not unknown_hosts and not unused,
        f"fails {fails}, fine {fine}, said {said}, unsaid {unsaid}, not defined {nd}, hosts not in the table "
        f"{unknown_hosts}, globals no page loads {unused}")

    # The harness's side (test/ui/harness.py) — its exit code is the mechanism: 3 only for the machine's or the
    # browser's trouble, and only when no test had failed before it. Run as their own processes, as the runner would.
    def harness_exit(body):
        p = harness_file(f"harness_case_{abs(hash(body)) % 10 ** 8}.py", body, tier=1)
        r = subprocess.run([sys.executable, p], capture_output=True, timeout=60)
        return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")

    trouble = 'def trouble():\n    raise EnvironmentTrouble("the page never loaded (a sample)")\n'
    cases = {
        "trouble in a test → 3, marked": (trouble + 'test("HX-001", "t", trouble)\ndone()\n', 3, True),
        "a failure, THEN trouble → 1": ('test("HX-002", "t", lambda: check(False, "x"))\n' + trouble
                                       + 'test("HX-003", "t", trouble)\ndone()\n', 1, False),
        "trouble seen, then a failure → 3": ('environment("a request to our own server failed (a sample)")\n'
                                            'test("HX-004", "t", lambda: check(False, "x"))\ndone()\n', 3, True),
        "trouble seen, all passed → 0": ('environment("a sample")\ntest("HX-005", "t", lambda: None)\ndone()\n', 0, False),
        "trouble outside any test (the App's start) → 3": ('test("HX-006", "t", lambda: None)\n'
                                                          'raise EnvironmentTrouble("our web server didn\'t start")\n', 3, True),
        "an ordinary error outside any test → 1": ('raise RuntimeError("a bug")\n', 1, False),
    }
    got = {}
    for what, (body, want, marked) in cases.items():
        c, o = harness_exit(body)
        has_mark = any(ln.startswith("ENVIRONMENT FAILURE:") for ln in o.splitlines())
        got[what] = (c, has_mark, c == want and has_mark == marked)
    row("RUN-080", "the screen-test harness exits 3 — with a line starting 'ENVIRONMENT FAILURE: <reason>' — only for the "
        "machine's or the browser's trouble with no test failed before it; an assertion, or a failure before the trouble, "
        "exits 1; trouble that failed nothing exits 0",
        all(v[2] for v in got.values()), str(got))
    c, o = harness_exit('from harness import on_failure\non_failure(lambda label: "C:/x/" + label + ".png")\n'
                        'test("HX-007", "fails", lambda: check(False, "x"))\ntest("HX-008", "passes", lambda: None)\ndone()\n')
    row("RUN-081", "a failing test's screenshot: the harness asks the screen (rw.App registers it) and prints where it went, "
        "under the failure — only for a failure",
        c == 1 and "screenshot: C:/x/HX-007.png" in o and "HX-008.png" not in o, f"exit {c}: {o[-300:]}")
    try:
        import environment_trouble as et
        app = ["localhost:8123", "127.0.0.1:8123"]
        relay = ["127.0.0.1:9000"]
        verdicts = [et.net_error("net::ERR_NO_BUFFER_SPACE", "http://localhost:8123/icons/logo.png", app, relay),
                    et.net_error("net::ERR_INSUFFICIENT_RESOURCES", "http://127.0.0.1:9000/pointer/x", app, relay),
                    et.net_error("net::ERR_CONNECTION_REFUSED", "http://localhost:8123/dist/readerwrangler.js", app, relay),
                    et.net_error("net::ERR_CONNECTION_REFUSED", "http://127.0.0.1:9000/pointer/x", app, relay),
                    et.net_error("net::ERR_FAILED", "http://localhost:8123/x.png", app, relay),
                    et.net_error("net::ERR_ABORTED", "http://localhost:8123/x.png", app, relay),
                    et.net_error("net::ERR_NO_BUFFER_SPACE", "https://m.media-amazon.com/x.jpg", app, relay)]
        reasons = [et.reason(3, "1 passed, 0 failed\nENVIRONMENT FAILURE: the page never loaded\n"),
                   et.reason(3, "1 passed, 1 failed\n"), et.reason(1, "ENVIRONMENT FAILURE: the page never loaded\n")]
    except Exception as e:      # noqa: BLE001 — not built yet
        verdicts, reasons = f"{type(e).__name__}: {e}", None
    row("RUN-082", "which network errors are the machine's: short of buffers or memory on the way to our web server or "
        "our local relay; a refused connection to our web server only (to the relay it may be the relay code under test); "
        "never a request a test refuses on purpose (ERR_FAILED), one a page change cut short (ERR_ABORTED), or one to "
        "anywhere else — and a reason only from exit 3 AND the marked line",
        verdicts == ["ERR_NO_BUFFER_SPACE", "ERR_INSUFFICIENT_RESOURCES", "ERR_CONNECTION_REFUSED", None, None, None, None]
        and reasons == ["the page never loaded", None, None],
        f"{verdicts} | {reasons}")

# The summary (checks stopped by the machine's trouble counted apart) and the harness's exit rule, in one place
# (tools/environment_trouble.py tally): 3, with the marked line, only when the machine's trouble came first (RUN-093).
end_lines, code = rt.environment_trouble.tally(results, events)
print("\n".join(end_lines))
sys.exit(code)
