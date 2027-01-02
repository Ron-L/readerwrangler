"""
test/ui/surfaces.py — THE catalogue of everything a person reads, and how a test opens each (TODO "Every window, menu and
panel readable in all four themes", Ron 2026-12-07, Decided items 1–3). ONE list, read by two tests:

    test/test_surfaces_listed.py   tier 1, no browser — every menu, window, box, popup, note and site page in the code has
                                   an entry here (a new one can't be born unchecked: the commit that adds it fails until
                                   it's listed)
    test/ui/test_readable.py       tier 2 — opens every entry in all four themes and measures every piece of text in it
                                   (rw.App.readings — 4.5:1, or 3:1 for large text)

Phase 1 (7.35.0): MENUS — the menu bar's menus and their sub-menus, every right-click menu and its sub-menus, and every
button that opens a menu (the filter bar's, the sort pickers', Save ▾, the book window's Share ▾). Phase 2 (sprint 16,
7.38.0): every WINDOW (<Dialog>, by its name), every old-style BOX builder, the other POPUPS (the hover cards too), each
kind of NOTE (toast), the SITE PAGES — each with its finder (found_in_code_2, site_pages). Next sprint: the strips and the
phone's screens. What isn't measured yet is listed in LATER, each with why, so the completeness check already covers
every surface in the code: nothing is silently left out.

A surface:
    name     what a person would call it
    kind     'menu' | 'submenu' (phase 1); 'window' (a <Dialog>), 'box' (an old-style box, one per builder), 'popup',
             'note' (a toast, one per look), 'page' (a site page, in a tab of its own) — phase 2, sprint 16; later
             'strip', 'phone' (next sprint)
    written  the label as the CODE writes it, when that's an expression ({config.title}) — what the completeness check
             matches; label is then the words on the page
    after    after(app, ctx): what closes it when Esc can't (a running box; a site page's tab)
    label    the name it carries on the page (its aria-label) — how a test finds it once open, and how the completeness
             check matches it to the code (the code's ariaLabel= / aria-label=)
    open     open(app, ctx) → a locator of the open surface, ready to measure (ctx: the helpers below, e.g. ctx.go)
    via      a sub-menu: (the parent surface's name, the words of the item that opens it) — opened by pointing at it
    again    the same surface as another entry, in another state (the book menu with two books chosen) — not a second
             place in the code, so the completeness check doesn't count it
"""
import os
import re

# ── the finders: where in the code a surface of each kind lives ─────────────────────────────────────────────────────────
SOURCES = ("readerwrangler.js", "mobile.js")
# A label written as an expression ({menuName}) stands for every name in the list the code maps over — read from the code
# itself, so a fifth menu-bar menu is a fifth name the catalogue must list (no copy of the list here).
EXPANSIONS = {"menuName": r"\[([^\]]*)\]\.map\(menuName\s*=>"}


def _without_comments(text):
    """`text` with its comments blanked — /* … */ (JSX's {/* … */} too) and // to the end of the line (not a web
    address's //) — every line break kept, so line numbers still match the file. (The code's comments name <Popover> often.)"""
    text = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    return re.sub(r"(?<![:\\])//[^\n]*", "", text)


def _tags(text):
    """Every JSX opening tag in `text` (comments left out): (line, tag name, attributes text) — attributes read
    brace-aware, so a `>` inside {…} doesn't end the tag."""
    text = _without_comments(text)
    for m in re.finditer(r"<([A-Z][\w.]*|[a-z]+)(?=[\s>/])", text):
        i, depth, quote = m.end(), 0, None
        while i < len(text):
            c = text[i]
            if quote:
                quote = None if c == quote else quote
            elif c in "\"'`" and depth == 0:
                quote = c
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            elif c == ">" and depth == 0:
                break
            i += 1
        yield text.count("\n", 0, m.start()) + 1, m.group(1), text[m.end():i]


def _attr(attrs, *names):
    for n in names:
        m = re.search(r"\b" + n + r'=(?:"([^"]*)"|\{([^{}]*)\})', attrs)
        if m:
            return m.group(1) if m.group(1) is not None else "{" + m.group(2).strip() + "}"
    return None


WINDOW_SOURCES = SOURCES + ("logkit/diagnostics-window.js",)     # the Diagnostics window lives in the logging kit
APP_PAGE = "readerwrangler.html"        # the app itself — every OTHER page at the top of the project is a site page


def found_in_code(read):
    """Every popup the code can open — [(kind, label, where)]. `read(name)` returns a source file's text.
       kind 'menu'  : any element with role="menu" (a menu or a sub-menu), labelled by its ariaLabel / aria-label;
       kind 'popup' : any other <Popover> / <FlipToFitPopup> / <HoverPopup> (a dialog-like panel, a list, a hover card) —
                      its role and label, or, with none, '@' + the state that opens it (x={autoOrgSrcPopup.x} →
                      '@autoOrgSrcPopup', hover={coverTip} → '@coverTip').
    Phase 2 (sprint 16) — found_in_code_2 below adds windows, old-style boxes and notes.
    A label {expr} in EXPANSIONS becomes one entry per name in the code's own list."""
    out = []
    for src in SOURCES:
        text = read(src)
        for line, tag, attrs in _tags(text):
            role = _attr(attrs, "role")
            if role != "menu" and tag not in ("Popover", "FlipToFitPopup", "HoverPopup"):
                continue
            label = _attr(attrs, "ariaLabel", "aria-label")
            if label is None:
                state = re.search(r"\b(?:x|anchorRef|open|hover)=\{!?(\w+)", attrs)
                label = "@" + (state.group(1) if state else f"line {line}")
            names = [label]
            m = re.fullmatch(r"\{(\w+)\}", label)
            if m and m.group(1) in EXPANSIONS:
                listed = re.search(EXPANSIONS[m.group(1)], text)
                names = re.findall(r"['\"]([^'\"]+)['\"]", listed.group(1)) if listed else [label]
            for n in names:
                out.append(("menu" if role == "menu" else "popup", n, f"{src}:{line}"))
    return out


def found_in_code_2(read):
    """Phase 2's kinds — [(kind, label, where)], each label as the code WRITES it:
       kind 'window' : every <Dialog> — its ariaLabel, else its title (what <Dialog> writes as the panel's aria-label);
                       with neither, '@line N' (SURFACE-006 refuses that: every window has a name);
       kind 'box'    : every function that builds an old-style box (it makes the 'rw-imperative-overlay' element) — by the
                       function's name (infoBox…): the places that call one share its look, so one opener measures them;
       kind 'note'   : every level a toast has its own look for (TOAST_HOLD_MS's names: 'toast:info'…)."""
    out = []
    for src in WINDOW_SOURCES:
        text = read(src)
        for line, tag, attrs in _tags(text):
            if tag == "Dialog":
                out.append(("window", _attr(attrs, "ariaLabel") or _attr(attrs, "title") or f"@line {line}",
                            f"{src}:{line}"))
        if src not in SOURCES:
            continue
        bare = _without_comments(text)
        for m in re.finditer(r"""className\s*=\s*['"]rw-imperative-overlay['"]""", bare):
            builders = list(re.finditer(r"\bfunction\s+(\w+)\s*\(", bare[:m.start()]))
            out.append(("box", builders[-1].group(1) if builders else "@line ?",
                        f"{src}:{bare.count(chr(10), 0, m.start()) + 1}"))
        hold = re.search(r"TOAST_HOLD_MS\s*=\s*\{([^}]*)\}", bare)
        if hold:
            line = bare.count("\n", 0, hold.start()) + 1
            out.extend(("note", "toast:" + lv, f"{src}:{line}") for lv in re.findall(r"(\w+)\s*:", hold.group(1)))
    return out


def site_pages(names):
    """The site pages among `names` (the project's files): every .html at the top of the project but the app."""
    return sorted(n for n in names if n.endswith(".html") and "/" not in n and n != APP_PAGE)


