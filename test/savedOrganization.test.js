// Unit tests for the start's ONE reading of the saved organization (uiHelpers.js readSavedOrganization) — run:
// node test/savedOrganization.test.js
// tags: storage, boot, tier 1
// covers: uiHelpers.js
//
// TODO "A saved organization that can't be read is kept aside, never replaced at the next start" (20261125-1432; decided
// Ron + Claude, 2026-11-22, outside review 3 item 6). Before anything is saved, the text that couldn't be used is copied
// to a second item under another name — whether it can't be read at all, or reads as something else (the old version 4
// page wrote an organization with "columns" and no folders). A usable one, or none, is left alone. The screen test of
// the whole start (saving held while books exist, the box, Restore as the way out): test/ui/test_unreadable_org.py.
// The browser's storage is a stand-in here.
const assert = require('assert');
const { test: t, done } = require('./harness');

const saved = {};
const writes = [];
let refuseWrites = false;
global.localStorage = {
    getItem: (k) => (k in saved ? saved[k] : null),
    setItem: (k, v) => { if (refuseWrites) throw new Error('QuotaExceededError (stand-in)'); writes.push(k); saved[k] = String(v); },
    removeItem: (k) => { delete saved[k]; },
};
global.rwLog = { log: () => {} };
const { readSavedOrganization, STORAGE_KEY, ORG_SET_ASIDE_KEY } = require('../uiHelpers.js');

const GOOD = JSON.stringify({ organization: { folders: [{ id: '__inbox__', name: 'Inbox', bookIds: ['b1'] }], tagRegistry: {} },
    lastSyncTime: 5, savedAt: 6 });
const reset = () => { for (const k of Object.keys(saved)) delete saved[k]; writes.length = 0; refuseWrites = false; };

console.log('readSavedOrganization');

t('ORGREAD-001', 'a usable organization comes back as it was, nothing written, nothing set aside', () => {
    reset();
    saved[STORAGE_KEY] = GOOD;
    const r = readSavedOrganization();
    assert.strictEqual(r.problem, null);
    assert.deepStrictEqual(r.saved, JSON.parse(GOOD));
    assert.deepStrictEqual(r.org, JSON.parse(GOOD).organization);
    assert.deepStrictEqual(writes, [], 'nothing written');
    assert.strictEqual(saved[ORG_SET_ASIDE_KEY], undefined);
});

t('ORGREAD-002', 'none saved (a new browser, or after Reset App) is not a problem — nothing set aside', () => {
    reset();
    const r = readSavedOrganization();
    assert.strictEqual(r.problem, null);
    assert.strictEqual(r.saved, null);
    assert.strictEqual(r.org, null);
    assert.deepStrictEqual(writes, []);
});

t('ORGREAD-003', 'text that can\'t be read (cut short) → copied, byte for byte, to the second item before anything else', () => {
    reset();
    const damaged = GOOD.slice(0, Math.floor(GOOD.length * 0.9));
    saved[STORAGE_KEY] = damaged;
    const r = readSavedOrganization();
    assert.match(r.problem, /not readable/);
    assert.strictEqual(r.keptAside, true);
    assert.strictEqual(saved[ORG_SET_ASIDE_KEY], damaged, 'the second item holds the original text exactly');
    assert.strictEqual(saved[STORAGE_KEY], damaged, 'the original is not touched');
    assert.deepStrictEqual(writes, [ORG_SET_ASIDE_KEY], 'the only write is the copy');
    assert.strictEqual(r.org, null);
});

t('ORGREAD-004', 'readable, but another shape (the version 4 page\'s columns, no folder list) → set aside too; the rest of it still read', () => {
    reset();
    const v4 = JSON.stringify({ organization: { columns: [{ id: 'c1', name: 'Sci-Fi', bookIds: ['b1'] }], tagRegistry: { t1: {} } },
        lastSyncTime: 1, savedAt: 1 });
    saved[STORAGE_KEY] = v4;
    const r = readSavedOrganization();
    assert.match(r.problem, /no folder list/);
    assert.strictEqual(r.keptAside, true);
    assert.strictEqual(saved[ORG_SET_ASIDE_KEY], v4);
    assert.deepStrictEqual(r.org, JSON.parse(v4).organization, 'what it does hold is still handed back');
});

t('ORGREAD-005', 'readable, but not an organization at all (a list; an object with none in it) → set aside', () => {
    for (const text of ['[1, 2, 3]', '{"lastSyncTime": 3}', '{"organization": "folders"}', '{"organization": {"folders": []}}']) {
        reset();
        saved[STORAGE_KEY] = text;
        const r = readSavedOrganization();
        assert.ok(r.problem, `no problem found in ${text}`);
        assert.strictEqual(saved[ORG_SET_ASIDE_KEY], text, `not set aside: ${text}`);
        assert.strictEqual(r.org === null || !Array.isArray(r.org.folders) || r.org.folders.length === 0, true);
    }
});

t('ORGREAD-006', 'when the copy can\'t be written (storage full), it says so — keptAside false — and the original is untouched', () => {
    reset();
    saved[STORAGE_KEY] = '{"organization": {"fold';
    refuseWrites = true;
    const r = readSavedOrganization();
    assert.ok(r.problem);
    assert.strictEqual(r.keptAside, false);
    assert.strictEqual(saved[STORAGE_KEY], '{"organization": {"fold');
    assert.strictEqual(saved[ORG_SET_ASIDE_KEY], undefined);
});

done();
