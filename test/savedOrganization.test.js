// Unit tests for THE reading of the saved organization (uiHelpers.js readSavedOrganization, 7.37.0) — run:
// node test/savedOrganization.test.js
// tags: storage, boot, backup, tier 1
// covers: uiHelpers.js
//
// TODO #043 "One backup writer…", build step 3 (BACKUP-MARKERS-PLAN.md): the start and the backup writer read the saved
// organization through ONE function, so a backup holds what the start would show — the old-format fallbacks included
// (folders and Book Lists saved before the one organization item). It READS ONLY: nothing is written, nothing set aside
// (#019's set-aside copy is its own function, build step 6). ORGREAD-001, 002, 004 and 005 are #019's held tests
// (fix/unreadable-organization), adapted to "nothing written"; 003 and 006 (the set-aside copy) come back with #019.
// The browser's storage is a stand-in here.
const assert = require('assert');
const { test: t, done } = require('./harness');

const saved = {};
const writes = [];
let refuseWrites = false;   // the browser refusing to save (storage full)
global.localStorage = {
    getItem: (k) => (k in saved ? saved[k] : null),
    setItem: (k, v) => { if (refuseWrites) throw new Error('QuotaExceededError (stand-in)'); writes.push(k); saved[k] = String(v); },
    removeItem: (k) => { writes.push('-' + k); delete saved[k]; },
};
const logged = [];
global.rwLog = { log: (...a) => logged.push(a) };
const { readSavedOrganization, setAsideUnusableOrganization, STORAGE_KEY, ORG_SET_ASIDE_KEY, FOLDERS_KEY, BOOKLISTS_KEY } = require('../uiHelpers.js');

const GOOD = JSON.stringify({ organization: { folders: [{ id: '__inbox__', name: 'Inbox', bookIds: ['b1'] }], tagRegistry: {},
    bookLists: [{ id: 'bl1', name: 'Read Next' }] }, lastSyncTime: 5, savedAt: 6 });
const reset = () => { for (const k of Object.keys(saved)) delete saved[k]; writes.length = 0; logged.length = 0; refuseWrites = false; };

console.log('readSavedOrganization');

t('ORGREAD-001', 'a usable organization comes back as it was — nothing written, nothing logged', () => {
    reset();
    saved[STORAGE_KEY] = GOOD;
    const r = readSavedOrganization();
    assert.strictEqual(r.problem, null);
    assert.strictEqual(r.damaged, null);
    assert.deepStrictEqual(r.saved, JSON.parse(GOOD));
    assert.deepStrictEqual(r.org, JSON.parse(GOOD).organization);
    assert.deepStrictEqual(r.folders, JSON.parse(GOOD).organization.folders);
    assert.deepStrictEqual(r.bookLists, [{ id: 'bl1', name: 'Read Next', bookIds: [] }], 'each Book List carries its list of books');
    assert.deepStrictEqual(writes, [], 'nothing written');
    assert.deepStrictEqual(logged, [], 'nothing logged — the caller says what it means');
});

t('ORGREAD-002', 'none saved (a new browser, or after Reset App) is not a problem — empty lists, nothing written', () => {
    reset();
    const r = readSavedOrganization();
    assert.deepStrictEqual([r.problem, r.saved, r.org, r.folders, r.bookLists], [null, null, null, [], []]);
    assert.deepStrictEqual(writes, []);
});

t('ORGREAD-004', "readable, but another shape (the version 4 page's columns, no folder list) is a problem — the rest still handed back, nothing written", () => {
    reset();
    const v4 = JSON.stringify({ organization: { columns: [{ id: 'c1', name: 'Sci-Fi', bookIds: ['b1'] }], tagRegistry: { t1: {} } },
        lastSyncTime: 1, savedAt: 1 });
    saved[STORAGE_KEY] = v4;
    const r = readSavedOrganization();
    assert.match(r.problem, /no folder list/);
    assert.strictEqual(r.damaged, null, 'it reads: not the damage the start reports as STORE-01');
    assert.deepStrictEqual(r.org, JSON.parse(v4).organization, 'what it does hold is still handed back');
    assert.strictEqual(r.text, v4, 'the text, for a backup to carry');
    assert.deepStrictEqual(writes, [], 'nothing written, nothing set aside');
});

t('ORGREAD-005', 'readable, but not an organization at all (a list; an object with none in it; an empty folder list) is a problem — nothing written', () => {
    for (const text of ['[1, 2, 3]', '{"lastSyncTime": 3}', '{"organization": "folders"}', '{"organization": {"folders": []}}']) {
        reset();
        saved[STORAGE_KEY] = text;
        const r = readSavedOrganization();
        assert.ok(r.problem, `no problem found in ${text}`);
        assert.strictEqual(r.text, text);
        assert.deepStrictEqual(writes, [], `written while reading ${text}`);
    }
});

// (Ron, 2026-12-27: "there is no need for that check") - the old-format items (saved before the one organization item, the
// "pre-blob installs") are no longer read: one user, long since moved over. An organization without folders is a problem,
// whatever old items are left; Reset App's lists still clear any leftovers.
t('ORGREAD-007', 'the old-format items are never read: an organization without folders is a problem, whatever old items are left', () => {
    reset();
    saved[FOLDERS_KEY] = JSON.stringify([{ id: 'f1', name: 'Old', bookIds: ['b1'] }]);
    saved[BOOKLISTS_KEY] = JSON.stringify([{ id: 'bl9', name: 'Old list', bookIds: ['b1'] }]);
    let r = readSavedOrganization();
    assert.deepStrictEqual([r.folders, r.bookLists, r.problem], [[], [], null], 'nothing saved is no problem — and no old items');
    assert.ok(!('foldersFromOldFormat' in r), 'no old-format answer any more');
    saved[STORAGE_KEY] = JSON.stringify({ organization: { tagRegistry: {} } });
    r = readSavedOrganization();
    assert.deepStrictEqual([r.problem, r.folders.length], ['no folder list in it', 0], 'old folders no longer stand in');
    saved[STORAGE_KEY] = GOOD;
    r = readSavedOrganization();
    assert.deepStrictEqual([r.folders.map(f => f.id), r.bookLists.map(l => l.id)], [['__inbox__'], ['bl1']]);
    assert.deepStrictEqual(writes, []);
});

