# Tests: every colour NAME a screen uses is defined in all four themes, and the number of FIXED colours in each file only
# goes down (TODO "Dark theme: fix the unreadable bar and the light strips", #063 Decided items 2-3; sprint 16).
# tags: theme, tier 1
# covers: readerwrangler.js, mobile.js, readerwrangler.css, readerwrangler.html, logkit/diagnostics-window.js
# Run: python test/test_theme_names.py
#
# #063 Decided (Ron, 2026-10-16): "fix by naming colours, not by adding override rules" — each colour gets a name defined
# once per theme, the screens use the name, and "the commit check can verify that every name used is defined in all four
# themes". Sprint 16 (Ron, 2026-12-25, Law 23): a tier-1 TEST instead of a new commit check — its covers: line above makes
# commit check 6 run it whenever one of those files is committed, in under a second, and nobody keeps a list.
#   THEME-001  every var(--name) the app's screens use is defined in Light (:root), Dark, High-contrast light and
#              High-contrast dark — in readerwrangler.css, or (the phone) in mobile.js's own block. A fallback inside var()
#              doesn't count: it is exactly how a Light colour reached Dark (the light boxes in Cloud Sync setup). A name
#              the code sets itself (style={{ '--col-title': … }}) isn't a theme name.
#   THEME-002  the number of fixed colours (#hex, rgb(), rgba() — not a var() fallback, comments left out) in each file
#              is exactly its number below: one more fails (name it instead); one fewer fails too, asking for the number
#              to be lowered, so the ceiling always follows the code down. A palette is where a colour belongs, so
#              readerwrangler.css counts only its rules OUTSIDE the four palettes, and mobile.js leaves its own block out.
#   THEME-003  the check itself sees a missing name and a new fixed colour (a test that can't fail proves nothing).
#   THEME-004  the ▶ arrow is the text-style one everywhere (drawn in the theme's text colour, not as an emoji box).
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
sys.path.insert(0, os.path.join(ROOT, "test"))
from harness import check, done, test   # noqa: E402
import surfaces                          # noqa: E402  (its comment remover: the one way the catalogue reads code)
from theme_palettes import PALETTE_BLOCK, css_without_comments, palettes, without_palettes   # noqa: E402

# The fixed colours each file may still hold — this number only goes down (THEME-002). Sprint 16 started at
# readerwrangler.js 96, mobile.js 69, readerwrangler.css 316 (hex + rgb/rgba, comments and var() fallbacks left out); its
# naming brought them to 61, 55, 104; its second half (the shadows' levels, #063 Decided 4; the phone's screens) to the
# numbers here. What's left: the scrims, the bookmarklet's own panels and drag buttons (they run on Amazon's pages, outside
# our themes), the env chip and a few icons, the focus rings, the pulses and the drag ghost's glow. 7.39.0: the env chip's
# orange now comes from environment.js's table (readerwrangler.js 43 -> 41). 7.41.0: Relay Setup's three bookmarklets are
# one table (their DEV and PROD buttons' gradients were written out twice) -> 37.
FIXED_COLOURS = {"readerwrangler.js": 37, "mobile.js": 25, "readerwrangler.css": 87}
# Not colours: a name only Light defines, for every theme alike (the fonts) — listed, so a new one is a decision.
NOT_COLOURS = {"--font-heading", "--font-body", "--font-mono"}
HEX = r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b"
FIXED = re.compile(r"(?:" + HEX + r"|rgba?\(\s*\d)")


def read(name):
    return open(os.path.join(ROOT, name), encoding="utf-8").read()


def used_names(text):
    return set(re.findall(r"var\(\s*(--[\w-]+)", text))


def set_by_code(text):
    """Names the code sets itself (an inline style's '--x': …; a column's width, cssVar: '--col-title'), not the themes'."""
    return (set(re.findall(r"""['"`](--[\w-]+)['"`]\s*:""", text)) | set(re.findall(r"setProperty\(\s*['\"](--[\w-]+)", text))
            | set(re.findall(r"""cssVar:\s*['"](--[\w-]+)['"]""", text)))


def missing_names(read):
    """[(file, name, [themes missing it])] for every name a screen uses that isn't defined in all four themes."""
    css = read("readerwrangler.css")
    desktop = palettes(css)
    phone = palettes(css, surfaces._without_comments(read("mobile.js")))
    problems = []
    for src, pal in (("readerwrangler.js", desktop), ("mobile.js", phone), ("readerwrangler.html", desktop),
                     ("logkit/diagnostics-window.js", desktop), ("readerwrangler.css", desktop)):
        text = css_without_comments(css) if src.endswith(".css") else surfaces._without_comments(read(src))
        for name in sorted(used_names(text) - set_by_code(text) - NOT_COLOURS):
            gone = [t for t, names in pal.items() if name not in names]
            if gone:
                problems.append((src, name, gone))
    return problems


