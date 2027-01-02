// uiHelpers.js - UI helper functions and constants
// Extracted from readerwrangler.js for reuse by Book Explorer
// v5.0.0-alpha.1

// ===== Storage Keys =====
const STORAGE_KEY = "readerwrangler-state";
// #019 (sprint 16; TODO 20261125-1432) - where a saved organization that couldn't be used is kept aside, byte for byte,
// before the start saves anything (setAsideUnusableOrganization, below). Never read by the app; Reset App clears it with
// everything else — leaving the Demo Library does not.
const ORG_SET_ASIDE_KEY = "readerwrangler-state-set-aside";
const CACHE_KEY = "readerwrangler-enriched-cache";
const SETTINGS_KEY = "readerwrangler-settings";
const STATUS_KEY = "readerwrangler-status";
const FILTERS_KEY = "readerwrangler-filters";
const EXPLORER_KEY = "readerwrangler-explorer"; // v5.0.0 - Explorer view settings
const FOLDERS_KEY = "readerwrangler-folders"; // v5.0.0 - User folder organization
const BOOKLISTS_KEY = "readerwrangler-booklists"; // v6.12.0 - Book Lists (curated, supplemental bookId sets)
const WIZARD_KEY = "readerwrangler-wizard"; // v5.1.0-alpha.23 - Wizard settings
const SEARCH_HISTORY_KEY = "readerwrangler-search-history"; // v5.4.9 - Search history
const THEME_KEY = "readerwrangler-theme"; // v5.5.7 - Theme preference

// 7.33.1 (outside review 4; Ron, 2026-12-02: "all 16 through 1 function") - THE name of the shortcut key people see: ⌘ on
// a Mac, Ctrl elsewhere. The app already accepts both (e.ctrlKey || e.metaKey); only the words were Windows-only.
// keyLabel('Ctrl+Shift+B') → '⌘+Shift+B' on a Mac.
const IS_MAC = /Mac|iPhone|iPad|iPod/i.test((typeof navigator !== 'undefined' && navigator.platform) || '');
function keyLabel(text) { return IS_MAC ? text.replace(/\bCtrl\+/g, '⌘+') : text; }
const RELAY_KEY = "readerwrangler-relay"; // v6.0.0 - Relay credentials (channelId, passphrase)
const RELAY_STATUS_KEY = "readerwrangler-relay-status"; // v6.9.0 - Persisted relay key status ('ok'|'revoked'|null)
const DESKTOP_COVERS_CLEARED_KEY = "readerwrangler-desktop-covers-cleared"; // 7.27.0 - the desktop's old cover copies removed (once)

// ===== Saved settings — THE reader =====
// 7.29.1 (TODO "One safe way to read saved settings…", 20261109-0912; decided Ron, 2026-11-13) - every read of a value
// the apps saved as text in the browser goes through readSaved: the saved value when it reads AND is the right kind,
// else the fallback — quietly, with ONE warning in Diagnostics naming the setting (STORE-13; once per page load, since
// the phone reads its settings on every redraw). Nothing on screen: there is nothing for the person to do, and the next
// save of that setting writes a good copy. Before, each read had its own hand-written guard or none — a damaged phone
// settings note blanked the phone app. A commit check refuses a bare read (git-hooks/check-saved-reads.py).
//   rightKind: a name from SAVED_KINDS. A saved "null" counts as nothing saved.
//   options.onDamaged(problem): for saved DATA, not a setting (the organization) — the caller reports the damage its own
//     way (a critical box), instead of the warning. options.storage: another storage to read (default: localStorage).
// Tests: test/readSaved.test.js (SAVED-).
const SAVED_KINDS = Object.freeze({
    object: (v) => v !== null && typeof v === 'object' && !Array.isArray(v),
    array: (v) => Array.isArray(v),
    string: (v) => typeof v === 'string',
    number: (v) => typeof v === 'number' && Number.isFinite(v),
    boolean: (v) => typeof v === 'boolean',
});
const kindOfValue = (v) => (Array.isArray(v) ? 'array' : v === null ? 'null' : typeof v);
const withArticle = (word) => (/^[aeiou]/.test(word) ? 'an ' : 'a ') + word;
const savedReadWarned = new Set();   // the names already warned about, this page load

