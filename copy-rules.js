// copy-rules.js — the rules every copy of ReaderWrangler shares, as plain functions (TODO "The code set decides the cloud
// server, the bookmarklets and the look — not contributor mode", id 20261231-1640; Ron, 2026-12-31: ONE routine decides
// the cloud server from the code set, and the usage counts' label reads the very same code set, so the two can never
// disagree).
//
// Loaded by every page (after codeset.js, before environment.js) AND by the bookmarklet's menu on Amazon's page, from its
// own copy's address — so it does nothing when it loads: function declarations only (no const / let at the top: a page
// that already has them may load it again), nothing touching the page. environment.js, which changes a page's title and
// icons, must never run on Amazon's page; this file may. Tested by test/copyRules.test.js (COPYRULES-001–004).
//
//   cloudServerFor(codeSet)        — the cloud server a copy of that code set talks to: the dev cloud server for 'dev';
//                                    nothing (undefined) for 'prod' — relay-client.js keeps production's own address as
//                                    its default. THE ONE PLACE the dev server's address is written (COPYRULES-003).
//   codeSetOfBookmarklet(target)   — a bookmarklet's code set, from its link's target, read on each click (never stored):
//                                    PROD → 'prod'; DEV and LOCAL → 'dev' (LOCAL = your folder's code, not yet pushed,
//                                    talking to the dev cloud server). An old bookmarklet with no target is PROD.
// (The page's own code set is environment.js's codeSet(); the next task adds the counts' label here.)

function cloudServerFor(codeSet) {
    return codeSet === 'dev' ? 'https://readerwrangler-relay-dev.readerwrangler.workers.dev' : undefined;
}

function codeSetOfBookmarklet(target) {
    return target === 'DEV' || target === 'LOCAL' ? 'dev' : 'prod';
}
