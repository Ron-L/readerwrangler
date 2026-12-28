// Unit tests for the one backup writer (backupWriter.js buildBackup, saveFile — 7.37.0) — run: node test/backupWriter.test.js
// tags: backup, restore, tier 1
// covers: backupWriter.js, backupCheck.js, bookFields.js
//
// TODO #043 "One backup writer…" (build step 2 — docs/design/BACKUP-MARKERS.md §2, §3; BACKUP-MARKERS-PLAN.md): ONE pure
// function builds every backup file from what storage holds (step 3 reads it; step 5 makes Save Backup and the Complete
// Copy use it — until then nothing calls it, so no file says "3.0" yet). Today's library must come out field for field
// as today's Save Backup writes it, except the decided changes: "3.0"; all 12 view settings; no hiddenInstances; the
// key's section last. A section that couldn't be read says so in its own place ({"missing": true, "why": …}).
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const { test: t, done } = require('./harness');
const { unpackBook, packBook } = require('../bookFields.js');
const { backupMarkers } = require('../backupCheck.js');
const frozenCheck = require('./fixtures/backupCheck-7.36.js');   // v7.36.0:backupCheck.js, as every version 7.26–7.36 reads
const { buildBackup, saveFile, backupFileName, writtenMarkers, VIEW_SETTINGS, SCHEMA_VERSION, SPREADSHEET } = require('../backupWriter.js');

const ROOT = path.join(__dirname, '..');
const FIXTURE = JSON.parse(fs.readFileSync(path.join(ROOT, 'test/fixtures/small-fixture.json'), 'utf8'));
const NOW = new Date('2026-12-22T18:00:00.000Z');
const KEY = { channelId: 'a-test-channel', passphrase: 'a-test-passphrase' };

// What storage holds for the fixture's library: the books as the app keeps them (unpacked, each with its collections and
// read status — readerwrangler.js loadLibrary), the organization, the 12 view settings, the statuses, the theme, the key.
const VIEW = {
    selectedFolderId: 'f-saga', explorerView: 'list', explorerSort: [{ field: 'title', dir: 'asc' }], explorerCoverCols: 150,
    leftPaneWidth: 280, folderSortSettings: { 'f-saga': [{ field: 'seriesPosition', dir: 'asc' }] }, folderListSort: 'manual',
    // the widths as the app saves them: every column of its list of defaults (readerwrangler.js, the view settings' save)
    visibleColumns: { title: true, author: true }, columnOrder: ['title', 'author'],
    columnWidths: { title: 240, author: 150, series: 150, seriesNum: 50, rating: 96, myRating: 100, dateAdded: 112, price: 80,
                    priceGoal: 80, delta: 80, amazon: 70 },
    explorerGroupOn: false, sectionsCollapsed: { searches: false, bookLists: true, folders: false },
};
const stored = (over) => {
    const cols = new Map(FIXTURE.collections.items.map(c => [c.asin, c]));
    const books = FIXTURE.books.items.map(item => {
        const b = unpackBook(item);
        const c = cols.get(item.asin) || { readStatus: 'UNKNOWN', collections: [] };
        return { ...b, readStatus: c.readStatus, collections: c.collections };
    });
    const o = FIXTURE.organization;
    return {
        books, booksProblem: null,
        organization: { folders: o.folders, bookLists: o.bookLists, savedSearches: o.savedSearches, tagRegistry: o.tagRegistry,
                        blankImageBooks: o.blankImageBooks, hiddenInstances: [] },
        organizationProblem: null, organizationText: null, organizationSavedAt: 1793534400000,
        view: VIEW, viewProblem: null, theme: 'dark',
        status: { libraryStatus: { loadStatus: 'fresh', loadDate: '2026-11-01T12:00:00.000Z' },
                  collectionsStatus: { loadStatus: 'fresh', loadDate: '2026-11-02T12:00:00.000Z' } },
        key: KEY, demo: false,
        ...over,
    };
};
const build = (over, choices) => buildBackup(stored(over), { appVersion: '7.37.0-test', now: NOW, ...choices });