const readSaved = (name, fallback, rightKind, { onDamaged, storage } = {}) => {
    const isRightKind = SAVED_KINDS[rightKind];
    if (!isRightKind) throw new TypeError(`readSaved("${name}"): unknown kind "${rightKind}" — one of ${Object.keys(SAVED_KINDS).join(', ')}`);
    let problem;
    try {
        const text = (storage || localStorage).getItem(name);
        if (text == null) return fallback;
        const value = JSON.parse(text);   // not-readSaved: this IS the reader
        if (value === null) return fallback;
        if (isRightKind(value)) return value;
        problem = `${withArticle(kindOfValue(value))} where ${withArticle(rightKind)} belongs`;
    } catch (e) {
        problem = e instanceof SyntaxError ? 'not readable' : `the browser refused to read it: ${e && e.message}`;
    }
    if (onDamaged) onDamaged(problem);
    else if (!savedReadWarned.has(name)) {
        savedReadWarned.add(name);
        if (typeof rwLog !== 'undefined') rwLog.log('warning', 'STORE-13', `The saved "${name}" couldn't be read (${problem}) — the default is used`);
    }
    return fallback;
};

// ===== What this browser's library IS — THE reading =====
// 7.36.0 (TODO #140 "The demo knows it's the demo"; decided Ron + Claude, 2026-12-09) - restoring a file marked "demo": true
// (backupCheck.js backupMarkers) remembers, in this browser, "this library is the demo"; every other way a library arrives
// clears it: a normal Restore, an Import (asked first), Reset App (every reset's list), [Start with my own books], and on
// the phone Clear the Demo Library and the cloud library's copy saved there. While it's the demo, nothing of it is sent to
// the cloud library (relay-client.js refuses; the app's own sends skip first), no Import mixes with it, and making a key
// asks first (readerwrangler.js relayOp). ONE saved setting with its legal states listed (Law 17): 'own' is stored as
// nothing (the setting removed), 'demo' as "demo". Read through the one reader. Tests: test/libraryKind.test.js (LIBKIND-).
const LIBRARY_KIND_KEY = "readerwrangler-library-kind";
const LIBRARY_KINDS = Object.freeze(['own', 'demo']);
const libraryKind = () => (readSaved(LIBRARY_KIND_KEY, 'own', 'string') === 'demo' ? 'demo' : 'own');
const isDemoLibrary = () => libraryKind() === 'demo';
const saveLibraryKind = (kind) => {
    if (!LIBRARY_KINDS.includes(kind)) {
        throw new TypeError(`saveLibraryKind: unknown library kind "${kind}" — one of ${LIBRARY_KINDS.join(', ')}`);
    }
    try {
        if (kind === 'own') localStorage.removeItem(LIBRARY_KIND_KEY);
        else localStorage.setItem(LIBRARY_KIND_KEY, JSON.stringify(kind));
    } catch (e) {
        // never silent: with the demo unmarked, only the app's own checks would stand between it and the cloud library
        if (typeof rwLog !== 'undefined') {
            rwLog.log('warning', 'STORE-15', `Couldn't remember that this library is ${kind === 'demo' ? 'the Demo Library' : 'your own'} — the browser refused: ${e && e.message}`);
        }
    }
};

