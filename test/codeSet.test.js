// Unit tests for which code set a page runs, and what follows from it — run: node test/codeSet.test.js
// tags: environment, contributor, bookmarklet, tier 1
// covers: codeset.js, environment.js, copy-rules.js, serve.py
//
// TODO "The code set decides the cloud server, the bookmarklets and the look — not contributor mode" (id 20261231-1640;
// Ron, 2026-12-31). Two questions, each answered in one place: WHICH CODE SET (prod or dev) — readerwrangler.com → prod,
// the dev site → dev, a local server → what serve.py answered in codeset.js (dev when the folder has a remote for the
// readerwranglerdev repo, else prod; no answer → prod); and WHO (contributor) — the readerwrangler-contributor flag, which
// now picks only the developer aids. Here: the four pages of truth — readerwrangler.com, the dev site, a dev folder and a
// private user's folder — each with the flag on and off, through environment.js as a page loads it (codeset.js, then the
// answer serve.py would give, then environment.js). The cloud server and the bookmarklets' own screens are tested in
// test/ui/test_code_set.py; the rule that reads the remotes in test/test_serve.py (SERVE-010–012).
'use strict';
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { test: t, done } = require('./harness');

const ROOT = path.resolve(__dirname, '..');
const read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8');
const COPY_RULES = read('copy-rules.js');
const CODESET = read('codeset.js');
const ENVIRONMENT = read('environment.js');
const DEV_SERVER = 'https://readerwrangler-relay-dev.readerwrangler.workers.dev';

// A page at `href`, `answer` = what serve.py put in codeset.js (null: the committed file, no answer), the contributor flag
// on or off in this browser. Returns the page's globals once environment.js has run.
function pageAt(href, answer, contributor) {
    const u = new URL(href);
    const store = contributor ? { 'readerwrangler-contributor': 'on' } : {};
    const sandbox = {
        location: { hostname: u.hostname, pathname: u.pathname, href },
        localStorage: { getItem: (k) => (k in store ? store[k] : null), setItem() {}, removeItem() {} },
        document: { title: 'ReaderWrangler', querySelectorAll: () => [], querySelector: () => null },
    };
    sandbox.window = sandbox;
    vm.createContext(sandbox);
    vm.runInContext(answer === null ? CODESET : `window._RW_CODESET = ${JSON.stringify(answer)};\n`, sandbox);
    vm.runInContext(COPY_RULES, sandbox);
    vm.runInContext(ENVIRONMENT, sandbox);
    return sandbox;
}

// THE four pages of truth (the plan's table) — each case's expected answer written out. A new case with no row fails.
const PAGES = {
    'readerwrangler.com':      { href: 'https://readerwrangler.com/readerwrangler.html', answer: null,
                                 codeSet: 'prod', look: 'prod', offered: ['PROD'] },
    'the dev site':            { href: 'https://ron-l.github.io/readerwranglerdev/readerwrangler.html', answer: null,
                                 codeSet: 'dev', look: 'dev', offered: ['DEV'] },
    'a dev folder':            { href: 'http://localhost:8000/readerwrangler.html', answer: 'dev',
                                 codeSet: 'dev', look: 'dev-local', offered: ['LOCAL', 'DEV', 'PROD'] },
    "a private user's folder": { href: 'http://localhost:8000/readerwrangler.html', answer: 'prod',
                                 codeSet: 'prod', look: 'local', offered: ['PROD'] },
};

console.log('the code set');

t('CODESET-001', 'the committed codeset.js gives no answer and runs without an error (readerwrangler.com and the dev site serve it as is)', () => {
    const sandbox = { window: {} };
    vm.createContext(sandbox);
    vm.runInContext(CODESET, sandbox);
    assert.strictEqual(sandbox.window._RW_CODESET, undefined);
    assert.deepStrictEqual(Object.keys(sandbox), ['window']);
});

