# Screen test: the hold after an empty start — an empty library, a Cloud Sync Key and a copy in the cloud library: nothing
# is sent to that copy until the person chooses.
# tags: relay, restore, reset, sync, tier 2
# covers: readerwrangler.js, backupCheck.js, relay-client.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python; it starts its own local relay)
#
# 7.40.0 (TODO #044 "Restore from Cloud Sync", its decided item 6, with Ron's trigger — 2026-12-29, "Restore, made whole"
# decided item 4: "started by what's there, not by marks"; plan-restore-whole.md step 5). The hazard it ends (TODO #044
# item 6, plan §4b): after any reset — or a browser that deleted its data, or a new computer given the key — an Import
# brings the books back without their folders, the first change sends a Complete Copy without the folders, and one more
# send deletes the copy that had them. Now: the box asks "Your cloud library has your library from … — N books, N folders.
# Bring it back? [Start fresh] [Restore backup file…] [Restore from Relay]", and until a choice, changes stay here. (Ron,
# 2026-12-30: the button says Relay until the Cloud Sync rename changes every place at once; leaving the Demo Library is an
# empty start too — HOLD-010.)
# Closing the box keeps the hold (asked again at the next start); a newcomer (no copy in the cloud) is never held; a read
# that fails holds, without a box (plan risk 5); "Restore your data" after an emergency reset is the choice (risk 4).
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import AFTER_CHECK, FIXTURE, LEAVE_JS, LIMIT_S, ROOT, SENDS_JS, TOGGLE_FOLDER_JS, App   # noqa: E402

HOLD_KEY = "readerwrangler-cloud-hold"
TITLE = "Bring your library back?"
HELD = f"() => localStorage.getItem('{HOLD_KEY}') !== null"
CHECKED = (r"^info · SYNC · (The cloud library has no copy of a library"
           r"|This browser's library is empty and your cloud library has a copy)")
FOLDER_NAMES = r"() => (window.folders || []).filter(f => f.id !== '__inbox__').map(f => f.name).sort()"
with open(FIXTURE, encoding="utf-8") as f:
    FIX = json.load(f)
FIX_FOLDERS = sorted(x["name"] for x in FIX["organization"]["folders"] if x["id"] != "__inbox__")


def box(p):
    return p.get_by_role("dialog", name=TITLE)


def reset_app(app):
    app.menu("Tools", "Reset App").click()
    app.page.get_by_role("button", name="Reset App", exact=True).last.click()


def sent(p):
    return p.evaluate("() => window._sends")


