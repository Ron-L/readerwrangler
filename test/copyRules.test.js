// Unit tests for copy-rules.js — the rules every copy of ReaderWrangler shares, pure functions — run: node test/copyRules.test.js
// tags: environment, relay, bookmarklet, privacy, tier 1
// covers: copy-rules.js, readerwrangler.js, readerwrangler.html, mobile.js, bookmarklet-nav-hub.js, environment.js
//
// TODO "The code set decides the cloud server, the bookmarklets and the look — not contributor mode" (id 20261231-1640;
// Ron, 2026-12-31: ONE routine decides the cloud server from the code set, and the count label — the next task — reads the
// very same code set, so the two can never disagree). The cloud server used to be picked in three places — the app
// (readerwrangler.js), the phone view (mobile.js) and the bookmarklet's menu (bookmarklet-nav-hub.js, by its target) —
// each with the dev server's address written out. Now: cloudServerFor(codeSet) answers it, codeSetOfBookmarklet(target)
// gives the menu its code set, and the dev server's address is written in copy-rules.js alone (COPYRULES-003 holds it).
// The file runs on Amazon's page too (the menu loads it), so it may only define functions (COPYRULES-004).
// TODO "Every count says who and which copy" (id 20261230-1925; Ron, 2026-12-31): the counts' label is decided here too —
// countLabel(codeSet, contributor), the four labels (COPYRULES-005) — and sendCount(label, name) is the one place a count's
// address is built, besides the relay worker's own and the fetchers' one "unlabeled-" fallback (COPYRULES-006;
// test/test_counted_events.py EVENTS-003 holds the rest of the code to it).
'use strict';
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { execFileSync } = require('child_process');
const { test: t, done } = require('./harness');

const ROOT = path.resolve(__dirname, '..');
const FILE = path.join(ROOT, 'copy-rules.js');
const SOURCE = fs.readFileSync(FILE, 'utf8');
const DEV_SERVER = 'https://readerwrangler-relay-dev.readerwrangler.workers.dev';

function load() {
    const sandbox = {};
    vm.createContext(sandbox);
    vm.runInContext(SOURCE, sandbox, { filename: 'copy-rules.js' });
    return sandbox;
}
const rules = load();

console.log('copy-rules.js');

t('COPYRULES-001', 'cloudServerFor: the dev code set → the dev cloud server; production, and anything else, → none (relay-client.js keeps production\'s own address)', () => {
    assert.strictEqual(rules.cloudServerFor('dev'), DEV_SERVER);
    for (const other of ['prod', undefined, null, '', 'DEV', 'Dev', 'local', 'contributor', 0, true]) {
        assert.ok(rules.cloudServerFor(other) == null, `cloudServerFor(${JSON.stringify(other)}) should be none: ${rules.cloudServerFor(other)}`);
    }
});

t('COPYRULES-002', 'codeSetOfBookmarklet: PROD → prod; DEV and LOCAL → dev (LOCAL = your folder\'s code, talking to the dev cloud server); an old bookmarklet with no target, or anything else, → prod', () => {
    assert.strictEqual(rules.codeSetOfBookmarklet('PROD'), 'prod');
    assert.strictEqual(rules.codeSetOfBookmarklet('DEV'), 'dev');
    assert.strictEqual(rules.codeSetOfBookmarklet('LOCAL'), 'dev');
    for (const other of [undefined, null, '', 'prod', 'dev', 'local', '<img src=x>']) {
        assert.strictEqual(rules.codeSetOfBookmarklet(other), 'prod', `codeSetOfBookmarklet(${JSON.stringify(other)})`);
    }
    // the two together, as the menu asks them
    assert.strictEqual(rules.cloudServerFor(rules.codeSetOfBookmarklet('LOCAL')), DEV_SERVER);
    assert.ok(rules.cloudServerFor(rules.codeSetOfBookmarklet('PROD')) == null);
});

