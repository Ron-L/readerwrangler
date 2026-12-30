// backupCheck.js — 7.26.0; best effort since 7.37.0
// What Restore reads from a backup file. 7.26.0 (Ron, 2026-11-08): checked all at once, so a refusal names EVERY problem
// — never one at a time. 7.37.0 (TODO #043 "One backup writer…", build step 4 — docs/design/BACKUP-MARKERS.md §4; Ron,
// 2026-12-10: "refuse just the section. Best effort"): a Restore loads what it can and says what it couldn't. Only the
// version stamp refuses the file (it says how to read the rest); a section that isn't there — an older backup never had
// it, it says it's missing in its own place, or it's damaged — is left out, and this browser KEEPS its own (Ron's §10.13
// reversed 2026-11-08's "a missing part restores as EMPTY"). 7.40.0 (TODO #042): the items inside the sections too —
// backupItemProblems, below: a bad one is skipped and named. Pure: loaded as a classic <script> (functions become
// global, like uiHelpers.js) and require()-able in Node for unit tests (test/backupCheck.test.js).

const _isTable = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const _absent = (v) => v === undefined || v === null;
const _org = (f) => (_isTable(f.organization) ? f.organization : {});

// 7.37.0 (TODO #043, build step 1; Ron, 2026-12-10: the new writer stamps "3.0", a first number every version since 7.26
// refuses) - THE highest first number of a version stamp this Restore reads. A higher one is a backup from a newer
// ReaderWrangler: refused with its own words (BACKUP_NEWER_TEXT), so every future major change can use them. 3 since build
// step 4 — before anything writes "3.0" (the rule: no file says 3.0 until Restore reads 3.0).
const BACKUP_READS_UP_TO = 3;
const BACKUP_NEWER_TEXT = 'This backup was made by a newer version of ReaderWrangler. Reload this page to get it, then restore the backup again.';
// a version stamp's first number ("2.4" → 2), or null when it isn't a version ("3", ".3", a number, a word)
const _versionMajor = (v) => {
    const m = typeof v === 'string' && /^(\d+)\.\d/.exec(v);
    return m ? Number(m[1]) : null;
};
// THE answer to "can this version read a file (or a cloud copy) with this stamp?" — 2.x up to BACKUP_READS_UP_TO
// (the load, readerwrangler.js loadLibrary, asks it too: Restore and Import read the same stamps)
const backupVersionReadable = (v) => { const n = _versionMajor(v); return n !== null && n >= 2 && n <= BACKUP_READS_UP_TO; };
const _isMarker = (v) => _isTable(v) && v.missing === true;   // {"missing": true, "why": …} — a section that says it isn't there

// THE list of a backup's sections. `words`: what a refusal reads ("its folders"); `noun`: what the Restore question calls
// it ("folders" — "your folders"; `one`: it's one thing, "it isn't"); `mayBeMissing`: a marker may stand in its place
// (`place(file)` — for the list of books and the collections the section's own object, not its items); `ok`: the right kind.
const BACKUP_PARTS = [
    { id: 'version', words: 'its version stamp', get: f => f.schemaVersion, ok: v => _versionMajor(v) !== null && _versionMajor(v) >= 2 },
    { id: 'books', words: 'its list of books', noun: 'books', mayBeMissing: true, place: f => f.books,
      get: f => (_isTable(f.books) ? f.books.items : f.books), ok: Array.isArray },
    { id: 'organization', words: 'its organization', get: f => f.organization, ok: _isTable },
    { id: 'folders', words: 'its folders', noun: 'folders', mayBeMissing: true, orgKey: 'folders', ok: Array.isArray },
    { id: 'bookLists', words: 'its Book Lists', noun: 'Book Lists', mayBeMissing: true, orgKey: 'bookLists', ok: Array.isArray },
    { id: 'savedSearches', words: 'its Searches', noun: 'Searches', mayBeMissing: true, orgKey: 'savedSearches', ok: Array.isArray },
    { id: 'tagRegistry', words: 'its tag list', noun: 'tag list', one: true, mayBeMissing: true, orgKey: 'tagRegistry', ok: _isTable },
    { id: 'blankImageBooks', words: 'its list of blank covers', noun: 'list of blank covers', one: true, mayBeMissing: true,
      orgKey: 'blankImageBooks', ok: Array.isArray },
    { id: 'explorerSettings', words: 'its view settings', noun: 'view settings', mayBeMissing: true, orgKey: 'explorerSettings', ok: _isTable },
    { id: 'collections', words: 'its collections', noun: 'collections', mayBeMissing: true, get: f => f.collections,
      ok: v => _isTable(v) && Array.isArray(v.items) },
    { id: 'relay', words: 'its Cloud Sync credentials', noun: 'Cloud Sync credentials', mayBeMissing: true, get: f => f.relay, ok: _isTable },
];
const _value = (part, f) => (part.orgKey ? _org(f)[part.orgKey] : part.get(f));
const _place = (part, f) => (part.orgKey ? _org(f)[part.orgKey] : part.place ? part.place(f) : part.get(f));
const _part = (id) => BACKUP_PARTS.find(p => p.id === id);

