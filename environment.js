// environment.js — which copy of ReaderWrangler this page is, and the look that tells the copies apart (7.39.0, the logo
// task — TODO id 20261228-2010; plan docs/design/plans/sprint-16/plan-logo.md, its decided box: Ron, 2026-12-29).
//
// Loaded at the top of EVERY page's head (the same block on all seven — test/test_icons.py ICON-007), so it runs before
// the browser fetches an icon or the install file: it swaps the icon links, the install file (manifest), the phone's
// title-bar colour, the home-screen name and the tab title for the copy this is. Production is what the HTML says
// already — with scripts off, or this file not downloaded, a page is plain production.
//
// THE environment answers (contributor mode — spec in TODO.md, Ron 2026-10-06; moved here from readerwrangler.html in
// 7.39.0 so every page can ask them). Defined ONCE, before any app code loads (desktop app, mobile.js, storage.js all run
// after this); everything else ASKS these — nothing re-reads the address bar or the flag.
// TWO QUESTIONS, each answered once (TODO "The code set decides the cloud server, the bookmarklets and the look — not
// contributor mode", id 20261231-1640; Ron, 2026-12-31 — until then contributor mode answered both on a local server):
//   WHICH CODE SET — prod or dev — decides the cloud server (copy-rules.js cloudServerFor), the bookmarklets on offer and
//     the look. readerwrangler.com → prod; the dev site → dev; a local server → what serve.py answered in codeset.js (dev
//     when the folder has a remote for the readerwranglerdev repo — a contributor's code is always some version of dev;
//     prod for a private user's copy, which has only the readerwrangler repo, and when nothing answered).
//   WHO — contributor or not — is ONLY the readerwrangler-contributor flag in this site's Local storage, set by
//     ?contributor=true / =false in the address (TODO "Every count says who and which copy", id 20261230-1925; Ron,
//     2026-12-31) — saved on EVERY site now. Everywhere it labels the usage counts (copy-rules.js countLabel); on a local
//     server it also turns on the developer aids (the self-check pop-ups, the console warning, the error banner) and lets
//     the test query parameters run — never elsewhere (a test one wrote over Ron's folders on 2026-12-27).
//     THREE states (Ron, 2027-01-01): 'true' (set), 'false' (asked and answered, or turned off — never asked again), no
//     note (never asked). Read through copy-rules.js switchValue (the rule: a value a contributor might type by hand takes
//     true/on/set/yes and false/off/reset/no, any case — an older 'on' note reads as set), written 'true' / 'false'.
//   isLocalServer()       — this PC or a phone on the home network hitting it (localhost / 127.0.0.1 / 10.x / 192.168.x)
//   isDevSite()           — the readerwranglerdev GitHub Pages site
//   codeSet()             — 'dev' | 'prod', as above
//   bookmarkletsOffered() — the copies whose bookmarklets Relay Setup offers: a dev folder all three (LOCAL, DEV, PROD),
//                           the dev site DEV, readerwrangler.com and a private user's copy PROD
//   savedSwitch(key)      — a value saved in this site's Local storage, read by switchValue: true | false | undefined
//                           (no note, a word it doesn't know, or storage refused). Also readerwrangler.html's
//                           isAffiliateTagOff.
//   countsAsContributor() — the flag set, on THIS site (any site): the usage counts say "contributor-"
//   isContributor()       — local server AND the flag set (always false elsewhere): the developer aids and the test query parameters.
//                           The affiliate tag is left off by the dev code set OR this (readerwrangler.html
//                           isAffiliateTagOff — Ron, 2026-12-31)
//   contributorNudgeDue() — the nudge (Ron, 2026-12-31: "Option 1 please"): a local copy of the dev code — where a
//                           contributor goes first in a new browser — with no answer in this browser (no note, or one
//                           that says none of switchValue's words), asks once (readerwrangler.js, the strip under the
//                           menus; the bookmarklet's menu asks on Amazon's page)
//   answerContributorNudge(isMe) — its answer, kept in the SAME note: [Set flag] 'true', [Not me] 'false'
// (The query parameter that sets the contributor flag — ?contributor=true / =false — is applied by the app page,
// readerwrangler.html, through copy-rules.js applyQueryParameters.
// isTestingTraffic() went in 7.41.0: the counts' label is copy-rules.js countLabel(codeSet(), countsAsContributor()).)
const CONTRIBUTOR_KEY = 'readerwrangler-contributor';
function isLocalServer() { var h = location.hostname; return h === 'localhost' || h === '127.0.0.1' || /^(10|192\.168)\./.test(h); }
function isDevSite() { return location.hostname === 'ron-l.github.io' && location.pathname.indexOf('/readerwranglerdev') === 0; }
function codeSet() {
    if (isDevSite()) return 'dev';
    if (!isLocalServer()) return 'prod';
    return window._RW_CODESET === 'dev' ? 'dev' : 'prod';     // serve.py's answer (codeset.js); none → production
}
function bookmarkletsOffered() {
    if (isLocalServer() && codeSet() === 'dev') return ['LOCAL', 'DEV', 'PROD'];
    return codeSet() === 'dev' ? ['DEV'] : ['PROD'];
}
function savedSwitch(key) {
    try { return switchValue(localStorage.getItem(key)); } catch (e) { return undefined; }
}
function countsAsContributor() { return savedSwitch(CONTRIBUTOR_KEY) === true; }
function isContributor() { return isLocalServer() && countsAsContributor(); }
function contributorNudgeDue() {
    if (!isLocalServer() || codeSet() !== 'dev') return false;
    try { localStorage.getItem(CONTRIBUTOR_KEY); } catch (e) { return false; }   // can't keep an answer: never ask
    return savedSwitch(CONTRIBUTOR_KEY) === undefined;
}
function answerContributorNudge(isMe) {
    try { localStorage.setItem(CONTRIBUTOR_KEY, isMe ? 'true' : 'false'); } catch (e) { /* not kept: asked again next time */ }
}

