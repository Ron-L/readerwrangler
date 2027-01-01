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
// TODO "Every count says who and which copy" (id 20261230-1925; Ron, 2026-12-31): the flag is saved on every site now, and
// there it labels the counts (countsAsContributor — CODESET-008) while the developer aids and test query parameters stay local
// (isContributor, CODESET-006); the nudge that asks about a missing flag once (CODESET-009; its screen: test/ui/test_counts.py).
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
// set or not in this browser (or the flag's saved value itself, a string: 'false' is "Not me" / turned off). Returns the
// page's globals once environment.js has run; sandbox.store is this browser's storage.
function pageAt(href, answer, contributor) {
    const u = new URL(href);
    const store = typeof contributor === 'string' ? { 'readerwrangler-contributor': contributor }
        : contributor ? { 'readerwrangler-contributor': 'true' } : {};
    const sandbox = {
        store,
        location: { hostname: u.hostname, pathname: u.pathname, href },
        localStorage: { getItem: (k) => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); },
                        removeItem: (k) => { delete store[k]; } },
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

// Ron, 2026-12-31: who = only the flag, saved on every site — off a local copy it changes only the labels.
t('CODESET-008', 'countsAsContributor(): the flag set on THIS site, on every page of truth (readerwrangler.com and the dev site too) — while isContributor() stays local-only', () => {
    for (const [name, p] of Object.entries(PAGES)) {
        assert.strictEqual(pageAt(p.href, p.answer, true).countsAsContributor(), true, `${name}, flag set`);
        assert.strictEqual(pageAt(p.href, p.answer, false).countsAsContributor(), false, `${name}, no flag`);
        assert.strictEqual(pageAt(p.href, p.answer, 'false').countsAsContributor(), false, `${name}, "Not me" / turned off`);
        assert.strictEqual(pageAt(p.href, p.answer, 'false').isContributor(), false, `${name}, "Not me": no developer aids`);
    }
    const blocked = pageAt(PAGES['readerwrangler.com'].href, null, true);
    blocked.localStorage.getItem = () => { throw new Error('storage blocked'); };
    assert.strictEqual(blocked.countsAsContributor(), false, 'storage blocked: not a contributor');
    assert.strictEqual(typeof blocked.isTestingTraffic, 'undefined', "isTestingTraffic is gone — the label is countLabel's");
});

// The flag's three states (Ron, 2027-01-01): 'true' (set), 'false' (asked and answered, or turned off — never asked again),
// no note (never asked). The nudge (Ron, 2026-12-31: "Option 1 please"): where a contributor goes first in a new browser —
// the app on a local server with the dev code set — a missing flag is asked about once. Each page of truth's answer written.
t('CODESET-009', `the nudge is due only on a dev folder's copy with no answer; [Set flag] saves "true", [Not me] saves "false" (one note) — and neither asks again`, () => {
    const DUE = { 'readerwrangler.com': false, 'the dev site': false, 'a dev folder': true, "a private user's folder": false };
    for (const [name, p] of Object.entries(PAGES)) {
        assert.ok(name in DUE, `${name}: no expected answer written — add it`);
        assert.strictEqual(pageAt(p.href, p.answer, false).contributorNudgeDue(), DUE[name], `${name}, no note`);
        assert.strictEqual(pageAt(p.href, p.answer, true).contributorNudgeDue(), false, `${name}, flag set`);
        assert.strictEqual(pageAt(p.href, p.answer, 'false').contributorNudgeDue(), false, `${name}, "Not me" answered`);
    }
    const dev = PAGES['a dev folder'];
    const setFlag = pageAt(dev.href, dev.answer, false);
    setFlag.answerContributorNudge(true);
    assert.deepStrictEqual(Object.assign({}, setFlag.store), { 'readerwrangler-contributor': 'true' });
    assert.strictEqual(setFlag.countsAsContributor(), true, '[Set flag] takes effect at once');
    assert.strictEqual(setFlag.contributorNudgeDue(), false);
    const notMe = pageAt(dev.href, dev.answer, false);
    notMe.answerContributorNudge(false);
    assert.deepStrictEqual(Object.assign({}, notMe.store), { 'readerwrangler-contributor': 'false' });
    assert.strictEqual(notMe.countsAsContributor(), false);
    assert.strictEqual(notMe.contributorNudgeDue(), false, '[Not me] is remembered');
    const blocked = pageAt(dev.href, dev.answer, false);
    blocked.localStorage.getItem = () => { throw new Error('storage blocked'); };
    assert.strictEqual(blocked.contributorNudgeDue(), false, "storage blocked: never asked (the answer couldn't be kept)");
});

// The rule (Ron, 2027-01-01): a value a contributor might type into Local storage by hand is read by copy-rules.js
// switchValue — any of its words, any case. An old note saying 'on' (before 7.41.0) reads as set, with no migration code;
// a note that says none of the words is no answer at all: no contributor, and the nudge asks (its answer then replaces it).
t('CODESET-014', 'the stored flag is read through switchValue: true/on/set/yes in any case → set, false/off/reset/no → answered; anything else is no answer', () => {
    const dev = PAGES['a dev folder'];
    const pub = PAGES['readerwrangler.com'];
    for (const stored of ['true', 'on', 'SET', ' Yes ', 'TRUE']) {
        assert.strictEqual(pageAt(pub.href, pub.answer, stored).countsAsContributor(), true, `readerwrangler.com, stored ${JSON.stringify(stored)}`);
        assert.strictEqual(pageAt(pub.href, pub.answer, stored).isContributor(), false, `readerwrangler.com, stored ${JSON.stringify(stored)}: local only`);
        assert.strictEqual(pageAt(dev.href, dev.answer, stored).isContributor(), true, `a dev folder, stored ${JSON.stringify(stored)}`);
        assert.strictEqual(pageAt(dev.href, dev.answer, stored).contributorNudgeDue(), false, `stored ${JSON.stringify(stored)}: answered`);
    }
    for (const stored of ['false', 'off', 'Reset', ' NO ']) {
        const g = pageAt(dev.href, dev.answer, stored);
        assert.strictEqual(g.countsAsContributor(), false, `stored ${JSON.stringify(stored)}`);
        assert.strictEqual(g.isContributor(), false, `stored ${JSON.stringify(stored)}`);
        assert.strictEqual(g.contributorNudgeDue(), false, `stored ${JSON.stringify(stored)}: answered, never asked again`);
    }
    for (const stored of ['', 'maybe', '1', 'enabled']) {
        const g = pageAt(dev.href, dev.answer, stored);
        assert.strictEqual(g.countsAsContributor(), false, `stored ${JSON.stringify(stored)}`);
        assert.strictEqual(g.contributorNudgeDue(), true, `stored ${JSON.stringify(stored)}: no answer — asked`);
    }
});

done();
