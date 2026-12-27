# Screen test: the phone shows its saved library at once and checks the cloud with a time limit — never a spinner with
# no end; and its record says "the same age", not "newer", when both copies match.
# tags: phone, sync, tier 2
# covers: mobile.js, relay-client.js, readerwrangler.html
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python)
#
# 2026-12-01 (Ron's phone, TODO 20261201-1205): the phone view showed nothing until it had downloaded the whole library
# from the cloud — even with a copy saved on the phone — with no time limit and no words. One start waited 7¾ minutes
# ("Got the library from the relay: 3213 books" at 17:43:44 after starting at 17:35:59); the one before never finished.
# Here the test relay is made to stop answering, as a paused or lost download does. And TODO 20261201-1207: "Kept this
# browser's copy — it's newer than the relay's" was printed with the same time on both sides.
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import DEMO, FORBIDDEN_HOSTS, LIMIT_MS, TEST_CHANNEL, TEST_PASSPHRASE, App   # noqa: E402

LIMIT_FOR_TEST_MS = 3000      # the phone's cloud time limit, shortened for the test (window._rwCloudLimitMs)
CHECKING = "Checking the cloud for updates…"
UNREACHABLE_SAVED = "Couldn't reach the cloud — showing the copy saved on this phone."
UNREACHABLE = "Couldn't reach the cloud."