// ===== The saved organization — THE reading =====
// 7.37.0 (TODO #043 "One backup writer…", build step 3 — BACKUP-MARKERS-PLAN.md) - the start (readerwrangler.js loadData)
// and the backup writer (backupWriter.js readStoredLibrary) read the saved organization here, so a backup holds what the
// start would show: the one organization item (STORAGE_KEY, through the one reader). READS ONLY: nothing is written and
// nothing logged — the caller says what it means. (#019 - the set-aside copy is its own function, below.) 7.38.0 (Ron,
// 2026-12-27: "there is no need for that check") - the old-format items (FOLDERS_KEY, BOOKLISTS_KEY — pre-2026 installs,
// read once as a fallback) are no longer read: one user, long since moved over. Reset App's lists still clear leftovers.
// Returns { saved, org, folders, bookLists, problem, damaged, text }:
//   saved — the whole saved object when it reads as one (its lastSyncTime, savedAt…), else null
//   org — its organization when that is an object (handed back even without folders: its other parts still count)
//   folders, bookLists — the lists the start uses (each Book List with its list of books); [] when there are none
//   damaged — the saved item doesn't read, or isn't an object (readSaved's problem), else null
//   problem — damaged, or it reads but holds no organization / no folder list: then the organization can't be used, and
//     `text` is the saved text as it is (a backup carries it to be mended by hand)
// Tests: test/savedOrganization.test.js (ORGREAD-).
const readSavedOrganization = ({ storage } = {}) => {
    const store = storage || organizationStore();
    let damaged = null;
    const saved = readSaved(STORAGE_KEY, null, 'object', { storage: store, onDamaged: (p) => { damaged = p; } });
    const o = saved && saved.organization;
    const org = o && typeof o === 'object' && !Array.isArray(o) ? o : null;
    const folders = org && Array.isArray(org.folders) && org.folders.length > 0 ? org.folders : [];
    const bookLists = org && Array.isArray(org.bookLists) ? org.bookLists.map(bl => ({ ...bl, bookIds: bl.bookIds || [] })) : [];
    let problem = damaged;
    if (!problem && saved) {
        if (!org) problem = 'no organization in it';
        else if (folders.length === 0) problem = 'no folder list in it';
    }
    let text = null;
    if (problem) { try { text = store.getItem(STORAGE_KEY); } catch (e) { /* refused: no text to carry */ } }
    return { saved, org, folders, bookLists, problem, damaged, text };
};

// The parts of a saved organization that couldn't be read, named for a person (Ron, 2026-12-27: name exactly what couldn't
// be read — "folders", "folders and Book Lists", "folders, Book Lists and Searches"): the folders always (that's what makes
// it unusable); the Book Lists and Searches when they aren't there as lists. reading: readSavedOrganization's answer.
const unreadableOrganizationWords = (reading) => {
    const org = reading && reading.org;
    const parts = ['folders'];
    if (!org || !Array.isArray(org.bookLists)) parts.push('Book Lists');
    if (!org || !Array.isArray(org.savedSearches)) parts.push('Searches');
    return parts.length === 1 ? parts[0] : `${parts.slice(0, -1).join(', ')} and ${parts[parts.length - 1]}`;
};

// THE words of the "Your folders couldn't be loaded" window (Ron, 2026-12-27, plan-019 decided items 6 and 9) — ONE window,
// ONE builder, for both cases: withBooks — saving is paused (code STORE-01): where the books are, and that the copy it
// couldn't read isn't replaced; without books — the copy was kept aside and saving goes on (STORE-14): only what couldn't
// be read. parts: unreadableOrganizationWords' answer. Returns { paragraphs, code } (the title, "Your folders couldn't be
// loaded", is the same for both — written in the window itself, where the catalogue of windows finds it).
const foldersNotLoadedText = ({ parts, withBooks }) => ({
    code: withBooks ? 'STORE-01' : 'STORE-14',
    paragraphs: withBooks ? [
        `ReaderWrangler couldn't read your saved ${parts} in this browser, so for now all your books are in the Inbox. Your books themselves aren't affected.`,
        "Until this is fixed, ReaderWrangler won't save changes to your folders, so the copy it couldn't read isn't replaced. That copy is kept in this browser, not deleted. If you report the problem, we may ask you for it.",
        'If you have a backup, restore it. If this keeps happening, tell us.',
    ] : [
        `ReaderWrangler couldn't read your saved ${parts} in this browser.`,
        "The copy it couldn't read is kept in this browser, not deleted. If you report the problem, we may ask you for it.",
        'If you have a backup, restore it. If this keeps happening, tell us.',
    ],
});

// Where the saved organization is read from: the browser's storage — or, for ONE start with the contributor's test switch
// ?test_unreadable_folders=true (#019, Ron 2026-12-25, decided item 4; readerwrangler.html isTestSwitchOn), a stand-in over
// it that reads the saved organization CUT SHORT, as if it couldn't be read, without touching it: nothing is written to it
// (saving is paused, and the set-aside copy is only pretended), and once something saves the organization again (a Restore
// Backup) it reads what was saved. Everything else passes through. The next normal start reads the real library.
let _organizationStandIn = null;
const organizationStore = () => {
    if (!(typeof isTestSwitchOn === 'function' && isTestSwitchOn('test_unreadable_folders'))) return localStorage;   // eslint-disable-line no-undef
    if (!_organizationStandIn) {
        const atStart = localStorage.getItem(STORAGE_KEY);
        _organizationStandIn = {
            getItem: (k) => {
                const v = localStorage.getItem(k);
                return k === STORAGE_KEY && v !== null && v === atStart ? v.slice(0, Math.floor(v.length * 0.9)) : v;
            },
            // (the copy aside is never written — and is never reported as kept: setAsideUnusableOrganization reads it back)
            setItem: (k, v) => { if (k !== ORG_SET_ASIDE_KEY) localStorage.setItem(k, v); },
            removeItem: (k) => localStorage.removeItem(k),
        };
    }
    return _organizationStandIn;
};

