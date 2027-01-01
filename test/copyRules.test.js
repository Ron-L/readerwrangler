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

t('COPYRULES-004', 'only functions: loading it defines cloudServerFor, codeSetOfBookmarklet, countLabel, sendCount and the switch words\' three and nothing else, touches no page, and loads twice without an error (Amazon\'s page; a page that already has it)', () => {
    const sandbox = {};
    vm.createContext(sandbox);
    vm.runInContext(SOURCE, sandbox);
    vm.runInContext(SOURCE, sandbox);       // a second load: no `const` / `let` at the top (they'd throw "already declared")
    assert.deepStrictEqual(Object.keys(sandbox).sort(), ['cloudServerFor', 'codeSetOfBookmarklet', 'countLabel', 'sendCount',
                                                         'switchValue', 'switchWordLists', 'switchWords']);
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
// switch, or a value typed into Local storage — takes a wide range of words, read by ONE function into true / false.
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

t('COPYRULES-008', 'switchWords: the words a switch takes, in one sentence built from the same table (for the console line)', () => {
    const words = rules.switchWords();
    for (const word of Object.keys(SWITCH_TABLE)) assert.ok(new RegExp(`\\b${word}\\b`).test(words), `"${word}" missing from: ${words}`);
    assert.strictEqual(words, 'true, on, set or yes to turn it on; false, off, reset or no to turn it off');
});

done();
