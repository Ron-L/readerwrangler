"""
test/ui/rw.py — the shared setup every screen test uses (docs/design/TESTING.md §2, §5, §7).

    with App() as app:                      # serve.py on a free port + a fresh, throwaway Chrome profile
        app.restore(FIXTURE)                # File → Restore Backup… through the real menu and file box
        app.reload(); app.wait_loaded()     # F5, then the library's load finished (folders set, or the critical box)
        app.wait_console(AFTER_CHECK, since=n0)   # the check after an Import / Restore has run (a condition, never a sleep)
        app.until(cond); app.heard(pattern, n0)   # the waits — one set, each under LIMIT_MS (also: caught_up, settled,
        app.toast(*words); app.amber_look(words)  #   held — the section "the waits" below; TESTING.md §4)
        app.left_count("All Books")         # the count the left pane shows for an entry
        app.unexpected_console()            # console errors / warnings / crashes not on the known-noise list
        app.violations                      # requests to a relay or to Amazon — the tests must make none
        app.shot("name")                    # a screenshot in the artifacts folder
        app.covered_scroll_boxes()          # scroll areas something else covers (the status bar)
        app.show_boxes(locator, "name")     # outline a box and every box around it, each in its own color (Law 19)
        app.readings(locator)               # every piece of text in it, measured against what's behind it (test_readable.py)
        app.stub_outside(page)              # window.open and the clipboard RECORDED, never a real mail program or web page
        app.open_broken_app()               # a tab whose app code is broken on purpose → the "Something went wrong" screen

    App(zoom=1.25, size=(1000, 900))        # a window of 1000 x 900 screen pixels at 125% browser zoom
    App(before_load=fn)                     # fn(context) before the first page loads — route or stub a request
    App(code_set="dev")                     # the local copy's code set (default "prod": a private user's copy); the
                                            #   app.code_set attribute may change between loads; None = serve.py's own answer

    with App(relay=True) as app:            # the same, plus a LOCAL relay and a throwaway test channel (Cloud Sync on)
        app.upload_fetch(items)             # send books as the library fetcher does (one "books" run)
        app.import_from_relay()             # File → Import from Relay, through the real menu

Rules it enforces (TESTING.md §5, §7): a fresh browser profile every time (Playwright's default — nothing of Ron's);
serve.py started in a job of its own (tools/job.py) — at the end every process in it is stopped by the job's handle and
checked gone, its port free, anything left failing the file (Law 5); GoatCounter answered with an empty reply (tests
never touch the usage statistics); any request to a relay or to Amazon recorded as a violation; a data file carrying a
Cloud Sync Key refused. RW_HEADED=1 shows the browser (slowed down) for watching a test. Screenshots go to
RW_TEST_ARTIFACTS, else %TEMP%\\rw-test-artifacts — in a working copy (tools/copies.py) with "-<copy name>" added. The
browser is Chrome, the one Ron uses; RW_BROWSER=msedge runs Edge. Scrollbars are SHOWN: Playwright hides them in a
hidden browser by default, which hides exactly the bugs a person sees (the status bar covering the right pane's
scrollbar).

The local relay is Cloudflare's own emulator (`wrangler dev --local`) running relay-worker.js on this PC
with an empty store made for the run and deleted after — never the dev or production relay, which the request detector
still catches. It is the ONE relay launcher, tools/local_relay.py (Law 22): "ready" only when its own ready line names
its port and only processes in its job listen there (another run's relay can't answer for it); at the end every process
in its job is stopped and CHECKED gone, its ports free — anything left fails the file (Law 5).

The machine's or the browser's trouble is told from a test failure HERE, where it's known (tools/environment_trouble.py):
our web server or local relay didn't start, the browser didn't start, the page never loaded (the start screen still up
— with no error of the page's own; with one, it's a test failure naming it), the browser disconnected or a tab crashed,
a request to our own server failed for the machine's reasons (net::ERR_NO_BUFFER_SPACE, a refused connection…), and a
script or stylesheet the page loads from a
LIBRARY host (React from unpkg.com, the QR-code maker from cdnjs, the fonts from Google Fonts) that failed to download:
refused, cut, timed out, answered 5xx or with nothing; a start-up whose only errors are "<library> is not defined"
because its script never arrived is that trouble too — one whose library downloaded and then threw is not
(tools/environment_trouble.py). Each raises harness.EnvironmentTrouble or is noted with harness.environment(); the file
then exits 3 and the runner reruns it once, alone. The console check reports such a network error as that trouble,
never as a test failure. A failing test's screenshot is saved and named (on_failure).

Tabs: open_tab() opens a second tab IN FRONT, and Chrome slows the tabs behind it — under load a click on
the tab behind took 122-222 s (0.1 s in front). menu() and reload() bring the app's tab to the front first, as a person
switches to it; a test acting on another tab itself brings that one to the front (page.bring_to_front(); test_reset.py).
"""
import base64
import gzip
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.parse

from playwright.sync_api import Error as PlaywrightError, TimeoutError as PlaywrightTimeout, sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import local_relay   # noqa: E402 — the local relay (LocalRelay); free ports, who listens on a port
import job           # noqa: E402 — tools/job.py: our web server in a job of its own
import copies       # noqa: E402 — tools/copies.py: a working copy keeps its screenshots apart
import environment_trouble   # noqa: E402 — tools/: which network errors are the machine's
import harness       # noqa: E402 — test/ui/harness.py: EnvironmentTrouble, environment(), on_failure()
FIXTURE = os.path.join(ROOT, "test", "fixtures", "small-fixture.json")
DEMO = os.path.join(ROOT, "readerwrangler-demo-library-ORGANIZED.json")
LARGE = os.path.join(ROOT, ".private", "test", "large-sample-private.json.gz")
# RW_TEST_ARTIFACTS, else %TEMP%\rw-test-artifacts — plus "-<copy name>" in a working copy (2026-11-16)
ARTIFACTS = copies.screenshots_folder(ROOT)

# Console messages that are expected today — each with its reason. Anything else fails a test. These three go away
# with "Faster loading: build the app ahead of time" (the in-browser compiler and style builder leave).
KNOWN_NOISE = [
    (r"cdn\.tailwindcss\.com should not be used in production", "the in-browser style builder — leaves with the precompile"),
    (r"You are using the in-browser Babel transformer", "the in-browser compiler — leaves with the precompile"),
    (r"\[BABEL\] Note: The code generator has deoptimised the styling",
     "Babel's note on a file over 500 KB — leaves with the precompile"),
    (r"goatcounter: not counting because of: localhost", "GoatCounter declining localhost"),
    (r"status of 404 \(Not Found\) \[http://127\.0\.0\.1:\d+/(pointer|status|dstate-pointer|device-state)/",
     "a new, empty channel has no saved copy or status yet — the relay answers 404 and the browser itself prints it "
     "(not our code; every new user sees it today — since 7.40.0 also at an empty start with a key, which asks the "
     "cloud library for its Complete Copy: the hold, TODO #044 decided item 6)"),
]
# The status bar, found by its own words (the full-width box around "As an Amazon Associate…") — not by its classes, so
# a layout test reads the same before and after a change to how the bar is placed. Opens a JS function body; callers
# append their own code and the closing brace.
_STATUS_BAR_JS = """() => {
    const say = (e) => !e ? 'nothing' : e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') +
        (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\\s+/).slice(0, 3).join('.') : '');
    const statusBar = () => {
        const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
        let n;
        while ((n = w.nextNode())) if (n.nodeValue.includes('As an Amazon Associate')) break;
        let e = n && n.parentElement;
        while (e && e.getBoundingClientRect().width < innerWidth - 40) e = e.parentElement;
        return e;
    };
"""
FORBIDDEN_HOSTS = re.compile(r"workers\.dev|amazon\.|media-amazon|ssl-images-amazon")
APP_TIMEOUT_MS = 180_000     # generous: the app opens in ~0.5 s since 7.27.0 (it took ~50 s while it compiled in the browser)
# The check that runs after every Import or Restore that loaded books, once the screen has settled (readerwrangler.js,
# integrityCheckPending) — its own debug line, so it needs extra detail on (the driver's default; log=None turns it off).
# Its last step: a repair it makes is logged right after it. Wait for it with wait_console(AFTER_CHECK, since=…).
AFTER_CHECK = r"^debug · INTEG · After-Import check sees "
# THE one limit for a step's wait — every screen test's (Law 22). Generous: a step answers in well under a second, 2–5×
# slower on a loaded PC, so only a real failure reaches it — and far under the runner's 10-minute limit for a whole file
# (TESTING.md §4), so a wait that runs out is reported as the test failure it is, naming the step. The app OPENING has
# its own, APP_TIMEOUT_MS. The waits that use it: the section "the waits" in App, below.
LIMIT_MS = 60_000
LIMIT_S = LIMIT_MS // 1000
BROWSER = os.environ.get("RW_BROWSER", "chrome")
# A change a person makes to the organization: open or close the first folder that has an arrow (its "collapsed" is saved
# — a change the Complete Copy's send picks up). True when there was one. (7.38.0: ▶ may carry the text-style marker.)
TOGGLE_FOLDER_JS = r"""() => {
    const a = [...document.querySelectorAll('span.cursor-pointer.w-4')]
        .find(s => /^[▼▶]︎?$/.test(s.textContent.trim()));
    if (a) a.click(); return !!a; }"""
