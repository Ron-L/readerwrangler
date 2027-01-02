// copy-rules.js — the rules every copy of ReaderWrangler shares, as plain functions (TODO "The code set decides the cloud
// server, the bookmarklets and the look — not contributor mode", id 20261231-1640; Ron, 2026-12-31: ONE routine decides
// the cloud server from the code set, and the usage counts' label reads the very same code set, so the two can never
// disagree).
//
// Loaded by every page (after codeset.js, before environment.js) AND by the bookmarklet's menu on Amazon's page, from its
// own copy's address — so it does nothing when it loads: function declarations only (no const / let at the top: a page
// that already has them may load it again), nothing touching the page at load (applyQueryParameters reads and changes
// the address, and saves, only when a caller calls it). environment.js, which changes a page's title and
// icons, must never run on Amazon's page; this file may. Tested by test/copyRules.test.js (COPYRULES-001–012).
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
//                                    contributor might set by hand — a query parameter (?contributor=true), or a value
//                                    typed into Local storage — takes a wide range of words, read HERE into true / false:
//                                    true, on, set, yes → true; false, off, reset, no → false; any case, spaces trimmed;
//                                    anything else, or nothing → undefined (changes nothing). Stored values are written
//                                    'true' / 'false' (an older 'on' still reads as true: it is one of the words).
//   switchWordLists()              — those words, the one table ({ on: [...], off: [...] }); switchWords() — the same, in
//                                    one sentence for the console when a query parameter or stored value gets a word it
//                                    doesn't know.
//   wordValue(text, values)        — the same reading for a custom word map, { value: [its words] } (e.g. { paged:
//                                    ['paged'], continuous: ['continuous', 'scroll'] }): the value whose list holds the
//                                    word (any case, trimmed), else undefined. switchValue is wordValue on the true/false
//                                    map. (No custom query parameter exists yet — COPYRULES-009 proves the map works.)
//   applyQueryParameters(definitions, page) — ONE routine for every query parameter (Ron, 2027-01-01): the app's
//                                    (readerwrangler.html), the bookmarklet's menu's (?contributor on Amazon's page) and
//                                    the logging kit's (handed in as its settings.applyQueryParameters). Acts only when
//                                    called. For each definition { name, storageKey (none: one start only), values (a
//                                    custom word map; none: true/false), when (optional: false → taken out, not applied —
//                                    asked in order, after the ones before it are saved), onValue(value, def) (optional) }:
//                                    reads ?name= from the address, translates its word, saves it ('true' / 'false', or the
//                                    custom value), and takes every recognized one out of the address with ONE
//                                    history.replaceState — the rest of the address kept exactly, the page's history state
//                                    too. A word it doesn't know changes nothing, stays in the address, and one console
//                                    warning names the words it takes. Returns { name: value } for what it applied (true /
//                                    false, or the custom value). `page` (optional) — { location, history, console,
//                                    storage } — the page's own by default; tests hand in stand-ins.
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

function wordValue(text, values) {
    if (typeof text !== 'string' || !values) return undefined;
    var word = text.trim().toLowerCase();
    for (var key in values) {
        if (Object.prototype.hasOwnProperty.call(values, key) && values[key].indexOf(word) >= 0) return key;
    }
    return undefined;
}

function switchValue(text) {
    if (text === true || text === false) return text;
    var lists = switchWordLists();
    var key = wordValue(text, { true: lists.on, false: lists.off });
    return key === undefined ? undefined : key === 'true';
}

function switchWords() {
    var lists = switchWordLists();
    var say = function (words) { return words.slice(0, -1).join(', ') + ' or ' + words[words.length - 1]; };
    return say(lists.on) + ' to turn it on; ' + say(lists.off) + ' to turn it off';
}

function applyQueryParameters(definitions, page) {
    var o = page || {};
    var search = o.location ? o.location.search : location.search;
    var where = o.location || location;
    var history_ = o.history || (typeof history !== 'undefined' ? history : null);
    var console_ = o.console || (typeof console !== 'undefined' ? console : null);
    var storage = o.storage || null;
    if (!o.storage) { try { storage = localStorage; } catch (e) { storage = null; } }
    var say = function (words) { return words.length > 1 ? words.slice(0, -1).join(', ') + ' or ' + words[words.length - 1] : words[0]; };
    var wordsOf = function (values) {
        var parts = [];
        for (var key in values) if (Object.prototype.hasOwnProperty.call(values, key)) parts.push(say(values[key]) + ' for ' + key);
        return parts.join('; ');
    };
    var decode = function (text) {
        try { return decodeURIComponent(text.replace(/\+/g, ' ')); } catch (e) { return text; }
    };
    var parts = (search || '').replace(/^\?/, '').split('&');
    var taken = [];
    var applied = {};
    (definitions || []).forEach(function (def) {
        var lists = switchWordLists();
        var values = def.values || { true: lists.on, false: lists.off };
        parts.forEach(function (part, i) {
            var eq = part.indexOf('=');
            if (decode(eq < 0 ? part : part.slice(0, eq)) !== def.name) return;
            var word = eq < 0 ? '' : decode(part.slice(eq + 1));
            var key = wordValue(word, values);
            if (key === undefined) {
                try {
                    console_.warn('ReaderWrangler: ?' + def.name + '=' + word + ' changed nothing - this query parameter takes ' +
                                  (def.values ? wordsOf(def.values) : switchWords()) + '.');
                } catch (e) { /* no console */ }
                return;
            }
            taken.push(i);
            if (def.when && !def.when()) return;
            var value = def.values ? key : key === 'true';
            if (def.storageKey) {
                try { storage.setItem(def.storageKey, String(key)); } catch (e) { /* not kept: applies to this page only */ }
            }
            applied[def.name] = value;
            if (def.onValue) {
                try { def.onValue(value, def); } catch (e) { /* the caller's problem */ }
            }
        });
    });
    if (taken.length) {
        var rest = parts.filter(function (part, i) { return part && taken.indexOf(i) < 0; });
        try {
            history_.replaceState(history_.state, '', where.pathname + (rest.length ? '?' + rest.join('&') : '') + where.hash);
        } catch (e) { /* the address stays: harmless */ }
    }
    return applied;
}