def found_screens(read):
    """Sprint 16's second half (Ron, 2026-12-28 — #138 closes whole) — [(kind, label, where)]:
       kind 'phone' : every screen and popup the phone (the compact view, mobile.js) draws — the values its code compares
                      the three states that pick one with (currentNav.view → 'phone:view:…', activeOverlay →
                      'phone:overlay:…', pairingScreen → 'phone:pairing:…'), plus the loading screen ('phone:loading') and
                      the ⋮ menu's credentials ('phone:credentials'). A new value is a new screen the catalogue must list.
       kind 'start' : every screen readerwrangler.html shows when the app doesn't start — by its title, or (the one that
                      has none) its first words: 'start:…'."""
    out = []
    text = _without_comments(read("mobile.js"))
    line = lambda i: f"mobile.js:{text.count(chr(10), 0, i) + 1}"   # noqa: E731
    seen = set()
    for state, kind in (("view", "view"), ("activeOverlay", "overlay"), ("pairingScreen", "pairing")):
        for m in re.finditer(r"\b" + state + r"\s*===\s*'(\w+)'", text):
            label = f"phone:{kind}:{m.group(1)}"
            if label not in seen:
                seen.add(label)
                out.append(("phone", label, line(m.start())))
    m = re.search(r"\bview:\s*'dashboard'", text)          # the home screen: the view the stack starts with
    if m and "phone:view:dashboard" not in seen:
        out.append(("phone", "phone:view:dashboard", line(m.start())))
    for pattern, label in ((r"if\s*\(loading\)", "phone:loading"), (r"\{showCreds\s*&&", "phone:credentials")):
        m = re.search(pattern, text)
        if m:
            out.append(("phone", label, line(m.start())))
    html = read(APP_PAGE)
    for m in re.finditer(r"\(broke \? '([^']+)' : \"([^\"]+)\"\)", html):
        for title in m.groups():
            out.append(("start", "start:" + title, f"{APP_PAGE}:{html.count(chr(10), 0, m.start()) + 1}"))
    m = re.search(r"\?\s*\"(ReaderWrangler still can't start after restoring)", html)
    if m:
        out.append(("start", "start:" + m.group(1), f"{APP_PAGE}:{html.count(chr(10), 0, m.start()) + 1}"))
    return out


# ── the catalogue ─────────────────────────────────────────────────────────────────────────────────────────────────────
GROUPS = {"menu": "menus", "submenu": "menus", "window": "windows", "box": "windows", "popup": "popups",
          "note": "popups", "page": "pages", "screen": "windows", "phone": "phone", "start": "states"}


class Surface:
    def __init__(self, name, kind, label, open=None, via=None, again=False, written=None, after=None, chosen=0,
                 group=None):
        self.name, self.kind, self.label, self.open_fn, self.via = name, kind, label, open, via
        self.again = again      # the same menu as another entry, in another state (not a second place in the code)
        self.written = written or label     # the label as the CODE writes it, when that's an expression ({config.title})
        self.after = after      # after(app, ctx): what closes it when Esc can't (a running box; a site page's tab)
        self.chosen = chosen    # how many chosen items it shows (each must be marked so it can be seen — rw.App.states)
        # test_readable.py's processes: one per theme and group ('states': a window or screen that needs a browser of its
        # own, set up for it — sprint 16's second half)
        self.group = group or GROUPS[kind]
        # a box drawn over the page — a toast too (Ron, 2026-12-27: notes looked "like a field") — must show its edge; a
        # whole screen (the phone's, a start screen) has none
        self.edge = kind not in ("page", "screen", "start") and not (kind == "phone" and not label.startswith("phone:overlay"))


def _menu(app, label):
    m = app.page.locator(f'[role="menu"][aria-label="{label}"]').first
    m.wait_for(state="visible")
    return m


def _menu_bar(title):
    def open_it(app, ctx):
        app.page.get_by_role("button", name=re.compile(r"^\s*" + re.escape(title))).first.click()
        return _menu(app, title)
    return open_it


FOLDERS_HEADING = object()      # the left pane's FOLDERS heading (its word is "Folders", shown in capitals)


def _left(app, words):
    """An entry of the left pane, by its words — its ROW (the words themselves pass clicks through to it), or the FOLDERS
    heading's word."""
    pane = app.page.locator("[data-left-pane]")
    if words is FOLDERS_HEADING:
        return pane.locator("span.uppercase").filter(has_text=re.compile(r"^\s*Folders\s*$", re.I)).first
    return pane.get_by_text(words, exact=True).first.locator("xpath=..")


def _right_click_left(words, label, folder_id=None):
    """Right-click an entry of the left pane (by its folder id, or its words) → its menu."""
    def open_it(app, ctx):
        target = (app.page.locator(f'[data-left-pane] [data-folder-id="{folder_id}"]').first if folder_id
                  else _left(app, words))
        target.click(button="right")
        return _menu(app, label)
    return open_it


def _book_menu(books=1):
    """The book's right-click menu, on `books` selected rows of The Test Saga (two: the multi-book items, e.g. Edit ▶)."""
    def open_it(app, ctx):
        ctx.go("f-saga")
        rows = app.page.locator("tbody tr")
        if books > 1:
            rows.nth(0).click()
            rows.nth(books - 1).click(modifiers=["Control"])
        rows.nth(books - 1).click(button="right")
        return _menu(app, "Book options")
    return open_it


def _button_menu(button_css, label, before=None):
    """A menu opened by its button (found by its tip, `button_css`); `before(app, ctx)` first gets there."""
    def open_it(app, ctx):
        if before:
            before(app, ctx)
        app.page.locator(button_css).first.click()
        return _menu(app, label)
    return open_it


def _in_folder(folder_id):
    return lambda app, ctx: ctx.go(folder_id)


def _more_filters(app, ctx):
    ctx.go("f-kinds")
    app.page.locator('button[title="Show additional filters"]').first.click()
    app.page.locator('[role="dialog"][aria-label="More filters"]').first.wait_for(state="visible")


def _with_results(app, ctx):
    """A search applied (the saved search The Saga) — the right pane then offers 💾 N results · Save ▾."""
    ctx.go_to(_left(app, "The Saga"))


def _book_window_share(app, ctx):
    ctx.go("f-saga")
    app.page.locator("tbody tr").first.dblclick()
    app.page.locator('button[title="Share this book"]').first.wait_for(state="visible")


def _blank_space(app, ctx):
    """The right pane's empty space, under the last row (a folder's own view) → Create folder."""
    ctx.go("f-saga")
    area = app.page.locator("tbody").first.locator("xpath=ancestor::div[contains(@class,'overflow-auto')][1]")
    box = area.bounding_box()
    app.page.mouse.click(box["x"] + 40, box["y"] + box["height"] - 12, button="right")
    return _menu(app, "Create folder")


def _preview_cover(app, ctx):
    """Auto-Organize's Preview (the book menu's Auto-Organize… on The Test Saga) → right-click a book's cover."""
    _book_menu()(app, ctx).get_by_text("Auto-Organize…", exact=True).click()
    preview = app.page.get_by_role("dialog").filter(has_text="Auto-Organize").first
    preview.wait_for(state="visible")
    # a mover's cover (its 46 px box: readerwrangler.js, the Preview's cover())
    preview.locator('div[style*="width: 46px"]').first.click(button="right")
    return _menu(app, "Add to a Book List")


# ── phase 2 (sprint 16): windows, old-style boxes, popups, notes, site pages ─────────────────────────────────────────────
def _main_screen(app, ctx):
    """The main screen as you work in it: a folder chosen in the left pane (The Test Saga), a book chosen in the list
    (Ron, 2026-12-27: the selected folder "not near as noticeable" in the dark themes as in Light)."""
    ctx.go("f-saga")
    app.page.locator("tbody tr").first.click()
    app.page.mouse.move(700, 860)       # off every row: no hover in the reading
    app.caught_up()
    return app.page.locator("body")


def _window(app, label):
    """The open window named `label` (its aria-label — <Dialog> writes it)."""
    w = app.page.locator(f'[role="dialog"][aria-label="{label}"]').last
    w.wait_for(state="visible")
    return w


def _top_window(app):
    w = app.page.locator('[role="dialog"]:visible').last
    w.wait_for(state="visible")
    return w


def _from_menu_bar(top, item, label):
    """A window opened from the menu bar: `top` ▸ the item starting with `item`."""
    def open_it(app, ctx):
        app.menu(top, item).click()
        return _window(app, label)
    return open_it


def _from_item(parent, item, label):
    """A window opened by an item of a catalogued menu (by the item's words)."""
    def open_it(app, ctx):
        menu = open_surface(app, ctx, BY_NAME[parent])
        menu.get_by_text(item, exact=True).first.click()
        return _window(app, label) if label else _top_window(app)
    return open_it


def _then_button(first, button_css, label):
    """A window opened by a button inside another one (`first` opens it)."""
    def open_it(app, ctx):
        first(app, ctx).locator(button_css).first.click()
        return _window(app, label)
    return open_it


def _book_window(app, ctx):
    ctx.go("f-saga")
    app.page.locator("tbody tr").first.dblclick()
    return _top_window(app)


