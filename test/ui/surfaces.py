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


# ── the catalogue ─────────────────────────────────────────────────────────────────────────────────────────────────────
GROUPS = {"menu": "menus", "submenu": "menus", "window": "windows", "box": "windows", "popup": "popups",
          "note": "popups", "page": "pages", "screen": "windows"}


class Surface:
    def __init__(self, name, kind, label, open=None, via=None, again=False, written=None, after=None, chosen=0):
        self.name, self.kind, self.label, self.open_fn, self.via = name, kind, label, open, via
        self.again = again      # the same menu as another entry, in another state (not a second place in the code)
        self.written = written or label     # the label as the CODE writes it, when that's an expression ({config.title})
        self.after = after      # after(app, ctx): what closes it when Esc can't (a running box; a site page's tab)
        self.chosen = chosen    # how many chosen items it shows (each must be marked so it can be seen — rw.App.states)
        self.group = GROUPS[kind]           # test_readable.py's processes: one per theme and group
        # a box drawn over the page — a toast too (Ron, 2026-12-27: notes looked "like a field") — must show its edge
        self.edge = kind not in ("page", "screen")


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
    Surface("File ▸ Restore Backup ▸ the question", "window", "Restore backup?", _restore_question()),
    Surface("File ▸ Restore Backup ▸ the question, with books it would remove", "window", "Restore backup?",
            _restore_question(drop=3), again=True),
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

    # ── the site pages, each in a tab of its own ──
] + [Surface(f"the site page {p}", "page", p, _site_page(p), after=_close_tabs)
     for p in ("index.html", "features.html", "tutorials.html", "security.html", "changelog.html", "reset.html")]

# What the catalogue doesn't measure yet — every other surface in the code, with why and when. A menu can't be put here:
# phase 1 measures every menu (test_surfaces_listed.py refuses one). Keyed by the label as the code writes it.
LATER = {
    # windows that need a state no quick action reaches (sprint 16: Ron's "a window that can't be reached cheaply goes
    # here with its reason, never silently") — each is built from the same <Dialog> panel the measured ones are
    "Start with my own books": "the Demo Library loaded (its strip's button) — measured with the strips, next sprint (#139)",
    "📚 Your books from Amazon are ready": ("an upload waiting on the relay (test_waiting_books.py's set-up) — next "
                                          "sprint, with the strips (#139)"),
    "Review Duplicates": "a library with two copies of one book (Data Status ▸ Review) — next sprint",
    "{BOOK_STORE_TEXT.goneTitle(bookStoreGone)}": "another tab resetting the app (test_reset.py's set-up) — next sprint",
    "Sync data check failed": "an Import whose cloud copy fails its check — next sprint",
    "New folder is hidden": "a folder made while filters hide it — next sprint",
    "Restore your data": ("only after the broken-start screen's Save, reset and restore… reopens the app (#018, sprint "
                          "16; test_emergency.py's set-up) — next sprint"),
    "Your folders couldn't be loaded": ("a start whose saved folders can't be read, with no books in the browser (#019, "
                                        "Ron 2026-12-27; test_unreadable_org.py UNREAD-003's set-up) — next sprint"),
    "Restore Backup": ("a Restore with folders while the unreadable folders couldn't be kept aside — a full browser (#019, "
                       "Ron 2026-12-27; test_unreadable_org.py UNREAD-013's set-up) — next sprint"),
}
BY_NAME = {s.name: s for s in CATALOGUE}