// THE set-aside copy (#019 "A saved organization that can't be read is kept aside…", sprint 16 — plan-019.md step 1; decided
// Ron + Claude, 2026-11-22, item 1): before anything is saved, a saved organization that can't be used — it doesn't read,
// it isn't an organization, it holds no folder list (readSavedOrganization's `problem`) — is copied, byte for byte, to
// ORG_SET_ASIDE_KEY. Its own function, so the reading above stays read-only (the backup writer reads through it); called
// only by the full view's start and the phone, before they save. Returns { problem, keptAside } — keptAside false when
// there was nothing to keep, or the browser refused the copy (storage full: the caller keeps saving closed, since the
// original, left in place, is then the only copy). Tests: test/savedOrganization.test.js (ORGREAD-009, -010).
const setAsideUnusableOrganization = ({ storage } = {}) => {
    const store = storage || organizationStore();
    const { problem, text } = readSavedOrganization({ storage: store });
    if (!problem || text == null) return { problem, keptAside: false };
    // "kept" means it reads back (2026-12-27, the September loss: the test switch's stand-in dropped the copy silently and
    // this answered true — so the start thought a copy was safe, and opened saving)
    try {
        store.setItem(ORG_SET_ASIDE_KEY, text);
        return { problem, keptAside: store.getItem(ORG_SET_ASIDE_KEY) === text };
    } catch (e) {
        return { problem, keptAside: false };   // refused (storage full)
    }
};

// ===== "An emergency restore just happened" — THE flag (#018, Ron 2026-12-25, decided item 5) =====
// The "Something went wrong" screen's [Save, reset and restore…] sets it — the time it erased this browser, before it
// reopens the app to restore the file it saved. A normal start (one that loads a library with books) removes it. If the
// app still can't start after restoring, the screen reads it and says the problem is probably in the data — trusting it
// only for about a day, so a stale one can't mislabel a later failure. The Security page lists it.
const EMERGENCY_RESTORE_KEY = "readerwrangler-emergency-restore";
const EMERGENCY_RESTORE_TRUSTED_MS = 24 * 60 * 60 * 1000;
const emergencyRestore = Object.freeze({
    mark: () => { try { localStorage.setItem(EMERGENCY_RESTORE_KEY, JSON.stringify(Date.now())); } catch (e) { /* refused: no flag */ } },
    // the time it was set, while it's trusted (about a day); else null
    at: () => {
        const t = readSaved(EMERGENCY_RESTORE_KEY, null, 'number');
        return t !== null && Date.now() - t >= 0 && Date.now() - t < EMERGENCY_RESTORE_TRUSTED_MS ? t : null;
    },
    clear: () => { try { localStorage.removeItem(EMERGENCY_RESTORE_KEY); } catch (e) { /* refused */ } },
});

