# Screen test: the cloud library's Complete Copy is built by the one writer — from what storage holds — and the phone
# reads it back as the same organization.
# tags: relay, backup, restore, sync, tier 2
# covers: readerwrangler.js, backupWriter.js, relay-client.js, mobile.js, uiHelpers.js, storage.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python; it starts its own local relay)
#
# TODO #206 "One backup writer: Save Backup and the cloud copy built by the same code" (sprint 16 — plan-206.md step E):
# the Complete Copy had its own builder (buildDeviceStatePayload, from the screen) and already differed from Save Backup's
# file. Now both are backupWriter.js buildBackup over readStoredLibrary(); the cloud copy adds only what it needs (forCloud:
# the organization's own savedAt, no key, never the demo, complete only). The round trip (the task's item 6): a change sent
# and fed to the phone's own reading (mobile.js restoreOrganization) gives the same folders and Book Lists; after a Restore
# the copy holds what the Restore applied, with a fresh time. And (Ron, 2026-12-24, decided item 2) a Restore whose send
# fails says so — never "synced to the cloud" — and is tried again when the tab is left. A copy the writer refuses (a part
# of the library couldn't be read) is a failed send, logged (SYNC-04) and tried again — never an unhandled error.
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import AFTER_CHECK, APP_TIMEOUT_MS, FIXTURE, LEAVE_JS, LIMIT_S, TOGGLE_FOLDER_JS, App   # noqa: E402

# every Complete Copy the page sends, as sent; `fail` makes the next sends fail (as the relay refusing them would)
RECORD_JS = """() => {
    window._copies = []; window._failSends = false;
    const put = window.RWRelay.putDeviceState;
    window.RWRelay.putDeviceState = function (json) {
        if (window._failSends) return Promise.reject(Object.assign(new Error('the relay refused (screen test)'), { status: 500 }));
        window._copies.push(JSON.parse(json));
        return put.apply(this, arguments);
    };
}"""
VIEW_SETTINGS = ['selectedFolderId', 'explorerView', 'explorerSort', 'explorerCoverCols', 'leftPaneWidth',
                 'folderSortSettings', 'folderListSort', 'visibleColumns', 'columnWidths', 'columnOrder', 'explorerGroupOn',
                 'sectionsCollapsed']
SAVED = "() => JSON.parse(localStorage.getItem('readerwrangler-state'))"


def shape(folders):
    return sorted([f["id"], f["name"], f.get("parentId"), sorted(f.get("bookIds") or [])] for f in folders)


