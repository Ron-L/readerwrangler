# ReaderWrangler Security Model

**Created**: 2026-03-21
**Last Updated**: 2026-03-23 (two corrections 2026-11-26, marked where they are)

> **Parts of this document are out of date.** It describes the design as of March 2026; ReaderWrangler has changed
> since (Cloud Sync, signed writes, the visit counter, the phone page). It is being rewritten before launch.

---

## Overview

ReaderWrangler is a client-side web application with no sign-up: no server-side accounts and no user authentication. User data lives in the browser **and**, encrypted end to end, in the user's cloud library on the sync server (the relay: Cloudflare Worker + KV) — a server that stores what it cannot read, not a pass-through (2026-11-29, `docs/design/DATA-DURABILITY.md`). It carries data between the bookmarklet, the full view and the compact view. Anonymous, cookie-free visit and usage counts go to GoatCounter (Section 7).

This document covers: what data exists, where it lives, how it's protected, and what the threat model looks like.

---

## 1. Data Residency — Where the Data Lives

### Data kept in the browser — and, encrypted, in the cloud library

| Data | Storage | Notes |
|------|---------|-------|
| Book library (titles, metadata, covers, descriptions, reviews) | IndexedDB (database `ReaderWranglerDB`, its `books` store) | Can be thousands of books, too large for localStorage |
| Folder structure, book-to-folder assignments | localStorage (`readerwrangler-state`) | Organization state (the old `readerwrangler-folders` / `readerwrangler-booklists` items, from before 2026, are removed at the next start that reads the saved organization cleanly — kept while it can't be read, when the old item may be the only older copy — 7.38.0; Reset App clears both, the reset page, the phone's reset and Save, reset and restore… clear the old folders item) |
| Tags, tag registry, pinned tag folders | localStorage | User-created taxonomy |
| Filter state, search history, theme preference | localStorage | UI preferences |
| Column widths, sort settings, explorer state | localStorage | Layout preferences |
| Integrity check results | localStorage (`readerwrangler-integrity`) | Auto-repair audit log |
| The diagnostics record — what the app did and what went wrong, the last ~500 lines — and its two switches | localStorage (`readerwrangler-log`; `readerwrangler-log-banner`, `readerwrangler-log-detail`; the old `readerwrangler-log-level` is read once and removed) | Lines may name books and folders; Channel IDs are shortened and the passphrase is taken out before anything is kept. Leaves the browser only when the person copies it (Copy diagnostics, Report a problem…) |
| Cloud Sync: the key's last known status, and a short random code for this browser | localStorage (`readerwrangler-relay-status` — `ok` / `revoked`; `readerwrangler-relay-device`) | The code is sent with each copy this browser sends to the sync server, so the server can tell a person's browsers apart; the bookmarklet keeps its own on amazon.com (Section 7). The key itself: Section 3 |
| Small notes and choices: how fresh the library and collections are, Auto-Organize's choices, the full or compact view chosen, contributor mode (`true` when set, `false` when turned off or answered "Not me" — one note; saved on any site since 7.41.0), the referral tag left off, all folders shown, how many books an Import last said it kept, the old cover copies cleared once, the build a save self-test last passed, the steps counted once (Section 7); on a phone its own settings, where you were, its folded sections and the install hint dismissed | localStorage (`readerwrangler-status`, `readerwrangler-wizard`, `readerwrangler-view`, `readerwrangler-contributor`, `readerwrangler-remove-affiliate-tag`, `readerwrangler-show-all-folders`, `readerwrangler-kept-said`, `readerwrangler-desktop-covers-cleared`, `rw-serialization-selftest`, `readerwrangler-counted-<step>`; `readerwrangler-mobile-prefs`, `readerwrangler-mobile-nav`, `rw_mobile_folders_collapsed`, `rw_mobile_shelves_collapsed`, `rw_mobile_drawer_collapsed`, `readerwrangler-mobile-a2hs-dismissed`); one tab note in sessionStorage (`rw-integrity-telemetry-sent`) | No book data except the phone's place and folded sections (the folders or lists it was showing). Never leave the browser. The old `readerwrangler-desktopMode` (and the tab's `readerwrangler-sessionMode`) are read once and removed; the old `readerwrangler-enriched-cache` and `readerwrangler-settings` are no longer written (the resets clear them) |
| The upload of waiting books last asked about, and the one last hidden (their times only) | localStorage (`readerwrangler-waiting-asked`, `readerwrangler-waiting-hidden`) | 7.34.0 — the "Your books from Amazon are ready" window asks once per upload; the strip's Hide lasts for that upload |
| A saved organization that couldn't be used, kept aside as it was (its text, byte for byte) | localStorage (`readerwrangler-state-set-aside`) | 7.38.0 (#019) — written only when the saved folders, Book Lists and Searches couldn't be read, before anything is saved over them, so they can still be mended; never read by the app. Never leaves the browser except inside an incomplete backup the person saves (`organization.unreadableText`); erased by every reset (not by leaving the Demo Library) |
| Whether an emergency restore just happened, as the time it was done — removed at the next normal start | localStorage (`readerwrangler-emergency-restore`) | 7.38.0 (#018) — set by the "Something went wrong" screen's Save, reset and restore… after it saved the backup and erased this browser; a start that still fails within about a day says the problem is probably in the data. Never leaves the browser |
| Whether ReaderWrangler is waiting for your choice after an empty start — that it waits, and since when — removed when you choose | localStorage (`readerwrangler-cloud-hold`) | 7.40.0 (TODO #044) — set when the app opens (or is reset, or leaves the Demo Library) with an empty library, a Cloud Sync Key and a copy in the cloud library: until you choose (Restore from Relay, Restore backup file…, Start fresh), nothing is sent to the cloud library. No book data; never leaves the browser |
| Whether this browser's library is the Demo Library (the word `"demo"`, or nothing) | localStorage (`readerwrangler-library-kind`) | 7.36.0 — set by restoring the Demo Library file (it carries `"demo": true` at its top); while set, nothing of the library is sent to the cloud library and no Import mixes with it. Never leaves the browser; cleared by any other library arriving and by every reset |

This data leaves the browser only through the **encrypted relay** — Cloud Sync's server (see Section 2) — AES-256-GCM encrypted before it leaves; the server stores what it cannot read and keeps it as the user's cloud library (not a temporary pass-through). The app loads static files from GitHub Pages and runs entirely in the browser, with the relay as the sole network dependency for data transfer.

**Analytics**: ReaderWrangler uses [GoatCounter](https://www.goatcounter.com/) for privacy-focused, cookie-free usage telemetry. See Section 7 for details on what GoatCounter collects.

### Data at rest is unencrypted in the browser

IndexedDB and localStorage are **not encrypted at rest** by the browser. Any process or person with access to the browser profile can read the data. This includes:

- Other browser extensions with sufficient permissions
- Anyone with physical access to the computer
- Malware running in the user's session
- Browser sync features (if enabled, localStorage may sync to other devices via the browser vendor's servers)

**This is standard for all web applications.** ReaderWrangler does not add encryption at rest because: (a) the data is not particularly sensitive (book titles, not financial data), (b) encrypting localStorage would require a password on every app load, degrading UX for minimal security gain, and (c) the browser's own security model (same-origin policy, sandboxing) provides the baseline protection.

---

## 2. Encryption Architecture — Data in Transit

### What gets encrypted

All data that passes through the Cloudflare relay is encrypted **client-side** before transmission:

| Data | Encrypted | Algorithm | Written by | Read by |
|------|-----------|-----------|------------|---------|
| Library chunks (books + metadata) | Yes | AES-256-GCM | Fetcher bookmarklet | Desktop app |
| Device state (full library snapshot) | Yes | AES-256-GCM | Desktop app | Mobile viewer; the desktop app (File → Restore from Relay…, and the check after an empty start — 7.40.0) |
| Exclusion list (deleted ASINs) | Yes | AES-256-GCM | Desktop app | Fetcher bookmarklet |
| Upload manifest (bookCount, timestamp) | **No** | Plaintext JSON | Fetcher bookmarklet | Desktop app |

The manifest is intentionally unencrypted so the app can display "X new books available" in the status bar without deriving the decryption key. It contains only metadata (book count, timestamp, byte sizes) — no book titles, no personal data.

### How encryption works

```
Passphrase + ChannelId
        ↓
PBKDF2 (SHA-256, 100,000 iterations)
    Salt = SHA-256(channelId).slice(0, 16)
        ↓
AES-256-GCM key (256-bit)
        ↓
Encrypt with random 12-byte IV per operation
        ↓
Packed format: [12-byte IV][ciphertext]
```

- **Symmetric encryption**: Both sides (fetcher and app) derive the same key from the same passphrase + channelId. There is no asymmetric (public/private) key pair.
- **PBKDF2 with 100K iterations**: Makes brute-forcing the passphrase computationally expensive even if an attacker obtains the ciphertext.
- **Random IV per encryption**: Ensures identical plaintext produces different ciphertext each time.
- **GCM mode**: Provides both confidentiality and integrity — tampering with the ciphertext is detectable.

### What the relay can see

The Cloudflare Worker (relay) handles only opaque encrypted blobs:

- **Cannot** read book titles, authors, or any library content
- **Cannot** see the passphrase (never transmitted to the Worker)
- **Cannot** derive the encryption key (would need the passphrase)
- **Cannot** distinguish one user's data from another beyond the channelId

The Worker's only job is: store opaque bytes at a key, return opaque bytes for a key, enforce TTL expiration, rate-limit writes, and enforce channel blocklists.

---

## 3. Relay Trust Model

### channelId and passphrase roles

| Credential | Role | Who knows it | Stored where |
|------------|------|-------------|--------------|
| `channelId` | **Address + salt** — Used in the URL path to identify the user's data slot in KV. Also used as PBKDF2 salt for key derivation. | Worker (in URL), fetcher, app, mobile | localStorage, backup file, bookmarklet code |
| `passphrase` | **Secret key material** — Fed into PBKDF2 to derive the AES-256 encryption key. | Fetcher, app, mobile only. **Never sent to the Worker.** | localStorage, backup file, bookmarklet code |

### Access model

The relay has no authentication beyond knowing the channelId (a UUID). Anyone who knows a valid channelId can:

- **Read** encrypted blobs (useless without the passphrase to derive the decryption key)
- **Write** new blobs (could overwrite the user's data — a denial-of-service, not a data theft)
- **Delete** blobs via the cleanup endpoint

CORS restricts browser-based access to allowed origins (`amazon.com`, `readerwrangler.com`, `localhost`). However, CORS is a **browser-only restriction** — scripts using `curl`, `fetch` from a server, or any non-browser HTTP client bypass CORS entirely.

### Why the channelId alone isn't enough

Even with the channelId, an attacker cannot read the data meaningfully because:

1. The data is AES-256-GCM encrypted
2. Decryption requires the passphrase, which is never sent to or stored by the Worker — the passphrase is only stored on the user's devices
3. The encryption algorithm and code are public (open source), but the passphrase is the secret

**Both `channelId` AND `passphrase` are needed for a full compromise.**

---

## 4. Credential Lifecycle

### Generation

Credentials are generated in the browser by the app's Relay Setup modal:

- `channelId`: `crypto.randomUUID()` — a random UUIDv4
- `passphrase`: A random string generated via `crypto.getRandomValues()`

No server is involved in credential generation. The randomness comes from the browser's cryptographic random number generator.

### Storage locations

Credentials exist in these places:

| Location | Format | Notes |
|----------|--------|-------|
| `localStorage` (`readerwrangler-relay`) | `{ channelId, passphrase }` JSON | Primary storage. Cleared on credential revocation and by the phone's Reset App or Unpair; the computer's Reset App, the reset page and Save, reset and restore… keep it (so Cloud Sync goes on after a reset). |
| Bookmarklet code | Baked in as string literals (`window._RW_RELAY_CHANNEL`, `window._RW_RELAY_PASSPHRASE`) | Lives in the browser's bookmarks bar. Updated when credentials change. |
| Backup file (`.json`) | `relay: { channelId, passphrase }` field in organizational backup | **Plaintext in the JSON file.** Treat backup files as sensitive. |

### Credential exposure scenarios

| Scenario | Risk | Mitigation |
|----------|------|------------|
| Backup file shared publicly | Full compromise — attacker can read and write relay data | Treat backup files like passwords. Don't share or commit them. |
| Bookmarklet code inspected | Full compromise — credentials are visible in the bookmarklet URL | Bookmarklet is user-local (bookmarks bar). Don't share bookmarklet code. |
| Browser profile accessed | Full compromise — localStorage is unencrypted | Standard browser security applies (OS-level access control). |
| channelId leaked alone | Attacker can write/overwrite relay data (DoS) but **cannot decrypt** existing data | Rate limiting + revocation (see RELAY-SECURITY-PLAN.md) |
| The bookmarklet clicked on a ReaderWrangler page (7.40.0) | The menu script (bookmarklet-nav-hub.js v2.4.1) offers its key to the app (`window.ReaderWranglerApp.receiveKey`) — only at its own copy's address (`COPY_ADDRESSES`), never on a page that merely carries the app's marker | Never kept silently: the app reads the cloud library with the key in memory only, then asks (Restore / Just the key / Not now); a browser that has a key already, or a bookmarklet of another copy, takes nothing. **Known gap:** the bookmarklet link sets the key as page-wide variables (`window._RW_RELAY_CHANNEL` / `_PASSPHRASE`) on ANY page it's clicked on, readable by that page's scripts until it's left — closed by TODO "A Cloud Sync Key never changes hands without asking" (#023, Before launch) |
| Source code inspected | No risk — source contains no credentials. Algorithm is public; security rests on the passphrase. | By design. |

### Revocation (v6.9.0)

Self-service credential revocation is available in the app:

- User clicks "Revoke keys & delete data" in Relay Setup → Danger Zone
- App computes `SHA-256(passphrase + channelId)` as proof of ownership (the relay never sees the passphrase itself)
- Worker verifies the proof, deletes all data (manifest, chunks, device state), and permanently blocklists the channelId
- All subsequent requests using the revoked channelId receive HTTP 403
- User generates new credentials to continue syncing

**After revocation**, the user must:

- Re-install the bookmarklet (new credentials are baked in)
- Pair the phone again (scan the new QR code)
- Run a full library fetch (the next fetch starts from scratch since there is no relay data to delta against)

---

## 5. Backup File Security

The organizational backup file (`readerwrangler-backup-*.json`) contains:

- Complete book library (titles, authors, descriptions, reviews, ratings, prices, tags)
- Folder structure and book assignments
- Relay credentials (`channelId` + `passphrase`) in plaintext — since 7.38.0 the file's **last** section (the one
  writer, `backupWriter.js`)

Its name says what kind of file it is: `readerwrangler-backup-<date> <time>.json`, `… (incomplete).json` (a part couldn't
be read — it says which), `… (demo).json` (the Demo Library: no credentials). Restore never trusts the name; it reads the
file.

**The backup file should be treated as sensitive.** It is the only kind of file a user saves locally that contains relay
credentials — whether saved with File → Save Backup or, when the app won't open, by the "Something went wrong" screen's
Save, reset and restore… or the reset page's Save my data to a file first (7.38.0, #018: the same backup, built by the
same writer; it says so under the button when it will hold them).

The published Demo Library (`readerwrangler-demo-library.json`) is a backup file too, with no credentials (a commit check
refuses any) and one marker at its top, `"demo": true` (7.36.0): restored, it is kept out of the cloud library — see
"Whether this browser's library is the Demo Library" in Section 1. A backup saved while the Demo Library is loaded is a
demo file the same way: `"demo": true` at its top, and **no credentials**, even when this browser has a Cloud Sync Key
(7.36.0; Restore never takes a key from a demo file either) — since 7.38.0 its key section says so, `"relay": {"leftOut":
true}`, and its name ends `(demo).json`.

### Recommendations for users

- Store backup files in a dedicated folder (e.g., `Desktop/ReaderWrangler/`)
- Do not upload backup files to cloud storage without understanding the implications
- Do not share backup files publicly
- If a backup file is accidentally exposed, revoke credentials immediately (Relay Setup → Revoke & Delete) and generate new ones

### What the backup does NOT contain

- Browser session data
- Cloudflare account credentials
- Any data from other websites or browser extensions

---

## 6. Bookmarklet Security

The bookmarklet template (generated by the app) contains:

```javascript
javascript:(function(){
    window._READERWRANGLER_TARGET_ENV='prod';
    window._RW_RELAY_CHANNEL='<channelId>';
    window._RW_RELAY_PASSPHRASE='<passphrase>';
    var s=document.createElement('script');
    s.src='https://readerwrangler.com/bookmarklet-nav-hub.js?cb=...';
    // ... error handling ...
    document.body.appendChild(s);
})();
```

**Credentials are embedded as string literals.** They are only visible if someone actively inspects the bookmarklet code (right-click → Edit in the bookmarks bar). Simply seeing the bookmarklet in the toolbar or watching it run does **not** expose credentials — the name "ReaderWrangler" is all that's visible.

The fetcher script reads these globals, derives the encryption key, encrypts the data, and uploads to the relay. The globals are overwritten when the page navigates away.

**Risk**: If the bookmarklet code is shared (e.g., right-click → Edit → copy, or a screenshot of the edit dialog), the credentials are exposed. The bookmarklet is not obfuscated — credentials are plaintext in the code.

---

## 7. Third-Party Dependencies

| Dependency | What it sees | Trust level |
|------------|-------------|-------------|
| **GitHub Pages** (readerwrangler.com) | Serves static files (HTML, JS, CSS). No server-side code. Cannot see user data. Users can also run the app locally (see Section 10). | High — static hosting only |
| **Cloudflare Workers** (relay) | Stores and retrieves encrypted blobs. Cannot decrypt. Sees channelId in URL. | High — code is ours, runs on Cloudflare's infrastructure |
| **Cloudflare KV** | Stores encrypted blobs with TTL. Cannot decrypt. | High — managed by Cloudflare |
| **Amazon.com** | The bookmarklet runs on amazon.com to fetch library data. Amazon sees normal page requests. | N/A — Amazon is the data source |
| **GoatCounter** (goatcounter.com) | Privacy-focused usage analytics. See details below. | High — no cookies, no personal data, open source |
| **Browser vendor** (Chrome, Firefox, etc.) | Full access to all in-browser data. Standard trust assumption for all web apps. | Implicit trust |

### GoatCounter Analytics

ReaderWrangler uses [GoatCounter](https://www.goatcounter.com/) for privacy-focused usage telemetry. GoatCounter does **not** use cookies, does **not** collect personal data, and does **not** do cross-site tracking.

**Page view tracking** (standard GoatCounter script on `index.html` and `readerwrangler.html`):
- Page URL (which page was loaded)
- Referrer (where the user came from)
- Browser/OS (from User-Agent)
- Screen size
- Country (from IP, not stored)

**Custom events** (fired via `new Image().src` pixel) help us understand how the app is used so we can improve it:

| Event | When fired | What it tells us |
|-------|-----------|-----------------|
| `/event/library-fetcher-completed` | Fetcher finishes successfully | How often users complete a library fetch |
| `/event/newOwnershipType=<type>` | Fetcher encounters an unknown book ownership type | Helps discover new Amazon ownership categories to support |
| `/event/file-imported` | User imports from relay or restores a backup | How often users import data |
| `/event/file-exported` | User saves a backup | How often users back up |
| `/event/app-reset` | User resets the app | How often users start fresh |
| `/event/integrity-<type>` | Integrity check auto-fixes or flags an issue | How often data integrity issues occur and what types |
| `/event/relay-channel-created` | User generates relay credentials | Top of the relay onboarding funnel |
| `/event/welcome-seen` | The Welcome screen (no library yet) shown to a person — sent only at the first mouse move, tap, scroll or key, **once per browser** (a note in readerwrangler.com's storage) | How many newcomers start (7.33.3, outside review 4 item 10) |
| `/event/menu-first-open` | The bookmarklet's menu opened for the first time in a browser — **once per browser** (a note, `readerwrangler-menu-counted`, in amazon.com's storage for that browser, beside the device ID — and, for a contributor only, the contributor flag: see the labels below) | How many newcomers reach Amazon with the bookmarklet (menu v2.2.3) |
| `/event/first-import` | A browser's first import from the relay — **once per browser** | How many newcomers finish setup — with the two above, where they give up |
| `/event/spreadsheet-saved` | User saves the library as a spreadsheet | How often the spreadsheet is used |
| `/event/fetch-phase0-no-csrf` | Sent from Amazon's page: the library fetcher's start-up check can't find Amazon's sign-in token on the page | Amazon's page changed, or the person isn't signed in — a fetch about to fail |
| `/event/fetch-phase0-library-fail` | Sent from Amazon's page: the start-up check's library request to Amazon fails | Amazon's library service changed or is down |
| `/event/fetch-phase0-enrich-fail` | Sent from Amazon's page: the start-up check's book-details request fails | Amazon's book-details service changed or is down |
| `/event/fetch-phase0-canary-stale` | Sent from Amazon's page: a fixed test book no longer needs the fetcher's special request header | The header is probably out of date (harmless; time to pick a new test book) |
| `/event/fetch-phase0-hash-stale` | Sent from Amazon's page: the test book fails with the special header while a normal book works | The header is out of date — books Amazon returns empty will be recovered less well |
| `/event/fetch-phase0-endpoint-fail` | Sent from Amazon's page: even a normal book doesn't come back from the book-details service | An Amazon service problem, not the header |
| `/event/fetch-phase0-canary-error` | Sent from Amazon's page: the header self-test couldn't run | The self-test itself failed |
| `/event/fetch-unknown-node-type=<type>` | Sent from Amazon's page: Amazon returns a library entry of a kind the fetcher doesn't know (`<type>` is Amazon's name for the kind — no book data) | New kinds of library entries to support |
| `/event/fetch-delisted` | Sent from Amazon's page: a book in the library has no product data at Amazon any more (delisted or unavailable) — no book identifier is sent | How often delisted books turn up |
| `/event/wishlist-fetcher-completed` | Sent from Amazon's page: the wishlist fetcher finishes | How often the wishlist is fetched |
| `/event/wishlist-item-added` | Sent from Amazon's page: "Add Book to Wishlist" adds a book | How often books are added from Amazon's pages |
| `/event/wishlist-duplicate-skipped` | Sent from Amazon's page: that book was already on the wishlist | How often people try to add a book twice |
| `/event/series-import-completed` | Sent from Amazon's page: "Add Series to Wishlist" finishes | How often series are added |
| `/event/bibliography-import-completed` | Sent from Amazon's page: adding an author's books finishes | How often authors' books are added |
| `/event/relay-channel-used` | First successful manifest upload to a new channel | Middle of the funnel — credentials actually worked end-to-end (fired server-side from the relay worker) |
| `/event/relay-channel-revoked` | User revokes their channel | Bottom of the funnel — user disconnected (fired server-side from the relay worker) |
| `/event/relay-channel-blocked` | Channel auto-blocked by rate-limit abuse detector | Abuse signal (fired server-side from the relay worker, alongside email alert) |

**The label on every count** (7.41.0 — TODO "Every count says who and which copy"; design of record
`docs/design/CODE-SET-AND-CONTRIBUTOR.md` §4). Each event above is sent as a label plus its name — e.g.
`/event/prod-library-fetcher-completed` — so real use can be told from testing. The label answers two questions, decided
in one place (`copy-rules.js` `countLabel`), for the app's counts and the bookmarklet's alike:

| | production code | dev code |
|---|---|---|
| contributor flag off | `prod-` — **real use** | `dev-` — a real person on the dev code (the dev site, a copy of the dev code) |
| contributor flag on | `contributor-prod-` | `contributor-dev-` |

- **Which code set:** the app's — readerwrangler.com and a private user's copy `prod`, the dev site and a copy of the dev
  code `dev`; on Amazon's page, the bookmarklet clicked — PROD `prod`, DEV and LOCAL `dev` (read from its link at each
  click, never stored).
- **Who:** only the contributor flag (`readerwrangler-contributor`) in that site's own storage, set by
  `?contributor=true` / `=false` in the address on any site (on/off, yes/no and set/reset work too, in any case — one
  rule for every query parameter or stored value a person sets by hand, `copy-rules.js` `switchValue`; a note typed in by hand is read the same
  way). Three states: `true` (set), `false` (turned off, or "Not me" — never asked again), no note (never asked). On
  Amazon's page the bookmarklet's menu moves the query parameter from the page's address into **amazon.com's** storage — **a third
  note there, stored only if someone turns the contributor flag on or off** (beside the "already counted" note and the
  browser's random code); the menu's one-time question on a LOCAL or DEV bookmarklet ("Set flag" / "Not me") keeps its
  answer in that same note (`true` / `false`). Off a local copy the flag changes nothing but the labels.
- `unlabeled-` — a count from a fetcher run on Amazon's page without the bookmarklet's menu (not a normal path).
- **The relay worker's own counts** (`relay-channel-used`, `-revoked`, `-blocked`) stay `prod-` / `dev-` by which server
  sent them — it can't know who.
- **Reading them in GoatCounter:** filter real use with `/event/prod-` — a plain `prod-` also catches
  `contributor-prod-`.
- **Counts from before 7.41.0 are mixed:** before 7.21.0 none had a label; from 7.21.0 the app's `dev-` meant "contributor
  mode or the dev site", and the bookmarklet's scripts' counts had no label at all (only the menu's first opening said
  `prod-` / `dev-`, by bookmarklet).

**What GoatCounter does NOT see:**
- Book titles, authors, or any library content
- Relay credentials
- Folder names or organization structure
- Any data from IndexedDB or localStorage
- User identity (no accounts, no cookies, no fingerprinting)

---

## 8. Relay Operational Security (v6.9.0)

The relay Worker includes server-side protections against abuse and monitoring for security events.

### Rate Limiting

> **As built today, this limit does NOT work as designed** (outside review 2, item 8, 2026-11-22; confirmed in the
> code, `relay-worker.js` ~909-950). Since 7.5.0 only 1 request in 5 updates the counter, and the count is saved only
> when a write is allowed — so it never passes 200, the **automatic block at 2,000 can never happen**, and past 200
> about four writes in five still go through (the reviewer measured 4,016 of 5,000 allowed). Since 7.25.0 signed writes
> mean only the key's holder can write to a cloud library, so a stranger with just the Channel ID can't flood it.
> **Decided fix** (Ron, 2026-11-26 — TODO "Relay worker: one release…"): count only signed writes; refuse every request
> over the limit; never block for good on unproven traffic (registering a key is unsigned — a working block there would
> let anyone with an ID get a cloud library blocked); exact once the pointer keeper (a Durable Object) exists. The
> account-wide daily allowance is covered by Cloudflare's paid plan at launch. The design as written below is the
> intent, not today's behavior.

Write operations (upload chunks, upload manifest, update device state) are rate-limited per channelId (design):

- **Limit**: 200 write operations per hour per channel
- **Window**: Sliding 1-hour window using KV counters with TTL
- **Enforcement**: HTTP 429 response when limit exceeded
- **Auto-blocklist**: A channel exceeding 2,000 writes in a window is permanently blocklisted (same effect as revocation)
- **Read operations**: Not rate-limited (reads are cheap and don't modify state)

### Blocklist

Revoked and abuse-flagged channels are permanently blocked:

- KV key: `blocklist:{channelId}` with no TTL
- Checked on all 7 relay handlers (upload, download, status, device-state read/write, cleanup, revoke)
- Returns HTTP 403 for all operations on blocked channels
- Entries include timestamp and reason (`user-revoked` or `rate-limit-exceeded`)

### Email Alerts

Security-relevant events trigger email alerts to the site operator via [Resend](https://resend.com/):

| Event | Alert sent |
|-------|-----------|
| Channel revoked by user | No — tracked as `/event/relay-channel-revoked` in GoatCounter instead (user revocations are normal lifecycle events, not security events) |
| Channel auto-blocklisted (rate limit abuse) | Yes (also fires `/event/relay-channel-blocked` GoatCounter event) |
| Rate limit exceeded (per-event) | No (would be noisy) |

Alerts are sent to `contact@readerwrangler.com` and include the channelId and timestamp. They do **not** include any user data, passphrase material, or encrypted content.

**Configuration**: Resend API key and alert recipient are stored as Cloudflare Worker secrets (`RESEND_API_KEY`, `ALERT_TO_EMAIL`). Alert failures are logged but do not block the primary operation — a failed alert does not prevent a revocation from completing.

### Error Reporting Approach

ReaderWrangler uses two complementary channels for error visibility:

| Channel | Scope | Examples |
|---------|-------|---------|
| **Resend email alerts** | Relay security events | Revocation, auto-blocklist |
| **GoatCounter events** | App-level usage patterns | Import/export frequency, integrity check results |

There is no application-level error reporting service (e.g., Sentry). Errors in the browser app are visible only in the user's browser console. This is a deliberate trade-off: no error telemetry means no risk of accidentally capturing user data in error payloads, but it also means the operator has limited visibility into client-side failures.

### Recommended Additions (Future)

- **Cloudflare Dashboard Notifications**: Configure Cloudflare's built-in alerts for Worker error rate spikes, KV storage limits, and billing thresholds. These complement Resend alerts with infrastructure-level monitoring.
- **Phase 2**: Edge-level protections (Cloudflare WAF rules, IP-based rate limiting) for defense-in-depth beyond the application-level checks.

---

## 9. Threat Summary

| Threat | Impact | Likelihood | Mitigation | Status |
|--------|--------|------------|------------|--------|
| Backup file accidentally shared | Full data + credential exposure | Low | User education; `.gitignore` excludes backups | Active |
| Bookmarklet code shared | Credential exposure | Low | User education | Active |
| Browser profile access (physical/malware) | Full data exposure | Medium | OS-level security; browser sandboxing | Inherent to web apps |
| channelId leaked (without passphrase) | DoS — attacker can overwrite relay data | Low | Rate limiting (200 writes/hr), revocation, blocklist | Active (v6.9.0) |
| Both credentials leaked | Full relay data compromise | Very low | Self-service revocation, data wipe, email alerts | Active (v6.9.0) |
| Relay Worker compromise (Cloudflare breach) | Attacker sees encrypted blobs | Very low | Data is AES-256-GCM encrypted; useless without passphrase | By design |
| Cost abuse (flooding relay with writes) | Increased Cloudflare bill (site operator only — no cost to users) | Low | Rate limiting (200 writes/hr, auto-blocklist at 2000), email alerts | Active (v6.9.0) |
| MITM on relay traffic | Cannot decrypt — HTTPS + AES-256-GCM | Very low | TLS (Cloudflare) + client-side encryption | Active |
| Brute-force passphrase from ciphertext | Decrypt relay data | Negligible | PBKDF2 100K iterations; passphrase is high-entropy random | By design |

---

## 10. Non-Issues

These are things that might look like security concerns but are not:

### "The source code is public"

The encryption algorithm, key derivation parameters, and relay protocol are all visible in the source code. This is intentional and correct — **security through obscurity is not security**. The system's security rests on the passphrase being secret, not on the algorithm being hidden. This follows Kerckhoffs's principle.

### "There are no user accounts"

There is no authentication system because there is no server-side state. Each user's data is isolated by their channelId and protected by their passphrase. The lack of accounts means: no password database to breach, no session tokens to steal, no account takeover attacks. This is a security advantage, not a gap.

### "Data is stored in the browser"

All web applications store data in the browser. IndexedDB and localStorage are protected by the browser's same-origin policy — only code running on `readerwrangler.com` can access ReaderWrangler's data. This is the standard security model for all web apps including banking, email, and social media.

### "The relay could be compromised"

Even if an attacker gains full access to the Cloudflare Worker and KV namespace, they see only encrypted blobs. Without the passphrase (which is never sent to or stored by the relay), the data is computationally infeasible to decrypt. The relay is a dumb pipe by design.

### "The data isn't very sensitive"

Book titles and reading preferences are not financial or medical data. However, a user's library can reveal personal interests, political views, religious beliefs, or other private information. The encryption and no-account architecture respect this — we protect the data as if it matters, because to the user, it does.

**What ReaderWrangler never touches — and the trust the bookmarklet asks for** (corrected 2026-11-26; it used to say
"never at risk, regardless of any scenario", which isn't true):

- **Your Amazon password** — ReaderWrangler never sees, stores or sends your Amazon username or password.
- **The trust** — the bookmarklet runs our code in your signed-in Amazon page and uses that sign-in only to read your
  book list (it asks Amazon's own services for it, with your sign-in). You are trusting that our site serves the code
  we publish; if our site were taken over, that trust would be misplaced until we noticed.
- **Your payment information** — no financial data of any kind is involved.
- **Your identity** — there are no accounts and no email addresses. The sync server does keep a random ID for each
  cloud library and for each browser that writes to it; neither says who you are.

### "You have to trust GitHub Pages"

You don't. ReaderWrangler's source is public, under the [MIT License with Commons Clause](../../LICENSE). You can download the entire repository (Code → Download ZIP on GitHub) and run the app locally by opening `readerwrangler.html` in your browser. No installation, no server, no command line required.

**What runs locally:** The entire app — organizing, searching, filtering, tagging, backup/restore. Your data is kept exactly as it is on readerwrangler.com: in your browser and, encrypted, in your cloud library. (Opened as a file, the app loads in about a second; before 7.31.4 a Windows PC sometimes took 20–30 seconds — the visit counter's address lacked "https:".)

**What still uses our infrastructure:** The relay (bookmarklet↔app sync and mobile pairing) communicates through a Cloudflare Worker. Self-hosted users still use this relay for data transfer. To run a fully independent setup, you can deploy your own Cloudflare Worker using the source in the `relay/` directory (free tier is sufficient). The encryption works identically regardless of which relay you use.

---

## Related Documents

- [RELAY-SECURITY-PLAN.md](../design/RELAY-SECURITY-PLAN.md) — Phased implementation plan for credential revocation, rate limiting, and abuse protection
- [DATA-SCHEMA.md](DATA-SCHEMA.md) — Complete data schema including relay credential format, KV key layout, and backup export structure