// ===== The cloud light (7.40.0 — TODO #044 "Restore from Cloud Sync", its status light; built small — Ron, 2026-12-29,
// "Restore, made whole" decided item 5; the row of three lights stays in #067) =====
// THE reading of the bottom bar's Cloud Sync light: one of its legal states (Law 17), from what the app knows — every
// change sent (green), changes waiting to be sent (amber — it was red), held after an empty start (amber: nothing is sent
// until the person chooses), sending failed (red), the key no longer works (red), a key not yet checked (grey) — and its
// true words (it claimed every change had reached the phone, waiting or not). Tests: test/cloudLight.test.js (CLIGHT-).
const CLOUD_LIGHT = Object.freeze({
    synced: { colour: 'green', title: 'Every change has reached your cloud library' },
    waiting: { colour: 'amber', title: 'Changes are waiting to be sent to your cloud library — they go a minute after your last change, or when you leave this tab' },
    held: { colour: 'amber', title: 'Changes are kept in this browser, not sent, until you choose: bring your cloud library back, or start fresh' },
    failed: { colour: 'red', title: "Sending to your cloud library didn't work — it's tried again at your next change, or when you leave this tab" },
    revoked: { colour: 'red', title: 'These Cloud Sync credentials no longer work — open Relay Setup to make new ones' },
    unverified: { colour: 'neutral', title: 'Cloud Sync credentials loaded, not checked yet — they are checked the first time a change is sent' },
});
// synced: every change has been sent (relayOp's pushOk); errorType: null | 'error' | 'revoked' | 'unverified'; held: the hold
const cloudLight = ({ synced, errorType, held }) => {
    const state = synced ? 'synced' : errorType === 'revoked' ? 'revoked' : errorType === 'error' ? 'failed'
        : held ? 'held' : errorType === 'unverified' ? 'unverified' : 'waiting';
    return { state, ...CLOUD_LIGHT[state] };
};

// ===== THE ownership badges on a cover (7.38.1 — TODO #138, sprint 16's second half) =====
// One table for the computer's cover view and the phone's covers (they had a copy each, and both read white on amber at
// 2.0): each kind's words and its background, a theme name (readerwrangler.css --badge-*, white words on all of them —
// --text-on-badge — 4.5:1 or more in every theme).
const OWNERSHIP_BADGES = Object.freeze({
    sample: { text: 'SAMPLE', bg: 'var(--badge-sample)' },
    borrowed: { text: 'BORROWED', bg: 'var(--badge-loan)' },
    publicLibraryLending: { text: 'LIBRARY', bg: 'var(--badge-loan)' },
    prime: { text: 'PRIME', bg: 'var(--badge-subscription)' },
    kindleUnlimited: { text: 'KU', bg: 'var(--badge-subscription)' },
    koll: { text: 'KOLL', bg: 'var(--badge-subscription)' },
    comixology: { text: 'COMIX', bg: 'var(--badge-subscription)' },
    insideAmazon: { text: 'INSIDER', bg: 'var(--badge-subscription)' },
    audiblePlus: { text: 'AUDIBLE+', bg: 'var(--badge-subscription)' },
    unknown: { text: '?', bg: 'var(--badge-unknown)' },
});

// ===== Amazon =====
// 7.35.0 (TODO 20261021-1401a, Ron 2026-10-21) - the app's own tracking ID, so ReaderWrangler's clicks and sales are
// counted apart from Ron's articles (which keep his older tag).
const AMAZON_AFFILIATE_TAG = 'readerwrangler-20';

// THE link to a book on Amazon (v4.4.0) — the only place one is built (test/amazonUrl.test.js AMAZON-005), in two kinds
// that differ only in whether the tag may be left off (AMAZON-007 holds which call sites use which):
//   getAmazonUrl(asin)      — a link the person OPENS: book details, the book list's link column, Open in Amazon on the
//                             desktop; the phone's book details. 7.35.0 (TODO 20261021-1401, decided Ron + Claude
//                             2026-10-21, widened 2026-11-20) - the tag is left off where the page's one answer says so:
//                             isAffiliateTagOff() (readerwrangler.html) — the test rig, and the owner's own browsers.
//                             Asked at every link, so a switch takes effect on the next one. A page or test without that
//                             answer gets production links, tag on.
//   getAmazonShareUrl(asin) — a link the person SHARES or COPIES for someone else: Share…, Email to a Friend, Copy Amazon
//                             Link(s). 7.35.0-alpha.2 (Ron on review-queue Q-051, 2026-12-09: "Keep on share and copy") -
//                             always tagged, even in a tag-off browser: a friend who buys through it is a real referral.
// A named function rather than an option on getAmazonUrl, so each call site says which kind it is and AMAZON-007 can
// tell them apart by reading the code.
const amazonBookUrl = (asin, tagged) => `https://www.amazon.com/dp/${asin}` + (tagged ? `?tag=${AMAZON_AFFILIATE_TAG}` : '');
const getAmazonUrl = (asin) =>
    amazonBookUrl(asin, !(typeof isAffiliateTagOff === 'function' && isAffiliateTagOff()));   // eslint-disable-line no-undef
