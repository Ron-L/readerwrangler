# Tests: every menu in the code is in the readability catalogue (test/ui/surfaces.py) — a new one can't be born unchecked.
# tags: theme, menus, tier 1
# covers: readerwrangler.js, mobile.js, test/ui/surfaces.py
# Run: python test/test_surfaces_listed.py
#
# TODO "Every window, menu and panel readable in all four themes" (Ron, 2026-12-07), Decided item 3: "the test keeps a
# catalogue of surfaces, each with a way to open it, and fails when a window or popup exists in the code with no
# catalogue entry" — as test_counted_events.py does for counts. Phase 1 (7.35.0): menus. Every element the code marks
# role="menu" (a menu or a sub-menu) must have as many entries in the catalogue as it has places in the code, by its label;
# every other popup (<Popover>, <FlipToFitPopup>) must be in the catalogue or in its LATER list with the phase that takes
# it in. test/ui/test_readable.py then opens each entry in all four themes and measures it.
import collections
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402
import surfaces                          # noqa: E402


def read(name):
    return open(os.path.join(ROOT, name), encoding="utf-8").read()


def counted(entries):
    return collections.Counter(s.label for s in entries if not s.again)


def unlisted_menus(read):
    code = [(label, where) for kind, label, where in surfaces.found_in_code(read) if kind == "menu"]
    in_code = collections.Counter(label for label, _ in code)
    listed = counted(s for s in surfaces.CATALOGUE if s.kind in ("menu", "submenu"))
    problems = []
    for label, n in sorted(in_code.items()):
        if listed[label] < n:
            places = ", ".join(w for lb, w in code if lb == label)
            problems.append(f"'{label}' is a menu in {n} place(s) ({places}) but has {listed[label]} catalogue entr"
                            f"{'y' if listed[label] == 1 else 'ies'} — add each to test/ui/surfaces.py with a way to open it")
    for label, n in sorted(listed.items()):
        if in_code[label] < n:
            problems.append(f"the catalogue lists {n} menu(s) labelled '{label}', the code has {in_code[label]} — a "
                            "menu removed or renamed? (or mark a second state of the same menu again=True)")
    return problems


def every_menu_listed():
    problems = unlisted_menus(read)
    check(not problems, "\n".join(problems))
test("SURFACE-001", "every menu and sub-menu in the code (role=\"menu\") has a catalogue entry with a way to open it",
     every_menu_listed)


def a_new_menu_fails():
    # the code as it is, plus one new menu — a second "Tags" menu too (a label already listed still counts per place)
    extra = ('\n<Popover x={1} y={2} role="menu" ariaLabel="A New Menu"><div/></Popover>'
             '\n<div role="menu" aria-label="Tags"></div>\n')
    grown = lambda name: read(name) + (extra if name == "readerwrangler.js" else "")   # noqa: E731
    said = "\n".join(unlisted_menus(grown))
    check("'A New Menu' is a menu" in said and "'Tags' is a menu in 3 place(s)" in said,
          f"a menu added to the code without a catalogue entry didn't fail the check — it said: {said!r}")
test("SURFACE-005", "a menu added to the code with no catalogue entry fails SURFACE-001 (a new one can't be born "
     "unchecked)", a_new_menu_fails)


def every_popup_accounted_for():
    known = {s.label for s in surfaces.CATALOGUE} | set(surfaces.LATER)
    missing = sorted({(label, where) for kind, label, where in surfaces.found_in_code(read)
                      if kind == "popup" and label not in known})
    check(not missing, "popups in the code that are neither in the catalogue nor in its LATER list (test/ui/surfaces.py): "
          + "; ".join(f"'{label}' ({where})" for label, where in missing))
    # (a menu can't be put off: SURFACE-001 counts only catalogue entries for menus — LATER is for the other popups)
test("SURFACE-002", "every other popup is in the catalogue or in its LATER list with the phase that takes it in",
     every_popup_accounted_for)


def entries_are_whole():
    names = [s.name for s in surfaces.CATALOGUE]
    dup = sorted(n for n, k in collections.Counter(names).items() if k > 1)
    check(not dup, f"two catalogue entries share a name: {dup}")
    by_name = {s.name: s for s in surfaces.CATALOGUE}
    bad = [s.name for s in surfaces.CATALOGUE
           if not s.label or (s.via is None and s.open_fn is None) or (s.via and s.via[0] not in by_name)]
    check(not bad, f"catalogue entries with no label, no way to open them, or a parent that isn't listed: {bad}")
test("SURFACE-003", "every catalogue entry has a label and a way to open it (a sub-menu: a listed parent)",
     entries_are_whole)


def finder_sees_known_ones():
    found = {(kind, label) for kind, label, _ in surfaces.found_in_code(read)}
    for want in [("menu", "File"), ("menu", "Help"), ("menu", "Book options"), ("menu", "Move to folder"),
                 ("menu", "Folder options"), ("popup", "More filters"), ("popup", "@autoOrgSrcPopup")]:
        check(want in found, f"the finder misses {want} — a way of writing a menu or popup it doesn't know")
    # the menu bar's names come from the code's own list (EXPANSIONS) — never left as the bare expression
    check(not any(label.startswith("{") for _, label in found), "a label left as an expression: "
          + str(sorted(label for _, label in found if label.startswith("{"))))
test("SURFACE-004", "the finder sees each way the code writes a menu (a <Popover>, a sub-menu box, the menu bar's list) "
     "and a popup", finder_sees_known_ones)

done()