// The problems that refuse a parsed backup: [{ words, issue: 'missing' | 'unreadable' | 'newer' }] ([] = fine). Since
// 7.37.0 only the version stamp — the one section that says how to read the others (Ron, 2026-12-10: keep refusing a file
// with none). A newer ReaderWrangler's stamp is its own problem: how to read the rest is that version's.
const backupProblems = (file) => {
    const f = _isTable(file) ? file : {};
    const v = f.schemaVersion;
    if (_absent(v)) return [{ words: 'its version stamp', issue: 'missing' }];
    const major = _versionMajor(v);
    if (major !== null && major > BACKUP_READS_UP_TO) return [{ words: 'its version stamp', issue: 'newer' }];
    return backupVersionReadable(v) ? [] : [{ words: 'its version stamp', issue: 'unreadable' }];
};

// The organization a restore applies: the backup's own sections that are THERE and usable. One that isn't — absent,
// marked missing, or damaged — is left out, so the load keeps this browser's (Ron, 2026-12-10 §10.13). A new object — the
// file is never changed; the parts the list doesn't know (the theme, the dates…) are kept as they are.
const backupOrganization = (file) => {
    const f = _isTable(file) ? file : {};
    const org = { ..._org(f) };
    for (const part of BACKUP_PARTS) {
        if (part.orgKey && _sectionState(part, f) !== 'present') delete org[part.orgKey];
    }
    return org;
};

// "a", "a and b", "a, b and c"
const _listWords = (ws) => (ws.length <= 1 ? ws.join('') : `${ws.slice(0, -1).join(', ')} and ${ws[ws.length - 1]}`);

// The refusal a person reads — every problem named at once.
const backupRefusalText = (problems) => {
    if (problems.some(p => p.issue === 'newer')) return BACKUP_NEWER_TEXT;
    const missing = problems.filter(p => p.issue === 'missing').map(p => p.words);
    const unreadable = problems.filter(p => p.issue === 'unreadable').map(p => p.words);
    const clauses = [];
    if (missing.length) clauses.push(`it's missing ${_listWords(missing)}`);
    if (unreadable.length) clauses.push(`${_listWords(unreadable)} ${unreadable.length > 1 ? "aren't" : "isn't"} readable`);
    return `This backup can't be restored: ${clauses.join(', and ')}. Nothing was changed.\n\nChoose a backup made with File → Save Backup.`;
};

// THE reading of what a file says it is — its markers, at its top (7.36.0, TODO #140 "The demo knows it's the demo";
// decided Ron + Claude, 2026-12-09). Restore reads them HERE and nowhere else: the demo ("demo": true — the exact value, so
// a hand-edited word or number stays a normal backup); incomplete (a section that says it's missing, in its own place);
// shareable (no key) — as properties, never exclusive.
// 7.37.0 (#043, build step 1 — BACKUP-MARKERS.md §4): it answers every property, worked out from the sections themselves:
//   demo        — "demo": true at the top
//   sections    — each section's state, by id: 'present' · 'absent' (an older backup never had it: "not in this backup")
//                 · 'marked' (it says it's missing, in its own place) · 'damaged' (there, but not the right kind; an
//                 organization that isn't an object damages each of its sections)
//   missing     — the marked and damaged ones, in the list's order: [{ section, words, noun, why, how: 'marked' | 'damaged' }]
//   complete    — nothing missing ("incomplete" comes only from the file — Ron, 2026-12-22, decided item 3)
//   keyLeftOut  — no Cloud Sync Key inside (shareable): "relay": {"leftOut": true}, or {} (the published Demo Library), or
//                 none at all
//   counts      — { books, folders (the Inbox not counted — countFolders), bookLists, searches }; null where not usable
const BACKUP_MARKED_WHY = "couldn't be read";
const countFolders = (folders) => (Array.isArray(folders) ? folders.filter(x => x && x.id !== '__inbox__').length : 0);
const _sectionState = (part, f) => {
    if (part.mayBeMissing && _isMarker(_place(part, f))) return 'marked';
    if (part.orgKey && !_absent(f.organization) && !_isTable(f.organization)) return 'damaged';
    const v = _value(part, f);
    if (_absent(v)) return 'absent';
    return part.ok(v) ? 'present' : 'damaged';
};
const backupMarkers = (file) => {
    const f = _isTable(file) ? file : {};
    const sections = {};
    const missing = [];
    for (const part of BACKUP_PARTS) {
        if (!part.mayBeMissing) continue;
        const state = _sectionState(part, f);
        sections[part.id] = state;
        if (state === 'marked') {
            const why = _place(part, f).why;
            missing.push({ section: part.id, words: `your ${part.noun}`, noun: part.noun,
                           why: typeof why === 'string' && why ? why : BACKUP_MARKED_WHY, how: 'marked' });
        } else if (state === 'damaged') {
            missing.push({ section: part.id, words: `your ${part.noun}`, noun: part.noun, why: 'damaged', how: 'damaged' });
        }
    }
    const usable = (id, count) => (sections[id] === 'present' ? count() : null);
    const org = _org(f);
    return {
        demo: f.demo === true,
        sections,
        missing,
        complete: missing.length === 0,
        keyLeftOut: !(sections.relay === 'present' && f.relay.channelId),
        counts: {
            books: usable('books', () => f.books.items.length),
            folders: usable('folders', () => countFolders(org.folders)),
            bookLists: usable('bookLists', () => org.bookLists.length),
            searches: usable('savedSearches', () => org.savedSearches.length),
        },
    };
};

