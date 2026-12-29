# Tests: every shadow that lifts something off the page is one of four named levels, each defined once per theme (TODO
# "Dark theme: fix the unreadable bar and the light strips", #063 Decided item 4; sprint 16's second half).
# tags: theme, tier 1
# covers: readerwrangler.js, mobile.js, readerwrangler.css, readerwrangler.html, logkit/logger.js, reportProblem.js, index.html, features.html, tutorials.html, security.html, changelog.html, reset.html
# Run: python test/test_shadow_levels.py
#
# #063 Decided 4 (Ron + Claude, 2026-11-04): "Shadows the same way — a few named levels … each defined once per theme, so
# the direction can't drift and the dark themes soften them in one place". Sprint 16's second half (Ron, 2026-12-28,
# plan-138-063-part2.md, decided 2 and 3): the app, the phone and the site pages; the dark themes keep today's strength,
# now defined once per level; the phone's covers fall straight down like every other shadow. Found before (the plan's
# §1d): about 60 hand-written values (one grey diagonal on the phone's covers), two named levels nobody used, and Dark's
# and High-contrast dark's 8 hand-copied Tailwind rules.
#   SHADOW-001  the four levels (raised · popup · modal · strip) are defined in all four themes — in readerwrangler.css for
#               the app and the phone, and in each site page's own theme rules — and no other --shadow-* name exists
#   SHADOW-002  every shadow in those files is a level (var(--shadow-…)) unless it isn't lifting anything off the page:
#               'none', an inset bar (what's chosen), a focus ring, a pulse's frames, the folder stack's hard offset, a glow
#               in a colour (a button's blue light) — each kind listed below with why — and the bookmarklet's own code (it
#               runs on Amazon's page). A hand-written lift fails: name it instead. reset.html and changelog.html follow no
#               theme, so Tailwind's own shadows are their look
#   SHADOW-003  each Tailwind shadow class has ONE rule for every theme, pointing at a level — no theme copies it by hand
#   SHADOW-004  the check itself sees a hand-written lift, a level missing in a theme, and a theme's hand-copied rule
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
sys.path.insert(0, os.path.join(ROOT, "test"))
from harness import check, done, test   # noqa: E402
import surfaces                          # noqa: E402  (its comment remover: the one way the catalogue reads code)
from theme_palettes import css_without_comments, palettes   # noqa: E402

LEVELS = ("--shadow-raised", "--shadow-popup", "--shadow-modal", "--shadow-strip")
APP = ("readerwrangler.js", "mobile.js", "readerwrangler.css", "readerwrangler.html", "logkit/logger.js", "reportProblem.js")
SITE = ("index.html", "features.html", "tutorials.html", "security.html", "changelog.html", "reset.html")
TAILWIND = ("shadow-sm", "shadow", "shadow-md", "shadow-lg", "shadow-xl", "shadow-2xl")
# What isn't a lift off the page — the kinds a shadow may be written by hand, each with why
NOT_A_LIFT = [
    (re.compile(r"^none$"), "no shadow"),
    (re.compile(r"^inset\b"), "an inset bar inside the item (what's chosen — #138 round 4: --border-mark)"),
    (re.compile(r"^0 0 0 \d+px\b"), "a focus ring: a band round the edge, not a lift"),
    (re.compile(r"^\d+px \d+px 0(px)?\b"), "the folder stack's hard offset (the 3-D pile of a folder), a drawing, not a lift"),
]
SHADOW = re.compile(r"(?:box-shadow\s*:\s*|boxShadow\s*:\s*)(['\"`]?)((?:[^;'\"`}\n(]|\([^)]*\))+)\1", re.I)


def read(name):
    return open(os.path.join(ROOT, name), encoding="utf-8").read()


def code_of(name, text):
    """The file's text with its comments left out — a site page's <style> and <script> read the same way."""
    return css_without_comments(text) if name.endswith((".css", ".html")) else surfaces._without_comments(text)