def _restore_question(drop=0):
    """File ▸ Restore Backup… with the fixture (onto the same library) → the "Restore backup?" window, before its answer.
    drop: leave that many books out of the backup, so the window lists books the backup would remove."""
    def open_it(app, ctx):
        import json
        data = json.load(open(ctx.fixture, encoding="utf-8"))
        if drop:
            data["books"]["items"] = data["books"]["items"][:-drop]
        item = app.menu("File", "Restore Backup")
        with app.page.expect_file_chooser() as fc:
            item.click()
        fc.value.set_files(files=[{"name": "fixture.json", "mimeType": "application/json",
                                   "buffer": json.dumps(data).encode("utf-8")}])
        return _window(app, "Restore backup?")
    return open_it


def _box(app):
    """The old-style box on top (its panel: the overlay's one child)."""
    b = app.page.locator(".rw-imperative-overlay > div").last
    b.wait_for(state="visible")
    return b


def _info_box(app, ctx):
    """An information box with its OK: "Backup Restored" — Restore Backup… of the fixture, answered Restore."""
    _restore_question()(app, ctx).get_by_role("button", name="Restore", exact=True).click()
    app.page.locator(".rw-imperative-overlay").filter(has_text="Backup Restored").first.wait_for(state="visible",
                                                                                                 timeout=120_000)
    return _box(app)


HELD_SAVE = """() => {
    // a save-file picker whose writing waits until the test lets it go — the "Saving Backup" box stays up meanwhile
    window.__rwHeld = new Promise(r => { window.__rwRelease = r; });
    window.showSaveFilePicker = async () => ({ name: 'backup.json', createWritable: async () => {
        await window.__rwHeld;
        return { write: async () => {}, close: async () => {} };
    } });
}"""


def _progress_box(app, ctx):
    """A box that says work is under way (its moving bar, no button): File ▸ Save Backup…, its save held open."""
    app.page.evaluate(HELD_SAVE)
    app.menu("File", "Save Backup").click()
    app.page.locator(".rw-imperative-overlay").filter(has_text="Saving Backup").first.wait_for(state="visible")
    return _box(app)


def _release_save(app, ctx):
    app.page.evaluate("() => window.__rwRelease && window.__rwRelease()")
    app.page.locator(".rw-imperative-overlay").filter(has_text="Saving Backup").first.wait_for(state="detached",
                                                                                               timeout=60_000)


def _confirm_box(app, ctx):
    """A yes / no box: a Search's right-click menu ▸ Delete Search."""
    open_surface(app, ctx, BY_NAME["a Search's right-click menu"]).get_by_text("Delete Search", exact=True).first.click()
    return _box(app)


def _select_rows(app, *words):
    for i, w in enumerate(words):
        app.page.locator("tbody tr", has_text=w).first.click(modifiers=["Control"] if i else None)


def _choice_box(app, ctx):
    """A box with several named answers: in Science Fiction, the folder Space Opera and an owned book chosen → Delete
    (Cancel · Hide Instead · Delete)."""
    ctx.go("f-scifi")
    _select_rows(app, "Space Opera", "A Book With No Description")
    app.page.keyboard.press("Delete")
    return _box(app)


def _input_box(app, ctx):
    """A box that asks for a name: the book menu's Add to Book List ▸ New Book List…"""
    open_surface(app, ctx, BY_NAME["the book menu's Add to Book List ▸"]).get_by_text(
        re.compile(r"New Book List")).first.click()
    return _box(app)


def _delete_warning_box(app, ctx):
    """The owned-book warning (Hide Instead · Delete Anyway · Cancel): an owned book in the Inbox only → Delete."""
    ctx.go_to(_left(app, "Inbox"))
    _select_rows(app, "New Arrival One")
    app.page.keyboard.press("Delete")
    return _box(app)


def _popup(app, label):
    p = app.page.locator(f'[aria-label="{label}"]:visible').last
    p.wait_for(state="visible")
    return p


def _date_added(app, ctx):
    _more_filters(app, ctx)
    app.page.locator('button[title="Filter by date book was added to your Amazon library"]').first.click()
    return _popup(app, "Date Added")


def _show_columns(app, ctx):
    ctx.go("f-saga")
    app.page.locator('button[title="Choose columns"]').first.click()
    return _popup(app, "Show Columns")


def _recent_messages(app, ctx):
    app.page.locator('button[aria-label="Recent messages"]').first.click()
    return _popup(app, "Recent messages")


def _recent_searches(app, ctx):
    """The search box's list of recent searches — one search typed and kept first (the app keeps a search once it has
    stood 1.5 s: recordRecent)."""
    box = app.page.locator('input[placeholder="Title, author or series..."]').first
    box.click()
    box.fill("Saga")
    app.page.wait_for_function("() => (localStorage.getItem('readerwrangler-search-history') || '[]') !== '[]'",
                               timeout=30_000)
    box.fill("")
    app.page.mouse.click(900, 600)
    box.click()
    return _popup(app, "Recent searches")


def _series_suggestions(app, ctx):
    """Edit ▸ Series… for two books, a letter typed → the series names that match."""
    menu = open_surface(app, ctx, BY_NAME["the two-book menu's Edit ▸"])
    menu.get_by_text("Series...", exact=True).click()
    w = _top_window(app)
    field = w.locator("input").first
    field.fill("")
    field.type("T")
    return _popup(app, "Series")


def _preview(app, ctx):
    _book_menu()(app, ctx).get_by_text("Auto-Organize…", exact=True).click()
    return _window(app, "Auto-Organize")


def _preview_source(app, ctx):
    """Auto-Organize's Preview → a cover's place label (under the cover) → its "moves from / stays in" panel."""
    p = _preview(app, ctx)
    p.locator('div[title^="In: "], div[title^="Already where it belongs"]').first.click()
    pop = app.page.locator(".rw-popup:visible").last
    pop.wait_for(state="visible")
    return pop


def _hover_card(open_place, cover_css):
    """A hover card: the pointer resting on a cover."""
    def open_it(app, ctx):
        root = open_place(app, ctx)
        app.hover(root.locator(cover_css).first if root is not None else app.page.locator(cover_css).first)
        card = app.page.locator(".rw-hover-popup:visible").last
        card.wait_for(state="visible")
        return card
    return open_it


def _in_saga(app, ctx):
    ctx.go("f-saga")
    return None


def _toast(level):
    """A note (toast) of each look, said by the app's own logger as a planted test message (its words say so)."""
    code = {"info": "UI", "warning": "UI-99", "error": "UI-98"}[level]

    def open_it(app, ctx):
        app.page.evaluate("([lv, code]) => rwLog.log(lv, code, 'A test note: how this kind of message looks', null, "
                          "{ test: true, toast: { x: 700, y: 400 } })", [level, code])
        t = app.page.locator(".clipboard-toast:not(.animating)").filter(has_text="A test note").last
        t.wait_for(state="visible")
        return t
    return open_it


# (Ron's third look, 2026-12-27: "several of the screen shots are when the log is still loading") — a site page whose own
# content arrives AFTER the page has loaded, with the condition that says it has arrived; the readability test (and its
# pictures) waits for it before measuring. test_surfaces_listed.py SURFACE-010: every site page that fetches content
# after loading is here. (Checked 2026-12-27: only changelog.html fetches — CHANGELOG.md, drawn by marked; the other site
# pages are whole when they load.)
SITE_READY = {
    # the log drawn (its "Loading changelog..." line replaced), or its "Could not load" line shown
    "changelog.html": """() => !document.getElementById('loading')
        || getComputedStyle(document.getElementById('error')).display !== 'none'""",
}


def _site_page(path):
    """A site page in a tab of its own, in the theme the app's tab saved (the pages read the same setting) — measured only
    once its own content has arrived (SITE_READY)."""
    def open_it(app, ctx):
        tab, _ = app.open_tab(path, wait_for_app=False)
        tab.wait_for_load_state("load")
        if path in SITE_READY:
            tab.wait_for_function(SITE_READY[path], timeout=60_000)
        ctx.tabs.append(tab)
        return tab.locator("body")
    return open_it


def _close_tabs(app, ctx):
    while ctx.tabs:
        ctx.tabs.pop().close()


