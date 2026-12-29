# Tests: every menu, window, old-style box, popup, kind of note and site page in the code is in the readability catalogue
# (test/ui/surfaces.py) — a new one can't be born unchecked.
# tags: theme, menus, tier 1
# covers: readerwrangler.js, mobile.js, test/ui/surfaces.py, logkit/diagnostics-window.js
# Run: python test/test_surfaces_listed.py
#
# TODO "Every window, menu and panel readable in all four themes" (Ron, 2026-12-07), Decided item 3: "the test keeps a
# catalogue of surfaces, each with a way to open it, and fails when a window or popup exists in the code with no
# catalogue entry" — as test_counted_events.py does for counts. Phase 1 (7.35.0): menus. Every element the code marks
# role="menu" (a menu or a sub-menu) must have as many entries in the catalogue as it has places in the code, by its label;
# every other popup (<Popover>, <FlipToFitPopup>) must be in the catalogue or in its LATER list with the phase that takes
# it in. test/ui/test_readable.py then opens each entry in all four themes and measures it.
# Phase 2 (sprint 16): every window (<Dialog>, by its name — SURFACE-006 refuses a nameless one), every old-style box
# builder, every kind of note (toast) and every site page must be in the catalogue or in LATER, with why (SURFACE-007).
import collections
import os
import re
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


def tracked():
    import subprocess
    return subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()


# ── phase 2 (sprint 16): windows, old-style boxes, notes, site pages ──────────────────────────────────────────────────
def unlisted_phase2(read, files):
    """Every window, box, note and site page in the code that is neither in the catalogue (by the label as the code
    writes it) nor in LATER — [(kind, label, where)]."""
    known = {s.written for s in surfaces.CATALOGUE} | set(surfaces.LATER)
    found = surfaces.found_in_code_2(read) + [("page", p, p) for p in surfaces.site_pages(files)]
    return sorted({f for f in found if f[1] not in known})


def every_window_named():
    nameless = [where for kind, label, where in surfaces.found_in_code_2(read) if kind == "window" and label.startswith("@")]
    check(not nameless, "windows (<Dialog>) with no name — give each an ariaLabel (its title's words; a screen reader says "
          "it, and the catalogue matches it): " + ", ".join(nameless))
test("SURFACE-006", "every window (<Dialog>) has a name (ariaLabel, or a title in words)", every_window_named)


def every_phase2_surface_listed():
    missing = unlisted_phase2(read, tracked())
    check(not missing, "windows, old-style boxes, notes or site pages in the code that are neither in the catalogue nor in "
          "its LATER list (test/ui/surfaces.py) — add each with a way to open it: "
          + "; ".join(f"{kind} '{label}' ({where})" for kind, label, where in missing))
test("SURFACE-007", "every window, old-style box, kind of note and site page is in the catalogue (or in LATER, with why)",
     every_phase2_surface_listed)


def a_new_phase2_surface_fails():
    extra = ('\n<Dialog ariaLabel="A New Window" onClose={() => {}}><div/></Dialog>'
             "\nfunction aNewBox() { const overlay = document.createElement('div'); overlay.className = 'rw-imperative-overlay'; }\n")
    grown = lambda name: read(name) + (extra if name == "readerwrangler.js" else "")   # noqa: E731
    said = unlisted_phase2(grown, tracked() + ["a-new-page.html"])
    labels = {label for _, label, _ in said}
    check({"A New Window", "aNewBox", "a-new-page.html"} <= labels,
          f"a new window, box or site page with no catalogue entry didn't fail the check — it said: {said!r}")
    nameless = '\n<Dialog onClose={() => {}}><div/></Dialog>\n'
    found = surfaces.found_in_code_2(lambda n: read(n) + (nameless if n == "readerwrangler.js" else ""))
    check(any(k == "window" and lb.startswith("@line") for k, lb, _ in found), "a nameless <Dialog> wasn't seen as one")
test("SURFACE-008", "a window, box or site page added with no catalogue entry fails SURFACE-007; a nameless one fails "
     "SURFACE-006", a_new_phase2_surface_fails)