# The person leaves the tab: what's waiting to be sent to the cloud library is sent at once (readerwrangler.js onLeave)
LEAVE_JS = "() => window.dispatchEvent(new Event('blur'))"
# Every write the page makes to the cloud library from now on, by name, in window._sends (each still made): a batch of books
# (writeRun), the Fetched Copy combined (commitGeneration), the Complete Copy (putDeviceState). Run it again to start over.
SENDS_JS = """() => {
    window._sends = [];
    if (window._sendsWrapped) return;
    window._sendsWrapped = true;
    for (const name of ['writeRun', 'putDeviceState', 'commitGeneration']) {
        const real = window.RWRelay[name];
        window.RWRelay[name] = function () { window._sends.push(name); return real.apply(this, arguments); };
    }
}"""

# The local relay's test channel: made up, existing only in the run's throwaway store. Credentials are planted at run
# time, never in a data file (test data never carries a key).
TEST_CHANNEL = "44444444-5555-4666-8777-888888888888"
TEST_PASSPHRASE = "screen-test-passphrase"

# The contrast of an element's words against the first background behind them (WCAG's formula) — locator.evaluate(CONTRAST).
# WCAG AA asks 4.5 to 1 for ordinary text. (2026-12-09: one copy here, for test_newcomer_breakages.py and test_demo_marker.py.)
CONTRAST = """(el) => {
    const lum = (c) => { const [r, g, b] = c.match(/[\\d.]+/g).slice(0, 3).map(Number).map(v => { v /= 255;
        return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
    let bgEl = el, bg = getComputedStyle(el).backgroundColor;
    while (/rgba\\(0, 0, 0, 0\\)|transparent/.test(bg) && bgEl.parentElement) { bgEl = bgEl.parentElement; bg = getComputedStyle(bgEl).backgroundColor; }
    const a = lum(getComputedStyle(el).color), b = lum(bg);
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
}"""
WCAG_AA = 4.5


def answer_route(route, abort=False, **kw):
    """Answer a stand-in route (fulfill with **kw, or abort) — and leave alone a request whose page is already gone
    (2027-01-01: a test closed a page while its codeset.js request still waited for the stand-in; answering it then made
    Playwright say "Route is already handled!" in the NEXT test — EMERG-014, EMERG-017). Any other error still raises."""
    try:
        route.abort() if abort else route.fulfill(**kw)
    except PlaywrightError as e:
        if "already handled" in str(e) or "has been closed" in str(e) or "Target closed" in str(e):
            return
        raise