// A frozen copy of what today's Save Backup writes (readerwrangler.js exportBackup at 7.36.0, its lines 6814-6897) —
// from the same state, so the writer can be held to it field for field.
const todaysSaveBackup = (s) => {
    const allBooks = s.books;
    const bookItems = allBooks.map(packBook);
    const collectionItems = allBooks.filter(book => book.collections || book.readStatus)
        .map(book => ({ asin: book.asin, readStatus: book.readStatus || 'UNKNOWN', collections: book.collections || [] }));
    const collectionsStatus = s.status.collectionsStatus;
    const hasRealCollections = collectionsStatus.loadStatus !== 'empty' && collectionsStatus.loadDate;
    const v = s.view;
    const o = s.organization;
    const exportData = {
        schemaVersion: '2.4', isBackup: true,
        books: { fetchDate: s.status.libraryStatus.loadDate || NOW.toISOString(), fetcherVersion: 'app-export',
                 totalBooks: bookItems.length, items: bookItems },
        organization: {
            blankImageBooks: Array.from(o.blankImageBooks),
            folders: o.folders.map(folder => ({ ...folder, bookIds: folder.bookIds || [] })),
            explorerSettings: { folderSortSettings: v.folderSortSettings, explorerView: v.explorerView,
                explorerCoverCols: v.explorerCoverCols, leftPaneWidth: v.leftPaneWidth, visibleColumns: v.visibleColumns,
                columnWidths: (() => {
                    const defaultWidths = { title: 200, author: 150, series: 150, seriesNum: 50, rating: 96,
                        myRating: 100, dateAdded: 112, price: 80, priceGoal: 80, delta: 80, amazon: 70 };
                    return Object.fromEntries(Object.keys(defaultWidths).map(key => [key, v.columnWidths[key] ?? defaultWidths[key]]));
                })() },
            exportDate: NOW.toISOString(), tagRegistry: o.tagRegistry, savedSearches: o.savedSearches,
            bookLists: o.bookLists.map(bl => ({ ...bl, bookIds: bl.bookIds || [] })),
            hiddenInstances: Array.from(o.hiddenInstances), theme: s.theme, appVersion: '7.37.0-test',
        },
    };
    if (s.key && s.key.channelId) exportData.relay = s.key;
    if (hasRealCollections) {
        exportData.collections = { fetchDate: collectionsStatus.loadDate, fetcherVersion: 'app-export',
            totalBooksScanned: collectionItems.length, booksWithCollections: collectionItems.filter(b => b.collections.length > 0).length,
            items: collectionItems };
    }
    return JSON.parse(JSON.stringify(exportData));   // as the file holds it
};
const asFile = (x) => JSON.parse(JSON.stringify(x));

console.log('backupWriter');

t('BWRITE-001', "today's library comes out field for field as today's Save Backup file — except the decided changes", () => {
    const today = todaysSaveBackup(stored());
    const now = asFile(build());
    // the decided changes, one by one
    assert.strictEqual(now.schemaVersion, '3.0');
    assert.strictEqual(SCHEMA_VERSION, '3.0');
    assert.deepStrictEqual(Object.keys(now.organization.explorerSettings), VIEW_SETTINGS, 'all 12 view settings, in order');
    assert.strictEqual(VIEW_SETTINGS.length, 12);
    assert.deepStrictEqual(now.organization.explorerSettings, VIEW);
    assert.ok(!('hiddenInstances' in now.organization), 'hiddenInstances is no longer written');
    assert.deepStrictEqual(Object.keys(now).slice(-1), ['relay'], "the key's section is last");
    // and everything else exactly as today
    const strip = (f) => {
        const c = JSON.parse(JSON.stringify(f));
        delete c.schemaVersion; delete c.organization.explorerSettings; delete c.organization.hiddenInstances;
        return c;
    };
    const a = strip(now), b = strip(today);
    assert.deepStrictEqual(Object.keys(a).sort(), Object.keys(b).sort());
    for (const k of Object.keys(b)) assert.deepStrictEqual(a[k], b[k], `the section "${k}" differs from today's`);
    // today's six view settings are among the twelve, with the same values
    for (const [k, v] of Object.entries(today.organization.explorerSettings)) assert.deepStrictEqual(now.organization.explorerSettings[k], v, k);
});