with App(relay=True) as app:
    page = app.page
    page.evaluate(RECORD_JS)
    copies = lambda: page.evaluate("() => window._copies")   # noqa: E731

    def after_a_restore():
        before = page.evaluate("Date.now()")
        n0 = len(app.console)
        text = app.restore(FIXTURE)
        check("23 books restored and synced to the cloud." in text, f"the receipt: {text!r}")
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
        c = copies()
        check(len(c) == 1, f"{len(c)} copies sent by the Restore, should be 1")
        if not c:
            return
        c = c[-1]
        check(c["schemaVersion"] == "3.0" and c["isBackup"] is True, f"the copy says {c.get('schemaVersion')!r}")
        check("relay" not in c and "demo" not in c, "the cloud copy holds a key or a demo mark")
        check(c["books"]["fetcherVersion"] == "device-state" and len(c["books"]["items"]) == 23, "the copy's books")
        check(c["organization"]["savedAt"] >= before, "the copy's time isn't the Restore's own, fresh one")
        with open(FIXTURE, encoding="utf-8") as f:
            restored = json.load(f)["organization"]
        check([f["id"] for f in c["organization"]["folders"]] == [f["id"] for f in restored["folders"]],
              "the copy doesn't hold the folders the Restore applied")
        check(len(c["organization"]["bookLists"]) == len(restored["bookLists"]), "the copy's Book Lists")
        check("hiddenInstances" not in c["organization"], "hiddenInstances is still sent")
    test("CLOUDCOPY-001", 'after a Restore the cloud copy is the one writer\'s: "3.0", what the Restore applied, a fresh '
         "time, no key", after_a_restore)

    sent = {}

    def a_change_sent():
        # (timed on purpose: the 5 s after a Restore are its own echo, never sent again — readerwrangler.js deviceStateSettle)
        page.wait_for_timeout(5500)
        c0 = len(copies())
        check(page.evaluate(TOGGLE_FOLDER_JS), "no folder with an open/closed arrow on screen — the test needs one")
        app.caught_up()
        saved = page.evaluate(SAVED)       # what the change saved — what the copy is built from (later saves may follow)
        page.evaluate(LEAVE_JS)
        app.until(lambda: len(copies()) > c0)
        c = copies()[-1]
        sent["copy"], sent["saved"] = c, saved
        check(c["organization"]["savedAt"] == saved["savedAt"],
              f"the copy's time isn't the saved organization's own: {c['organization']['savedAt']} vs {saved['savedAt']} "
              f"(now {page.evaluate('Date.now()')}, {len(copies()) - c0} sent)")
        check(shape(c["organization"]["folders"]) == shape(saved["organization"]["folders"]),
              "the copy's folders aren't the saved ones")
        check(sorted(c["organization"]["explorerSettings"]) == sorted(VIEW_SETTINGS),
              f"not all 12 view settings: {sorted(c['organization']['explorerSettings'])}")
        check("relay" not in c, "the cloud copy holds a key")
    test("CLOUDCOPY-002", "a change is sent as the one writer's copy: the saved organization, its own time, all 12 view "
         "settings, no key", a_change_sent)

    def the_phone_reads_it():
        ctx = app.browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        try:
            p = ctx.new_page()
            p.goto(f"http://localhost:{app.port}/readerwrangler.html", timeout=APP_TIMEOUT_MS)
            p.wait_for_function("() => typeof restoreOrganization === 'function'", timeout=APP_TIMEOUT_MS)
            c = sent["copy"]
            ids = [x["asin"] for x in c["books"]["items"]]
            phone = p.evaluate("""([org, ids, at]) => { restoreOrganization(org, ids, at);
                return JSON.parse(localStorage.getItem('readerwrangler-state')); }""",
                               [c["organization"], ids, c["organization"]["savedAt"]])
            here = sent["saved"]["organization"]
            check(shape(phone["organization"]["folders"]) == shape(here["folders"]),
                  "the phone's folders aren't the desktop's")
            check(sorted([b["id"], sorted(b["bookIds"])] for b in phone["organization"]["bookLists"])
                  == sorted([b["id"], sorted(b["bookIds"])] for b in here["bookLists"]), "the phone's Book Lists")
            check(phone["savedAt"] == c["organization"]["savedAt"], "the phone isn't stamped with the copy's own time")
        finally:
            ctx.close()
    test("CLOUDCOPY-003", "the phone's own reading of that copy gives the same folders and Book Lists (the round trip)",
         the_phone_reads_it)

    def a_failed_send_says_so():
        page.evaluate("() => { window._failSends = true; }")
        n0 = len(app.console)
        text = app.restore(FIXTURE)
        check("synced to the cloud" not in text, f"a Restore whose send failed says it synced: {text!r}")
        check(("23 books restored. Sending them to the cloud didn't work — it's tried again at your next "
                              "change, or when you leave this tab.") in text, f"the receipt: {text!r}")
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
        check(app.heard(r"^warning · SYNC-08 · ", since=n0), "no SYNC-08 warning for the failed send")
        # tried again when the tab is left
        page.evaluate("() => { window._failSends = false; }")
        c0 = len(copies())
        page.evaluate(LEAVE_JS)
        app.until(lambda: len(copies()) > c0)
        check(len(copies()) > c0, "the failed send wasn't tried again when the tab was left")
    test("CLOUDCOPY-004", "a Restore whose send fails says so — never \"synced to the cloud\" — and the copy is sent when "
         "the tab is left (Ron, 2026-12-24)", a_failed_send_says_so)

    def refused_copy_is_a_failed_send():
        # the saved view settings unreadable: the writer refuses an incomplete Complete Copy — a failed send, logged and
        # tried again, never an unhandled error (plan-206 risk 3)
        page.wait_for_timeout(5500)   # timed on purpose: past a Restore's echo window (as CLOUDCOPY-002)
        page.evaluate("() => localStorage.setItem('readerwrangler-explorer', '{damaged')")
        c0 = len(copies())
        n0 = len(app.console)
        check(page.evaluate(TOGGLE_FOLDER_JS), "no folder arrow to click")
        page.evaluate(LEAVE_JS)
        app.wait_console(r"^warning · SYNC-04 · Couldn't send your organization .*The backup writer refused: the Complete "
                         r"Copy must be complete — missing: explorerSettings", LIMIT_S, since=n0)
        check(len(copies()) == c0, "an incomplete copy was sent")
        check(not app.crashes, f"an unhandled error: {app.crashes}")
    test("CLOUDCOPY-005", "a copy the writer refuses (a part unreadable) is a failed send — SYNC-04, nothing sent, no "
         "unhandled error", refused_copy_is_a_failed_send)

    # 7.40.0 (TODO #044, its light; Ron, 2026-12-29, "Restore, made whole" decided item 5): the bottom bar's tower is amber
    # while a change waits to be sent (it was red), red only when sending failed, green once every change has reached the
    # cloud library — with true words on hover (it said "All changes synced to mobile"); a click says which, when the cloud
    # library's copy was last saved, and offers Restore from Relay….
    LIGHT = "() => { const l = document.querySelector('.sync-indicator'); return l && [l.dataset.cloudLight, l.title, " \
            "l.querySelector('img').getAttribute('src')]; }"

    def the_light():
        page.evaluate("() => localStorage.setItem('readerwrangler-explorer', '{}')")   # (CLOUDCOPY-005's damage mended)
        n0 = len(app.console)
        app.restore(FIXTURE)                      # (sent: green)
        app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)
        state, title, icon = page.evaluate(LIGHT)
        check(state == "synced" and title == "Every change has reached your cloud library" and icon.endswith("green.svg"),
              f"after a send: {state}, {title!r}, {icon}")
        page.wait_for_timeout(5500)               # timed on purpose: the Restore's own 5 s echo window, never marked
        check(page.evaluate(TOGGLE_FOLDER_JS), "no folder arrow to click")
        app.caught_up()
        state, title, icon = page.evaluate(LIGHT)
        check(state == "waiting" and icon.endswith("amber.svg") and title.startswith("Changes are waiting to be sent"),
              f"a change waiting: {state}, {title!r}, {icon} (it was red)")
        page.evaluate("() => { window._failSends = true; }")
        page.evaluate(LEAVE_JS)
        app.until(lambda: page.evaluate(LIGHT)[0] == "failed")
        state, title, icon = page.evaluate(LIGHT)
        check(state == "failed" and icon.endswith("red.svg") and title.startswith("Sending to your cloud library didn't work"),
              f"a failed send: {state}, {title!r}, {icon}")
        # a click says which, when the copy was last saved, and offers Restore from Relay…
        app.click_reachable(page.locator(".sync-indicator"))
        w = page.get_by_role("dialog", name="Your cloud library")
        w.wait_for(timeout=LIMIT_S * 1000)
        app.until(lambda: "as of" in w.inner_text())
        text = w.inner_text()
        check("Sending to your cloud library didn't work" in text and "Your cloud library, as of today" in text, text)
        names = [x.strip() for x in w.get_by_role("button").all_inner_texts() if x.strip() not in ("×", "✕", "")]
        check(names == ["Relay Setup…", "Restore from Relay…"], f"its buttons: {names}")
        w.get_by_role("button", name="Restore from Relay…").click()
        page.get_by_role("heading", name="Restore your cloud library?").wait_for(timeout=LIMIT_S * 1000)
        page.get_by_role("button", name="Cancel", exact=True).click()
        page.evaluate("() => { window._failSends = false; }")
        page.evaluate(LEAVE_JS)
        app.until(lambda: page.evaluate(LIGHT)[0] == "synced")
        check(page.evaluate(LIGHT)[0] == "synced", f"green again after a send that worked: {page.evaluate(LIGHT)}")
    test("CLOUDCOPY-007", "the cloud light: green when sent, amber while a change waits (it was red), red only when the "
         "send failed — true words on hover; a click says which and offers Restore from Relay…", the_light)

    test("CLOUDCOPY-006", "no unexpected console messages (the failed sends' SYNC-08 / SYNC-04 and the damaged setting's "
         "STORE-13 excepted)",
         lambda: check(not [x for x in app.unexpected_console() if not any(c in x for c in ("SYNC-08", "SYNC-04", "STORE-13"))],
                       [x for x in app.unexpected_console() if not any(c in x for c in ("SYNC-08", "SYNC-04", "STORE-13"))]))

done()
