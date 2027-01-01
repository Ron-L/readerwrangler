#!/usr/bin/env python3
"""
serve.py — ReaderWrangler's local development server (2026-10-15).

Python's standard web server, with the one difference that matters: it serves only what the real site serves.
Production (GitHub Pages) publishes exactly the files in git and never lists folders, so this server refuses:

  1. any path with a part starting with a dot   (.private/ — secrets; .git/; .claude/; .vscode/ …)
  2. anything git ignores                       (readerwrangler-backup-*.json — they hold relay credentials; scratch files)
  3. folder listings                            (a folder with an index.html still shows that page)

Refused paths get a plain 404, as if they didn't exist.

It also BUILDS on demand (2026-11-10, TODO "Faster loading"): the page loads the app compiled ahead of time from
dist/; a request for a compiled copy whose source changed rebuilds it first (tools/build.py). A source that doesn't
compile is served as a script that throws the compiler's message, so the page's error screen shows it.

It listens on the whole home network ON PURPOSE (a phone tests your local copy over Wi-Fi) — which is exactly why it
must not hand out private files to every device on that network. Same address and port as before
(http://localhost:8000), so everything the browser stores for ReaderWrangler stays put.

It warns first thing, LOUDLY, when this copy of the project isn't set up for the commit checks (git's core.hooksPath
isn't "git-hooks" — a clone never brings it), with the one command that fixes it (tools/setup_check.py; sprint 9,
TODO "Working-process safety net" item 1).

--open (sprint 9, TODO "The 'open' shortcut" — what tools/shortcuts.py's shortcut runs): open the app's page in the
default browser, starting the server first only if it isn't running. Already running → just the page (the running
server is left as it is). Another program on the port → says so, opens nothing. No restart or shutdown: serve.py only
serves files and rarely changes, and it listens on the home network on purpose — an off switch any device there could
press gains nothing (the utilities project's decision, 2026-10-31).

Usage:  py serve.py [port] [--open]   (default 8000; Windows: double-click it if .py files open with Python, and a
                                       shortcut to it in the Startup folder — Win+R -> shell:startup — starts it at logon)
        python serve.py [port] [--open]   (elsewhere)
It ANSWERS ONE FILE ITSELF (2026-12-31, TODO "The code set decides the cloud server, the bookmarklets and the look — not
contributor mode"): every page loads codeset.js first, and the committed file gives no answer — what readerwrangler.com
and the dev site serve, where the address decides. Here the answer is this folder's code set, one line:
`window._RW_CODESET = "dev";` when one of its git remotes points at the readerwranglerdev repo (a contributor's code is
always some version of dev), else "prod" (a private user's copy has only the readerwrangler repo) — tools/code_set.py,
the one rule. Worked out once, at start-up, and printed in its window: nothing to set or remember.

Needs git on the PATH (it asks git what's ignored); exits with a clear message if git isn't there.
Tested by test/test_serve.py (SERVE-001–012).
"""
import functools
import http.client
import http.server
import importlib.util
import io
import json
import os
import posixpath
import socket
import subprocess
import sys
import urllib.parse
import webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PORT = 8000
PAGE = "readerwrangler.html"
webbrowser_open = webbrowser.open     # how --open opens the page (the tests put a stand-in here — never a browser)

# 2026-11-10 (TODO "Faster loading"): the page loads the app BUILT ahead of time (dist/). A request for a built copy
# whose source is newer gets a fresh build first (~2 s), so the loop stays edit → refresh. tools/build.py is the one
# place that knows how to build.
_spec = importlib.util.spec_from_file_location("rw_build", os.path.join(ROOT, "tools", "build.py"))
build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)
BUILT = {f"{build.OUT_DIR}/{name}": name for name in build.SOURCES}
STYLES = f"{build.OUT_DIR}/{build.STYLES}"
# Sprint 9: are the commit checks on in this copy? (the one rule and wording — also Claude's session-start hook)
_spec = importlib.util.spec_from_file_location("rw_setup_check", os.path.join(ROOT, "tools", "setup_check.py"))
setup_check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(setup_check)
# 2026-12-31: which code set this folder runs, from its git remotes (the one rule — tools/copies.py reads it too)
_spec = importlib.util.spec_from_file_location("rw_code_set", os.path.join(ROOT, "tools", "code_set.py"))
code_set_rule = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(code_set_rule)
CODESET = "codeset.js"        # the address serve.py answers itself (the committed file: no answer — the address decides)


