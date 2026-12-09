// Unit tests for THE link to a book on Amazon (uiHelpers.js getAmazonUrl, 7.35.0) — run: node test/amazonUrl.test.js
// tags: amazon, links, share, phone, tier 1
// covers: uiHelpers.js, readerwrangler.js, mobile.js, readerwrangler.html
//
// TODO "Switch the affiliate tag to readerwrangler-20" (20261021-1401a) and "Leave the affiliate tag off Amazon links on
// the test rig" (20261021-1401), built together (Ron, 2026-12-07: "Do with each other"):
//   - the app's own tracking ID, readerwrangler-20 (was rclewent-20, which stays on Ron's articles);
//   - the tag left off where the page's one answer, isAffiliateTagOff() (readerwrangler.html), says so: testing traffic
//     (contributor mode or the dev site) and any browser where the owner turned on remove_affiliate_tag — so his own
//     clicks and purchases never go through the tag;
//   - ONE place builds the link: desktop, phone and Share all call getAmazonUrl (AMAZON-005 holds it).
// The page's answer is a stand-in here (the function asks for it by its page name when it runs). The real answer, on a
// real page, is tested in test/ui/test_affiliate_tag.py.
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const { test: t, done } = require('./harness');
const { getAmazonUrl } = require('../uiHelpers.js');

const ROOT = path.resolve(__dirname, '..');
const ASIN = 'B001ODEQ7A';

console.log('getAmazonUrl');

t('AMAZON-001', 'production (the page says the tag stays on) → the book\'s page with the app\'s own tag, readerwrangler-20', () => {
    global.isAffiliateTagOff = () => false;
    try {
        assert.strictEqual(getAmazonUrl(ASIN), `https://www.amazon.com/dp/${ASIN}?tag=readerwrangler-20`);
    } finally { delete global.isAffiliateTagOff; }
});

t('AMAZON-002', 'no answer from the page (a page or test that doesn\'t define it) → production behavior, tag on', () => {
    assert.strictEqual(typeof global.isAffiliateTagOff, 'undefined');
    assert.strictEqual(getAmazonUrl(ASIN), `https://www.amazon.com/dp/${ASIN}?tag=readerwrangler-20`);
});

t('AMAZON-003', 'the page says leave it off (testing, or the owner\'s own browser) → the plain book page, no tag at all', () => {
    global.isAffiliateTagOff = () => true;
    try {
        assert.strictEqual(getAmazonUrl(ASIN), `https://www.amazon.com/dp/${ASIN}`);
    } finally { delete global.isAffiliateTagOff; }
});

t('AMAZON-004', 'asked at every link, not once at load — the switch turned on or off takes effect on the next link', () => {
    let off = false;
    global.isAffiliateTagOff = () => off;
    try {
        assert.match(getAmazonUrl(ASIN), /\?tag=readerwrangler-20$/);
        off = true;
        assert.doesNotMatch(getAmazonUrl(ASIN), /tag=/);
        off = false;
        assert.match(getAmazonUrl(ASIN), /\?tag=readerwrangler-20$/);
    } finally { delete global.isAffiliateTagOff; }
});

// ONE place (Law 22): every shipped script and page is read; the tag, the old tag and a hand-built "tag=" on an Amazon
// address appear only in uiHelpers.js. The book links themselves are all getAmazonUrl calls (readerwrangler.js — book
// details, the book list's link column, Share, Copy Amazon Link; mobile.js — the phone's book details).
t('AMAZON-005', 'nothing but uiHelpers.js builds a tagged Amazon link — not the desktop, the phone, Share or a page', () => {
    const files = execFileSync('git', ['ls-files', '--', '*.js', '*.html', '*.mjs'], { cwd: ROOT, encoding: 'utf8' })
        .split('\n').map(s => s.trim()).filter(Boolean)
        .filter(f => !/^(test|dist|docs|post-mortems|tools|node_modules|pytools)\//.test(f));
    assert.ok(files.includes('uiHelpers.js') && files.includes('mobile.js') && files.includes('readerwrangler.js'),
        'the file list is wrong — the apps aren\'t in it');
    const found = [];
    for (const f of files) {
        if (f === 'uiHelpers.js') continue;
        const text = fs.readFileSync(path.join(ROOT, f), 'utf8');
        text.split('\n').forEach((line, i) => {
            if (/AMAZON_AFFILIATE_TAG|rclewent-20|readerwrangler-20\b/.test(line)
                || (/amazon\.[a-z.]+\//i.test(line) && /[?&]tag=/.test(line))) found.push(`${f}:${i + 1}: ${line.trim().slice(0, 120)}`);
        });
    }
    assert.deepStrictEqual(found, [], 'a tagged Amazon link built outside getAmazonUrl');
    const helpers = fs.readFileSync(path.join(ROOT, 'uiHelpers.js'), 'utf8');
    assert.strictEqual((helpers.match(/\?tag=/g) || []).length, 1, 'uiHelpers.js adds the tag in more than one place');
    assert.ok(!/rclewent-20/.test(helpers), 'the old tag is still in uiHelpers.js');
});

done();
