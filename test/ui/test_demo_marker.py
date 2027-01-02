# Screen test: the demo knows it's the demo — restored, it's marked in this browser and says so on screen with the way
# out; nothing of it ever reaches the cloud library; no Import mixes it with real books; every road that brings a real
# library clears the mark.
# tags: demo, restore, import, sync, relay, phone, tier 2
# covers: readerwrangler.js, mobile.js, uiHelpers.js, backupCheck.js, relay-client.js, readerwrangler.css, readerwrangler-demo-library.json
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python). Starts its own LOCAL relay
# (App(relay=True) — tools/local_relay.py) with a throwaway test channel — never the dev or production relay.
#
# TODO #140 "The demo knows it's the demo: marked, a way out always on screen, and guards where the roads meet"
# (20261209-1730; decided Ron + Claude, 2026-12-09, the words Ron's from 2026-12-06). Found 2026-12-08: a restored demo
# couldn't be recognised at all, and restoring it with Cloud Sync set up replaced the cloud library's books with the
# demo's — every later Import brought it back. Item 4: a test for each road — demo loaded → each road → nothing of the
# demo reaches the cloud, no Import mixes.
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import (APP_TIMEOUT_MS, CONTRAST, FIXTURE, FORBIDDEN_HOSTS, LIMIT_MS, LIMIT_S, ROOT,   # noqa: E402
                TEST_CHANNEL, WCAG_AA, App)

DEMO = os.path.join(ROOT, "readerwrangler-demo-library.json")      # the published Demo Library ("demo": true)
DEMO_ASIN = "0060783354"                                             # a book only the demo has
MARK = "readerwrangler-library-kind"
STRIP_WORDS = "You're looking at the Demo Library."
LEAVE_WORDS = ("This clears the Demo Library from this browser, then sets you up with your own: Cloud Sync, the "
               "bookmarklet, and your books from Amazon.")
ASK_WORDS = "The Demo Library is loaded. Clear it and set up with your own books?"
PHONE_WORDS = "Demo Library — ReaderWrangler is set up on a computer."
SEND_WORDS = "Send this link to my computer"   # Ron, 2026-12-10 (Q-063): these words on every send button
CLEARED = r"info · STORE · Reset App: the library was cleared"
# records what the share sheet was handed, instead of opening one (as test_phone_computer_first.py)
SHARE_STUB = "window._shared = []; navigator.share = (d) => { window._shared.push(d); return Promise.resolve(); };"
# Save Backup's file picker is the computer's own window, which the driver can't answer: a stand-in that keeps what's
# written to it (as test_reset_save_backup.py)
PICKER = """() => {
    window._savedBackups = [];
    window.showSaveFilePicker = async (opts) => ({ name: opts.suggestedName, createWritable: async () => {
        const parts = [];
        return { write: async (b) => { parts.push(b); },
                 close: async () => { window._savedBackups.push(await new Blob(parts).text()); } };
    } });
}"""


def new_books():
    return [{
        "asin": f"TSTDEMO0{i}", "onWishlist": False, "ownershipType": "purchased",
        "title": f"A Real Book {i}", "authors": "Quinn Owner", "coverUrl": "", "coverUrlHiRes": "", "rating": 4.0,
        "reviewCount": "12", "series": "", "seriesPosition": "", "acquisitionDate": "1764000000000",
        "binding": "Kindle Edition", "description": "A made-up book for ReaderWrangler's tests.", "topReviews": [],
    } for i in (1, 2, 3)]