class Phone:
    """A phone-sized tab with its own record, and a switch that makes the test relay stop answering for its browser."""

    def __init__(self, ctx, url, relay_host, relay_down_first=False):
        self.ctx, self.relay_host, self.held, self.log = ctx, relay_host, [], []
        if relay_down_first:
            self.relay_down()
        self.page = ctx.new_page()
        self.page.set_viewport_size({"width": 390, "height": 844})
        # 7.33.0: the compact view starts by itself only on a TOUCH screen, and a browser's touch is fixed for all its
        # tabs — this tab shares the computer view's browser (and its library), so it CHOOSES the compact view, as a
        # person can from View → Switch to the compact view
        self.page.add_init_script(f"window._rwCloudLimitMs = {LIMIT_FOR_TEST_MS};"
                                  "try { localStorage.setItem('readerwrangler-view', 'compact'); } catch (e) {}")
        self.page.on("console", lambda m: self.log.append(m.text))
        self.page.goto(url)

    def _is_relay(self, url):
        return self.relay_host in url

    def _hold(self, route):
        self.held.append(route)         # never answered while the relay is "down"

    def relay_down(self):
        self.ctx.route(self._is_relay, self._hold)

    def relay_up(self):
        self.ctx.unroute(self._is_relay)
        while self.held:
            try:
                self.held.pop().continue_()
            except Exception:   # noqa: BLE001 — the page may have moved on; the request is simply gone
                pass

    def wait_log(self, pattern, since=0, timeout_ms=LIMIT_MS):
        for _ in range(timeout_ms // 250):
            if any(re.search(pattern, x) for x in self.log[since:]):
                return
            self.page.wait_for_timeout(250)
        raise AssertionError(f"no record line matching {pattern!r}; last lines: {self.log[-5:]}")


with App(relay=True) as app:
    app.wait_loaded()
    app.restore(DEMO)
    for _ in range(LIMIT_MS // 250):
        if [x for _, x in app.console if "Sent the restored organization to the relay" in x]:
            break
        app.page.wait_for_timeout(250)
    else:
        raise AssertionError("the computer view didn't send the restored library to the test relay")
    relay_host = app.relay.url.split("//")[1].split("/")[0]

    # A phone with a saved library: a new tab in this browser (a tab remembers its view), sharing its saved library + key
    phone = Phone(app.ctx, app.page.url, relay_host)
    phone.wait_log(r"Phone app loaded: \d+ books")

    def saved_copy_first():
        phone.relay_down()
        n0 = len(phone.log)
        phone.page.reload()
        # the saved library shows while the cloud doesn't answer — before the time limit could even end
        phone.wait_log(r"Phone app loaded: [1-9]\d* books", since=n0, timeout_ms=LIMIT_FOR_TEST_MS)
        phone.page.get_by_text(CHECKING).wait_for(timeout=LIMIT_MS)
        phone.page.get_by_text(UNREACHABLE_SAVED).wait_for(timeout=LIMIT_FOR_TEST_MS + LIMIT_MS)
        check(phone.page.get_by_role("button", name="Check the cloud").is_visible(), "no Check the cloud beside the message")
        check([x for x in phone.log[n0:] if "PHONE-02" in x], "the time limit isn't in the record (PHONE-02)")
    test("PHONESTART-001", "a phone with a saved library shows it at once; a cloud that doesn't answer ends in a "
         "message with Check the cloud, never an endless spinner", saved_copy_first)

    def try_again_clears():
        phone.relay_up()
        phone.page.get_by_role("button", name="Check the cloud").click()
        phone.page.get_by_text(UNREACHABLE_SAVED).wait_for(state="detached", timeout=LIMIT_MS)
        phone.page.get_by_text(CHECKING).wait_for(state="detached", timeout=LIMIT_MS)
    test("PHONESTART-002", "Check the cloud, with the cloud answering, checks again and the message goes", try_again_clears)

    # A phone with nothing saved: a fresh browser profile, given only the test key (as pairing would)
    fresh = app.browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    fresh.route(lambda u: "goatcounter" in u or "gc.zgo.at" in u, lambda r: r.fulfill(status=204, body=""))
    fresh.route(lambda u: bool(FORBIDDEN_HOSTS.search(u.split("/")[2] if "://" in u else "")), App._block)
    creds = json.dumps({"channelId": TEST_CHANNEL, "passphrase": TEST_PASSPHRASE})
    fresh.add_init_script(f"""window._RW_RELAY_WORKER_URL = {json.dumps(app.relay.url)};
        try {{ if (!localStorage.getItem('readerwrangler-relay'))
                   localStorage.setItem('readerwrangler-relay', {json.dumps(creds)}); }} catch (e) {{}}""")
    new_phone = None

    def nothing_saved_waits_with_limit():
        global new_phone
        new_phone = Phone(fresh, app.page.url, relay_host, relay_down_first=True)
        new_phone.page.get_by_text(CHECKING).wait_for(timeout=LIMIT_MS)
        new_phone.page.get_by_text(UNREACHABLE, exact=True).wait_for(timeout=LIMIT_FOR_TEST_MS + LIMIT_MS)
        check(new_phone.page.get_by_role("button", name="Check the cloud").is_visible(), "no Check the cloud beside the message")
        # The race that failed three times under load (2026-12-27), made certain: Check the cloud is pressed while the
        # first check is still waiting, and the FIRST check's answer lands first. It saves the library while the newer
        # check owns the note, and the newer one then finds the same age and keeps it, so neither showed the
        # library: saved, but an empty screen until a reload. Whichever check saves, the library must show.
        n0 = len(new_phone.log)
        first_checks = len(new_phone.held)
        new_phone.page.get_by_role("button", name="Check the cloud").click()
        for _ in range(LIMIT_MS // 250):
            if len(new_phone.held) > first_checks:
                break
            new_phone.page.wait_for_timeout(250)
        check(len(new_phone.held) > first_checks, "Check the cloud sent nothing to the cloud")
        newer = new_phone.held[first_checks:]
        del new_phone.held[first_checks:]
        new_phone.relay_up()                        # the first check's waiting requests go through, and any new ones
        new_phone.wait_log(r"Saved the relay's copy on this phone", since=n0)
        for route in newer:                         # only now does the newer check hear back
            route.continue_()
        new_phone.wait_log(r"Phone app loaded: [1-9]\d* books", since=n0)
    test("PHONESTART-003", "a phone with nothing saved waits for the cloud with the note and the time limit; "
         "Check the cloud then brings the library in", nothing_saved_waits_with_limit)

    def same_age_words():
        n0 = len(new_phone.log)
        new_phone.page.reload()
        new_phone.wait_log(r"Kept this browser's copy", since=n0)
        kept = [x for x in new_phone.log[n0:] if "Kept this browser's copy" in x][-1]
        check("the same age" in kept and "newer" not in kept, f"equal times must read 'the same age': {kept}")
    test("PHONESTART-004", "with the same time on both copies, the record says 'the same age', not 'newer'",
         same_age_words)

    for p in (phone, new_phone):
        if p:
            p.relay_up()      # release anything still held, so nothing is left hanging when the browser closes
    fresh.close()
    phone.page.close()

done()
