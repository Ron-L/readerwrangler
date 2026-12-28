# Tests: each theme's own colour pairs are readable AS DEFINED — every text colour on every background the app puts it on,
# and the button words on the accent — in Light, Dark, High-contrast light and High-contrast dark. No browser: the four
# palettes are read from readerwrangler.css (TODO #138 "Every window, menu and panel readable…", phase 2 item 3).
# tags: theme, tier 1
# covers: readerwrangler.css
# Run: python test/test_palette_pairs.py
#
# Phase 1 (7.35.0) measured the menus on screen and found pairs that fail before any screen is drawn: danger red on the
# hover and selected greys, the accent on selected (Light), secondary on hover (Dark), muted on hover and selected
# (High-contrast dark). A screen test finds such a pair only where a screen happens to use it; this one checks the
# palette itself, so a value changed in a theme can't quietly break a pair somewhere nobody looked. The standard: 4.5:1
# (WCAG 1.4.3, ordinary text). A see-through background is laid over the theme's surface, as the browser paints it.
#   PAIR-001  every text colour on every background colour, in every theme
#   PAIR-002  the words on the accent (buttons, the waiting-books strip), the danger red on its own hover, the warning
#             note's words on its amber, in every theme
#   PAIR-003  the measure itself: known pairs give their known ratios (white on black 21, the old Light grey 2.56)
#   PAIR-004  the edge every window, box and menu wears (--border-overlay) 3:1 against every background beside it (Ron,
#             2026-12-25: in High-contrast dark the windows' outline couldn't be told from the background)
#   PAIR-005  a chosen item's mark 3:1 against the boxes it sits in (Ron, 2026-12-27: the dark themes' selected folder
#             unclear)
#   PAIR-006  the menu item pointed at: its bar (blue; a destructive one's red) 3:1 against the menu and against the quiet
#             tint behind its words (Ron, 2026-12-27, his third look: the solid highlight "too drastic!!! All themes")
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test"))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402
from theme_palettes import palettes      # noqa: E402  (the one reader of the four palettes)

NEED = 4.5
TEXTS = ["--text-primary", "--text-secondary", "--text-muted", "--text-accent", "--text-danger", "--text-success",
         "--text-warning"]
BACKGROUNDS = ["--bg-page", "--bg-surface", "--bg-surface-alt", "--bg-elevated", "--bg-input", "--bg-hover",
               "--bg-selected"]
OTHER_PAIRS = [("--text-on-accent", "--bg-accent"), ("--text-on-accent", "--bg-accent-hover"),
               ("--text-danger", "--bg-danger-hover"), ("--toast-warning-text", "--toast-warning-bg"),
               ("--text-primary", "--bg-info"), ("--text-primary", "--bg-success"), ("--text-primary", "--bg-danger"),
               ("--text-primary", "--bg-muted"), ("--text-primary", "--bg-chrome"),
               ("--text-muted", "--bg-muted"), ("--text-muted", "--bg-chrome"), ("--text-muted", "--bg-info"),
               ("--text-on-highlight", "--bg-highlight")]
EDGE_NEED = 3       # WCAG 1.4.11: a window's, box's, menu's edge — and what shows a state — against what's beside it
EDGE_BESIDE = ["--bg-page", "--bg-surface", "--bg-surface-alt", "--bg-elevated", "--bg-hover", "--bg-selected",
               "--bg-muted", "--bg-chrome"]
# (Ron, 2026-12-27) the chosen mark, against the boxes it sits in
STATE_MARKS = ["--border-mark"]
STATE_BESIDE = ["--bg-surface", "--bg-surface-alt", "--bg-elevated", "--bg-page"]
# (Ron's third look, 2026-12-27) the menu item pointed at: a bar down its side on the quiet tint — blue, red for Delete
HOVER_MARKS = ["--border-mark", "--border-mark-danger"]
HOVER_BESIDE = ["--bg-surface", "--bg-elevated", "--bg-hover"]
# (--bg-app, the app's own background, is a gradient in Light — text over it is measured on screen, by eye where it shows)


def rgba(value):
    v = value.strip()
    m = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", v)
    if m:
        h = m.group(1)
        h = "".join(c * 2 for c in h) if len(h) == 3 else h
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (1.0,)
    m = re.fullmatch(r"rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*(?:,\s*([\d.]+)\s*)?\)", v)
    if m:
        return (float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4) or 1))
    return None


def over(top, bottom):
    a = top[3]
    return tuple(top[i] * a + bottom[i] * (1 - a) for i in range(3)) + (1.0,)