def shadows(name, text):
    """[(line, value)] — every shadow written in the file (a value, not a var() fallback), outside @keyframes."""
    text = code_of(name, text)
    frames = [(m.start(), _block_end(text, m.end())) for m in re.finditer(r"@keyframes\b[^{]*\{", text)]
    out = []
    for m in SHADOW.finditer(text):
        if any(a <= m.start() < b for a, b in frames):
            continue        # a pulse's frames: an animated glow, not a lift
        line_text = text[text.rfind("\n", 0, m.start()) + 1:text.find("\n", m.start())]
        if "javascript:(" in line_text:
            continue        # the bookmarklet's own code: it runs on Amazon's page, outside our themes (#063, 2026-10-22)
        value = re.sub(r"\s*!important\s*$", "", " ".join(m.group(2).split())).strip().rstrip(",")
        out.append((text.count("\n", 0, m.start()) + 1, value))
    return out


def _coloured(value):
    """A glow in a colour (a button's blue light when pointed at), not a grey or black lift: every rgba() in it has
    channels far apart (slate's 15,23,42 is a dark grey — a lift)."""
    cols = [tuple(int(x) for x in m) for m in re.findall(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", value)]
    return bool(cols) and all(max(c) - min(c) > 60 for c in cols)


def _block_end(text, i):
    depth = 1
    while i < len(text) and depth:
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        i += 1
    return i


def hand_written_lifts(name, text):
    """[(line, value)] — the shadows that lift something but aren't a level."""
    out = []
    for line, value in shadows(name, text):
        if re.match(r"var\(\s*--shadow-[\w-]+\s*[,)]", value):
            continue        # a level (a fallback inside var() for a page without the palettes; a drawing after it)
        if any(p.search(value) for p, _ in NOT_A_LIFT) or _coloured(value):
            continue
        out.append((line, value))
    return out


def theme_blocks(name, text):
    """The file's four theme palettes: readerwrangler.css's, or a site page's own (its <style>)."""
    if name.endswith(".html"):
        text = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", text, re.S))
    return palettes(text)


def missing_levels(name, text):
    """[(level, [themes missing it])] — and any other --shadow-* name defined (one set of levels, never two)."""
    pal = theme_blocks(name, text)
    out = [(lv, [t for t, names in pal.items() if lv not in names]) for lv in LEVELS]
    out = [(lv, gone) for lv, gone in out if gone]
    others = sorted({n for names in pal.values() for n in names if n.startswith("--shadow-") and n not in LEVELS})
    out += [(n, ["(not a level — rename it to one of " + ", ".join(LEVELS) + ")"]) for n in others]
    return out


def tailwind_rules(css):
    """{class: [selector]} — every rule that sets a Tailwind shadow class's box-shadow."""
    css = css_without_comments(css)
    out = {c: [] for c in TAILWIND}
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        if "box-shadow" not in body:
            continue
        for s in sel.split(","):
            m = re.search(r"\.(shadow(?:-(?:sm|md|lg|xl|2xl))?)\s*$", s.strip())
            if m:
                out[m.group(1)].append(" ".join(s.split()))
    return out


def themed(text):
    """A site page that follows the chosen theme (its own [data-theme] rules) — reset.html and changelog.html don't: the
    page is always light, Tailwind's own shadows are its look."""
    return "data-theme" in text


def used_tailwind_shadows(text):
    return [c for c in TAILWIND if re.search(r"(?:className|class)\s*=\s*[\"'{`][^\"'`]*(?<![\w-])" + re.escape(c)
                                             + r"(?![\w-])", text)]


def tailwind_problems(css, classes=TAILWIND):
    out = []
    for cls, sels in tailwind_rules(css).items():
        if cls not in classes:
            continue
        themed = [s for s in sels if "data-theme" in s]
        if themed:
            out.append(f".{cls}: a theme copies it by hand ({'; '.join(themed)}) — point the one rule at a level instead")
        if len([s for s in sels if s == "." + cls]) != 1:
            out.append(f".{cls}: needs exactly one rule for every theme, pointing at a level (found {len(sels)})")
    return out


def uses_tailwind_shadow(text):
    return any(re.search(r"(?:className|class)\s*=\s*[\"'{`][^\"'`]*\b" + re.escape(c) + r"\b", text) for c in TAILWIND)


def levels_defined():
    problems = [f"readerwrangler.css: {lv} — {', '.join(gone)}" for lv, gone in missing_levels("readerwrangler.css",
                                                                                                read("readerwrangler.css"))]
    for page in SITE:
        text = read(page)
        if themed(text) and (shadows(page, text) or uses_tailwind_shadow(text)):
            problems += [f"{page}: {lv} — {', '.join(gone)}" for lv, gone in missing_levels(page, text)]
    check(not problems, "shadow levels not defined in every theme (missing in the themes named):\n  " + "\n  ".join(problems))
test("SHADOW-001", "the four shadow levels are defined in all four themes (the app's palettes; each site page's own), and "
     "no other shadow name", levels_defined)


def every_lift_named():
    problems = []
    for name in APP + SITE:
        problems += [f"{name}:{line}: {value}" for line, value in hand_written_lifts(name, read(name))]
    check(not problems, f"{len(problems)} shadow(s) written by hand — use a level (var(--shadow-raised | -popup | -modal "
          "| -strip)):\n  " + "\n  ".join(problems))
test("SHADOW-002", "every shadow that lifts something off the page is a named level (not written by hand)",
     every_lift_named)


def tailwind_one_rule():
    problems = tailwind_problems(read("readerwrangler.css"))
    for page in SITE:
        text = read(page)
        if themed(text):
            problems += [f"{page}: {p}" for p in tailwind_problems(text, used_tailwind_shadows(text))]
    check(not problems, "\n".join(problems))
test("SHADOW-003", "each Tailwind shadow class has one rule for every theme, pointing at a level (no theme copies it)",
     tailwind_one_rule)


def the_check_can_fail():
    js = "const x = <div style={{ boxShadow: '0 4px 6px rgba(0,0,0,0.1)' }} />; const y = { boxShadow: 'var(--shadow-popup)' };"
    check(hand_written_lifts("x.js", js) == [(1, "0 4px 6px rgba(0,0,0,0.1)")], f"{hand_written_lifts('x.js', js)}")
    css = (".a { box-shadow: none; } .b { box-shadow: inset 3px 0 0 var(--border-mark) !important; } "
           ".c:focus { box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.2); } "
           "@keyframes p { 0% { box-shadow: 0 0 4px 1px rgba(1,2,3,.5); } } .d { box-shadow: 0 2px 4px rgba(0,0,0,.3); }")
    css += " .e:hover { box-shadow: 0 8px 25px rgba(59, 130, 246, 0.3); } .f { box-shadow: var(--shadow-modal, 0 1px 2px #000); }"
    check([v for _, v in hand_written_lifts("x.css", css)] == ["0 2px 4px rgba(0,0,0,.3)"],
          f"only the last is a lift: {hand_written_lifts('x.css', css)}")
    pal = ":root { --shadow-raised: a; --shadow-popup: b; --shadow-modal: c; --shadow-strip: d; } [data-theme=\"dark\"] { --shadow-raised: a; }"
    gone = dict(missing_levels("x.css", pal))
    check("Dark" in gone.get("--shadow-popup", []) and "High-contrast dark" in gone.get("--shadow-raised", []),
          f"a level missing in some themes wasn't seen: {gone}")
    check(any("copies it by hand" in p for p in tailwind_problems(
        '.shadow-lg { box-shadow: var(--shadow-popup) } [data-theme="dark"] .shadow-lg { box-shadow: 0 1px 2px #000 }')),
        "a theme's hand-copied Tailwind rule wasn't seen")
test("SHADOW-004", "the check sees a hand-written lift, a level missing in a theme, and a theme's hand-copied rule",
     the_check_can_fail)

done()