t('COPYRULES-003', 'ONE routine: the dev cloud server\'s address is written in copy-rules.js and nowhere else that runs (only tests, notes and the relay worker\'s own files may name it)', () => {
    const files = execFileSync('git', ['ls-files'], { cwd: ROOT, encoding: 'utf8' }).split('\n').filter(Boolean);
    const allowed = (f) => f === 'copy-rules.js' || /^(test|docs|relay|post-mortems)\//.test(f) || /\.md$/i.test(f);
    const hits = [];
    for (const f of files) {
        if (allowed(f) || !/\.(js|html|mjs|cjs|py|json)$/i.test(f)) continue;
        let text;
        try { text = fs.readFileSync(path.join(ROOT, f), 'utf8'); } catch (e) { continue; }   // a submodule's folder
        if (text.includes(new URL(DEV_SERVER).host)) hits.push(f);   // its host (not 'readerwrangler-relay-device', a note's name)
    }
    assert.deepStrictEqual(hits, [], `the dev cloud server's address is written outside copy-rules.js: ${hits.join(', ')}`);
    assert.ok(SOURCE.includes(DEV_SERVER), 'copy-rules.js holds it');
});

t('COPYRULES-004', 'only functions: loading it defines cloudServerFor, codeSetOfBookmarklet, countLabel, sendCount, the word readers and applyQueryParameters and nothing else, touches no page, and loads twice without an error (Amazon\'s page; a page that already has it)', () => {
    const sandbox = {};
    vm.createContext(sandbox);
    vm.runInContext(SOURCE, sandbox);
    vm.runInContext(SOURCE, sandbox);       // a second load: no `const` / `let` at the top (they'd throw "already declared")
    assert.deepStrictEqual(Object.keys(sandbox).sort(), ['applyQueryParameters', 'cloudServerFor', 'codeSetOfBookmarklet',
                                                         'countLabel', 'sendCount', 'switchValue', 'switchWordLists',
                                                         'switchWords', 'wordValue']);
    // no window, document or storage exists in this sandbox: a file that touched one at load would have thrown above
});

// The four labels (Ron, 2026-12-31; docs/design/CODE-SET-AND-CONTRIBUTOR.md §4): who × which code set. Each case's label
// written out; only the flag's own answer (true) makes a contributor, only 'dev' makes the dev code set — anything else is
// production, as cloudServerFor reads it, so the label and the cloud server can never disagree.
t('COPYRULES-005', 'countLabel: prod / dev for a real person, contributor-prod / contributor-dev for a contributor; an unexpected code set is prod, an unexpected flag is no contributor', () => {
    const LABELS = [
        ['prod', false, 'prod-'], ['dev', false, 'dev-'],
        ['prod', true, 'contributor-prod-'], ['dev', true, 'contributor-dev-'],
    ];
    for (const [codeSet, contributor, label] of LABELS) {
        assert.strictEqual(rules.countLabel(codeSet, contributor), label, `countLabel(${codeSet}, ${contributor})`);
    }
    for (const odd of [undefined, null, '', 'DEV', 'Dev', 'local', 'contributor', 0]) {
        assert.strictEqual(rules.countLabel(odd, false), 'prod-', `countLabel(${JSON.stringify(odd)}, false)`);
        assert.strictEqual(rules.countLabel(odd, true), 'contributor-prod-', `countLabel(${JSON.stringify(odd)}, true)`);
    }
    for (const odd of [undefined, null, '', 'on', 'true', 1, 'no']) {
        assert.strictEqual(rules.countLabel('dev', odd), 'dev-', `countLabel('dev', ${JSON.stringify(odd)}) — only true is a contributor`);
    }
    // the label follows the same code set as the cloud server, as the menu asks them
    for (const target of ['PROD', 'DEV', 'LOCAL', undefined]) {
        const cs = rules.codeSetOfBookmarklet(target);
        assert.strictEqual(rules.countLabel(cs, false) === 'dev-', rules.cloudServerFor(cs) === DEV_SERVER, `${target}: label and server agree`);
    }
});

t('COPYRULES-006', 'sendCount: one count is one request to the counter, the label then the name; it never throws (no page to count from)', () => {
    const sent = [];
    const sandbox = { Image: function () { Object.defineProperty(this, 'src', { set: (u) => sent.push(u) }); } };
    vm.createContext(sandbox);
    vm.runInContext(SOURCE, sandbox);
    sandbox.sendCount('contributor-dev-', 'library-fetcher-completed');
    sandbox.sendCount(sandbox.countLabel('prod', false), 'menu-first-open');
    assert.deepStrictEqual(sent, ['https://readerwrangler.goatcounter.com/count?p=/event/contributor-dev-library-fetcher-completed',
                                  'https://readerwrangler.goatcounter.com/count?p=/event/prod-menu-first-open']);
    assert.doesNotThrow(() => rules.sendCount('prod-', 'x'), 'with no Image (no page), a count is skipped, not thrown');
});

