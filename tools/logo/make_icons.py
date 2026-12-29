r"""make_icons.py — THE source of every ReaderWrangler logo picture and the four install files (the logo task, TODO id
20261228-2010; plan: docs/design/plans/sprint-16/plan-logo.md — its decided box, Ron 2026-12-29).

    py tools/logo/make_icons.py              rebuild every picture, the install files (manifest*.json) and the record
    py tools/logo/make_icons.py --colours    the rope-colour comparison page only (temp/logo-colours/, git-ignored)

What it draws: Ron's own Canva rope (rope-paths.json — the two paths of canva-original.svg, his "ReaderWranglerWordless
(500 x 500 px)" file, unchanged but recoloured, its tail reshaped below the honda) with standing books inside the loop,
on a navy tile. The art choice is ONE setting (ART, below); so is the rope's colour (ROPE).

The four looks — production / dev site / a local copy / a contributor's local copy — are NOT written here: they are the
table in environment.js (between its LOOKS markers, plain JSON), the same table the pages read to choose their icons. So
an install file, an icon and a page can't disagree about a name, a colour or a folder.

Per look it writes (icons/ for production, icons/<folder>/ for the others):
  favicon.ico (16+32+48), favicon-16.png, favicon-32.png  the "any" picture: a rounded navy tile, clear corners
  icon-any-192.png, icon-any-512.png                     the same, for the install file's "any" entries
  icon-maskable-192.png, icon-maskable-512.png           a full navy square, the art inside the always-visible circle
                                                         (40 % of the size) — for Android's masked shapes
  apple-touch-icon.png (180)                             the full square — iPhone rounds it itself
  manifest*.json (at the root)                           the install file
and once: logo-transparent.png (500) and logo-transparent-32.png (the art alone, no tile), og-image.png (the social
picture: today's pale blue and today's words — cut pixel-exact from the old picture into og-words.png — with the art).

The looks: a dev look ("dev": true) gets an orange frame at the tile's edge — on the maskable icons a ring just inside
the circle; a "banner" gets a band across the bottom (DEV orange, LOCAL yellow) with its word from 48 px up, a plain
stripe at 16 and 32 (decided item 3: letters are a smear there).

Pictures are drawn as SVG here and turned into PNGs by hidden Chrome (Playwright, as the screen tests launch it); the
.ico by Pillow. tools/logo/built.json records, for every picture, a fingerprint of what it was drawn from and of the file
itself: test/test_icons.py ICON-009 fails when the table or the art changed without a rebuild, or a picture was changed
by hand. Chrome may draw a byte or two differently after an update — so the record, not a byte comparison of a fresh
render, is the test.
"""
import argparse
import functools
import hashlib
import io
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import whole_file  # noqa: E402  (the one way a tool writes a file whole — Law 22)

# ---- THE TWO CHOICES -------------------------------------------------------------------------------------------------
ART = "E"            # "E": six tall books · "D": five (Ron's final pick pending — swapping the art is this one line)
ROPE = "today"       # "today": today's hemp · "lighter": a lighter hemp with a mid-brown outline (the comparison page)
# No icon stamp of the generator's own (2026-12-29): the pages' icon links carry the app's ?v= like every other file —
# the merge moves a changed file's ?v= there by itself — and the install files name their icons plainly (Chrome notices
# a changed home-screen icon by its content). A separate stamp went stale at the 7.39.0 merge.

ROPES = {
    "today": {"hemp": "#c9a26b", "outline": "#4a3420"},
    "lighter": {"hemp": "#dcbf8f", "outline": "#8a5a2b"},
}
NAVY, BOOK_OUTLINE = "#1f3a5b", "#13253b"      # the tile, and the books' outline on it
CLEAR_BOOK_OUTLINE = "#2b3b52"                 # the books' outline with no tile behind (the pale-tile variant's)
OG_BACKGROUND = "#dbeafe"                      # the social picture's pale blue — the words were cut on it