// ===== The items inside a backup (7.40.0 — TODO #042 "Restore checks every book, folder and list inside a backup — skip a
// bad one and say so"; Ron, 2026-12-29, "Restore, made whole" decided item 1) =====
// The parts check above looks at the sections; this looks inside the ones that are THERE (a section absent, marked or
// damaged is the parts check's, and left as it is). The rule for whole parts, one level down: only what can't be used is
// skipped (an item that isn't one, one with no ID, a second with the same ID, a list of books that isn't a list); what can
// be mended without guessing is mended (a Search with no position goes to the end; a folder whose parent is gone goes to
// the top level); a missing optional detail takes its normal empty value (no list of books → an empty one, no parent →
// the top level, no name → "(unnamed)", the Restore question's own word for a nameless one). Nothing usable left → the
// file is refused, as today. The same list-driven style as BACKUP_PARTS: one row per kind of item. Each `mend` returns
// the item itself when there's nothing to mend.
const _hasId = (v) => typeof v === 'string' && v !== '';
const _absentOr = (v, ok) => _absent(v) || ok(v);
const UNNAMED = '(unnamed)';
const _bookIds = (x) => (_absent(x.bookIds) ? { ...x, bookIds: [] } : x);
const _named = (x) => (typeof x.name === 'string' ? x : { ...x, name: UNNAMED });
const BACKUP_ITEMS = [
    { part: 'books', one: 'book', many: 'books', put: (f, v) => ({ ...f, books: { ...f.books, items: v } }),
      id: x => x.asin, name: x => x.title },
    { part: 'folders', one: 'folder', many: 'folders', id: x => x.id, name: x => x.name,
      usable: x => _absentOr(x.bookIds, Array.isArray),
      mend: x => { const y = _named(_bookIds(x)); return y.parentId === undefined ? { ...y, parentId: null } : y; } },
    { part: 'bookLists', one: 'Book List', many: 'Book Lists', id: x => x.id, name: x => x.name,
      usable: x => _absentOr(x.bookIds, Array.isArray), mend: x => _named(_bookIds(x)) },
    { part: 'savedSearches', one: 'Search', many: 'Searches', id: x => x.id, name: x => x.name,
      usable: x => _absentOr(x.filters, _isTable), mend: x => _named(_absent(x.filters) ? { ...x, filters: {} } : x) },
    // the tag list is a table (tag → its entry), not a list: an entry's ID is its tag, and it needs a name (its label)
    { part: 'tagRegistry', one: 'tag', many: 'tags', table: true,
      usable: x => typeof x.label === 'string' && x.label !== '', unusable: 'noName' },
];
const _itemPart = (part) => BACKUP_ITEMS.find(p => p.part === part);
const _finite = (v) => typeof v === 'number' && Number.isFinite(v);