t('BWRITE-002', 'what the writer was asked for is what Restore reads back (backupMarkers) — complete, incomplete, shareable, demo', () => {
    let m = backupMarkers(asFile(build()));
    assert.deepStrictEqual([m.complete, m.keyLeftOut, m.demo], [true, false, false]);
    // the organization didn't read: each of its sections says so in its own place; the text that couldn't be used rides along
    const f = asFile(build({ organization: null, organizationProblem: 'not readable', organizationText: '{"organization": {"fold' }));
    m = backupMarkers(f);
    assert.strictEqual(m.complete, false);
    assert.deepStrictEqual(m.missing.map(x => [x.section, x.how, x.why]),
        ['folders', 'bookLists', 'savedSearches', 'tagRegistry', 'blankImageBooks'].map(s => [s, 'marked', "couldn't be read"]));
    assert.strictEqual(f.organization.unreadableText, '{"organization": {"fold');
    assert.strictEqual(f.organization.exportDate, NOW.toISOString(), 'the rest of the organization is still written');
    // the books didn't read: the list of books says so, and so do the collections (they come from the same records)
    m = backupMarkers(asFile(build({ books: null, booksProblem: 'the book store is busy' })));
    assert.deepStrictEqual(m.missing.map(x => x.section), ['books', 'collections']);
    // the view settings didn't read
    m = backupMarkers(asFile(build({ view: null, viewProblem: 'not readable' })));
    assert.deepStrictEqual(m.missing.map(x => x.section), ['explorerSettings']);
    // the key left out on purpose: its own marker, in its own place
    const s = asFile(build({}, { key: 'leaveOut' }));
    assert.deepStrictEqual(s.relay, { leftOut: true });
    assert.deepStrictEqual([backupMarkers(s).keyLeftOut, backupMarkers(s).complete], [true, true]);
    // no key set up in this browser: no key section at all (as today)
    assert.ok(!('relay' in asFile(build({ key: null }))));
});

t('BWRITE-003', 'the Complete Copy (for the cloud) is complete only: an incomplete build is refused; it carries savedAt and never a key', () => {
    const c = asFile(build({}, { forCloud: true }));
    assert.strictEqual(c.organization.savedAt, 1793534400000, "the organization's own saved time, not now");
    assert.deepStrictEqual(Object.keys(c.organization).slice(0, 1), ['savedAt']);
    assert.ok(!('relay' in c), 'no key in the cloud copy');
    assert.strictEqual(c.books.fetcherVersion, 'device-state');
    assert.strictEqual(c.collections.fetcherVersion, 'device-state');
    for (const over of [{ organization: null, organizationProblem: 'not readable' }, { books: null, booksProblem: 'x' },
                        { view: null, viewProblem: 'x' }]) {
        assert.throws(() => build(over, { forCloud: true }), (e) => e.writerRefused === true, JSON.stringify(over));
    }
    assert.throws(() => build({ demo: true }, { forCloud: true }), (e) => e.writerRefused === true, 'the demo is never sent');
});

t('BWRITE-004', 'a backup of the Demo Library starts with "demo": true and never holds a key (it took over withBackupMarkers\' rule)', () => {
    const d = asFile(build({ demo: true }));
    assert.deepStrictEqual(Object.keys(d).slice(0, 2), ['demo', 'schemaVersion']);
    assert.strictEqual(d.demo, true);
    assert.deepStrictEqual(d.relay, { leftOut: true }, "the key left out, even when one is set up and the caller asked for it");
    const m = backupMarkers(d);
    assert.deepStrictEqual([m.demo, m.keyLeftOut, m.complete], [true, true, true]);
    assert.strictEqual(asFile(build({}, { demo: true })).demo, true, 'the caller can say it too');
    assert.ok(!('demo' in asFile(build())));
});

