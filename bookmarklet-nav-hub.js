// ReaderWrangler Bookmarklet Navigation Hub
// Universal navigator and data fetcher dialog
//
// ARCHITECTURE: Three-Environment Testing - See docs/design/ARCHITECTURE.md (Three-Environment Testing section)
//
// This script creates a navigation dialog when invoked by a bookmarklet.
// The TARGET_ENV is injected by the bookmarklet via window._READERWRANGLER_TARGET_ENV
// before this script loads.
//
// Expected values for window._READERWRANGLER_TARGET_ENV:
// 'LOCAL' → localhost:8000 (for local development)
// 'DEV'   → ron-l.github.io/readerwranglerdev (for testing on GitHub Pages)
// 'PROD'  → readerwrangler.com or ron-l.github.io/readerwrangler (for production)

(function() {
    'use strict';

    const NAV_HUB_VERSION = 'v2.5.0'; // v2.5.0 - every count says who and which copy (TODO 20261230-1925, Ron 2026-12-31): the menu's and the fetchers' counts all go through ONE counting function here (rwCount → copy-rules.js countLabel(codeSetOfBookmarklet(target), the contributor flag in this site's storage)); ?contributor=true / false (or any switch word — copy-rules.js switchValue, 2027-01-01) in an Amazon page's address is moved into amazon.com's storage as 'true' / 'false' and taken out of the address; a LOCAL or DEV menu asks once about a missing flag; the cloud server from ONE routine, copy-rules.js (cloudServerFor(codeSetOfBookmarklet(target))), loaded from the bookmarklet's own copy — the app and the phone view ask the same (TODO 20261231-1640, Ron 2026-12-31); the fetchers wait for the answer, and if it never loads no fetcher starts (the load-failure box, with Retry; said in the console; nothing sent); v2.4.1 -a page is ReaderWrangler only at one of its own copies' ADDRESSES (readerwrangler.com, the dev site, localhost:8000): the marker alone proved nothing — any site could carry it and define the receiving function, and a click there handed it the Cloud Sync Key (review, 2026-12-29); the key goes only to the bookmarklet's own copy; v2.4.0 - the key comes back first (TODO #044 item 7): clicked on a ReaderWrangler page that has no Cloud Sync Key, it hands its key to the app (which asks before keeping it) and shows no menu; a bookmarklet of another copy says so and hands nothing; on ReaderWrangler it leaves the page's own cloud server alone; v2.3.1 - "How It Works" (was "Help & Tutorials" — there are no videos to watch); v2.3.0 - opened on ReaderWrangler itself: a notice pointing to its own menus, Launch App greyed out, an Import them button when books are waiting; v2.2.3 -the menu's first opening in a browser counted once; v2.2.2 - a PROD run clears a DEV run's dev-server note; the server named every run; DEV/LOCAL badge; v2.2.1 - production scripts always load from readerwrangler.com (was GitHub's address); v2.2.0 - author pages recognized on every tab (All Books / About drop the name from the address); v2.1.0 - logo (with emoji fallback) replaces the 📚 header; v2.1.1 - block+margin-auto centering (host pages that make img display:block — e.g. the app's own Tailwind preflight — defeated text-align)

    // Read TARGET_ENV from window (injected by bookmarklet)
    // Default to 'PROD' for backwards compatibility with old bookmarklets
    const TARGET_ENV = window._READERWRANGLER_TARGET_ENV || 'PROD';

    // Prevent duplicate modals from rapid clicks on slow machines
    const DIALOG_ID = 'readerwrangler-nav-dialog';
    if (document.getElementById(DIALOG_ID)) {
        console.log('📚 ReaderWrangler: Navigator dialog already open');
        return;
    }

    const currentUrl = window.location.href;

    // Where the scripts this menu loads come from. v2.2.1 (2026-11-29, outside review 2 item 18): PROD is always the
    // domain — it used GitHub's own address (ron-l.github.io/readerwrangler/, from before the domain existed) unless the
    // page was already on readerwrangler.com, so every click on Amazon fetched through GitHub's redirect and a host
    // move would have broken it. DEV has no domain of its own. (v2.4.1 - one table: the copies' addresses are also how a
    // page is known to be ReaderWrangler, below.)
    const COPY_ADDRESSES = { LOCAL: 'http://localhost:8000/', DEV: 'https://ron-l.github.io/readerwranglerdev/',
                             PROD: 'https://readerwrangler.com/' };
    const finalBaseUrl = TARGET_ENV === 'LOCAL' || TARGET_ENV === 'DEV' ? COPY_ADDRESSES[TARGET_ENV] : COPY_ADDRESSES.PROD;

    // v2.3.0 (Ron, 2026-12-04: "I, who know better, go for the bookmarklet again" after a fetch) - opened on ReaderWrangler
    // itself: the app's page says so in a marker of its own (readerwrangler.html). v2.4.1 (review, 2026-12-29 — the marker
    // alone proves nothing: any site can carry it) - and only at one of ReaderWrangler's own addresses. This bookmarklet's
    // own copy (onOwnCopy) is the only page its key may be handed to; another copy (onOtherCopy) is told it isn't; a page
    // with the marker anywhere else is any page.
    const hasAppMarker = !!document.querySelector('meta[name="readerwrangler-page"][content="app"]');
    const onOwnCopy = hasAppMarker && currentUrl.indexOf(finalBaseUrl) === 0;
    const onOtherCopy = hasAppMarker && !onOwnCopy
        && Object.keys(COPY_ADDRESSES).some(env => currentUrl.indexOf(COPY_ADDRESSES[env]) === 0);
    const onAppPage = onOwnCopy || onOtherCopy;

    // Cache-busting for non-PROD environments (developers get fresh code)
    const IS_DEV_MODE = TARGET_ENV !== 'PROD';

    // v1.9.0 - Non-PROD bookmarklets talk to the DEV relay worker (isolated KV namespace),
    // so fetcher testing can never touch production relay data. relay-client.js reads this
    // override before falling back to its built-in production URL.
    // v2.2.2 (Ron, 2026-11-29) - and a PROD run REMOVES that note: it lasts until the page reloads, so a DEV click then
    // a PROD click in one Amazon tab sent production's fetch to the dev server (test/ui/test_nav_hub_env.py).
    // v2.4.0 - ...but never on ReaderWrangler itself: that page already talks to its own cloud library, and the note would
    // move it to another one mid-session (the menu's own fetches don't run there)
    // v2.5.0 - decided by copy-rules.js now: below, after the debug lines (serverDecided).

    // v2.2.2 (Ron's idea, 2026-11-29) - the DEV and LOCAL menus say so in their title (the copies looked identical);
    // production, all users ever see, has none. A fixed table, never the target's own text (it comes from the page).
    const ENV_BADGES = {
        DEV: { text: 'DEV', color: '#1976d2' },      // the colors of those bookmarklets' buttons in the app
        LOCAL: { text: 'LOCAL', color: '#f7931e' },
    };
    const badge = Object.prototype.hasOwnProperty.call(ENV_BADGES, TARGET_ENV) ? ENV_BADGES[TARGET_ENV] : null;
    const ENV_BADGE = badge ? `<span data-rw-env-badge style="display: inline-block; font-size: 12px; color: #fff; ` +
        `background: ${badge.color}; border-radius: 4px; padding: 2px 6px; margin-right: 8px; vertical-align: middle;">` +
        `${badge.text}</span>` : '';

    // v2.5.0 (TODO "Every count says who and which copy", id 20261230-1925; Ron, 2026-12-31) - WHO: only the contributor
    // flag, readerwrangler-contributor, in THIS site's storage (on Amazon's page, amazon.com's — one setting covers every
    // Amazon page). Our code runs here only at the click, so the menu does the switch's moving: ?contributor=true / =false
    // in the page's address is saved there as 'true' / 'false' and taken out of the address — only that, Amazon's own parts
    // kept as they were, no reload. On ReaderWrangler itself the app reads its own switch (readerwrangler.html), so not here.
    // A RULE (Ron, 2027-01-01): the switch, and a note typed into storage by hand, take copy-rules.js switchValue's words
    // (true/on/set/yes, false/off/reset/no, any case) — so both wait for the rules (takeContributorSwitch runs once they're
    // in, below); a word it doesn't know changes nothing and the console says which words it takes. THREE states: 'true'
    // (set), 'false' (answered or turned off — never asked again), no note (never asked).
    const CONTRIBUTOR_KEY = 'readerwrangler-contributor';
    function takeContributorSwitch() {
        const parts = location.search.replace(/^\?/, '').split('&');
        const taken = [];
        let on;
        parts.forEach(part => {
            const eq = part.indexOf('=');
            if ((eq < 0 ? part : part.slice(0, eq)) !== 'contributor') return;
            let word = eq < 0 ? '' : part.slice(eq + 1);
            try { word = decodeURIComponent(word.replace(/\+/g, ' ')); } catch (e) { /* kept as typed */ }
            const value = switchValue(word);
            if (value === undefined) {
                console.warn(`📚 ReaderWrangler: ?contributor=${word} changed nothing - the switch takes ${switchWords()}.`);
                return;
            }
            on = value;
            taken.push(part);
        });
        if (!taken.length) return;
        try { localStorage.setItem(CONTRIBUTOR_KEY, on ? 'true' : 'false'); } catch (e) { /* storage refused: as it was */ }
        const rest = parts.filter(part => part && taken.indexOf(part) < 0);
        try {
            history.replaceState(history.state, '', location.pathname + (rest.length ? '?' + rest.join('&') : '') + location.hash);
        } catch (e) { /* the address stays: harmless */ }
    }
    function contributorFlag() {          // true | false | undefined (no note, a word switchValue doesn't know, no rules)
        try { return typeof switchValue === 'function' ? switchValue(localStorage.getItem(CONTRIBUTOR_KEY)) : undefined; }
        catch (e) { return undefined; }
    }
    function flagUnanswered() {           // the nudge's question: storage readable, and no answer in it
        try { localStorage.getItem(CONTRIBUTOR_KEY); } catch (e) { return false; }
        return contributorFlag() === undefined;
    }
    // THE one counting function for every count sent from here — the menu's own and every fetcher's (each fetcher's rwCount
    // hands its counts to window._RW_COUNT, set below once the rules are in): the label is copy-rules.js's countLabel, from
    // the code set of the bookmarklet clicked (read from its link at this click — never stored, the v2.2.2 lesson) and the
    // flag as it is at each count (so [Set flag] counts at once). Without the rules nothing is sent (no label can be known).
    function rwCount(name) {
        if (typeof countLabel !== 'function' || typeof sendCount !== 'function' || typeof switchValue !== 'function') return;
        sendCount(countLabel(codeSetOfBookmarklet(TARGET_ENV), contributorFlag() === true), name);
    }
    delete window._RW_COUNT;      // a function left by an earlier click in this tab goes first, like the cloud server's note

    // Debug logging
    console.log(`📚 ReaderWrangler Nav Hub ${NAV_HUB_VERSION}`);
    console.log(`   TARGET_ENV: ${TARGET_ENV} (from ${window._READERWRANGLER_TARGET_ENV ? 'bookmarklet' : 'default'})`);
    console.log(`   baseUrl: ${finalBaseUrl}`);
    console.log(`   Cache-busting: ${IS_DEV_MODE}`);

    // v2.5.0 (TODO 20261231-1640; Ron, 2026-12-31: ONE routine decides the cloud server from the code set — the app, the
    // phone view and this menu ask it alike, and the counts' label will read the same code set) - copy-rules.js, loaded
    // from this bookmarklet's own copy: cloudServerFor(codeSetOfBookmarklet(TARGET_ENV)). Any leftover note goes first
    // (v2.2.2's rule). If the rules don't load (or define nothing), the menu can't know which cloud server is its own, and
    // guessing production would send a DEV or LOCAL test fetch where real libraries live (the coordinator's review,
    // 2026-12-31) — so NO fetcher starts, for any bookmarklet (PROD included: one rule, no guessing): its button shows the
    // load-failure box (showNavError, with Retry — which asks for the rules again), the console says why, nothing is sent.
    // On ReaderWrangler itself nothing is loaded or changed (v2.4.0). The server is named in the console on every run
    // (v2.2.2). serverDecided answers true (rules in, server set) or false (no rules); the fetchers wait for it.
    function decideServer() {
        return loadScript('copy-rules.js', 'copy-rules.js').then(() => {
            if (typeof cloudServerFor !== 'function' || typeof codeSetOfBookmarklet !== 'function') {
                throw new Error('copy-rules.js defined no rules');
            }
            const server = cloudServerFor(codeSetOfBookmarklet(TARGET_ENV));
            if (server) window._RW_RELAY_WORKER_URL = server;
            window._RW_COUNT = rwCount;   // the fetchers' counts, labelled by the same code set as this server
            console.log(server ? `   Relay worker: DEV (${server})`
                               : '   Relay worker: PRODUCTION (relay-client.js\'s built-in address)');
            return true;
        }).catch(() => {
            delete window._RW_RELAY_WORKER_URL;
            delete window._RW_COUNT;
            console.warn(`📚 ReaderWrangler: copy-rules.js didn't load from ${finalBaseUrl} — Relay worker: none; without ` +
                         'it this run fetches nothing and sends nothing (which cloud server is its own is unknown)');
            return false;
        });
    }
    let serverDecided;
    if (onAppPage) {
        console.log('   Relay worker: this page\'s own (the menu leaves it as it is)');
        serverDecided = Promise.resolve(true);      // (the app's page has copy-rules.js of its own, for rwCount)
    } else {
        delete window._RW_RELAY_WORKER_URL;
        serverDecided = decideServer();
    }

    // Detect current page type
    const onLibraryPage = currentUrl.includes('amazon.com/yourbooks') ||
                          currentUrl.includes('amazon.com/kindle/library');
    const onCollectionsPage = currentUrl.includes('amazon.com/hz/mycd/digital-console');
    const onProductPage = /\/dp\/|\/gp\/product\/|\/gp\/aw\/d\//.test(currentUrl);
    const onSeriesPage = document.querySelectorAll('.series-childAsin-item').length > 0;
    // v2.2.0 - both author-page addresses: /stores/John-Marrs/author/B00F1CRG9U (Home) and /stores/author/B00F1CRG9U/allbooks
    // (the All Books / About tabs drop the name) — the All Books tab used to leave the button greyed out
    const onAuthorPage = /\/stores\/(?:[^/]+\/)?author\/[A-Z0-9]{10}/i.test(currentUrl);
    const onWishlistPage = onProductPage || onSeriesPage || onAuthorPage;
    // On ReaderWrangler (onAppPage, above), books waiting show as the strip's Import them button (data-waiting-import),
    // which this menu then offers too.
    const appImportButton = onAppPage ? document.querySelector('[data-waiting-import]') : null;

    // v2.4.0 (TODO #044 item 7 "the key comes back first"; plan-restore-whole.md step 6) - a browser that deleted its data
    // took the Cloud Sync Key with it; the bookmarklet still holds it. Clicked on ReaderWrangler, the menu runs inside that
    // page, so it hands the key to the app's one receiving function — which keeps nothing until the person says so (its
    // box: Restore / Just the key / Not now). Its answer: 'asked' (no key there: the app asks — no menu here), 'already'
    // (the page has its key: the usual menu), 'otherSite' (a bookmarklet of another copy — DEV or LOCAL — on this one, or
    // the reverse: said, nothing handed). Never through the address bar.
    // v2.4.1 - only on its OWN copy (its address, not the page's word); on another copy, said without asking the page
    let keyAnswer = onOtherCopy && window._RW_RELAY_CHANNEL ? 'otherSite' : null;
    if (onOwnCopy && window._RW_RELAY_CHANNEL && window.ReaderWranglerApp && typeof window.ReaderWranglerApp.receiveKey === 'function') {
        try {
            keyAnswer = window.ReaderWranglerApp.receiveKey({ channelId: window._RW_RELAY_CHANNEL,
                                                               passphrase: window._RW_RELAY_PASSPHRASE, env: TARGET_ENV });
        } catch (e) { keyAnswer = null; }
        if (keyAnswer === 'asked') {
            console.log('📚 ReaderWrangler: handed the Cloud Sync Key to the app — it asks before keeping it');
            return;
        }
    }

    // Helper: custom error dialog with Retry + Close (replaces native alert for load failures) v1.7.0
    function showNavError(description, onRetry) {
        const d = document.createElement('div');
        d.style.cssText = `
            position: fixed; top: 50%; left: 50%;
            transform: translate(-50%, -50%);
            background: white; border-radius: 12px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            padding: 28px 30px; z-index: 10001;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            max-width: 420px; width: 90%; text-align: center;
            border-top: 4px solid #dc2626;
        `;
        d.innerHTML = `
            <button id="rw-err-close" style="position: absolute; top: 10px; right: 12px;
                background: none; border: none; font-size: 20px; color: #aaa;
                cursor: pointer; line-height: 1; padding: 2px 6px;">&times;</button>
            <div style="font-size: 17px; font-weight: 600; margin-bottom: 10px; color: #dc2626;">Failed to load ${description}</div>
            <div style="font-size: 14px; color: #555; margin-bottom: 20px; line-height: 1.5;">Please check your internet connection and try again.</div>
            <button id="rw-err-retry" style="display: inline-block; background: #4f46e5; color: white; border: none; border-radius: 8px;
                padding: 10px 28px; font-size: 14px; font-weight: 600; cursor: pointer; margin-right: 8px;">Retry</button>
            <button id="rw-err-cancel" style="display: inline-block; background: #f3f4f6; color: #374151; border: none; border-radius: 8px;
                padding: 10px 28px; font-size: 14px; font-weight: 600; cursor: pointer;">Close</button>
        `;
        document.body.appendChild(d);
        d.querySelector('#rw-err-close').onclick = () => d.remove();
        d.querySelector('#rw-err-cancel').onclick = () => d.remove();
        d.querySelector('#rw-err-retry').onclick = () => { d.remove(); onRetry(); };
    }

    // Helper: custom navigation reminder dialog (replaces native alert)
    function showNavReminder(heading, body, onOk) {
        const d = document.createElement('div');
        d.style.cssText = `
            position: fixed; top: 50%; left: 50%;
            transform: translate(-50%, -50%);
            background: white; border-radius: 12px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            padding: 28px 30px; z-index: 10001;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            max-width: 420px; width: 90%; text-align: center;
        `;
        d.innerHTML = `
            <button id="rw-nav-close" style="position: absolute; top: 10px; right: 12px;
                background: none; border: none; font-size: 20px; color: #aaa;
                cursor: pointer; line-height: 1; padding: 2px 6px;">&times;</button>
            <div style="font-size: 17px; font-weight: 600; margin-bottom: 10px;">${heading}</div>
            <div style="font-size: 14px; color: #555; margin-bottom: 20px; line-height: 1.5;">${body}</div>
            <button id="rw-nav-ok" style="background: #4f46e5; color: white; border: none; border-radius: 8px;
                padding: 10px 28px; font-size: 14px; font-weight: 600; cursor: pointer;">OK</button>
        `;
        document.body.appendChild(d);
        d.querySelector('#rw-nav-close').onclick = () => d.remove();
        d.querySelector('#rw-nav-ok').onclick = () => { d.remove(); onOk(); };
    }

    // Create intro dialog
    const dialog = document.createElement('div');
    dialog.id = DIALOG_ID;
    dialog.style.cssText = `
        position: fixed;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        background: white;
        border-radius: 12px;
        box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
        padding: 30px;
        padding-top: 40px;
        z-index: 10000;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        max-width: 550px;
        text-align: center;
    `;

    const buttonStyle = `
        border: none;
        padding: 12px 24px;
        border-radius: 8px;
        font-size: 14px;
        font-weight: bold;
        cursor: pointer;
        margin: 5px;
        transition: all 0.2s;
    `;

    const primaryButtonStyle = buttonStyle + `
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
    `;

    const secondaryButtonStyle = buttonStyle + `
        background: #f8f9fa;
        color: #333;
        border: 1px solid #ddd;
    `;

    const disabledButtonStyle = buttonStyle + `
        background: #e9ecef;
        color: #999;
        border: 1px solid #ddd;
        cursor: not-allowed;
    `;

    // Build universal navigator dialog
    let dialogContent = `
        <button style="
            position: absolute;
            top: 10px;
            right: 10px;
            background: none;
            border: none;
            font-size: 24px;
            color: #999;
            cursor: pointer;
            padding: 5px 10px;
            line-height: 1;
            transition: color 0.2s;
        " onmouseover="this.style.color='#333'" onmouseout="this.style.color='#999'" onclick="this.parentElement.remove()">✕</button>
        <div style="margin-bottom: 15px;"><img src="${finalBaseUrl}icons/logo-transparent.png" alt="" style="width: 48px; height: auto; display: block; margin: 0 auto;" onerror="this.outerHTML='\u{1F4DA}'"></div>
        <div style="font-size: 20px; font-weight: bold; color: #333; margin-bottom: 25px;">
            ${ENV_BADGE}ReaderWrangler
        </div>
    `;

    // v2.5.0 (TODO 20261230-1925, the nudge; Ron's words, 2026-12-31 — GLOSSARY.md) - a LOCAL or DEV bookmarklet is a
    // contributor's first stop on Amazon in a new browser: with no answer saved on amazon.com, the menu asks once. Either
    // answer is kept in the flag's own note ('true' / 'false') and the line goes; the menu stays. The way out first, the
    // main last. Its place is kept here; it's filled once the rules are in (they read the note — below, askAboutFlag).
    const mayAskAboutFlag = !onAppPage && (TARGET_ENV === 'LOCAL' || TARGET_ENV === 'DEV');
    const FLAG_QUESTION = `
            <div data-rw-contributor-ask style="background: #f1f5f9; border-radius: 8px; padding: 10px 14px; margin: -10px 0 18px;
                font-size: 13px; line-height: 1.5; color: #374151; text-align: left;">
                <span data-rw-ask-words>This copy runs development code. Set the contributor mode flag in this browser?</span>
                <div style="text-align: right; margin-top: 6px;">
                    <button id="rwFlagNotMe" style="${secondaryButtonStyle} padding: 6px 14px; font-size: 13px;">Not me</button>
                    <button id="rwFlagSet" style="${secondaryButtonStyle} padding: 6px 14px; font-size: 13px; border-color: #4f46e5; color: #4f46e5;"
                        title="The flag puts &quot;contributor-&quot; in front of the usage counts this browser sends, so we can tell a contributor's use from real users'.">Set flag</button>
                </div>
            </div>
        `;
    if (mayAskAboutFlag) dialogContent += '<div data-rw-ask-place></div>';

    // v2.3.0 - on ReaderWrangler itself: a notice that can't be missed, and the waiting books' button when there are some
    if (onAppPage) {
        dialogContent += `
            <div data-rw-in-app style="background: #fef3c7; border: 2px solid #f59e0b; border-radius: 8px; padding: 12px 16px;
                margin: -10px 0 18px; font-size: 15px; line-height: 1.5; color: #78350f; text-align: left;">
                <strong>You're in ReaderWrangler.</strong> The bookmarklet is for Amazon's pages — here, use ReaderWrangler's
                own menus at the top: <strong>File, View, Tools, Help</strong>.
            </div>
        `;
        // v2.4.0 - a bookmarklet of another copy of ReaderWrangler: its key opens another cloud library, so it isn't given
        if (keyAnswer === 'otherSite') {
            dialogContent += `
                <div data-rw-other-copy style="font-size: 13px; line-height: 1.5; color: #374151; text-align: left; margin: -6px 0 16px;">
                    This bookmarklet belongs to another copy of ReaderWrangler${badge ? ` (${badge.text})` : ''}, so it doesn't
                    give its Cloud Sync Key to this one.
                </div>
            `;
        }
        if (appImportButton) {
            dialogContent += `
                <button id="importWaiting" style="${primaryButtonStyle} width: 100%; margin-bottom: 18px;"
                    title="Bring the books you sent from Amazon into your library">
                    📚 Your books from Amazon are ready — Import them
                </button>
            `;
        }
    }

    // Add context-specific fetcher buttons
    if (onLibraryPage) {
        dialogContent += `
            <button id="runLibrary" style="${primaryButtonStyle} width: 100%; margin-bottom: 10px;"
                title="Download your Kindle library titles and metadata">
                📖 Download Library
            </button>
        `;
    } else {
        dialogContent += `
            <button id="goLibrary" style="${primaryButtonStyle} width: 100%; margin-bottom: 10px;"
                title="Navigate to your Amazon library page to download your library">
                📖 Go to Amazon Library Page
            </button>
        `;
    }

    if (onCollectionsPage) {
        dialogContent += `
            <button id="runCollections" style="${primaryButtonStyle} width: 100%; margin-bottom: 10px;"
                title="Download your collection assignments and read status">
                📚 Download Collections
            </button>
        `;
    } else {
        dialogContent += `
            <button id="goCollections" style="${primaryButtonStyle} width: 100%; margin-bottom: 10px;"
                title="Navigate to the 'Manage Your Content' page to download your collections">
                📚 Go to Amazon Collections Page
            </button>
        `;
    }

    // Add wishlist button - enabled on product/series/author pages
    const wishlistButtonText = onAuthorPage
        ? '⭐ Add Bibliography to Wishlist'
        : onSeriesPage
            ? '⭐ Add Series to Wishlist'
            : onProductPage
                ? '⭐ Add Book to Wishlist'
                : '⭐ Add Book/Series/Bibliography to Wishlist';

    const wishlistTooltip = onAuthorPage
        ? "Add this author's Kindle books to your wishlist — you choose the language first"
        : onSeriesPage
            ? 'Add all unowned books from this series to your wishlist'
            : onProductPage
                ? 'Add this book to your wishlist'
                : 'Navigate to an Amazon book, series, or author page to add to wishlist';

    const wishlistButtonStyle = onWishlistPage ? primaryButtonStyle : disabledButtonStyle;

    dialogContent += `
        <button id="runWishlist" style="${wishlistButtonStyle} width: 100%; margin-bottom: 10px;"
            title="${wishlistTooltip}" ${onWishlistPage ? '' : 'disabled'}>
            ${wishlistButtonText}
        </button>
    `;

    // Add universal navigation buttons
    dialogContent += `
        <button id="launchApp" style="${onAppPage ? disabledButtonStyle : primaryButtonStyle} width: 100%; margin-bottom: 10px;"
            title="${onAppPage ? "You're already in ReaderWrangler" : 'Open ReaderWrangler to organize your books'}"
            ${onAppPage ? 'disabled' : ''}>
            🎯 Launch App
        </button>
        <button id="launchIntro" style="${primaryButtonStyle} width: 100%;"
            title="How ReaderWrangler works, and a Demo Library to try">
            ℹ️ How It Works
        </button>
    `;

    dialog.innerHTML = dialogContent;
    document.body.appendChild(dialog);

    // v2.2.3 (outside review 4 item 10; Ron 2026-12-04) - the menu opened for the FIRST time in this browser is counted,
    // once: an anonymous tally (no book data, no ID), labeled like the app's counts, so tests never look like newcomers.
    // Robots can't click a bookmark, so this is always a person. The "counted" note stays in this page's storage, beside
    // the device ID the Cloud Sync code keeps there (the Security page says so, since 7.33.3).
    // v2.5.0 - through rwCount (who x which code set), so once the rules are in; without them, nothing is sent (and the
    // note isn't left, so a later click counts it). First the contributor switch in the address (the rules read its word),
    // then the count, then the question about a missing flag.
    serverDecided.then(ruled => {
        if (!ruled) return;
        if (!onAppPage) takeContributorSwitch();
        try {
            if (!localStorage.getItem('readerwrangler-menu-counted')) {
                localStorage.setItem('readerwrangler-menu-counted', '1');
                rwCount('menu-first-open');
            }
        } catch (e) { /* statistics are best-effort */ }
        askAboutFlag();
    });

    // v2.5.0 - the nudge: shown in its place when the flag has no answer here; its two answers (the menu stays open)
    function askAboutFlag() {
        const place = dialog.querySelector('[data-rw-ask-place]');
        if (!place || !flagUnanswered()) return;
        place.outerHTML = FLAG_QUESTION;
        dialog.querySelector('#rwFlagSet').onclick = () => answerFlagQuestion(true);
        dialog.querySelector('#rwFlagNotMe').onclick = () => answerFlagQuestion(false);
    }
    function answerFlagQuestion(isMe) {
        try { localStorage.setItem(CONTRIBUTOR_KEY, isMe ? 'true' : 'false'); } catch (e) { /* not kept: asked again next time */ }
        const ask = dialog.querySelector('[data-rw-contributor-ask]');
        if (ask) ask.remove();
    }

    // Helper function to load a single script
    function loadScript(scriptName, description) {
        return new Promise((resolve, reject) => {
            console.log(`📚 ReaderWrangler: Loading ${description}...`);
            const script = document.createElement('script');

            // ARCHITECTURE: Cache-Busting - See docs/design/ARCHITECTURE.md (Cache-Busting section)
            // Cache-busting in dev environments for fresh code
            const cacheBuster = IS_DEV_MODE ? '?v=' + Date.now() : '';
            script.src = finalBaseUrl + scriptName + cacheBuster;

            console.log(`   Loading from: ${script.src}`);
            console.log(`   Cache-busting enabled: ${IS_DEV_MODE}`);

            script.onload = resolve;
            script.onerror = function() {
                console.error(`❌ Failed to load ${scriptName}`);
                reject(new Error(`Failed to load ${scriptName}`));
            };
            document.body.appendChild(script);
        });
    }

    // Relay module names (loaded before fetcher when relay credentials exist)
    const RELAY_MODULES = ['relay-crypto.js', 'relay-compress.js', 'relay-client.js'];
    const hasRelay = !!window._RW_RELAY_CHANNEL;

    if (hasRelay) {
        console.log(`📚 ReaderWrangler: Relay credentials detected (channel: ${window._RW_RELAY_CHANNEL.slice(0, 8)}...)`);
    }

    // Load a fetcher script, prepending relay modules if relay is configured.
    // Graceful degradation: if a relay module fails, skip relay and load fetcher directly.
    function loadFetcher(scriptName, description) {
        dialog.remove();
        // v2.5.0 - never before the server is known, and never without the rules: the load-failure box instead, whose
        // Retry asks for the rules again
        serverDecided.then(ruled => {
            if (ruled) {
                loadFetcherNow(scriptName, description);
            } else {
                showNavError(description, () => {
                    serverDecided = decideServer();
                    loadFetcher(scriptName, description);
                });
            }
        });
    }

    function loadFetcherNow(scriptName, description) {
        if (hasRelay) {
            // Chain: relay-crypto → relay-compress → relay-client → fetcher
            console.log('📚 ReaderWrangler: Loading relay modules before fetcher...');
            let chain = Promise.resolve();
            for (const mod of RELAY_MODULES) {
                chain = chain.then(() => loadScript(mod, mod));
            }
            chain
                .then(() => loadScript(scriptName, description))
                .catch((err) => {
                    console.warn('📚 ReaderWrangler: Relay module failed, loading fetcher without relay:', err.message);
                    // Fetcher will check RWRelay.isConfigured() and fall through to file save
                    loadScript(scriptName, description).catch(() => {
                        showNavError(description, () => loadFetcher(scriptName, description));
                    });
                });
        } else {
            loadScript(scriptName, description).catch(() => {
                showNavError(description, () => loadFetcher(scriptName, description));
            });
        }
    }

    // Event handlers
    const runLibraryBtn = dialog.querySelector('#runLibrary');
    if (runLibraryBtn) {
        runLibraryBtn.onclick = () => loadFetcher('amazon-library-fetcher.js', 'library fetcher');
    }

    const runCollectionsBtn = dialog.querySelector('#runCollections');
    if (runCollectionsBtn) {
        runCollectionsBtn.onclick = () => loadFetcher('amazon-collections-fetcher.js', 'collections fetcher');
    }

    const runWishlistBtn = dialog.querySelector('#runWishlist');
    if (runWishlistBtn && onWishlistPage) {
        if (onAuthorPage) {
            runWishlistBtn.onclick = () => loadFetcher('author-bibliography-fetcher.js', 'bibliography fetcher');
        } else if (onSeriesPage) {
            runWishlistBtn.onclick = () => loadFetcher('series-page-fetcher.js', 'series fetcher');
        } else {
            runWishlistBtn.onclick = () => loadFetcher('amazon-wishlist-fetcher.js', 'wishlist fetcher');
        }
    }

    const goLibraryBtn = dialog.querySelector('#goLibrary');
    if (goLibraryBtn) {
        goLibraryBtn.onclick = () => {
            dialog.remove();
            showNavReminder(
                '📖 Navigating to your Amazon Library Page',
                'Once the page loads, click the bookmarklet in your toolbar to download your books.',
                () => { window.location.href = 'https://www.amazon.com/yourbooks'; }
            );
        };
    }

    const goCollectionsBtn = dialog.querySelector('#goCollections');
    if (goCollectionsBtn) {
        goCollectionsBtn.onclick = () => {
            dialog.remove();
            showNavReminder(
                '📚 Navigating to your Amazon Collections Page',
                'Once the page loads, click the bookmarklet in your toolbar to download your collections.',
                () => { window.location.href = 'https://www.amazon.com/hz/mycd/digital-console/contentlist/booksAll/dateDsc/'; }
            );
        };
    }

    const importWaitingBtn = dialog.querySelector('#importWaiting');
    if (importWaitingBtn) {
        importWaitingBtn.onclick = () => {
            dialog.remove();
            appImportButton.click();   // the app's own Import them — the same import, the same progress window
        };
    }

    const launchAppBtn = dialog.querySelector('#launchApp');
    if (launchAppBtn && !onAppPage) {
        launchAppBtn.onclick = () => {
            dialog.remove();
            window.location.href = finalBaseUrl + 'readerwrangler.html';
        };
    }

    const launchIntroBtn = dialog.querySelector('#launchIntro');
    if (launchIntroBtn) {
        launchIntroBtn.onclick = () => {
            dialog.remove();
            window.location.href = finalBaseUrl + 'tutorials.html';
        };
    }

    // Add version footer to dialog
    const versionFooter = document.createElement('div');
    versionFooter.style.cssText = 'text-align: center; margin-top: 20px; color: #999; font-size: 11px;';
    versionFooter.textContent = NAV_HUB_VERSION;
    dialog.appendChild(versionFooter);

    // Hover effects
    dialog.querySelectorAll('button').forEach(btn => {
        btn.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-2px)';
            this.style.boxShadow = '0 4px 12px rgba(0,0,0,0.15)';
        });
        btn.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
            this.style.boxShadow = 'none';
        });
    });

})();
