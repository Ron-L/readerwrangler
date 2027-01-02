# Screen test: everything a person reads is readable in all four themes — each surface in the catalogue
# (test/ui/surfaces.py) opened in Light, Dark, High-contrast light and High-contrast dark, every piece of text in it measured
# against what's really behind it (rw.App.readings: 4.5:1, or 3:1 for large text).
# tags: theme, menus, tier 2
# covers: readerwrangler.js, readerwrangler.css, test/ui/surfaces.py, index.html, features.html, tutorials.html, security.html, changelog.html, reset.html, dist/tailwind.css
# shards: 10
# Run: py tools/run_tests.py --id READ-001     (or --tier 2; or directly with the venv's Python)
#
# TODO "Every window, menu and panel readable in all four themes" (Ron, 2026-12-07): in Dark, the book's right-click menu
# showed black text on navy — measured 1.44 (readable needs 4.5) — and nothing but the waiting-books strip had ever been
# measured. Decided: a test that opens every surface in every theme and measures; the catalogue fails when a surface
# exists in the code with no entry (test/test_surfaces_listed.py). Phase 1 (7.35.0): every menu. Phase 2 (sprint 16,
# 7.38.0): every window (<Dialog>), the old-style boxes, the other popups, the notes (toasts) and the site pages. This file
# takes each new kind in unchanged. Written to fail before the fix.
#
# What state: each surface as it opens (a menu's item under the pointer then is hovered, and a sub-menu's item while its
# sub-menu shows); READ-007 then points at every item of every menu, one by one (the hover colours, Q-057).
# Edges (Ron, 2026-12-25: in High-contrast dark "the dialog box outline is indistinguishable from the background"): every
# window, box, menu and popup must show where it ends — its border or its fill 3:1 against what's beside it (WCAG 1.4.11;
# rw.App.edge). Notes and site pages have no edge to measure.
# What counts: every visible piece of text, a field's typed words and its hint. Not counted: greyed-out items (WCAG sets
# them no minimum — their readings are in the table all the same), text only of emoji (drawn in their own colours), and
# text over a picture or gradient (no single colour to measure) — those are listed as the by-eye list, never as passed.
# Every reading is written to a table in the screenshots folder (its path is printed) — the before / after for a report.
# RW_READ_SHOTS=<folder>[,<suffix>]: also a screenshot of each surface in each theme (name-theme-suffix.png) — Ron judges
# colours by eye.
# Cells: one per theme and group of surfaces (menus READ-001–004; windows and boxes READ-008–011; popups and notes
# READ-012–015; site pages READ-016–019; the phone READ-024–027; the windows and start screens that need a state of their
# own READ-028–031 — sprint 16's second half), listed by --list-cells, which starts nothing; RW_CELLS=READ-002 runs one
# alone.
# READ-005 and READ-006 run in every process; READ-007 (every menu item pointed at) is a cell of its own per theme
# (READ-020–023).
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import ARTIFACTS, FIXTURE, App   # noqa: E402
import surfaces                          # noqa: E402

THEMES = [("light", "Light"), ("dark", "Dark"), ("hc-light", "High-contrast light"), ("hc-dark", "High-contrast dark")]
GROUPS = [("menus", 1, "every menu, as it opens,"), ("windows", 8, "every window and old-style box"),
          ("popups", 12, "every other popup and each kind of note"), ("pages", 16, "every site page"),
          # sprint 16's second half (Ron, 2026-12-28 — #138 closes whole): the phone's screens, and the windows and start
          # screens that need a browser of their own set up for them
          ("phone", 24, "every screen and popup of the phone (the compact view)"),
          ("states", 28, "every window and start screen that needs a state of its own")]
HOVER_FIRST = 20        # READ-020–023: every menu item pointed at, one theme each
KNOWN_LABELS = {s.label for s in surfaces.CATALOGUE}
LIST_CELLS = "--list-cells" in sys.argv
ONLY = [x.strip() for x in os.environ.get("RW_CELLS", "").split(",") if x.strip()]
CELLS = [(f"READ-{first + t:03d}", group, theme, name, words)
         for group, first, words in GROUPS for t, (theme, name) in enumerate(THEMES)]
CELLS += [(f"READ-{HOVER_FIRST + t:03d}", "hover", theme, name, "every menu item, pointed at,")
          for t, (theme, name) in enumerate(THEMES)]