class Ctx:
    """What an opener needs besides the app: going to a place (a click the way a person makes it, then the page caught
    up). go(folder_id) — a folder in the left pane; go_to(locator) — anything else. fixture: the backup the test restored
    (the Restore openers use it again); tabs: the site pages' tabs still open (closed after each is measured)."""
    def __init__(self, app, fixture=None):
        self.app, self.fixture, self.tabs = app, fixture, []
        # side browsers (sprint 16's second half), and the phone's tabs in two of them (one without a key, one with)
        self.sides, self.phone, self.phone_key = [], None, None
        self.side_logs = {}      # id(side browser) -> its console lines and page errors (side_evidence)

    def close_sides(self):
        while self.sides:
            try:
                self.sides.pop().close()
            except Exception:       # noqa: BLE001 — already gone
                pass
        self.phone = self.phone_key = None

    def go(self, folder_id):
        self.go_to(self.app.page.locator(f'[data-left-pane] [data-folder-id="{folder_id}"]').first)

    def go_to(self, target):
        self.app.page.mouse.move(900, 600)    # off the left pane: a hovered row shows its + / × and shifts (test_cells.py)
        self.app.click_reachable(target)
        self.app.caught_up()


def open_surface(app, ctx, s):
    """Open `s` → the open surface's locator. A sub-menu: its parent first, then the pointer on the item that opens it
    (an item marked aria-haspopup, holding the words — its words run together in the page's text: "📁Move to▶")."""
    if not s.via:
        return s.open_fn(app, ctx)
    parent = open_surface(app, ctx, BY_NAME[s.via[0]])
    parent.locator('[aria-haspopup="true"], [aria-haspopup="menu"]').filter(has_text=s.via[1]).first.hover()
    return _menu(app, s.label)


def close_all(app):
    """Esc until no menu, popup or window is left open (each Esc closes the top one) — returns how many are still open;
    then a search an opener applied is cleared (it stays on across a reload and would hide the folders the next openers
    look for)."""
    page = app.page
    up = page.locator('[role="menu"]:visible, [role="dialog"]:visible, .rw-popup:visible, .rw-imperative-overlay:visible')
    for _ in range(8):
        if up.count() == 0:
            break
        page.keyboard.press("Escape")
        app.caught_up()
    left = up.count()
    clear = page.get_by_role("button", name=re.compile(r"^\s*Clear All"))
    if clear.count() and clear.first.is_visible():
        try:        # (2026-12-25: once it went between the check and the click — the next surface's state isn't ours)
            clear.first.click(timeout=5000)
        except Exception:       # noqa: BLE001 — gone already: nothing left to clear
            pass
        app.caught_up()
    return left


# ── sprint 16's second half (Ron, 2026-12-28 — plan-138-063-part2.md): a browser of its own for what needs a state the
# readability test's own tab can't be put in without disturbing the next surfaces — the phone (its own view and pairing),
# the start screens, and the windows that were on the LATER list. Each starts from a copy of the test tab's library (its
# storage, the book store included) and theme, and is closed after it's measured (ctx.close_sides, the `after`). ─────────
DEAD_RELAY = "http://127.0.0.1:9"       # nothing answers here: a key that's set talks to no real relay (and fails at once)
FAKE_KEY = '{"channelId": "rw-screen-test-channel", "passphrase": "screen test passphrase, not a real key"}'
OUTSIDE = re.compile(r"workers\.dev|amazon\.|media-amazon|ssl-images-amazon")


# The time a side browser's steps may take (2026-12-29): each side browser copies the test library in and starts the app
# fresh, and under the full run's ten-way load they were starved — a click past Playwright's 30 s default, a wait past a
# fixed 60 s (READ-027, -029, -031, once each in three runs; every one passed alone in seconds). One limit, set once.
SIDE_LIMIT_MS = 120_000


def _side_context(app, ctx, copy=True, touch=False, init=""):
    """A new browser context: the test tab's library and settings copied in (copy=False: an empty browser, the theme only),
    the usage counter answered empty and the outside hosts refused (as rw.App does), `init` run before each load's scripts."""
    theme = app.page.evaluate("() => localStorage.getItem('readerwrangler-theme') || 'light'")
    state = app.ctx.storage_state(indexed_db=True) if copy else None
    size = {"width": 390, "height": 844} if touch else {"width": 1400, "height": 900}
    c = app.browser.new_context(viewport=size, is_mobile=touch, has_touch=touch, storage_state=state)
    c.set_default_timeout(SIDE_LIMIT_MS)          # every click and wait in a side browser (see SIDE_LIMIT_MS)
    logs = ctx.side_logs.setdefault(id(c), [])     # 2027-01-01: kept for side_evidence, below
    c.on("page", lambda pg: (pg.on("console", lambda m: logs.append(f"{m.type}: {m.text}")),
                               pg.on("pageerror", lambda e: logs.append(f"page error: {e}"))))
    c.route(lambda u: "goatcounter" in u or "gc.zgo.at" in u, lambda r: r.fulfill(status=204, body=""))
    c.route(lambda u: bool(OUTSIDE.search(u.split("/")[2] if "://" in u else "")), lambda r: r.abort("blockedbyclient"))
    # the view the test tab never chose is left to the screen (a phone is compact by itself); the theme is the cell's
    c.add_init_script(f"try {{ localStorage.removeItem('readerwrangler-view'); localStorage.setItem('readerwrangler-theme', "
                      f"{theme!r}); }} catch (e) {{}}" + init)
    ctx.sides.append(c)
    return c


def side_evidence(ctx, label):
    """What each open side browser shows, for a failure (2027-01-01 — the readability test's "state of its own" checks
    failed four times, and every failure screenshot showed the TEST TAB, which was fine: the side browser where the step
    failed was never photographed, and its console never kept). Saves a screenshot of every page in every open side
    browser and returns lines to print under the failure: each picture's path and that browser's last console lines.
    Never raises — evidence is a help, never a second failure."""
    from rw import ARTIFACTS     # (here, not at the top: rw is the harness that loads this file's callers)
    out = []
    slug = re.sub(r"[^\w.-]+", "_", label)[:80]
    for i, c in enumerate(list(ctx.sides), 1):
        try:
            pages = list(c.pages)
        except Exception:       # noqa: BLE001 — already closed
            continue
        for j, pg in enumerate(pages, 1):
            try:
                os.makedirs(ARTIFACTS, exist_ok=True)
                path = os.path.join(ARTIFACTS, f"side-{slug}-{i}-{j}.png")
                pg.screenshot(path=path)
                out.append(f"second browser {i}, page {j} ({pg.url}): screenshot: {path}")
            except Exception as e:  # noqa: BLE001
                out.append(f"second browser {i}, page {j}: no screenshot ({str(e).splitlines()[0][:120]})")
        tail = ctx.side_logs.get(id(c), [])[-15:]
        out.append(f"second browser {i}: its last {len(tail)} console line(s)" + (":" if tail else ""))
        out += [f"    {ln[:200]}" for ln in tail]
    return out


def _side_app(app, ctx, init="", query="", copy=True):
    """The app in a side browser (a computer's), its start finished — the page."""
    p = _side_context(app, ctx, copy=copy, init=init).new_page()
    p.goto(f"http://localhost:{app.port}/readerwrangler.html{query}")
    app.wait_loaded(page=p)
    app.caught_up(page=p)
    return p


def _side_window(p, label):
    w = p.locator(f'[role="dialog"][aria-label="{label}"]').last
    w.wait_for(state="visible", timeout=SIDE_LIMIT_MS)
    return w


def _close_sides(app, ctx):
    ctx.close_sides()


# A stand-in for the cloud library's client, put in place of what relay-client.js publishes (window.RWRelay) the moment
# it does: what the app asks (checkForUpdates, readCanonical…) answered by the test, everything else as written.
RELAY_PATCH = """(() => { let real; const patch = %s;
    Object.defineProperty(window, 'RWRelay', { configurable: true, get() { return real; },
        set(v) { real = v ? Object.assign(v, patch) : v; } }); })();"""


def _waiting_window(app, ctx):
    """📚 Your books from Amazon are ready — an upload waiting in the cloud library as the page opens."""
    patch = ("{ initFromStorage() {}, isConfigured() { return true; }, "
             "checkForUpdates() { return Promise.resolve({ timestamp: '2026-12-28T10:00:00.000Z', bookCount: 3 }); } }")
    p = _side_app(app, ctx, init=f"window._RW_RELAY_WORKER_URL = {DEAD_RELAY!r};" + RELAY_PATCH % patch)
    return _side_window(p, "📚 Your books from Amazon are ready")


def _corruption_window(app, ctx):
    """Sync data check failed — File ▸ Import from Relay, the cloud library's copy failing its integrity check."""
    patch = ("{ initFromStorage() {}, isConfigured() { return true; }, checkForUpdates() { return Promise.resolve(null); }, "
             "readCanonical() { return Promise.reject(Object.assign(new Error('checksum mismatch (screen test)'), "
             "{ isCorruption: true })); } }")
    p = _side_app(app, ctx, init=f"window._RW_RELAY_WORKER_URL = {DEAD_RELAY!r};" + RELAY_PATCH % patch)
    p.get_by_role("button", name=re.compile(r"^\s*File")).first.click()
    p.locator('[role="menu"][aria-label="File"]').get_by_text("Import from Relay").first.click()
    return _side_window(p, "Sync data check failed")