t('BWRITE-005', "the key's section is the last of the file — whatever else is in it", () => {
    for (const over of [{}, { status: { libraryStatus: {}, collectionsStatus: { loadStatus: 'empty', loadDate: null } } },
                        { books: null, booksProblem: 'x' }, { organization: null, organizationProblem: 'x' }]) {
        const keys = Object.keys(asFile(build(over)));
        assert.strictEqual(keys[keys.length - 1], 'relay', JSON.stringify(Object.keys(over)));
        const text = JSON.stringify(build(over), null, 2);
        assert.ok(/"relay": \{[^{}]*\}\n\}$/.test(text), 'the file ends with the key');
    }
    // collections fetched → written before the key; none fetched → none written (as today)
    assert.deepStrictEqual(Object.keys(asFile(build())), ['schemaVersion', 'isBackup', 'books', 'organization', 'collections', 'relay']);
    assert.ok(!('collections' in asFile(build({ status: { libraryStatus: {}, collectionsStatus: { loadStatus: 'empty', loadDate: null } } }))));
});

t('BWRITE-006', 'every version from 7.26 to 7.36 refuses every file the writer makes — cleanly, at the version stamp', () => {
    const files = [build(), build({}, { key: 'leaveOut' }), build({ demo: true }), build({}, { forCloud: true }),
        build({ organization: null, organizationProblem: 'x', organizationText: 'x' }), build({ books: null, booksProblem: 'x' })];
    for (const file of files) {
        const problems = frozenCheck.backupProblems(asFile(file));
        assert.deepStrictEqual(problems.filter(p => p.words === 'its version stamp'), [{ words: 'its version stamp', issue: 'unreadable' }]);
    }
});

t('BWRITE-007', 'the writer is pure: what it was given is left exactly as it was', () => {
    const s = stored();
    const before = JSON.stringify(s);
    buildBackup(s, { now: NOW, key: 'leaveOut' });
    buildBackup(s, { now: NOW, forCloud: true });
    assert.strictEqual(JSON.stringify(s), before);
    // the folders and Book Lists written always carry a list of books (as today's deny-list spread)
    const f = asFile(build({ organization: { ...stored().organization, folders: [{ id: '__inbox__', name: 'Inbox' }],
                                              bookLists: [{ id: 'bl1', name: 'L' }] } }));
    assert.deepStrictEqual([f.organization.folders[0].bookIds, f.organization.bookLists[0].bookIds], [[], []]);
});

// saveFile — the one picker-first save (Save Backup, Save as Spreadsheet and the emergency save each had their own copy):
// the file window first (the click's permission is spent on it), then the slow work, and "saved" means written.
const savePage = ({ picker, download } = {}) => {
    const written = [];
    global.window = picker === undefined ? {} : { showSaveFilePicker: picker };
    global.document = { createElement: () => ({ click() { download && download(this); }, remove() {} }), body: { append() {} } };
    return written;
};
t('BWRITE-008', 'saveFile: the file window first, then the file is built and written — "saved" names the chosen file', async () => {
    const order = [];
    const chunks = [];
    savePage({ picker: async ({ suggestedName }) => { order.push('picker:' + suggestedName);
        return { name: 'chosen.json', createWritable: async () => ({ write: async (b) => chunks.push(await b.text()), close: async () => order.push('closed') }) }; } });
    const r = await saveFile({ name: 'readerwrangler-backup-x.json', build: async () => { order.push('built'); return { a: 1 }; } });
    assert.deepStrictEqual(r, { state: 'saved', name: 'chosen.json', size: 12, via: 'picker' }, 'saved names the file, and its size');
    assert.deepStrictEqual(order, ['picker:readerwrangler-backup-x.json', 'built', 'closed']);
    assert.deepStrictEqual(JSON.parse(chunks.join('')), { a: 1 });
});