if LIST_CELLS:
    for c in CELLS:
        print(c[0])
    sys.exit(0)
CELLS = [c for c in CELLS if not ONLY or c[0] in ONLY]
TABLE = os.path.join(ARTIFACTS, "readable-readings" + ("-" + "-".join(c[0] for c in CELLS) if ONLY else "") + ".txt")
SHOTS = os.environ.get("RW_READ_SHOTS", "")
SHOTS_DIR, _, SHOTS_SUFFIX = SHOTS.partition(",")


def slug(text):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", text.lower())).strip("-")[:70]


with App() as app:
    page = app.page
    check("23 books restored" in app.restore(FIXTURE), "the fixture didn't restore")
    table, by_eye, unlisted = [], [], set()

    ctx = surfaces.Ctx(app, FIXTURE)

    def close_all(problems=None, theme=None):
        """Esc until nothing is open. With `problems`: a surface left open (or a step that fails while closing) is noted
        there and the page reloaded in `theme`, so the next surfaces are still measured — one stuck surface used to end
        the whole cell (2026-12-25: High-contrast light's popups after the search box were never measured)."""
        try:
            left = surfaces.close_all(app)
            why = None if left == 0 else f"Esc didn't close everything: {left} still open"
        except Exception as e:      # noqa: BLE001
            why = f"closing it failed — {str(e).splitlines()[0][:160]}"
        if why is None:
            return
        if problems is None:
            check(False, why)
        problems.append(why)
        set_theme(theme)

    EDGE_NEED = 3       # WCAG 1.4.11: a non-text boundary, 3:1 against what's beside it

    def worst(rs):
        counted = [r for r in rs if not r["exempt"] and not r["unmeasurable"]]
        return min(counted, key=lambda r: r["ratio"] / r["need"]) if counted else None

    def say(r):
        return f"{r['ratio']:.2f} (needs {r['need']:g}) — \"{r['text']}\" {r['fg']} on {r['bg']} [{r['where']}]"

    def set_theme(theme):
        # (the view the test tab never chose stays unchosen — the full view: a mouse on a wide screen)
        page.evaluate(f"() => {{ localStorage.setItem('readerwrangler-theme', '{theme}'); "
                      f"localStorage.removeItem('readerwrangler-view'); }}")
        app.reload()
        app.wait_loaded()

    # Ron reviews the screenshots by eye (2026-12-27): a red oval, with room inside it, round the thing measured — the same
    # in the before and the after picture. Drawn over the page just for the picture, then taken away.
    OVAL_JS = """(el) => {
        const r = el.getBoundingClientRect();
        const w = r.width * 1.42 + 28, h = r.height * 1.42 + 28;
        const o = document.createElement('div');
        o.id = 'rw-test-oval';
        Object.assign(o.style, { position: 'fixed', left: (r.left + r.width / 2 - w / 2) + 'px',
            top: (r.top + r.height / 2 - h / 2) + 'px', width: w + 'px', height: h + 'px', border: '3px solid #e00000',
            borderRadius: '50%', pointerEvents: 'none', zIndex: 2147483647, boxSizing: 'border-box' });
        document.body.appendChild(o);
    }"""

    def oval_on(target):
        target.evaluate(OVAL_JS)

    def oval_off(pg):
        pg.evaluate("() => document.getElementById('rw-test-oval')?.remove()")

    def shoot(s, theme, where):
        if not SHOTS_DIR:
            return
        os.makedirs(SHOTS_DIR, exist_ok=True)
        name = f"{slug(s.name)}-{theme}" + (f"-{SHOTS_SUFFIX}" if SHOTS_SUFFIX else "") + ".png"
        # the thing of interest: the surface itself; on the main screen, the folder chosen; a site page has none
        target = (where.page.locator(".rw-selected, [data-left-pane] [data-folder-id='f-saga']").first
                  if s.kind == "screen" else None if s.kind in ("page", "start") or (s.kind == "phone" and not s.edge)
                  else where)
        try:
            if target is not None:
                oval_on(target)
            where.page.screenshot(path=os.path.join(SHOTS_DIR, name))
        finally:
            oval_off(where.page)

    def every_surface_readable(group, theme, theme_name):
        set_theme(theme)
        problems = []
        for s in [s for s in surfaces.CATALOGUE if s.group == group]:
            ed, sts = None, []
            try:
                m = surfaces.open_surface(app, ctx, s)
                rs = app.readings(m)
                ed = app.edge(m) if s.edge else None
                sts = app.states(m)
                shoot(s, theme, m)      # after measuring: the picture's oval is drawn over the page
                for lb in page.evaluate("() => [...document.querySelectorAll('[role=menu]')].map(m => "
                                        "m.getAttribute('aria-label'))"):
                    if lb not in KNOWN_LABELS:
                        unlisted.add(f"{lb!r} (seen open with {s.name})")
            except Exception as e:      # noqa: BLE001 — one surface that won't open is reported, the rest still measured
                problems.append(f"{s.name}: couldn't open or measure it — {str(e).splitlines()[0][:200]}")
                # 2027-01-01 - the failing step may be in a second browser (the states of their own): show THAT one —
                # its screenshot and console — not only the test tab's (surfaces.side_evidence; SIDE-001)
                problems += [f"    {ln}" for ln in surfaces.side_evidence(ctx, f"{theme_name}-{s.name}")]
                rs = None
            try:
                if s.after:
                    s.after(app, ctx)
            except Exception as e:      # noqa: BLE001
                problems.append(f"{s.name}: couldn't close it — {str(e).splitlines()[0][:200]}")
            close_all(problems, theme)
            if rs is None:
                continue
            if not rs:
                problems.append(f"{s.name}: no text found in it to measure")
                continue
            w = worst(rs)
            bad = [r for r in rs if not r["exempt"] and not r["unmeasurable"] and r["ratio"] < r["need"]]
            off = [r for r in rs if r["exempt"]]
            edge_words = (f"edge {ed['ratio']:.2f} ({ed['side']}: {ed['edge']} / fill {ed['fill']} beside {ed['outside']})"
                          if ed else "")
            table.append(f"{theme_name:<20} {s.name:<60} worst {say(w) if w else '(nothing measurable)'}"
                         + (f"   | greyed-out, worst {min(r['ratio'] for r in off if r['ratio'] is not None):.2f}"
                            if any(r["ratio"] is not None for r in off) else "")
                         + (f"   | {len(bad)} of {len(rs)} hard to read" if bad else "")
                         + (f"   | {edge_words}" if ed else ""))
            by_eye.extend(f"{theme_name} · {s.name}: \"{r['text']}\" — {r['unmeasurable']}" for r in rs if r["unmeasurable"])
            if bad:
                problems.append(f"{s.name}: {len(bad)} of {len(rs)} hard to read, worst {say(w)}")
            if ed and ed["ratio"] < EDGE_NEED:
                problems.append(f"{s.name}: its edge can't be seen — {edge_words}, needs {EDGE_NEED}")
            marked = sum(1 for st in sts if st["kind"] == "chosen")
            if marked < s.chosen:
                problems.append(f"{s.name}: {s.chosen} item(s) chosen, but {marked} carry the chosen mark (.rw-selected) — "
                                "what's chosen must be told apart from the rest")
            for st in sts:
                said = (f"{st['kind']} \"{st['text']}\" {st['ratio']:.2f} ({st['what']} {st['ind']} beside {st['beside']}) "
                        f"[{st['where']}]")
                table.append(f"{theme_name:<20} {s.name:<60} STATE {said}")
                if st["ratio"] < EDGE_NEED:
                    problems.append(f"{s.name}: a {'chosen item' if st['kind'] == 'chosen' else 'chip'} that can't be "
                                    f"told apart — {said}, needs {EDGE_NEED}")
        ctx.close_sides()       # the side browsers this cell opened (the phone's, the states') — none outlives its cell
        table.extend(f"{theme_name:<20} PROBLEM {p}" for p in problems)     # the whole list (a failure shows its first few)
        check(not problems, f"{sum(1 for p in problems if not p.startswith('    '))} surface(s) in {theme_name}:\n"
              + "\n".join(problems))      # (the indented lines are a failure's evidence, not more surfaces)

    # READ-020–023 (#138 phase 2 item 2, Q-057: "quieter hovers, judged on sight"): every item of every menu, the pointer
    # on it — the hover colour behind red, blue and grey words. (An item that opens a sub-menu is skipped: pointing at it
    # opens the sub-menu, measured as its own entry.)
    ITEMS = ('[role="menuitem"], [role="menuitemcheckbox"], [role="menuitemradio"], :scope > button, '
             ':scope > div > button')

    def every_item_hovered(theme, theme_name):
        set_theme(theme)
        problems = []
        for s in [s for s in surfaces.CATALOGUE if s.group == "menus"]:
            try:
                m = surfaces.open_surface(app, ctx, s)
                items = m.locator(ITEMS)
                worst_one, faintest = None, None
                for k in range(items.count()):
                    it = items.nth(k)
                    if not it.is_visible() or it.is_disabled() or it.get_attribute("aria-disabled") == "true":
                        continue
                    if it.get_attribute("aria-haspopup") in ("true", "menu"):
                        continue
                    if "cursor-not-allowed" in (it.get_attribute("class") or ""):
                        continue        # greyed out: pointing at it shows nothing, on purpose
                    it.hover()
                    rs = [r for r in app.readings(it) if not r["exempt"] and not r["unmeasurable"]]
                    for r in rs:
                        if r["ratio"] < r["need"] and (worst_one is None or r["ratio"] < worst_one["ratio"]):
                            worst_one = r
                    # Ron, 2026-12-27: "hard to notice" — the item pointed at must stand out: 3:1 (WCAG 1.4.11). His third
                    # look the same day: the solid fill "too drastic!!!" — a quiet tint and a BAR down its side; the bar
                    # is what's measured (its fill doesn't count), the words still 4.5:1 on the tint (above)
                    st = app.state(it, marks_only=True) or {"ratio": 1.0, "what": "none", "ind": "-", "beside": "-"}
                    if st and (faintest is None or st["ratio"] < faintest["ratio"]):
                        faintest = {**st, "text": (it.inner_text() or "").strip().split("\n")[0][:30]}
                if worst_one:
                    problems.append(f"{s.name}: pointed at, worst {say(worst_one)}")
                    table.append(f"{theme_name:<20} {s.name + ' (each item pointed at)':<60} worst {say(worst_one)}")
                if faintest:
                    said = (f"\"{faintest['text']}\" {faintest['ratio']:.2f} ({faintest['what']} {faintest['ind']} beside "
                            f"{faintest['beside']})")
                    table.append(f"{theme_name:<20} {s.name + ' (each item pointed at)':<60} HOVER faintest {said}")
                    if faintest["ratio"] < EDGE_NEED:
                        problems.append(f"{s.name}: an item pointed at hardly shows it — {said}, needs {EDGE_NEED}")
                    if faintest["what"] not in ("bar", "ring"):
                        problems.append(f"{s.name}: an item pointed at shows no bar down its side — {said}")
            except Exception as e:      # noqa: BLE001
                problems.append(f"{s.name}: couldn't point at its items — {str(e).splitlines()[0][:200]}")
            close_all(problems, theme)
        check(not problems, f"{len(problems)} menu(s) in {theme_name} with an item hard to read while pointed at:\n"
              + "\n".join(problems))

    for tid, group, theme, theme_name, words in CELLS:
        if group == "hover":
            test(tid, f"{words} is readable in {theme_name} (4.5:1; large text 3:1)",
                 lambda t=theme, n=theme_name: every_item_hovered(t, n))
        else:
            test(tid, f"{words} is readable in {theme_name} (every piece of text 4.5:1, large text 3:1)",
                 lambda g=group, t=theme, n=theme_name: every_surface_readable(g, t, n))
    page.evaluate("() => localStorage.setItem('readerwrangler-theme', 'light')")

    def every_open_menu_listed():
        check(not unlisted, "menus seen open that the catalogue doesn't list (test/ui/surfaces.py): " + ", ".join(sorted(unlisted)))
    test("READ-005", "every menu seen open while measuring has a catalogue entry", every_open_menu_listed)

    def quiet_console():
        found = app.unexpected_console()
        check(not found, "unexpected console messages:\n" + "\n".join(found[:12]))
    test("READ-006", "no unexpected console messages (opening every surface in every theme)", quiet_console)

    os.makedirs(ARTIFACTS, exist_ok=True)
    with open(TABLE, "w", encoding="utf-8") as f:
        f.write("\n".join(table + ["", "by eye (a picture or gradient behind the text):"] + (by_eye or ["(none)"])) + "\n")
    print(f"  the readings: {TABLE}", flush=True)
    if by_eye:
        print(f"  by eye: {len(by_eye)} piece(s) of text over a picture or gradient — listed in the readings", flush=True)

done()