# 7.40.0 (TODO #044) - Restore's question is one window; a restore from the cloud library gives it the cloud's title
RESTORE_TITLE = "{fromCloud ? W.title : 'Restore backup?'}"


def _cloud_restore_question(app, ctx):
    """Restore your cloud library? — File ▸ Restore from Relay…, the cloud library's copy read (the test's backup, as a
    stand-in for the Complete Copy: a backup without a key)."""
    import json
    copy = json.load(open(ctx.fixture, encoding="utf-8"))
    copy.pop("relay", None)
    patch = ("{ initFromStorage() {}, isConfigured() { return true; }, checkForUpdates() { return Promise.resolve(null); }, "
             f"getDeviceState() {{ return Promise.resolve({json.dumps(json.dumps(copy))}); }}, "
             "lastDeviceStateGen() { return null; } }")
    p = _side_app(app, ctx, init=f"window._RW_RELAY_WORKER_URL = {DEAD_RELAY!r};" + RELAY_PATCH % patch)
    p.get_by_role("button", name=re.compile(r"^\s*File")).first.click()
    p.locator('[role="menu"][aria-label="File"]').get_by_text("Restore from Relay").first.click()
    return _side_window(p, "Restore your cloud library?")


def _cloud_hold_window(app, ctx):
    """Bring your library back? — the app opened in an empty browser with a key, and the cloud library has a copy (the
    test's backup, as a stand-in for the Complete Copy): the hold's box (7.40.0, TODO #044 decided item 6)."""
    import json
    copy = json.load(open(ctx.fixture, encoding="utf-8"))
    copy.pop("relay", None)
    patch = ("{ initFromStorage() {}, isConfigured() { return true; }, checkForUpdates() { return Promise.resolve(null); }, "
             f"getDeviceState() {{ return Promise.resolve({json.dumps(json.dumps(copy))}); }}, "
             "lastDeviceStateGen() { return null; } }")
    p = _side_app(app, ctx, copy=False, init=KEY_INIT + f"window._RW_RELAY_WORKER_URL = {DEAD_RELAY!r};" + RELAY_PATCH % patch)
    return _side_window(p, "Bring your library back?")


def _key_offer_window(app, ctx):
    """Cloud Sync Key found — the bookmarklet's menu, clicked on an empty ReaderWrangler page with no key, handed its key
    over (7.40.0, TODO #044 item 7): the app's one receiving function, called as the menu calls it; the cloud library read
    with it is a stand-in (the test's backup)."""
    import json
    copy = json.load(open(ctx.fixture, encoding="utf-8"))
    copy.pop("relay", None)
    patch = ("{ initFromStorage() {}, initFromGlobals() {}, isConfigured() { return false; }, "
             "checkForUpdates() { return Promise.resolve(null); }, "
             f"getDeviceState() {{ return Promise.resolve({json.dumps(json.dumps(copy))}); }}, "
             "lastDeviceStateGen() { return null; } }")
    p = _side_app(app, ctx, copy=False, init=f"window._RW_RELAY_WORKER_URL = {DEAD_RELAY!r};" + RELAY_PATCH % patch)
    p.evaluate("""() => { window._RW_RELAY_CHANNEL = 'rw-screen-test-channel'; window._RW_RELAY_PASSPHRASE = 'not a real key';
        window.ReaderWranglerApp.receiveKey({ channelId: 'rw-screen-test-channel', passphrase: 'not a real key', env: 'PROD' }); }""")
    return _side_window(p, "Cloud Sync Key found")


def _cloud_light_window(app, ctx):
    """Your cloud library — the bottom bar's cloud light, clicked (7.40.0, TODO #044's light): a key here, a stand-in cloud
    client whose copy was last saved an hour ago."""
    patch = ("{ initFromStorage() {}, isConfigured() { return true; }, checkForUpdates() { return Promise.resolve(null); }, "
             "getDeviceStatePointerGen() { return Promise.resolve((Date.now() - 3600000) + '-screen-test'); }, "
             "versionTime(g) { return parseInt(String(g).split('-')[0], 10) || 0; } }")
    p = _side_app(app, ctx, init=KEY_INIT + f"window._RW_RELAY_WORKER_URL = {DEAD_RELAY!r};" + RELAY_PATCH % patch)
    p.locator(".sync-indicator").first.click()
    return _side_window(p, "Your cloud library")


def _leave_demo_window(app, ctx):
    """Start with my own books — the Demo Library loaded, its strip's way out."""
    p = _side_app(app, ctx, init="try { localStorage.setItem('readerwrangler-library-kind', JSON.stringify('demo')); } "
                                 "catch (e) {}")
    p.locator("[data-demo-strip]").get_by_role("button", name="Start with my own books").click()
    return _side_window(p, "Start with my own books")


def _duplicates_window(app, ctx):
    """Review Duplicates — two copies of one book in the library (File ▸ Data Status ▸ Review)."""
    p = _side_app(app, ctx)
    p.evaluate("""() => new Promise((ok, no) => { const r = indexedDB.open('ReaderWranglerDB');
        r.onsuccess = () => { const db = r.result, tx = db.transaction('books', 'readwrite'), st = tx.objectStore('books');
            const all = st.getAll(); all.onsuccess = () => { const b = all.result.find(x => x.asin);
                st.put(Object.assign({}, b, { id: b.id + '-second-copy' })); };
            tx.oncomplete = () => { db.close(); ok(); }; tx.onerror = () => no(tx.error); }; r.onerror = () => no(r.error); })""")
    p.reload()
    app.wait_loaded(page=p)
    p.get_by_role("button", name=re.compile(r"^\s*File")).first.click()
    p.locator('[role="menu"][aria-label="File"]').get_by_text("Data Status").first.click()
    p.get_by_role("button", name="Review", exact=True).first.click()
    return _side_window(p, "Review Duplicates")


def _store_gone_window(app, ctx):
    """ReaderWrangler was reset in another tab — this tab's book store deleted by another tab's reset."""
    p = _side_app(app, ctx)
    other = p.context.new_page()
    other.goto(f"http://localhost:{app.port}/readerwrangler.html")
    app.wait_loaded(page=other)
    other.evaluate("() => deleteBookStore({})")
    p.bring_to_front()
    w = p.locator('[role="dialog"]').filter(has_text="was reset in another tab").last
    w.wait_for(state="visible", timeout=SIDE_LIMIT_MS)
    return w


def _hidden_folder_window(app, ctx):
    """New folder is hidden — a folder made while a filter hides folders without matching books."""
    p = _side_app(app, ctx)
    p.locator("[data-left-pane]").get_by_text("The Saga", exact=True).first.locator("xpath=..").click()   # a saved search
    app.caught_up(page=p)
    p.locator('[data-left-pane] button[aria-label="New folder"]').first.click()
    return _side_window(p, "New folder is hidden")


EMERGENCY_FLAG = "readerwrangler-emergency-restore"
SAVED_NAME = "readerwrangler-backup-2026-12-28 10.00.json"


def _restore_saved_window(app, ctx):
    """Restore your data — the app reopened in the browser the "Something went wrong" screen's Save, reset and restore…
    just erased, asking for the file it saved."""
    from urllib.parse import quote
    p = _side_app(app, ctx, copy=False, query="?restore_saved=" + quote(SAVED_NAME),
                  init=f"try {{ if (!sessionStorage.getItem('rw-flag')) {{ sessionStorage.setItem('rw-flag', '1'); "
                       f"localStorage.setItem('{EMERGENCY_FLAG}', JSON.stringify(Date.now())); }} }} catch (e) {{}}")
    return _side_window(p, "Restore your data")