with App(relay=True) as app:
    page = app.page
    strip = page.locator("[data-demo-strip]")
    ask = page.locator(".rw-imperative-overlay").filter(has_text=ASK_WORDS)
    # every write the page sends to the cloud library (reads are GETs)
    writes = []
    page.on("request", lambda r: writes.append(f"{r.method} {r.url}")
            if r.url.startswith(app.relay.url) and r.method != "GET" else None)
    mark = lambda: page.evaluate(f"() => localStorage.getItem('{MARK}')")                       # noqa: E731
    key = lambda: (page.evaluate("() => JSON.parse(localStorage.getItem('readerwrangler-relay') || 'null')") or {}).get("channelId")  # noqa: E731,E501
    asins = lambda: page.evaluate("async () => (await loadBooksFromIndexedDB()).map(b => b.asin)")  # noqa: E731

    def restore_demo():
        text = app.restore(DEMO)
        strip.wait_for(timeout=LIMIT_MS)
        return text

    def open_setup():
        app.menu("File", "Relay Setup").click()
        row = page.locator("[data-setup-section='credentials']")
        row.wait_for(timeout=LIMIT_MS)
        if row.get_attribute("aria-expanded") != "true":
            row.click()

    def answer(button):
        ask.wait_for(timeout=LIMIT_MS)
        ask.get_by_role("button", name=button, exact=True).click()
        ask.wait_for(state="detached", timeout=LIMIT_MS)

    # The person's own library first, in the cloud too: the fixture restored (and sent), three books fetched, imported.
    n0 = len(app.console)
    check("23 books restored" in app.restore(FIXTURE), "the fixture didn't restore")
    app.wait_console(r"Restore pushed to relay|relay push failed", LIMIT_S, since=n0)
    app.upload_fetch(new_books())
    app.import_from_relay()
    app.wait_console(r"Saved a new combined copy on the relay", LIMIT_S, since=n0)
    # the person's own books, as the cloud library holds them: the fixture's 23 (one of them in the Trash) and the three
    OWN = 23 + 3
    app.until(lambda: len(asins()) == OWN)
    OWN_ASINS = set(asins())
    check(len(OWN_ASINS) == OWN, f"the setup should hold {OWN} books: {len(OWN_ASINS)}")

    def demo_restored_nothing_sent():
        check(mark() is None, f"before the demo, the library shouldn't be marked: {mark()!r}")
        w0, c0 = len(writes), len(app.console)
        text = restore_demo()
        check("119 books restored." in text, f"the demo didn't restore: {text!r}")
        check("synced" not in text and "Set up cloud sync" not in text,
              f"the box shouldn't talk about the cloud for the demo: {text!r}")
        check(STRIP_WORDS in strip.inner_text(), f"the strip's words: {strip.inner_text()!r}")
        check(strip.get_by_role("button", name="Start with my own books").count() == 1, "the strip has no way out")
        check(json.loads(mark() or "null") == "demo", f"the demo wasn't remembered as the demo: {mark()!r}")
        # the automatic cloud save flushes when you leave the tab — the restore's changes would go then
        page.evaluate("() => window.dispatchEvent(new Event('blur'))")
        page.wait_for_timeout(2000)   # timed on purpose: proving NOTHING is sent
        check(writes[w0:] == [], f"something of the demo was sent to the cloud library: {writes[w0:]}")
        lines = [x for _, x in app.console[c0:]]
        check(not [x for x in lines if re.search(r"Restore pushed to relay|Sent the restored organization", x)],
              "the log says the demo was sent")
    test("DMARK-001", "the demo restored with Cloud Sync set up: marked, the strip with the way out, and nothing sent "
         "to the cloud library — not by the Restore, not by the automatic save", demo_restored_nothing_sent)

    def remembered_across_reloads():
        app.reload()
        app.wait_loaded()
        waiting = page.get_by_role("dialog").filter(has_text="Your books from Amazon are ready")
        page.wait_for_timeout(500)   # the arrival check may ask about books in the cloud — not this test's business
        if waiting.count():
            waiting.get_by_role("button", name="Not now").click()
        strip.wait_for(timeout=LIMIT_MS)
        check(STRIP_WORDS in strip.inner_text(), "after a reload, the strip is gone")
    test("DMARK-002", "the strip stays across reloads while the demo is loaded", remembered_across_reloads)

    # (the waiting-books strip's words were invisible in the dark theme for months — 7.34.0; this one is measured)
    def readable_in_every_theme():
        bad = []
        for theme in ("light", "dark", "hc-light", "hc-dark"):
            page.evaluate(f"() => localStorage.setItem('readerwrangler-theme', '{theme}')")
            app.reload()
            strip.wait_for(timeout=LIMIT_MS)
            for what, loc in (("its words", strip.locator("span")), ("its button", strip.get_by_role("button"))):
                ratio = loc.evaluate(CONTRAST)
                if ratio < WCAG_AA:
                    bad.append(f"{theme}: {what} {ratio:.2f} to 1")
        page.evaluate("() => localStorage.setItem('readerwrangler-theme', 'light')")
        app.reload()
        strip.wait_for(timeout=LIMIT_MS)
        check(not bad, f"the strip below {WCAG_AA} to 1: {bad}")
    test("DMARK-014", "the strip's words and its button are readable in every theme", readable_in_every_theme)

    def safety_net():
        app.expect("SYNC-17")
        w0 = len(writes)
        got = page.evaluate("""async () => {
            const out = {};
            const tries = { writeRun: () => RWRelay.writeRun('{}', 'tombstone', () => {}),
                            putDeviceState: () => RWRelay.putDeviceState('{}'),
                            commitGeneration: () => RWRelay.commitGeneration('{}', []),
                            upload: () => RWRelay.upload('{}') };
            for (const [name, fn] of Object.entries(tries)) {
                try { await fn(); out[name] = 'sent'; }
                catch (e) { out[name] = e && e.demoLibrary ? 'refused' : 'other: ' + (e && e.message); }
            }
            return out; }""")
        check(set(got.values()) == {"refused"}, f"with the demo loaded, every upload should be refused: {got}")
        check(writes[w0:] == [], f"something reached the cloud library: {writes[w0:]}")
        # the refusals are errors on purpose (a road that missed its guard) — their banner would cover the strip
        page.locator("#rw-log-banner").get_by_text("Dismiss", exact=True).click()
    test("DMARK-003", "the safety net where everything is written to the cloud: with the demo loaded, every upload is "
         "refused — whatever road led there", safety_net)

    def keys_ask_first_keep_looking():
        open_setup()
        page.get_by_role("button", name="Regenerate credentials").click()
        page.locator(".rw-imperative-overlay").get_by_role("button", name="Regenerate", exact=True).click()
        answer("Keep looking")
        check(key() == TEST_CHANNEL, f"Keep looking still made a key: {key()}")
        # entering one by hand
        page.get_by_role("button", name="Enter credentials manually").click()
        page.locator("#relay-manual-channel").fill("55555555-6666-4777-8888-999999999999")
        page.locator("#relay-manual-passphrase").fill("another-test-passphrase")
        page.get_by_role("button", name="Save Credentials").click()
        answer("Keep looking")
        check(key() == TEST_CHANNEL, f"Keep looking still saved the typed key: {key()}")
        page.get_by_role("button", name="Cancel", exact=True).click()
        # loading one from a file
        path = os.path.join(tempfile.mkdtemp(prefix="rw-test-demo-"), "credentials.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"relay": {"channelId": "55555555-6666-4777-8888-999999999999",
                                 "passphrase": "another-test-passphrase"}}, f)
        with page.expect_file_chooser() as fc:
            page.get_by_role("button", name="Load credentials from backup file").click()
        fc.value.set_files(path)
        answer("Keep looking")
        check(key() == TEST_CHANNEL, f"Keep looking still loaded the file's key: {key()}")
        check(json.loads(mark() or "null") == "demo" and strip.is_visible(), "Keep looking cleared the demo")
        page.keyboard.press("Escape")
    test("DMARK-004", "making, entering or loading a key with the demo loaded asks first — Keep looking changes "
         "nothing", keys_ask_first_keep_looking)

    def import_asks_keep_looking():
        w0 = len(writes)
        app.menu("File", "Import from Relay").click()
        answer("Keep looking")
        page.wait_for_timeout(1000)   # timed on purpose: proving no Import starts
        check(page.locator(".rw-imperative-overlay [data-progress-ok]").count() == 0, "an Import ran anyway")
        check(app.left_count("All Books") == 119, f"the library changed: {app.left_count('All Books')}")
        check(strip.is_visible(), "Keep looking cleared the demo")
        check(writes[w0:] == [], f"something was sent: {writes[w0:]}")
    test("DMARK-005", "an Import with the demo loaded asks first — Keep looking: no Import, nothing mixed",
         import_asks_keep_looking)

    def import_clears_then_brings_own():
        app.menu("File", "Import from Relay").click()
        answer("Clear it and continue")
        ok = page.locator(".rw-imperative-overlay [data-progress-ok]")
        ok.wait_for(timeout=120_000)
        text = ok.locator("xpath=ancestor::div[contains(@class, 'rw-imperative-overlay')]").inner_text()
        ok.click()
        check(f"{OWN} books are in your Inbox." in text, f"the Import should be a first import of the cloud's {OWN}: {text!r}")
        app.until(lambda: set(asins()) == OWN_ASINS)
        got = set(asins())
        check(got == OWN_ASINS, f"the library should hold exactly the cloud's {OWN} books: {len(got)} — "
              f"{len(got - OWN_ASINS)} others, {len(OWN_ASINS - got)} missing")
        check(DEMO_ASIN not in got, "a demo book is still in the library — the Import mixed them")
        check(mark() is None and strip.count() == 0, "the demo's mark or strip survived")
    test("DMARK-006", "Clear it and continue: the demo is cleared first, then the Import brings only the cloud's books",
         import_clears_then_brings_own)

    # 7.40.0 (TODO #044 decided item 6): Reset App (or leaving the Demo Library) with a copy in the cloud library (an earlier Restore here sent one) now asks
    # "Bring your library back?" — these tests aren't about it: they close it (the hold stays; a Restore or a new key ends it)
    def close_hold_box(n0):
        app.wait_console(r"^info · SYNC · (The cloud library has no copy of a library|This browser's library is empty and "
                         r"your cloud library has a copy)", LIMIT_S, since=n0)
        hold = page.get_by_role("dialog", name="Bring your library back?")
        if hold.count():
            page.keyboard.press("Escape")
            hold.wait_for(state="detached", timeout=LIMIT_MS)

    def start_with_own_books():
        restore_demo()
        strip.get_by_role("button", name="Start with my own books").click()
        win = page.get_by_role("dialog").filter(has_text=LEAVE_WORDS)
        win.wait_for(timeout=LIMIT_MS)
        names = [b.inner_text().strip() for b in win.locator("button").all() if b.inner_text().strip() not in ("×", "")]
        check(names == ["Keep looking", "Start with my own books"], f"the buttons, way out first: {names}")
        win.get_by_role("button", name="Keep looking").click()
        win.wait_for(state="detached", timeout=LIMIT_MS)
        check(strip.is_visible() and app.left_count("All Books") == 119, "Keep looking changed something")
        n0 = len(app.console)
        strip.get_by_role("button", name="Start with my own books").click()
        win.get_by_role("button", name="Start with my own books").click()
        page.get_by_text("Welcome to ReaderWrangler").wait_for(timeout=LIMIT_MS)
        page.locator("[data-setup-section='credentials']").wait_for(timeout=LIMIT_MS)   # the setup opened
        check(mark() is None and strip.count() == 0, "the demo's mark or strip survived")
        check(asins() == [], f"books are left in this browser: {len(asins())}")
        check(key() == TEST_CHANNEL, f"the Cloud Sync Key should be kept: {key()}")
        # (Ron, 2026-12-30: leaving the demo is an empty start — with a copy in the cloud library, the hold asks over the
        # setup; test_cloud_hold.py HOLD-010 tests it. Closed here: the hold stays, the next Restore ends it)
        close_hold_box(n0)
        page.keyboard.press("Escape")
    test("DMARK-007", "[Start with my own books]: its window says what it does, Keep looking changes nothing; Start "
         "with my own books clears the demo (the key kept) and opens the setup", start_with_own_books)

    def normal_restore_clears():
        restore_demo()
        n0 = len(app.console)
        check("23 books restored" in app.restore(FIXTURE), "the fixture didn't restore")
        check(mark() is None and strip.count() == 0, "a normal Restore left the demo's mark")
        check(app.heard(r"Restore pushed to relay", n0), "a normal Restore should still reach the cloud library")
    test("DMARK-008", "a normal Restore over the demo clears the mark (and is sent to the cloud as always)",
         normal_restore_clears)

    def reset_clears():
        restore_demo()
        n0 = len(app.console)
        app.menu("Tools", "Reset App").click()
        page.get_by_role("button", name="Reset App", exact=True).last.click()
        app.wait_console(CLEARED, LIMIT_S, since=n0)
        check(mark() is None and strip.count() == 0, "Reset App left the demo's mark")
        close_hold_box(n0)
    test("DMARK-009", "Reset App clears the mark", reset_clears)

    def phone_with_key_gets_the_cloud_copy():
        n0 = len(app.console)
        check("23 books restored" in app.restore(FIXTURE), "the fixture didn't restore")
        app.wait_console(r"Sent the restored organization to the relay", LIMIT_S, since=n0)
        restore_demo()
        n0 = len(app.console)
        page.evaluate("() => localStorage.setItem('readerwrangler-view', 'compact')")
        app.reload()
        app.wait_console(r"Saved the relay's copy on this phone", LIMIT_S, since=n0)
        app.until(lambda: mark() is None)
        check(mark() is None, "the cloud's copy replaced the demo, but the mark stayed")
        check(DEMO_ASIN not in asins(), "the demo's books are still on the phone")
        check(page.locator("[data-demo-strip]").count() == 0, "the phone still says it's the Demo Library")
        page.evaluate("() => localStorage.setItem('readerwrangler-view', 'full')")
        app.reload()
    test("DMARK-010", "the compact view with a key: the cloud library's copy always replaces the demo, and the mark goes",
         phone_with_key_gets_the_cloud_copy)

    def making_a_key_clears_first():
        n0 = len(app.console)
        app.menu("Tools", "Reset App").click()
        page.get_by_role("button", name="Reset App", exact=True).last.click()
        page.get_by_text("Welcome to ReaderWrangler").wait_for(timeout=LIMIT_MS)
        close_hold_box(n0)
        restore_demo()
        open_setup()
        page.get_by_role("button", name="Regenerate credentials").click()
        page.locator(".rw-imperative-overlay").get_by_role("button", name="Regenerate", exact=True).click()
        answer("Clear it and continue")
        app.until(lambda: key() != TEST_CHANNEL)
        check(key() and key() != TEST_CHANNEL, f"no new key was made: {key()}")
        check(mark() is None and strip.count() == 0, "the demo's mark or strip survived")
        check(asins() == [], "the demo's books are still in this browser")
        page.keyboard.press("Escape")
    test("DMARK-011", "making a key with the demo loaded — Clear it and continue: the demo is cleared, then the key made",
         making_a_key_clears_first)

    # Q-063 (Ron, 2026-12-10): a backup saved while the demo is loaded is a demo file too — marked at its top, no key.
    def save_backup():
        page.evaluate(PICKER)
        n0 = len(app.console)
        app.menu("File", "Save Backup").click()
        app.wait_console(r"^info · BACKUP · Backup saved — ", LIMIT_S, since=n0)
        saved = page.evaluate("() => window._savedBackups")
        check(len(saved) == 1, f"{len(saved)} backup file(s) written, should be 1")
        return saved[0]
    demo_backup = {}

    def demo_backup_is_a_demo_file():
        # the setup DMARK-011 made the key in is still open over the empty library: start from a fresh page, the key kept
        app.reload()
        page.get_by_text("Welcome to ReaderWrangler").wait_for(timeout=LIMIT_MS)
        restore_demo()
        check(key(), "this test needs a Cloud Sync Key in this browser — the one the demo's backup must leave out")
        text = save_backup()
        data = json.loads(text)
        check(list(data)[:1] == ["demo"] and data["demo"] is True,
              f'the file should start with "demo": true: {list(data)[:3]}')
        # (#206: the one writer says the key was left out on purpose, in its own place — "relay": {"leftOut": true})
        check(data.get("relay", {"leftOut": True}) == {"leftOut": True} and key() not in text,
              "the demo's backup carries the Cloud Sync Key")
        check(len(data["books"]["items"]) == 119, f"the demo's backup holds {len(data['books']['items'])} books")
        path = os.path.join(tempfile.mkdtemp(prefix="rw-test-demo-"), "demo-backup.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        demo_backup["path"] = path
    test("DMARK-015", 'Save Backup with the demo loaded writes "demo": true at the file\'s top, and never the Cloud Sync '
         "Key", demo_backup_is_a_demo_file)

    def own_backup_unmarked_then_demo_backup_restored():
        c0 = len(app.console)
        check("23 books restored" in app.restore(FIXTURE), "the fixture didn't restore")
        # 2027-01-01: this Restore sends the ordinary library to the cloud AFTER it says "restored" — pieces, then the
        # pointer last. Under a full run's load that last pointer write landed inside the demo's watch window below and
        # was counted as the demo's (the only write caught: one PUT /pointer, no pieces). Wait for that send to end first.
        app.wait_console(r"SYNC · Restore pushed to relay|SYNC-07", LIMIT_S, since=c0)
        check(mark() is None, "a normal Restore left the demo's mark")
        own = json.loads(save_backup())
        check("demo" not in own, 'a backup of your own library says "demo"')
        check((own.get("relay") or {}).get("channelId") == key(), "a backup of your own library should keep the key")
        w0 = len(writes)
        text = app.restore(demo_backup["path"])   # (refuses a file carrying a key)
        strip.wait_for(timeout=LIMIT_MS)
        check("119 books restored." in text, f"the demo's backup didn't restore: {text!r}")
        check(json.loads(mark() or "null") == "demo", f"the demo's backup wasn't remembered as the demo: {mark()!r}")
        check(STRIP_WORDS in strip.inner_text(), f"the strip's words: {strip.inner_text()!r}")
        page.wait_for_timeout(2000)   # timed on purpose: proving NOTHING is sent
        check(writes[w0:] == [], f"something of the demo's backup was sent to the cloud library: {writes[w0:]}")
    test("DMARK-016", "a backup of your own library has no demo mark; the demo's backup, restored, is the demo again — "
         "marked, its strip, nothing sent", own_backup_unmarked_then_demo_backup_restored)

    # The phone with no key: it shows the demo (no pairing screen), with its strip and the way out.
    base = page.url.split("readerwrangler.html")[0]
    ctx = app.browser.new_context(viewport={"width": 1366, "height": 900})
    ctx.route(lambda u: "goatcounter" in u or "gc.zgo.at" in u, lambda r: r.fulfill(status=204, body=""))
    ctx.route(lambda u: bool(FORBIDDEN_HOSTS.search(u.split("/")[2] if "://" in u else "")), App._block)
    ctx.add_init_script(SHARE_STUB)
    phone = ctx.new_page()

    def phone_shows_the_demo():
        phone.goto(base + "readerwrangler.html")
        phone.get_by_text("Welcome to ReaderWrangler").wait_for(timeout=APP_TIMEOUT_MS)
        phone.get_by_role("button", name=re.compile(r"^\s*File")).first.click()
        with phone.expect_file_chooser() as fc:
            phone.get_by_role("button", name=re.compile("Restore Backup")).first.click()
        fc.value.set_files(DEMO)
        # 7.37.0 (#043 step 4; Ron, 2026-12-10, question 12): the question is asked for the demo even in an empty browser
        phone.get_by_role("button", name="Restore", exact=True).first.click()
        box = phone.get_by_text("Backup Restored", exact=True).locator("xpath=ancestor::*[.//button][1]")
        box.wait_for(timeout=APP_TIMEOUT_MS)
        box.get_by_role("button", name="OK").click()
        phone.evaluate("() => localStorage.setItem('readerwrangler-view', 'compact')")
        phone.reload()
        bar = phone.locator("[data-demo-strip]")
        bar.wait_for(timeout=APP_TIMEOUT_MS)
        check(PHONE_WORDS in bar.inner_text(), f"the phone's strip: {bar.inner_text()!r}")
        check(phone.get_by_text("New here?").count() == 0, "the pairing screen hides the demo")
        bar.get_by_role("button", name=SEND_WORDS, exact=True).click()
        shared = phone.evaluate("() => window._shared")
        check(shared and shared[0].get("url") == base, f"the share sheet should get the site's front page: {shared}")
    test("DMARK-012", f"the compact view with no key shows the demo, with its strip and [{SEND_WORDS}]",
         phone_shows_the_demo)

    def phone_clears_the_demo():
        phone.get_by_role("button", name="Menu").first.click()
        phone.get_by_role("button", name="Clear the Demo Library").click()
        phone.get_by_text("New here?").wait_for(timeout=APP_TIMEOUT_MS)          # reloaded: the pairing screen
        check(phone.evaluate(f"() => localStorage.getItem('{MARK}')") is None, "the demo's mark survived")
        check(phone.evaluate("async () => (await loadBooksFromIndexedDB()).length") == 0, "the demo's books survived")
    test("DMARK-013", "⋮ → Clear the Demo Library clears it: back to the phone's first screen", phone_clears_the_demo)
    ctx.close()

done()
