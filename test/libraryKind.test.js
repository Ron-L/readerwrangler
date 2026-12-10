// Unit tests for what this browser's library IS — its own, or the Demo Library (uiHelpers.js libraryKind, 7.36.0) —
// run: node test/libraryKind.test.js
// tags: storage, settings, demo, tier 1
// covers: uiHelpers.js
//
// TODO #140 "The demo knows it's the demo" (decided Ron + Claude, 2026-12-09): restoring a file marked "demo": true
// remembers, in this browser, "this library is the demo"; every other way a library arrives clears it. One saved
// setting, two legal states ('own', 'demo' — Law 17), read through the one reader (readSaved), written in one place.
// The browser's storage and the logger are stand-ins here (the functions ask for them by their page names when run).
const assert = require('assert');
const { test: t, done } = require('./harness');

const saved = {};
const logged = [];
let refuse = false;
global.localStorage = {
    getItem: (k) => (k in saved ? saved[k] : null),
    setItem: (k, v) => { if (refuse) throw new Error('QuotaExceededError'); saved[k] = String(v); },
    removeItem: (k) => { delete saved[k]; },
};
global.rwLog = { log: (...args) => logged.push(args) };
const { libraryKind, isDemoLibrary, saveLibraryKind, LIBRARY_KIND_KEY } = require('../uiHelpers.js');

console.log('libraryKind');

t('LIBKIND-001', "nothing saved (a new browser, after Reset App) — the library is the person's own", () => {
    assert.strictEqual(libraryKind(), 'own');
    assert.strictEqual(isDemoLibrary(), false);
});

t('LIBKIND-002', 'saved as the demo — read back as the demo, through the one reader', () => {
    saveLibraryKind('demo');
    assert.strictEqual(saved[LIBRARY_KIND_KEY], JSON.stringify('demo'));
    assert.strictEqual(libraryKind(), 'demo');
    assert.strictEqual(isDemoLibrary(), true);
});

t('LIBKIND-003', "back to the person's own — the setting is removed, not kept as a second value", () => {
    saveLibraryKind('own');
    assert.strictEqual(LIBRARY_KIND_KEY in saved, false);
    assert.strictEqual(isDemoLibrary(), false);
});

t('LIBKIND-004', 'only the legal states can be saved — anything else is a mistake in the code, refused loudly', () => {
    assert.throws(() => saveLibraryKind('sample'), /unknown library kind/);
    assert.throws(() => saveLibraryKind(true), /unknown library kind/);
    assert.strictEqual(LIBRARY_KIND_KEY in saved, false);
});

t('LIBKIND-005', 'a damaged setting reads as the person\'s own, with the one warning (STORE-13)', () => {
    saved[LIBRARY_KIND_KEY] = '"dem';
    assert.strictEqual(libraryKind(), 'own');
    assert.ok(logged.some(([level, code]) => level === 'warning' && code === 'STORE-13'));
    delete saved[LIBRARY_KIND_KEY];
});

t('LIBKIND-006', "the browser refuses to save it (storage full) — said in the log (STORE-15), never silent", () => {
    refuse = true;
    const n0 = logged.length;
    saveLibraryKind('demo');
    refuse = false;
    assert.ok(logged.slice(n0).some(([level, code]) => level === 'warning' && code === 'STORE-15'), JSON.stringify(logged.slice(n0)));
});

done();
