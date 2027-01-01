# Tests for the logo pictures, the four install files and the pages' icon links (7.39.0, the logo task — TODO id
# 20261228-2010; plan docs/design/plans/sprint-16/plan-logo.md §4, its decided box Ron's, 2026-12-29).
# tags: icons, environment, tier 1
# covers: tools/logo/make_icons.py, tools/logo/built.json, tools/logo/og-words.png, tools/logo/rope-paths.json, environment.js, codeset.js, copy-rules.js, manifest.json, manifest-dev.json, manifest-local.json, manifest-dev-local.json, index.html, features.html, tutorials.html, changelog.html, security.html, readerwrangler.html, reset.html, icons/favicon.ico, icons/og-image.png, icons/logo-transparent.png
# Run: python test/test_icons.py
#
# Every picture is drawn by tools/logo/make_icons.py from the art and from the table of the four looks in environment.js
# (production / dev site / local copy / contributor's local copy). These tests read the files only — no browser: what
# each page really links in each look, and the install file Chrome really reads, is test/ui/test_environment_look.py.
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from harness import check, done, test   # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "tools", "logo"))
import make_icons as mi   # noqa: E402
from PIL import Image, ImageChops   # noqa: E402

PAGES = ["index.html", "features.html", "tutorials.html", "changelog.html", "security.html", "readerwrangler.html",
         "reset.html"]
TABLE = mi.looks()
COLS = mi.colours()
PICTURES = mi.pictures(TABLE, COLS)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def every_picture_at_its_size():
    for path, size, _kind, _src in PICTURES:
        full = os.path.join(ROOT, path)
        if not os.path.isfile(full):
            check(False, f"missing: {path}")
            continue
        with Image.open(full) as im:
            check(im.size == size, f"{path} is {im.size}, should be {size}")
    check(len(PICTURES) == 4 * 8 + 3, f"8 pictures per look x 4 looks + 3 once: {len(PICTURES)}")
    for gone in ("icons/icon-192.png", "icons/icon-512.png"):
        check(not os.path.exists(os.path.join(ROOT, gone)), f"{gone} should be gone (split into any / maskable)")
test("ICON-001", "every picture the generator names exists at its declared pixel size — 8 per look, 4 looks, plus the "
     "transparent logos and the social picture; the old 'any maskable' pictures are gone", every_picture_at_its_size)


def ico_sizes():
    for look in TABLE.values():
        path = mi.folder(look) + mi.ICO_NAME
        with Image.open(os.path.join(ROOT, path)) as im:
            got = sorted(im.info.get("sizes", set()))
        check(got == [(16, 16), (32, 32), (48, 48)], f"{path} holds {got}")
test("ICON-002", "each look's favicon.ico holds 16, 32 and 48", ico_sizes)


def manifests_separate():
    for name, look in TABLE.items():
        path = look["manifest"]
        data = json.loads(read(path))
        icons = data.get("icons", [])
        purposes = sorted((i["purpose"], i["sizes"]) for i in icons)
        check(purposes == [("any", "192x192"), ("any", "512x512"), ("maskable", "192x192"), ("maskable", "512x512")],
              f"{path}: any and maskable as separate entries, 192 and 512 each: {purposes}")
        for i in icons:
            src = i["src"].split("?")[0]
            check(src.startswith(mi.folder(look)) and os.path.isfile(os.path.join(ROOT, src)),
                  f"{path}: {i['src']} should be one of this look's files ({mi.folder(look)})")
            # no ?v= in an install file (2026-12-29): the merge moves a changed file's ?v= in the PAGES only, so a stamp
            # here goes stale; Chrome notices a changed home-screen icon by its content anyway
            check("?" not in i["src"], f"{path}: {i['src']} carries a ?v= — install files name icons plainly")
        check((data["name"], data["short_name"], data["theme_color"], data["id"])
              == (look["appName"], look["appName"], look["titleBar"], look["appId"]),
              f"{path}: name, title-bar colour and id should be the {name} look's: {data}")
test("ICON-003", "each install file lists 'any' and 'maskable' as separate entries (never 'any maskable'), 192 and 512 "
     "each, every one this look's own file; its name, title-bar colour and id are the look's", manifests_separate)


def outside_circle(size):
    """A mask: 255 where a pixel lies wholly outside the safe circle (40 % of the size, one pixel's slack)."""
    m = Image.new("L", (size, size), 0)
    c, r = size / 2, mi.SAFE_RADIUS * size + 1
    px = m.load()
    for y in range(size):
        for x in range(size):
            if math.hypot(x + 0.5 - c, y + 0.5 - c) > r:
                px[x, y] = 255
    return m


def safe_zone():
    masks = {}
    for look in TABLE.values():
        for size in (192, 512):
            path = f"{mi.folder(look)}icon-maskable-{size}.png"
            with Image.open(os.path.join(ROOT, path)) as im:
                im = im.convert("RGB")
            diff = ImageChops.difference(im, mi.maskable_background(look, size, COLS))
            worst = ImageChops.lighter(ImageChops.lighter(*diff.split()[:2]), diff.split()[2])
            mask = masks.setdefault(size, outside_circle(size))
            out = ImageChops.multiply(worst, mask)
            check(out.getextrema()[1] <= 3, f"{path}: something other than the background outside the safe circle "
                                            f"(worst difference {out.getextrema()[1]}, box {out.point(lambda v: 255 if v > 3 else 0).getbbox()})")