def git_available():
    try:
        r = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=ROOT,
                           capture_output=True, text=True, timeout=10)
        return r.returncode == 0 and r.stdout.strip() == "true"
    except (OSError, subprocess.TimeoutExpired):
        return False


@functools.lru_cache(maxsize=4096)
def git_ignores(rel_path):
    """True if git ignores this repo-relative path. Cached: a page load asks about the same ~30 files repeatedly."""
    r = subprocess.run(["git", "check-ignore", "-q", "--", rel_path], cwd=ROOT,
                       capture_output=True, timeout=10)
    return r.returncode == 0  # 0 = ignored, 1 = not ignored


def refusal_reason(url_path):
    """Why this request must be refused, or None if it may be served."""
    path = urllib.parse.unquote(urllib.parse.urlsplit(url_path).path)
    norm = posixpath.normpath("/" + path.lstrip("/"))       # collapses ./ and ../ before we judge it
    parts = [p for p in norm.split("/") if p]
    if any(p.startswith(".") for p in parts):
        return "private (dot) folder or file"
    rel = "/".join(parts)
    if rel and git_ignores(rel):
        return "kept out of git (not part of the site)"
    return None


class Server(http.server.ThreadingHTTPServer):
    # Python's server turns on "reuse address" — on Windows that lets a SECOND server open the same port silently
    # (found 2026-10-15: a double-click while one was running would split requests between two servers). Elsewhere
    # it only allows a quick restart, so keep it there.
    allow_reuse_address = os.name != "nt"
    # How many connections may wait while the server is busy. Python's default is 5, and on Windows the next one is
    # REFUSED, not queued — a page loading ~30 scripts at once on a PC busy with test browsers went past it (sprint 15,
    # 2026-12-22: AFFTAG-006's "ECONNREFUSED" in a full tier 2; SERVE-008).
    request_queue_size = 128

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Which code set this folder runs — asked of git once, here at start-up, and answered at every /codeset.js
        self.code_set = code_set_rule.code_set(code_set_rule.remotes(ROOT))


class Handler(http.server.SimpleHTTPRequestHandler):
    # Keep each connection open for the next file (2026-12-30, TODO "Test runs use up Windows' connection ports"):
    # Python's server speaks HTTP/1.0 unless told otherwise and closes the connection after EVERY file — 30–40 new
    # connections per page — and each closed one keeps its port for minutes; full test runs used up all of Windows'
    # ports (its system log, Tcpip 4231/4266). HTTP/1.1 needs every reply to say its length: the files, the refusals
    # and the redirects do (Python's own), and so do send_style_error / send_script_error below (SERVE-009).
    protocol_version = "HTTP/1.1"
    timeout = 60      # an idle open connection is closed after a minute, freeing its thread

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def send_head(self):
        reason = refusal_reason(self.path)
        if reason:
            self.log_message("REFUSED %s - %s", self.path, reason)  # plain hyphen: a Windows console garbles "—"
            self.send_error(404, "File not found")
            return None
        rel = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path).lstrip("/")
        if rel == CODESET:            # 2026-12-31: this folder's code set, worked out at start-up (Server)
            return self.send_script(f"window._RW_CODESET = {json.dumps(self.server.code_set)};\n")
        if rel in BUILT:
            try:
                if build.build_if_stale(BUILT[rel]):
                    self.log_message("built %s (its source changed)", rel)
            except build.BuildError as e:
                return self.send_script_error(f"ReaderWrangler build failed - {e}")
            except PermissionError as e:
                self.log_busy(rel, e)
        elif rel == STYLES:           # 2026-11-11: the styles, rebuilt when any page or script changed
            try:
                if build.styles_if_stale():
                    self.log_message("built %s (a page or script changed)", rel)
            except build.BuildError as e:
                return self.send_style_error(f"ReaderWrangler style build failed - {e}")
            except PermissionError as e:
                self.log_busy(rel, e)
        return super().send_head()

    def log_busy(self, rel, err):
        """The new build couldn't be swapped in: Windows refuses while another program — another server, e.g. a screen
        test's — is reading the old copy, even after build.py's retries. Serve the copy that's there (the next request
        tries again) rather than fail the page (2026-11-16, TODO "Faster sprints" item 3)."""
        self.log_message("REBUILD NOT SWAPPED IN %s - another program is reading it (%s); serving the existing copy",
                         rel, err)

    def send_style_error(self, message):
        """The styles don't build: serve a stylesheet that shows the message in a red line across the top of the page."""
        self.log_message("BUILD FAILED %s", message.replace("\n", " | ")[:300])
        body = ("html::before { content: %s; display: block; padding: 8px; background: #b91c1c; color: #fff; "
                "font: 14px sans-serif; white-space: pre-wrap; }\n" % json.dumps(message[:500])).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/css; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        return io.BytesIO(body)

    def send_script_error(self, message):
        """A source that doesn't compile: serve a one-line script that throws the compiler's message, so the page's
        load-error screen shows it (never a stale copy that hides the mistake)."""
        self.log_message("BUILD FAILED %s", message.replace("\n", " | ")[:300])
        return self.send_script(f"throw new Error({json.dumps(message)});\n")

    def send_script(self, text):
        """A script made here, not a file: its length said (HTTP/1.1 keeps the connection open — SERVE-009), never kept by
        the browser (it can change at the next start, or the next build)."""
        body = text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/javascript; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        return io.BytesIO(body)

    def list_directory(self, path):
        # Production never lists folders; a folder with an index.html never gets here (send_head serves the page).
        self.send_error(404, "File not found")
        return None