t('CODESET-002', 'codeSet(): readerwrangler.com → prod, the dev site → dev, a local server → serve.py\'s answer — whatever the contributor flag says', () => {
    for (const [name, p] of Object.entries(PAGES)) {
        for (const flag of [false, true]) {
            const g = pageAt(p.href, p.answer, flag);
            assert.strictEqual(g.codeSet(), p.codeSet, `${name}, contributor flag ${flag ? 'on' : 'off'}: codeSet() = ${g.codeSet()}`);
            assert.strictEqual(g.cloudServerFor(g.codeSet()) == null ? null : g.cloudServerFor(g.codeSet()),
                               p.codeSet === 'dev' ? DEV_SERVER : null, `${name}: its cloud server`);
        }
    }
});

t('CODESET-003', 'a local server with no answer (another server, or the committed file) or a strange one → prod; an answer anywhere but a local server is ignored', () => {
    for (const answer of [null, '', 'DEV', 'contributor', 'production']) {
        assert.strictEqual(pageAt('http://localhost:8000/readerwrangler.html', answer, true).codeSet(), 'prod', `answer ${JSON.stringify(answer)}`);
    }
    for (const href of ['http://127.0.0.1:8123/readerwrangler.html', 'http://192.168.1.20:8000/readerwrangler.html']) {
        assert.strictEqual(pageAt(href, 'dev', false).codeSet(), 'dev', `${href}: a local server too (a phone on the home network)`);
    }
    assert.strictEqual(pageAt('https://readerwrangler.com/readerwrangler.html', 'dev', false).codeSet(), 'prod',
                       'readerwrangler.com is production even if something set the answer');
    assert.strictEqual(pageAt('https://ron-l.github.io/readerwranglerdev/readerwrangler.html', 'prod', false).codeSet(), 'dev');
});

t('CODESET-004', 'the look follows the code set, not the flag: a dev folder wears DEV LOCAL, a private user\'s folder LOCAL, the dev site DEV, readerwrangler.com production', () => {
    for (const [name, p] of Object.entries(PAGES)) {
        for (const flag of [false, true]) {
            const g = pageAt(p.href, p.answer, flag);
            assert.strictEqual(g.environmentLook().name, p.look, `${name}, contributor flag ${flag ? 'on' : 'off'}: the look ${g.environmentLook().name}`);
        }
    }
});

t('CODESET-005', 'the bookmarklets offered follow the code set: a dev folder LOCAL + DEV + PROD, the dev site DEV, readerwrangler.com and a private user\'s folder PROD — whatever the flag says', () => {
    for (const [name, p] of Object.entries(PAGES)) {
        for (const flag of [false, true]) {
            const g = pageAt(p.href, p.answer, flag);
            assert.deepStrictEqual(Array.from(g.bookmarkletsOffered()), p.offered, `${name}, contributor flag ${flag ? 'on' : 'off'}`);
        }
    }
});

t('CODESET-006', 'contributor keeps only "who": isContributor() is the flag on a local server — on a dev folder and a private user\'s folder alike — and never elsewhere', () => {
    for (const [name, p] of Object.entries(PAGES)) {
        const local = p.href.startsWith('http://localhost');
        assert.strictEqual(pageAt(p.href, p.answer, true).isContributor(), local, `${name}, flag on`);
        assert.strictEqual(pageAt(p.href, p.answer, false).isContributor(), false, `${name}, flag off`);
    }
});

// Ron, 2026-12-31: a local copy of the dev code is marked "DEV LOCAL" (the computer's header and the phone's chip, one
// answer — environmentLook().chip); " · CONTRIBUTOR" is added only when the contributor flag is set there.
t('CODESET-007', 'the mark: a dev folder "DEV LOCAL", + " · CONTRIBUTOR" only with the flag; a private user\'s folder "LOCAL"; the dev site "DEV"; readerwrangler.com none — flag or not elsewhere', () => {
    const MARKS = {
        'readerwrangler.com': [null, null], 'the dev site': ['DEV', 'DEV'],
        'a dev folder': ['DEV LOCAL', 'DEV LOCAL · CONTRIBUTOR'], "a private user's folder": ['LOCAL', 'LOCAL'],
    };
    for (const [name, p] of Object.entries(PAGES)) {
        assert.ok(MARKS[name], `${name}: no expected mark written — add it`);
        [false, true].forEach((flag, i) => {
            assert.strictEqual(pageAt(p.href, p.answer, flag).environmentLook().chip, MARKS[name][i],
                               `${name}, contributor flag ${flag ? 'on' : 'off'}`);
        });
    }
});

done();