test("ICON-004", "the safe zone holds: outside the always-visible circle (40 % of the size) every maskable icon is only "
     "its background — the navy square and its banner's band", safe_zone)


def apple_opaque_any_clear():
    for look in TABLE.values():
        pre = mi.folder(look)
        with Image.open(os.path.join(ROOT, pre + "apple-touch-icon.png")) as im:
            check(im.size == (180, 180) and im.mode == "RGB", f"{pre}apple-touch-icon.png: an opaque 180 square "
                                                               f"(iPhone turns clear corners black): {im.size} {im.mode}")
        for name in ("favicon-16.png", "favicon-32.png", "icon-any-192.png", "icon-any-512.png"):
            with Image.open(os.path.join(ROOT, pre + name)) as im:
                im = im.convert("RGBA")
                w, h = im.size
                corners = [im.getpixel(p)[3] for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))]
                check(corners == [0, 0, 0, 0] and im.getpixel((w // 2, h // 2))[3] == 255,
                      f"{pre}{name}: clear corners, solid middle (the rounded tile): corners {corners}")
        for size in (192, 512):
            with Image.open(os.path.join(ROOT, f"{pre}icon-maskable-{size}.png")) as im:
                check(im.mode == "RGB", f"{pre}icon-maskable-{size}.png: a full square, no clear pixels ({im.mode})")
test("ICON-005", "the Apple icons are opaque 180 x 180 squares, the maskable ones full squares; the 'any' icons have "
     "clear corners (the rounded tile)", apple_opaque_any_clear)


def social_picture():
    with Image.open(os.path.join(ROOT, "icons/og-image.png")) as im:
        im = im.convert("RGB")
    check(im.size == mi.OG_SIZE, f"og-image.png is {im.size}")
    with Image.open(mi.OG_WORDS) as words:
        words = words.convert("RGB")
    x, y = mi.OG_WORDS_AT
    placed = im.crop((x, y, x + words.width, y + words.height))
    check(ImageChops.difference(placed, words).getbbox() is None, "today's words are not pixel-exact on the new picture")
    check(im.getpixel((2, 2)) == (219, 234, 254), f"the background should be today's pale blue: {im.getpixel((2, 2))}")
    html = read("index.html")
    stamp = re.search(r'href="icons/favicon\.ico\?v=([^"]+)"', html)
    check(stamp, "index.html's icon block has no ?v= on favicon.ico")
    want = f"https://readerwrangler.com/icons/og-image.png?v={stamp.group(1) if stamp else ''}"
    for prop in ("og:image", "twitter:image"):
        m = re.search(r'<meta property="' + prop + r'" content="([^"]+)"', html)
        check(m and m.group(1) == want, f"index.html {prop} should be {want}: {m and m.group(1)}")
test("ICON-006", "the social picture is 1200 x 630 on today's pale blue with today's words pixel-exact; og:image and "
     "twitter:image point at it with the same ?v= as the page's icons", social_picture)


BLOCK = re.compile(r"[ \t]*<!-- The icons.*?<script src=\"environment\.js\?v=[^\"]+\"></script>\n", re.S)


def page_heads_identical():
    blocks = {}
    for page in PAGES:
        html = read(page)
        found = BLOCK.findall(html)
        check(len(found) == 1, f"{page}: {len(found)} icon blocks (should be exactly one)")
        if not found:
            continue
        blocks[page] = found[0]
        head = html.split("</head>")[0]
        check(head.index(found[0]) > head.index("</title>"), f"{page}: the block comes after the title (it prefixes it)")
        links = re.findall(r'<link rel="(?:icon|apple-touch-icon|shortcut icon)"[^>]*>', html)
        check(all(lnk in found[0] for lnk in links), f"{page}: an icon link outside the block: {links}")
        manifests = re.findall(r'<link rel="manifest"[^>]*>', html)
        if page == "readerwrangler.html":
            check(manifests == ['<link rel="manifest" href="manifest.json">'], f"{page}: one install file, production's, "
                                                                             f"no ?v= (its address never changes): {manifests}")
            before = head[:head.index(found[0])]
            check('<link rel="manifest"' in before and 'name="theme-color" content="#dbeafe"' in before
                  and 'name="apple-mobile-web-app-title" content="ReaderWrangler"' in before,
                  f"{page}: the install file, pale-blue title bar and home-screen name come before the block (it swaps them)")
        else:
            check(not manifests, f"{page}: only the app page links an install file: {manifests}")
    if blocks:
        first = blocks[PAGES[0]]
        for page, b in blocks.items():
            check(b == first, f"{page}'s icon block differs from {PAGES[0]}'s:\n{b}\nvs\n{first}")
        hrefs = re.findall(r'href="([^"]+)"', first)
        stamps = {h.split("?v=")[-1] for h in hrefs if "?v=" in h}
        check(sorted(h.split("?")[0] for h in hrefs) == sorted(f"icons/{n}" for n in
                                      ("favicon.ico", "favicon-32.png", "favicon-16.png", "apple-touch-icon.png"))
              and len(stamps) == 1 and all("?v=" in h for h in hrefs),
              f"the block links production's four icons, all with one ?v= (the merge moves it with the files): {hrefs}")
        # 7.41.0 (TODO 20261231-1640) - its scripts, in order: which code set (codeset.js — serve.py answers it on a local
        # server), the rules it follows (copy-rules.js), then environment.js, which reads both
        scripts = re.findall(r'<script src="([^"?]+)\?v=[^"]+"></script>', first)
        check(scripts == ["codeset.js", "copy-rules.js", "environment.js"],
              f"the block's scripts: codeset.js, copy-rules.js, then environment.js: {scripts}")
test("ICON-007", "all seven pages carry the identical icon block — production's icons by default, every ?v= the same, "
     "then codeset.js, copy-rules.js and environment.js — after the title; the app page alone links the install file",
     page_heads_identical)


def manifests_from_table():
    for look in TABLE.values():
        got = read(look["manifest"]).replace("\r\n", "\n")
        check(got == mi.manifest_text(look), f"{look['manifest']} isn't what the generator writes from environment.js "
                                             f"— run py tools/logo/make_icons.py")
    on_disk = sorted(f for f in os.listdir(ROOT) if re.fullmatch(r"manifest(-[a-z-]+)?\.json", f))
    check(on_disk == sorted(look["manifest"] for look in TABLE.values()), f"an install file no look names: {on_disk}")
test("ICON-008", "the four install files are exactly what the generator writes from environment.js's table (names, "
     "colours, folders, ids) — and no other", manifests_from_table)


def generator_is_the_source():
    rec = json.loads(read("tools/logo/built.json"))
    check((rec.get("art"), rec.get("rope")) == (mi.ART, mi.ROPE),
          f"the pictures were built with art {rec.get('art')}, rope {rec.get('rope')} — the "
          f"generator now says {mi.ART}, {mi.ROPE}: run py tools/logo/make_icons.py")
    pics = rec.get("pictures", {})
    for path, _size, kind, sources in PICTURES:
        r = pics.get(path)
        if not r:
            check(False, f"{path}: not in the record — run py tools/logo/make_icons.py")
            continue
        check(r["source"] == mi.source_fingerprint(kind, sources),
              f"{path}: the generator now draws it differently than when it was built — run py tools/logo/make_icons.py")
        if os.path.isfile(os.path.join(ROOT, path)):
            check(r["file"] == mi.file_fingerprint(path), f"{path} was changed since the generator wrote it (by hand?)")
    check(sorted(pics) == sorted(p for p, *_ in PICTURES), "the record names pictures the generator no longer makes")
    made = {p for p, *_ in PICTURES}
    for dirpath, _dirs, files in os.walk(os.path.join(ROOT, "icons")):
        for f in files:
            rel = os.path.relpath(os.path.join(dirpath, f), ROOT).replace("\\", "/")
            if f.endswith((".png", ".ico")):
                check(rel in made, f"{rel}: a picture in icons/ the generator doesn't make")
test("ICON-009", "the generator is the source: every picture is the one it drew from today's art and table (its record, "
     "tools/logo/built.json), unchanged since — and icons/ holds no picture it doesn't make", generator_is_the_source)


def the_decided_looks():
    want = {   # decided item 6 (Ron, 2026-12-29) — the table's words and colours, as agreed
        "prod": ("ReaderWrangler", "", "#dbeafe", False, None),
        "dev": ("RW DEV", "DEV · ", "#ffedd5", True, "DEV"),
        "local": ("RW LOCAL", "LOCAL · ", "#dbeafe", False, "LOCAL"),
        "dev-local": ("RW DEV LOCAL", "DEV LOCAL · ", "#ffedd5", True, "LOCAL"),
    }
    got = {k: (v["appName"], v["tabPrefix"], v["titleBar"], v["dev"], v["banner"]) for k, v in TABLE.items()}
    check(got == want, f"the four looks differ from decided item 6:\n{got}")
    check(TABLE["prod"]["folder"] == "" and TABLE["prod"]["manifest"] == "manifest.json",
          "production keeps icons/ and manifest.json (web.dev: never move the install file)")
    check(TABLE["prod"]["appId"] == "/readerwrangler.html"
          and TABLE["dev"]["appId"] == "/readerwranglerdev/readerwrangler.html",
          "production and the dev site keep the ids Chrome gives their installs today")
    check(TABLE["local"]["appId"] != TABLE["dev-local"]["appId"], "the two local looks share an address: two ids")
    check(mi.ART in mi.ARTS and mi.ROPE in mi.ROPES, f"the art and rope settings name a choice: {mi.ART}, {mi.ROPE}")
test("ICON-010", "the four looks are decided item 6's: names, tab prefixes, title-bar colours, frames, banners; "
     "production's folder and install file stay; the ids keep today's installs", the_decided_looks)

done()