// A RULE (Ron, 2027-01-01: "we should do this as a rule"): anything a person or contributor might set by hand — an address
// query parameter, or a value typed into Local storage — takes a wide range of words, read by ONE function into true / false.
// Each word's answer written out (TESTING.md §1: a case with no expected answer fails).
const SWITCH_TABLE = {
    true: true, on: true, set: true, yes: true,
    false: false, off: false, reset: false, no: false,
};

t('COPYRULES-007', 'switchValue: true/on/set/yes → true, false/off/reset/no → false — any case, spaces trimmed; anything else, or nothing, → undefined', () => {
    const lists = rules.switchWordLists();
    const listed = [...lists.on, ...lists.off];
    assert.deepStrictEqual(listed.slice().sort(), Object.keys(SWITCH_TABLE).sort(), 'every word in the table has its answer written here');
    for (const [word, want] of Object.entries(SWITCH_TABLE)) {
        const upper = word.toUpperCase();
        const mixed = word.charAt(0).toUpperCase() + word.slice(1);
        for (const form of [word, upper, mixed, ` ${word} `, `\t${mixed}\n`]) {
            assert.strictEqual(rules.switchValue(form), want, `switchValue(${JSON.stringify(form)})`);
        }
    }
    for (const odd of ['', '   ', 'maybe', 'y', 'n', '1', '0', 'enable', 'disable', 'onn', 'o n', 'true!', 'nope', 'null',
                       undefined, null, 1, 0, {}, []]) {
        assert.strictEqual(rules.switchValue(odd), undefined, `switchValue(${JSON.stringify(odd)}) should change nothing`);
    }
    assert.strictEqual(rules.switchValue(true), true, 'a true/false already is its own answer');
    assert.strictEqual(rules.switchValue(false), false);
});

t('COPYRULES-008', 'switchWords: the words a query parameter or stored value takes, in one sentence built from the same table (for the console line)', () => {
    const words = rules.switchWords();
    for (const word of Object.keys(SWITCH_TABLE)) assert.ok(new RegExp(`\\b${word}\\b`).test(words), `"${word}" missing from: ${words}`);
    assert.strictEqual(words, 'true, on, set or yes to turn it on; false, off, reset or no to turn it off');
});

// ONE routine for every query parameter (Ron, 2027-01-01): read it from the address, translate its word, save it, take it
// out of the address — one history.replaceState, the rest of the address kept exactly — and return what it applied. The
// app, the bookmarklet's menu and the logging kit all call it (their own tests: COUNTS-006, NAVHUB-015, LOG-021/052).
// (Results are copied out of the file's own sandbox before comparing.) A page stand-in: its address, its history (each replaceState recorded), its console (each warning) and its storage.
function pageFor(address) {
    const u = new URL(address);
    const calls = [], warned = [], store = {};
    const page = {
        location: { pathname: u.pathname, search: u.search, hash: u.hash },
        history: { state: { amazons: 'own' }, replaceState: (state, title, url) => calls.push({ state, url }) },
        console: { warn: (text) => warned.push(text) },
        storage: { getItem: (k) => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); } },
    };
    return { page, calls, warned, store };
}
const OUTPUT = { paged: ['paged'], continuous: ['continuous', 'scroll'] };   // Ron's example of a custom one (no feature)

t('COPYRULES-009', 'wordValue: a custom word map — each value its words, any case, trimmed; a word in no list → undefined; switchValue is the true/false map read the same way', () => {
    const WANT = { paged: 'paged', PAGED: 'paged', ' Continuous ': 'continuous', scroll: 'continuous', SCROLL: 'continuous' };
    for (const [word, key] of Object.entries(WANT)) assert.strictEqual(rules.wordValue(word, OUTPUT), key, `wordValue(${JSON.stringify(word)})`);
    for (const odd of ['', 'pages', 'on', undefined, null, 3]) assert.strictEqual(rules.wordValue(odd, OUTPUT), undefined, `wordValue(${JSON.stringify(odd)})`);
    const lists = rules.switchWordLists();
    for (const w of lists.on) assert.strictEqual(rules.wordValue(w.toUpperCase(), { true: lists.on, false: lists.off }), 'true');
});

