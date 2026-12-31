// codeset.js — which code set this copy runs: "dev" or "prod" (TODO "The code set decides the cloud server, the
// bookmarklets and the look — not contributor mode", id 20261231-1640; Ron, 2026-12-31). Loaded first on every page,
// just before environment.js, whose codeSet() reads the answer.
//
// THIS FILE GIVES NO ANSWER, on purpose: it is what readerwrangler.com and the dev site serve (both repos hold this same
// file), and there the address decides — the dev site runs dev, readerwrangler.com prod. On a local server, serve.py
// answers this address itself with one line, worked out at start-up from the folder's git remotes and printed in its
// window:   window._RW_CODESET = "dev";   (a remote pointing at the readerwranglerdev repo — a contributor's copy)
//      or   window._RW_CODESET = "prod";  (a private user's copy: only the readerwrangler repo)
// Any other local server serves this file as it is: no answer → production, as a self-hoster's copy should be.
// Keep it comments only (test/test_serve.py SERVE-011): nothing here may run, so nothing here can fail.