def finder_sees_phase2():
    found = {(k, lb) for k, lb, _ in surfaces.found_in_code_2(read)}
    for want in [("window", "Manage Tags"), ("window", "Diagnostics"), ("window", "{config.title}"),
                 ("box", "infoBox"), ("box", "progressBox"), ("box", "deleteWarningBox"),
                 ("note", "toast:info"), ("note", "toast:warning"), ("note", "toast:error")]:
        check(want in found, f"the finder misses {want}")
    boxes = sorted(lb for k, lb in found if k == "box")
    check(len(boxes) == 6, f"six old-style box builders expected (info, progress, confirm, choice, input, delete "
          f"warning): {boxes}")
    check(surfaces.site_pages(tracked()) == ["changelog.html", "features.html", "index.html", "reset.html",
                                             "security.html", "tutorials.html"],
          f"the site pages: {surfaces.site_pages(tracked())}")
test("SURFACE-009", "the finder sees every kind of window, box, note and site page the code writes", finder_sees_phase2)


def late_pages_waited_for():
    # (Ron's third look, 2026-12-27: pictures of changelog.html taken while its log was still loading) — a site page that
    # fetches its content after loading must say how to tell it has arrived, or it's measured half-drawn
    late = [p for p in surfaces.site_pages(tracked()) if re.search(r"\bfetch\(|XMLHttpRequest", read(p))]
    check(late, "the check sees no site page that fetches content (changelog.html does) — it has gone blind")
    missing = [p for p in late if p not in surfaces.SITE_READY]
    check(not missing, f"site pages that fetch their content after loading, with no 'arrived' condition in "
          f"test/ui/surfaces.py SITE_READY: {missing}")
test("SURFACE-010", "every site page that fetches its content after loading says how to tell it has arrived (the "
     "readability test waits for it)", late_pages_waited_for)


# ── sprint 16's second half (Ron, 2026-12-28 — plan-138-063-part2.md): the phone's screens, the start screens, and a
# LATER list that holds no window — so #138 ("every window, menu and panel readable…") closes whole ──────────────────────
def unlisted_screens(read):
    """Every phone screen (mobile.js) and start screen (readerwrangler.html) the code draws that is neither in the catalogue
    nor in LATER — [(kind, label, where)]."""
    known = {s.written for s in surfaces.CATALOGUE} | set(surfaces.LATER)
    return sorted({f for f in surfaces.found_screens(read) if f[1] not in known})


def every_screen_listed():
    missing = unlisted_screens(read)
    check(not missing, "phone screens or start screens in the code that aren't in the catalogue (test/ui/surfaces.py) — "
          "add each with a way to open it: " + "; ".join(f"{kind} '{label}' ({where})" for kind, label, where in missing))
test("SURFACE-011", "every screen and popup of the phone (the compact view) and every start screen is in the catalogue",
     every_screen_listed)


def finder_sees_screens():
    found = {(k, lb) for k, lb, _ in surfaces.found_screens(read)}
    for want in [("phone", "phone:view:dashboard"), ("phone", "phone:view:detail"), ("phone", "phone:overlay:drawer"),
                 ("phone", "phone:overlay:menu"), ("phone", "phone:pairing:prompt"), ("phone", "phone:loading"),
                 ("phone", "phone:credentials"), ("start", "start:ReaderWrangler couldn't load"),
                 ("start", "start:Something went wrong"), ("start", "start:ReaderWrangler still can't start after restoring")]:
        check(want in found, f"the finder misses {want} — a way of drawing a screen it doesn't know")
    grown = lambda name: read(name) + ("\n{currentNav.view === 'shelfmap' && <div/>}\n" if name == "mobile.js" else "")   # noqa: E731
    check(("phone", "phone:view:shelfmap") in {(k, lb) for k, lb, _ in surfaces.found_screens(grown)},
          "a new phone screen added to the code isn't seen by the finder — it would be born unmeasured")
test("SURFACE-012", "the finder sees every phone screen and start screen the code draws, and a new one", finder_sees_screens)


def later_holds_no_window():
    found = {lb: k for k, lb, _ in surfaces.found_in_code_2(read) + surfaces.found_screens(read)}
    not_strips = sorted(lb for lb in surfaces.LATER if found.get(lb) in ("window", "box", "note", "phone", "start"))
    check(not not_strips, "LATER still holds windows or screens (#138 closes whole — Ron, 2026-12-28): "
          + ", ".join(not_strips))
    unnamed = sorted(lb for lb, why in surfaces.LATER.items() if "#139" not in why)
    check(not unnamed, "everything left in LATER is a strip, measured with #139 — and says so: " + ", ".join(unnamed))
test("SURFACE-013", "the LATER list holds no window, box, note or screen — only strips, each for #139",
     later_holds_no_window)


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