class App:
    def __init__(self, headed=None, relay=False, zoom=1.0, size=(1400, 900), log=True, before_load=None, touch=False,
                 code_set="prod"):
        # code_set (2026-12-31, TODO "The code set decides the cloud server, the bookmarklets and the look"): serve.py
        # answers codeset.js from the folder's git remotes — dev in the main folder, prod in a copy without the dev remote
        # — so a test would behave by WHERE it runs. The local copy's code set is the test's choice instead: every load's
        # codeset.js is answered with it ("prod" by default — a private user's copy, as every test ran before; "dev" a
        # contributor's). It is read at each request, so a test may change app.code_set and reload. None: serve.py's answer.
        self.code_set = code_set
        # touch=True: a phone's browser (a fingertip, no mouse). Since 7.33.0 the compact view is picked for a small
        # TOUCH screen — a narrow window with a mouse gets the full view — so a phone test asks for touch.
        self.touch = touch
        self.headed = os.environ.get("RW_HEADED") == "1" if headed is None else headed
        self.want_relay = relay
        self.relay = None
        self.before_load = before_load      # fn(context), before the first page loads (test_environment.py)
        self._closing = False               # our own close of the browser isn't the browser's trouble
        self._own_errors = {}               # page -> the errors that page reported of its own (pageerror, console)
        self._library_requests = []         # (page, request): every script / stylesheet asked of a library host
        self._off_failure = None
        # Browser zoom Z on a window of W x H screen pixels = a page of W/Z x H/Z CSS pixels, each drawn Z screen pixels
        # wide. (An emulation: the browser's own scrollbars scale with it, which real zoom doesn't do.)
        self.zoom, self.size = zoom, size
        self.console, self.crashes, self.violations = [], [], []
        # LOGGING.md §5 step 6 (switches since 5.1): every session runs with BOTH logging switches on — the banner and the
        # extra detail — set before the page's scripts, ONCE per browser profile (a test that turns one off keeps it off
        # across reloads), and its end fails the file on any error or critical message the test didn't declare with
        # expect(). log=None: the page's own defaults, both off (the switches' own tests).
        self.log_switches = bool(log)
        self.expected_codes = set()

    def expect(self, *codes):
        """Declare error / critical messages this test causes ON PURPOSE (e.g. 'BOOT-01') — the end-of-session log check
        lets exactly these through."""
        self.expected_codes.update(codes)

    # --- start / stop -------------------------------------------------------------------------------------------
    def __enter__(self):
        # Screen tests run in parallel (tools/run_tests.py --jobs, 2026-11-16): the free port is chosen here and taken by
        # serve.py a moment later, so another file's server can take it in between. Then ours can't start — and a plain
        # "does the port answer?" would be answered by the OTHER server (this file's pages from a server that stops when
        # that file ends). So the port must be served by OUR serve.py; if it isn't, try another port.
        # serve.py — and the real Python the venv's python.exe starts as its child — runs in a job of its own
        # (tools/job.py): what listens on the port is ours only if it is in that job.
        for _ in range(3):
            self.port = local_relay.free_port()
            self.server_job = job.new()
            self.server, _ = self.server_job.launch([sys.executable, "serve.py", str(self.port)], cwd=ROOT,
                                                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                                    stderr=subprocess.DEVNULL)
            if self._server_is_ours():
                break
            left = self.server_job.end()       # the port is another run's: only our own processes are stopped
            self.server_job.close()
            if left:
                print(f"  ! our web server's failed start left processes {left} running", flush=True)
        else:
            raise harness.EnvironmentTrouble("our web server (serve.py) didn't start — 3 ports tried")
        try:
            return self._start_browser()
        except BaseException:
            self.__exit__()
            raise

    def _start_browser(self):
        if self.want_relay:
            # The worker answers only listed pages: --var lists this test's page for this run, wrangler.toml untouched.
            # Kept before start(), so __exit__ stops whatever it started even if starting fails.
            self.relay = local_relay.LocalRelay(extra_args=["--var", f"ALLOWED_ORIGINS:http://localhost:{self.port}"])
            try:
                self.relay.start()
            except local_relay.RelayError as e:
                raise harness.EnvironmentTrouble(f"our local relay didn't start: {str(e).splitlines()[0]}") from e
        self.pw = sync_playwright().start()
        try:
            self.browser = self.pw.chromium.launch(channel=BROWSER, headless=not self.headed,
                                                   slow_mo=250 if self.headed else 0,
                                                   ignore_default_args=["--hide-scrollbars"])
        except PlaywrightError as e:
            raise harness.EnvironmentTrouble(f"the browser didn't start: {str(e).splitlines()[0]}") from e
        self.browser.on("disconnected", self._disconnected)
        # EVERY browser profile of this session answers the local copy's code set (code_set) — the session's own, a second
        # computer's, and the ones a test makes itself with app.browser.new_context(): otherwise those would get serve.py's
        # answer, the folder's (dev in the main folder, prod in a copy), and a test would pass in one and fail in the other.
        real_new_context = self.browser.new_context

        def new_context(*args, **kwargs):
            ctx = real_new_context(*args, **kwargs)
            ctx.route(self._is_local_codeset, self._answer_code_set)
            return ctx
        self.browser.new_context = new_context
        self.ctx = self._new_context()
        self.ctx.on("requestfailed", self._request_failed)
        self.ctx.on("request", self._note_library_request)
        self.ctx.on("response", self._library_response)
        if self.before_load:
            self.before_load(self.ctx)
        self.page = self.ctx.new_page()
        self._watch_page(self.page)
        self.page.on("console", self._record_console)
        self.page.on("pageerror", lambda e: self.crashes.append(str(e)))
        self.page.on("request", self._watch_request)
        self._off_failure = harness.on_failure(self._failure_shot)
        self._open(self.page, f"http://localhost:{self.port}/readerwrangler.html")
        return self

    def _new_context(self, channel=TEST_CHANNEL, passphrase=TEST_PASSPHRASE):
        """A browser profile of this session's, under its rules: the counter answered, Amazon and real relays refused, the
        logging switches on, and — with the local relay — the app pointed at it and given the key (channel, passphrase) in a
        fresh profile. The session's own (self.ctx), or another computer's (second_computer)."""
        w, h = self.size
        ctx = self.browser.new_context(viewport={"width": round(w / self.zoom), "height": round(h / self.zoom)},
                                       device_scale_factor=self.zoom, is_mobile=self.touch, has_touch=self.touch)
        ctx.route(lambda u: "goatcounter" in u or "gc.zgo.at" in u,
                  lambda r: answer_route(r, status=204, body=""))
        # Ron's rule — screen tests never touch Amazon or a real relay — is ENFORCED here, not just recorded
        # (2026-11-10: a real library's cover addresses were fetched from Amazon's image server during load timing).
        # A cover gets a small stand-in image (so the cover cache fills as it does for a person); anything else to those
        # hosts is refused. The request is still recorded (violations), so a test that asserts "no requests" still sees it.
        ctx.route(lambda u: bool(FORBIDDEN_HOSTS.search(u.split("/")[2] if "://" in u else "")), self._block)
        # (the local copy's code set is answered in every profile — browser.new_context, _start_browser)
        if self.log_switches:
            ctx.add_init_script("""try { if (!localStorage.getItem('rw-test-log-switches-set')) {
                localStorage.setItem('readerwrangler-log-banner', 'on'); localStorage.setItem('readerwrangler-log-detail', 'on');
                localStorage.setItem('rw-test-log-switches-set', '1'); } } catch (e) {}""")
        if self.relay:
            # Before the app's own scripts on every load: point it at the local relay, and give a fresh profile the test
            # channel (only when none is set, so a reload keeps whatever the app has done since). channel=None: no key — a
            # browser that lost it (second_computer).
            creds = json.dumps({"channelId": channel, "passphrase": passphrase})
            give = "" if channel is None else (f"""try {{ if (!localStorage.getItem('readerwrangler-relay'))
                           localStorage.setItem('readerwrangler-relay', {json.dumps(creds)}); }} catch (e) {{}}""")
            ctx.add_init_script(f"window._RW_RELAY_WORKER_URL = {json.dumps(self.relay.url)};" + give)
        return ctx

    def second_computer(self, channel=TEST_CHANNEL, passphrase=TEST_PASSPHRASE):
        """Another computer (a browser profile with nothing saved in it) given a Cloud Sync Key — this session's by default,
        another one's with `channel`, none with channel=None — with the app open on it. Returns (context, page, its console lines); the caller
        closes the context. Its own messages are recorded apart (the session's end-of-file log check reads the first
        page's)."""
        if not self.relay:
            raise RuntimeError("second_computer needs App(relay=True)")
        ctx = self._new_context(channel, passphrase)
        ctx.on("requestfailed", self._request_failed)
        page = ctx.new_page()
        self._watch_page(page)
        log = []
        page.on("console", lambda m: log.append((m.type, m.text)))
        page.on("pageerror", lambda e: log.append(("crash", str(e))))
        self._open(page, f"http://localhost:{self.port}/readerwrangler.html")
        return ctx, page, log

    # --- the machine's or the browser's trouble, told from the app's (2026-11-17, TODO tooling item 9) ---------------
    def _open(self, page, url=None, reload=False):
        """Load the app in `page` (or reload it) and wait until it's up. A page that never loads — its start screen still
        up after APP_TIMEOUT_MS — is the machine's trouble when the page reported no error of its own (EnvironmentTrouble);
        with one, it's a test failure naming it (AssertionError). A screenshot of the screen either way. A load our own
        server didn't answer (a refused connection…) is the machine's trouble too. Only errors from THIS load count (a
        reload late in a session isn't judged by what the page reported earlier)."""
        before = len(self._own_errors.get(page, []))
        try:
            if reload:
                page.reload(timeout=APP_TIMEOUT_MS)
            else:
                page.goto(url, timeout=APP_TIMEOUT_MS)
            page.wait_for_selector("#splash", state="detached", timeout=APP_TIMEOUT_MS)
        except PlaywrightTimeout:
            shot = self._shot_quietly(page, "start")
            if shot:
                print(f"      screenshot: {shot}", flush=True)
            own = self._own_errors.get(page, [])[before:]
            lost = self._libraries_lost(page)
            names = environment_trouble.library_not_defined(own, list(lost))
            if names:       # its only errors: a library's name missing, because its script never arrived (2026-11-17)
                raise harness.EnvironmentTrouble(
                    f"a library the page needs didn't download — {'; '.join(lost.values())} — so "
                    f"{' and '.join(names)} {'was' if len(names) == 1 else 'were'} not defined and the app never "
                    "opened") from None
            if own:
                raise AssertionError(f"the app didn't open within {APP_TIMEOUT_MS // 1000} s — and the page reported "
                                     "errors of its own:\n" + "\n".join(x[:200] for x in own[:6])
                                     + "\n" + self._libraries_said(page)) from None
            raise harness.EnvironmentTrouble(f"the page never loaded — the app's start screen was still up after "
                                             f"{APP_TIMEOUT_MS // 1000} s, and the page reported no error of its own") \
                from None
        except PlaywrightError as e:
            m = re.search(r"net::(ERR_[A-Z_]+)", str(e))
            name = m and environment_trouble.net_error(m.group(0), page.url if reload else url, self._app_hosts())
            if name:
                raise harness.EnvironmentTrouble(f"the page couldn't load from our own web server: {name}") from None
            raise

    def _app_hosts(self):
        return [f"localhost:{self.port}", f"127.0.0.1:{self.port}"]

    def _relay_hosts(self):
        return [environment_trouble.host_of(self.relay.url)] if self.relay and getattr(self.relay, "url", None) else []

    def _watch_page(self, page):
        """Note what a page reports of its own (its errors — what makes a start-up timeout the app's, not the machine's),
        and a tab that crashes (the browser's trouble)."""
        own = self._own_errors.setdefault(page, [])
        page.on("pageerror", lambda e: own.append(f"crash: {e}"))
        page.on("console", lambda m: own.append(f"error: {m.text}") if m.type == "error" and not self._is_noise(m)
                else None)
        page.on("crash", lambda *_: harness.environment("a tab of the browser crashed"))

    def _is_noise(self, m):
        """A console message that is no error of the page's own: known noise, a request to our own server that failed
        for the machine's reasons, or a library the page loads that failed to download (the network's or its host's)."""
        url = (m.location or {}).get("url", "") if m.text.startswith("Failed to load resource") else ""
        return any(re.search(p, m.text) for p, _ in KNOWN_NOISE) or bool(self._machine_net_error(m.text, url)) \
            or bool(environment_trouble.library_failure_in_console(m.text, url))

    # --- a library the page loads, lost on the way (2026-11-17; tools/environment_trouble.py) ------------------------
    def _note_library_request(self, req):
        if req.resource_type in ("script", "stylesheet") and environment_trouble.is_library(req.url):
            try:
                page = req.frame.page
            except Exception:   # noqa: BLE001 — a request with no page of its own
                page = None
            self._library_requests.append((page, req))

    def _library_response(self, resp):
        """A library host answering 5xx for a script or stylesheet: the host's trouble, noted as it happens."""
        req = resp.request
        why = environment_trouble.library_download_failed(req.url, req.resource_type, status=resp.status)
        if why:
            harness.environment(f"a library the page loads didn't download: {why}")

    def _libraries_lost(self, page):
        """{address: why} — the library scripts and stylesheets `page` asked for that didn't download: failed, answered
        5xx, or answered with nothing (the body is read only here, after the fact)."""
        lost = {}
        for p, req in self._library_requests:
            if p is not None and p is not page:
                continue
            try:
                failure, resp = req.failure, req.response()
                status = resp.status if resp else None
                size = len(resp.body()) if resp and 200 <= status <= 299 else None
            except Exception:   # noqa: BLE001 — what the browser can't say counts as nothing lost
                continue
            why = environment_trouble.library_download_failed(req.url, req.resource_type, failure, status, size)
            if why:
                lost[req.url] = why
        return lost

    def _libraries_said(self, page):
        """What happened to each library download of `page`, in words — under a start-up failure, for the next reader."""
        out = []
        for p, req in self._library_requests:
            if p is not None and p is not page:
                continue
            try:
                resp = req.response() if not req.failure else None
                said = req.failure or (f"{resp.status}, {len(resp.body())} bytes" if resp else "no answer")
            except Exception as e:      # noqa: BLE001
                said = f"(couldn't be read: {type(e).__name__})"
            out.append(f"  library {req.url.split('?')[0]}: {said}")
        return "the libraries it asked for:\n" + "\n".join(out) if out else "it asked for no library"

    def _machine_net_error(self, text, url):
        """The network error's name if `text` (the browser's words) says a request to our own server failed for the
        machine's reasons — else None."""
        m = re.search(r"net::ERR_[A-Z_]+", text)
        return m and environment_trouble.net_error(m.group(0), url, self._app_hosts(), self._relay_hosts())

    @staticmethod
    def _console_url(line):
        """The address _record_console adds to a "Failed to load resource" line ("… [http://…]") — '' if none."""
        m = re.search(r" \[(\S+)\]$", line)
        return m.group(1) if m else ""

    def _request_failed(self, req):
        name = environment_trouble.net_error(req.failure or "", req.url, self._app_hosts(), self._relay_hosts())
        if name:
            harness.environment(f"a request to our own server failed: {name} ({req.url.split('?')[0]})")
        why = environment_trouble.library_download_failed(req.url, req.resource_type, failure=req.failure)
        if why:
            harness.environment(f"a library the page loads didn't download: {why}")

    def _disconnected(self, *_):
        if not self._closing:
            harness.environment("the browser closed or crashed (it disconnected)")

    def _shot_quietly(self, page, name):
        """A screenshot of `page` in the artifacts folder, named after this test file — its path, or None if the browser
        can't give one (a screenshot is a help, never a second failure)."""
        stem = os.path.splitext(os.path.basename(sys.argv[0] or "screen-test"))[0]
        try:
            os.makedirs(ARTIFACTS, exist_ok=True)
            p = os.path.join(ARTIFACTS, re.sub(r"[^\w.-]+", "_", f"{stem}-{name}") + ".png")
            page.screenshot(path=p, timeout=10_000)
            return p
        except Exception:   # noqa: BLE001
            return None

    def _failure_shot(self, label):
        """harness.on_failure: what the page showed when a test failed."""
        return self._shot_quietly(self.page, label) if getattr(self, "page", None) else None

    def logged_failures(self):
        """Every error / critical message in this session's console (the logging module's "level · CODE · text" lines)
        that the test didn't declare with expect() — lines a test planted on purpose (marked TEST) excepted."""
        out = []
        for _, x in self.console:
            m = re.match(r"^(error|critical) · ([A-Z]+(?:-\d+)?)(-!TEST!)? · ", x)
            if m and not m.group(3) and m.group(2) not in self.expected_codes:
                out.append(x[:220])
        return out

    def __exit__(self, *exc):
        if not exc or exc[0] is None:
            found = self.logged_failures()
            if found:
                from harness import fail_after   # (test/ui is on the path — every screen test imports harness first)
                fail_after("the session's log", "error / critical messages the tests didn't expect:\n" + "\n".join(found))
        if self._off_failure:
            self._off_failure()
        self._closing = True
        try:
            if getattr(self, "browser", None):
                self.browser.close()
            if getattr(self, "pw", None):
                self.pw.stop()
        finally:
            try:
                left = self.relay.stop() if self.relay else []
                if left:     # a process it started still running, or its port still in use: never quietly (Law 5)
                    from harness import fail_after
                    fail_after("the local relay", "not everything it started was stopped:\n" + "\n".join(left))
            finally:
                self._stop_server()

    def _server_is_ours(self, wait_s=10):
        """True once our serve.py answers on self.port — False if it stopped (the port was taken) or never answered. On
        Windows the listener is checked by process id: one in its job (the venv's python.exe starts the real Python as a
        child)."""
        deadline = time.time() + wait_s
        while time.time() < deadline:
            if self.server.poll() is not None:
                return False
            try:
                socket.create_connection(("127.0.0.1", self.port), 0.2).close()
            except OSError:
                time.sleep(0.1)
                continue
            if os.name != "nt":
                return True
            if local_relay.port_owners(self.port) & set(self.server_job.running()):
                return True
            time.sleep(0.1)          # someone else answers there: ours either takes it or stops
        return False

    def _stop_server(self):
        """Stop our web server — every process in its job, by the job's handle — then check they're gone and its port
        is free. What's left is never quiet: it fails the file (Law 5). A second call does nothing."""
        if getattr(self, "server_job", None) is None:
            return
        left = local_relay.stop_and_check(self.server_job, [self.port], "our web server (serve.py)")
        self.server_job.close()
        self.server_job = None
        if left:
            from harness import fail_after
            fail_after("our web server (serve.py)", "not everything it started was stopped:\n" + "\n".join(left))

    def _record_console(self, m):
        # A "Failed to load resource" line names no address in its text — add the one the browser reports, so a
        # failure says which request it was.
        url = (m.location or {}).get("url", "") if m.text.startswith("Failed to load resource") else ""
        self.console.append((m.type, m.text + (f" [{url.split('?')[0]}]" if url else "")))

    STAND_IN_COVER = base64.b64decode(   # a 1x1 grey PNG
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mN89+7dfwAJ0wPaTqk7wQAAAABJRU5ErkJggg==")

    @staticmethod
    def _block(route):
        url = route.request.url.split("?")[0].lower()
        if route.request.resource_type == "image" or url.endswith((".jpg", ".jpeg", ".png", ".gif", ".webp")):
            answer_route(route, status=200, content_type="image/png", body=App.STAND_IN_COVER,
                         headers={"Access-Control-Allow-Origin": "*"})
        else:
            answer_route(route, abort=True)

    def _is_local_codeset(self, url):
        """A request for a local server's codeset.js (this session's serve.py or another local one), while the test chooses
        the code set (code_set not None). readerwrangler.com's and the dev site's stand-ins are answered by their files."""
        if self.code_set is None:
            return False
        u = urllib.parse.urlsplit(url)
        return u.hostname in ("localhost", "127.0.0.1") and u.path == "/codeset.js"

    def _answer_code_set(self, route):
        answer_route(route, status=200, content_type="text/javascript", headers={"Cache-Control": "no-store"},
                      body=f"window._RW_CODESET = {json.dumps(self.code_set)};\n")

    def _watch_request(self, req):
        host = req.url.split("/")[2] if "://" in req.url else ""
        if FORBIDDEN_HOSTS.search(host):
            self.violations.append(req.url.split("?")[0])

    # --- actions ------------------------------------------------------------------------------------------------
    def menu(self, top, item, page=None):
        """Click a menu-bar menu, then one of its items (by the start of its words). The app's tab is brought to the front
        first, as a person switches to it: with a second tab open (open_tab), Chrome slows the tabs behind — under load
        the Tools click on the tab behind took 122-222 s, 0.1 s in front (2026-11-17, test_reset.py). page: another
        tab or computer's (second_computer) — the session's by default."""
        page = page or self.page
        page.bring_to_front()
        page.get_by_role("button", name=re.compile(r"^\s*" + re.escape(top))).first.click()
        return page.get_by_role("button", name=re.compile(re.escape(item))).first

    def restore(self, path, expect="Backup Restored", via=None):
        """File → Restore Backup… with this file, through the real menu and file box. Refuses a file carrying a key.
        Onto a library that has books, answers the "restore?" box with Restore, as a person would. Waits for the box
        titled `expect` (a refused file: "Restore Error"); returns its text and closes it. via: another button that
        starts a Restore Backup (the strip shown while saving is held — test_unreadable_org.py), clicked instead."""
        raw = gzip.open(path).read() if path.endswith(".gz") else open(path, "rb").read()
        relay = json.loads(raw).get("relay") or {}
        if relay.get("channelId") or relay.get("passphrase"):
            raise RuntimeError(f"{os.path.basename(path)} carries a Cloud Sync Key — test data never may")
        item = via if via is not None else self.menu("File", "Restore Backup")
        with self.page.expect_file_chooser() as fc:
            item.click()
        name = os.path.basename(path)[:-3] if path.endswith(".gz") else os.path.basename(path)
        fc.value.set_files(files=[{"name": name, "mimeType": "application/json", "buffer": raw}])
        dialog = self.page.get_by_text(expect, exact=True)
        confirm = self.page.get_by_role("button", name="Restore", exact=True)
        deadline = time.time() + 120
        while not dialog.first.is_visible():
            if time.time() > deadline:
                raise AssertionError(f"no {expect!r} box within 120 s")
            if confirm.count() and confirm.first.is_visible():
                confirm.first.click()
            self.page.wait_for_timeout(100)
        box = dialog.first.locator("xpath=ancestor::*[.//button][1]")
        text = box.inner_text()
        box.get_by_role("button", name="OK").click()
        return text

    def reload(self):
        """Reload the page the way a person would (F5 — in the tab in front: brought there first, as menu() does) and wait
        until the app is up again (a page that never loads: _open)."""
        self.page.bring_to_front()
        self._open(self.page, reload=True)

    def empty_book_store(self):
        """Empty the browser's book store (storage.js: ReaderWranglerDB → books) and leave the folders alone — the two live
        in separate stores and can get out of step (TODO "Import files new books once…", part 2: the Sep 3 case). Takes
        effect at the next reload()."""
        self.page.evaluate("""() => new Promise((resolve, reject) => {
            const r = indexedDB.open('ReaderWranglerDB');
            r.onerror = () => reject(r.error);
            r.onsuccess = () => {
                const db = r.result, tx = db.transaction(['books'], 'readwrite');
                tx.objectStore('books').clear();
                tx.oncomplete = () => { db.close(); resolve(); };
                tx.onerror = () => reject(tx.error);
            };
        })""")

    # --- the waits: ONE set for every screen test (2026-11-18, sprint 9 — TESTING.md §3, §4; Law 22) ----------------------
    # A test waits for a condition, never a moment, each under LIMIT_MS (the app opening: APP_TIMEOUT_MS). Until sprint 9
    # they lived in the files that first needed them: until / toast in test_delete_key.py and test_rename_key.py (each with
    # its own LIMIT_MS), caught_up / settled / heard / held / amber_look in test_cells.py. A wait that proves something
    # does NOT happen is the exception — a fixed window, said in its line: "# timed on purpose: …".
    # The tool tests' wait (no browser — a lock, a held file, a git busy for a moment) is harness.wait_until, its time
    # harness.TOOL_SETTLE_S: in harness.py, which the tool tests import without Playwright (2026-12-10).
    def wait_console(self, pattern, timeout_s=LIMIT_S, since=0):
        """Wait until a console line matching `pattern` has appeared (a condition, never a fixed sleep — §7). since: only
        lines from that many on (len(app.console) taken before the action — so an earlier line can't answer). Lines the
        page logged in the same moment as it (a repair right after the check that found it) are in app.console too when
        it returns: one round trip to the page first — the browser's messages arrive in order (2026-11-18)."""
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            hit = next((x for _, x in self.console[since:] if re.search(pattern, x)), None)
            if hit:
                self.page.evaluate("0")
                return hit
            self.page.wait_for_timeout(100)
        raise AssertionError(f"no console line matching {pattern!r} within {timeout_s} s")

    def wait_loaded(self, page=None, timeout_ms=APP_TIMEOUT_MS):
        """Wait until the app's start-up LOAD has finished (2026-11-18 — a condition, never a fixed sleep: TESTING.md §3).
        reload() and the first load return once the start screen is gone — the app is drawn, but the library loads after
        it. Finished = its folders are set (every finished load has at least the Inbox; readerwrangler.js loadData sets
        them last, in the same step that ends "loading" — window.folders mirrors them), or the critical box is up (a load
        that failed — BOOT-01 — or a critical message on its way). By then whatever the load did before — its warnings,
        its save of the books — has happened."""
        (page or self.page).wait_for_function(
            "() => (window.folders || []).length > 0 || !!document.getElementById('rw-log-critical')", timeout=timeout_ms)

    def console_matching(self, pattern, since=0):
        return [x for _, x in self.console[since:] if re.search(pattern, x)]

    def heard(self, pattern, since=0):
        """wait_console that never raises: True once a line matching `pattern` (from line `since` on) has come, False when
        none came within LIMIT_S — so the checks after it still run and say what went wrong, in their own words (as they
        did when the wait was a fixed moment; test_cells.py's words() and undo)."""
        try:
            self.wait_console(pattern, LIMIT_S, since=since)
            return True
        except AssertionError:
            return False

    def until(self, cond, limit_ms=LIMIT_MS):
        """Wait until cond() is true, or limit_ms has passed — a condition, never a moment. Raises nothing: the check after
        it says what's wrong, in its own words. (Python's Playwright has no expect.poll; this is it, on the page's own
        clock.) For a condition the page answers in one expression, page.wait_for_function is the same, and raises."""
        deadline = time.monotonic() + limit_ms / 1000
        while not cond() and time.monotonic() < deadline:
            self.page.wait_for_timeout(50)   # a poll's step, not a wait for a moment

    # The page has run every task queued before now: a timer task, a message task (React's scheduler runs a render's
    # effects in message tasks — the left pane's scroll to the open folder, the saves, window.folders), a timer task. NOT
    # requestIdleCallback, on purpose: after an Escape, Chrome gave the page no idle time for 3–5 s with nothing to do
    # (measured 2026-11-18; after a click, ~0.3 s) — a wait for "idle" would wait that long for nothing.
    CAUGHT_UP_JS = """() => new Promise(r => setTimeout(() => { const c = new MessageChannel();
        c.port1.onmessage = () => setTimeout(r, 0); c.port2.postMessage(null); }, 0))"""

    def caught_up(self, page=None):
        """Wait until the page has done what the last step started: every task it queued has run — React's effects after
        its render, and any message they say. A condition the page answers (CAUGHT_UP_JS), not a moment."""
        (page or self.page).evaluate(self.CAUGHT_UP_JS)

    def settled(self, read_js, page=None):
        """read_js's reading (a JS function's source, returning anything JSON can hold) once the page has settled: two
        readings with the page caught up between them are the same. Still changing at LIMIT_MS: a failure."""
        got = (page or self.page).evaluate(f"""async (limit) => {{
            const read = {read_js};
            const caughtUp = {self.CAUGHT_UP_JS};
            const end = performance.now() + limit;
            let last = JSON.stringify(read());
            for (;;) {{
                await caughtUp();
                const now = JSON.stringify(read());
                if (now === last) return {{ ok: true, value: JSON.parse(now) }};
                if (performance.now() > end) return {{ ok: false, value: JSON.parse(now) }};
                last = now;
            }}
        }}""", LIMIT_MS)
        if not got["ok"]:
            raise AssertionError(f"the page's reading never settled within {LIMIT_S} s (it was still changing)")
        return got["value"]

    def toast(self, *words):
        """The toast's words — waiting (LIMIT_MS) for a toast holding every one of `words` (an earlier toast may still be
        up); if none comes, whatever toast is up ("" for none): no such toast is an answer too, said by the check after."""
        t = self.page.locator(".clipboard-toast")
        for w in words:
            t = t.filter(has_text=w)
        try:
            t.first.wait_for(state="visible", timeout=LIMIT_MS)
            return t.first.inner_text()
        except PlaywrightTimeout:
            up = self.page.locator(".clipboard-toast")
            return up.first.inner_text() if up.count() else ""

    # The toast holding `words` ('' = the toast on screen): its look once it has reached amber — or once it's leaving (its
    # .animating flight to the status bar) or gone, never amber: then the check after says so with what it was.
    AMBER_JS = """words => {
        const el = [...document.querySelectorAll('.clipboard-toast')].find(t => t.innerText.includes(words));
        const probe = document.createElement('div');
        probe.style.backgroundColor = 'var(--toast-warning-bg)';
        document.body.appendChild(probe);
        const amber = getComputedStyle(probe).backgroundColor;
        probe.remove();
        if (!el) return { cls: '(no toast)', bg: '(no toast)', amber };
        const look = { cls: el.className, bg: getComputedStyle(el).backgroundColor, amber };
        return look.bg === amber || el.classList.contains('animating') ? look : null;
    }"""

    def amber_look(self, words=""):
        """The look of a toast that should be a warning — {cls, bg, amber} — once it has reached amber: a toast fades to its
        colors (.clipboard-toast's 1 s transition) — read too soon, it's still part-way (2026-11-17, a loaded PC:
        rgba(254, 243, 199, 0.557)). Waited for each frame (AMBER_JS)."""
        return self.page.wait_for_function(self.AMBER_JS, arg=words, timeout=LIMIT_MS).json_value()

    # Timed on purpose — a DURATION is what's tested ("a warning stays ~4 s where it appeared, others 1.5 s"): `ms` after
    # the app was told to show the toast whose words are `text` (its log entry's time — the toast's own hold timers start
    # in that same moment), is a toast holding `words` ('' = any) still where it appeared (not .animating)? Waited IN the
    # page, on the page's clock: the app's hold timers and this one share one queue, so under any load this one (due
    # first) runs before a later-due hold ends — no lag between our clock and the browser's can move the answer.
    HELD_JS = """async ([text, words, ms]) => {
        const e = window.rwLog.entries().reverse().find(x => x.text && text.includes(x.text));
        if (!e) return 'no log entry for the toast';
        await new Promise(r => setTimeout(r, Math.max(0, e.time + ms - Date.now())));   // timed on purpose (above)
        return [...document.querySelectorAll('.clipboard-toast:not(.animating)')].some(t => t.innerText.includes(words));
    }"""

    def held(self, text, words, ms):
        """True if, `ms` after the toast saying `text` was shown, a toast holding `words` is still where it appeared
        (HELD_JS — timed on purpose: a duration is what's tested)."""
        still = self.page.evaluate(self.HELD_JS, [text, words, ms])
        if not isinstance(still, bool):
            raise AssertionError(f"can't time the toast {text!r}: {still}")
        return still
    # --- (end of the waits) --------------------------------------------------------------------------------------------

    # --- Cloud Sync, against the local relay (App(relay=True)) --------------------------------------------------------
    def upload_fetch(self, items):
        """Send books to the cloud library exactly as the library fetcher does: one "books" run through the page's own
        relay-client (amazon-library-fetcher.js's writeRun call), with the fetcher's payload shape."""
        if not self.relay:
            raise RuntimeError("upload_fetch needs App(relay=True)")
        return self.page.evaluate("""async (items) => {
            const payload = { schemaVersion: '2.3', books: { fetchDate: new Date().toISOString(),
                              fetcherVersion: 'screen-test', totalBooks: items.length, items } };
            const res = await window.RWRelay.writeRun(JSON.stringify(payload), 'books', () => {});
            return { runId: res.runId, parts: res.seqCount };
        }""", items)

    def import_from_relay(self, choose=None):
        """File → Import from Relay through the real menu; returns the finished dialog's text and closes it — with its
        main button (OK; "Look around first" after a first import, 7.33.2), or the button named `choose`."""
        self.menu("File", "Import from Relay").click()
        # The progress box (readerwrangler.js progressBox) gains its main button only when the import has finished.
        ok = self.page.locator(".rw-imperative-overlay [data-progress-ok]")
        ok.wait_for(timeout=120_000)
        text = ok.locator("xpath=ancestor::div[contains(@class, 'rw-imperative-overlay')]").inner_text()
        (self.page.locator(".rw-imperative-overlay").get_by_role("button", name=choose) if choose else ok).click()
        return text

    # --- reaching things the way a person would (PRINCIPLES Law 8, from the utilities project's Law 21) -------------
    class Unreachable(Exception):
        """A target a person couldn't reach: covered by something else, or with no size."""

    def hover(self, target):
        """Move the REAL pointer to the middle of `target` (a locator) and report what is actually under it:
        {'under': description, 'title': its tooltip, 'width', 'height'}. Refuses (App.Unreachable) a target with no
        size, or one covered by something else — naming what covers it. Reading an attribute proves a thing exists,
        not that anyone can get to it."""
        target.scroll_into_view_if_needed(timeout=LIMIT_MS)
        box = target.bounding_box()
        if not box or box["width"] < 1 or box["height"] < 1:
            raise App.Unreachable(f"the target has no size ({box}) — nobody can point at it")
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        target.page.mouse.move(x, y)   # the target's own tab (a second tab: the emergency screen, the reset page)
        info = target.evaluate("""(el, pt) => {
            const top = document.elementFromPoint(pt.x, pt.y);
            const say = (e) => !e ? 'nothing' : e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') +
                (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\\s+/).slice(0, 2).join('.') : '') +
                (e.textContent ? ' "' + e.textContent.trim().slice(0, 40) + '"' : '');
            // Reached: the pointer lands on the target, inside it, or on the element that CONTAINS it — a click-through
            // label (pointer-events:none) passes the click to its row, which is the real target. A cover laid over
            // the page never contains the target, so it's still caught (DRV-002).
            return { reached: !!top && (top === el || el.contains(top) || top.contains(el)), under: say(top), self: say(el),
                     title: el.getAttribute('title') || '' };
        }""", {"x": x, "y": y})
        if not info["reached"]:
            raise App.Unreachable(f"{info['self']} is covered — the pointer lands on {info['under']}")
        return {"under": info["under"], "title": info["title"], "width": box["width"], "height": box["height"]}

    def click_reachable(self, target):
        """hover() first (refusing a covered or zero-size target), then a real click where the pointer is."""
        info = self.hover(target)
        target.page.mouse.down()
        target.page.mouse.up()
        return info

    def seen(self, target):
        """A thing shown only to be READ — a message (toast), which lets clicks pass through it (7.31.0) — is on screen:
        it has a size and nothing is laid over its middle (a dialog above it, say). Refuses (App.Unreachable) otherwise,
        naming what covers it. hover() can't judge it: the browser's "what's under the pointer" skips a thing that lets
        clicks through, so it would name what's underneath. Here the target counts for that one question (its own
        pointer-events put back at once); the pointer isn't moved."""
        target.scroll_into_view_if_needed(timeout=LIMIT_MS)
        box = target.bounding_box()
        if not box or box["width"] < 1 or box["height"] < 1:
            raise App.Unreachable(f"the target has no size ({box}) — nobody can see it")
        info = target.evaluate("""(el, pt) => {
            const was = el.style.pointerEvents;
            el.style.pointerEvents = 'auto';
            const top = document.elementFromPoint(pt.x, pt.y);
            el.style.pointerEvents = was;
            const say = (e) => !e ? 'nothing' : e.tagName.toLowerCase() +
                (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\\s+/).slice(0, 2).join('.') : '') +
                (e.textContent ? ' "' + e.textContent.trim().slice(0, 40) + '"' : '');
            return { seen: !!top && (top === el || el.contains(top)), under: say(top), self: say(el) };
        }""", {"x": box["x"] + box["width"] / 2, "y": box["y"] + box["height"] / 2})
        if not info["seen"]:
            raise App.Unreachable(f"{info['self']} is covered — on top of its middle: {info['under']}")
        return {"width": box["width"], "height": box["height"]}

    # --- the world outside the page: never really reached ----------------------------------------------------------
    # 7.29.0 (Report a problem): a test must never open a real mail program or a real web page, and the clipboard is the
    # computer's, not the test's. stub_outside() replaces both IN THE PAGE with recorders — window.open(...) calls land in
    # window._opened (each call's arguments, as text), clipboard writes in window._copied — so a test asserts what WOULD
    # have opened or been copied. refuse_clipboard=True: the browser says no, as it may (an insecure page, a denied
    # permission). Call it again to change that; what was recorded stays.
    STUB_OUTSIDE_JS = """(refuse) => {
        window._opened = window._opened || []; window._copied = window._copied || [];
        window._refuseClipboard = !!refuse;
        Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async (t) => {
            if (window._refuseClipboard) throw new DOMException('Write permission denied (screen test).', 'NotAllowedError');
            window._copied.push(String(t)); } } });
        window.open = (...a) => { window._opened.push(a.map(x => String(x))); return null; };
    }"""

    def stub_outside(self, page=None, refuse_clipboard=False):
        (page or self.page).evaluate(self.STUB_OUTSIDE_JS, refuse_clipboard)

    def opened(self, page=None):
        """Every window.open(...) the page made since stub_outside(), oldest first: [[url, target, features], ...]."""
        return (page or self.page).evaluate("() => window._opened")

    def copied(self, page=None):
        """Every text the page wrote to the clipboard since stub_outside(), oldest first."""
        return (page or self.page).evaluate("() => window._copied")

    def open_broken_app(self, body="this is not javascript {", route=None, expect="Something went wrong", ctx=None,
                        wait_until="load"):
        """A second tab whose app code fails to load ON PURPOSE (the way 7.27.1's screenshots reached it): the built
        dist/readerwrangler.js is answered with `body` (by default a syntax error, as a damaged or half-updated copy would
        be), so the app never starts and the page's own "Something went wrong" screen appears. That screen waits 15 s for
        the app (readerwrangler.html) — the tab's clock is moved past it, not waited for. Returns (page, its console).
        7.35.0 (TODO 20261125-1431): route=(test, handler) in place of that answer — a script refused, blocked or never
        answered, so the "couldn't load" screen appears; expect: the heading to wait for; ctx: another browser context (a
        browser with nothing saved in it)."""
        page = (ctx or self.ctx).new_page()
        log = []
        page.on("console", lambda m: log.append((m.type, m.text)))
        page.on("pageerror", lambda e: log.append(("crash", str(e))))
        if route:
            page.route(*route)
        else:
            page.route(lambda u: "/dist/readerwrangler.js" in u,
                       lambda r: answer_route(r, status=200, content_type="application/javascript", body=body))
        page.clock.install()
        # "load" waits for every script to arrive (or fail) before the clock moves; a script that never answers holds
        # the load forever, so that case passes wait_until="domcontentloaded" (EMERG-015)
        page.goto(f"http://localhost:{self.port}/readerwrangler.html", wait_until=wait_until)
        page.clock.fast_forward(16_000)
        page.get_by_text(expect, exact=True).wait_for(timeout=LIMIT_MS)
        return page, log

    # --- reading the screen -------------------------------------------------------------------------------------
    # 7.35.0 (TODO "Every window, menu and panel readable in all four themes", Ron 2026-12-07) - THE readability measure:
    # every visible piece of text inside `root`, measured against what's really behind it — the text's own colour and
    # each box behind it (the element, then each one around it, out to the page), with every see-through colour and every
    # faded box (opacity) mixed in as the browser paints them. The standard (WCAG 1.4.3): 4.5:1, or 3:1 for large text
    # (24 px, or 18.66 px bold). Each reading: {text, ratio, need, fg, bg, where, exempt, unmeasurable}.
    #   exempt — 'disabled': a greyed-out control (disabled, or aria-disabled) — WCAG sets it no minimum; kept as a reading
    #            so a report can still show it.
    #   unmeasurable — a picture or a gradient shows through behind the text (no single colour to measure): the honest
    #            limit — such text goes on the by-eye list, never counted as readable.
    # Text that is only emoji is skipped (an emoji is drawn in its own colours, not the text colour); a typed value or a
    # field's hint (placeholder) is measured too. Limit: "behind" means the boxes the text sits INSIDE — something laid
    # over the page from elsewhere (a picture positioned beside it) isn't seen.
    READABILITY_JS = r"""(root) => {
        const parse = (s) => {
            const m = /rgba?\(([^)]+)\)/.exec(s || '');
            if (!m) return null;
            const p = m[1].split(/[\s,\/]+/).filter(Boolean).map(Number);
            return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
        };
        const over = (top, bot) => {            // top painted over bot (both {r,g,b,a})
            const a = top.a + bot.a * (1 - top.a);
            if (a === 0) return { r: 0, g: 0, b: 0, a: 0 };
            const mix = k => (top[k] * top.a + bot[k] * bot.a * (1 - top.a)) / a;
            return { r: mix('r'), g: mix('g'), b: mix('b'), a };
        };
        const lin = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
        const lum = c => 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
        const hex = c => '#' + [c.r, c.g, c.b].map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
        const say = e => e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className.trim()
            ? '.' + e.className.trim().split(/\s+/).slice(0, 4).join('.') : '');
        const WHITE = { r: 255, g: 255, b: 255, a: 1 };
        // The text's pixel and the pixel beside it (no glyph), painted box by box from the text's element out to the page:
        // each box's background goes under what's inside it, and a faded box (opacity) fades everything inside it.
        const measure = (el, color) => {
            let fg = color, bg = { r: 0, g: 0, b: 0, a: 0 };
            for (let e = el; e; e = e.parentElement) {
                const cs = getComputedStyle(e);
                if (cs.backgroundImage && cs.backgroundImage !== 'none' && bg.a < 1)
                    return { unmeasurable: 'a picture or gradient behind it (' + say(e) + ')' };
                const c = parse(cs.backgroundColor);
                if (c === null) return { unmeasurable: 'a colour it can\'t read: ' + cs.backgroundColor };
                if (c.a > 0) { fg = over(fg, c); bg = over(bg, c); }
                const o = parseFloat(cs.opacity);
                if (o < 1) { fg = { ...fg, a: fg.a * o }; bg = { ...bg, a: bg.a * o }; }
            }
            fg = over(fg, WHITE); bg = over(bg, WHITE);     // the page's canvas
            const a = lum(fg), b = lum(bg);
            return { ratio: (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05), fg: hex(fg), bg: hex(bg) };
        };
        const large = cs => { const px = parseFloat(cs.fontSize), w = parseInt(cs.fontWeight, 10) || 400;
                              return px >= 24 || (px >= 18.66 && w >= 700); };
        // shown: drawn at all — a box faded to nothing (opacity 0, e.g. a ✕ that appears only on hover) isn't seen
        const faded = (el) => {
            for (let e = el; e; e = e.parentElement) if (parseFloat(getComputedStyle(e).opacity) === 0) return true;
            return false;
        };
        const shown = (el) => { const cs = getComputedStyle(el); return cs.visibility === 'visible' && cs.display !== 'none'
                                && el.getClientRects().length > 0 && !faded(el); };
        const onlyEmoji = t => t.replace(/\p{Emoji_Presentation}|\p{Extended_Pictographic}️/gu, '')
                                .replace(/[\s‍️]/g, '') === '';
        const out = [];
        const reading = (el, text, colorStr) => {
            const cs = getComputedStyle(el);
            const color = parse(colorStr);
            const r = color ? measure(el, color) : { unmeasurable: 'a text colour it can\'t read: ' + colorStr };
            const off = el.closest('[disabled], [aria-disabled="true"]');
            out.push({ text: text.trim().replace(/\s+/g, ' ').slice(0, 50), need: large(cs) ? 3 : 4.5, where: say(el),
                       exempt: off && root.contains(off) ? 'disabled' : null,
                       ratio: r.ratio === undefined ? null : Math.round(r.ratio * 100) / 100,
                       fg: r.fg || null, bg: r.bg || null, unmeasurable: r.unmeasurable || null });
        };
        const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
        for (let n; (n = walk.nextNode());) {
            const t = n.nodeValue;
            if (!t.trim() || onlyEmoji(t)) continue;
            const el = n.parentElement;
            if (!el || !shown(el)) continue;
            const range = document.createRange();
            range.selectNodeContents(n);
            if (![...range.getClientRects()].some(r => r.width > 0 && r.height > 0)) continue;
            reading(el, t, getComputedStyle(el).color);
        }
        const fields = 'input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=hidden]), textarea';
        for (const f of root.querySelectorAll(fields)) {
            if (!shown(f)) continue;
            if (f.value) reading(f, f.value, getComputedStyle(f).color);
            else if (f.placeholder) reading(f, 'hint: ' + f.placeholder, getComputedStyle(f, '::placeholder').color);
        }
        return out;
    }"""

    def readings(self, root):
        """Every visible piece of text inside `root` (a locator), measured against what's really behind it
        (READABILITY_JS) — [{text, ratio, need, fg, bg, where, exempt, unmeasurable}, …] — once the colours have settled:
        two readings a frame apart the same (a menu item fades its background in on hover — read mid-fade, it's neither).
        Still changing at LIMIT_MS: a failure."""
        got = root.evaluate(f"""async (root, limit) => {{
            const read = {self.READABILITY_JS};
            const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
            const end = performance.now() + limit;
            let last = JSON.stringify(read(root));
            for (;;) {{
                await frame();
                const now = JSON.stringify(read(root));
                if (now === last) return {{ ok: true, value: JSON.parse(now) }};
                if (performance.now() > end) return {{ ok: false }};
                last = now;
            }}
        }}""", LIMIT_MS)
        if not got["ok"]:
            raise AssertionError(f"the colours never settled within {LIMIT_S} s (still changing)")
        return got["value"]

    # 7.38.0 (TODO #138 phase 2; Ron, 2026-12-25: "the dialog box outline is indistinguishable from the background" in
    # High-contrast dark) - THE edge measure: can a person see where a window, box or popup ENDS? WCAG 1.4.11 (non-text
    # contrast): its visible boundary needs 3:1 against what's beside it. On each side, a point just outside the box: the
    # colour there is every box under that point painted bottom-up (the dimmed page under a window's scrim, the page under
    # a popup); the box's edge is its border (painted over its own fill) — or, with none, its fill. A side passes when the
    # border or the fill reaches 3:1 against the outside. Returns the worst side: {ratio, side, edge, fill, outside}
    # (hex). Limits: a gradient under the point counts as its plain colour beneath; a point beside a book's cover (a
    # picture) is left out; shadows don't count.
    EDGE_JS = r"""(root) => {
        const parse = (s) => {
            const m = /rgba?\(([^)]+)\)/.exec(s || '');
            if (!m) return { r: 0, g: 0, b: 0, a: 0 };
            const p = m[1].split(/[\s,\/]+/).filter(Boolean).map(Number);
            return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
        };
        const over = (top, bot) => {
            const a = top.a + bot.a * (1 - top.a);
            if (a === 0) return { r: 0, g: 0, b: 0, a: 0 };
            const mix = k => (top[k] * top.a + bot[k] * bot.a * (1 - top.a)) / a;
            return { r: mix('r'), g: mix('g'), b: mix('b'), a };
        };
        const lin = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
        const lum = c => 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
        const ratio = (x, y) => { const a = lum(x), b = lum(y); return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05); };
        const hex = c => '#' + [c.r, c.g, c.b].map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
        const WHITE = { r: 255, g: 255, b: 255, a: 1 };
        const paintedAt = (x, y) => {      // every box under the point (not the measured one), painted bottom-up
            const stack = document.elementsFromPoint(x, y).filter(e => !root.contains(e));
            // a book's cover (its picture, or the plain box standing in for one) beside the edge: a picture, measured by
            // eye like text over one — that point is left out
            if (stack.length && (stack[0].tagName === 'IMG' || stack[0].closest('[style*="bg-book-placeholder"]')))
                return null;
            let c = WHITE;
            for (const e of stack.reverse()) {
                const cs = getComputedStyle(e);
                const bg = parse(cs.backgroundColor);
                const o = parseFloat(cs.opacity);
                c = over({ ...bg, a: bg.a * (isNaN(o) ? 1 : o) }, c);
            }
            return c;
        };
        // the box's own fill: its background over what its ancestors paint (a window's scrim, the page)
        let fill = { r: 0, g: 0, b: 0, a: 0 };
        for (let e = root; e; e = e.parentElement) fill = over(fill, parse(getComputedStyle(e).backgroundColor));
        fill = over(fill, WHITE);
        const cs = getComputedStyle(root), r = root.getBoundingClientRect();
        // five points along each side, 3 px outside; a side's reading is the middle one of its five (so a small picture
        // that happens to sit beside one point — a cover in the list — doesn't decide the whole side)
        const along = [0.1, 0.3, 0.5, 0.7, 0.9];
        const sides = [['Left', f => [r.left - 3, r.top + r.height * f]],
                       ['Right', f => [r.right + 3, r.top + r.height * f]],
                       ['Top', f => [r.left + r.width * f, r.top - 3]],
                       ['Bottom', f => [r.left + r.width * f, r.bottom + 3]]];
        let worst = null;
        for (const [side, at] of sides) {
            const bw = parseFloat(cs['border' + side + 'Width']) || 0;
            const bc = parse(cs['border' + side + 'Color']);
            const edge = bw >= 1 && bc.a > 0 ? over(bc, fill) : fill;
            const qs = [];
            for (const f of along) {
                const [x, y] = at(f);
                if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) continue;
                const outside = paintedAt(x, y);
                if (!outside) continue;
                qs.push({ q: Math.max(ratio(edge, outside), ratio(fill, outside)), outside });
            }
            if (!qs.length) continue;
            qs.sort((a, b) => a.q - b.q);
            const mid = qs[Math.floor((qs.length - 1) / 2)];
            if (!worst || mid.q < worst.ratio)
                worst = { ratio: Math.round(mid.q * 100) / 100, side: side.toLowerCase(), edge: hex(edge), fill: hex(fill),
                          outside: hex(mid.outside) };
        }
        return worst;
    }"""

    def edge(self, root):
        """How visible `root`'s boundary is (EDGE_JS): its worst side, {ratio, side, edge, fill, outside} — None when no
        side has room beside it on the screen."""
        return root.evaluate(f"(root) => ({self.EDGE_JS})(root)")

    # 7.38.0 (TODO #138, Ron's second look, 2026-12-27: hovers "hard to notice", the selected folder in the dark themes
    # "not near as noticeable", the Relay chips' outline unseen) - THE state measure: can a person SEE that an item is
    # pointed at, chosen, or set apart as a chip? WCAG 1.4.11 asks 3:1 for what identifies a component's state, against
    # what's next to it. Each indicator the item has — its fill, a bar down its side (border-left 2px+) or under it
    # (border-bottom 2px+), a border all round, an outline, an inset ring (box-shadow) — against the colour of the box it
    # sits in; the strongest one counts.
    # STATES_JS(root) finds what to measure inside root: the chosen items (.rw-selected, aria-selected / -pressed /
    # -current) and the chips (a small rounded box with a border all round and words in it, not a button or a field).
    STATE_JS = r"""(el, opts) => {
        const parse = (s) => {
            const m = /rgba?\(([^)]+)\)/.exec(s || '');
            if (!m) return { r: 0, g: 0, b: 0, a: 0 };
            const p = m[1].split(/[\s,\/]+/).filter(Boolean).map(Number);
            return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
        };
        const over = (top, bot) => {
            const a = top.a + bot.a * (1 - top.a);
            if (a === 0) return { r: 0, g: 0, b: 0, a: 0 };
            const mix = k => (top[k] * top.a + bot[k] * bot.a * (1 - top.a)) / a;
            return { r: mix('r'), g: mix('g'), b: mix('b'), a };
        };
        const lin = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
        const lum = c => 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
        const ratio = (x, y) => { const a = lum(x), b = lum(y); return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05); };
        const hex = c => '#' + [c.r, c.g, c.b].map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
        const WHITE = { r: 255, g: 255, b: 255, a: 1 };
        let beside = { r: 0, g: 0, b: 0, a: 0 };
        for (let e = el.parentElement; e; e = e.parentElement) beside = over(beside, parse(getComputedStyle(e).backgroundColor));
        beside = over(beside, WHITE);
        const cs = getComputedStyle(el);
        const fill = over(parse(cs.backgroundColor), beside);
        // opts.marksOnly: only a mark drawn on it (a bar, an underline, a border, an outline, a ring) counts — not its fill
        // (Ron's third look, 2026-12-27: a menu item pointed at shows a bar on a quiet tint, the bar measured)
        const found = opts && opts.marksOnly ? [] : [['fill', fill]];
        if ((parseFloat(cs.borderLeftWidth) || 0) >= 2) found.push(['bar', over(parse(cs.borderLeftColor), fill)]);
        if ((parseFloat(cs.borderBottomWidth) || 0) >= 2) found.push(['underline', over(parse(cs.borderBottomColor), fill)]);
        if (['Top', 'Right', 'Bottom', 'Left'].every(s => (parseFloat(cs['border' + s + 'Width']) || 0) >= 1))
            found.push(['border', over(parse(cs.borderTopColor), fill)]);
        if (cs.outlineStyle !== 'none' && (parseFloat(cs.outlineWidth) || 0) >= 1) found.push(['outline', over(parse(cs.outlineColor), beside)]);
        for (const m of (cs.boxShadow || '').matchAll(/(rgba?\([^)]*\))[^,]*inset|inset[^,]*?(rgba?\([^)]*\))/g))
            found.push(['ring', over(parse(m[1] || m[2]), fill)]);
        let best = null;
        for (const [what, c] of found) {
            const q = ratio(c, beside);
            if (!best || q > best.ratio) best = { ratio: Math.round(q * 100) / 100, what, ind: hex(c), beside: hex(beside) };
        }
        return best;
    }"""
    STATES_JS = r"""(root) => {
        const shown = e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
                             return r.width > 0 && r.height > 0 && cs.visibility === 'visible' && cs.display !== 'none'; };
        const words = e => (e.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 40);
        const out = [];
        const chosen = '.rw-selected, [aria-selected="true"], [aria-pressed="true"], [aria-current]:not([aria-current="false"])';
        for (const e of root.querySelectorAll(chosen)) if (shown(e)) out.push({ kind: 'chosen', el: e });
        for (const e of root.querySelectorAll('span, div')) {
            if (!shown(e) || e.closest('button, a, input, select, textarea, [role="menuitem"]')) continue;
            const cs = getComputedStyle(e), r = e.getBoundingClientRect();
            const ringed = ['Top', 'Right', 'Bottom', 'Left'].every(s => (parseFloat(cs['border' + s + 'Width']) || 0) >= 1
                                                                   && cs['border' + s + 'Style'] !== 'none');
            if (!ringed || r.height > 32 || r.width > 260 || (parseFloat(cs.borderTopLeftRadius) || 0) < 3) continue;
            if (![...e.childNodes].some(n => n.nodeType === 3 && n.nodeValue.trim())) continue;
            out.push({ kind: 'chip', el: e });
        }
        return out.map(o => ({ kind: o.kind, text: words(o.el),
                               where: o.el.tagName.toLowerCase() + '.' + String(o.el.className).trim().split(/\s+/).slice(0, 3).join('.'),
                               ...(%STATE%)(o.el) }));
    }"""

    def state(self, el, marks_only=False):
        """How visible `el`'s state is (STATE_JS): {ratio, what (fill / bar / border / outline / ring), ind, beside}.
        marks_only: only a mark drawn on it counts (a bar, a ring…), never its fill."""
        return el.evaluate(f"(el) => ({self.STATE_JS})(el, {{ marksOnly: {'true' if marks_only else 'false'} }})")

    def states(self, root):
        """Every chosen item and chip inside `root`, each with its state reading: [{kind, text, where, ratio, what, ind,
        beside}]."""
        return root.evaluate("(root) => (" + self.STATES_JS.replace("%STATE%", self.STATE_JS) + ")(root)")

    def left_count(self, label):
        """The (N) the left pane shows beside an entry, e.g. left_count("Inbox") → 2."""
        row = self.page.get_by_text(label, exact=True).first.locator("xpath=ancestor::*[contains(., '(')][1]")
        m = re.search(r"\((\d+)\)", row.inner_text())
        return int(m.group(1)) if m else None

    def unexpected_console(self):
        """Console errors and warnings not on KNOWN_NOISE, plus page crashes. Lines a test planted on purpose — marked
        with the logging module's test marker, read from the page (defined once, in logger.js) — don't count. A request
        to our own server that failed for the machine's reasons (net::ERR_NO_BUFFER_SPACE…, 2026-11-15) is the machine's
        trouble, not the app's: it raises harness.EnvironmentTrouble, naming it — never a test failure."""
        machine = [x for t, x in self.console if t == "error" and self._machine_net_error(x, self._console_url(x))]
        if machine:
            raise harness.EnvironmentTrouble("the browser couldn't load from our own server — " + "; ".join(
                x[:160] for x in machine[:3]) + (f" (+{len(machine) - 3} more)" if len(machine) > 3 else ""))
        lost = [x for t, x in self.console
                if t == "error" and environment_trouble.library_failure_in_console(x, self._console_url(x))]
        if lost:        # (2026-11-17) the network's or the library host's — not the app's
            raise harness.EnvironmentTrouble("a library the page loads didn't download — " + "; ".join(
                x[:160] for x in lost[:3]) + (f" (+{len(lost) - 3} more)" if len(lost) > 3 else ""))
        try:
            mark = self.page.evaluate("() => (window.rwLog && window.rwLog.TEST_MARK) || null")
        except Exception:
            mark = None
        out = [f"{t}: {x[:200]}" for t, x in self.console
               if t in ("error", "warning") and not any(re.search(p, x) for p, _ in KNOWN_NOISE)
               and not (mark and mark in x)]
        return out + [f"crash: {c[:200]}" for c in self.crashes]

    def open_tab(self, path="readerwrangler.html", wait_for_app=True):
        """A second tab in the same browser — it shares the book store and the saved settings with the first, exactly as
        two of Ron's tabs do (2026-11-06, the Reset tests). Returns (page, its console lines)."""
        page = self.ctx.new_page()
        self._watch_page(page)
        log = []
        page.on("console", lambda m: log.append((m.type, m.text)))
        page.on("pageerror", lambda e: log.append(("crash", str(e))))
        if wait_for_app:
            self._open(page, f"http://localhost:{self.port}/{path}")
        else:
            page.goto(f"http://localhost:{self.port}/{path}")
        return page, log

    # --- layout (2026-11-06: the status bar covered the right pane's scrollbar when the Cloud Sync icon made it taller) ---
    def covered_scroll_boxes(self):
        """Every scroll area (outside dialogs and the status bar) must end at or above the status bar's top, and where
        it shows a horizontal scrollbar, the scrollbar must be what's under the pointer. Returns the problems, in words."""
        return self.page.evaluate(_STATUS_BAR_JS + """
            const problems = [];
            const bar = statusBar(), barTop = bar ? bar.getBoundingClientRect().top : innerHeight;
            for (const el of document.querySelectorAll('body *')) {
                const cs = getComputedStyle(el);
                if (!/(auto|scroll)/.test(cs.overflowX + cs.overflowY)) continue;
                if ((bar && bar.contains(el)) || el.closest('[role=dialog], .rw-imperative-overlay')) continue;
                const r = el.getBoundingClientRect();
                if (r.width < 2 || r.height < 2 || cs.visibility === 'hidden') continue;
                if (r.bottom > barTop + 0.5)
                    problems.push(`${say(el)} ends at ${r.bottom.toFixed(1)}, below the status bar's top ` +
                                  `(${barTop.toFixed(1)}): the bar covers its bottom ${(r.bottom - barTop).toFixed(1)} px`);
                const hBar = el.offsetHeight - el.clientHeight - parseFloat(cs.borderTopWidth) - parseFloat(cs.borderBottomWidth);
                if (el.scrollWidth > el.clientWidth + 1 && hBar > 0) {
                    const y = r.bottom - parseFloat(cs.borderBottomWidth) - hBar / 2;
                    for (const x of [r.left + r.width * 0.25, r.left + r.width * 0.5]) {
                        const t = document.elementFromPoint(x, y);
                        if (!(t && (t === el || el.contains(t))))
                            problems.push(`${say(el)}: its horizontal scrollbar is covered at (${x | 0}, ${y | 0}) by ${say(t)}`);
                    }
                }
            }
            return problems;
        }""")

    def show_boxes(self, target, name):
        """PRINCIPLES Law 19: outline `target` (a locator) and every box around it, each layer in its own color, with a
        label saying where each one ends; save a screenshot; remove the outlines. Outline, not border: an outline takes no
        space, so the edges stay where they are. Returns the screenshot's path."""
        target.evaluate("""(el) => {
            const colors = ['#e11d48', '#2563eb', '#16a34a', '#d97706', '#9333ea', '#0891b2', '#db2777', '#65a30d'];
            let e = el, i = 0;
            while (e && e !== document.body) {
                const c = colors[i % colors.length], r = e.getBoundingClientRect();
                e.dataset.rwBoxOutline = e.style.outline || ' ';
                e.style.outline = `2px solid ${c}`; e.style.outlineOffset = '-2px';
                const tag = document.createElement('div');
                tag.className = 'rw-box-label';
                tag.textContent = `${i}: ${e.tagName.toLowerCase()}.${String(e.className).trim().split(/\\s+/).slice(0, 3).join('.')}  ends ${r.bottom.toFixed(1)}`;
                Object.assign(tag.style, { position: 'fixed', left: `${Math.max(0, r.left) + 4 + i * 14}px`,
                    top: `${Math.min(innerHeight - 14, r.bottom - 14)}px`, font: '10px monospace', color: '#fff',
                    background: c, padding: '0 3px', zIndex: 2147483647, pointerEvents: 'none' });
                document.body.appendChild(tag);
                e = e.parentElement; i++;
            }
        }""")
        try:
            return self.shot(name)
        finally:
            self.page.evaluate("""() => {
                document.querySelectorAll('.rw-box-label').forEach(t => t.remove());
                document.querySelectorAll('[data-rw-box-outline]').forEach(e => {
                    e.style.outline = e.dataset.rwBoxOutline.trim(); e.style.outlineOffset = '';
                    delete e.dataset.rwBoxOutline; });
            }""")

    def status_bar_taller(self, px=24):
        """Put a `px`-tall item in the status bar, as the Cloud Sync icon does (24 px) — returns a function that takes it
        out again. Lets a layout test check "whatever the bar holds" without turning Cloud Sync on."""
        self.page.evaluate(_STATUS_BAR_JS + """
            const s = document.createElement('span');
            s.id = 'rw-test-tall'; s.style.cssText = `display:inline-block; width:1px; height:${arguments[0]}px`;
            statusBar().appendChild(s);
        }""".replace("arguments[0]", str(int(px))))
        return lambda: self.page.evaluate("() => document.getElementById('rw-test-tall')?.remove()")

    def shot(self, name):
        os.makedirs(ARTIFACTS, exist_ok=True)
        p = os.path.join(ARTIFACTS, name + ".png")
        self.page.screenshot(path=p)
        return p
