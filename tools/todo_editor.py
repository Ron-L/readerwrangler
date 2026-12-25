#!/usr/bin/env python3
"""
todo_editor.py — the TODO page: TODO.md in the browser, where dragging a task moves it in the file (#141, "Make the
TODO page match TODO.md exactly…", decided 2026-12-10 and at the 2026-12-22 check-in — docs/design/TODO-EDITOR.md).

    py tools/todo_editor.py              start it and open the page (double-click works; the Start-menu shortcut
                                          "ReaderWrangler TODO" runs this — tools/shortcuts.py writes it)
    py tools/todo_editor.py --release    the release step: take every ✅ task out of TODO.md (a card with its
                                          sub-tasks) and print the `done <id>` line for the release commit

THE RULE (the task's Decided item 10): the page shows everything in TODO.md — every section, its opening lines, every
task — and writes TODO.md itself; read and written back with nothing changed, the file is byte for byte the same.
Both halves are tested: test/test_todo_file.py (the reader, also on the real file at every commit that changes it),
test/ui/test_todo_editor_page.py (every task on the screen).

How it works:
  * TODO.md is the record; the page holds nothing of its own (the claude.ai review page and its "apply" are retired).
    It edits the MAIN folder's TODO.md even when started from a working copy (tools/copies.py's main_folder) — a
    move made while that folder is on a sprint branch lands there, and the page says which branch it is.
  * Every change is one request naming tasks by ID, never by line number, carrying the file's version as the page
    last saw it (a fingerprint of the whole file). Under one lock the server reads the file again, refuses if it
    changed since (a change never lands on a newer file — the page reloads and says so), makes the change through
    tools/todo_file.py, rebuilds the table of contents and swaps the new file in (written beside it first, so a
    crash can't leave half a file). The page checks the version every 2 seconds and redraws when it changes.
  * A file the reader can't place makes the page read-only, naming the line to fix — it never writes a file it
    couldn't read.
  * Undo: the page's own last changes, each put back exactly — refused if the file changed since.
  * Commit…: a message written from the page's own changes (and a line if TODO.md also holds changes made outside
    the page), editable; Commit commits TODO.md alone and copies the branch to dev (the backup push).
  * Only this PC: it listens on 127.0.0.1 alone, port 8141, Python's "reuse address" off (a second server can't
    share the port — a second start finds the first and opens its page), and refuses a request that names another
    host, lacks this start's key, or isn't JSON (a web page in another tab can't send it changes).

RW_TODO_FILE (the tests): a TODO.md to edit instead of the main folder's. Tested by test/test_todo_editor.py.
"""
import argparse
import html
import http.server
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import webbrowser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import todo_file as tf  # noqa: E402

PORT = 8141
HOST = "127.0.0.1"
APP = "readerwrangler-todo"
TEMPLATE = os.path.join(ROOT, "tools", "todo_editor_page.tmpl")   # not .html: GitHub publishes every file (check 12)
UNDO_DEPTH = 20
webbrowser_open = webbrowser.open    # the tests put a stand-in here — never a real browser

# Each section's colour on the page — from the section a card sits in (TODOREVIEW-005, carried over as TODOEDIT-…)
COLOURS = {"Current sprint": "sprint", "Before launch": "must", "Before launch, if it fits": "should",
           "After launch": "after", "Watching": "watching", "Someday": "someday", "Backlog": "backlog"}


def todo_path():
    """The TODO.md this edits: RW_TODO_FILE, else the main folder's (never a working copy's)."""
    if os.environ.get("RW_TODO_FILE"):
        return os.environ["RW_TODO_FILE"]
    import copies
    return os.path.join(copies.main_folder(ROOT), "TODO.md")


# --- what the page shows -----------------------------------------------------------------------------------------------
def clean(s):
    s = re.sub(r"~~.*?~~", "", s).replace("**", "")
    s = re.sub(r"(?<![\w])_([^_]+)_(?![\w])", r"\1", s)
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"\s*\((Ron|Claude|Ron \+ Claude|outside review)[^)]*\)", "", s)
    return re.sub(r"\s+", " ", s).strip(" —:;,")