ENV_JS = os.path.join(ROOT, "environment.js")
RECORD = os.path.join(HERE, "built.json")
OG_WORDS = os.path.join(HERE, "og-words.png")  # cut from the old icons/og-image.png (box x 445-1145, y 285-456)
OG_WORDS_AT = (468, 230)                       # where the words go on the new picture (their box's top-left)
OG_ART_BOX = (34, 105, 420)                     # the art's square box on the social picture: x, y, size

# The pictures each look gets: (file, size, shape). Shapes: "any" (rounded tile, clear corners), "maskable" (full square,
# art inside the circle), "apple" (full square, the "any" drawing on it — iPhone rounds it).
LOOK_FILES = [
    ("favicon-16.png", 16, "any"),
    ("favicon-32.png", 32, "any"),
    ("icon-any-192.png", 192, "any"),
    ("icon-any-512.png", 512, "any"),
    ("icon-maskable-192.png", 192, "maskable"),
    ("icon-maskable-512.png", 512, "maskable"),
    ("apple-touch-icon.png", 180, "apple"),
]
ICO_NAME, ICO_SIZES = "favicon.ico", (16, 32, 48)
ONCE_FILES = [("logo-transparent.png", 500), ("logo-transparent-32.png", 32)]
OG_NAME, OG_SIZE = "og-image.png", (1200, 630)

# Geometry, as fractions of the picture's size.
TILE_RX = 0.22           # the rounded tile's corner
ART_MARGIN = 30 / 512    # the art's margin on the tile (round 4's)
MASKABLE_SCALE = 0.85    # the art on a maskable icon: farthest pixel 46.7 % of the size from the centre x 0.85 = 39.7 %
SAFE_RADIUS = 0.40       # the always-visible circle (web.dev "maskable-icon")
FRAME_WIDTH = 0.055      # the dev look's frame on the tile (at least 2 px)
RING_WIDTH = 0.04        # ... and its ring on a maskable icon, its outer edge at RING_OUTER
RING_OUTER = 0.395
BAND_TOP = 0.76          # the banner on the tile: from here to the tile's bottom edge
MASK_BAND = (0.68, 0.84)  # ... and on a maskable icon (edge to edge, over the tail's end; its word inside the circle)
WORD_FROM = 48           # the banner's word from this size up; below, a plain stripe
WORD_FONT = "'Segoe UI', Arial, sans-serif"

# ---- the art (round 4 of temp/logo-work/canva/make.py, unchanged in shape) ------------------------------------------
HONDA_X, Y0 = 200.0, 136.0          # the honda's centre x, and the line below which the tail is reshaped (viewBox units)
TAIL = (1.35, 0.62)                 # tail B: stretched sideways x1.35, compressed vertically x0.62 (blunt end)
FIVE = [
    {"w": 50, "h": 195, "fill": "#f3efe4", "dark": "#c9c1ae"},
    {"w": 40, "h": 220, "fill": "#a9d4e6", "dark": "#6fa3bd"},
    {"w": 56, "h": 175, "fill": "#6fa8dc", "dark": "#3f78ad"},
    {"w": 44, "h": 205, "fill": "#f3efe4", "dark": "#c9c1ae"},
    {"w": 42, "h": 182, "fill": "#a9d4e6", "dark": "#6fa3bd", "lean": -10, "gap": 28},
]
SIX = FIVE[:4] + [{"w": 46, "h": 168, "fill": "#6fa8dc", "dark": "#3f78ad"}] + FIVE[4:]
ARTS = {"D": FIVE, "E": SIX}
KX, KY, FLOOR, LOOP_MID = 0.72, 0.88, 120.0, 172.0
# In front of the books: everything below the loop's middle (from its 9 o'clock to its 3 o'clock), plus honda and tail.
FRONT_CLIP = "M -20 62 C 60 74, 140 84, 200 84 C 260 84, 300 76, 365 66 L 365 400 L -20 400 Z"
# The blunt end: the tail's taper cut off where the rope is still full width, and a rounded end put on.
CUT = "M -60 -260 H 420 V 420 H -60 Z M 228 225 H 262 V 241 H 228 Z"
CAP = (262.0, 231.6)


def _rope_paths():
    with open(os.path.join(HERE, "rope-paths.json"), encoding="utf-8") as f:
        return json.load(f)


