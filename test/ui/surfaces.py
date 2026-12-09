"""
test/ui/surfaces.py — THE catalogue of everything a person reads, and how a test opens each (TODO "Every window, menu and
panel readable in all four themes", Ron 2026-12-07, Decided items 1–3). ONE list, read by two tests:

    test/test_surfaces_listed.py   tier 1, no browser — every menu in the code has an entry here (a new one can't be
                                   born unchecked: the commit that adds it fails until it's listed)
    test/ui/test_readable.py       tier 2 — opens every entry in all four themes and measures every piece of text in it
                                   (rw.App.readings — 4.5:1, or 3:1 for large text)

Phase 1 (7.35.0): MENUS — the menu bar's menus and their sub-menus, every right-click menu and its sub-menus, and every
button that opens a menu (the filter bar's, the sort pickers', Save ▾, the book window's Share ▾). Later phases add their
own KIND and FINDER here — windows (<Dialog>), the old-style boxes, popups, strips, notes, the phone view, the site pages —
and the two tests take them in with no change of their own. What's still to come is listed in LATER, each with its phase,
so the completeness check already covers every popup in the code: nothing is silently left out.

A surface:
    name     what a person would call it
    kind     'menu' | 'submenu' (phase 1) — later 'window', 'box', 'popup', 'strip', 'note', 'phone', 'page'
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


def found_in_code(read):
    """Every popup the code can open — [(kind, label, where)]. `read(name)` returns a source file's text.
       kind 'menu'  : any element with role="menu" (a menu or a sub-menu), labelled by its ariaLabel / aria-label;
       kind 'popup' : any other <Popover> / <FlipToFitPopup> (a dialog-like panel, a list) — its role and label, or, with
                      none, '@' + the state that opens it (x={autoOrgSrcPopup.x} → '@autoOrgSrcPopup').
    A label {expr} in EXPANSIONS becomes one entry per name in the code's own list."""
    out = []
    for src in SOURCES:
        text = read(src)
        for line, tag, attrs in _tags(text):
            role = _attr(attrs, "role")
            if role != "menu" and tag not in ("Popover", "FlipToFitPopup"):
                continue
            label = _attr(attrs, "ariaLabel", "aria-label")
            if label is None:
                state = re.search(r"\b(?:x|anchorRef|open)=\{!?(\w+)", attrs)
                label = "@" + (state.group(1) if state else f"line {line}")
            names = [label]
            m = re.fullmatch(r"\{(\w+)\}", label)
            if m and m.group(1) in EXPANSIONS:
                listed = re.search(EXPANSIONS[m.group(1)], text)
                names = re.findall(r"['\"]([^'\"]+)['\"]", listed.group(1)) if listed else [label]
            for n in names:
                out.append(("menu" if role == "menu" else "popup", n, f"{src}:{line}"))
    return out


# ── the catalogue ─────────────────────────────────────────────────────────────────────────────────────────────────────
class Surface:
    def __init__(self, name, kind, label, open=None, via=None, again=False):
        self.name, self.kind, self.label, self.open_fn, self.via = name, kind, label, open, via
        self.again = again      # the same menu as another entry, in another state (not a second place in the code)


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


class Ctx:
    """What an opener needs besides the app: going to a place (a click the way a person makes it, then the page caught
    up). go(folder_id) — a folder in the left pane; go_to(locator) — anything else."""
    def __init__(self, app):
        self.app = app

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
    up = page.locator('[role="menu"]:visible, [role="dialog"]:visible, .rw-popup:visible')
    for _ in range(8):
        if up.count() == 0:
            break
        page.keyboard.press("Escape")
        app.caught_up()
    left = up.count()
    clear = page.get_by_role("button", name=re.compile(r"^\s*Clear All"))
    if clear.count() and clear.first.is_visible():
        clear.first.click()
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
]

# What the catalogue doesn't measure yet — every other popup in the code, with the phase that takes it in. A menu can't be
# put here: phase 1 measures every menu (test_surfaces_listed.py refuses one).
LATER = {
    "More filters": "phase 2 (popups) — the filter bar's More panel",
    "Date Added": "phase 2 (popups) — More filters ▸ Date Added",
    "Show Columns": "phase 2 (popups) — the column chooser (the ⚙ button, or a right-click on the list's headings)",
    "Recent messages": "phase 2 (popups) — the status bar's 🕐 list of messages",
    "Recent searches": "phase 2 (popups) — the search box's list of recent searches",
    "Series": "phase 2 (popups) — the Series suggestions under the book window's and Edit ▸ Series' field",
    "@autoOrgSrcPopup": "phase 2 (popups) — Auto-Organize Preview: a cover's 'moves from / stays in' panel",
}
BY_NAME = {s.name: s for s in CATALOGUE}
