# Screen test: the TODO page shows every task in TODO.md, in the file's order and sections, and its changes write the
# file (#141, 2026-12-22 — the task's Decided item 10, its second test: "every task in TODO.md shown on the page").
# tags: backlog, tooling, tier 2
# covers: tools/todo_editor.py, tools/todo_editor_page.tmpl, tools/todo_file.py, test/todo_fixture.py
# Run: py tools/run_tests.py --id TODOPAGE-001     (or directly with the venv's Python)
#
# Hidden Chrome on a fixture copy in a temporary folder, the page's own server on a free port — never the real TODO.md,
# never a git command.
import os
import re
import socket
import sys
import tempfile
import threading
import time

for _k in [k for k in os.environ if k.startswith("GIT_")]:
    del os.environ[_k]
os.environ["RW_TODO_QUIET"] = "1"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from playwright.sync_api import sync_playwright   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "test"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import todo_editor as te   # noqa: E402
import todo_file as tf   # noqa: E402
from todo_fixture import fixture   # noqa: E402

FIXTURE = fixture()
DIR = tempfile.mkdtemp(prefix="rw-todo-page-")
PATH = os.path.join(DIR, "TODO.md")


def put(text):
    # An outside save, as VS Code makes one — retried while Windows says the page's program holds the file for a moment
    # (as a real editor's save is); the test is of the page, not of Windows' file sharing.
    for attempt in range(10):
        try:
            with open(PATH, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            return
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(0.2)


def read():
    # retried like put(): the page's program may be swapping the file in at that moment
    for attempt in range(10):
        try:
            with open(PATH, encoding="utf-8", newline="") as f:
                return f.read()
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(0.2)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_for(cond, what, seconds=8):
    end = time.time() + seconds
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.1)
    check(False, f"waited {seconds} s for: {what}")
    return False


put(FIXTURE)
PORT = free_port()
server = te.start(PATH, PORT)
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{PORT}/"


def on_screen(page):
    """[(section, id, level)] of every task on the page, in screen order."""
    return page.evaluate("""() => [...document.querySelectorAll('[data-id]')].map(e => [
        e.closest('.section').dataset.name, e.dataset.id, e.classList.contains('item') ? 4 : 3])""")


def in_file():
    t = tf.parse(read())
    return [[tf.section_name(s), x.id, x.level] for s in t.sections for c in s.children for x in [c, *c.children]]