def _warp_d(d, fn):
    out, nums = [], re.findall(r"[MCZ]|-?\d*\.?\d+(?:e-?\d+)?", d)
    i = 0
    while i < len(nums):
        tok = nums[i]
        if tok in "MCZ":
            out.append(tok)
            i += 1
            continue
        nx, ny = fn(float(nums[i]), float(nums[i + 1]))
        out.append(f"{nx:.3f} {ny:.3f}")
        i += 2
    return " ".join(out)


def _tail_warp(sx, sy, ramp=26.0):
    """Below Y0: vertical distances from Y0 scaled by sy, horizontal distances from the honda by sx — each blended in over
    `ramp` units, so the rope leaves the honda unchanged and bends smoothly into the new shape."""
    def fn(x, y):
        if y <= Y0:
            return x, y
        d = y - Y0
        u = min(1.0, d / ramp)
        u = u * u * (3 - 2 * u)                          # smoothstep
        if d <= ramp:                                    # a slope going from 1 to sy over the ramp, integrated
            ny = Y0 + d - (1 - sy) * (d * d / (2 * ramp))
        else:
            ny = Y0 + ramp - (1 - sy) * ramp / 2 + (d - ramp) * sy
        return HONDA_X + (x - HONDA_X) * (1 + (sx - 1) * u), ny
    return fn


def _span(bks):
    return sum(b["w"] * KX + b.get("gap", 0) * KX for b in bks)


def _books(bks, outline):
    out, x = [], LOOP_MID - _span(bks) / 2
    for b in bks:
        x += b.get("gap", 0) * KX
        w, h = b["w"] * KX, b["h"] * KY
        y = FLOOR - h
        tf = f' transform="rotate({b["lean"]} {x:.2f} {FLOOR})"' if "lean" in b else ""
        out.append(
            f'<g{tf}><rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="1.8" fill="{b["fill"]}" '
            f'stroke="{outline}" stroke-width="1.8"/>'
            f'<rect x="{x + 1.8:.2f}" y="{y + 8:.2f}" width="{w - 3.6:.2f}" height="3.2" fill="{b["dark"]}"/>'
            f'<rect x="{x + 1.8:.2f}" y="{FLOOR - 13:.2f}" width="{w - 3.6:.2f}" height="3.2" fill="{b["dark"]}"/>'
            f'<rect x="{x + w * 0.22:.2f}" y="{y + h * 0.28:.2f}" width="{w * 0.56:.2f}" height="2.6" rx="1.3" '
            f'fill="{b["dark"]}"/>'
            f'<rect x="{x + w * 0.22:.2f}" y="{y + h * 0.28 + 6:.2f}" width="{w * 0.56:.2f}" height="2.6" rx="1.3" '
            f'fill="{b["dark"]}"/>'
            f'</g>')
        x += w
    return "".join(out)


@functools.lru_cache(maxsize=None)
def art(book_outline, art=None, rope=None):
    """The art in its own units: (defs, drawing, (minx, miny, maxx, maxy)). The whole rope is drawn behind the books,
    then the rope again clipped to the part in front of them, so the loop goes around them with no seam."""
    bks, colours = ARTS[art or ART], ROPES[rope or ROPE]
    paths = _rope_paths()
    fn = _tail_warp(*TAIL)
    dark, body = _warp_d(paths["dark"], fn), _warp_d(paths["body"], fn)
    nums = [float(n) for n in re.findall(r"-?\d*\.?\d+", dark)]
    xs, ys = nums[0::2], nums[1::2]
    bbox = (min(xs), min(min(ys), FLOOR - max(b["h"] for b in bks) * KY), max(xs), max(ys))
    cx, cy = CAP
    hemp, outline = colours["hemp"], colours["outline"]
    # the rounded end goes UNDER the rope: the rope covers its right half, so only the round end shows past the cut
    rope_svg = (f'<circle cx="{cx}" cy="{cy}" r="5.7" fill="{outline}"/>'
                f'<circle cx="{cx + 0.4}" cy="{cy}" r="3.1" fill="{hemp}"/>'
                f'<g clip-path="url(#cut)"><path fill="{outline}" d="{dark}"/><path fill="{hemp}" d="{body}"/></g>')
    defs = (f'<clipPath id="front"><path d="{FRONT_CLIP}"/></clipPath>'
            f'<clipPath id="cut"><path d="{CUT}" clip-rule="evenodd"/></clipPath>')
    return defs, f'{rope_svg}{_books(bks, book_outline)}<g clip-path="url(#front)">{rope_svg}</g>', bbox


