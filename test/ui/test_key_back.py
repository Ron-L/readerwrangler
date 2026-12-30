# Screen test: the Cloud Sync Key comes back first — after a browser deleted everything, the empty screen asks, and the
# bookmarklet, clicked on the (empty) ReaderWrangler page, hands its key to the app, which asks before keeping it.
# tags: relay, bookmarklet, restore, tier 2
# covers: readerwrangler.js, bookmarklet-nav-hub.js, relay-client.js
# Run: py tools/run_tests.py --tier 2     (or directly with the venv's Python; it starts its own local relay)
#
# 7.40.0 (TODO #044 "Restore from Cloud Sync", its item 7 — Ron, 2026-11-24; plan-restore-whole.md step 6, §4d). A browser
# that deletes a site's data to free space deletes the key with the library; the bookmarklet still holds it. A page can't
# see bookmarks, so the empty screen asks ("Used ReaderWrangler before? If you have its bookmarklet, click it now…") and
# offers a backup file's key as a button. The bookmarklet's menu (v2.4.0), run on our page, hands the key to the app's one
# receiving function: one box, the choices inside — [Not now] keeps nothing, [Just the key] keeps it, [Restore] keeps it
# and restores from the cloud library. Never adopted silently; never through the address bar. A bookmarklet of another copy
# (a LOCAL one here) says so and hands nothing; a page with a key already shows the usual menu.
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import AFTER_CHECK, FIXTURE, LIMIT_S, ROOT, TEST_CHANNEL, TEST_PASSPHRASE, App   # noqa: E402

HUB = open(os.path.join(ROOT, "bookmarklet-nav-hub.js"), encoding="utf-8").read()
KEY = "() => localStorage.getItem('readerwrangler-relay')"
FOLDER_NAMES = r"() => (window.folders || []).filter(f => f.id !== '__inbox__').map(f => f.name).sort()"
with open(FIXTURE, encoding="utf-8") as f:
    FIX = json.load(f)
FIX_FOLDERS = sorted(x["name"] for x in FIX["organization"]["folders"] if x["id"] != "__inbox__")
FOUND = ("Found your Cloud Sync Key in your bookmarklet (support code …888888). Restore your library from Cloud Sync — "
         "books, folders, tags and notes, last saved today?")


def bookmarklet(p, env="PROD"):
    """One click of the bookmarklet on page `p`, as its link does it: its target and its key on the page, then the menu
    script (the file itself — the site's copy is never fetched)."""
    p.evaluate("""([env, ch, pp]) => { const d = document.getElementById('readerwrangler-nav-dialog'); if (d) d.remove();
        window._READERWRANGLER_TARGET_ENV = env; window._RW_RELAY_CHANNEL = ch; window._RW_RELAY_PASSPHRASE = pp; }""",
               [env, TEST_CHANNEL, TEST_PASSPHRASE])
    p.add_script_tag(content=HUB)


def offline_site(p):
    """The menu's logo comes from readerwrangler.com: refused here (it has its own stand-in)."""
    p.route(lambda u: "readerwrangler.com" in u, lambda r: r.abort())