def fixed_colours(name, text):
    """How many fixed colours `text` holds: #hex, rgb(…), rgba(…) — comments and var() fallbacks left out; in the
    stylesheet, the four palettes left out too."""
    if name.endswith(".css"):
        text = without_palettes(text)
    else:   # the phone's own palette (mobile.js's injected theme blocks) is a palette too
        text = re.sub(r"""(['"`])""" + PALETTE_BLOCK + r"""\s*\{[^}]*\}\1""", "''", surfaces._without_comments(text))
    text = re.sub(r"var\(\s*--[\w-]+\s*,[^()]*(?:\([^()]*\)[^()]*)*\)", "var()", text)    # a fallback isn't a fixed colour
    return len(FIXED.findall(text))


def every_name_defined():
    problems = missing_names(read)
    check(not problems, f"{len(problems)} colour name(s) used but not defined in every theme — define each in all four "
          "(readerwrangler.css; the phone's own in mobile.js's block):\n"
          + "\n".join(f"  {src}: {name} — missing in {', '.join(gone)}" for src, name, gone in problems))
test("THEME-001", "every colour name a screen uses is defined in all four themes (a fallback doesn't count)",
     every_name_defined)


def fixed_only_go_down():
    out = []
    for name, allowed in FIXED_COLOURS.items():
        n = fixed_colours(name, read(name))
        if n > allowed:
            out.append(f"{name}: {n} fixed colours, {n - allowed} more than its {allowed} — give the new one a name "
                       "(a CSS variable defined in all four themes) instead")
        elif n < allowed:
            out.append(f"{name}: {n} fixed colours, {allowed - n} fewer than its {allowed} — well done: lower its number "
                       f"in FIXED_COLOURS (test/test_theme_names.py) to {n}, so it can't creep back up")
    check(not out, "\n".join(out))
test("THEME-002", "each file's number of fixed colours only goes down (exactly its number: more fails, fewer asks for "
     "the number to be lowered)", fixed_only_go_down)


def the_check_can_fail():
    grown = lambda n: read(n) + ("\nconst x = <div style={{ color: 'var(--made-up-name)', background: '#123456' }} />\n"
                                 if n == "readerwrangler.js" else "")   # noqa: E731
    said = [(s, n) for s, n, _ in missing_names(grown)]
    check(("readerwrangler.js", "--made-up-name") in said, f"a name defined nowhere wasn't caught: {said}")
    check(fixed_colours("readerwrangler.js", grown("readerwrangler.js")) == fixed_colours("readerwrangler.js",
          read("readerwrangler.js")) + 1, "a new fixed colour wasn't counted")
    check(fixed_colours("x.js", "a: 'var(--bg-x, #fff)'; b: '#fff'; c: 'rgba(0,0,0,0.1)' // '#000'") == 2,
          "a fallback or a comment was counted, or a bare colour wasn't")
    # a theme block missing a name: the phone's label bar, defined in Light and Dark only, is missing in both HC themes
    pal = palettes(":root { --a: #fff; } [data-theme=\"dark\"] { --a: #000; }")
    check([t for t, v in pal.items() if "--a" not in v] == ["High-contrast light", "High-contrast dark"],
          f"a name missing in two themes wasn't seen as missing there: {pal}")
test("THEME-003", "the check sees a name defined nowhere, a name missing in some themes, and a new fixed colour",
     the_check_can_fail)


def arrow_in_text_colour():
    # TODO #138 phase 2 item 6: on Windows a bare "▶" (U+25B6) is drawn as a blue emoji box, not in the theme's text
    # colour; TRI_RIGHT carries the text-style marker (U+FE0E). Every one in the app's code goes through it.
    bare = [f"{src}:{i}" for src in ("readerwrangler.js", "mobile.js")
            for i, line in enumerate(surfaces._without_comments(read(src)).split("\n"), 1)
            if re.search("▶(?!︎)", line)]
    check(not bare, "a bare ▶ (drawn as an emoji box on Windows) — use TRI_RIGHT: " + ", ".join(bare))
test("THEME-004", "the ▶ arrow is always the text-style one (TRI_RIGHT), drawn in the theme's text colour",
     arrow_in_text_colour)

done()