// { file, skipped, mended, usable } — the file with what can't be used taken out and what can be mended mended (a new
// object; the file given is never changed); what was skipped [{ part, reason: 'unreadable' | 'noId' | 'duplicate' |
// 'noName', name }] and what was mended [{ part, what: 'position' | 'parent' | 'name', name }], in the file's order;
// usable: false when items were skipped and nothing is left to restore (no book, folder, Book List, Search or tag).
const backupItemProblems = (file) => {
    const f0 = _isTable(file) ? file : {};
    const skipped = [];
    const mended = [];
    const out = {};                       // part → its new list (or table), for the parts that changed
    for (const P of BACKUP_ITEMS) {
        const part = _part(P.part);
        if (_sectionState(part, f0) !== 'present') continue;
        const nameOf = (x) => (typeof (P.name && P.name(x)) === 'string' && P.name(x) ? P.name(x) : null);
        let changed = false;
        const skip = (reason, name) => { skipped.push({ part: P.part, reason, name }); changed = true; };
        if (P.table) {
            const kept = {};
            for (const [key, x] of Object.entries(_value(part, f0))) {
                if (!_isTable(x)) skip('unreadable', key);
                else if (!P.usable(x)) skip(P.unusable, key);
                else kept[key] = x;
            }
            if (changed) out[P.part] = kept;
            continue;
        }
        const seen = new Set();
        let kept = [];
        for (const x of _value(part, f0)) {
            if (!_isTable(x)) { skip('unreadable', null); continue; }
            const id = P.id(x);
            if (!_hasId(id)) { skip('noId', nameOf(x)); continue; }
            if (seen.has(id)) { skip('duplicate', nameOf(x)); continue; }
            if (P.usable && !P.usable(x)) { skip('unreadable', nameOf(x)); continue; }
            seen.add(id);
            const m = P.mend ? P.mend(x) : x;
            if (m !== x) {
                changed = true;
                if (m.name !== x.name) mended.push({ part: P.part, what: 'name', name: m.name });
            }
            kept.push(m);
        }
        const mend = (what, bad, fix) => {
            kept = kept.map(x => {
                if (!bad(x)) return x;
                mended.push({ part: P.part, what, name: x.name });
                changed = true;
                return fix(x);
            });
        };
        if (P.part === 'savedSearches') {
            // a Search with no number position goes to the end, in the file's order (never NaN: the load takes the largest
            // position — readerwrangler.js loadLibrary)
            let next = Math.max(-1, ...kept.filter(s => _finite(s.position)).map(s => s.position)) + 1;
            mend('position', s => !_finite(s.position), s => ({ ...s, position: next++ }));
        }
        if (P.part === 'folders') {
            // a folder whose parent isn't among the folders kept goes to the top level (else it hangs from nothing, unseen)
            const ids = new Set(kept.map(x => x.id));
            mend('parent', x => x.parentId !== null && !ids.has(x.parentId), x => ({ ...x, parentId: null }));
        }
        if (changed) out[P.part] = kept;
    }
    let f = f0;
    for (const P of BACKUP_ITEMS) {
        if (!(P.part in out)) continue;
        f = P.put ? P.put(f, out[P.part]) : { ...f, organization: { ..._org(f), [_part(P.part).orgKey]: out[P.part] } };
    }
    const fm = backupMarkers(f);
    const o = _org(f);
    const some = (id, n) => fm.sections[id] === 'present' && n() > 0;
    const anything = (fm.counts.books || 0) > 0 || (fm.counts.folders || 0) > 0 || (fm.counts.bookLists || 0) > 0
        || (fm.counts.searches || 0) > 0 || some('tagRegistry', () => Object.keys(o.tagRegistry).length);
    return { file: f, skipped, mended, usable: skipped.length === 0 || anything };
};

// The lines that say what was skipped — one per kind of item and reason, the first three by name; past three in all,
// where to see every one. Shown above the Restore question's table and in its receipt (RESTORE_WORDS.skipped).
const SKIPPED_SHOWN = 3;
const _skippedReason = { unreadable: () => "that couldn't be read", noId: () => 'that had no ID',
    duplicate: (P) => `that had the same ID as another ${P.one}`, noName: () => 'that had no name' };
const _skippedLines = (skipped) => {
    const groups = [];
    for (const s of skipped || []) {
        let g = groups.find(x => x.part === s.part && x.reason === s.reason);
        if (!g) groups.push(g = { part: s.part, reason: s.reason, items: [] });
        g.items.push(s);
    }
    const lines = groups.map(g => {
        const P = _itemPart(g.part);
        const n = g.items.length;
        const names = g.items.filter(s => s.name).slice(0, SKIPPED_SHOWN).map(s => `“${s.name}”`);
        const more = n - names.length;
        const named = names.length ? `: ${names.join(', ')}${more > 0 ? ` and ${_n(more)} more` : ''}` : '';
        return `Skipped ${_n(n)} ${n === 1 ? P.one : P.many} ${_skippedReason[g.reason](P)}${named}.`;
    });
    if ((skipped || []).length > SKIPPED_SHOWN) lines.push('Help → Diagnostics lists every one.');
    return lines;
};
// The refusal when nothing usable is left: what was skipped, then the refusal's usual ending (as backupRefusalText's)
const backupNothingUsableText = (skipped) => "This backup can't be restored: nothing in it could be used. "
    + `${_skippedLines(skipped).filter(l => l.startsWith('Skipped')).join(' ')} Nothing was changed.\n\nChoose a backup made with File → Save Backup.`;

// (7.36.0's withBackupMarkers — a Save Backup of the demo marked "demo": true, its key left out — went in #206 step B: Save
// Backup is built by the one writer, backupWriter.js, which has the rule; BWRITE-004.)

