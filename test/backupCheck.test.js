// Unit tests for Restore's backup check (backupCheck.js, 7.26.0) — run: node test/backupCheck.test.js
// tags: restore, backup, tier 1
// covers: backupCheck.js
// Ron's rules (2026-11-08): Restore replaces everything but the Cloud Sync credentials; a part that's missing or empty
// restores as empty; a backup is refused only when that would leave the library unusable, or when a part is there but
// isn't the right kind — and the message names EVERY problem at once, never one at a time.
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const { backupProblems, backupOrganization, backupRefusalText, backupMarkers, withBackupMarkers, countFolders,
    BACKUP_READS_UP_TO } = require('../backupCheck.js');

const { test: t, done } = require('./harness');
const ROOT = path.join(__dirname, '..');
const readJson = (rel) => JSON.parse(fs.readFileSync(path.join(ROOT, rel), 'utf8'));
const words = (problems) => problems.map(p => `${p.issue}: ${p.words}`);
const book = (asin, extra) => ({ asin, title: 'A Book', ...extra });

console.log('backupCheck');

t('BCHK-001', "a backup today's Save Backup writes has no problems (the test fixture)", () => {
    assert.deepStrictEqual(backupProblems(readJson('test/fixtures/small-fixture.json')), []);
});

t('BCHK-002', 'every problem is found at once, in one list — not just the first', () => {
    assert.deepStrictEqual(words(backupProblems({ isBackup: true })),
        ['missing: its version stamp', 'missing: its list of books']);
});

t('BCHK-003', "a part that's there but not the right kind is named as unreadable, beside the missing ones", () => {
    const file = { isBackup: true, books: { items: {} },
                   organization: { folders: 'x', bookLists: 3, savedSearches: [], tagRegistry: {} } };
    assert.deepStrictEqual(words(backupProblems(file)),
        ['missing: its version stamp', 'unreadable: its list of books', 'unreadable: its folders', 'unreadable: its Book Lists']);
});

t('BCHK-004', 'the tag list is needed only when a book carries a tag (else its tags would vanish from the filter)', () => {
    const base = { isBackup: true, schemaVersion: '2.4', organization: {} };
    assert.deepStrictEqual(backupProblems({ ...base, books: { items: [book('A1'), book('A2', { tags: [] })] } }), []);
    assert.deepStrictEqual(words(backupProblems({ ...base, books: { items: [book('A1', { tags: ['sci-fi'] })] } })),
        ['missing: its tag list']);
    // a tag list that's there is checked for its kind whether or not a book has a tag
    assert.deepStrictEqual(words(backupProblems({ ...base, books: { items: [] }, organization: { tagRegistry: [] } })),
        ['unreadable: its tag list']);
});

t('BCHK-005', 'the version stamp must be a 2.x one', () => {
    const file = (v) => ({ isBackup: true, schemaVersion: v, books: { items: [] } });
    assert.deepStrictEqual(backupProblems(file('2.4')), []);
    assert.deepStrictEqual(words(backupProblems(file('1.0'))), ['unreadable: its version stamp']);
    assert.deepStrictEqual(words(backupProblems(file(2))), ['unreadable: its version stamp']);
});

t('BCHK-006', 'optional parts may be missing, but if present must be the right kind (collections, view settings, credentials)', () => {
    const base = { isBackup: true, schemaVersion: '2.4', books: { items: [] } };
    assert.deepStrictEqual(backupProblems(base), []);
    assert.deepStrictEqual(words(backupProblems({ ...base, collections: { fetchDate: 'x' } })), ['unreadable: its collections']);
    assert.deepStrictEqual(words(backupProblems({ ...base, organization: { explorerSettings: 'wide' } })),
        ['unreadable: its view settings']);
    assert.deepStrictEqual(words(backupProblems({ ...base, relay: 'abc' })), ['unreadable: its Cloud Sync credentials']);
    assert.deepStrictEqual(words(backupProblems({ ...base, organization: 'x' })), ['unreadable: its organization']);
});

t('BCHK-007', 'a missing part restores as EMPTY, never as "keep what is here" (Restore replaces; only the credentials merge)', () => {
    const org = backupOrganization({ isBackup: true, schemaVersion: '2.4', books: { items: [] } });
    assert.deepStrictEqual(org.folders, []);
    assert.deepStrictEqual(org.bookLists, []);
    assert.deepStrictEqual(org.savedSearches, []);
    assert.deepStrictEqual(org.tagRegistry, {});
    assert.deepStrictEqual(org.blankImageBooks, []);
});

t('BCHK-008', 'parts that are there are kept exactly as they are — including ones the check does not know', () => {
    const organization = { folders: [{ id: 'f1', name: 'F', bookIds: ['A1'], parentId: null }], bookLists: [],
                           theme: 'dark', exportDate: '2026-11-08', somethingNew: { x: 1 } };
    const org = backupOrganization({ isBackup: true, schemaVersion: '2.4', books: { items: [] }, organization });
    assert.deepStrictEqual(org.folders, organization.folders);
    assert.strictEqual(org.theme, 'dark');
    assert.deepStrictEqual(org.somethingNew, { x: 1 });
    assert.deepStrictEqual(org.savedSearches, []);           // (the missing one, empty)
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

t('BCHK-010', 'the public demo library (saved before Book Lists and Searches existed) restores — those become none', () => {
    const demo = readJson('readerwrangler-demo-library.json');
    assert.deepStrictEqual(backupProblems(demo), []);
    assert.deepStrictEqual(backupOrganization(demo).bookLists, []);
    assert.deepStrictEqual(backupOrganization(demo).savedSearches, []);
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

// Q-063 (Ron, 2026-12-10): Save Backup writes the markers in ONE place too, beside the reading — a backup saved while the
// demo is loaded is a demo file, like the published one: "demo": true at its top, and never a Cloud Sync Key.
t('BCHK-013', 'the markers written: a backup of the demo starts with "demo": true and leaves the key out; any other is as built', () => {
    const built = { schemaVersion: '2.4', isBackup: true, books: { items: [] }, relay: { channelId: 'a-test-channel' } };
    const demo = withBackupMarkers(built, { demo: true });
    assert.deepStrictEqual(Object.keys(demo), ['demo', 'schemaVersion', 'isBackup', 'books']);
    assert.strictEqual(demo.demo, true);
    assert.strictEqual(backupMarkers(demo).demo, true);                   // Restore reads it back as the demo
    assert.ok(built.relay, 'the object built is left as it was');
    const own = withBackupMarkers(built, { demo: false });
    assert.deepStrictEqual(own, built);                                     // your own library: the key kept, no mark
    assert.strictEqual(backupMarkers(own).demo, false);
});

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
    assert.deepStrictEqual(m.missing, [{ section: 'folders', words: 'your folders', why: "couldn't be read", how: 'marked' }]);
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
    assert.deepStrictEqual(backupMarkers(k).missing, [{ section: 'savedSearches', words: 'your Searches', why: "couldn't be read", how: 'marked' }]);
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

done();