t('BWRITE-009', 'saveFile: a closed file window is "cancelled" and nothing is built; a failure is "failed"; no file window → a download', async () => {
    let built = false;
    savePage({ picker: async () => { throw Object.assign(new Error('closed'), { name: 'AbortError' }); } });
    assert.deepStrictEqual(await saveFile({ name: 'x.json', build: () => { built = true; return {}; } }), { state: 'cancelled' });
    assert.strictEqual(built, false, 'nothing built when the window was closed');
    savePage({ picker: async () => ({ name: 'x.json', createWritable: async () => ({ write: async () => { throw new Error('disk full'); }, close: async () => {} }) }) });
    const failed = await saveFile({ name: 'x.json', build: () => ({}) });
    assert.strictEqual(failed.state, 'failed');
    assert.match(String(failed.error && failed.error.message), /disk full/);
    const downloads = [];
    savePage({ download: (a) => downloads.push(a.download) });
    assert.deepStrictEqual(await saveFile({ name: 'y.json', build: () => ({ b: 2 }) }), { state: 'saved', name: 'y.json', size: 12, via: 'download' });
    assert.deepStrictEqual(downloads, ['y.json']);
    // a file window the browser refuses (not allowed here) falls back to the download too
    downloads.length = 0;
    savePage({ picker: async () => { throw Object.assign(new Error('no'), { name: 'SecurityError' }); }, download: (a) => downloads.push(a.download) });
    assert.deepStrictEqual(await saveFile({ name: 'z.json', build: () => ({}) }), { state: 'saved', name: 'z.json', size: 2, via: 'download' });
    assert.deepStrictEqual(downloads, ['z.json']);
});

t('BWRITE-011', 'since build step 4 this Restore reads every file the writer makes — and gets back what was written', () => {
    const { backupProblems, backupOrganization } = require('../backupCheck.js');
    const f = asFile(build());
    assert.deepStrictEqual(backupProblems(f), []);
    const org = backupOrganization(f);
    const s = stored();
    for (const k of ['folders', 'bookLists', 'savedSearches', 'tagRegistry', 'blankImageBooks']) {
        assert.deepStrictEqual(org[k], asFile(k === 'folders' || k === 'bookLists'
            ? s.organization[k].map(x => ({ ...x, bookIds: x.bookIds || [] })) : s.organization[k]), k);
    }
    // an incomplete one is read too: its marked sections left out, so the browser keeps its own
    const g = backupOrganization(asFile(build({ organization: null, organizationProblem: 'x' })));
    assert.deepStrictEqual(['folders', 'bookLists', 'savedSearches', 'tagRegistry', 'blankImageBooks'].filter(k => k in g), []);
    assert.deepStrictEqual(backupProblems(asFile(build({ books: null, booksProblem: 'x' }))), []);
});

// #206 step A (plan-206.md; BACKUP-MARKERS.md §5, §10.9) - THE name of a backup file: what it is, said in its name — read
// from the file's own markers (backupMarkers), never asked for separately. Restore never trusts a name (it reads the file).
// (Ron, 2026-12-27) the name comes from the built file itself, read before the file window — writtenMarkers is the
// writer's own reading of what it wrote (the reset page has no backupCheck.js); it must say what Restore's reading says
t('BWRITE-014', "the writer's own reading of a built file (for its name) agrees with Restore's: demo, and complete or not", () => {
    for (const [over, choices] of [[{}, {}], [{ demo: true }, {}], [{ books: null, booksProblem: 'x' }, {}],
        [{ organization: null, organizationProblem: 'x' }, {}], [{ view: null, viewProblem: 'x' }, {}],
        [{ demo: true, books: null, booksProblem: 'x' }, {}], [{}, { key: 'leaveOut' }]]) {
        const f = asFile(build(over, choices));
        const m = backupMarkers(f);
        assert.deepStrictEqual(writtenMarkers(f), { demo: m.demo, complete: m.complete }, JSON.stringify(over));
    }
    assert.strictEqual(backupFileName(new Date(2026, 11, 27, 9, 5), writtenMarkers(asFile(build({ books: null, booksProblem: 'x' })))),
        'readerwrangler-backup-2026-12-27 09.05 (incomplete).json', 'a book store that can\'t be read names the file incomplete');
});