// Save Backup's receipt for an incomplete backup (#206; Ron, 2026-12-24, decided item 1): it names EXACTLY what's missing,
// from the same list of parts — and the same nouns — as the Restore question's "It's an incomplete backup" line, so the two
// always say the same. null for a file that is complete. (The app adds "→ <file name>".)
const savedIncompleteText = (file) => {
    const marked = backupMarkers(file).missing;
    if (!marked.length) return null;
    const one = marked.length === 1 && _part(marked[0].section).one;
    return `Saved an incomplete backup — your ${_listWords(marked.map(x => x.noun))} couldn't be read, so ${one ? "it isn't" : "they aren't"} in it.`;
};

// ===== The Restore question and its receipt (7.37.0 — #043 build step 4; #021 items 1, 2 and 5) =====
// Ron's table (2026-12-22, decided item 6) replaces "exactly as they were" and the two "Not in this backup" lines: one row
// per part of the library, columns Now · After restoring · Removed · Added · What happens. ALL the words are here, in one
// place (docs/design/GLOSSARY.md lists them); the dialog (readerwrangler.js) only lays them out.
const _n = (n) => Number(n).toLocaleString('en-US');
const RESTORE_WORDS = Object.freeze({
    columns: ['Now', 'After restoring', 'Removed', 'Added', 'What happens'],
    rows: Object.freeze({
        books: 'Books', changedBooks: "Books you've changed since this backup (tags, notes, rating)",
        movedBooks: 'Books that go back to a different folder', folders: 'Folders', bookLists: 'Book Lists',
        listEntries: 'Books in Book Lists', searches: 'Searches', tags: 'Tags',
    }),
    happens: Object.freeze({
        replaced: "Replaced by the backup's", added: 'Added from the backup', absent: 'Unchanged — not in this backup',
        marked: "Unchanged — couldn't be read when this backup was saved", damaged: 'Unchanged — this part of the file is damaged',
        none: '—',
    }),
    changedBooks: (n) => (n === 1 ? "The backup's details replace yours for this book" : `The backup's details replace yours for these ${_n(n)} books`),
    movedBooks: (n) => (n === 1 ? '1 book returns to the folder it was in then' : `${_n(n)} books return to the folder they were in then`),
    waiting: (n) => (n === 1 ? "1 entry points to a book not yet in your library, so it isn't shown yet"
        : `${_n(n)} entries point to books not yet in your library, so they aren't shown yet`),
    complete: "It's a complete backup.",
    demo: 'This is the Demo Library.',
    incomplete: (nouns, one) => ({ strong: "It's an incomplete backup.", text: `When it was saved, your ${_listWords(nouns)} couldn't be read, `
        + `so ${one ? "it isn't" : "they aren't"} in it. Restoring keeps the ones you have now — that can leave books and folders `
        + "that don't match. If the library looks wrong afterwards, restore a complete backup, or reset the app." }),
    damaged: (nouns) => ({ strong: "Part of this backup can't be read:", text: `its ${_listWords(nouns)}. Restoring keeps the ones you `
        + 'have now, and brings everything else.' }),
    noBooks: (n, withFolders) => ({ strong: 'This backup has no books.', text: `Restoring keeps the ${_n(n)} book${n === 1 ? '' : 's'} you `
        + `have now${withFolders ? " and puts them in the backup's folders where they match; the others go to the Inbox" : ''}.` }),
    keyLeftOut: (keyHere) => (keyHere ? "It doesn't include Cloud Sync credentials — ReaderWrangler keeps using the ones in this browser."
        : "It doesn't include Cloud Sync credentials. You can set up Cloud Sync afterwards."),
    undone: (parts) => `Changes made since the backup to what's replaced — ${parts.join(', ')} — are undone.`,
    removedLead: "Restoring removes these — they aren't in this backup:",
    removedNames: (n, one, many, names) => `${_n(n)} ${n === 1 ? one : many}: ${names}`,
    removedBooks: (n) => `${_n(n)} book${n === 1 ? '' : 's'} you have now ${n === 1 ? "isn't" : "aren't"} in this backup.`,
    showThem: 'Show them', hideThem: 'Hide them',
    keepACopy: "Want to keep a copy of today's state? Save a backup first — then this restore is fully reversible.",
    noBooksRefusal: 'This backup has your folders but no books. Import your books first, then restore it again.',
    // the receipt ("Backup Restored"), after the question has closed
    keptBooks: (n, withFolders) => `Your ${_n(n)} book${n === 1 ? ' is' : 's are'} kept — the backup has none.`
        + (withFolders ? " They're in the backup's folders where they match; the others are in the Inbox." : ''),
    // 7.40.0 (TODO #042, decided item 1) - what was skipped inside the backup (backupItemProblems): above the table and in
    // the receipt
    skipped: (list) => _skippedLines(list),
    keptExcept: (nouns, reason) => `Restored, except your ${_listWords(nouns)} — ${({
        marked: "the backup's couldn't be read", damaged: 'that part of the file is damaged', absent: "they aren't in this backup",
    })[reason]}, so you have the ones from before.`,
    // 7.40.0 (TODO #044 "Restore from Cloud Sync"; Ron, 2026-12-29, decided item 3) - a restore from the cloud library: the
    // same question and receipt, in the cloud's words — "your cloud library" where a file's say "the backup" — dated at the
    // top, and never the line about the key (the one in this browser opened it). Only what differs is here; restoreWordsFor
    // lays it over the file's.
    cloud: Object.freeze({
        title: 'Restore your cloud library?',
        asOf: (date, now = new Date()) => (_dayAndTime(date, now) ? `Your cloud library, as of ${_dayAndTime(date, now)}` : 'Your cloud library'),
        rows: Object.freeze({ changedBooks: "Books you've changed since then (tags, notes, rating)" }),
        happens: Object.freeze({
            replaced: "Replaced by your cloud library's", added: 'Added from your cloud library', absent: 'Unchanged — not in your cloud library',
            marked: "Unchanged — couldn't be read when your cloud library was saved", damaged: 'Unchanged — this part of your cloud library is damaged',
        }),
        changedBooks: (n) => (n === 1 ? "Your cloud library's details replace yours for this book" : `Your cloud library's details replace yours for these ${_n(n)} books`),
        complete: null,
        undone: (parts) => `Changes made since then to what's replaced — ${parts.join(', ')} — are undone.`,
        removedLead: "Restoring removes these — they aren't in your cloud library:",
        removedBooks: (n) => `${_n(n)} book${n === 1 ? '' : 's'} you have now ${n === 1 ? "isn't" : "aren't"} in your cloud library.`,
        receipt: (n) => `${_n(n)} book${n === 1 ? '' : 's'} restored from your cloud library.`,
        // the hold after an empty start (Ron, 2026-12-29, decided item 4): an empty library, a key and a copy in the cloud —
        // nothing is sent until the person chooses (readerwrangler.js, the hold's <Dialog>)
        hold: Object.freeze({
            title: 'Bring your library back?',
            line: (date, books, folders, now = new Date()) => `Your cloud library has your library from ${_day(date, now) || 'before'} — `
                + `${_n(books)} book${books === 1 ? '' : 's'}${folders > 0 ? `, ${_n(folders)} folder${folders === 1 ? '' : 's'}` : ''}. Bring it back?`,
            notSent: "Until you choose, changes stay in this browser and aren't sent to your cloud library.",
            // (Ron, 2026-12-30: "Restore from Relay" until the Cloud Sync rename changes every place at once — on its list)
            restore: 'Restore from Relay', file: 'Restore backup file…', fresh: 'Start fresh',
        }),
        keptExcept: (nouns, reason) => `Restored, except your ${_listWords(nouns)} — ${({
            marked: "your cloud library's couldn't be read", damaged: 'that part of your cloud library is damaged', absent: "they aren't in your cloud library",
        })[reason]}, so you have the ones from before.`,
    }),
});
// The words for a restore from `source` ('file' — the default — or 'cloud'): the file's, with the cloud's laid over them
const restoreWordsFor = (source) => {
    if (source !== 'cloud') return RESTORE_WORDS;
    const C = RESTORE_WORDS.cloud;
    return { ...RESTORE_WORDS, ...C, rows: { ...RESTORE_WORDS.rows, ...C.rows }, happens: { ...RESTORE_WORDS.happens, ...C.happens } };
};
// "today 4:12 PM" · "yesterday 9:05 AM" · "Dec 27, 9:30 PM" · "Jun 2, 2025, 8:00 AM" ('' for no date) — calendar days in
// local time, the one count (uiHelpers.js calendarDaysBetween)
const _calendarDays = (typeof module !== 'undefined' && module.exports) ? require('./uiHelpers.js').calendarDaysBetween
    : calendarDaysBetween;   // eslint-disable-line no-undef
