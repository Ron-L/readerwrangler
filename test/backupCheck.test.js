// Unit tests for Restore's backup check (backupCheck.js, 7.26.0; best effort since 7.37.0) — run: node test/backupCheck.test.js
// tags: restore, backup, tier 1
// covers: backupCheck.js, bookFields.js
// Ron's rules (2026-11-08): Restore replaces everything but the Cloud Sync credentials, and the message names EVERY
// problem at once, never one at a time. 7.37.0 (TODO #043, build step 4; Ron, 2026-12-10, "best effort" and §10.13): only
// the version stamp refuses a file; a section that isn't there — absent, marked missing or damaged — is left out, and the
// browser keeps its own. Reversed here, as Ron decided: BCHK-002/003/006 (a damaged or missing section is no refusal),
// BCHK-004 (the tag list no longer needed), BCHK-005 (3.x read too), BCHK-007/008 (missing = kept, not EMPTY), BCHK-010.
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const { backupProblems, backupOrganization, backupRefusalText, backupMarkers, countFolders, savedIncompleteText,
    BACKUP_READS_UP_TO, backupVersionReadable, restorePreview, restoreReceiptLines, RESTORE_WORDS, backupItemProblems,
    backupNothingUsableText } = require('../backupCheck.js');
const { unpackBook } = require('../bookFields.js');

const { test: t, done } = require('./harness');
const ROOT = path.join(__dirname, '..');
const readJson = (rel) => JSON.parse(fs.readFileSync(path.join(ROOT, rel), 'utf8'));
const words = (problems) => problems.map(p => `${p.issue}: ${p.words}`);
const book = (asin, extra) => ({ asin, title: 'A Book', ...extra });

console.log('backupCheck');

t('BCHK-001', "a backup today's Save Backup writes has no problems (the test fixture)", () => {
    assert.deepStrictEqual(backupProblems(readJson('test/fixtures/small-fixture.json')), []);
});

t('BCHK-002', 'only the version stamp refuses a file — a file without books is no refusal here (Restore decides with the browser)', () => {
    assert.deepStrictEqual(words(backupProblems({ isBackup: true })), ['missing: its version stamp']);
    assert.deepStrictEqual(backupProblems({ isBackup: true, schemaVersion: '2.4' }), []);
});

t('BCHK-003', "a section that's there but not the right kind is no refusal — it is left out, and the browser keeps its own", () => {
    const file = { isBackup: true, schemaVersion: '2.4', books: { items: {} },
                   organization: { folders: 'x', bookLists: 3, savedSearches: [], tagRegistry: {} } };
    assert.deepStrictEqual(backupProblems(file), []);
    const org = backupOrganization(file);
    assert.ok(!('folders' in org) && !('bookLists' in org), 'the damaged sections are left out');
    assert.deepStrictEqual(org.savedSearches, []);
    assert.deepStrictEqual(backupMarkers(file).missing.map(x => x.section), ['books', 'folders', 'bookLists']);
});

t('BCHK-004', 'the tag list is no longer needed when a book carries a tag: the tags stay on the books; the tag list here is kept', () => {
    const base = { isBackup: true, schemaVersion: '2.4', organization: {} };
    assert.deepStrictEqual(backupProblems({ ...base, books: { items: [book('A1', { tags: ['sci-fi'] })] } }), []);
    assert.ok(!('tagRegistry' in backupOrganization({ ...base, books: { items: [book('A1', { tags: ['sci-fi'] })] } })));
    // a tag list of the wrong kind is damaged — kept from the browser, named in the question
    const damaged = { ...base, books: { items: [] }, organization: { tagRegistry: [] } };
    assert.deepStrictEqual(backupProblems(damaged), []);
    assert.deepStrictEqual(backupMarkers(damaged).missing.map(x => [x.section, x.how]), [['tagRegistry', 'damaged']]);
});

t('BCHK-005', 'the version stamp: 2.x and 3.x are read; older or not a version is refused', () => {
    const file = (v) => ({ isBackup: true, schemaVersion: v, books: { items: [] } });
    assert.strictEqual(BACKUP_READS_UP_TO, 3);
    for (const v of ['2.0', '2.4', '3.0', '3.7']) {
        assert.deepStrictEqual(backupProblems(file(v)), [], v);
        assert.strictEqual(backupVersionReadable(v), true, v);
    }
    assert.deepStrictEqual(words(backupProblems(file('1.0'))), ['unreadable: its version stamp']);
    assert.deepStrictEqual(words(backupProblems(file(2))), ['unreadable: its version stamp']);
    assert.strictEqual(backupVersionReadable('4.0'), false);
    assert.strictEqual(backupVersionReadable('1.9'), false);
});

t('BCHK-006', 'optional sections of the wrong kind no longer refuse the file — each is named as damaged instead', () => {
    const base = { isBackup: true, schemaVersion: '2.4', books: { items: [] } };
    for (const [over, section] of [[{ collections: { fetchDate: 'x' } }, 'collections'],
                                   [{ organization: { explorerSettings: 'wide' } }, 'explorerSettings'],
                                   [{ relay: 'abc' }, 'relay']]) {
        assert.deepStrictEqual(backupProblems({ ...base, ...over }), [], section);
        assert.deepStrictEqual(backupMarkers({ ...base, ...over }).missing.map(x => x.section), [section]);
    }
    assert.deepStrictEqual(backupProblems({ ...base, organization: 'x' }), []);
    assert.deepStrictEqual(backupOrganization({ ...base, organization: 'x' }), {});
});

t('BCHK-007', 'a section the backup does not have is left out — so this browser keeps its own (never filled EMPTY)', () => {
    const org = backupOrganization({ isBackup: true, schemaVersion: '2.4', books: { items: [] } });
    assert.deepStrictEqual(org, {});
    // marked missing: left out too
    const marked = backupOrganization({ isBackup: true, schemaVersion: '3.0', books: { items: [] },
        organization: { folders: { missing: true, why: "couldn't be read" }, bookLists: [], exportDate: 'x' } });
    assert.deepStrictEqual(marked, { bookLists: [], exportDate: 'x' });
});