def summarize(body):
    """The plan in short: a "How, in plain words" list if the task has one, else the Decided / Revised lists' lead lines
    (else its own numbered steps); plus the "How (technical)" bullets. (From the retired review page.)"""
    items, mode, cur = [], None, None
    has_plain = any(ln.startswith("**How, in plain words**") for ln in body)
    for ln in body:
        if ln.startswith("**How, in plain words**"):
            mode = "plain"
            continue
        if not has_plain and re.match(r"^\*\*(Decided|Revised)", ln):
            mode = "dec"
            continue
        if re.match(r"^\*\*How \(technical\)", ln):
            mode = "tech"
            continue
        if re.match(r"^\*\*", ln) and mode:
            mode = None
        if mode is None:
            continue
        m = re.match(r"^(\d+)\. (.*)", ln) if mode in ("dec", "plain") else re.match(r"^- (.*)", ln)
        if m:
            cur = [mode, m.group(m.lastindex)]
            items.append(cur)
        elif cur and ln.startswith("   ") and not re.match(r"^\s+\d+\. ", ln):
            cur[1] += " " + ln.strip()
        elif not ln.strip():
            cur = None
    if not any(md in ("dec", "plain") for md, _ in items):
        cur = None
        for ln in body:
            m = re.match(r"^(\d+)\. (.*)", ln)
            if m:
                cur = ["dec", m.group(2)]
                items.append(cur)
            elif cur and ln.startswith("   ") and not re.match(r"^\s+\d+\. ", ln):
                cur[1] += " " + ln.strip()
            elif not ln.strip():
                cur = None
    how, tech, plain = [], [], False
    for md, txt in items:
        if "superseded" in txt:
            continue
        if md == "plain":
            how.append(clean(txt))
            plain = True
            continue
        bold = re.match(r"\*\*(.+?)\*\*", txt)
        lead = clean(bold.group(1)) if bold else ""
        rest = clean(txt[bold.end():] if bold else txt)
        first = re.split(r"(?<=[.;])\s", rest, maxsplit=1)[0]
        s = (lead + " — " + first) if (lead and len(lead) < 70 and first) else (lead or first)
        s = s[:220] + ("…" if len(s) > 220 else "")
        (how if md == "dec" else tech).append(s)
    return how[:8], tech[:4], plain


def task_view(node):
    body = node.body
    text = "\n".join(body)
    why = re.search(r"_Why it matters:_\s*(.+?)(?:\n\n|\n\*\*|$)", text + "\n\n", re.S)
    how, tech, plain = summarize(body)
    labels = node.labels
    return {"id": node.id, "n": node.number, "title": node.title, "done": node.done, "level": node.level,
            "days": tf.task_days(node)[0],
            "labels": {k: labels.get(k, "") for k in tf.LABEL_ORDER}, "labelled": node.label_index() is not None,
            "note": node.note, "why": clean(why.group(1)) if why else "", "how": how, "tech": tech, "plain": plain,
            "text": text.strip("\n"), "subs": [task_view(k) for k in node.children]}


def view(todo):
    out = []
    for s in todo.sections:
        name = tf.section_name(s)
        out.append({"name": name, "colour": COLOURS.get(name, "other"), "header": s.header,
                    "opening": "\n".join(s.lead[1:]).strip("\n"), "cards": [task_view(c) for c in s.children]})
    return out


