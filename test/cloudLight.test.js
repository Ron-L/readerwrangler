// Unit tests for the cloud light (uiHelpers.js cloudLight, 7.40.0) — run: node test/cloudLight.test.js
// tags: relay, sync, words, tier 1
// covers: uiHelpers.js
//
// TODO #044 "Restore from Cloud Sync", its status light (Ron, 2026-12-24; built small here — Ron, 2026-12-29, "Restore,
// made whole" decided item 5): the bottom bar's Cloud Sync light was red while a change was merely waiting to be sent, and
// its hover said "All changes synced to mobile" — false (the computer's copy goes to the cloud library, read by the phone
// AND by Restore from Cloud Sync). Now: green when every change has reached the cloud library, amber while changes wait
// (or are held after an empty start), red only when sending failed (or the key no longer works), grey for a key not yet
// checked — one reading of the legal states, with true words. (The row of three lights stays in #067.)
const assert = require('assert');
const { cloudLight, CLOUD_LIGHT } = require('../uiHelpers.js');
const { test: t, done } = require('./harness');

console.log('cloudLight');

t('CLIGHT-001', 'every change sent: green, "Every change has reached your cloud library" (never "synced to mobile")', () => {
    const l = cloudLight({ synced: true, errorType: null, held: false });
    assert.deepStrictEqual([l.state, l.colour, l.title], ['synced', 'green', 'Every change has reached your cloud library']);
    for (const s of Object.values(CLOUD_LIGHT)) assert.ok(!/mobile/i.test(s.title), s.title);
});

t('CLIGHT-002', 'a change waiting to be sent: amber (it was red), saying when it goes', () => {
    const l = cloudLight({ synced: false, errorType: null, held: false });
    assert.deepStrictEqual([l.state, l.colour], ['waiting', 'amber']);
    assert.strictEqual(l.title, "Changes are waiting to be sent to your cloud library — they go a minute after your last change, or when you leave this tab");
});

t('CLIGHT-003', 'red only when sending failed — and it stays red while a later change waits, until a send works', () => {
    const l = cloudLight({ synced: false, errorType: 'error', held: false });
    assert.deepStrictEqual([l.state, l.colour], ['failed', 'red']);
    assert.strictEqual(l.title, "Sending to your cloud library didn't work — it's tried again at your next change, or when you leave this tab");
    assert.strictEqual(cloudLight({ synced: false, errorType: 'revoked', held: false }).state, 'revoked');
    assert.strictEqual(cloudLight({ synced: false, errorType: 'revoked', held: false }).colour, 'red');
});

t('CLIGHT-004', 'held after an empty start: amber, saying nothing is sent until the person chooses', () => {
    const l = cloudLight({ synced: false, errorType: null, held: true });
    assert.deepStrictEqual([l.state, l.colour], ['held', 'amber']);
    assert.strictEqual(l.title, "Changes are kept in this browser, not sent, until you choose: bring your cloud library back, or start fresh");
    // nothing changed yet while held: every change (none) has reached it — still true
    assert.strictEqual(cloudLight({ synced: true, errorType: null, held: true }).state, 'synced');
});

t('CLIGHT-005', 'a key loaded but not checked yet: grey; the legal states are exactly six, each with a colour and words', () => {
    assert.deepStrictEqual([cloudLight({ synced: false, errorType: 'unverified', held: false }).state,
                            cloudLight({ synced: false, errorType: 'unverified', held: false }).colour], ['unverified', 'neutral']);
    assert.deepStrictEqual(Object.keys(CLOUD_LIGHT).sort(), ['failed', 'held', 'revoked', 'synced', 'unverified', 'waiting']);
    for (const [k, s] of Object.entries(CLOUD_LIGHT)) {
        assert.ok(['green', 'amber', 'red', 'neutral'].includes(s.colour), k);
        assert.ok(typeof s.title === 'string' && s.title.length > 10, k);
    }
});

done();