def _cut(text):
    return text[: len(text) * 9 // 10]      # the last tenth cut off: a saved organization that can't be read


def _folders_not_loaded_window(app, ctx):
    """Your folders couldn't be loaded — a start whose saved folders can't be read, books in the browser (STORE-01)."""
    good = app.page.evaluate("() => localStorage.getItem('readerwrangler-state')")
    p = _side_app(app, ctx, init=f"try {{ if (!sessionStorage.getItem('rw-cut')) {{ sessionStorage.setItem('rw-cut', '1'); "
                                 f"localStorage.setItem('readerwrangler-state', {_cut(good)!r}); }} }} catch (e) {{}}")
    return _side_window(p, "Your folders couldn't be loaded")


def _restore_for_good_window(app, ctx):
    """Restore Backup (the browser too full to keep a copy) — a Restore that brings folders, while the folders that couldn't
    be read are the only copy (no room left to keep one aside)."""
    good = app.page.evaluate("() => localStorage.getItem('readerwrangler-state')")
    full = ("(() => { const set = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) { "
            "if (k === 'readerwrangler-state-set-aside') throw new DOMException('the browser is full (screen test)', "
            "'QuotaExceededError'); return set.call(this, k, v); }; })();")
    p = _side_app(app, ctx, init=full + f"try {{ if (!sessionStorage.getItem('rw-cut')) {{ sessionStorage.setItem('rw-cut', "
                                        f"'1'); localStorage.setItem('readerwrangler-state', {_cut(good)!r}); }} }} catch (e) {{}}")
    for _ in range(3):      # the start's own windows (Your folders couldn't be loaded, a problem box) out of the way
        if p.locator('[role="dialog"]:visible, .rw-imperative-overlay:visible').count() == 0:
            break
        p.keyboard.press("Escape")
        app.caught_up(page=p)
    with p.expect_file_chooser() as fc:
        p.locator("[data-held-strip], .rw-held-strip").get_by_role("button", name="Restore Backup…").first.click()
    fc.value.set_files(ctx.fixture)
    p.get_by_role("button", name="Restore", exact=True).click()
    return _side_window(p, "Restore Backup")


# the start screens (readerwrangler.html), each in a tab whose app code is refused or broken on purpose (rw.App's
# open_broken_app — the clock moved past the screen's wait, not waited for)
def _start_screen(how):
    def open_it(app, ctx):
        if how == "couldnt":
            p, _ = app.open_broken_app(route=(lambda u: "/dist/readerwrangler.js" in u, lambda r: r.abort("failed")),
                                       expect="ReaderWrangler couldn't load", ctx=_side_context(app, ctx))
        elif how == "broke":
            p, _ = app.open_broken_app(ctx=_side_context(app, ctx))
        elif how == "phone":
            c = _side_context(app, ctx, touch=True)
            p = c.new_page()
            p.route(lambda u: "/dist/mobile.js" in u,
                    lambda r: r.fulfill(status=200, content_type="application/javascript", body="this is not javascript {"))
            p.clock.install()
            p.goto(f"http://localhost:{app.port}/readerwrangler.html")
            p.clock.fast_forward(46_000)          # the phone's screen waits 45 s (readerwrangler.html _appTimeout)
            p.get_by_text("Something went wrong", exact=True).wait_for(timeout=SIDE_LIMIT_MS)
        else:   # "again": an emergency restore within the day, and still no start
            c = _side_context(app, ctx, init=f"try {{ if (!sessionStorage.getItem('rw-flag')) {{ "
                                             f"sessionStorage.setItem('rw-flag', '1'); localStorage.setItem("
                                             f"'{EMERGENCY_FLAG}', JSON.stringify(Date.now())); }} }} catch (e) {{}}")
            p, _ = app.open_broken_app(ctx=c, expect="Something went wrong")
        return p.locator("#splash")
    return open_it


# ── the phone (the compact view, mobile.js), in a phone's browser of its own: the test tab's library copied in, the
# place it remembers (where you were) cleared, so each screen is opened from the home screen the way a person would. With
# no key it asks to pair first: "Skip — use local data only" shows the library (no cloud check, so none of the strips of
# #139 come with it). The ⋮ menu's credentials need a key: one that talks to no relay (its cloud check fails at once). ───
PHONE_INIT = f"window._RW_RELAY_WORKER_URL = {DEAD_RELAY!r}; window._rwCloudLimitMs = 500;"
KEY_INIT = (f"try {{ if (!localStorage.getItem('readerwrangler-relay')) localStorage.setItem('readerwrangler-relay', "
            f"{FAKE_KEY!r}); }} catch (e) {{}}")


def _phone(app, ctx, key=False):
    """The phone's home screen, freshly opened (the place it remembers cleared) — the page. key: paired (a separate
    browser, so the key never reaches the others)."""
    attr = "phone_key" if key else "phone"
    p = getattr(ctx, attr, None)
    if p is None or p.is_closed():
        c = _side_context(app, ctx, touch=True, init=PHONE_INIT + (KEY_INIT if key else ""))
        p = c.new_page()
        setattr(ctx, attr, p)
        p.goto(f"http://localhost:{app.port}/readerwrangler.html")
    p.evaluate("() => { localStorage.removeItem('readerwrangler-mobile-nav'); }")
    p.goto(f"http://localhost:{app.port}/readerwrangler.html")
    skip = p.get_by_role("button", name=re.compile(r"^Skip"))
    folders = p.locator('[aria-label="Folders"]')
    for _ in range(240):            # one or the other, as the page decides (up to a minute)
        if folders.count() and folders.first.is_visible():
            break
        if skip.count() and skip.first.is_visible():
            skip.first.click()
        p.wait_for_timeout(250)
    folders.first.wait_for(timeout=SIDE_LIMIT_MS)
    p.get_by_text("The Test Saga").first.wait_for(timeout=SIDE_LIMIT_MS)
    p.mouse.click(5, 840)       # nothing under the pointer: no hover in the reading
    return p


def _phone_home(app, ctx):
    return _phone(app, ctx).locator("#root")


def _phone_drawer(app, ctx):
    p = _phone(app, ctx)
    p.locator('[aria-label="Folders"]').first.click()
    d = p.locator("#root div.fixed.z-50").filter(has=p.locator('[aria-label="Close"]')).first
    d.wait_for(state="visible")
    return d


def _phone_menu(app, ctx, key=False):
    p = _phone(app, ctx, key=key)
    p.locator('[aria-label="Menu"]').first.click()
    m = p.locator("#root div.fixed").filter(has_text="iagnostics").last
    m.wait_for(state="visible")
    return m


def _phone_credentials(app, ctx):
    m = _phone_menu(app, ctx, key=True)
    m.get_by_role("button", name=re.compile(r"Show credentials")).first.click()
    m.get_by_role("button", name=re.compile(r"Hide credentials")).first.wait_for()
    return m


def _phone_folder(app, ctx):
    d = _phone_drawer(app, ctx)
    d.get_by_text("The Test Saga", exact=True).first.click()
    p = ctx.phone
    p.get_by_text("4 books").first.wait_for()
    return p.locator("#root")


def _phone_book(app, ctx):
    _phone_folder(app, ctx)
    p = ctx.phone
    p.get_by_text("The Test Saga, Book Two").first.click()
    p.get_by_text("View on Amazon").first.wait_for()
    return p.locator("#root")


def _phone_search(app, ctx):
    p = _phone(app, ctx)
    p.locator('[aria-label="Search books"]').first.click()
    box = p.locator('input[placeholder*="earch"]').first
    box.wait_for()
    box.fill("saga")
    box.press("Enter")
    p.wait_for_timeout(600)
    return p.locator("#root")


HOLD_STORE = """(() => { const open = IDBFactory.prototype.open;
    IDBFactory.prototype.open = function (...a) { const req = open.apply(this, a); let h = null;
        Object.defineProperty(req, 'onsuccess', { configurable: true, get() { return h; }, set(f) { h = f; } });
        req.addEventListener('success', (e) => { window.__rwReleaseStore = () => h && h.call(req, e); });
        return req; }; })();"""


def _phone_loading(app, ctx):
    """The loading screen — held there: the book store's opening is never answered (HOLD_STORE)."""
    c = _side_context(app, ctx, touch=True, init=PHONE_INIT + KEY_INIT + HOLD_STORE)   # (with no key: the pairing)
    p = c.new_page()
    p.goto(f"http://localhost:{app.port}/readerwrangler.html")
    s = p.locator("#root #splash").filter(has_text="Loading").first      # (the pairing screen is a #splash too)
    s.wait_for(state="visible", timeout=SIDE_LIMIT_MS)
    return s


QR_STUB = ("window.Html5Qrcode = function () {}; window.Html5Qrcode.prototype.start = function () { return new Promise("
           "() => {}); }; window.Html5Qrcode.prototype.stop = function () { return Promise.resolve(); };")


def _phone_pairing(step):
    """The pairing screens, on a phone with nothing saved: the first screen; it with both fields typed (the manual
    entry, its button ready); the camera's (a stand-in scanner that never answers — no camera here); the success."""
    def open_it(app, ctx):
        c = _side_context(app, ctx, copy=False, touch=True, init=f"window._RW_RELAY_WORKER_URL = {DEAD_RELAY!r};")
        c.route(lambda u: "html5-qrcode" in u, lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                                    body=QR_STUB))
        p = c.new_page()
        p.goto(f"http://localhost:{app.port}/readerwrangler.html")
        p.get_by_role("button", name="Scan QR Code").wait_for(timeout=SIDE_LIMIT_MS)
        if step == "scanning":
            p.get_by_role("button", name="Scan QR Code").click()
            p.get_by_text("Point your camera at the QR code").wait_for()
        elif step in ("manual", "success"):
            p.get_by_placeholder("Channel ID").fill("rw-screen-test-channel")
            p.get_by_placeholder("Passphrase").fill("screen test passphrase, not a real key")
            if step == "success":
                p.clock.install()       # the success screen shows for a second: the clock held, so it stays to be read
                p.get_by_role("button", name="Pair using these credentials").click()
                p.get_by_text("Paired successfully!").wait_for()
        return p.locator("#root")
    return open_it