t('BCHK-008', 'sections that are there are kept exactly as they are — including ones the check does not know', () => {
    const organization = { folders: [{ id: 'f1', name: 'F', bookIds: ['A1'], parentId: null }], bookLists: [],
                           theme: 'dark', exportDate: '2026-11-08', somethingNew: { x: 1 } };
    const org = backupOrganization({ isBackup: true, schemaVersion: '2.4', books: { items: [] }, organization });
    assert.deepStrictEqual(org.folders, organization.folders);
    assert.strictEqual(org.theme, 'dark');
    assert.deepStrictEqual(org.somethingNew, { x: 1 });
    assert.ok(!('savedSearches' in org), 'the one it does not have is left out (kept here)');
    assert.notStrictEqual(org, organization);                 // a new object; the file is never changed
    assert.strictEqual(organization.savedSearches, undefined);
});

t('BCHK-009', 'the message names every problem in plain words, and says nothing was changed', () => {
    const text = backupRefusalText([
        { words: 'its list of books', issue: 'missing' },
        { words: 'its folders', issue: 'unreadable' },
        { words: 'its Book Lists', issue: 'unreadable' },
    ]);
    assert.strictEqual(text, "This backup can't be restored: it's missing its list of books, and its folders and its Book Lists " +
        "aren't readable. Nothing was changed.\n\nChoose a backup made with File → Save Backup.");
    assert.ok(backupRefusalText([{ words: 'a', issue: 'missing' }, { words: 'b', issue: 'missing' }, { words: 'c', issue: 'missing' }])
        .includes("it's missing a, b and c."));
    assert.ok(backupRefusalText([{ words: 'its folders', issue: 'unreadable' }]).includes("its folders isn't readable."));
});

// 7.37.0 (Ron, 2026-12-22, decided item 4): the published Demo Library was saved before Book Lists and Searches existed;
// under best effort they'd be KEPT beside the demo's books. So the file now carries empty ones — keeping its old version
// stamp, so every version still opens it — and the demo replaces them, as before.
t('BCHK-010', 'the published Demo Library carries empty Book Lists and Searches, at its old stamp — restoring it replaces yours with none', () => {
    const demo = readJson('readerwrangler-demo-library.json');
    assert.strictEqual(demo.schemaVersion, '2.3');
    assert.deepStrictEqual(backupProblems(demo), []);
    assert.deepStrictEqual(backupOrganization(demo).bookLists, []);
    assert.deepStrictEqual(backupOrganization(demo).savedSearches, []);
    assert.deepStrictEqual([backupMarkers(demo).sections.bookLists, backupMarkers(demo).sections.savedSearches], ['present', 'present']);
});

// 7.36.0 (TODO #140 "The demo knows it's the demo", decided Ron + Claude 2026-12-09): a file says what it is by markers
// at its top — today only "demo": true. Restore reads them in ONE place (backupMarkers), which "One backup writer…"
// (#043, items 6–13: partial, shareable) extends. Older versions ignore the marker: the file is a normal backup there.
t('BCHK-011', 'the markers: a file with "demo": true at its top is the demo; any other file is not', () => {
    assert.strictEqual(backupMarkers({ isBackup: true, demo: true }).demo, true);
    assert.strictEqual(backupMarkers({ isBackup: true }).demo, false);
    // only the exact marker counts — a word or a 1 is not it (a hand-edited file stays a normal backup)
    assert.strictEqual(backupMarkers({ isBackup: true, demo: 'yes' }).demo, false);
    assert.strictEqual(backupMarkers({ isBackup: true, demo: 1 }).demo, false);
    assert.strictEqual(backupMarkers(null).demo, false);
});

t('BCHK-012', 'the published Demo Library carries the marker — and it is no problem for the backup check', () => {
    const demo = readJson('readerwrangler-demo-library.json');
    assert.strictEqual(backupMarkers(demo).demo, true);
    assert.deepStrictEqual(backupProblems(demo), []);
    // the test fixture (a backup today's Save Backup writes) is not the demo
    assert.strictEqual(backupMarkers(readJson('test/fixtures/small-fixture.json')).demo, false);
});

// (BCHK-013 — Save Backup's markers written in one place, withBackupMarkers — went with that function in #206 step B: Save
// Backup is built by the one writer, which has the rule — BWRITE-004.)

// 7.37.0 (TODO #043 "One backup writer…", build step 1 — docs/design/BACKUP-MARKERS.md §3, §4; BACKUP-MARKERS-PLAN.md):
// a section that isn't there says so IN ITS OWN PLACE — {"missing": true, "why": …}; the key left out on purpose is
// "relay": {"leftOut": true}. What a file is gets worked out by reading it (backupMarkers), never stored. "Incomplete"
// comes only from the file: a section marked missing, or one that's there but damaged — a section an older backup never
// had is "not in this backup" and the file is still complete (Ron, 2026-12-22, decided item 3).
const fixture = () => readJson('test/fixtures/small-fixture.json');
const MISSING = { missing: true, why: "couldn't be read" };
t('BCHK-014', 'each marker is read in its own place: books, an organization section, collections, the key left out', () => {
    const f = fixture();
    f.organization.folders = MISSING;
    let m = backupMarkers(f);
    assert.strictEqual(m.complete, false);
    assert.deepStrictEqual(m.missing, [{ section: 'folders', words: 'your folders', noun: 'folders', why: "couldn't be read", how: 'marked' }]);
    assert.strictEqual(m.sections.folders, 'marked');
    assert.strictEqual(m.sections.bookLists, 'present');
    const g = fixture();
    g.books = { ...MISSING };
    g.collections = { ...MISSING };
    m = backupMarkers(g);
    assert.deepStrictEqual(m.missing.map(x => [x.section, x.how]), [['books', 'marked'], ['collections', 'marked']]);
    assert.strictEqual(m.counts.books, null, 'no count for a list of books that is not there');
    const h = fixture();
    h.relay = { leftOut: true };
    m = backupMarkers(h);
    assert.strictEqual(m.keyLeftOut, true);
    assert.strictEqual(m.complete, true, 'a key left out on purpose is not a missing section');
    assert.strictEqual(m.sections.relay, 'present');
    // the marker's own reason is kept; a marker without one still reads as missing
    const k = fixture();
    k.organization.savedSearches = { missing: true };
    assert.deepStrictEqual(backupMarkers(k).missing,
        [{ section: 'savedSearches', words: 'your Searches', noun: 'Searches', why: "couldn't be read", how: 'marked' }]);
});