// "today" · "yesterday" · "Dec 27" · "Jun 2, 2025" ('' for no date)
const _day = (date, now) => {
    const d = date == null ? null : new Date(date);
    if (!d || isNaN(d.getTime())) return '';
    const days = _calendarDays(d, now);
    if (days <= 0) return 'today';
    if (days === 1) return 'yesterday';
    return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', ...(d.getFullYear() !== now.getFullYear() ? { year: 'numeric' } : {}) });
};
const _dayAndTime = (date, now) => {
    const day = _day(date, now);
    if (!day) return '';
    const time = new Date(date).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
    return day === 'today' || day === 'yesterday' ? `${day} ${time}` : `${day}, ${time}`;
};

// What a Restore of `file` would do to this browser's library — the question's table, its lines and the receipt's, worked
// out once (pure; tested in Node). here: { books (the app's books), folders, bookLists, savedSearches, tagRegistry, keyHere };
// unpack: the one book unpacker (bookFields.js unpackBook). Returns { markers, noBooks, rows, lines, keyLine, undone,
// removedNames, removedBooks, waiting, kept }.
// opts.skipped: what backupItemProblems took out of the file (its lines go above the table and into the receipt).
// opts.source: 'cloud' for a restore from the cloud library (its words — restoreWordsFor); the preview hands the dialog
// the words it used (`words`).
const restorePreview = (file, here, unpack, opts = {}) => {
    const f = _isTable(file) ? file : {};
    const h = here || {};
    const skippedLines = W_skipped(opts.skipped);
    const m = backupMarkers(f);
    const S = m.sections;
    const W = restoreWordsFor(opts.source);
    const org = _org(f);
    const active = (list) => (list || []).filter(b => b && !b.isDeleted);
    const ids = (list) => new Set(list.map(x => x.id));
    const minus = (a, b) => [...a].filter(x => !b.has(x));

    // the books: the file's — or, when it brings none (absent, marked, damaged, or an empty list), the ones here (B.5)
    const noBooks = !(m.counts.books > 0);
    const hereBooks = h.books || [];
    const fileBooks = noBooks ? [] : f.books.items.map(unpack);
    const booksAfter = noBooks ? hereBooks : fileBooks;
    const state = (id) => (id === 'books' && noBooks && S.books === 'present' ? 'absent' : S[id]);
    const happens = (st, now, after) => (st !== 'present' ? st : now > 0 ? 'replaced' : after > 0 ? 'added' : 'none');
    const row = (id, st, now, after, removed, added) => ({ id, label: W.rows[id], now, after, removed, added,
        happens: happens(st, now, after), says: W.happens[happens(st, now, after)] });

    // every book counts, the Trash's too (as the receipt's "N books restored" does)
    const rows = [];
    const hereAll = ids(hereBooks);
    const fileAll = ids(fileBooks);
    const hereActive = ids(active(hereBooks));
    const booksRow = noBooks ? row('books', state('books'), hereAll.size, hereAll.size, 0, 0)
        : row('books', 'present', hereAll.size, fileAll.size, minus(hereAll, fileAll).length, minus(fileAll, hereAll).length);
    rows.push(booksRow);
    const booksReplaced = booksRow.happens === 'replaced';
    if (booksReplaced) {
        const own = (b) => JSON.stringify([[...(b.tags || [])].sort(), b.userNote || '', b.myRating || 0, b.priceTrigger ?? null]);
        const fileById = new Map(fileBooks.map(b => [b.id, b]));
        const changed = hereBooks.filter(b => b && fileById.has(b.id) && own(b) !== own(fileById.get(b.id))).length;
        if (changed > 0) rows.push({ id: 'changedBooks', label: W.rows.changedBooks, says: W.changedBooks(changed), count: changed });
    }

    const foldersNow = (h.folders || []).filter(x => x && x.id !== '__inbox__');
    const foldersIn = S.folders === 'present' ? org.folders.filter(x => x && x.id !== '__inbox__') : foldersNow;
    if (S.folders === 'present') {
        // a book here that the library keeps, in a different set of folders in the backup (in none: the Inbox)
        const placesOf = (folders) => {
            const at = new Map();
            for (const fo of folders || []) for (const id of (fo && fo.bookIds) || []) at.set(id, [...(at.get(id) || []), fo.id]);
            return (id) => JSON.stringify([...new Set(at.get(id) || ['__inbox__'])].sort());
        };
        const now = placesOf(h.folders);
        const then = placesOf(org.folders);
        const afterIds = ids(active(booksAfter));
        const moved = [...hereActive].filter(id => afterIds.has(id) && now(id) !== then(id)).length;
        if (moved > 0) rows.push({ id: 'movedBooks', label: W.rows.movedBooks, says: W.movedBooks(moved), count: moved });
    }
    const removedFolders = S.folders === 'present' ? foldersNow.filter(x => !ids(foldersIn).has(x.id)) : [];
    rows.push(row('folders', S.folders, foldersNow.length, foldersIn.length, removedFolders.length,
        S.folders === 'present' ? minus(ids(foldersIn), ids(foldersNow)).length : 0));

    const listsNow = h.bookLists || [];
    const listsAfter = S.bookLists === 'present' ? org.bookLists.filter(Boolean) : listsNow;
    const removedLists = S.bookLists === 'present' ? listsNow.filter(x => !ids(listsAfter).has(x.id)) : [];
    rows.push(row('bookLists', S.bookLists, listsNow.length, listsAfter.length, removedLists.length,
        S.bookLists === 'present' ? minus(ids(listsAfter), ids(listsNow)).length : 0));
    const entries = (lists) => new Set(lists.flatMap(l => (l.bookIds || []).map(b => `${l.id}\u0000${b}`)));
    const entriesNow = entries(listsNow);
    const entriesAfter = entries(listsAfter);
    const allAfter = ids(booksAfter);
    const waiting = listsAfter.reduce((n, l) => n + (l.bookIds || []).filter(b => !allAfter.has(b)).length, 0);
    const entriesRow = row('listEntries', S.bookLists, entriesNow.size, entriesAfter.size,
        S.bookLists === 'present' ? minus(entriesNow, entriesAfter).length : 0, S.bookLists === 'present' ? minus(entriesAfter, entriesNow).length : 0);
    if (waiting > 0) entriesRow.waiting = W.waiting(waiting);
    rows.push(entriesRow);

    const searchesNow = h.savedSearches || [];
    const searchesAfter = S.savedSearches === 'present' ? org.savedSearches.filter(Boolean) : searchesNow;
    const removedSearches = S.savedSearches === 'present' ? searchesNow.filter(x => !ids(searchesAfter).has(x.id)) : [];
    rows.push(row('searches', S.savedSearches, searchesNow.length, searchesAfter.length, removedSearches.length,
        S.savedSearches === 'present' ? minus(ids(searchesAfter), ids(searchesNow)).length : 0));

    const tagsNow = new Set(Object.keys(h.tagRegistry || {}));
    const tagsAfter = S.tagRegistry === 'present' ? new Set(Object.keys(org.tagRegistry)) : tagsNow;
    rows.push(row('tags', S.tagRegistry, tagsNow.size, tagsAfter.size,
        S.tagRegistry === 'present' ? minus(tagsNow, tagsAfter).length : 0, S.tagRegistry === 'present' ? minus(tagsAfter, tagsNow).length : 0));

    // the lines above the table: what kind of file it is (#021 item 5) — read from its markers, never its name
    const lines = [];
    const marked = m.missing.filter(x => x.how === 'marked');
    const damaged = m.missing.filter(x => x.how === 'damaged');
    if (m.demo) lines.push({ text: W.demo });
    else if (m.complete && W.complete) lines.push({ text: W.complete });
    if (marked.length) lines.push(W.incomplete(marked.map(x => x.noun), marked.length === 1 && _part(marked[0].section).one));
    if (damaged.length) lines.push(W.damaged(damaged.map(x => x.noun)));
    if (noBooks && hereAll.size > 0) lines.push(W.noBooks(hereAll.size, S.folders === 'present'));
    for (const text of skippedLines) lines.push({ text, skipped: true });

    const byPart = { folders: 'folder moves', bookLists: 'Book List contents' };
    const undone = [];
    for (const r of rows) if (r.happens === 'replaced' && byPart[r.id]) undone.push(byPart[r.id]);
    if (booksReplaced) undone.push('tags', 'notes');

    // what the receipt says was kept: a part this browser has, that the file didn't bring
    const kept = [];
    const hasHere = { folders: foldersNow.length, bookLists: listsNow.length, savedSearches: searchesNow.length, tagRegistry: tagsNow.size };
    for (const id of ['folders', 'bookLists', 'savedSearches', 'tagRegistry']) {
        if (S[id] !== 'present' && hasHere[id] > 0) kept.push({ noun: _part(id).noun, reason: S[id] });
    }

    return {
        markers: m, noBooks, rows, lines, undone, kept, skippedLines, words: W, source: opts.source === 'cloud' ? 'cloud' : 'file',
        keyLine: opts.source !== 'cloud' && !m.demo && m.keyLeftOut ? W.keyLeftOut(!!h.keyHere) : null,
        removedNames: { folders: removedFolders.map(x => x.name), bookLists: removedLists.map(x => x.name),
                        searches: removedSearches.map(x => x.name) },
        removedBooks: booksReplaced ? hereBooks.filter(b => b && !fileAll.has(b.id))
            .map(b => ({ id: b.id, title: b.title || '', author: b.author || '' })) : [],
        keptBooks: noBooks ? hereAll.size : 0,
        foldersRestored: S.folders === 'present',
    };
};

// The receipt's lines ("Backup Restored"): what was kept, one line per reason — on screen after the question has closed.
const W_skipped = (list) => RESTORE_WORDS.skipped(list || []);
const restoreReceiptLines = (preview) => {
    const W = preview.words || RESTORE_WORDS;
    const out = [...(preview.skippedLines || [])];
    if (preview.noBooks && preview.keptBooks > 0) out.push(W.keptBooks(preview.keptBooks, preview.foldersRestored));
    for (const reason of ['marked', 'damaged', 'absent']) {
        const nouns = preview.kept.filter(k => k.reason === reason).map(k => k.noun);
        if (nouns.length) out.push(W.keptExcept(nouns, reason));
    }
    return out;
};

// Node export for unit tests (no-op in the browser classic-script context).
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { BACKUP_PARTS, BACKUP_READS_UP_TO, BACKUP_NEWER_TEXT, RESTORE_WORDS, backupProblems, backupOrganization,
        backupRefusalText, backupMarkers, backupVersionReadable, savedIncompleteText, countFolders, restorePreview,
        restoreReceiptLines, backupItemProblems, backupNothingUsableText, BACKUP_ITEMS, restoreWordsFor };
}