def _placed(drawing, bbox, x0, y0, box, margin):
    """The drawing fitted into the square box (x0, y0, box) with `margin` on its longer side, centred."""
    minx, miny, maxx, maxy = bbox
    scale = (box - 2 * margin) / max(maxx - minx, maxy - miny)
    tx = x0 + (box - (maxx - minx) * scale) / 2 - minx * scale
    ty = y0 + (box - (maxy - miny) * scale) / 2 - miny * scale
    return f'<g transform="translate({tx:.3f} {ty:.3f}) scale({scale:.5f})">{drawing}</g>'


def _svg(w, h, defs, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<defs>{defs}</defs>{body}</svg>')


# ---- the looks (environment.js's table) ------------------------------------------------------------------------------
def _block(text, name):
    m = re.search(r"/\* " + name + r"-BEGIN \*/(.*?)/\* " + name + r"-END \*/", text, re.S)
    if not m:
        raise SystemExit(f"environment.js has no {name}-BEGIN / {name}-END block — the table this generator reads")
    return json.loads(m.group(1))


def looks(env_js=None):
    """{name: look} — the table in environment.js, in its order."""
    if env_js is None:
        with open(ENV_JS, encoding="utf-8") as f:
            env_js = f.read()
    return _block(env_js, "LOOKS")


def colours(env_js=None):
    """The looks' own colours (orange, yellow, …) from environment.js."""
    if env_js is None:
        with open(ENV_JS, encoding="utf-8") as f:
            env_js = f.read()
    return _block(env_js, "COLOURS")


def folder(look):
    """The look's icon folder, repo-relative with a trailing slash: icons/ or icons/dev/ …"""
    return "icons/" + (look["folder"] + "/" if look["folder"] else "")


def banner_rows(size, shape):
    """The banner's rows in pixels (top, bottom) — whole pixels, so its edges are crisp and the safe-zone test exact."""
    if shape == "maskable":
        return round(MASK_BAND[0] * size), round(MASK_BAND[1] * size)
    return round(BAND_TOP * size), size


def frame_width(size):
    return max(2, round(FRAME_WIDTH * size))


def _word(text, size, cx, top, bottom, max_width, fill, shape):
    """The banner's word, centred in the band's visible part, as large as fits."""
    h = bottom - top
    font = min(h * 0.74, max_width / (0.70 * len(text) + 0.06 * (len(text) - 1)))
    baseline = (top + bottom) / 2 + 0.36 * font
    if shape == "maskable":    # its four corners inside the always-visible circle
        half_w, c = (0.70 * len(text) + 0.06 * (len(text) - 1)) * font / 2, size / 2
        for y in (baseline - 0.72 * font, baseline):
            if math.hypot(half_w, y - c) > (SAFE_RADIUS - 0.02) * size:
                raise SystemExit(f"the banner's word {text!r} would leave the safe circle at {size} px")
    return (f'<text x="{cx:.2f}" y="{baseline:.2f}" text-anchor="middle" font-family="{WORD_FONT}" font-weight="700" '
            f'font-size="{font:.2f}" letter-spacing="{0.06 * font:.2f}" fill="{fill}">{text}</text>')


def look_svg(look, size, shape, cols=None, art_choice=None, rope=None):
    """One icon of one look, as SVG text."""
    cols = cols or colours()
    s = size
    defs, drawing, bbox = art(BOOK_OUTLINE, art_choice, rope)
    rx = TILE_RX * s
    defs += f'<clipPath id="tile"><rect width="{s}" height="{s}" rx="{rx:.2f}"/></clipPath>'
    tile_rx = f' rx="{rx:.2f}"' if shape == "any" else ""        # the maskable and Apple icons are full squares
    parts = [f'<rect width="{s}" height="{s}"{tile_rx} fill="{NAVY}"/>']
    if shape == "maskable":
        box = s * MASKABLE_SCALE
        ring = ""
        if look["dev"]:
            w = RING_WIDTH * s
            ring = (f'<circle cx="{s / 2}" cy="{s / 2}" r="{RING_OUTER * s - w / 2:.2f}" fill="none" '
                    f'stroke="{cols["orange"]}" stroke-width="{w:.2f}"/>')
        parts.append(ring)                               # behind the art: the rope's ends cross it, nothing is cut
        parts.append(_placed(drawing, bbox, (s - box) / 2, (s - box) / 2, box, ART_MARGIN * box))
    else:
        parts.append(_placed(drawing, bbox, 0, 0, s, ART_MARGIN * s))
    if look["banner"]:
        colour = cols["orange"] if look["banner"] == "DEV" else cols["yellow"]
        ink = "#ffffff" if look["banner"] == "DEV" else NAVY
        top, bottom = banner_rows(s, shape)
        if shape == "maskable":
            parts.append(f'<rect x="0" y="{top}" width="{s}" height="{bottom - top}" fill="{colour}"/>')
            if s >= WORD_FROM:
                parts.append(_word(look["banner"], s, s / 2, top, bottom, 2 * 0.30 * s, ink, shape))
        else:
            parts.append(f'<rect x="0" y="{top}" width="{s}" height="{bottom - top}" fill="{colour}" '
                         f'clip-path="url(#tile)"/>')
            if s >= WORD_FROM:
                fw = frame_width(s) if look["dev"] else 0
                seen_bottom = s - max(fw, 0.04 * s)
                parts.append(_word(look["banner"], s, s / 2, top, seen_bottom, s - 2 * max(fw, 0.16 * s), ink, shape))
    if look["dev"] and shape != "maskable":
        w = frame_width(s)
        parts.append(f'<rect x="{w / 2}" y="{w / 2}" width="{s - w}" height="{s - w}" rx="{rx - w / 2:.2f}" '
                     f'fill="none" stroke="{cols["orange"]}" stroke-width="{w}"/>')
    return _svg(s, s, defs, "".join(parts))


def clear_svg(size, art_choice=None, rope=None):
    """The art alone on a clear background (logo-transparent*.png)."""
    defs, drawing, bbox = art(CLEAR_BOOK_OUTLINE, art_choice, rope)
    return _svg(size, size, defs, _placed(drawing, bbox, 0, 0, size, max(1, 0.03 * size)))


def og_svg():
    """The social picture without its words: the pale blue and the art on the left (the words are pasted after)."""
    w, h = OG_SIZE
    defs, drawing, bbox = art(CLEAR_BOOK_OUTLINE)
    x, y, box = OG_ART_BOX
    return _svg(w, h, defs, f'<rect width="{w}" height="{h}" fill="{OG_BACKGROUND}"/>'
                            + _placed(drawing, bbox, x, y, box, 0))


def maskable_background(look, size, cols=None):
    """What a maskable icon must be outside the safe circle (test ICON-004): the navy square, plus the banner's rows.
    A Pillow picture — no browser."""
    from PIL import Image, ImageDraw
    cols = cols or colours()
    im = Image.new("RGB", (size, size), NAVY)
    if look["banner"]:
        top, bottom = banner_rows(size, "maskable")
        ImageDraw.Draw(im).rectangle([0, top, size - 1, bottom - 1],
                                     fill=cols["orange"] if look["banner"] == "DEV" else cols["yellow"])
    return im


# ---- what gets written -----------------------------------------------------------------------------------------------
def manifest_name(look):
    return look["manifest"]


def manifest_text(look):
    """The install file of one look, exactly as written."""
    pre = folder(look)
    icons = [(f"icon-{p}-{n}.png", n, p) for p in ("any", "maskable") for n in (192, 512)]
    rows = ",\n".join(
        f'    {{ "src": "{pre}{f}", "sizes": "{n}x{n}", "type": "image/png", "purpose": "{p}" }}'
        for f, n, p in icons)
    head = {"id": look["appId"], "name": look["appName"], "short_name": look["appName"],
            "start_url": "readerwrangler.html", "display": "standalone",
            "background_color": look["titleBar"], "theme_color": look["titleBar"]}
    lines = [f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}," for k, v in head.items()]
    return "{\n" + "\n".join(lines) + '\n  "icons": [\n' + rows + "\n  ]\n}\n"


def pictures(table=None, cols=None):
    """Every picture: [(repo path, (w, h), kind, sources)] — kind "png" (one SVG), "ico" (three SVGs), "og" (an SVG + the
    words). sources: the SVG text(s) it is drawn from."""
    table = table or looks()
    cols = cols or colours()
    out = []
    for look in table.values():
        pre = folder(look)
        for name, size, shape in LOOK_FILES:
            out.append((pre + name, (size, size), "png", [look_svg(look, size, shape, cols)]))
        out.append((pre + ICO_NAME, (48, 48), "ico", [look_svg(look, n, "any", cols) for n in ICO_SIZES]))
    for name, size in ONCE_FILES:
        out.append(("icons/" + name, (size, size), "png", [clear_svg(size)]))
    out.append(("icons/" + OG_NAME, OG_SIZE, "og", [og_svg()]))
    return out


def source_fingerprint(kind, sources):
    h = hashlib.sha256()
    for s in sources:
        h.update(s.encode("utf-8"))
        h.update(b"\0")
    if kind == "og":
        with open(OG_WORDS, "rb") as f:
            h.update(f.read())
        h.update(repr(OG_WORDS_AT).encode())
    return h.hexdigest()


def file_fingerprint(path):
    with open(os.path.join(ROOT, path), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ---- drawing (hidden Chrome) -----------------------------------------------------------------------------------------
class Renderer:
    """One hidden Chrome for a whole run. png(svg) -> PNG bytes at the SVG's own pixel size, clear where it's clear."""
    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(channel="chrome", headless=True)
        self._page = self._browser.new_page(viewport={"width": 1300, "height": 700}, device_scale_factor=1)
        return self

    def png(self, svg):
        self._page.set_content(f'<!doctype html><html><body style="margin:0;background:transparent">{svg}</body></html>')
        self._page.evaluate("document.fonts.ready")
        return self._page.locator("svg").first.screenshot(omit_background=True)

    def __exit__(self, *exc):
        self._browser.close()
        self._pw.stop()


def _image(png_bytes, opaque):
    from PIL import Image
    im = Image.open(io.BytesIO(png_bytes))
    im.load()
    return im.convert("RGB" if opaque else "RGBA")


def _png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def build(say=print):
    """Draw every picture, write the install files and the record."""
    from PIL import Image
    table, cols = looks(), colours()
    record = {}
    with Renderer() as r:
        for path, size, kind, sources in pictures(table, cols):
            if kind == "png":
                opaque = os.path.basename(path).startswith(("icon-maskable", "apple-touch"))
                data = _png_bytes(_image(r.png(sources[0]), opaque))
            elif kind == "ico":
                ims = [_image(r.png(s), False) for s in sources]       # 16, 32, 48 — each drawn at its own size
                buf = io.BytesIO()
                ims[-1].save(buf, format="ICO", sizes=[im.size for im in ims], append_images=ims[:-1])
                data = buf.getvalue()
            else:                                                      # the social picture: drawn, then the words
                im = _image(r.png(sources[0]), True)
                im.paste(Image.open(OG_WORDS).convert("RGB"), OG_WORDS_AT)
                data = _png_bytes(im)
            whole_file.write(os.path.join(ROOT, path), data)
            record[path] = {"source": source_fingerprint(kind, sources), "file": hashlib.sha256(data).hexdigest()}
            say(f"  {path}  ({size[0]}x{size[1]}, {len(data):,} bytes)")
    for look in table.values():
        whole_file.write(os.path.join(ROOT, manifest_name(look)), manifest_text(look), newline="\n")
        say(f"  {manifest_name(look)}")
    whole_file.write(RECORD, json.dumps({"art": ART, "rope": ROPE, "pictures": record},
                                        indent=1, sort_keys=True) + "\n", newline="\n")
    say(f"  {os.path.relpath(RECORD, ROOT)}")


# ---- the rope-colour comparison page (decided item 7; for Ron's eye) -------------------------------------------------
def colour_page(out_dir=None, say=print):
    """temp/logo-colours/index.html: today's rope vs a lighter hemp with a mid-brown outline, each on the plain navy tile
    and with the dev look's orange frame, at 512/192/48/32/16 — real PNGs, as the icons would be."""
    out_dir = out_dir or os.path.join(ROOT, "temp", "logo-colours")
    os.makedirs(out_dir, exist_ok=True)
    table, cols = looks(), colours()
    sizes = [512, 192, 48, 32, 16]
    rows = []
    with Renderer() as r:
        for rope in ("today", "lighter"):
            framed = dict(table["prod"], dev=True)          # the dev sets' frame, its banner left off to show the rope
            for look_name, look, label in (("plain", table["prod"], "the plain navy tile"),
                                           ("framed", framed, "the dev sets&rsquo; orange frame (banner left off)")):
                cells = []
                for s in sizes:
                    name = f"{rope}-{look_name}-{s}.png"
                    whole_file.write(os.path.join(out_dir, name),
                                     _png_bytes(_image(r.png(look_svg(look, s, "any", cols, rope=rope)), False)))
                    shown = 256 if s == 512 else s
                    cells.append(f'<figure><img src="{name}" width="{shown}" height="{shown}" alt="">'
                                 f'<figcaption>{s} px{" (shown at 256)" if s == 512 else ""}</figcaption></figure>')
                    if s <= 48:
                        cells.append(f'<figure><img class="zoom" src="{name}" width="{s * 4}" height="{s * 4}" alt="">'
                                     f'<figcaption>{s} px, enlarged x4</figcaption></figure>')
                c = ROPES[rope]
                rows.append(f'<h2>{"Today&rsquo;s rope" if rope == "today" else "Lighter rope"} '
                            f'<small>(rope {c["hemp"]}, outline {c["outline"]})</small> &mdash; {label}</h2>'
                            f'<div class="row">{"".join(cells)}</div>')
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Rope colours — for Ron</title>
<style>body{{margin:0;padding:24px 32px 48px;font:15px/1.5 "Segoe UI",system-ui,sans-serif;background:#f4f6fa;color:#1c2230}}
h1{{font-size:24px;margin:0 0 4px}}h2{{font-size:17px;margin:30px 0 8px}}small{{font-weight:400;color:#5b6577}}
p{{max-width:900px;color:#5b6577}}.row{{display:flex;align-items:flex-end;gap:22px;flex-wrap:wrap}}
figure{{margin:0;display:grid;justify-items:center;gap:4px}}figcaption{{font-size:12px;color:#5b6577}}
img.zoom{{image-rendering:pixelated}}</style></head><body>
<h1>The rope&rsquo;s colour &mdash; today&rsquo;s or lighter?</h1>
<p>Art {ART} ({len(ARTS[ART])} books). Each picture is the real icon file at that size. Today&rsquo;s colours stay until you pick:
switching is one line in tools/logo/make_icons.py (ROPE = "lighter").</p>
{''.join(rows)}
</body></html>"""
    whole_file.write(os.path.join(out_dir, "index.html"), page, newline="\n")
    say(os.path.join(out_dir, "index.html"))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Draw ReaderWrangler's logo pictures and write its install files.")
    ap.add_argument("--colours", action="store_true", help="only the rope-colour comparison page (temp/logo-colours/)")
    a = ap.parse_args(argv)
    if a.colours:
        colour_page()
    else:
        print(f"Art {ART}, rope {ROPE}:")
        build()
    return 0


if __name__ == "__main__":
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)   # the pytools submodule is at the project root
    try:
        from pytools.keepopen import run
    except ImportError:
        print("make_icons.py needs the pytools submodule. In the project folder run:\n"
              "    git submodule update --init\nthen start it again.", file=sys.stderr)
        sys.exit(1)
    run(main)