t('BWRITE-012', 'the file name says what the file is: … (incomplete).json, … (demo).json, both → … (demo, incomplete).json', () => {
    const at = new Date(2026, 11, 24, 14, 5);   // local time, as the name shows it
    const nameOf = (over, choices) => backupFileName(at, backupMarkers(asFile(build(over, choices))));
    assert.strictEqual(nameOf(), 'readerwrangler-backup-2026-12-24 14.05.json');
    assert.strictEqual(nameOf({ organization: null, organizationProblem: 'x' }), 'readerwrangler-backup-2026-12-24 14.05 (incomplete).json');
    assert.strictEqual(nameOf({ books: null, booksProblem: 'x' }), 'readerwrangler-backup-2026-12-24 14.05 (incomplete).json');
    assert.strictEqual(nameOf({ demo: true }), 'readerwrangler-backup-2026-12-24 14.05 (demo).json');
    assert.strictEqual(nameOf({ demo: true, view: null, viewProblem: 'x' }), 'readerwrangler-backup-2026-12-24 14.05 (demo, incomplete).json');
    assert.strictEqual(nameOf({}, { key: 'leaveOut' }), 'readerwrangler-backup-2026-12-24 14.05.json', 'a shareable file is still a backup');
    assert.strictEqual(backupFileName(new Date(2027, 0, 3, 9, 7), { demo: false, complete: true }), 'readerwrangler-backup-2027-01-03 09.07.json');
    assert.strictEqual(backupFileName(at), 'readerwrangler-backup-2026-12-24 14.05.json', 'no markers → a complete backup');
});

t('BWRITE-013', 'saveFile saves any kind of file: a spreadsheet type offers .csv in the file window and writes text/csv', async () => {
    let offered = null;
    const blobs = [];
    savePage({ picker: async (opts) => { offered = opts;
        return { name: 'lib.csv', createWritable: async () => ({ write: async (b) => blobs.push(b), close: async () => {} }) }; } });
    const r = await saveFile({ name: 'readerwrangler-library-2026-12-24.csv', build: () => '﻿ASIN,Title\r\n', type: SPREADSHEET });
    assert.deepStrictEqual(r, { state: 'saved', name: 'lib.csv', size: 15, via: 'picker' });
    assert.deepStrictEqual(offered.types, [{ description: 'Spreadsheet (CSV)', accept: { 'text/csv': ['.csv'] } }]);
    assert.strictEqual(blobs[0].type, 'text/csv;charset=utf-8');
    const bytes = Buffer.from(await blobs[0].arrayBuffer());
    assert.deepStrictEqual([...bytes.subarray(0, 3)], [0xef, 0xbb, 0xbf], 'its BOM kept (Excel needs it)');
    assert.strictEqual(bytes.subarray(3).toString('utf8'), 'ASIN,Title\r\n', 'text is written as it is');
    // the default is still a backup
    savePage({ picker: async (opts) => { offered = opts;
        return { name: 'b.json', createWritable: async () => ({ write: async (b) => blobs.push(b), close: async () => {} }) }; } });
    await saveFile({ name: 'b.json', build: () => ({ a: 1 }) });
    assert.deepStrictEqual(offered.types, [{ description: 'ReaderWrangler backup', accept: { 'application/json': ['.json'] } }]);
    assert.strictEqual(blobs[blobs.length - 1].type, 'application/json');
});

t('BWRITE-010', "the writer reads ReaderWrangler's database by storage.js's own names", () => {
    const { DB_NAME, BOOKS_STORE } = require('../backupWriter.js');
    const storageJs = fs.readFileSync(path.join(ROOT, 'storage.js'), 'utf8');
    assert.strictEqual(DB_NAME, /const DB_NAME = "([^"]+)"/.exec(storageJs)[1]);
    assert.strictEqual(BOOKS_STORE, /const BOOKS_STORE = "([^"]+)"/.exec(storageJs)[1]);
});

done();
