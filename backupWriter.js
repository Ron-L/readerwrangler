// backupWriter.js — the one backup writer (7.37.0; TODO #043 "One backup writer…" — docs/design/BACKUP-MARKERS.md §2–§3,
// the build plan BACKUP-MARKERS-PLAN.md). Published as window.RWBackup; require()-able in Node for its tests
// (test/backupWriter.test.js, BWRITE-).
//
// Today two builders write a backup — Save Backup (readerwrangler.js exportBackup) and the Complete Copy sent to the cloud
// library (buildDeviceStatePayload) — and they already differ. This is the ONE writer both move onto (build step 5), and
// the emergency save after them (#018, step 7). A stand-alone script: no React, no app code, so it still runs on the
// "Something went wrong" screen and the reset page. Its pieces, each with one job:
//   buildBackup(stored, choices) — PURE: one file from what storage holds (no screen, no browser)
//   backupFileName(now, markers) — THE name of a backup file: … (incomplete).json, … (demo).json
//   saveFile({ name, build, type }) — the one picker-first save: the file window first, then the slow work, then written
//   readStoredLibrary()          — what storage holds, read-only: the book records, the organization, the settings
//   expectedMarkers()            — what a backup saved now will be, as far as can be told at once (for its name)
// The page loads it after uiHelpers.js and bookFields.js (readerwrangler.html).
//
// The file it writes (decided, Ron 2026-12-10): "schemaVersion": "3.0" — a first number every version since 7.26 refuses
// cleanly; all 12 view settings; no hiddenInstances; the key's section LAST, so instructions can say "it's at the end".
// A section that couldn't be read says so in its own place — {"missing": true, "why": "couldn't be read"} — never in a list
// at the top; the key left out on purpose is "relay": {"leftOut": true}. What a file is, Restore works out by reading it
// (backupCheck.js backupMarkers). Until step 5 nothing calls the writer: no file says "3.0" before Restore reads "3.0".
(function () {
'use strict';

const SCHEMA_VERSION = '3.0';
const MISSING_WHY = "couldn't be read";
// THE view settings a backup carries — the twelve this browser saves (readerwrangler.js, the view settings' save), in
// that order. Restore applies them only in an empty browser (Ron, 2026-11-08: "restore changes organization, not views").
const VIEW_SETTINGS = Object.freeze(['selectedFolderId', 'explorerView', 'explorerSort', 'explorerCoverCols', 'leftPaneWidth',
    'folderSortSettings', 'folderListSort', 'visibleColumns', 'columnWidths', 'columnOrder', 'explorerGroupOn', 'sectionsCollapsed']);

const inNode = typeof module !== 'undefined' && module.exports;
// the one book packer (bookFields.js) — a plain script name in the page, require()d in Node
const pack = inNode ? require('./bookFields.js').packBook : packBook;   // eslint-disable-line no-undef

const missing = () => ({ missing: true, why: MISSING_WHY });
const refused = (why) => Object.assign(new Error(`The backup writer refused: ${why}`), { writerRefused: true });
const withBookIds = (list) => (list || []).map(x => ({ ...x, bookIds: x.bookIds || [] }));

// stored — what storage holds (readStoredLibrary, step 3):
//   books: the app's books (as the book store keeps them) | null when they couldn't be read (booksProblem says why)
//   organization: { folders, bookLists, savedSearches, tagRegistry, blankImageBooks } | null when it couldn't be read
//     (organizationProblem; organizationText: the text that couldn't be used) · organizationSavedAt: its own saved time
//   view: the saved view settings | null (none saved; viewProblem: they couldn't be read) · theme
//   status: { libraryStatus, collectionsStatus } (the dates of the last fetches) · key: the Cloud Sync Key | null · demo
// choices — what each caller adds (BACKUP-MARKERS.md §2):
//   key: 'include' (Save Backup, the emergency save — the default) | 'leaveOut' (a shareable file)
//   forCloud: true — the Complete Copy: complete only (a section missing → refused), savedAt, never a key, never the demo
//   demo: true — a demo file (also when stored.demo says this browser holds the Demo Library): "demo": true, no key
//   fetcherVersion (only a log line reads it), appVersion, now (a Date; for the tests)
// Returns the file as an object; throws an Error with writerRefused when the build isn't allowed.
function buildBackup(stored, choices) {
    const s = stored || {};
    const c = choices || {};
    const now = c.now || new Date();
    const forCloud = c.forCloud === true;
    const demo = c.demo === true || s.demo === true;
    if (forCloud && demo) throw refused('the Demo Library is never sent to the cloud library');
    const fetcherVersion = c.fetcherVersion || (forCloud ? 'device-state' : 'app-export');
    const status = s.status || {};
    const lib = status.libraryStatus || {};
    const col = status.collectionsStatus || {};
    const books = Array.isArray(s.books) ? s.books : null;
    const marked = [];   // the sections written as missing
    const orMissing = (name, ok, value) => { if (ok) return value(); marked.push(name); return missing(); };

    const file = {};
    if (demo) file.demo = true;
    file.schemaVersion = SCHEMA_VERSION;
    file.isBackup = true;
    file.books = orMissing('books', books, () => {
        const items = books.map(pack);
        return { fetchDate: lib.loadDate || now.toISOString(), fetcherVersion, totalBooks: items.length, items };
    });

    const o = s.organization && typeof s.organization === 'object' ? s.organization : null;
    const org = {};
    if (forCloud) org.savedAt = s.organizationSavedAt || now.getTime();   // the organization's own time, not "now" (the phone's guard)
    org.blankImageBooks = orMissing('blankImageBooks', o, () => Array.from(o.blankImageBooks || []));
    org.folders = orMissing('folders', o, () => withBookIds(o.folders));
    if (s.view || s.viewProblem) {
        org.explorerSettings = orMissing('explorerSettings', s.view && !s.viewProblem, () => {
            const v = {};
            for (const k of VIEW_SETTINGS) if (s.view[k] !== undefined) v[k] = s.view[k];
            return v;
        });
    }
    org.exportDate = now.toISOString();
    org.tagRegistry = orMissing('tagRegistry', o, () => o.tagRegistry || {});
    org.savedSearches = orMissing('savedSearches', o, () => o.savedSearches || []);
    org.bookLists = orMissing('bookLists', o, () => withBookIds(o.bookLists));
    org.theme = s.theme || 'auto';
    org.appVersion = c.appVersion || s.appVersion || null;
    if (!o && typeof s.organizationText === 'string') org.unreadableText = s.organizationText;   // for a person to mend by hand
    file.organization = org;

    // collections: only when they were fetched (as today: none fetched → none written, and Restore resets them to none);
    // they come from the book records, so with the books unreadable they are marked too
    if (col.loadStatus !== 'empty' && col.loadDate) {
        file.collections = orMissing('collections', books, () => {
            const items = books.filter(b => b.collections || b.readStatus)
                .map(b => ({ asin: b.asin, readStatus: b.readStatus || 'UNKNOWN', collections: b.collections || [] }));
            return { fetchDate: col.loadDate, fetcherVersion, totalBooksScanned: items.length,
                     booksWithCollections: items.filter(b => b.collections.length > 0).length, items };
        });
    }

    if (forCloud && marked.length) throw refused(`the Complete Copy must be complete — missing: ${marked.join(', ')}`);
    // the key: LAST (the end of the file). Never in the cloud copy; never in a demo file (Restore never takes one from it)
    if (!forCloud) {
        if (demo || c.key === 'leaveOut') file.relay = { leftOut: true };
        else if (s.key && s.key.channelId) file.relay = s.key;
    }
    return file;
}

// THE name of a backup file (#206 step A — BACKUP-MARKERS.md §5, §10.9): readerwrangler-backup-2026-12-24 14.05.json, the
// local date and time; a file that isn't a whole, ordinary backup says so in its name — "(incomplete)" (a section couldn't
// be read), "(demo)" (the Demo Library), both "(demo, incomplete)". markers: backupCheck.js backupMarkers' answer for the
// file ({ demo, complete }; none → a complete backup). Only a person reads the name: Restore never trusts it, it reads the
// file (backupMarkers).
function backupFileName(now, markers) {
    const d = now || new Date();
    const two = (n) => String(n).padStart(2, '0');
    const m = markers || {};
    const kinds = [m.demo === true && 'demo', m.complete === false && 'incomplete'].filter(Boolean);
    return `readerwrangler-backup-${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())} ${two(d.getHours())}.${two(d.getMinutes())}`
        + (kinds.length ? ` (${kinds.join(', ')})` : '') + '.json';
}

// The kinds of file saveFile writes: what the file window offers, and the file's type. A backup by default.
const BACKUP_FILE = Object.freeze({ description: 'ReaderWrangler backup', accept: { 'application/json': ['.json'] }, mime: 'application/json' });
const SPREADSHEET = Object.freeze({ description: 'Spreadsheet (CSV)', accept: { 'text/csv': ['.csv'] }, mime: 'text/csv;charset=utf-8' });

// The one picker-first save (BACKUP-MARKERS.md finding 6; Law 22 — Save Backup, Save as Spreadsheet and the emergency save):
// the file window first where the browser has one (window.showSaveFilePicker — called in the click, before the slow work, so
// the click's permission is spent on it), then build() (an object → its JSON, or text, written as it is), then written — so
// "saved" means written. Without a file window (or when the browser refuses it), a download. type: BACKUP_FILE (the
// default) | SPREADSHEET. Resolves to { state: 'saved', name, size } | { state: 'cancelled' } | { state: 'failed', error };
// the caller says it (and logs it, in its own area). (A saved outcome says how: via 'picker' | 'download'.)
async function saveFile({ name, build, type }) {
    const kind = type || BACKUP_FILE;
    let handle = null;
    if (typeof window.showSaveFilePicker === 'function') {
        try {
            handle = await window.showSaveFilePicker({ suggestedName: name, types: [{ description: kind.description, accept: kind.accept }] });
        } catch (e) {
            if (e && e.name === 'AbortError') return { state: 'cancelled' };
            handle = null;   // the file window refused (not allowed here): a download instead
        }
    }
    try {
        const content = await build();
        const text = typeof content === 'string' ? content : JSON.stringify(content, null, 2);
        const blob = new Blob([text], { type: kind.mime });
        if (handle) {
            const writable = await handle.createWritable();
            await writable.write(blob);
            await writable.close();
            return { state: 'saved', name: handle.name || name, size: blob.size, via: 'picker' };
        }
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = name;
        document.body.append(a);
        a.click();
        a.remove();
        const later = setTimeout(() => URL.revokeObjectURL(url), 60000);   // after the download has taken it
        if (later && later.unref) later.unref();   // (Node, the tests: the timer doesn't hold the process open)
        return { state: 'saved', name, size: blob.size, via: 'download' };
    } catch (error) {
        return { state: 'failed', error };
    }
}

// --- the browser half: storage, read-only (build step 3) ----------------------------------------------------------
// ReaderWrangler's database, by storage.js's names (BWRITE-010 keeps the two in step).
const DB_NAME = 'ReaderWranglerDB';   // storage.js DB_NAME
const BOOKS_STORE = 'books';          // storage.js BOOKS_STORE

// The book records, read-only (from #018's held saveMyData.js, fix/error-screen): resolves to the list ([] when this
// browser has no database, or one with no books table), or rejects with the browser's reason. Opened WITHOUT a version:
// an existing database opens as it is; a missing one would be created — so that creation is cancelled before it happens
// (the upgrade step aborted) and nothing is left behind. (storage.js loadBooksFromIndexedDB is not used: it opens with a
// version — making the database in an empty browser, which would stop the app from ever making its own — and it resets
// the 7.27.0 "nothing changed" snapshot the start's save relies on.)
function readBooks() {
    return new Promise((resolve, reject) => {
        let request;
        try { request = indexedDB.open(DB_NAME); } catch (e) { reject(e); return; }
        let none = false;
        request.onupgradeneeded = (e) => { none = true; e.target.transaction.abort(); };   // there was no database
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

// What storage holds, for buildBackup — read from storage, never the screen (#043 item 5: after a start that failed, the
// screen is empty but storage still holds the whole library). READ-ONLY: nothing is written, no database is made. In the
// app, the book saves already queued land first (storage.js whenBooksSaved); where storage.js isn't loaded (the
// emergency screen, the reset page) there is none to wait for. The organization goes through THE reading the start uses
// (uiHelpers.js readSavedOrganization), the rest through the one reader (readSaved). Needs uiHelpers.js and bookFields.js.
async function readStoredLibrary({ storage } = {}) {
    const store = storage || window.localStorage;
    if (typeof whenBooksSaved === 'function') await whenBooksSaved();   // eslint-disable-line no-undef
    let books = null;
    let booksProblem = null;
    try { books = (await readBooks()).map(normalizeBook); }            // eslint-disable-line no-undef
    catch (e) { booksProblem = String((e && e.message) || e); }
    const o = readSavedOrganization({ storage });   // (none given: THE organization's own store — #019's test switch)  // eslint-disable-line no-undef
    const org = o.org || {};
    let viewProblem = null;
    /* eslint-disable no-undef */
    const view = readSaved(EXPLORER_KEY, null, 'object', { storage: store, onDamaged: (p) => { viewProblem = p; } });
    let theme = 'auto';
    try { theme = store.getItem(THEME_KEY) || 'auto'; } catch (e) { /* refused: the default */ }
    return {
        books, booksProblem,
        organization: o.problem ? null : {
            folders: o.folders, bookLists: o.bookLists, savedSearches: org.savedSearches || [],
            tagRegistry: org.tagRegistry || {}, blankImageBooks: org.blankImageBooks || [],
        },
        organizationProblem: o.problem, organizationText: o.text,
        organizationSavedAt: (o.saved && o.saved.savedAt) || null,
        view, viewProblem, theme,
        status: readSaved(STATUS_KEY, {}, 'object', { storage: store }),
        key: readSaved(RELAY_KEY, null, 'object', { storage: store }),
        demo: libraryKind() === 'demo',
    };
    /* eslint-enable no-undef */
}

// What a backup saved now will be, as far as can be told AT ONCE (#206 step B) — for its name, which the file window needs
// before the slow read: the demo (libraryKind), and whether the organization or the view settings can't be read (the same
// readings readStoredLibrary makes; both synchronous, read-only). Whether the book store reads is known only once it is
// read — so a file whose books turn out unreadable is named as complete by a file window; its receipt and the Restore
// question still say it's incomplete (they read the file). Returns { demo, complete } for backupFileName.
function expectedMarkers({ storage } = {}) {
    const store = storage || window.localStorage;
    /* eslint-disable no-undef */
    let viewDamaged = false;
    readSaved(EXPLORER_KEY, null, 'object', { storage: store, onDamaged: () => { viewDamaged = true; } });
    const o = readSavedOrganization({ storage });
    return { demo: libraryKind() === 'demo', complete: !o.problem && !viewDamaged };
    /* eslint-enable no-undef */
}

// --- the emergency save (#018 — plan-018.md; Ron's design at the sprint-16 check-in, 2026-12-25) ------------------------
// THE save with no app: a real backup — the one writer's, from what storage holds, the key kept (it's this browser's own
// file) — through the one picker-first save. One piece for the two places people reach when the app won't open: the
// "Something went wrong" screen's [Save, reset and restore…] (readerwrangler.html: then erase, then reopen to restore it)
// and the reset page's [Save my data to a file first] (reset.js). Draws the button, the key line when the file will hold
// the Cloud Sync credentials (decided 2026-12-22, item 9 — only then, or it would be false) and the save's status line;
// `after({ name, via })` runs once the file is saved (never after a cancel or a failure: then nothing is erased). Needs
// uiHelpers.js, bookFields.js (and reportProblem.js for its Report button) — no React, no app code.
const EMERGENCY_WORDS = Object.freeze({
    saving: 'Saving your data…',
    saved: (name, books) => `Saved: ${name}${books === null ? '' : ` (${Number(books).toLocaleString('en-US')} books)`}.`,
    cancelled: 'Save cancelled — nothing was saved.',
    failed: "Your data couldn't be saved to a file. Don't reset — your library is still in this browser, and a reset would "
        + "erase it. Tell us, and we'll help:",
    report: 'Report a problem…',
    keyHeld: 'It holds your Cloud Sync credentials, so keep it to yourself.',
});
const hasLog = () => typeof rwLog !== 'undefined' && rwLog && typeof rwLog.log === 'function';   // eslint-disable-line no-undef
function addEmergencySave(container, { label, from, appVersion, after, buttonStyle }) {
    const el = (tag, css, text) => { const n = document.createElement(tag); if (css) n.style.cssText = css; if (text) n.textContent = text; return n; };
    const wrap = el('div', 'margin:0 0 16px;');
    wrap.id = 'rwEmergencySave';
    const button = el('button', buttonStyle || 'padding:12px 24px; background:#dc2626; color:white; border:none; border-radius:8px; font-size:1em; font-weight:600; cursor:pointer;', label);
    button.type = 'button';
    wrap.append(button);
    /* eslint-disable no-undef */
    let keyHere = false;
    try { keyHere = libraryKind() !== 'demo' && !!(readSaved(RELAY_KEY, null, 'object') || {}).channelId; } catch (e) { /* none */ }
    /* eslint-enable no-undef */
    if (keyHere) wrap.append(el('div', 'font-size:.85em;margin-top:8px;color:var(--text-muted,#64748b);', EMERGENCY_WORDS.keyHeld));
    const status = el('div', 'font-size:.9em;margin-top:8px;min-height:1.3em;color:var(--text-secondary,#475569);');
    status.setAttribute('role', 'status');
    wrap.append(status);
    const say = (text) => { status.textContent = text; };
    button.addEventListener('click', async () => {
        button.disabled = true;
        let file = null;
        const outcome = await saveFile({
            name: backupFileName(new Date(), expectedMarkers()),
            build: async () => {
                say(EMERGENCY_WORDS.saving);
                file = buildBackup(await readStoredLibrary(), { key: 'include', fetcherVersion: 'emergency', appVersion: appVersion || null });
                return file;
            },
        });
        button.disabled = false;
        if (outcome.state === 'saved') {
            const books = file && file.books && Array.isArray(file.books.items) ? file.books.items.length : null;
            say(EMERGENCY_WORDS.saved(outcome.name, books));
            if (hasLog()) rwLog.log('info', 'BACKUP', `The emergency save (${from}): ${outcome.name}`);   // eslint-disable-line no-undef
            if (after) after({ name: outcome.name, via: outcome.via });
        } else if (outcome.state === 'cancelled') {
            say(EMERGENCY_WORDS.cancelled);
        } else {
            const error = outcome.error;
            if (hasLog()) rwLog.log('error', 'BACKUP-10', `The emergency save failed (${from}): ${(error && error.message) || error}`);   // eslint-disable-line no-undef
            say(EMERGENCY_WORDS.failed + ' ');
            if (typeof RWReport !== 'undefined') {   // eslint-disable-line no-undef
                const report = el('button', 'margin-left:6px;padding:4px 10px;border:1px solid currentColor;border-radius:6px;background:transparent;color:inherit;cursor:pointer;font-size:inherit;', EMERGENCY_WORDS.report);
                report.type = 'button';
                const opts = { where: from, build: appVersion || undefined, headerLines: [`The emergency save failed (${from})`] };
                report.addEventListener('click', () => RWReport.showReportBox(opts, RWReport.copyDiagnostics(opts)));   // eslint-disable-line no-undef
                status.append(report);
            }
        }
    });
    container.append(wrap);
    return wrap;
}

const api = { SCHEMA_VERSION, VIEW_SETTINGS, BACKUP_FILE, SPREADSHEET, EMERGENCY_WORDS, buildBackup, backupFileName, expectedMarkers,
    saveFile, readStoredLibrary, readBooks, addEmergencySave,
    DB_NAME, BOOKS_STORE };
if (inNode) module.exports = api;
else window.RWBackup = api;
})();