def ratio(fg, bg):
    def lum(c):
        lin = [(v / 255) / 12.92 if v / 255 <= 0.03928 else (((v / 255) + 0.055) / 1.055) ** 2.4 for v in c[:3]]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    a, b = lum(fg), lum(bg)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def resolve(pal, name, seen=()):
    """A palette name's colour: its value, following var(--other) and skipping a gradient."""
    v = pal.get(name)
    if v is None:
        return None
    m = re.fullmatch(r"var\(\s*(--[\w-]+)\s*(?:,[^)]*)?\)", v.strip())
    if m and m.group(1) not in seen:
        return resolve(pal, m.group(1), seen + (name,))
    return rgba(v)


def failing(pairs, need=NEED):
    out = []
    pals = palettes(open(os.path.join(ROOT, "readerwrangler.css"), encoding="utf-8").read())
    for theme, pal in pals.items():
        surface = resolve(pal, "--bg-surface") or (255, 255, 255, 1.0)
        for fg_name, bg_name in pairs:
            fg, bg = resolve(pal, fg_name), resolve(pal, bg_name)
            if fg is None or bg is None:
                gone = "neither" if fg is None and bg is None else fg_name if fg is None else bg_name
                out.append(f"{theme}: {fg_name} on {bg_name} — {gone} isn't defined")
                continue
            bg = over(bg, surface) if bg[3] < 1 else bg
            r = ratio(over(fg, bg), bg)
            if r < need:
                out.append(f"{theme}: {fg_name} ({pal[fg_name]}) on {bg_name} ({pal[bg_name]}) — {r:.2f}, needs {need}")
    return out


def text_on_every_background():
    bad = failing([(t, b) for t in TEXTS for b in BACKGROUNDS])
    check(not bad, f"{len(bad)} text-on-background pair(s) below {NEED} as the palettes define them "
          "(readerwrangler.css):\n" + "\n".join("  " + b for b in bad))
test("PAIR-001", "every text colour on every background colour is readable (4.5:1) in every theme", text_on_every_background)


def the_other_pairs():
    bad = failing(OTHER_PAIRS)
    check(not bad, f"{len(bad)} pair(s) below {NEED}:\n" + "\n".join("  " + b for b in bad))
test("PAIR-002", "the words on the accent, the danger red on its hover, the warning note, and the text on the named "
     "panels (info, success, danger, muted, a window's header) are readable in every theme", the_other_pairs)


def edges_seen():
    bad = failing([("--border-overlay", b) for b in EDGE_BESIDE], need=EDGE_NEED)
    check(not bad, f"{len(bad)} place(s) where the edge of a window or menu (--border-overlay) wouldn't be seen:\n"
          + "\n".join("  " + b for b in bad))
test("PAIR-004", "the edge every window, box and menu wears (--border-overlay) is 3:1 against every background it can sit "
     "on, in every theme (WCAG 1.4.11)", edges_seen)


def states_seen():
    bad = failing([(m, b) for m in STATE_MARKS for b in STATE_BESIDE], need=EDGE_NEED)
    check(not bad, f"{len(bad)} place(s) where a menu item pointed at, or a chosen item's mark, wouldn't stand out:\n"
          + "\n".join("  " + b for b in bad))
test("PAIR-005", "the chosen mark is 3:1 against the boxes it sits in, in every theme (WCAG 1.4.11)", states_seen)


def hover_bars_seen():
    bad = failing([(m, b) for m in HOVER_MARKS for b in HOVER_BESIDE], need=EDGE_NEED)
    check(not bad, f"{len(bad)} place(s) where a menu item's bar wouldn't stand out:\n" + "\n".join("  " + b for b in bad))
test("PAIR-006", "the bar of a menu item pointed at (blue; a destructive one's red) is 3:1 against the menu and the quiet "
     "tint, in every theme (Ron's third look, 2026-12-27)", hover_bars_seen)


def the_measure():
    check(round(ratio(rgba("#ffffff"), rgba("#000000")), 1) == 21.0, "white on black isn't 21")
    check(round(ratio(rgba("#94a3b8"), rgba("#ffffff")), 2) == 2.56, "the old Light grey on white isn't 2.56")
    check(round(ratio(rgba("#ffffff"), rgba("#3b82f6")), 2) == 3.68, "white on the old blue isn't 3.68")
    check(rgba("rgba(59, 130, 246, 0.06)") == (59.0, 130.0, 246.0, 0.06), "a see-through colour isn't read")
test("PAIR-003", "the measure gives known pairs their known ratios", the_measure)

done()