t('ORGREAD-008', "text that can't be read (cut short) is damage: said as such, its text handed back, nothing written", () => {
    reset();
    const damaged = GOOD.slice(0, Math.floor(GOOD.length * 0.9));
    saved[STORAGE_KEY] = damaged;
    const r = readSavedOrganization();
    assert.match(r.damaged, /not readable/);
    assert.match(r.problem, /not readable/);
    assert.strictEqual(r.org, null);
    assert.strictEqual(r.text, damaged);
    assert.deepStrictEqual(writes, []);
    // a second store can be read the same way (the writer's tests, another page)
    const other = { getItem: (k) => (k === STORAGE_KEY ? GOOD : null) };
    assert.strictEqual(readSavedOrganization({ storage: other }).problem, null);
});

// #019 (sprint 16, plan-019.md step 1; decided Ron + Claude, 2026-11-22, item 1) - the set-aside copy, its OWN function: the
// reading above stays read-only (the backup writer reads through it). Before anything is saved, a saved organization that
// can't be used is copied, byte for byte, to a second item. (The held build's ORGREAD-003 and -006, under new IDs.)
t('ORGREAD-009', "an organization that can't be used — cut short, or another shape — is copied byte for byte to the second item; the original untouched", () => {
    for (const text of [GOOD.slice(0, Math.floor(GOOD.length * 0.9)),
                        JSON.stringify({ organization: { columns: [{ id: 'c1', name: 'Sci-Fi', bookIds: ['b1'] }] }, savedAt: 1 })]) {
        reset();
        saved[STORAGE_KEY] = text;
        const r = setAsideUnusableOrganization();
        assert.ok(r.problem, `no problem found in ${text}`);
        assert.strictEqual(r.keptAside, true);
        assert.strictEqual(saved[ORG_SET_ASIDE_KEY], text, 'the second item holds the original text exactly');
        assert.strictEqual(saved[STORAGE_KEY], text, 'the original is not touched');
        assert.deepStrictEqual(writes, [ORG_SET_ASIDE_KEY], 'the only write is the copy');
    }
    // a usable one, or none at all: nothing written
    reset();
    saved[STORAGE_KEY] = GOOD;
    assert.deepStrictEqual(setAsideUnusableOrganization(), { problem: null, keptAside: false });
    reset();
    assert.deepStrictEqual(setAsideUnusableOrganization(), { problem: null, keptAside: false });
    assert.deepStrictEqual(writes, []);
});

// 2026-12-27 (the September loss): the test switch's stand-in dropped the copy silently, and this said keptAside: true — so
// the start thought a copy was safe. "Kept" now means it reads back.
t('ORGREAD-011', 'a copy that a store drops silently is not "kept": keptAside is true only when the copy reads back', () => {
    reset();
    const text = '{"organization": {"fold';
    const dropping = { getItem: (k) => (k === STORAGE_KEY ? text : null), setItem: () => {}, removeItem: () => {} };
    const r = setAsideUnusableOrganization({ storage: dropping });
    assert.ok(r.problem);
    assert.strictEqual(r.keptAside, false, 'nothing was kept');
});

// (Ron, 2026-12-27, plan-019 decided item 9) ONE window for both cases, its words from ONE function: with books (saving
// pauses, STORE-01) and without (the copy kept aside, saving goes on, STORE-14)
t('ORGREAD-012', "the folders window's words come from one function: with books, and without — exactly", () => {
    const { foldersNotLoadedText } = require('../uiHelpers.js');
    const w = foldersNotLoadedText({ parts: 'folders and Book Lists', withBooks: true });
    assert.deepStrictEqual(w, { code: 'STORE-01', paragraphs: [
        "ReaderWrangler couldn't read your saved folders and Book Lists in this browser, so for now all your books are in the Inbox. Your books themselves aren't affected.",
        "Until this is fixed, ReaderWrangler won't save changes to your folders, so the copy it couldn't read isn't replaced. That copy is kept in this browser, not deleted. If you report the problem, we may ask you for it.",
        'If you have a backup, restore it. If this keeps happening, tell us.'] });
    const o = foldersNotLoadedText({ parts: 'folders', withBooks: false });
    assert.deepStrictEqual(o, { code: 'STORE-14', paragraphs: [
        "ReaderWrangler couldn't read your saved folders in this browser.",
        "The copy it couldn't read is kept in this browser, not deleted. If you report the problem, we may ask you for it.",
        'If you have a backup, restore it. If this keeps happening, tell us.'] });
});

t('ORGREAD-010', "when the copy can't be written (storage full) it says so — keptAside false — and the original is untouched", () => {
    reset();
    saved[STORAGE_KEY] = '{"organization": {"fold';
    refuseWrites = true;
    const r = setAsideUnusableOrganization();
    assert.ok(r.problem);
    assert.strictEqual(r.keptAside, false);
    assert.strictEqual(saved[STORAGE_KEY], '{"organization": {"fold');
    assert.strictEqual(saved[ORG_SET_ASIDE_KEY], undefined);
});

done();