def parse_args(argv):
    """[port] [--open] → (port, open_page)."""
    rest = [a for a in argv if a != "--open"]
    return (int(rest[0]) if rest else DEFAULT_PORT), "--open" in argv


def page_url(port):
    return f"http://localhost:{port}/{PAGE}"


def whats_on_port(port, timeout=3):
    """What answers on the port: "app" (a server that serves the app's page — ours, already running), "other" (another
    program), or None (nothing — the server can start)."""
    try:
        socket.create_connection(("127.0.0.1", port), timeout).close()
    except OSError:
        return None
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        c.request("HEAD", "/" + PAGE)
        r = c.getresponse()
        return "app" if r.status == 200 and "text/html" in (r.getheader("Content-Type") or "") else "other"
    except (OSError, http.client.HTTPException):
        return "other"
    finally:
        c.close()


def start(port, open_page=False):
    """The server, listening on the port (all of the home network — on purpose, see the top); then the page opened in
    the browser when asked (the browser's request waits in line until serve_forever starts answering)."""
    try:
        server = Server(("", port), Handler)
    except OSError as e:
        sys.exit(f"serve.py: can't start on port {port} - {e}\n"
                 f"Usually another server (an older one?) is already using port {port}: close it, then start this again.")
    print(f"ReaderWrangler local server: {page_url(port)}")
    # Ron's words (2026-12-31, GLOSSARY.md) - a plain hyphen: a Windows console garbles "—"
    print(f"Code set: {server.code_set} - " + (f"this folder has a git remote for the {code_set_rule.DEV_REPO} repo"
                                              if server.code_set == "dev" else
                                              f"no git remote for the {code_set_rule.DEV_REPO} repo here (production code)"))
    print("Serving only what the real site serves (no dot-folders, nothing git ignores, no folder listings).")
    print("Close this window (or press Ctrl+C) to stop.")
    if open_page:
        webbrowser_open(page_url(port))
    return server


def main(argv=None):
    port, open_page = parse_args(sys.argv[1:] if argv is None else argv)
    if not git_available():
        sys.exit("serve.py: git isn't available here, so it can't tell which files are private.\n"
                 "Install git (or run this from inside the cloned repo) and start it again.")
    problem = setup_check.hooks_path_problem(ROOT)
    if problem:                    # first thing, so it can't scroll away
        for line in setup_check.warning_lines(problem):
            print(setup_check.red(line))
    if open_page:
        there = whats_on_port(port)
        if there == "app":
            print(f"ReaderWrangler's local server is already running - opening {page_url(port)}")
            webbrowser_open(page_url(port))
            return 0
        if there == "other":
            sys.exit(f"serve.py: another program is using port {port}, so ReaderWrangler can't start there.\n"
                     f"Close that program, then try again.")
    start(port, open_page).serve_forever()
    return 0


if __name__ == "__main__":
    # keepopen (the pytools submodule, 2026-10-16) keeps a double-clicked window open when startup fails, so the
    # message can be read — never inside a terminal or under another program; Ctrl+C stops quietly.
    try:
        from pytools.keepopen import run
    except ImportError:
        print("serve.py needs the pytools submodule. In the project folder run:\n"
              "    git submodule update --init\n"
              "then start it again.", file=sys.stderr)
        try:
            input("\nPress Enter to close this window.")
        except (EOFError, KeyboardInterrupt):   # no keyboard (run by another tool) — just exit
            pass
        sys.exit(1)
    run(main)
