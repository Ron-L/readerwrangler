// copy-rules.js — the rules every copy of ReaderWrangler shares, as plain functions (TODO "The code set decides the cloud
// server, the bookmarklets and the look — not contributor mode", id 20261231-1640; Ron, 2026-12-31: ONE routine decides
// the cloud server from the code set, and the usage counts' label reads the very same code set, so the two can never
// disagree).
//
// Loaded by every page (after codeset.js, before environment.js) AND by the bookmarklet's menu on Amazon's page, from its
// own copy's address — so it does nothing when it loads: function declarations only (no const / let at the top: a page
// that already has them may load it again), nothing touching the page. environment.js, which changes a page's title and
// icons, must never run on Amazon's page; this file may. Tested by test/copyRules.test.js (COPYRULES-001–008).
//
//   cloudServerFor(codeSet)        — the cloud server a copy of that code set talks to: the dev cloud server for 'dev';
//                                    nothing (undefined) for 'prod' — relay-client.js keeps production's own address as
//                                    its default. THE ONE PLACE the dev server's address is written (COPYRULES-003).
//   codeSetOfBookmarklet(target)   — a bookmarklet's code set, from its link's target, read on each click (never stored):
//                                    PROD → 'prod'; DEV and LOCAL → 'dev' (LOCAL = your folder's code, not yet pushed,
//                                    talking to the dev cloud server). An old bookmarklet with no target is PROD.
//   countLabel(codeSet, contributor) — the label in front of every usage count (TODO "Every count says who and which
//                                    copy", id 20261230-1925; Ron, 2026-12-31): who x which code set —
//                                    'prod-' / 'dev-' for a real person, 'contributor-prod-' / 'contributor-dev-' for a
//                                    contributor (the readerwrangler-contributor flag, passed in as true). Read as
//                                    cloudServerFor reads the code set: only 'dev' is dev, anything else production — so a
//                                    count's label and its copy's cloud server can never disagree. (A script run on
//                                    Amazon's page without the menu labels its counts 'unlabeled-' itself; the relay
//                                    worker labels its own 'prod-' / 'dev-' by which server it is — it can't know who.)
//   sendCount(label, name)         — one usage count, sent to the counter: label + name ("prod-menu-first-open"). THE ONE
//                                    PLACE a count's address is built, besides the relay worker's own and the fetchers'
//                                    one 'unlabeled-' fallback (test/test_counted_events.py EVENTS-003). Best-effort: a
//                                    count that can't be sent is skipped, never thrown.
//   switchValue(text)              — A RULE (Ron, 2027-01-01: "we should do this as a rule"): anything a person or
//                                    contributor might set by hand — an address switch (?contributor=true), or a value
//                                    typed into Local storage — takes a wide range of words, read HERE into true / false:
//                                    true, on, set, yes → true; false, off, reset, no → false; any case, spaces trimmed;
//                                    anything else, or nothing → undefined (changes nothing). Stored values are written
//                                    'true' / 'false' (an older 'on' still reads as true: it is one of the words).
//   switchWordLists()              — those words, the one table ({ on: [...], off: [...] }); switchWords() — the same, in
//                                    one sentence for the console when a switch gets a word it doesn't know.
// (The page's own code set is environment.js's codeSet(); who, countsAsContributor().)

function cloudServerFor(codeSet) {
    return codeSet === 'dev' ? 'https://readerwrangler-relay-dev.readerwrangler.workers.dev' : undefined;
}

function codeSetOfBookmarklet(target) {
    return target === 'DEV' || target === 'LOCAL' ? 'dev' : 'prod';
}

function countLabel(codeSet, contributor) {
    return (contributor === true ? 'contributor-' : '') + (codeSet === 'dev' ? 'dev-' : 'prod-');
}

function sendCount(label, name) {
    try { new Image().src = 'https://readerwrangler.goatcounter.com/count?p=/event/' + label + name; }
    catch (e) { /* counts are best-effort */ }
}

function switchWordLists() {
    return { on: ['true', 'on', 'set', 'yes'], off: ['false', 'off', 'reset', 'no'] };
}

function switchValue(text) {
    if (text === true || text === false) return text;
    if (typeof text !== 'string') return undefined;
    var word = text.trim().toLowerCase();
    var lists = switchWordLists();
    if (lists.on.indexOf(word) >= 0) return true;
    if (lists.off.indexOf(word) >= 0) return false;
    return undefined;
}

function switchWords() {
    var lists = switchWordLists();
    var say = function (words) { return words.slice(0, -1).join(', ') + ' or ' + words[words.length - 1]; };
    return say(lists.on) + ' to turn it on; ' + say(lists.off) + ' to turn it off';
}