t('BCHK-015', 'the kinds are properties, not one choice: demo + shareable + incomplete all at once', () => {
    const f = fixture();
    f.demo = true;
    f.relay = { leftOut: true };
    f.organization.tagRegistry = MISSING;
    const m = backupMarkers(f);
    assert.deepStrictEqual([m.demo, m.keyLeftOut, m.complete], [true, true, false]);
    // and the plain file: not the demo, its key in it, complete
    const own = fixture();
    own.relay = { channelId: 'a-test-channel', passphrase: 'a-test-passphrase' };
    const n = backupMarkers(own);
    assert.deepStrictEqual([n.demo, n.keyLeftOut, n.complete, n.missing], [false, false, true, []]);
});

t('BCHK-016', '"relay": {} (what the published Demo Library has) reads as "no key" — never as a damaged section', () => {
    const f = fixture();
    f.relay = {};
    const m = backupMarkers(f);
    assert.strictEqual(m.keyLeftOut, true);
    assert.strictEqual(m.sections.relay, 'present');
    assert.strictEqual(m.complete, true);
    const demo = backupMarkers(readJson('readerwrangler-demo-library.json'));
    assert.deepStrictEqual([demo.demo, demo.keyLeftOut, demo.complete], [true, true, true]);
    // no relay at all (hand-edited, or saved without Cloud Sync set up) means the same: the key isn't in it
    const g = fixture();
    delete g.relay;
    assert.deepStrictEqual([backupMarkers(g).keyLeftOut, backupMarkers(g).sections.relay], [true, 'absent']);
});

t('BCHK-017', 'a section that is there but the wrong kind is missing as "damaged"; an organization that is not an object damages all of its sections', () => {
    const f = fixture();
    f.organization.savedSearches = 'not a list';
    f.collections = { items: 'x' };
    let m = backupMarkers(f);
    assert.deepStrictEqual(m.missing.map(x => [x.section, x.how, x.why]),
        [['savedSearches', 'damaged', 'damaged'], ['collections', 'damaged', 'damaged']]);
    assert.strictEqual(m.complete, false);
    const g = fixture();
    g.organization = 'broken';
    m = backupMarkers(g);
    assert.deepStrictEqual(m.missing.map(x => x.section),
        ['folders', 'bookLists', 'savedSearches', 'tagRegistry', 'blankImageBooks', 'explorerSettings']);
    assert.ok(m.missing.every(x => x.how === 'damaged'));
    const h = fixture();
    h.relay = 'abc';
    assert.deepStrictEqual(backupMarkers(h).missing.map(x => [x.section, x.how]), [['relay', 'damaged']]);
});

t('BCHK-018', 'the counts: books, folders (the Inbox is not counted), Book Lists, Searches — null where the section is not usable', () => {
    const f = fixture();
    assert.deepStrictEqual(backupMarkers(f).counts, { books: 23, folders: 7, bookLists: 2, searches: 2 });
    f.organization.bookLists = MISSING;
    delete f.organization.savedSearches;
    assert.deepStrictEqual(backupMarkers(f).counts, { books: 23, folders: 7, bookLists: null, searches: null });
    assert.strictEqual(countFolders([{ id: '__inbox__' }, { id: 'f1' }, null]), 1);
});

t('BCHK-019', 'a newer version (a first number this one does not read) gets its own words: reload, then restore again', () => {
    const file = (v) => ({ isBackup: true, schemaVersion: v, books: { items: [] } });
    const newer = 'This backup was made by a newer version of ReaderWrangler. Reload this page to get it, then restore the backup again.';
    for (const v of [`${BACKUP_READS_UP_TO + 1}.0`, '4.0', '12.1']) {
        const problems = backupProblems(file(v));
        assert.deepStrictEqual(words(problems), ['newer: its version stamp'], v);
        assert.strictEqual(backupRefusalText(problems), newer, v);
    }
    // the newer-version words stand alone: a newer file's other sections may be read differently there
    assert.strictEqual(backupRefusalText(backupProblems({ isBackup: true, schemaVersion: '9.0' })), newer);
    assert.deepStrictEqual(backupProblems(file(`${BACKUP_READS_UP_TO}.4`)), []);
});

t('BCHK-020', 'no version stamp, or one that is not a version, keeps today\'s refusal', () => {
    const file = (v) => ({ isBackup: true, schemaVersion: v, books: { items: [] } });
    assert.deepStrictEqual(words(backupProblems({ isBackup: true, books: { items: [] } })), ['missing: its version stamp']);
    for (const v of ['1.0', 2, 'abc', '', '.3', '3']) {
        assert.deepStrictEqual(words(backupProblems(file(v))), ['unreadable: its version stamp'], String(v));
    }
});

t('BCHK-021', 'a section an older backup never had is "not in this backup" — the file is still complete (decided item 3)', () => {
    const f = fixture();
    delete f.organization.bookLists;
    delete f.organization.savedSearches;
    delete f.collections;
    const m = backupMarkers(f);
    assert.strictEqual(m.complete, true);
    assert.deepStrictEqual(m.missing, []);
    assert.deepStrictEqual([m.sections.bookLists, m.sections.savedSearches, m.sections.collections], ['absent', 'absent', 'absent']);
    // the published Demo Library (saved before Book Lists and Searches existed) is complete too
    assert.strictEqual(backupMarkers(readJson('readerwrangler-demo-library.json')).complete, true);
});

// 7.37.0 (#043 build step 4; #021 items 1, 2, 5): the Restore question is Ron's table (2026-12-22, decided item 6) — one
// row per part, Now · After restoring · Removed · Added · What happens — and the lines around it, worked out once
// (restorePreview) from the file and this browser's library.
const W = RESTORE_WORDS;
const here = (edit) => {
    const f = fixture();
    const cols = new Map(f.collections.items.map(c => [c.asin, c]));
    const h = { books: f.books.items.map(i => ({ ...unpackBook(i), ...(cols.get(i.asin) || {}) })),
                folders: f.organization.folders, bookLists: f.organization.bookLists, savedSearches: f.organization.savedSearches,
                tagRegistry: f.organization.tagRegistry, keyHere: false };
    if (edit) edit(h);
    return JSON.parse(JSON.stringify(h));
};
const preview = (file, h) => restorePreview(file, h, unpackBook);
const table = (p) => p.rows.map(r => [r.id, r.now, r.after, r.removed, r.added, r.says]);
const rowOf = (p, id) => p.rows.find(r => r.id === id);