const getAmazonShareUrl = (asin) => amazonBookUrl(asin, true);

// ===== Price Parsing =====
// Parse price string (e.g., "$5.99") to number, returns null if invalid
const parsePrice = (price) => {
    if (price == null) return null;
    if (typeof price === 'number') return price;
    if (typeof price === 'string') {
        const cleaned = price.replace(/[$,\s]/g, '');
        const num = parseFloat(cleaned);
        return isNaN(num) ? null : num;
    }
    return null;
};

// ===== Series position — THE reading =====
// 7.30.0 (bug found by Ron 2026-11-13: a prequel at position 0 — "Book 0" — was treated as having no position) - every
// sort and every display of a book's series position, desktop and phone, reads it here. Each place used to test it with
// `||` or a truthiness check (`parseFloat(x) || Infinity`, `x || '?'`), which reads 0 as "nothing": Book 0 sorted last
// with the blanks and showed "?" / "-" / nothing. A position arrives as text from Amazon ("3", "2.5"), as a number from
// the book dialog and Set numbers, and as '' or null when there is none. Tests: test/seriesNumber.test.js (SERIES-).
// What a place shows: the saved position, trimmed — '' when there is none. 0 shows as "0".
const seriesPositionText = (v) => {
    if (v == null) return '';
    if (typeof v === 'number') return Number.isFinite(v) ? String(v) : '';
    return String(v).trim();
};

// The number a sort uses (text read as parseFloat reads it, as before: "2.5" → 2.5): null when blank, missing or not a
// number. 0 is a number.
const seriesNumber = (v) => {
    if (typeof v === 'number') return Number.isFinite(v) ? v : null;
    if (typeof v !== 'string') return null;
    const n = parseFloat(v);
    return Number.isFinite(n) ? n : null;
};

// THE order of two positions: lower first; no number after every number (ascending — a highest-first sort flips the
// whole comparison, as for every column); two blanks tie (0, so the next sort level decides — never NaN).
const compareSeriesPositions = (a, b) => {
    const x = seriesNumber(a), y = seriesNumber(b);
    if (x === null || y === null) return (x === null) - (y === null);
    return x - y;
};

// THE book list's and the phone's last word on order (v7.6.0-alpha.4, ratified: reading order beats dictionary order —
// a same-day batch is usually one series): author, series, position, title, ASIN — so both give the same order for the
// same books. Was two hand-kept copies (readerwrangler.js, mobile.js).
const bookOrderTiebreak = (a, b) =>
    (a.author || '').localeCompare(b.author || '')
    || (a.series || '').localeCompare(b.series || '')
    || compareSeriesPositions(a.seriesPosition, b.seriesPosition)
    || (a.title || '').localeCompare(b.title || '')
    || (a.asin || '').localeCompare(b.asin || '');

// ===== Ownership =====
// v7.8.0 (onWishlist retirement, batch item 0) - THE wishlist-truth accessor, shared by the app
// and storage.js (uiHelpers loads first). ownershipType is the ONLY decision source fleet-wide;
// the onWishlist flag is legacy wire baggage kept for old backups/letters/bookmarklets. The
// fallback clause is the read-side backstop for stored books that predate ownershipType and
// never flow through normalizeBook again — the one place in this page allowed to read the flag.
// Invariant (ratified 2026-09-04): the pair never legitimately diverged; the flag was pure trap.
const isWishlisted = (book) => book.ownershipType === 'wishlist' || (!book.ownershipType && book.onWishlist === true);

