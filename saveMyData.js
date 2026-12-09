// saveMyData.js — "Save my data to a file first" (7.35.0; TODO 20261125-1431 "The 'Something went wrong' screen…",
// item 2 — decided Ron + Claude, 2026-11-22).
//
// Where the app broke (the "Something went wrong" screen, readerwrangler.html) or won't open at all (the reset page,
// reset.html), a reset is offered — and a reset erases everything ReaderWrangler keeps in this browser. This saves it to
// ONE file first, with no app code: the app is what broke, so this is a plain script, loaded by both pages right after
// reportProblem.js, and published as window.RWSaveMyData (one implementation, two pages — Law 22).
//
// What it reads, read-only: the saved items (every "readerwrangler-…" item this site keeps in the browser, as stored —
// a damaged one is kept as its text) and the book store (the browser database ReaderWranglerDB → books, the names
// storage.js uses — test/saveMyData.test.js keeps the two in step). It never MAKES the book store: in a browser that has
// none, an empty one made here would stop the app from ever making its own (storage.js makes it only when the database
// is new), so the read gives up instead (EMERG-012).
//
// The file is NOT a backup, and doesn't pretend to be: Restore Backup refuses it (it carries no backup mark — "Not a
// Backup File"; EMERG-011). It holds the two stores as they are — to keep, or to send to us so we can help. Left out:
// the Cloud Sync credentials (the saved item readerwrangler-relay) — whoever has them can read and change the cloud
// library, and this file is made to be sent.
//
// Saving: the file window first where the browser has one (window.showSaveFilePicker — the click's permission is spent
// on it before the slow read, and "Saved" then means written), else a download. The way File → Save Backup saves
// (readerwrangler.js), and its file name pattern: readerwrangler-<what>-<date> <hh.mm>.json.
//
// Tests: test/saveMyData.test.js (SAVEFN-), test/ui/test_emergency.py (EMERG-), test/ui/test_reset_page.py (RESETPG-).
(function () {
'use strict';

const PREFIX = 'readerwrangler-';                 // every item the app saves in this browser starts with it
const LEFT_OUT = Object.freeze(['readerwrangler-relay']);   // the Cloud Sync credentials (uiHelpers.js RELAY_KEY)
const DB_NAME = 'ReaderWranglerDB';               // storage.js DB_NAME
const BOOKS_STORE = 'books';                      // storage.js BOOKS_STORE

// The words people see — ONE copy, for both pages. (Drafts for Ron — GLOSSARY.md's voice.)
const TEXT = Object.freeze({
    button: 'Save my data to a file first',
    explain: 'Your books, folders and settings from this browser, in one file — to keep, or to send us so we can help. '
        + "It isn't a backup: Restore Backup can't open it. Your Cloud Sync credentials are left out.",
    saving: 'Saving your data…',
    saved: (name, books) => `Saved: ${name} (${books === 1 ? '1 book' : `${books.toLocaleString()} books`})`,
    cancelled: 'Nothing was saved — the file window was closed.',
    failed: "Your data couldn't be saved to a file.",
    // the file's own first line, for anyone who opens it
    about: "ReaderWrangler's data from one browser, saved before a reset. Not a backup: Restore Backup can't open it. "
        + 'Keep it, or send it to us so we can help.',
});

const two = (n) => String(n).padStart(2, '0');
// The name, in Save Backup's pattern (readerwrangler.js): readerwrangler-saved-data-2026-12-08 21.30.json
function fileName(now) {
    return `readerwrangler-saved-data-${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())} `
        + `${two(now.getHours())}.${two(now.getMinutes())}.json`;
}

// The saved items to put in the file, from a storage (localStorage, or a stand-in with length / key(i) / getItem):
// { items: {name: its text, as stored}, leftOut: [names held back] }.
function savedItems(storage) {
    const items = {};
    const leftOut = [];
    for (let i = 0; i < storage.length; i++) {
        const name = storage.key(i);
        if (!name || !name.startsWith(PREFIX)) continue;
        if (LEFT_OUT.includes(name)) { leftOut.push(name); continue; }
        items[name] = storage.getItem(name);
    }
    return { items, leftOut: leftOut.sort() };
}

// The file's contents. books: the book store's records as stored (null: it couldn't be read — bookStoreProblem says why).
function buildFile({ items, leftOut, books, bookStoreProblem, from, build, now }) {
    return {
        about: TEXT.about,
        savedFrom: from || null,
        savedAt: now.toISOString(),
        page: build || null,
        leftOut: leftOut || [],
        savedItems: items || {},
        books: books || [],
        bookStoreProblem: bookStoreProblem || null,
    };
}

// --- the browser half -------------------------------------------------------------------------------------------
const hasLog = () => typeof rwLog !== 'undefined' && !!rwLog && typeof rwLog.log === 'function';   // eslint-disable-line no-undef

// The book store's records, read-only: resolves to the list ([] when this browser has no book store, or a store with no
// books table), or rejects with the browser's reason. Opened WITHOUT a version: an existing store opens as it is; a
// missing one would be created — so that creation is cancelled before it happens (the upgrade step aborted), and
// nothing is left behind.
function readBooks() {
    return new Promise((resolve, reject) => {
        let request;
        try { request = indexedDB.open(DB_NAME); } catch (e) { reject(e); return; }
        let none = false;
        request.onupgradeneeded = (e) => { none = true; e.target.transaction.abort(); };   // there was no book store
        request.onerror = (e) => {
            if (none) { e.preventDefault(); resolve([]); } else reject(request.error);
        };
        request.onblocked = () => reject(new Error('the book store is busy in another tab'));
        request.onsuccess = () => {
            const db = request.result;
            if (!db.objectStoreNames.contains(BOOKS_STORE)) { db.close(); resolve([]); return; }
            const all = db.transaction([BOOKS_STORE], 'readonly').objectStore(BOOKS_STORE).getAll();
            all.onsuccess = () => { db.close(); resolve(all.result || []); };
            all.onerror = () => { db.close(); reject(all.error); };
        };
    });
}

// The file window (where the browser has one) — called first, in the click. Resolves to the chosen file, null (no file
// window here: a download instead), or 'cancelled'.
async function chooseFile(name) {
    if (typeof window.showSaveFilePicker !== 'function') return null;
    try {
        return await window.showSaveFilePicker({
            suggestedName: name, types: [{ description: 'ReaderWrangler data', accept: { 'application/json': ['.json'] } }] });
    } catch (e) {
        if (e && e.name === 'AbortError') return 'cancelled';
        return null;   // the file window refused (not allowed here): a download instead
    }
}

// Saves everything to one file. opts: { from (the place, for the file and the log), build }. Resolves to
// { state: 'saved', name, books } | { state: 'cancelled' } | { state: 'failed', error }. Call it from the click itself.
async function save(opts) {
    const now = new Date();
    const suggested = fileName(now);
    const where = (opts && opts.from) || 'a page';
    const chosen = await chooseFile(suggested);
    if (chosen === 'cancelled') {
        if (hasLog()) rwLog.log('info', 'BACKUP', `Save my data: the file window was closed — nothing saved (${where})`);   // eslint-disable-line no-undef
        return { state: 'cancelled' };
    }
    try {
        let books = null;
        let bookStoreProblem = null;
        try { books = await readBooks(); } catch (e) {
            bookStoreProblem = String((e && e.message) || e);
            if (hasLog()) rwLog.log('warning', 'BACKUP-11', `Save my data: the book store couldn't be read — the file holds the saved items only: ${bookStoreProblem}`);   // eslint-disable-line no-undef
        }
        let saved = { items: {}, leftOut: [] };
        try { saved = savedItems(window.localStorage); } catch (e) { /* storage refused: no saved items to put in */ }
        const file = buildFile({ ...saved, books, bookStoreProblem, from: where, build: opts && opts.build, now });
        const blob = new Blob([JSON.stringify(file, null, 2)], { type: 'application/json' });
        let name = suggested;
        if (chosen) {
            const writable = await chosen.createWritable();
            await writable.write(blob);
            await writable.close();
            name = chosen.name || suggested;
        } else {
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = suggested;
            document.body.append(a);
            a.click();
            a.remove();
            setTimeout(() => URL.revokeObjectURL(url), 60000);   // after the download has taken it
        }
        const count = (books || []).length;
        if (hasLog()) rwLog.log('info', 'BACKUP', `Save my data: ${count} books and ${Object.keys(file.savedItems).length} saved items → ${name} (${where})`);   // eslint-disable-line no-undef
        return { state: 'saved', name, books: count };
    } catch (error) {
        if (hasLog()) rwLog.log('error', 'BACKUP-10', `Save my data failed: ${(error && error.message) || error}`, { stack: error && error.stack });   // eslint-disable-line no-undef
        return { state: 'failed', error };
    }
}

// --- the plain pages: the button, what it's for, and a line saying how the save went ---------------------------------
const el = (tag, css, text) => { const n = document.createElement(tag); if (css) n.style.cssText = css; if (text != null) n.textContent = text; return n; };
const BUTTON = 'padding:9px 16px;border-radius:8px;font-size:.9em;font-weight:600;cursor:pointer;font-family:inherit;'
    + 'background:#2563eb;color:#fff;border:none;';

function addButton(container, opts) {
    const wrap = el('div', 'margin:0 0 20px;');
    wrap.id = 'rwSaveMyData';
    const button = el('button', BUTTON, TEXT.button);
    button.type = 'button';
    const status = el('div', 'font-size:.85em;margin-top:8px;min-height:1.3em;');
    status.setAttribute('role', 'status');
    const say = (words, color) => { status.textContent = words; status.style.color = color; };
    button.addEventListener('click', () => {
        button.disabled = true;
        say(TEXT.saving, 'var(--text-muted,#64748b)');
        save(opts).then((r) => {
            button.disabled = false;
            if (r.state === 'saved') say(`✓ ${TEXT.saved(r.name, r.books)}`, '#15803d');
            else if (r.state === 'cancelled') say(TEXT.cancelled, 'var(--text-muted,#64748b)');
            else say(`⚠ ${TEXT.failed}`, '#b45309');
        });
    });
    wrap.append(button, el('div', 'font-size:.85em;line-height:1.5;margin-top:8px;color:var(--text-muted,#64748b);', TEXT.explain), status);
    container.append(wrap);
    return wrap;
}

const api = Object.freeze({ PREFIX, LEFT_OUT, DB_NAME, BOOKS_STORE, TEXT, fileName, savedItems, buildFile, readBooks, save,
    addButton });
if (typeof window !== 'undefined') window.RWSaveMyData = api;   // written out: the name check reads `window.X =` (check-names.js)
if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();
