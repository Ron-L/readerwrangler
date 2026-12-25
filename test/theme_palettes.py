"""
test/theme_palettes.py — THE reader of the four themes' palettes (sprint 16, TODO #138 / #063): readerwrangler.css's
blocks whose selector is exactly a theme's — :root (Light), [data-theme="dark"], [data-theme="hc-light"],
[data-theme="hc-dark"] — and, for the phone, mobile.js's own injected block. Read by test_theme_names.py (every name
defined in all four) and test_palette_pairs.py (the pairs readable as defined) — one reader, so the two can't disagree.
"""
import re

THEMES = {":root": "Light", '[data-theme="dark"]': "Dark", '[data-theme="hc-light"]': "High-contrast light",
          '[data-theme="hc-dark"]': "High-contrast dark"}
PALETTE_BLOCK = r"(?::root|\[data-theme=\"[\w-]+\"\])"


def css_without_comments(text):
    """`text` with its /* … */ comments blanked, line breaks kept."""
    return re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)


def palettes(css, phone_js=None):
    """{theme name: {--name: value}} — every block whose selector is exactly a theme's; phone_js: mobile.js's text (its
    comments already left out) — its own injected block counts too (the phone's names)."""
    out = {t: {} for t in THEMES.values()}
    sources = [css_without_comments(css)]
    if phone_js is not None:
        sources += re.findall(r"""['"`](""" + PALETTE_BLOCK + r"""\s*\{[^}]*\})['"`]""", phone_js)
    for text in sources:
        for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", text):
            t = THEMES.get(sel.strip())
            if t:
                out[t].update((k, v.strip()) for k, v in re.findall(r"(--[\w-]+)\s*:\s*([^;]+);?", body))
    return out


def without_palettes(css):
    """The stylesheet's rules OUTSIDE the four palettes (comments left out)."""
    return re.sub(r"(?:(?<=\})|^)\s*" + PALETTE_BLOCK + r"\s*\{[^{}]*\}", "", css_without_comments(css))