// ===== Book Normalization =====
// TODO: DEPRECATION 2026-07-20 - Remove legacy isOwned/isWishlist field handling after 6 months
// Legacy format: isOwned: true/false (from fetcher), isWishlist: 0/1 (internal derived)
// New format: onWishlist: true/false, ownershipType includes 'wishlist' for wishlist-only items
const normalizeBook = (book) => {
    const normalized = { ...book };

    // Handle legacy isOwned field from JSON files
    if ('isOwned' in book) {
        if (book.isOwned === false) {
            // Legacy wishlist item
            normalized.onWishlist = true;
            normalized.ownershipType = normalized.ownershipType || 'wishlist';
        } else {
            // Legacy owned item
            normalized.onWishlist = book.onWishlist ?? false;
        }
        delete normalized.isOwned;
    }

    // Handle legacy isWishlist field (internal format)
    if ('isWishlist' in book) {
        normalized.onWishlist = !!book.isWishlist;
        delete normalized.isWishlist;
    }

    // v7.8.0 (item 0) - THE inbound normalization: a book arriving with only the legacy flag
    // gets the real type stamped BEFORE the purchased default below. Old backups and old
    // fetcher letters present the flag indefinitely — this line is kept forever.
    if (normalized.onWishlist && !normalized.ownershipType) normalized.ownershipType = 'wishlist';

    // v7.12.0 (FORMAT-POLICY) - format-synonym normalization: pre-v2.1.0 wishlist records carry
    // the product page's swatch vocabulary ("Kindle") where the library API says "Kindle
    // Edition" — one format, two spellings, split sort buckets. Map the ONE observed synonym,
    // and never a hand-edited format (the user's word beats vocabulary hygiene).
    if (normalized.binding === 'Kindle' && !normalized.userEdited?.binding) {
        normalized.binding = 'Kindle Edition';
    }

    // Ensure defaults
    normalized.onWishlist = normalized.onWishlist ?? false;
    normalized.ownershipType = normalized.ownershipType || 'purchased';

    // v6.12.0 - F4 backfill: a hidden book is always user-hidden (no auto-hide path exists), so ensure
    // it carries the userEdited.isHidden flag. Without this, a book hidden before isHidden became a
    // tracked userEdited field has no flag, and the import merge silently un-hides it. normalizeBook
    // runs both on load and when building previousBook for the merge, so this protects historical hides.
    if (normalized.isHidden && !(normalized.userEdited && normalized.userEdited.isHidden)) {
        normalized.userEdited = { ...(normalized.userEdited || {}), isHidden: true };
    }

    return normalized;
};

// ===== Date/Time Formatting =====
// Calculate freshness status from fetchDate
const calculateFreshness = (fetchDate) => {
    if (!fetchDate) return 'unknown';

    const now = new Date();
    const fetchTime = new Date(fetchDate);
    const daysSinceFetch = (now - fetchTime) / (1000 * 60 * 60 * 24);

    if (daysSinceFetch < 7) return 'fresh';
    if (daysSinceFetch <= 30) return 'stale';
    return 'obsolete';
};

// 7.29.1 (TODO "Restore dialog calls yesterday's backup 'today'", 20260922-0000a) - THE day words, for every place that
// turns a date into "today" / "yesterday" / "… ago" (today: the Restore Backup box). CALENDAR days in local time (Ron: at
// 12:01 AM, a backup from 11:59 PM is "yesterday") — never 24-hour blocks, which called a 6:54 PM backup "today" until
// 6:54 PM the next day. Each date becomes its local calendar day's number (its local year / month / day, counted as if
// in UTC), so a 23- or 25-hour day at a clock change counts as one day. Replaces the restore box's own arithmetic and
// the unused formatRelativeTime, which had the same 24-hour bug. Tests: test/dayWords.test.js (DAYS-).
const localDayNumber = (d) => Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86400000);

// Whole local calendar days from `earlier` to `later` (Date, date string or milliseconds): 0 = the same day.
const calendarDaysBetween = (earlier, later) => localDayNumber(new Date(later)) - localDayNumber(new Date(earlier));

// The words (Ron, 2026-11-13): today / yesterday / 2–6 days ago / 1 week ago (7–13 days) / N weeks ago. A date after
// now (another computer's clock) reads "today"; no date or an unreadable one gives '' (the caller shows no words).
const daysAgoWords = (date, now = new Date()) => {
    if (date == null || isNaN(new Date(date).getTime())) return '';
    const days = calendarDaysBetween(date, now);
    if (days <= 0) return 'today';
    if (days === 1) return 'yesterday';
    if (days < 7) return `${days} days ago`;
    const weeks = Math.floor(days / 7);
    return weeks === 1 ? '1 week ago' : `${weeks} weeks ago`;
};