with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 4000})   # tall: a drag never has to scroll the page
    page.goto(URL)
    page.wait_for_selector("[data-id]")

    def every_task():
        check(on_screen(page) == in_file(), f"every task, in the file's order and sections:\n{on_screen(page)}\n{in_file()}")
        names = page.eval_on_selector_all(".section", "s => s.map(x => x.dataset.name)")
        check(names == ["Current sprint", "Before launch", "Someday", "Backlog"], f"every section, Backlog too: {names}")
        body = page.inner_text("#sections")
        check("Gate text." in body and "The sprint's opening line." in body and "New tasks wait here." in body,
              "each section's opening lines are shown")
        check(page.inner_text('[data-id="20261201-0001"] .tnum') == "#001", "numbers in three digits")
        # #156: the pace line — the launch (the current sprint + Before launch, open tasks) at the report's measured pace
        pace = page.inner_text("#pace")
        check("Run the backlog report to see the pace." in pace and "The launch (the current sprint and Before launch): 6 tasks"
              in pace, f"no pace file: the launch counted, and how to see the pace: {pace}")
        os.makedirs(os.path.join(DIR, "tools"), exist_ok=True)
        with open(os.path.join(DIR, "tools", "backlog-pace.json"), "w", encoding="utf-8") as f:
            f.write('{"measured": "2026-12-25", "since": "2026-10-14", "launch_done_per_week": 1.5, '
                    '"launch_came_per_week": 2.2, "fits_done_per_week": 1.5, "velocity": null, "sprints_logged": 1}')
        page.reload()
        page.wait_for_selector("[data-id]")
        pace = page.inner_text("#pace")
        check("6 tasks; on average since Oct 14, 1.5 a week get done and 2.2 a week come in." in pace
              and "Dec 25" in pace,
              f"with the report's file: the two rates and the day they were measured: {pace}")
        # No weeks figure until velocity is measured (Ron, 2026-12-28 — plan-156 decided item 6)
        check("week" not in pace.replace(" a week", ""), f"no weeks figure: {pace}")
        os.remove(os.path.join(DIR, "tools", "backlog-pace.json"))
    test("TODOPAGE-001", "every task in TODO.md is on the page, in the file's order and sections", every_task)

    def follows_the_file():
        put(read().replace("### Card D, no labels", "### Card D, renamed in VS Code"))
        ok = wait_for(lambda: "renamed in VS Code" in page.inner_text("#sections"), "the page shows the outside change", 4)
        check(ok, "a change on disk is on the page within ~3 s")
    test("TODOPAGE-002", "a change made to TODO.md elsewhere is on the page within seconds", follows_the_file)

    def changes_from_the_page():
        before = read()
        page.drag_and_drop('[data-id="20261201-0004"] .grip', '[data-id="20261201-0006"]',
                           target_position={"x": 30, "y": 4})
        wait_for(lambda: read() != before, "the drag reaches the file")
        t = tf.parse(read())
        check([c.id for c in t.section("Before launch").children] == ["20261201-0005", "20261201-0004", "20261201-0006"],
              "dragging Card B onto the top of Card D put it before D, in TODO.md")
        page.wait_for_function("() => document.querySelector('[data-id=\"20261201-0004\"]')"
                               ".closest('.section').dataset.name === 'Before launch'")
        colour = page.eval_on_selector('[data-id="20261201-0004"]', "e => getComputedStyle(e).borderLeftColor")
        other = page.eval_on_selector('[data-id="20261201-0005"]', "e => getComputedStyle(e).borderLeftColor")
        check(colour == other, "the moved card wears its new section's colour")
        before = read()
        page.click('[data-id="20261201-0004"] button[data-dir="up"]')
        wait_for(lambda: read() != before, "▲ reaches the file")
        check([c.id for c in tf.parse(read()).section("Before launch").children][0] == "20261201-0004", "▲ moved it up")
        before = read()
        page.check("#done-20261201-0006")
        wait_for(lambda: read() != before, "Done reaches the file")
        try:   # the file is written before the page redraws from the answer — wait for the redraw, not a fixed time
            page.wait_for_function("() => document.querySelector('[data-id=\"20261201-0006\"]')"
                                   ".classList.contains('isdone')", timeout=8000)
        except Exception:
            pass   # the check below says what's wrong
        struck = page.eval_on_selector('[data-id="20261201-0006"]', "e => e.classList.contains('isdone')")
        check("### ✅ Card D" in read() and struck,
              "Done: ✅ in TODO.md, struck through on the page")
        page.select_option("#kind-20261201-0006", "Upkeep")
        wait_for(lambda: "kind=Upkeep" in read(), "the kind reaches the file")
        before = read()
        page.click("#undo")
        wait_for(lambda: read() != before, "Undo reaches the file")
        check("kind=Upkeep" not in read() and "### ✅ Card D" in read(), "Undo took back the last change only")
        # the file changes before the page redraws from Undo's answer — wait for the redraw, or the next click can land
        # on a card that's about to be replaced (the 7.37.0 release run, under full load)
        page.wait_for_function("() => document.querySelector('#kind-20261201-0006').value !== 'Upkeep'", timeout=15000)
        page.check("#done-20261201-0001")        # Card A still has open sub-tasks: refused, said on the page
        page.wait_for_selector("#refusal:not([hidden])")
        check("Tick its sub-tasks first" in page.inner_text("#refusal") and "### Card A" in read(),
              f"a refused change is said on the page, and the file is untouched: {page.inner_text('#refusal')}")
    test("TODOPAGE-003", "dragging, ▲, Done, a menu and Undo write TODO.md; a refused change is said", changes_from_the_page)

    def remembers_hidden_sections():
        page.click("#chips button:has-text('Someday')")
        check(page.eval_on_selector('.section[data-name="Someday"]', "e => e.classList.contains('hidden')"), "Someday hidden")
        page.reload()
        page.wait_for_selector("[data-id]")
        check(page.eval_on_selector('.section[data-name="Someday"]', "e => e.classList.contains('hidden')"),
              "still hidden after a reload — the page remembers")
        page.click("#chips button:has-text('Someday')")
    test("TODOPAGE-004", "every section has its filter button; the page remembers which are hidden", remembers_hidden_sections)

    def commit_box():
        page.click("#commit")
        page.wait_for_function("() => document.getElementById('commit-message').value.length > 0")
        msg = page.input_value("#commit-message")
        check(msg.startswith("TODO, from the TODO page:") and 'Done: "Card D' in msg, f"the message, from the page's changes: {msg!r}")
        page.click("#commit-cancel")
        check(not page.eval_on_selector("#commit-box", "d => d.open"), "Cancel closes the box, nothing done")
    test("TODOPAGE-005", "Commit… opens the message written from the page's own changes; Cancel does nothing", commit_box)

    def read_only_when_unreadable():
        bad = read().replace("#### Sub A2", "##### Sub A2")
        put(bad)
        page.wait_for_selector("#problem:not([hidden])", timeout=6000)
        line = bad.split("\n").index("##### Sub A2") + 1
        check(f"line {line}" in page.inner_text("#problem"), f"the line to fix is named: {page.inner_text('#problem')}")
        check(page.eval_on_selector_all("[data-id]", "e => e.length") == 0 and page.is_disabled("#commit"),
              "nothing on the page can change the file")
        put(FIXTURE)
        page.wait_for_selector("#problem", state="hidden", timeout=6000)
        check(on_screen(page) == in_file(), "fixed on disk: the page is back")
    test("TODOPAGE-006", "a file it can't read: the line named, the page changes nothing", read_only_when_unreadable)

    def quick_changes_all_land():
        # 2026-12-24 (the 7.37.0 release run, then three copies at once): a change made while the last was still being
        # saved was silently DROPPED — the box showed ticked, the file didn't change, nothing said so. Two changes in the
        # same instant must both reach the file, in order.
        page.reload()
        page.wait_for_selector('[data-id="20261201-0005"]')
        page.evaluate("""() => { const set = (id, v) => { const s = document.querySelector(id); s.value = v;
                                                           s.dispatchEvent(new Event('change', {bubbles: true})); };
                                 set('#kind-20261201-0005', 'Feature'); set('#group-20261201-0005', 'Organizing'); }""")
        line = lambda: (re.search(r"<!-- id 20261201-0005 -->\n(<!-- review #005 [^\n]*)", read()) or [None, ""])[1]   # noqa: E731
        wait_for(lambda: "group=Organizing" in line(), "the second change reaches the file")
        check("kind=Feature" in line(), f"the first change landed too: {line()}")
    test("TODOPAGE-007", "two changes made in the same instant both reach the file — none silently dropped",
         quick_changes_all_land)

    def collapse_in_the_toolbar():
        # 2026-12-29 (Ron): he looked for Collapse all in the toolbar along the top, didn't find it (it sat alone in the
        # window's bottom-left corner) and pressed the move buttons by accident. Both now sit in the toolbar.
        page.reload()
        page.wait_for_selector('[data-id="20261201-0005"]')
        for bid in ("collapse-all", "expand-all"):
            check(page.locator(f".toolbar #{bid}").count() == 1, f"#{bid} isn't in the toolbar along the top")
        page.locator(".toolbar #collapse-all").click()
        cards = page.locator(".task")
        wait_for(lambda: cards.count() > 0 and page.locator(".task.collapsed").count() == cards.count(),
                 "every card folds to its title")
        page.locator(".toolbar #expand-all").click()
        wait_for(lambda: page.locator(".task.collapsed").count() == 0, "every card opens again")
    test("TODOPAGE-008", "Collapse all and Expand all sit in the toolbar along the top, and fold and open every card",
         collapse_in_the_toolbar)

    def toolbar_groups():
        # 2026-12-29 (Ron: "maybe color code those toolbar buttons by group?" — agreed: the section buttons in their
        # section's own colour; the other groups set apart by dividers, not more colours)
        page.reload()
        page.wait_for_selector('[data-id="20261201-0005"]')
        pairs = page.evaluate("""() => [...document.querySelectorAll('#chips .schip')].map(c => {
            const sec = document.querySelector('.section[data-name="' + c.textContent + '"] .section-head');
            return [c.textContent, getComputedStyle(c).borderTopColor, sec ? getComputedStyle(sec).borderLeftColor : null]; })""")
        check(pairs, "no section buttons")
        for name, chip, head in pairs:
            check(head is not None and chip == head, f"the {name} button isn't in its section's colour: {chip} vs {head}")
        check(page.locator(".toolbar .tsep").count() == 3, "the toolbar's four groups aren't set apart by three dividers")
    test("TODOPAGE-009", "each section button wears its section's colour; dividers set the toolbar's groups apart",
         toolbar_groups)

    browser.close()

server.shutdown()
server.server_close()
done()
