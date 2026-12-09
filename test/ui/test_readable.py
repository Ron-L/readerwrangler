# Screen test: everything a person reads is readable in all four themes — each surface in the catalogue
# (test/ui/surfaces.py) opened in Light, Dark, High-contrast light and High-contrast dark, every piece of text in it measured
# against what's really behind it (rw.App.readings: 4.5:1, or 3:1 for large text).
# tags: theme, menus, tier 2
# covers: readerwrangler.js, readerwrangler.css, test/ui/surfaces.py
# shards: 4
# Run: py tools/run_tests.py --id READ-001     (or --tier 2; or directly with the venv's Python)
#
# TODO "Every window, menu and panel readable in all four themes" (Ron, 2026-12-07): in Dark, the book's right-click menu
# showed black text on navy — measured 1.44 (readable needs 4.5) — and nothing but the waiting-books strip had ever been
# measured. Decided: a test that opens every surface in every theme and measures; the catalogue fails when a surface
# exists in the code with no entry (test/test_surfaces_listed.py). Phase 1 (7.35.0): every menu. Later phases add their
# surfaces to the same catalogue; this file takes them in unchanged. Written to fail before the fix.
#
# What state: each menu as it opens (the item under the pointer then is hovered, and a sub-menu's item while its sub-menu
# shows) — NOT every item's hover colour yet: a probe that pointed at every item (2026-12-08) found red, blue and grey
# text too faint on the hover greys in every theme (High-contrast light worst, 2.34) — a palette decision, left to #138.
# What counts: every visible piece of text, a field's typed words and its hint. Not counted: greyed-out items (WCAG sets
# them no minimum — their readings are in the table all the same), text only of emoji (drawn in their own colours), and
# text over a picture or gradient (no single colour to measure) — those are listed as the by-eye list, never as passed.
# Every reading is written to a table in the screenshots folder (its path is printed) — the before / after for a report.
# Shards: one process per theme (READ-001–004, listed by --list-cells, which starts nothing; RW_CELLS=READ-002 runs Dark
# alone) — the four are independent, and phase 2 will add many windows to each. READ-005 runs in every process.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import check, done, test   # noqa: E402
from rw import ARTIFACTS, FIXTURE, App   # noqa: E402
import surfaces                          # noqa: E402

THEMES = [("light", "Light"), ("dark", "Dark"), ("hc-light", "High-contrast light"), ("hc-dark", "High-contrast dark")]
KNOWN_LABELS = {s.label for s in surfaces.CATALOGUE}
LIST_CELLS = "--list-cells" in sys.argv
ONLY = [x.strip() for x in os.environ.get("RW_CELLS", "").split(",") if x.strip()]
CELLS = [(f"READ-00{i}", theme, name) for i, (theme, name) in enumerate(THEMES, start=1)]
if LIST_CELLS:
    for tid, _, _ in CELLS:
        print(tid)
    sys.exit(0)
CELLS = [c for c in CELLS if not ONLY or c[0] in ONLY]
TABLE = os.path.join(ARTIFACTS, "readable-readings" + ("-" + "-".join(t for t, _, _ in CELLS) if ONLY else "") + ".txt")

with App() as app:
    page = app.page
    check("23 books restored" in app.restore(FIXTURE), "the fixture didn't restore")
    table, by_eye, unlisted = [], [], set()

    ctx = surfaces.Ctx(app)

    def close_all():
        left = surfaces.close_all(app)
        check(left == 0, f"Esc didn't close everything: {left} still open")

    def worst(rs):
        counted = [r for r in rs if not r["exempt"] and not r["unmeasurable"]]
        return min(counted, key=lambda r: r["ratio"] / r["need"]) if counted else None

    def say(r):
        return f"{r['ratio']:.2f} (needs {r['need']:g}) — \"{r['text']}\" {r['fg']} on {r['bg']} [{r['where']}]"

    def every_surface_readable(theme, theme_name):
        page.evaluate(f"() => localStorage.setItem('readerwrangler-theme', '{theme}')")
        app.reload()
        app.wait_loaded()
        problems = []
        for s in surfaces.CATALOGUE:
            try:
                m = surfaces.open_surface(app, ctx, s)
                rs = app.readings(m)
                for lb in page.evaluate("() => [...document.querySelectorAll('[role=menu]')].map(m => "
                                        "m.getAttribute('aria-label'))"):
                    if lb not in KNOWN_LABELS:
                        unlisted.add(f"{lb!r} (seen open with {s.name})")
            except Exception as e:      # noqa: BLE001 — one surface that won't open is reported, the rest still measured
                problems.append(f"{s.name}: couldn't open or measure it — {str(e).splitlines()[0][:200]}")
                close_all()
                continue
            close_all()
            if not rs:
                problems.append(f"{s.name}: no text found in it to measure")
                continue
            w = worst(rs)
            bad = [r for r in rs if not r["exempt"] and not r["unmeasurable"] and r["ratio"] < r["need"]]
            off = [r for r in rs if r["exempt"]]
            table.append(f"{theme_name:<20} {s.name:<52} worst {say(w) if w else '(nothing measurable)'}"
                         + (f"   | greyed-out, worst {min(r['ratio'] for r in off if r['ratio'] is not None):.2f}"
                            if any(r["ratio"] is not None for r in off) else ""))
            by_eye.extend(f"{theme_name} · {s.name}: \"{r['text']}\" — {r['unmeasurable']}" for r in rs if r["unmeasurable"])
            if bad:
                problems.append(f"{s.name}: {len(bad)} of {len(rs)} hard to read, worst {say(w)}")
        check(not problems, f"{len(problems)} surface(s) in {theme_name}:\n" + "\n".join(problems))

    for tid, theme, theme_name in CELLS:
        test(tid, f"every menu, as it opens, is readable in {theme_name} (every piece of text 4.5:1, large text 3:1)",
             lambda t=theme, n=theme_name: every_surface_readable(t, n))
    page.evaluate("() => localStorage.setItem('readerwrangler-theme', 'light')")

    def every_open_menu_listed():
        check(not unlisted, "menus seen open that the catalogue doesn't list (test/ui/surfaces.py): " + ", ".join(sorted(unlisted)))
    test("READ-005", "every menu seen open while measuring has a catalogue entry", every_open_menu_listed)

    def quiet_console():
        found = app.unexpected_console()
        check(not found, "unexpected console messages:\n" + "\n".join(found[:12]))
    test("READ-006", "no unexpected console messages (opening every menu in every theme)", quiet_console)

    os.makedirs(ARTIFACTS, exist_ok=True)
    with open(TABLE, "w", encoding="utf-8") as f:
        f.write("\n".join(table + ["", "by eye (a picture or gradient behind the text):"] + (by_eye or ["(none)"])) + "\n")
    print(f"  the readings: {TABLE}", flush=True)
    if by_eye:
        print(f"  by eye: {len(by_eye)} piece(s) of text over a picture or gradient — listed in the readings", flush=True)

done()
