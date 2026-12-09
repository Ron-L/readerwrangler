// Function tests for saveMyData.js — "Save my data to a file first". Run: node test/saveMyData.test.js
// tags: emergency, backup, tier 1
// covers: saveMyData.js, storage.js
// 7.35.0 (TODO 20261125-1431 item 2, decided Ron + Claude 2026-11-22): where the app broke, a small page script saves
// the saved items and the book store to one file, needing no app. Its clicks, the file and Restore's refusal of it are
// screen tests: test/ui/test_emergency.py (the "Something went wrong" screen), test/ui/test_reset_page.py.
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const s = require('../saveMyData.js');
const { test, done } = require('./harness');

console.log('saveMyData tests:');

// A stand-in for the browser's saved items: length, key(i), getItem — what savedItems reads.
const storage = (entries) => {
    const keys = Object.keys(entries);
    return { length: keys.length, key: (i) => keys[i], getItem: (k) => entries[k] };
};

test('SAVEFN-001', "the file's name follows Save Backup's pattern: readerwrangler-<what>-<date> <hh.mm>.json", () => {
    assert.strictEqual(s.fileName(new Date(2026, 11, 8, 21, 5)), 'readerwrangler-saved-data-2026-12-08 21.05.json');
    assert.strictEqual(s.fileName(new Date(2027, 0, 2, 3, 4)), 'readerwrangler-saved-data-2027-01-02 03.04.json');
});

test('SAVEFN-002', "every ReaderWrangler item is kept as stored — a damaged one as its text — and nothing else's", () => {
    const got = s.savedItems(storage({
        'readerwrangler-state': '{"folders":[]}', 'readerwrangler-settings': '{damaged', 'readerwrangler-log': '[]',
        'someone-elses-item': 'x',
    }));
    assert.deepStrictEqual(got.items, {
        'readerwrangler-state': '{"folders":[]}', 'readerwrangler-settings': '{damaged', 'readerwrangler-log': '[]' });
    assert.deepStrictEqual(got.leftOut, []);
});

test('SAVEFN-003', 'the Cloud Sync credentials are left out — and the file names what was left out', () => {
    const got = s.savedItems(storage({ 'readerwrangler-relay': '{"channelId":"c","passphrase":"p"}', 'readerwrangler-theme': 'dark' }));
    assert.deepStrictEqual(got.items, { 'readerwrangler-theme': 'dark' });
    assert.deepStrictEqual(got.leftOut, ['readerwrangler-relay']);
    const file = s.buildFile({ ...got, books: [], from: 'x', now: new Date(0) });
    assert.ok(!JSON.stringify(file).includes('passphrase'), 'the passphrase is in the file');
    assert.deepStrictEqual(file.leftOut, ['readerwrangler-relay']);
});

test('SAVEFN-004', "the file says what it is, where and when it was saved, and holds the items and the books as given", () => {
    const books = [{ id: 'b1', asin: 'B1', title: 'Dune' }];
    const file = s.buildFile({ items: { 'readerwrangler-state': '{}' }, leftOut: [], books, from: 'the reset page',
        build: '7.34.3', now: new Date(Date.UTC(2026, 11, 8, 21, 5)) });
    assert.strictEqual(file.about, s.TEXT.about);
    assert.strictEqual(file.savedFrom, 'the reset page');
    assert.strictEqual(file.savedAt, '2026-12-08T21:05:00.000Z');
    assert.strictEqual(file.page, '7.34.3');
    assert.deepStrictEqual(file.savedItems, { 'readerwrangler-state': '{}' });
    assert.deepStrictEqual(file.books, books);
    assert.strictEqual(file.bookStoreProblem, null);
    // a book store that couldn't be read: no books, and why
    const without = s.buildFile({ items: {}, books: null, bookStoreProblem: 'refused', now: new Date(0) });
    assert.deepStrictEqual(without.books, []);
    assert.strictEqual(without.bookStoreProblem, 'refused');
});

test('SAVEFN-005', "it isn't dressed as a backup: no backup mark, no backup parts (Restore refuses it — EMERG-011)", () => {
    const file = s.buildFile({ items: {}, books: [], now: new Date(0) });
    for (const key of ['isBackup', 'schemaVersion', 'organization', 'relay']) {
        assert.ok(!(key in file), `the file carries a backup's "${key}"`);
    }
});

test('SAVEFN-006', "the book store's names are storage.js's own (the two kept in step)", () => {
    const src = fs.readFileSync(path.join(__dirname, '..', 'storage.js'), 'utf8');
    const named = (name) => (src.match(new RegExp(`const ${name} = ["']([^"']+)["']`)) || [])[1];
    assert.strictEqual(s.DB_NAME, named('DB_NAME'));
    assert.strictEqual(s.BOOKS_STORE, named('BOOKS_STORE'));
});

test('SAVEFN-007', "the credentials' saved item is the one uiHelpers.js names (the two kept in step)", () => {
    const src = fs.readFileSync(path.join(__dirname, '..', 'uiHelpers.js'), 'utf8');
    const m = src.match(/const RELAY_KEY = ["']([^"']+)["']/);
    assert.ok(m, "uiHelpers.js's RELAY_KEY not found");
    assert.deepStrictEqual([...s.LEFT_OUT], [m[1]]);
});

test('SAVEFN-008', "the words: the button is Ron's, and none says 'backup' as if the file were one", () => {
    assert.strictEqual(s.TEXT.button, 'Save my data to a file first');
    assert.ok(/isn't a backup/.test(s.TEXT.explain) && /Restore Backup can't open it/.test(s.TEXT.explain), s.TEXT.explain);
    assert.strictEqual(s.TEXT.saved('readerwrangler-saved-data-x.json', 1), 'Saved: readerwrangler-saved-data-x.json (1 book)');
    assert.strictEqual(s.TEXT.saved('f.json', 3270), `Saved: f.json (${(3270).toLocaleString()} books)`);
    for (const w of Object.values(s.TEXT).filter(v => typeof v === 'string')) {
        assert.ok(!w.includes('!'), `an exclamation mark: ${w}`);
    }
});

done();