// THE four looks (decided item 6). tools/logo/make_icons.py reads this same table — keep it plain JSON between the two
// marker comments — to draw each look's icons and write its install file, so an icon, an install file and a page can't
// disagree. Per look: its icon folder (icons/<folder>/), its install file, the name under the home-screen icon, the
// tab-title prefix, the title-bar colour (pale blue / light peach), the app's id (production and the dev site keep the
// ids their installs have today; the two local apps share one address, so they get two ids — two apps, never one whose
// icon flips with the contributor switch), whether it is one of the two dev looks ("dev": an orange frame on the icon,
// an orange line under the app's header, its mark in orange), the banner's word, and the header's mark.
var ENVIRONMENT_LOOKS = /* LOOKS-BEGIN */ {
    "prod":      { "folder": "",          "manifest": "manifest.json",           "appName": "ReaderWrangler", "tabPrefix": "",             "titleBar": "#dbeafe", "appId": "/readerwrangler.html",                   "dev": false, "banner": null,    "chip": null },
    "dev":       { "folder": "dev",       "manifest": "manifest-dev.json",       "appName": "RW DEV",         "tabPrefix": "DEV · ",       "titleBar": "#ffedd5", "appId": "/readerwranglerdev/readerwrangler.html", "dev": true,  "banner": "DEV",   "chip": "DEV" },
    "local":     { "folder": "local",     "manifest": "manifest-local.json",     "appName": "RW LOCAL",       "tabPrefix": "LOCAL · ",     "titleBar": "#dbeafe", "appId": "/readerwrangler.html",                   "dev": false, "banner": "LOCAL", "chip": "LOCAL" },
    "dev-local": { "folder": "dev-local", "manifest": "manifest-dev-local.json", "appName": "RW DEV LOCAL",   "tabPrefix": "DEV LOCAL · ", "titleBar": "#ffedd5", "appId": "/readerwrangler.html?dev-local",         "dev": true,  "banner": "LOCAL", "chip": "DEV LOCAL" }
} /* LOOKS-END */;
// The looks' own colours: the dev looks' orange (frame, DEV banner, the header's line and mark) and the LOCAL banner's
// yellow. Read by make_icons.py too.
var ENVIRONMENT_COLOURS = /* COLOURS-BEGIN */ { "orange": "#ea580c", "yellow": "#facc15" } /* COLOURS-END */;

// Which look this page wears: the table's entry, with its own name added (look.name: 'prod' | 'dev' | 'local' |
// 'dev-local'). Two axes, both the code set's and the address's — never the contributor flag (2026-12-31): Dev vs Prod
// (the orange) and Local vs not (LOCAL). A dev folder's copy is the dev look at home; a private user's is LOCAL, not dev.
// The one exception, the header's mark (Ron, 2026-12-31): a dev folder's copy says "DEV LOCAL", and "DEV LOCAL ·
// CONTRIBUTOR" when the contributor flag is set there — the computer's header and the phone's chip both read look.chip.
function environmentLook() {
    var name = isDevSite() ? 'dev' : !isLocalServer() ? 'prod' : codeSet() === 'dev' ? 'dev-local' : 'local';
    var look = { name: name };
    for (var k in ENVIRONMENT_LOOKS[name]) look[k] = ENVIRONMENT_LOOKS[name][k];
    if (name === 'dev-local' && isContributor()) look.chip += ' · CONTRIBUTOR';
    return look;
}

// A tab title with this look's prefix ("DEV · ReaderWrangler") — any other look's prefix taken off first, so it can be
// asked again after the contributor switch, and by the app when it sets its own title.
function environmentTitle(title) {
    for (var k in ENVIRONMENT_LOOKS) {
        var p = ENVIRONMENT_LOOKS[k].tabPrefix;
        if (p && title.indexOf(p) === 0) { title = title.slice(p.length); break; }
    }
    return environmentLook().tabPrefix + title;
}

// Put this look on the page: each icon link's address moves from icons/ to the look's folder (its ?v= kept), the
// install file is the look's, and the title-bar colour, the home-screen name and the tab title follow. The production
// addresses the HTML wrote are kept on each link, so calling it again (after the contributor switch) starts from them.
function applyEnvironmentLook() {
    var look = environmentLook();
    var links = document.querySelectorAll('link[rel~="icon"], link[rel="apple-touch-icon"], link[rel="manifest"]');
    for (var i = 0; i < links.length; i++) {
        var link = links[i];
        if (!link.hasAttribute('data-production-href')) link.setAttribute('data-production-href', link.getAttribute('href'));
        var href = link.rel === 'manifest' ? look.manifest
            : link.getAttribute('data-production-href').replace(/^icons\//, 'icons/' + (look.folder ? look.folder + '/' : ''));
        if (link.getAttribute('href') !== href) link.setAttribute('href', href);
    }
    var bar = document.querySelector('meta[name="theme-color"]');
    if (bar) bar.setAttribute('content', look.titleBar);
    var homeName = document.querySelector('meta[name="apple-mobile-web-app-title"]');
    if (homeName) homeName.setAttribute('content', look.appName);
    document.title = environmentTitle(document.title);
}
applyEnvironmentLook();