t('BCHK-022', 'a complete backup of the same library: every row "Replaced by the backup\'s", nothing removed or added', () => {
    const p = preview(fixture(), here());
    const R = W.happens.replaced;
    assert.deepStrictEqual(table(p), [
        ['books', 23, 23, 0, 0, R], ['folders', 7, 7, 0, 0, R], ['bookLists', 2, 2, 0, 0, R],
        ['listEntries', 3, 3, 0, 0, R], ['searches', 2, 2, 0, 0, R], ['tags', 3, 3, 0, 0, R]]);
    assert.deepStrictEqual(p.lines, [{ text: "It's a complete backup." }]);
    assert.deepStrictEqual(p.undone, ['folder moves', 'Book List contents', 'tags', 'notes']);
    assert.strictEqual(W.undone(p.undone),
        "Changes made since the backup to what's replaced — folder moves, Book List contents, tags, notes — are undone.");
    assert.strictEqual(p.keyLine, "It doesn't include Cloud Sync credentials. You can set up Cloud Sync afterwards.");
    assert.strictEqual(preview(fixture(), here(h => { h.keyHere = true; })).keyLine,
        "It doesn't include Cloud Sync credentials — ReaderWrangler keeps using the ones in this browser.");
    assert.deepStrictEqual([p.kept, p.removedBooks, restoreReceiptLines(p)], [[], [], []]);
    assert.deepStrictEqual(W.columns, ['Now', 'After restoring', 'Removed', 'Added', 'What happens']);
});

t('BCHK-023', 'into an empty browser: every part "Added from the backup", and nothing is undone', () => {
    const p = preview(fixture(), { books: [], folders: [{ id: '__inbox__', name: 'Inbox', bookIds: [] }], bookLists: [], savedSearches: [], tagRegistry: {} });
    const A = W.happens.added;
    assert.deepStrictEqual(table(p), [
        ['books', 0, 23, 0, 23, A], ['folders', 0, 7, 0, 7, A], ['bookLists', 0, 2, 0, 2, A],
        ['listEntries', 0, 3, 0, 3, A], ['searches', 0, 2, 0, 2, A], ['tags', 0, 3, 0, 3, A]]);
    assert.deepStrictEqual(p.undone, []);
    // neither has any: a dash
    const none = preview({ ...fixture(), organization: { ...fixture().organization, savedSearches: [] } }, { books: [] });
    assert.strictEqual(rowOf(none, 'searches').says, '—');
});

t('BCHK-024', 'what changed since the backup is counted: details, folder places, and what restoring removes — by name', () => {
    const p = preview(fixture(), here(h => {
        h.books[0].tags = [...h.books[0].tags, 'new-tag'];            // a detail of your own changed
        h.books[1].userNote = 'a note written since';
        const inbox = h.folders.find(f => f.id === '__inbox__');
        const moved = inbox.bookIds[0];
        inbox.bookIds = inbox.bookIds.slice(1);
        h.folders.find(f => f.id === 'f-fantasy').bookIds.push(moved); // a book moved to another folder
        h.folders.push({ id: 'f-new', name: 'Made Since', bookIds: [], parentId: null });
        h.bookLists.push({ id: 'bl-new', name: 'List Since', bookIds: [] });
        h.savedSearches.push({ id: 'ss-new', name: 'Search Since', filters: {}, position: 9 });
        h.tagRegistry['new-tag'] = { label: 'New Tag', count: 1, order: 3 };
    }));
    assert.strictEqual(rowOf(p, 'changedBooks').says, "The backup's details replace yours for these 2 books");
    assert.strictEqual(rowOf(p, 'changedBooks').label, "Books you've changed since this backup (tags, notes, rating)");
    assert.strictEqual(rowOf(p, 'movedBooks').says, '1 book returns to the folder it was in then');
    assert.deepStrictEqual([rowOf(p, 'folders').now, rowOf(p, 'folders').after, rowOf(p, 'folders').removed], [8, 7, 1]);
    assert.deepStrictEqual(p.removedNames, { folders: ['Made Since'], bookLists: ['List Since'], searches: ['Search Since'] });
    assert.deepStrictEqual([rowOf(p, 'tags').removed, rowOf(p, 'searches').removed, rowOf(p, 'bookLists').removed], [1, 1, 1]);
    assert.deepStrictEqual(p.rows.map(r => r.id),
        ['books', 'changedBooks', 'movedBooks', 'folders', 'bookLists', 'listEntries', 'searches', 'tags']);
    assert.strictEqual(W.changedBooks(1), "The backup's details replace yours for this book");
    assert.strictEqual(W.movedBooks(3), '3 books return to the folder they were in then');
});

t('BCHK-025', 'books here that the backup lacks are "Removed" (Show them lists them); the backup\'s new ones "Added"', () => {
    const p = preview(fixture(), here(h => {
        h.books.push({ ...h.books[0], id: 'TSTHERE01', asin: 'TSTHERE01', title: 'Bought Since', author: 'A. Writer' });
        h.books = h.books.filter(b => b.id !== 'TST0000023');
    }));
    assert.deepStrictEqual(table(p)[0], ['books', 23, 23, 1, 1, W.happens.replaced]);
    assert.deepStrictEqual(p.removedBooks, [{ id: 'TSTHERE01', title: 'Bought Since', author: 'A. Writer' }]);
    assert.strictEqual(W.removedBooks(1), "1 book you have now isn't in this backup.");
    assert.strictEqual(W.removedBooks(12), "12 books you have now aren't in this backup.");
});