// v7.21.2 - THE "Date Added" filter presets, shared by desktop + phone: the choices, their date ranges, their labels.
// Replaces 3 copies of the range math and 4 drifting label copies (two printed the raw value "year2025"), plus a
// hand-typed year menu that would have gone stale every January 1.
//   'last30' / 'last90' / 'lastYear' (= last 12 months)     — rolling windows ending today
//   'thisYear' / 'prevYear'                                   — calendar years that ROLL with the clock (Ron: "This year
//                                                               means *this* year whatever the year is")
//   'yearYYYY'                                                — one fixed year (also every saved Search from before)
//   'custom'                                                  — the caller's own dateFrom / dateTo
// Dates are 'YYYY-MM-DD' strings; books are compared on their UTC date, as before.
const isoDay = (d) => d.toISOString().split('T')[0];

const datePresetRange = (preset, today = new Date()) => {
    if (!preset || preset === 'custom') return null;
    const y = today.getFullYear();
    const back = (days) => { const d = new Date(today); d.setDate(d.getDate() - days); return isoDay(d); };
    if (preset === 'last30') return { from: back(30), to: isoDay(today) };
    if (preset === 'last90') return { from: back(90), to: isoDay(today) };
    if (preset === 'lastYear') { const d = new Date(today); d.setFullYear(y - 1); return { from: isoDay(d), to: isoDay(today) }; }
    if (preset === 'thisYear') return { from: `${y}-01-01`, to: `${y}-12-31` };
    if (preset === 'prevYear') return { from: `${y - 1}-01-01`, to: `${y - 1}-12-31` };
    const m = /^year(\d{4})$/.exec(preset);
    if (m) return { from: `${m[1]}-01-01`, to: `${m[1]}-12-31` };
    return { from: '', to: isoDay(today) }; // unknown value: as before — nothing after today
};

const datePresetLabel = (preset, today = new Date()) => {
    const y = today.getFullYear();
    if (preset === 'last30') return 'Last 30 days';
    if (preset === 'last90') return 'Last 90 days';
    if (preset === 'lastYear') return 'Last 12 months';
    if (preset === 'thisYear') return `This year (${y})`;
    if (preset === 'prevYear') return `Last year (${y - 1})`;
    if (preset === 'custom') return 'Custom range';
    const m = /^year(\d{4})$/.exec(preset || '');
    return m ? m[1] : (preset || '');
};

// The year a book was added (UTC, matching the filter's comparison), or null.
const bookAcquiredYear = (book) => {
    const ms = parseInt(book && book.acquired, 10);
    if (!Number.isFinite(ms)) return null;
    const d = new Date(ms);
    return isNaN(d) ? null : d.getUTCFullYear();
};

// The menu's main choices: rolling windows + This year / Last year (no year typed in by hand). 'custom' is the
// caller's own last entry.
const datePresetOptions = (today = new Date()) =>
    ['last30', 'last90', 'lastYear', 'thisYear', 'prevYear'].map(value => ({ value, label: datePresetLabel(value, today) }));

// v7.21.2-alpha.3 (Ron + UX) - the years BEFORE last year that the library actually has books from, newest first —
// offered in one compact "Earlier year" dropdown, not as a long list (a 2001+ library made the menu 25 lines).
const datePresetEarlierYears = (books, today = new Date()) => {
    const y = today.getFullYear();
    const years = new Set();
    for (const b of books || []) { const yr = bookAcquiredYear(b); if (yr && yr < y - 1) years.add(yr); }
    return [...years].sort((a, b) => b - a);
};

// Node export for unit tests / shared modules (no-op in the browser classic-script context,
// where these are plain globals). v7.16.0 - added so bookFields.js (the wire packer/unpacker) + its test can reach them.
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        parsePrice, getAmazonUrl, getAmazonShareUrl, isWishlisted, normalizeBook,
        calculateFreshness, calendarDaysBetween, daysAgoWords, readSaved, SAVED_KINDS,
        LIBRARY_KIND_KEY, libraryKind, isDemoLibrary, saveLibraryKind,
        STORAGE_KEY, ORG_SET_ASIDE_KEY, FOLDERS_KEY, BOOKLISTS_KEY, readSavedOrganization, setAsideUnusableOrganization,
        unreadableOrganizationWords, foldersNotLoadedText,
        EMERGENCY_RESTORE_KEY, emergencyRestore, OWNERSHIP_BADGES,
        datePresetRange, datePresetLabel, datePresetOptions, datePresetEarlierYears, bookAcquiredYear,
        seriesPositionText, seriesNumber, compareSeriesPositions, bookOrderTiebreak, CLOUD_LIGHT, cloudLight,
    };
}