BOOK = "the book's right-click menu"
FOLDER = "a folder's right-click menu"
VIEW = "the menu bar's View menu"
CATALOGUE = [
    # the menu bar
    Surface("the menu bar's File menu", "menu", "File", _menu_bar("File")),
    Surface(VIEW, "menu", "View", _menu_bar("View")),
    Surface("the menu bar's Tools menu", "menu", "Tools", _menu_bar("Tools")),
    Surface("the menu bar's Help menu", "menu", "Help", _menu_bar("Help")),
    Surface("View ▸ Theme", "submenu", "Theme", via=(VIEW, "Theme")),
    # right-click menus — the left pane
    Surface(FOLDER, "menu", "Folder options", _right_click_left(None, "Folder options", folder_id="f-scifi")),
    Surface("a folder's Move to ▸", "submenu", "Move to folder", via=(FOLDER, "Move to")),
    Surface("a Book List's right-click menu", "menu", "Book List options", _right_click_left("Read Next", "Book List options")),
    Surface("a Search's right-click menu", "menu", "Search options", _right_click_left("The Saga", "Search options")),
    Surface("the Trash's right-click menu", "menu", "Trash options", _right_click_left("Trash", "Trash options")),
    Surface("All Books' right-click menu", "menu", "All Books options", _right_click_left("All Books", "All Books options")),
    Surface("the Inbox's right-click menu", "menu", "Inbox options", _right_click_left("Inbox", "Inbox options")),
    Surface("the FOLDERS heading's right-click menu", "menu", "My Library options",
            _right_click_left(FOLDERS_HEADING, "My Library options")),
    # right-click menus — the right pane
    Surface(BOOK, "menu", "Book options", _book_menu()),
    Surface("the book menu's Move to ▸", "submenu", "Move to folder", via=(BOOK, "Move to")),
    Surface("the book menu's Copy to ▸", "submenu", "Copy to folder", via=(BOOK, "Copy to")),
    Surface("the book menu's Add to Book List ▸", "submenu", "Add to Book List", via=(BOOK, "Add to Book List")),
    Surface("the book menu's Share ▸", "submenu", "Share options", via=(BOOK, "Share")),
    Surface("the book menu's Tags ▸", "submenu", "Tags", via=(BOOK, "Tags")),
    Surface("the book menu's Set Price Goal ▸", "submenu", "Price goal options", via=(BOOK, "Set Price Goal")),
    Surface("the two-book menu", "menu", "Book options", _book_menu(books=2), again=True),   # its multi-book items
    Surface("the two-book menu's Edit ▸", "submenu", "Edit options", via=("the two-book menu", "Edit")),
    Surface("the right pane's empty-space menu", "menu", "Create folder", _blank_space),
    Surface("Auto-Organize Preview: a cover's right-click menu", "menu", "Add to a Book List", _preview_cover),
    # menus opened by a button
    Surface("the filter bar's Read Status", "menu", "Read Status",
            _button_menu('button[title="Filter by read status"]', "Read Status", _in_folder("f-kinds"))),
    Surface("the filter bar's Tags", "menu", "Tags",
            _button_menu('button[title="Filter by tags"]', "Tags", _in_folder("f-kinds"))),
    Surface("the filter bar's Ownership", "menu", "Ownership",
            _button_menu('button[title="Filter by ownership type"]', "Ownership", _in_folder("f-kinds"))),
    Surface("More filters ▸ Collections", "menu", "Collections",
            _button_menu('button[title^="Filter by Kindle Collection"]', "Collections", _more_filters)),
    Surface("More filters ▸ Amazon Rating", "menu", "Amazon Rating",
            _button_menu('button[title="Filter by Amazon rating"]', "Amazon Rating", _more_filters)),
    Surface("More filters ▸ My Rating", "menu", "My Rating",
            _button_menu('button[title="Filter by your rating"]', "My Rating", _more_filters)),
    Surface("More filters ▸ Series", "menu", "Series",
            _button_menu('button[title="Filter by series"]', "Series", _more_filters)),
    Surface("a search's 💾 results · Save ▾", "menu", "Save these results",
            _button_menu('button[title^="Save the filter as a Search"]', "Save these results", _with_results)),
    Surface("the FOLDERS heading's sort ▾", "menu", "Folder sort",
            _button_menu('button[aria-label="Change folder sort"]', "Folder sort")),
    Surface("the Folders view's Sort ▾", "menu", "Folder sort",
            _button_menu('[data-folder-sort-picker] button[title="Change folder sort"]', "Folder sort",
                         lambda app, ctx: ctx.go_to(_left(app, FOLDERS_HEADING)))),
    Surface("the right pane's Sort ▾", "menu", "Sort",
            _button_menu('button[title^="Click to change sort"]', "Sort", _in_folder("f-saga"))),
    Surface("the book window's Share ▾", "menu", "Share options",
            _button_menu('button[title="Share this book"]', "Share options", _book_window_share)),

    # ── the main screen: what's chosen must be seen (its states — the strips and the rest are next sprint, with #139) ──
    Surface("the main screen (a folder and a book chosen)", "screen", "main screen", _main_screen, chosen=2),

    # ── phase 2 (sprint 16) — windows (<Dialog>), each the way a person opens it ──
    Surface("File ▸ Data Status", "window", "Data Status", _from_menu_bar("File", "Data Status", "Data Status")),
    Surface("File ▸ Relay Setup", "window", "Relay Setup", _from_menu_bar("File", "Relay Setup", "Relay Setup")),
    Surface("Relay Setup ▸ ? (its help)", "window", "Understanding Relay Setup",
            _then_button(_from_menu_bar("File", "Relay Setup", "Relay Setup"), 'button[title^="How"], button:has-text("?")',
                         "Understanding Relay Setup")),
    Surface("File ▸ Restore Backup ▸ the question", "window", "Restore backup?", _restore_question(), written=RESTORE_TITLE),
    Surface("File ▸ Restore Backup ▸ the question, with books it would remove", "window", "Restore backup?",
            _restore_question(drop=3), again=True, written=RESTORE_TITLE),
    Surface("Tools ▸ Auto-Organize (choose authors)", "window", "Auto-Organize — Choose Authors",
            _from_menu_bar("Tools", "Auto-Organize", "Auto-Organize — Choose Authors")),
    Surface("Auto-Organize ▸ Show tips", "window", "Auto-Organize Tips",
            _then_button(_from_menu_bar("Tools", "Auto-Organize", "Auto-Organize — Choose Authors"),
                         'button[title="Show tips"]', "Auto-Organize Tips")),
    Surface("Tools ▸ Removed books", "window", "Books no longer in your Amazon library",
            _from_menu_bar("Tools", "Removed books", "Books no longer in your Amazon library")),
    Surface("Tools ▸ Manage Tags", "window", "Manage Tags", _from_menu_bar("Tools", "Manage Tags", "Manage Tags")),
    Surface("Tools ▸ Tag from Collections", "window", "Tag from Collections",
            _from_menu_bar("Tools", "Tag from Collections", "Tag from Collections")),
    Surface("Tools ▸ Reset App (the question)", "window", "Reset App Confirmation",
            _from_menu_bar("Tools", "Reset App", "Reset App Confirmation")),
    Surface("Help ▸ How To Use", "window", "How To Use ReaderWrangler",
            _from_menu_bar("Help", "How To Use", "How To Use ReaderWrangler")),
    Surface("Help ▸ Keyboard Shortcuts", "window", "Keyboard Shortcuts",
            _from_menu_bar("Help", "Keyboard Shortcuts", "Keyboard Shortcuts")),
    Surface("Help ▸ Diagnostics", "window", "Diagnostics", _from_menu_bar("Help", "Diagnostics", "Diagnostics")),
    Surface("Help ▸ Report a problem", "window", "Report a problem",
            _from_menu_bar("Help", "Report a problem", "Report a problem"), written="{T.title}"),
    Surface("Help ▸ About", "window", "About ReaderWrangler",
            _from_menu_bar("Help", "About ReaderWrangler", "About ReaderWrangler")),
    Surface("the book window", "window", "The Test Saga, Book One", _book_window,
            written="{modalBook.title || 'Book details'}"),
    Surface("Auto-Organize's Preview", "window", "Auto-Organize", _preview),
    Surface("Auto-Organize Preview ▸ Choose folder…", "window", "File under",
            _from_item("Auto-Organize Preview: a cover's right-click menu", "Choose folder… (or create new)",
                       "File under")),
    Surface("the book menu's Set Price Goal ▸ Custom…", "window", "Set Custom Price Goal",
            _from_item("the book menu's Set Price Goal ▸", "Custom...", "Set Custom Price Goal")),
    Surface("the two-book menu's Edit ▸ Author…", "window", "Edit Author",
            _from_item("the two-book menu's Edit ▸", "Author...", "Edit Author"), written="{config.title}"),
    Surface("a folder's right-click menu ▸ Folder Properties", "window", "Folder Properties",
            _from_item(FOLDER, "Folder Properties", "Folder Properties")),
    Surface("the book menu's Share ▸ Email to a Friend", "window", "Share by Email",
            _from_item("the book menu's Share ▸", "Email to a Friend", "Share by Email")),

    # ── old-style boxes: one opener per builder (its every call shares its look) ──
    Surface("an information box (Backup Restored)", "box", "infoBox", _info_box),
    Surface("a box while work runs (Saving Backup)", "box", "progressBox", _progress_box, after=_release_save),
    Surface("a yes / no box (Delete Search)", "box", "confirmBox", _confirm_box),
    Surface("a box with named answers (Delete Books and Folder)", "box", "choiceBox", _choice_box),
    Surface("a box that asks for a name (New Folder)", "box", "inputBox", _input_box),
    Surface("the owned-book warning (Delete)", "box", "deleteWarningBox", _delete_warning_box),

    # ── popups ──
    Surface("the filter bar's More filters panel", "popup", "More filters",
            lambda app, ctx: (_more_filters(app, ctx), _popup(app, "More filters"))[1]),
    Surface("More filters ▸ Date Added", "popup", "Date Added", _date_added),
    Surface("the column chooser (⚙)", "popup", "Show Columns", _show_columns),
    Surface("the status bar's 🕐 Recent messages", "popup", "Recent messages", _recent_messages),
    Surface("the search box's Recent searches", "popup", "Recent searches", _recent_searches),
    Surface("Edit ▸ Series…'s suggestions", "popup", "Series", _series_suggestions),
    Surface("Auto-Organize Preview: a cover's moves-from panel", "popup", "@autoOrgSrcPopup", _preview_source),
    Surface("Auto-Organize Preview: a cover's hover card", "popup", "@previewTip",
            _hover_card(_preview, 'div[style*="width: 46px"]')),
    Surface("the book list: a book's hover card", "popup", "@coverTip", _hover_card(_in_saga, "tbody tr")),

    # ── notes (toasts): each look ──
    Surface("a note (toast)", "note", "toast:info", _toast("info")),
    Surface("a warning note (toast)", "note", "toast:warning", _toast("warning")),
    Surface("an error note (toast)", "note", "toast:error", _toast("error")),

    # ── sprint 16's second half (Ron, 2026-12-28): the windows that were on LATER, each in a browser of its own set up
    # for it (group 'states') ──
    Surface("the Demo Library's strip ▸ Start with my own books", "window", "Start with my own books", _leave_demo_window,
            after=_close_sides, group="states"),
    Surface("books from Amazon waiting as the page opens", "window", "📚 Your books from Amazon are ready",
            _waiting_window, after=_close_sides, group="states"),
    Surface("File ▸ Data Status ▸ Review (two copies of one book)", "window", "Review Duplicates", _duplicates_window,
            after=_close_sides, group="states"),
    Surface("another tab reset the app", "window", "ReaderWrangler was reset in another tab.", _store_gone_window,
            written="{BOOK_STORE_TEXT.goneTitle(bookStoreGone)}", after=_close_sides, group="states"),
    Surface("File ▸ Import from Relay, the cloud copy damaged", "window", "Sync data check failed", _corruption_window,
            after=_close_sides, group="states"),
    Surface("File ▸ Restore from Relay ▸ the question", "window", "Restore your cloud library?", _cloud_restore_question,
            again=True, written=RESTORE_TITLE, after=_close_sides, group="states"),
    Surface("an empty start with a copy in the cloud library (the hold)", "window", "Bring your library back?", _cloud_hold_window,
            written="{H.title}", after=_close_sides, group="states"),
    Surface("the bookmarklet clicked on an empty page with no key", "window", "Cloud Sync Key found", _key_offer_window,
            written="{CLOUD_RESTORE_WORDS.keyTitle}", after=_close_sides, group="states"),
    Surface("the cloud light, clicked", "window", "Your cloud library", _cloud_light_window,
            written="{CLOUD_RESTORE_WORDS.lightTitle}", after=_close_sides, group="states"),
    Surface("a new folder while a search hides it", "window", "New folder is hidden", _hidden_folder_window,
            after=_close_sides, group="states"),
    Surface("the app reopened after Save, reset and restore…", "window", "Restore your data", _restore_saved_window,
            after=_close_sides, group="states"),
    Surface("a start whose saved folders can't be read (STORE-01)", "window", "Your folders couldn't be loaded",
            _folders_not_loaded_window, after=_close_sides, group="states"),
    Surface("a Restore with folders while the browser is too full to keep a copy", "window", "Restore Backup",
            _restore_for_good_window, after=_close_sides, group="states"),

    # ── the start screens (readerwrangler.html), when the app doesn't start ──
    Surface("the start screen: couldn't load", "start", "start:ReaderWrangler couldn't load", _start_screen("couldnt"),
            after=_close_sides),
    Surface("the start screen: Something went wrong", "start", "start:Something went wrong", _start_screen("broke"),
            after=_close_sides),
    Surface("the start screen: Something went wrong, on a phone", "start", "start:Something went wrong",
            _start_screen("phone"), after=_close_sides, again=True),
    Surface("the start screen: still can't start after restoring", "start",
            "start:ReaderWrangler still can't start after restoring", _start_screen("again"), after=_close_sides),

    # ── the phone (the compact view), each screen and popup a person reads ──
    Surface("the phone: home", "phone", "phone:view:dashboard", _phone_home),
    Surface("the phone: the folder drawer", "phone", "phone:overlay:drawer", _phone_drawer),
    Surface("the phone: the ⋮ menu", "phone", "phone:overlay:menu", _phone_menu),
    Surface("the phone: the ⋮ menu's credentials", "phone", "phone:credentials", _phone_credentials),
    Surface("the phone: a folder", "phone", "phone:view:folder", _phone_folder),
    Surface("the phone: a book's details", "phone", "phone:view:detail", _phone_book),
    Surface("the phone: search results", "phone", "phone:view:search", _phone_search),
    Surface("the phone: loading", "phone", "phone:loading", _phone_loading, after=_close_sides),
    Surface("the phone: pairing", "phone", "phone:pairing:prompt", _phone_pairing("prompt"), after=_close_sides),
    Surface("the phone: pairing, the credentials typed", "phone", "phone:pairing:prompt", _phone_pairing("manual"),
            after=_close_sides, again=True),
    Surface("the phone: pairing, scanning", "phone", "phone:pairing:scanning", _phone_pairing("scanning"),
            after=_close_sides),
    Surface("the phone: paired", "phone", "phone:pairing:success", _phone_pairing("success"), after=_close_sides),

    # ── the site pages, each in a tab of its own ──
] + [Surface(f"the site page {p}", "page", p, _site_page(p), after=_close_tabs)
     for p in ("index.html", "features.html", "tutorials.html", "security.html", "changelog.html", "reset.html")]

# What the catalogue doesn't measure yet — every other surface in the code, with why and when. A menu can't be put here:
# phase 1 measures every menu (test_surfaces_listed.py refuses one). Keyed by the label as the code writes it.
LATER = {
    # Empty since sprint 16's second half (Ron, 2026-12-28): #138 closes whole — every window, box, note, site page, phone
    # screen and start screen is measured. The strips are #139's ("Every strip that asks for your attention gets noticed",
    # its Decided 4): it builds their one shared strip and measures it with this catalogue — an entry for one here must
    # say "#139" (test_surfaces_listed.py SURFACE-013).
}
BY_NAME = {s.name: s for s in CATALOGUE}