t('BCHK-026', 'an incomplete backup (sections marked missing): those rows are unchanged, the line says why, the receipt says what was kept', () => {
    const f = fixture();
    for (const k of ['folders', 'bookLists', 'savedSearches']) f.organization[k] = MISSING;
    const p = preview(f, here());
    const M = W.happens.marked;
    assert.strictEqual(M, "Unchanged — couldn't be read when this backup was saved");
    assert.deepStrictEqual(table(p).slice(1), [
        ['folders', 7, 7, 0, 0, M], ['bookLists', 2, 2, 0, 0, M], ['listEntries', 3, 3, 0, 0, M], ['searches', 2, 2, 0, 0, M],
        ['tags', 3, 3, 0, 0, W.happens.replaced]]);
    assert.deepStrictEqual(p.lines, [{ strong: "It's an incomplete backup.", text: "When it was saved, your folders, Book Lists and "
        + "Searches couldn't be read, so they aren't in it. Restoring keeps the ones you have now — that can leave books and "
        + "folders that don't match. If the library looks wrong afterwards, restore a complete backup, or reset the app." }]);
    assert.deepStrictEqual(p.undone, ['tags', 'notes'], 'only what is replaced is undone');
    assert.deepStrictEqual(restoreReceiptLines(p),
        ["Restored, except your folders, Book Lists and Searches — the backup's couldn't be read, so you have the ones from before."]);
    // one thing alone: "it isn't"
    const g = fixture();
    g.organization.tagRegistry = MISSING;
    assert.match(preview(g, here()).lines[0].text, /your tag list couldn't be read, so it isn't in it/);
});

t('BCHK-027', 'a damaged section: "this part of the file is damaged" — kept, everything else brought', () => {
    const f = fixture();
    f.organization.savedSearches = 'not a list';
    const p = preview(f, here());
    assert.strictEqual(rowOf(p, 'searches').says, 'Unchanged — this part of the file is damaged');
    assert.deepStrictEqual(p.lines, [{ strong: "Part of this backup can't be read:",
        text: 'its Searches. Restoring keeps the ones you have now, and brings everything else.' }]);
    assert.deepStrictEqual(restoreReceiptLines(p),
        ['Restored, except your Searches — that part of the file is damaged, so you have the ones from before.']);
});

t('BCHK-028', 'a backup with no books (none, marked, damaged, or an empty list): the books here are kept and put in its folders', () => {
    for (const edit of [(f) => { delete f.books; }, (f) => { f.books = MISSING; }, (f) => { f.books = { items: [] }; },
                        (f) => { f.books = { items: 'x' }; }]) {
        const f = fixture();
        edit(f);
        const p = preview(f, here());
        assert.strictEqual(p.noBooks, true);
        assert.deepStrictEqual(table(p)[0].slice(0, 5), ['books', 23, 23, 0, 0]);
        assert.ok(rowOf(p, 'books').says.startsWith('Unchanged — '), rowOf(p, 'books').says);
        assert.deepStrictEqual(p.lines.find(l => l.strong === 'This backup has no books.'), { strong: 'This backup has no books.',
            text: "Restoring keeps the 23 books you have now and puts them in the backup's folders where they match; the others go to the Inbox." });
        assert.ok(!p.undone.includes('tags'), 'the books are not replaced, so their details are not undone');
        assert.strictEqual(restoreReceiptLines(p)[0],
            "Your 23 books are kept — the backup has none. They're in the backup's folders where they match; the others are in the Inbox.");
    }
    assert.strictEqual(W.noBooksRefusal, 'This backup has your folders but no books. Import your books first, then restore it again.');
});

t('BCHK-029', 'Book List entries for books not in the library after restoring are kept, waiting — the row says how many (decided item 7)', () => {
    const f = fixture();
    f.organization.bookLists[0].bookIds.push('TST9999999');
    let p = preview(f, here());
    assert.strictEqual(rowOf(p, 'listEntries').waiting, "1 entry points to a book not yet in your library, so it isn't shown yet");
    assert.deepStrictEqual([rowOf(p, 'listEntries').after, rowOf(p, 'listEntries').added], [4, 1]);
    // a Book List kept (the backup has none) over books the backup replaces: its entries for books it doesn't bring wait too
    const g = fixture();
    delete g.organization.bookLists;
    g.books.items = g.books.items.filter(b => !['TST0000003', 'TST0000020'].includes(b.asin));
    p = preview(g, here());
    assert.strictEqual(rowOf(p, 'listEntries').says, 'Unchanged — not in this backup');
    assert.strictEqual(rowOf(p, 'listEntries').waiting, "2 entries point to books not yet in your library, so they aren't shown yet");
});

t('BCHK-030', 'an older backup without Book Lists or Searches: "not in this backup" — kept, the file still complete', () => {
    const f = fixture();
    delete f.organization.bookLists;
    delete f.organization.savedSearches;
    const p = preview(f, here());
    assert.strictEqual(rowOf(p, 'bookLists').says, 'Unchanged — not in this backup');
    assert.strictEqual(rowOf(p, 'searches').says, 'Unchanged — not in this backup');
    assert.deepStrictEqual(p.lines, [{ text: "It's a complete backup." }]);
    assert.deepStrictEqual(restoreReceiptLines(p),
        ["Restored, except your Book Lists and Searches — they aren't in this backup, so you have the ones from before."]);
    // nothing here to keep → nothing said
    assert.deepStrictEqual(restoreReceiptLines(preview(f, { books: [] })), []);
});

t('BCHK-031', 'the Demo Library: "This is the Demo Library." — and no line about the key (it never carries one)', () => {
    const p = preview(readJson('readerwrangler-demo-library.json'), here());
    assert.deepStrictEqual(p.lines, [{ text: 'This is the Demo Library.' }]);
    assert.strictEqual(p.keyLine, null);
    assert.strictEqual(rowOf(p, 'bookLists').says, W.happens.replaced, 'its empty Book Lists replace yours');
    assert.deepStrictEqual(p.removedNames.bookLists, ['Read Next', 'An Empty Book List']);
});