with App(relay=True) as app:
    page = app.page
    offline_site(page)
    n0 = len(app.console)
    SENT = "synced to the cloud" in app.restore(FIXTURE)     # the cloud library now holds this library
    app.wait_console(AFTER_CHECK, LIMIT_S, since=n0)

    def no_key_computer():
        ctx, p, log = app.second_computer(channel=None)
        offline_site(p)
        app.wait_loaded(p)
        return ctx, p

    def the_empty_screen_asks():
        check(SENT, "the setup's Restore didn't send the Complete Copy")
        ctx, p = no_key_computer()
        try:
            block = p.locator("[data-key-back]")
            check(block.count() == 1, "the empty screen doesn't ask about the key")
            text = block.inner_text() if block.count() else ""
            check("Used ReaderWrangler before? If you have its bookmarklet, click it now — it can bring back your Cloud Sync Key."
                  in text, "its words: " + text)
            check("A backup file made since your key was created brings it back too:" in text, "its words: " + text)
            check(block.get_by_role("button", name="Load credentials from backup file…").count() == 1,
                  "a backup file's key isn't offered as a button")
        finally:
            ctx.close()
        check(page.locator("[data-key-back]").count() == 0, "a browser with a key is asked for it")
    test("KEY-001", "with no key, the empty screen asks for the bookmarklet and offers a backup file's key (a button); "
         "with a key, it doesn't", the_empty_screen_asks)

    def not_now_keeps_nothing():
        ctx, p = no_key_computer()
        try:
            bookmarklet(p)
            box = p.get_by_role("dialog", name="Cloud Sync Key found")
            box.wait_for(timeout=LIMIT_S * 1000)
            check(FOUND in box.inner_text(), "the box's words: " + box.inner_text())
            check(p.locator("#readerwrangler-nav-dialog").count() == 0, "the bookmarklet's menu was shown too")
            names = [x.strip() for x in box.get_by_role("button").all_inner_texts() if x.strip() not in ("×", "✕", "")]
            check(names == ["Not now", "Just the key", "Restore"], f"its buttons: {names}")
            box.get_by_role("button", name="Not now").click()
            box.wait_for(state="detached", timeout=LIMIT_S * 1000)
            check(p.evaluate(KEY) is None, "Not now kept the key")
            check(not p.evaluate("() => window.RWRelay.isConfigured()"), "the key is still in use after Not now")
        finally:
            ctx.close()
    test("KEY-002", "the bookmarklet on an empty page with no key: no menu, one box with the support code and the copy's "
         "date; Not now keeps nothing", not_now_keeps_nothing)

    def just_the_key():
        ctx, p = no_key_computer()
        try:
            bookmarklet(p)
            box = p.get_by_role("dialog", name="Cloud Sync Key found")
            box.wait_for(timeout=LIMIT_S * 1000)
            box.get_by_role("button", name="Just the key").click()
            p.wait_for_function(f"{KEY} !== null", timeout=LIMIT_S * 1000)
            check(json.loads(p.evaluate(KEY)) == {"channelId": TEST_CHANNEL, "passphrase": TEST_PASSPHRASE}, "the key kept")
            # an empty library, a key, a copy in the cloud: the hold's question
            p.get_by_role("dialog", name="Bring your library back?").wait_for(timeout=LIMIT_S * 1000)
        finally:
            ctx.close()
    test("KEY-003", "Just the key keeps it — and the empty library with a copy in the cloud then asks to bring it back",
         just_the_key)

    def restore_with_it():
        ctx, p = no_key_computer()
        try:
            bookmarklet(p)
            box = p.get_by_role("dialog", name="Cloud Sync Key found")
            box.wait_for(timeout=LIMIT_S * 1000)
            box.get_by_role("button", name="Restore", exact=True).click()
            p.get_by_role("heading", name="Restore your cloud library?").wait_for(timeout=LIMIT_S * 1000)
            check(p.evaluate(KEY) is not None, "Restore didn't keep the key")
            p.get_by_role("button", name="Restore", exact=True).click()
            done_box = p.get_by_text("Library Restored", exact=True)
            done_box.wait_for(timeout=120_000)
            receipt = done_box.locator("xpath=ancestor::*[.//button][1]")
            check("23 books restored from your cloud library." in receipt.inner_text(), receipt.inner_text())
            receipt.get_by_role("button", name="OK").click()
            p.wait_for_function("() => (window.folders || []).length > 1", timeout=LIMIT_S * 1000)
            check(p.evaluate(FOLDER_NAMES) == FIX_FOLDERS, f"the folders: {p.evaluate(FOLDER_NAMES)}")
        finally:
            ctx.close()
    test("KEY-004", "Restore keeps the key and restores from the cloud library: the question, then the books and folders",
         restore_with_it)

    def another_copy_hands_nothing():
        ctx, p = no_key_computer()
        try:
            bookmarklet(p, "LOCAL")
            p.locator("#readerwrangler-nav-dialog").wait_for(timeout=LIMIT_S * 1000)
            line = p.locator("[data-rw-other-copy]")
            check(line.count() == 1 and "belongs to another copy of ReaderWrangler (LOCAL)" in line.inner_text(),
                  "the menu doesn't say it's another copy's bookmarklet")
            check(p.get_by_role("dialog", name="Cloud Sync Key found").count() == 0, "the app asked about another copy's key")
            check(p.evaluate(KEY) is None, "another copy's key was kept")
        finally:
            ctx.close()
    test("KEY-005", "a LOCAL bookmarklet on this copy: the menu says it belongs to another copy; nothing handed, nothing "
         "kept", another_copy_hands_nothing)

    def already_has_a_key():
        bookmarklet(page)
        page.locator("#readerwrangler-nav-dialog").wait_for(timeout=LIMIT_S * 1000)
        check(page.locator("[data-rw-in-app]").count() == 1, "the usual menu (with its notice) isn't shown")
        check(page.get_by_role("dialog", name="Cloud Sync Key found").count() == 0, "a browser with a key was asked")
        page.locator("#readerwrangler-nav-dialog button").first.click()      # its ✕
    test("KEY-006", "on a page that has its key, the bookmarklet shows its usual menu — nothing handed", already_has_a_key)

done()