with App(relay=True) as app:
    page = app.page

    def newcomer_never_held():
        # this session's first start: an empty library and a key, and nothing in the cloud library yet
        app.wait_loaded()
        app.wait_console(CHECKED, LIMIT_S)       # (the start's one read of the cloud library has answered)
        app.caught_up()
        check(box(page).count() == 0, "a newcomer (nothing in the cloud library) was asked")
        check(not page.evaluate(HELD), "a newcomer was held")
    test("HOLD-001", "a newcomer — an empty library and a key, nothing in the cloud library — is never held, never asked",
         newcomer_never_held)

    def reset_then_held():
        n0 = len(app.console)
        check("synced to the cloud" in app.restore(FIXTURE), "the fixture's Restore didn't send the Complete Copy")
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
        # timed on purpose: the 5 s after a Restore's send are its own echo, never marked as waiting (readerwrangler.js
        # deviceStateSettleUntilRef) — a change made inside them wouldn't show on the light either
        page.wait_for_timeout(5500)
        reset_app(app)
        b = box(page)
        b.wait_for(timeout=LIMIT_S * 1000)
        text = b.inner_text()
        check("Your cloud library has your library from today — 23 books, 7 folders. Bring it back?" in text,
              "the box's words: " + text)
        check("Until you choose, changes stay in this browser and aren't sent to your cloud library." in text, text)
        names = [x.strip() for x in b.get_by_role("button").all_inner_texts() if x.strip() not in ("×", "✕", "")]
        check(names == ["Start fresh", "Restore backup file…", "Restore from Relay"], f"its buttons: {names}")
        check(page.evaluate(HELD), "not held (no saved mark)")
        # closed: still held. The books come back by an Import — without their folders — and nothing is sent
        page.keyboard.press("Escape")
        b.wait_for(state="detached", timeout=LIMIT_S * 1000)
        check(page.evaluate(HELD), "closing the box ended the hold")
        page.evaluate(SENDS_JS)
        app.upload_fetch(FIX["books"]["items"])
        n1 = len(app.console)
        app.import_from_relay()
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n1)
        page.evaluate(LEAVE_JS)
        page.wait_for_timeout(6000)    # timed on purpose: past the settle window a send would have used, then left again
        page.evaluate(LEAVE_JS)
        app.caught_up()
        check("putDeviceState" not in sent(page), f"the cloud library's copy was replaced while held: {sent(page)}")
        light = page.locator(".sync-indicator").first.get_attribute("class") or ""
        check("sync-indicator-synced" not in light, f"the light says every change was sent while they wait: {light}")
    test("HOLD-002", "Reset App with a copy in the cloud: the box asks (its date, counts and three buttons); closed, the "
         "hold stays — an Import and a change are kept here, nothing sent", reset_then_held)

    def asked_again_then_restored():
        app.reload()
        app.wait_loaded()
        b = box(page)
        b.wait_for(timeout=LIMIT_S * 1000)       # (the library has books now — the saved hold asks again)
        page.evaluate(SENDS_JS)
        n0 = len(app.console)
        b.get_by_role("button", name="Restore from Relay").click()
        page.get_by_role("heading", name="Restore your cloud library?").wait_for(timeout=LIMIT_S * 1000)
        page.get_by_role("button", name="Restore", exact=True).click()
        done_box = page.get_by_text("Library Restored", exact=True)
        done_box.wait_for(timeout=120_000)
        receipt = done_box.locator("xpath=ancestor::*[.//button][1]")
        check("23 books restored from your cloud library." in receipt.inner_text(), receipt.inner_text())
        receipt.get_by_role("button", name="OK").click()
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
        check(app.settled(FOLDER_NAMES) == FIX_FOLDERS, f"the folders didn't come back: {app.settled(FOLDER_NAMES)}")
        check(not page.evaluate(HELD), "still held after the restore")
        check(sent(page) == [], f"the restore from the cloud sent: {sent(page)}")
        # the hold is over: the next change is sent
        page.wait_for_timeout(5500)    # timed on purpose: the restore's own 5 s settle window, never sent
        check(page.evaluate(TOGGLE_FOLDER_JS), "no folder with an arrow to click")
        app.caught_up()
        page.evaluate(LEAVE_JS)
        page.wait_for_function("() => window._sends.includes('putDeviceState')", timeout=LIMIT_S * 1000)
    test("HOLD-003", "the next start asks again (the hold was kept); Restore from Relay brings the folders back, ends "
         "the hold, and the next change is sent", asked_again_then_restored)

    def start_fresh():
        reset_app(app)
        b = box(page)
        b.wait_for(timeout=LIMIT_S * 1000)
        b.get_by_role("button", name="Start fresh").click()
        b.wait_for(state="detached", timeout=LIMIT_S * 1000)
        check(not page.evaluate(HELD), "still held after Start fresh")
        page.evaluate(SENDS_JS)
        n1 = len(app.console)
        app.import_from_relay()
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n1)
        page.evaluate(LEAVE_JS)
        page.wait_for_function("() => window._sends.includes('putDeviceState')", timeout=LIMIT_S * 1000)
    test("HOLD-004", "Start fresh ends the hold: the next change is sent", start_fresh)

    def a_backup_file_instead():
        reset_app(app)
        b = box(page)
        b.wait_for(timeout=LIMIT_S * 1000)
        check("— 23 books. Bring it back?" in b.inner_text(),
              "the copy Start fresh sent (no folders) isn't the one described: " + b.inner_text())
        n0 = len(app.console)
        text = app.restore(FIXTURE, via=b.get_by_role("button", name="Restore backup file…"))
        check("23 books restored and synced to the cloud." in text, "a file's restore replaces the copy knowingly: " + text)
        check(not page.evaluate(HELD), "still held after a backup file was restored")
        # (the Restore's books go to the cloud in the background — its "reset" batch, then the version that absorbs it; a
        # reload before that leaves the batch waiting, and the next start offers it — as UNREAD-010 found)
        app.wait_console(r"Restore pushed to relay|relay push failed", LIMIT_S, since=n0)
    test("HOLD-005", "Restore backup file… ends the hold, and the file's restore is sent to the cloud (knowingly)",
         a_backup_file_instead)

    def folders_still_here():
        # the book store alone emptied (the Sep 3 case — TODO "Import files new books once…"): the folders are still here, an
        # Import files the books into them and the next send carries them — nothing to hold for, and nothing asked
        app.empty_book_store()
        app.reload()
        app.wait_loaded()
        app.caught_up()
        check(page.get_by_text("Your folders and lists are intact", exact=False).count() == 1, "the setup: not the intact case")
        check(box(page).count() == 0 and not page.evaluate(HELD), "held although the folders are still here")
        n0 = len(app.console)
        app.import_from_relay()
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
    test("HOLD-009", "books gone but the folders still here: not held, not asked (an Import puts the books back in them)",
         folders_still_here)

    def leaving_the_demo():
        # (Ron, 2026-12-30: "it's an empty start") the Demo Library loaded, a key here and a copy with books in the cloud
        # library: Start with my own books clears the demo — the hold asks, and an Import sends nothing over the copy with
        # the folders until a choice is made
        check(not page.evaluate(HELD), "the setup: held already")
        app.restore(os.path.join(ROOT, "readerwrangler-demo-library.json"))
        strip = page.locator("[data-demo-strip]")
        strip.get_by_role("button", name="Start with my own books").click()
        page.get_by_role("dialog", name="Start with my own books").get_by_role("button", name="Start with my own books").click()
        b = box(page)
        b.wait_for(timeout=LIMIT_S * 1000)
        check("Your cloud library has your library from today — 23 books, 7 folders. Bring it back?" in b.inner_text(),
              "the box after leaving the demo: " + b.inner_text())
        check(page.evaluate(HELD), "leaving the demo didn't hold")
        page.keyboard.press("Escape")                                    # the hold's box (the setup window stays)
        b.wait_for(state="detached", timeout=LIMIT_S * 1000)
        page.keyboard.press("Escape")                                    # the setup window the way out opened
        app.caught_up()
        page.evaluate(SENDS_JS)
        n0 = len(app.console)
        app.import_from_relay()
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
        page.evaluate(LEAVE_JS)
        page.wait_for_timeout(6000)    # timed on purpose: past any settle window, then left again
        page.evaluate(LEAVE_JS)
        app.caught_up()
        check("putDeviceState" not in sent(page), f"the copy with the folders was replaced while held: {sent(page)}")
        check(page.evaluate(HELD), "the Import ended the hold")
        # the choice: Restore from Relay brings the folders back and ends the hold
        app.reload()
        app.wait_loaded()
        box(page).wait_for(timeout=LIMIT_S * 1000)
        box(page).get_by_role("button", name="Restore from Relay").click()
        page.get_by_role("heading", name="Restore your cloud library?").wait_for(timeout=LIMIT_S * 1000)
        page.get_by_role("button", name="Restore", exact=True).click()
        done_box = page.get_by_text("Library Restored", exact=True)
        done_box.wait_for(timeout=120_000)
        done_box.locator("xpath=ancestor::*[.//button][1]").get_by_role("button", name="OK").click()
        app.until(lambda: app.page.evaluate(FOLDER_NAMES) == FIX_FOLDERS)
        check(page.evaluate(FOLDER_NAMES) == FIX_FOLDERS and not page.evaluate(HELD), "the folders back, the hold over")
    test("HOLD-010", "leaving the Demo Library with a key and a cloud copy holds and asks, as after a reset; an Import "
         "sends nothing over the copy with the folders until a choice is made", leaving_the_demo)

    def a_new_computer_and_a_newcomer():
        ctx, p, log = app.second_computer()
        try:
            app.wait_loaded(p)
            box(p).wait_for(timeout=LIMIT_S * 1000)
            check("23 books, 7 folders" in box(p).inner_text(), box(p).inner_text())
        finally:
            ctx.close()
        ctx, p, log = app.second_computer(channel="55555555-6666-4777-8888-999999999999", passphrase="another-test-key")
        try:
            app.wait_loaded(p)
            p.wait_for_function("() => window.rwLog.entries()"
                                ".some(e => /no copy of a library — nothing to hold/.test(e.text || ''))",
                                timeout=LIMIT_S * 1000)
            app.caught_up(p)
            check(box(p).count() == 0 and not p.evaluate(HELD), "a newcomer with a key of their own was held")
        finally:
            ctx.close()
    test("HOLD-006", "a new computer given the key is asked at its start; one with a new key (nothing in its cloud library) "
         "is not", a_new_computer_and_a_newcomer)

    def the_read_fails():
        relay = app.relay.url.rstrip("/")
        cut = lambda u: u.startswith(relay)   # noqa: E731
        page.route(cut, lambda r: r.abort())
        try:
            n0 = len(app.console)
            reset_app(app)
            app.wait_console(r"^warning · SYNC-19 · Couldn't check your cloud library", LIMIT_S, since=n0)
            check(box(page).count() == 0, "a box was shown although nothing could be read")
            check(page.evaluate(HELD), "a failed read didn't hold (fail safe)")
        finally:
            page.unroute(cut)
        app.reload()
        app.wait_loaded()
        box(page).wait_for(timeout=LIMIT_S * 1000)    # asked at the next start, once the cloud library can be read
        page.keyboard.press("Escape")
    test("HOLD-007", "the cloud library can't be read at an empty start: held without a box (SYNC-19), asked at the next "
         "start", the_read_fails)

    def not_over_restore_your_data():
        page.evaluate("() => localStorage.setItem('readerwrangler-emergency-restore', JSON.stringify(Date.now()))")
        app.reload()
        app.wait_loaded()
        page.get_by_role("dialog", name="Restore your data").wait_for(timeout=LIMIT_S * 1000)
        app.caught_up()
        check(box(page).count() == 0, "the hold's box stacked on 'Restore your data'")
        page.keyboard.press("Escape")
        page.evaluate("() => localStorage.removeItem('readerwrangler-emergency-restore')")
    test("HOLD-008", "after the emergency reset, \"Restore your data\" is the choice — the hold's box doesn't stack on it",
         not_over_restore_your_data)

done()