// #206 step B (plan-206.md; Ron, 2026-12-24 — decided item 1): Save Backup's receipt for an incomplete backup names EXACTLY
// what's missing, from the same list of parts as Restore's question — so the two always say the same.
t('BCHK-032', "the incomplete-backup receipt names exactly the parts the file marks missing — Restore's own nouns", () => {
    const f = (over) => ({ schemaVersion: '3.0', isBackup: true, books: { items: [] }, organization: { folders: [], bookLists: [],
        savedSearches: [], tagRegistry: {}, blankImageBooks: [] }, ...over });
    const M = { missing: true, why: "couldn't be read" };
    assert.strictEqual(savedIncompleteText(f({ organization: { folders: M, bookLists: M, savedSearches: M, tagRegistry: M,
        blankImageBooks: M } })), "Saved an incomplete backup — your folders, Book Lists, Searches, tag list and list of blank covers couldn't be read, so they aren't in it.");
    assert.strictEqual(savedIncompleteText(f({ books: M, collections: M })),
        "Saved an incomplete backup — your books and collections couldn't be read, so they aren't in it.");
    assert.strictEqual(savedIncompleteText(f({ organization: { folders: [], bookLists: [], savedSearches: [], tagRegistry: M, blankImageBooks: [] } })),
        "Saved an incomplete backup — your tag list couldn't be read, so it isn't in it.");
    assert.strictEqual(savedIncompleteText(f()), null, 'a complete file has no such receipt');
});

// TODO #042 "Restore checks every book, folder and list inside a backup — skip a bad one and say so" (Ron, 2026-12-29,
// "Restore, made whole" decided item 1): a broken item is skipped and named; what can be mended without guessing is
// mended; a missing optional detail takes its normal empty value; nothing usable left → refused. Each row of the plan's
// measured table (plan-restore-whole.md §2) is a test here, failing first: a null book refused the whole file, a book
// with no ID was let through (and broke the save part-way), a Book List whose list isn't a list refused the file, a Search
// with no position made every position NaN.
const items = (file) => backupItemProblems(file);
const skippedOf = (r) => r.skipped.map(s => [s.part, s.reason, s.name]);

t('BCHK-033', 'a book that is null is skipped — today it refused the whole file ("Cannot read properties of null")', () => {
    const f = fixture();
    f.books.items.splice(3, 0, null);
    assert.throws(() => preview(f, here()), /null/, 'the measured failure: the raw file still breaks the question');
    const r = items(f);
    assert.deepStrictEqual(skippedOf(r), [['books', 'unreadable', null]]);
    assert.strictEqual(r.file.books.items.length, 23);
    const p = restorePreview(r.file, here(), unpackBook, { skipped: r.skipped });
    assert.strictEqual(rowOf(p, 'books').after, 23);
    assert.ok(p.lines.some(l => l.text === "Skipped 1 book that couldn't be read."), JSON.stringify(p.lines));
});

t('BCHK-034', 'a book with no ID is skipped and named by its title — today it went through and broke the save part-way', () => {
    const f = fixture();
    delete f.books.items[4].asin;
    const title = f.books.items[4].title;
    assert.strictEqual(unpackBook(f.books.items[4]).id, undefined, 'the measured failure: the book reaches the save with no ID');
    const r = items(f);
    assert.deepStrictEqual(skippedOf(r), [['books', 'noId', title]]);
    assert.ok(r.file.books.items.every(b => b.asin), 'every book left has an ID');
    assert.strictEqual(r.file.books.items.length, 22);
    assert.deepStrictEqual(RESTORE_WORDS.skipped(r.skipped), [`Skipped 1 book that had no ID: “${title}”.`]);
    // an empty ID, or one that isn't text, is no ID either
    const g = fixture();
    g.books.items[0].asin = '';
    g.books.items[1].asin = 12;
    assert.deepStrictEqual(items(g).skipped.map(s => s.reason), ['noId', 'noId']);
});

t('BCHK-035', 'two books with the same ID: the first is kept, the second skipped and named', () => {
    const f = fixture();
    f.books.items.push({ ...f.books.items[0], title: 'A Second Copy' });
    const r = items(f);
    assert.deepStrictEqual(skippedOf(r), [['books', 'duplicate', 'A Second Copy']]);
    assert.strictEqual(r.file.books.items.filter(b => b.asin === 'TST0000001').length, 1);
    assert.strictEqual(r.file.books.items.find(b => b.asin === 'TST0000001').title, 'The Test Saga, Book One');
    assert.deepStrictEqual(RESTORE_WORDS.skipped(r.skipped), ['Skipped 1 book that had the same ID as another book: “A Second Copy”.']);
});

t('BCHK-036', "a Book List whose list of books isn't a list is skipped — today it refused the whole file", () => {
    const f = fixture();
    f.organization.bookLists[0].bookIds = 'TST0000003';
    assert.throws(() => preview(f, here()), /map is not a function/, 'the measured failure');
    const r = items(f);
    assert.deepStrictEqual(skippedOf(r), [['bookLists', 'unreadable', 'Read Next']]);
    assert.deepStrictEqual(r.file.organization.bookLists.map(l => l.name), ['An Empty Book List']);
    assert.deepStrictEqual(RESTORE_WORDS.skipped(r.skipped), ["Skipped 1 Book List that couldn't be read: “Read Next”."]);
    // a Book List with no list of books at all: an empty one (the normal empty value), not skipped
    const g = fixture();
    delete g.organization.bookLists[1].bookIds;
    const rg = items(g);
    assert.deepStrictEqual(rg.skipped, []);
    assert.deepStrictEqual(rg.file.organization.bookLists[1].bookIds, []);
});

t('BCHK-037', 'a Search with no position is mended — it goes to the end of the list (today every position became NaN)', () => {
    const f = fixture();
    delete f.organization.savedSearches[0].position;
    const r = items(f);
    assert.deepStrictEqual(r.skipped, [], 'mended, not skipped');
    assert.deepStrictEqual(r.file.organization.savedSearches.map(s => [s.id, s.position]), [['ss-saga', 2], ['ss-read', 1]]);
    assert.deepStrictEqual(r.mended.map(m => [m.part, m.what, m.name]), [['savedSearches', 'position', 'The Saga']]);
    // none has a position: they keep their order from 0
    const g = fixture();
    for (const s of g.organization.savedSearches) s.position = 'x';
    assert.deepStrictEqual(items(g).file.organization.savedSearches.map(s => s.position), [0, 1]);
    // a Search whose search isn't readable is skipped; one with no filters at all searches everything ({})
    const h = fixture();
    h.organization.savedSearches[1].filters = 'tags:read';
    delete h.organization.savedSearches[0].filters;
    const rh = items(h);
    assert.deepStrictEqual(skippedOf(rh), [['savedSearches', 'unreadable', 'Tagged Read']]);
    assert.deepStrictEqual(rh.file.organization.savedSearches[0].filters, {});
});