t('COPYRULES-010', 'applyQueryParameters: true/false and custom words (any case, several at once) are saved and returned, taken out with ONE replaceState, the rest of the address kept exactly', () => {
    const p = pageFor('https://www.amazon.com/hz/list/?ref_=a%2Cb+c&contributor=YES&output=Scroll&x=1&logDetail=off#top');
    const seen = [];
    const got = rules.applyQueryParameters([
        { name: 'contributor', storageKey: 'readerwrangler-contributor' },
        { name: 'output', storageKey: 'readerwrangler-output', values: OUTPUT },
        { name: 'logDetail', onValue: (v, def) => seen.push([def.name, v]) },
        { name: 'absent', storageKey: 'readerwrangler-absent' },
    ], p.page);
    assert.deepStrictEqual(Object.assign({}, got), { contributor: true, output: 'continuous', logDetail: false });
    assert.deepStrictEqual(p.store, { 'readerwrangler-contributor': 'true', 'readerwrangler-output': 'continuous' }, 'saved: true/false, or the custom key');
    assert.deepStrictEqual(seen, [['logDetail', false]], 'onValue told (a one-start parameter: nothing saved)');
    assert.strictEqual(p.calls.length, 1, 'ONE replaceState for all of them');
    assert.strictEqual(p.calls[0].url, '/hz/list/?ref_=a%2Cb+c&x=1#top', "the rest of the address kept exactly (Amazon's own parameters too)");
    assert.deepStrictEqual(p.calls[0].state, { amazons: 'own' }, "the page's own history state kept");
    assert.deepStrictEqual(p.warned, []);
});

t('COPYRULES-011', 'applyQueryParameters: an unknown word changes nothing, stays in the address, and ONE warning names the words it takes; nothing recognized → no replaceState', () => {
    const p = pageFor('http://localhost:8000/readerwrangler.html?contributor=maybe&output=pages&keep=1');
    const got = rules.applyQueryParameters([
        { name: 'contributor', storageKey: 'readerwrangler-contributor' },
        { name: 'output', storageKey: 'readerwrangler-output', values: OUTPUT },
    ], p.page);
    assert.deepStrictEqual(Object.assign({}, got), {});
    assert.deepStrictEqual(p.store, {});
    assert.strictEqual(p.calls.length, 0, 'nothing taken out: the address is left alone');
    assert.strictEqual(p.warned.length, 2, 'one warning each');
    assert.ok(p.warned[0].includes('?contributor=maybe') && p.warned[0].includes(rules.switchWords()), p.warned[0]);
    assert.ok(p.warned[1].includes('?output=pages') && p.warned[1].includes('paged') && p.warned[1].includes('continuous or scroll'), p.warned[1]);
    const mixed = pageFor('http://localhost:8000/readerwrangler.html?contributor=maybe&remove_affiliate_tag=On');
    rules.applyQueryParameters([{ name: 'contributor', storageKey: 'c' }, { name: 'remove_affiliate_tag', storageKey: 'r' }], mixed.page);
    assert.strictEqual(mixed.calls[0].url, '/readerwrangler.html?contributor=maybe', 'the known one out, the unknown one kept');
});

t('COPYRULES-012', 'applyQueryParameters: when() false → taken out of the address but not applied (the test parameters off a local copy); asked in order, so an earlier one can decide a later one', () => {
    const p = pageFor('http://localhost:8000/readerwrangler.html?contributor=true&test_x=true&test_y=on');
    let contributor = () => p.store.c === 'true';
    const got = rules.applyQueryParameters([
        { name: 'contributor', storageKey: 'c' },
        { name: 'test_x', when: () => contributor() },
        { name: 'test_y', when: () => false },
    ], p.page);
    assert.deepStrictEqual(Object.assign({}, got), { contributor: true, test_x: true }, 'test_x saw the contributor just saved; test_y not applied');
    assert.strictEqual(p.calls[0].url, '/readerwrangler.html', 'all three taken out');
    const broken = pageFor('http://localhost:8000/readerwrangler.html?contributor=off');
    broken.page.storage.setItem = () => { throw new Error('storage refused'); };
    assert.deepStrictEqual(Object.assign({}, rules.applyQueryParameters([{ name: 'contributor', storageKey: 'c' }], broken.page)), { contributor: false },
                           'storage refused: still returned and taken out (applies to this page)');
    assert.strictEqual(broken.calls.length, 1);
});

done();
