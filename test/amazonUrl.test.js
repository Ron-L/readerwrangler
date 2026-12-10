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
// 7.35.0-alpha.2 (Ron's verdict on review-queue Q-051, 2026-12-09: "Keep on share and copy") - a link the person SHARES
// or COPIES to send to someone else keeps the tag even in a browser where it's off: a friend who buys through it is a
// real referral. getAmazonShareUrl builds those, on the same one builder; links the person opens stay getAmazonUrl
// (AMAZON-006, AMAZON-007).
// The page's answer is a stand-in here (the function asks for it by its page name when it runs). The real answer, on a
// real page, is tested in test/ui/test_affiliate_tag.py.
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const { test: t, done } = require('./harness');
const { getAmazonUrl, getAmazonShareUrl } = require('../uiHelpers.js');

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
// address appear only in uiHelpers.js, and there "?tag=" once — getAmazonUrl and getAmazonShareUrl share one builder.
// The book links themselves are all calls to those two (readerwrangler.js — book details, the book list's link column,
// Open in Amazon, Share, Email to a Friend, Copy Amazon Link(s); mobile.js — the phone's book details).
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

t('AMAZON-006', 'a link to SHARE or COPY keeps the tag even where the page says leave it off — a friend\'s purchase is a real referral; the link to OPEN stays plain there', () => {
    const TAGGED = `https://www.amazon.com/dp/${ASIN}?tag=readerwrangler-20`;
    assert.strictEqual(getAmazonShareUrl(ASIN), TAGGED, 'no answer from the page');
    for (const off of [false, true]) {
        global.isAffiliateTagOff = () => off;
        try {
            assert.strictEqual(getAmazonShareUrl(ASIN), TAGGED, `the page says off = ${off}`);
            assert.strictEqual(getAmazonUrl(ASIN), off ? `https://www.amazon.com/dp/${ASIN}` : TAGGED, `opened, off = ${off}`);
        } finally { delete global.isAffiliateTagOff; }
    }
});

// Which builder each Amazon link uses, read from the apps themselves: a link the person OPENS is an href or a
// window.open — getAmazonUrl; every other use of a book's Amazon link (Share, Email to a Friend, Copy Amazon Link,
// the right-click Copy Amazon Links) goes to someone else — getAmazonShareUrl. So a new Share or Copy that reaches for
// getAmazonUrl fails here.
t('AMAZON-007', 'the apps: every getAmazonUrl is a link the person opens; Share, Email to a Friend and both Copy Amazon Link(s) use getAmazonShareUrl', () => {
    const wrong = [];
    for (const f of ['readerwrangler.js', 'mobile.js']) {
        const text = fs.readFileSync(path.join(ROOT, f), 'utf8');
        text.split('\n').forEach((line, i) => {
            if (/^\s*\/\//.test(line)) return;
            if (/getAmazonUrl\(/.test(line) && !/(href=\{getAmazonUrl\(|window\.open\(getAmazonUrl\()/.test(line)) {
                wrong.push(`${f}:${i + 1}: ${line.trim().slice(0, 120)}`);
            }
            if (/getAmazonShareUrl\(/.test(line) && /(href=\{|window\.open\()/.test(line)) {
                wrong.push(`${f}:${i + 1} (opens with the share link): ${line.trim().slice(0, 120)}`);
            }
        });
    }
    assert.deepStrictEqual(wrong, [], 'an Amazon link used the wrong builder');
    const desk = fs.readFileSync(path.join(ROOT, 'readerwrangler.js'), 'utf8');
    const share = desk.slice(desk.indexOf('const getShareData = '), desk.indexOf('const openShareEmail = '));
    assert.ok(share.length > 0, 'getShareData (Share and Email to a Friend) not found');
    assert.strictEqual((share.match(/getAmazonShareUrl\(/g) || []).length, 3, 'Share for one book and for several: the link in the message');
    const copies = desk.split('\n').filter(l => /copyText\(/.test(l) && /getAmazon/.test(l));
    assert.strictEqual(copies.length, 2, `the two Copy Amazon Link(s) sites: ${copies.join(' | ')}`);
    assert.ok(copies.every(l => /getAmazonShareUrl\(/.test(l)), copies.join(' | '));
});

done();