t('BCHK-038', 'folders: one with no ID, or null, is skipped (its books go to the Inbox at the load); a folder whose parent is gone goes to the top', () => {
    const f = fixture();
    const saga = f.organization.folders.find(x => x.id === 'f-saga');
    const fantasy = f.organization.folders.find(x => x.id === 'f-fantasy');
    delete fantasy.id;                       // the parent of The Test Saga
    f.organization.folders.push(null);
    delete saga.bookIds[0];                  // (an array hole is still a list)
    const r = items(f);
    assert.deepStrictEqual(skippedOf(r), [['folders', 'noId', 'Fantasy'], ['folders', 'unreadable', null]]);
    const out = r.file.organization.folders;
    assert.ok(!out.some(x => x && x.name === 'Fantasy'));
    assert.strictEqual(out.find(x => x.id === 'f-saga').parentId, null, 'its parent was skipped: it goes to the top level');
    assert.deepStrictEqual(r.mended.map(m => [m.part, m.what, m.name]), [['folders', 'parent', 'The Test Saga']]);
    // no list of books → an empty one; no parent → the top level; no name → "(unnamed)" — the restore question's word
    const g = fixture();
    const one = g.organization.folders.find(x => x.id === 'f-saga');
    delete one.bookIds;
    delete one.parentId;
    delete one.name;
    const rg = items(g).file.organization.folders.find(x => x.id === 'f-saga');
    assert.deepStrictEqual([rg.bookIds, rg.parentId, rg.name], [[], null, '(unnamed)']);
    // a folder whose list of books isn't a list is skipped (its books go to the Inbox at the load)
    const h = fixture();
    h.organization.folders.find(x => x.id === 'f-saga').bookIds = { a: 1 };
    assert.deepStrictEqual(skippedOf(items(h)), [['folders', 'unreadable', 'The Test Saga']]);
});

t('BCHK-039', 'a tag-list entry with no name (or not readable) is skipped and named by its tag; the books keep the tag', () => {
    const f = fixture();
    delete f.organization.tagRegistry.favorites.label;
    f.organization.tagRegistry['to-read'] = 'To Read';
    const r = items(f);
    assert.deepStrictEqual(skippedOf(r), [['tagRegistry', 'noName', 'favorites'], ['tagRegistry', 'unreadable', 'to-read']]);
    assert.deepStrictEqual(Object.keys(r.file.organization.tagRegistry), ['read']);
    assert.deepStrictEqual(RESTORE_WORDS.skipped(r.skipped),
        ['Skipped 1 tag that had no name: “favorites”.', "Skipped 1 tag that couldn't be read: “to-read”."]);
    assert.ok(r.file.books.items.some(b => (b.tags || []).includes('favorites')), "the books' own tags are untouched");
});

t('BCHK-040', 'many skipped: the count and the first three by name, and the whole list is in Help → Diagnostics', () => {
    const f = fixture();
    for (const b of f.books.items.slice(0, 5)) delete b.asin;
    f.books.items[5] = null;
    const r = items(f);
    const names = f.books.items.slice(0, 3).map(b => `“${b.title}”`).join(', ');
    assert.deepStrictEqual(RESTORE_WORDS.skipped(r.skipped), [`Skipped 5 books that had no ID: ${names} and 2 more.`,
        "Skipped 1 book that couldn't be read.", 'Help → Diagnostics lists every one.']);
    assert.strictEqual(r.file.books.items.length, 17);
    // the restore question and the receipt both say it
    const p = restorePreview(r.file, here(), unpackBook, { skipped: r.skipped });
    assert.deepStrictEqual(restoreReceiptLines(p).slice(0, 3), RESTORE_WORDS.skipped(r.skipped));
    assert.deepStrictEqual(p.lines.slice(-3).map(l => l.text), RESTORE_WORDS.skipped(r.skipped));
});

t('BCHK-041', 'nothing usable left: refused, as today — the refusal names what was skipped', () => {
    const f = { isBackup: true, schemaVersion: '3.0', books: { items: [null, { title: 'No ID' }] }, organization: { folders: [null] } };
    const r = items(f);
    assert.strictEqual(r.usable, false);
    assert.strictEqual(backupNothingUsableText(r.skipped), "This backup can't be restored: nothing in it could be used. "
        + "Skipped 1 book that couldn't be read. Skipped 1 book that had no ID: “No ID”. Skipped 1 folder that couldn't be read. "
        + 'Nothing was changed.\n\nChoose a backup made with File → Save Backup.');
    // one good book is enough
    assert.strictEqual(items({ ...f, books: { items: [{ asin: 'B1', title: 'Good' }] } }).usable, true);
    // a file with nothing wrong is never refused here (an empty one goes on to Restore's own rules)
    assert.strictEqual(items({ isBackup: true, schemaVersion: '3.0', books: { items: [] } }).usable, true);
});

t('BCHK-042', 'a backup with nothing wrong comes back the same, nothing skipped or mended; the file given is never changed', () => {
    const f = fixture();
    const before = JSON.stringify(f);
    const r = items(f);
    assert.deepStrictEqual([r.skipped, r.mended, r.usable], [[], [], true]);
    assert.strictEqual(JSON.stringify(r.file), before);
    const g = fixture();
    g.books.items[0] = null;
    g.organization.savedSearches[0].position = null;
    const g0 = JSON.stringify(g);
    items(g);
    assert.strictEqual(JSON.stringify(g), g0, 'the file given is untouched');
    // a section that is missing, marked or damaged is left for the parts check (backupMarkers) — not looked inside
    const h = fixture();
    h.organization.folders = MISSING;
    h.organization.bookLists = 'x';
    delete h.organization.savedSearches;
    const rh = items(h);
    assert.deepStrictEqual(rh.skipped, []);
    assert.deepStrictEqual(rh.file.organization.folders, MISSING);
    // the demo file and the published Demo Library pass as they are
    assert.deepStrictEqual(items(readJson('readerwrangler-demo-library.json')).skipped, []);
});