# --- the file ---------------------------------------------------------------------------------------------------------
class Editor:
    """One TODO.md: reads it fresh for every request (nothing to drift), changes it under one lock."""

    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()
        self.undo = []           # [(bytes before, version after, what)] — the page's own last changes
        self.actions = []        # [(what, version before, version after)] since the last commit — the message

    def read(self):
        """The file's bytes — retried a moment if Windows says another program holds it (VS Code saving, the page's own
        swap), as write() is: a busy moment is not an error (TODOPAGE-003 caught it, 2026-12-22)."""
        for attempt in range(10):
            try:
                with open(self.path, "rb") as f:
                    return f.read()
            except PermissionError:
                if attempt == 9:
                    raise
                time.sleep(0.2)

    def folder(self):
        return os.path.dirname(os.path.abspath(self.path))

    def git(self, *args, timeout=60):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        return subprocess.run(["git", *args], cwd=self.folder(), capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout, env=env)

    def branch(self):
        try:
            r = self.git("branch", "--show-current", timeout=10)
            return r.stdout.strip() if r.returncode == 0 else ""
        except (OSError, subprocess.TimeoutExpired):
            return ""

    def pace(self):
        """The backlog report's measured pace (tools/backlog-pace.json beside this TODO.md — the main folder's), or None:
        no file, or one that can't be read (#156)."""
        try:
            with open(os.path.join(self.folder(), "tools", "backlog-pace.json"), encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else None
        except (OSError, ValueError):
            return None

    def head_version(self):
        try:
            r = subprocess.run(["git", "show", "HEAD:./" + os.path.basename(self.path)], cwd=self.folder(),
                               capture_output=True, timeout=10,
                               env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")})
            return tf.version(r.stdout) if r.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired):
            return None

    def state(self, data=None):
        data = self.read() if data is None else data
        out = {"version": tf.version(data), "file": self.path, "branch": self.branch(), "problem": None,
               "sections": [], "undo": self.undo[-1][2] if self.undo else None, "tasks": 0, "pace": self.pace()}
        try:
            todo = tf.parse(data.decode("utf-8"))
            out["sections"] = view(todo)
            out["tasks"] = len(todo.tasks())
        except tf.Unreadable as e:
            out["problem"] = {"line": e.line, "reason": e.reason}
        except UnicodeDecodeError as e:
            out["problem"] = {"line": data[:e.start].count(b"\n") + 1, "reason": "a character that isn't UTF-8"}
        return out

    def write(self, data, expect=None):
        """Write beside the file, then swap it in — retried a moment if Windows says another program holds it. `expect`:
        the version the file must still have just before the swap (an outside save in between is never written over;
        a sliver of time remains — Windows has no compare-and-swap for files; the plan's risk 2)."""
        fd, tmp = tempfile.mkstemp(prefix=".todo-", suffix=".tmp", dir=self.folder())
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        if expect is not None and tf.version(self.read()) != expect:
            os.unlink(tmp)
            raise tf.Refused("TODO.md changed on disk at that very moment, so that change wasn't made. The page now "
                             "shows the file as it is.")
        for attempt in range(10):
            try:
                os.replace(tmp, self.path)
                return
            except PermissionError:
                time.sleep(0.2)
        os.unlink(tmp)
        raise tf.Refused("Windows wouldn't let the page save TODO.md (another program has it open). Nothing changed — "
                         "try again in a moment.")

    def change(self, version, op):
        """One change from the page → (state, refusal message or None)."""
        with self.lock:
            data = self.read()
            if tf.version(data) != version:
                return self.state(data), ("TODO.md changed on disk since the page last read it, so that change wasn't "
                                          "made. The page now shows the file as it is — make the change again if you "
                                          "still want it.")
            try:
                todo = tf.parse(data.decode("utf-8"))
                what = apply(todo, op)
                new = tf.with_toc(todo.text()).encode("utf-8")
                tf.parse(new.decode("utf-8"))                 # never write a file the reader can't read back
                if new != data:
                    self.write(new, expect=version)
                    self.undo = (self.undo + [(data, tf.version(new), what)])[-UNDO_DEPTH:]
                    self.actions.append((what, tf.version(data), tf.version(new)))
                return self.state(new), None
            except tf.Unreadable as e:
                return self.state(data), f"TODO.md can't be changed from the page until line {e.line} is fixed: {e.reason}."
            except tf.Refused as e:
                return self.state(), str(e)

    def undo_last(self, version):
        with self.lock:
            data = self.read()
            if not self.undo:
                return self.state(data), "There's nothing of the page's to undo."
            before, after, what = self.undo[-1]
            if tf.version(data) != after:
                return self.state(data), ("TODO.md changed since the page's last change, so it can't be undone without "
                                          "losing that newer change. Nothing was undone.")
            if version != after:
                return self.state(data), "The page wasn't showing the latest TODO.md; it does now. Nothing was undone."
            try:
                self.write(before, expect=after)
            except tf.Refused as e:
                return self.state(data), str(e)
            self.undo.pop()
            if self.actions and self.actions[-1][2] == after:
                self.actions.pop()
            else:
                self.actions.append((f"undid: {what}", after, tf.version(before)))
            return self.state(before), None

    def commit_message(self):
        """(message, anything to commit?) — the page's own changes in plain words, and a line for any others."""
        data = self.read()
        now, head = tf.version(data), self.head_version()
        acts = self.actions
        for k, (_, _, after) in enumerate(acts):      # changes already committed (by anyone) leave the list
            if after == head:
                acts = acts[k + 1:]
        if now == head:
            self.actions = []
            return "", False
        chain = [head] + [a[2] for a in acts]
        outside = not acts or any(a[1] != chain[k] for k, a in enumerate(acts)) or acts[-1][2] != now
        lines = [a[0] for a in acts]
        if len(lines) == 1:
            msg = f"TODO, from the TODO page: {lines[0]}"
        elif lines:
            msg = f"TODO, from the TODO page: {len(lines)} changes\n\n" + "\n".join(f"- {ln}" for ln in lines)
        else:
            msg = "TODO: changes made outside the TODO page"
        if outside and acts:
            msg += "\n\nTODO.md also holds changes made outside the page."
        return msg, True

    def commit(self, message):
        """Commit TODO.md alone with `message`, then copy the branch to dev. → (ok, what happened, in words)."""
        message = (message or "").strip()
        if not message:
            return False, "The message is empty — write a line saying what changed."
        with self.lock:
            fd, mf = tempfile.mkstemp(prefix="todo-commit-", suffix=".txt")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(message + "\n")
            try:
                r = self.git("commit", "-F", mf, "--", os.path.basename(self.path), timeout=600)
            finally:
                os.unlink(mf)
            if r.returncode != 0:
                said = (r.stdout + r.stderr).strip()
                return False, "Not committed. Git said:\n" + said[-2000:]
            self.actions, self.undo = [], []
            branch = self.branch()
            p = self.git("push", "dev", branch, timeout=180)
            if p.returncode != 0:
                return True, (f"Committed on {branch}. The copy to dev didn't go — git said:\n"
                              + (p.stdout + p.stderr).strip()[-1500:])
            return True, f"Committed on {branch}, and copied to dev."


def short(node):
    t = node.title
    t = f'"{t if len(t) <= 60 else t[:58].rstrip() + "…"}"'
    return t if node.number is None else f"{tf.num(node.number)} {t}"


def apply(todo, op):
    """Make one change; return what it did, in plain words (for the commit message and the Undo button)."""
    kind = op.get("op")
    tid = op.get("id")
    if kind == "move":
        node, parent, i = todo.find(tid)
        before = op.get("before")
        todo.move_card(tid, op.get("to"), before)
        sec = todo.section(op.get("to"))
        j = sec.children.index(node)
        where = f"after {short(sec.children[j - 1])}" if j else "at the top"
        return f"moved {short(node)} to {op.get('to')}, {where}" if parent is not sec else \
            f"moved {short(node)} in {op.get('to')}, {where}"
    if kind == "move_sub":
        node, card, _ = todo.find(tid)
        todo.move_sub(tid, op.get("before"))
        j = card.children.index(node)
        where = f"after {short(card.children[j - 1])}" if j else "first"
        return f"moved {short(node)} inside {short(card)}, {where}"
    if kind == "label":
        node = todo.find(tid)[0]
        todo.set_label(tid, op.get("key"), op.get("value"))
        node = todo.find(tid)[0]
        value = (op.get("value") or "").strip()
        return f"{op.get('key')} of {short(node)}: {value}" if value else f"{op.get('key')} of {short(node)} cleared"
    if kind == "note":
        node = todo.find(tid)[0]
        had = node.note
        todo.set_note(tid, op.get("text"))
        return f"a note on {short(node)}" if (op.get("text") or "").strip() else \
            (f"the note on {short(node)} removed" if had else f"no note on {short(node)}")
    if kind == "done":
        node = todo.find(tid)[0]
        todo.set_done(tid, bool(op.get("done")))
        return f"Done: {short(node)}" if op.get("done") else f"not done after all: {short(node)}"
    raise tf.Refused("The page asked for a change this version doesn't know — reload the page.")


# --- the server -------------------------------------------------------------------------------------------------------
class Server(http.server.ThreadingHTTPServer):
    allow_reuse_address = False      # Windows would let a second server share the port silently (2026-10-15)
    daemon_threads = True


def make_handler(editor, key, port):
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    allowed_origins = {f"http://{h}" for h in allowed_hosts}

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            if os.environ.get("RW_TODO_QUIET") != "1":
                sys.stderr.write("%s - %s\n" % (self.log_date_time_string(), fmt % args))

        def send(self, code, body, ctype="application/json; charset=utf-8"):
            data = body if isinstance(body, bytes) else (json.dumps(body, ensure_ascii=False).encode("utf-8")
                                                         if not isinstance(body, str) else body.encode("utf-8"))
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def refused(self):
            """Why this request is refused, or None: another host's name, a foreign page's origin, no key."""
            if self.headers.get("Host") not in allowed_hosts:
                return "another host's name"
            origin = self.headers.get("Origin")
            if origin is not None and origin not in allowed_origins:
                return "another site's page"
            path = self.path.split("?")[0]
            if path.startswith("/api/") and path != "/api/hello" and \
                    not secrets.compare_digest(self.headers.get("X-TODO-Key", ""), key):
                return "no key"
            return None

        def do_GET(self):
            why = self.refused()
            if why:
                return self.send(403, {"refused": why})
            path = self.path.split("?")[0]
            if path == "/":
                page = open(TEMPLATE, encoding="utf-8").read()
                page = page.replace("{{KEY}}", key).replace("{{COLOURS}}", html.escape(json.dumps(COLOURS)))
                page = page.replace("{{CHOICES}}", html.escape(json.dumps(
                    {"kinds": tf.KINDS, "sizes": tf.SIZES, "groups": tf.GROUPS, "tests": tf.TESTS})))
                return self.send(200, page, "text/html; charset=utf-8")
            if path == "/api/hello":
                return self.send(200, {"app": APP})
            if path == "/api/version":
                return self.send(200, {"version": tf.version(editor.read())})
            if path == "/api/todo":
                return self.send(200, editor.state())
            if path == "/api/commit-message":
                msg, anything = editor.commit_message()
                return self.send(200, {"message": msg, "anything": anything, "branch": editor.branch()})
            return self.send(404, {"refused": "no such page"})

        def do_POST(self):
            why = self.refused()
            if why:
                return self.send(403, {"refused": why})
            if (self.headers.get("Content-Type") or "").split(";")[0].strip() != "application/json":
                return self.send(415, {"refused": "not JSON"})
            try:
                n = int(self.headers.get("Content-Length") or 0)
                req = json.loads(self.rfile.read(n).decode("utf-8")) if n else {}
                if not isinstance(req, dict):
                    raise ValueError
            except (ValueError, UnicodeDecodeError):
                return self.send(400, {"refused": "not JSON"})
            path = self.path.split("?")[0]
            if path == "/api/change":
                st, msg = editor.change(req.get("version"), req.get("change") or {})
                return self.send(200 if msg is None else 409, {"todo": st, "refused": msg})
            if path == "/api/undo":
                st, msg = editor.undo_last(req.get("version"))
                return self.send(200 if msg is None else 409, {"todo": st, "refused": msg})
            if path == "/api/commit":
                ok, said = editor.commit(req.get("message"))
                return self.send(200 if ok else 409, {"ok": ok, "said": said, "todo": editor.state()})
            return self.send(404, {"refused": "no such page"})

    return Handler


def whats_on_port(port, timeout=3):
    """"todo" (this page's server, already running), "other" (another program) or None (free)."""
    try:
        with urllib.request.urlopen(f"http://{HOST}:{port}/api/hello", timeout=timeout) as r:
            return "todo" if json.loads(r.read().decode("utf-8")).get("app") == APP else "other"
    except urllib.error.HTTPError:
        return "other"
    except (OSError, ValueError):
        import socket
        try:
            socket.create_connection((HOST, port), timeout).close()
            return "other"
        except OSError:
            return None


def page_url(port):
    return f"http://{HOST}:{port}/"


def start(path, port=PORT):
    """The server for `path`, listening on 127.0.0.1:port (not yet serving) — or SystemExit with what's on the port."""
    editor = Editor(path)
    key = secrets.token_urlsafe(24)
    try:
        server = Server((HOST, port), make_handler(editor, key, port))
    except OSError as e:
        raise SystemExit(f"todo_editor.py: can't start on port {port} — {e}\n"
                         "Another program (another TODO page?) is using it: close it, then try again.") from None
    server.editor = editor
    return server


def release(path):
    """The release step: every ✅ task out of TODO.md; returns the IDs that left (the commit's `done <id>` list)."""
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    todo = tf.parse(text)
    gone = todo.release()
    if gone:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(tf.with_toc(todo.text()))
    return gone


def main(argv=None):
    try:   # first: a double-click's window prints ✅ and — (the help text has a ✅ — TODOEDIT-009)
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass                                                         # (a stand-in, in the tests)
    ap = argparse.ArgumentParser(description="The TODO page: TODO.md in the browser.")
    ap.add_argument("--release", action="store_true", help="take every ✅ task out of TODO.md; print the done list")
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--no-open", action="store_true", help="don't open the page in the browser")
    a = ap.parse_args(argv)
    path = todo_path()
    if a.release:
        try:
            gone = release(path)
        except (tf.Refused, tf.Unreadable) as e:
            raise SystemExit(f"todo_editor.py --release: nothing changed — {e}") from None
        if not gone:
            print("No ✅ tasks in TODO.md — nothing taken out.")
        else:
            print(f"Took {len(gone)} finished task(s) out of {path}. Put this line in the release commit's message:\n")
            print("done " + ", ".join(gone))
        return 0
    there = whats_on_port(a.port)
    if there == "todo":
        print(f"The TODO page is already running — opening {page_url(a.port)}")
        if not a.no_open:
            webbrowser_open(page_url(a.port))
        return 0
    if there == "other":
        raise SystemExit(f"todo_editor.py: another program is using port {a.port}, so the TODO page can't start "
                         "there.\nClose that program, then try again.")
    server = start(path, a.port)
    print(f"The TODO page: {page_url(a.port)}  —  editing {path}")
    print("Close this window (or press Ctrl+C) to stop.")
    if not a.no_open:
        webbrowser_open(page_url(a.port))
    server.serve_forever()
    return 0


if __name__ == "__main__":
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)   # the pytools submodule is at the project root
    try:
        from pytools.keepopen import run
    except ImportError:
        print("todo_editor.py needs the pytools submodule. In the project folder run:\n"
              "    git submodule update --init\n"
              "then start it again.", file=sys.stderr)
        try:
            input("\nPress Enter to close this window.")
        except (EOFError, KeyboardInterrupt):   # no keyboard (run by another tool) — just exit
            pass
        sys.exit(1)
    run(main, pause="always" if "--release" in sys.argv else "error")
