// Unit tests for copy-rules.js — the rules every copy of ReaderWrangler shares, pure functions — run: node test/copyRules.test.js
// tags: environment, relay, bookmarklet, tier 1
// covers: copy-rules.js, readerwrangler.js, mobile.js, bookmarklet-nav-hub.js
//
// TODO "The code set decides the cloud server, the bookmarklets and the look — not contributor mode" (id 20261231-1640;
// Ron, 2026-12-31: ONE routine decides the cloud server from the code set, and the count label — the next task — reads the
// very same code set, so the two can never disagree). The cloud server used to be picked in three places — the app
// (readerwrangler.js), the phone view (mobile.js) and the bookmarklet's menu (bookmarklet-nav-hub.js, by its target) —
// each with the dev server's address written out. Now: cloudServerFor(codeSet) answers it, codeSetOfBookmarklet(target)
// gives the menu its code set, and the dev server's address is written in copy-rules.js alone (COPYRULES-003 holds it).
// The file runs on Amazon's page too (the menu loads it), so it may only define functions (COPYRULES-004).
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

t('COPYRULES-004', 'only functions: loading it defines cloudServerFor and codeSetOfBookmarklet and nothing else, touches no page, and loads twice without an error (Amazon\'s page; a page that already has it)', () => {
    const sandbox = {};
    vm.createContext(sandbox);
    vm.runInContext(SOURCE, sandbox);
    vm.runInContext(SOURCE, sandbox);       // a second load: no `const` / `let` at the top (they'd throw "already declared")
    assert.deepStrictEqual(Object.keys(sandbox).sort(), ['cloudServerFor', 'codeSetOfBookmarklet']);
    // no window, document or storage exists in this sandbox: a file that touched one at load would have thrown above
});

done();