// TODO #044 "Restore from Cloud Sync" (Ron, 2026-12-29, decided item 3): the question and the receipt for a restore from
// the cloud library, in the cloud's words — "your cloud library" where a file's say "the backup", dated at the top, and
// never the line about Cloud Sync credentials (the key in this browser is the one that opened it).
const cloud = (file, h) => restorePreview(file, h, unpackBook, { source: 'cloud' });

t('BCHK-043', "a restore from the cloud: every row says \"your cloud library\", never \"the backup\"; no line about the key", () => {
    const p = cloud(fixture(), here(h => { h.keyHere = true; }));
    const C = RESTORE_WORDS.cloud;
    assert.deepStrictEqual(table(p).map(r => r[5]), Array(6).fill("Replaced by your cloud library's"));
    assert.strictEqual(p.keyLine, null, 'no credentials line for the cloud');
    assert.deepStrictEqual(p.lines, [], 'no "complete backup" line: the date line says what it is');
    assert.strictEqual(C.undone(p.undone),
        "Changes made since then to what's replaced — folder moves, Book List contents, tags, notes — are undone.");
    const e = cloud(fixture(), { books: [] });
    assert.deepStrictEqual(table(e).map(r => r[5]), Array(6).fill('Added from your cloud library'));
    // the file's own words are unchanged
    assert.strictEqual(preview(fixture(), here()).rows[0].says, "Replaced by the backup's");
});

t('BCHK-044', 'the cloud\'s counted rows and removals: "your cloud library\'s details", "aren\'t in your cloud library"', () => {
    const p = cloud(fixture(), here(h => {
        h.books[0].userNote = 'written since';
        h.books.push({ ...h.books[0], id: 'TSTHERE01', asin: 'TSTHERE01', title: 'Bought Since' });
        h.folders.push({ id: 'f-new', name: 'Made Since', bookIds: [], parentId: null });
    }));
    const C = RESTORE_WORDS.cloud;
    assert.strictEqual(rowOf(p, 'changedBooks').label, "Books you've changed since then (tags, notes, rating)");
    assert.strictEqual(rowOf(p, 'changedBooks').says, "Your cloud library's details replace yours for this book");
    assert.strictEqual(C.removedLead, "Restoring removes these — they aren't in your cloud library:");
    assert.strictEqual(C.removedBooks(1), "1 book you have now isn't in your cloud library.");
    assert.strictEqual(C.removedBooks(3), "3 books you have now aren't in your cloud library.");
    assert.strictEqual(p.words.removedLead, C.removedLead, 'the preview hands the dialog its words');
    assert.strictEqual(preview(fixture(), here()).words.removedLead, RESTORE_WORDS.removedLead);
});

t('BCHK-045', 'the date at the top: "Your cloud library, as of today 4:12 PM" (yesterday; a date; a year when not this one)', () => {
    const now = new Date(2026, 11, 29, 18, 0);
    const C = RESTORE_WORDS.cloud;
    assert.strictEqual(C.asOf(new Date(2026, 11, 29, 16, 12), now), 'Your cloud library, as of today 4:12 PM');
    assert.strictEqual(C.asOf(new Date(2026, 11, 28, 9, 5), now), 'Your cloud library, as of yesterday 9:05 AM');
    assert.strictEqual(C.asOf(new Date(2026, 11, 27, 21, 30), now), 'Your cloud library, as of Dec 27, 9:30 PM');
    assert.strictEqual(C.asOf(new Date(2025, 5, 2, 8, 0), now), 'Your cloud library, as of Jun 2, 2025, 8:00 AM');
    assert.strictEqual(C.asOf(null, now), 'Your cloud library');
    assert.strictEqual(C.title, 'Restore your cloud library?');
});

t('BCHK-046', 'the receipt from the cloud: "N books restored from your cloud library." — and nothing about sending it back', () => {
    const C = RESTORE_WORDS.cloud;
    assert.strictEqual(C.receipt(3295), '3,295 books restored from your cloud library.');
    assert.strictEqual(C.receipt(1), '1 book restored from your cloud library.');
    // a part the cloud copy didn't bring (an older copy's), kept: the cloud's words
    const f = fixture();
    delete f.organization.savedSearches;
    assert.deepStrictEqual(restoreReceiptLines(cloud(f, here())),
        ["Restored, except your Searches — they aren't in your cloud library, so you have the ones from before."]);
});

// TODO #044 decided item 6, with Ron's trigger (2026-12-29, decided item 4): an empty library, a key and a copy in the
// cloud → nothing is sent until the person chooses, in a box with the copy's date and counts.
t('BCHK-047', 'the hold\'s box: "Your cloud library has your library from Dec 27 — 3,295 books, 41 folders. Bring it back?"', () => {
    const H = RESTORE_WORDS.cloud.hold;
    const now = new Date(2026, 11, 29, 18, 0);
    assert.strictEqual(H.line(new Date(2026, 11, 27, 21, 30), 3295, 41, now),
        'Your cloud library has your library from Dec 27 — 3,295 books, 41 folders. Bring it back?');
    assert.strictEqual(H.line(new Date(2026, 11, 29, 9, 0), 1, 1, now),
        'Your cloud library has your library from today — 1 book, 1 folder. Bring it back?');
    assert.strictEqual(H.line(new Date(2026, 11, 28, 9, 0), 23, 0, now),
        'Your cloud library has your library from yesterday — 23 books. Bring it back?');
    assert.strictEqual(H.line(new Date(2025, 5, 2), 23, 7, now),
        'Your cloud library has your library from Jun 2, 2025 — 23 books, 7 folders. Bring it back?');
    // (Ron, 2026-12-30: "Restore from Relay" until the Cloud Sync rename changes every place at once — on its list)
    assert.deepStrictEqual([H.restore, H.file, H.fresh], ['Restore from Relay', 'Restore backup file…', 'Start fresh']);
    assert.strictEqual(H.notSent, "Until you choose, changes stay in this browser and aren't sent to your cloud library.");
});

done();
