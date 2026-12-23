// backupCheck.js — 7.26.0
// What Restore needs from a backup file — checked all at once, so the message names EVERY problem (Ron, 2026-11-08:
// never refuse at the first one and make the person fix them one at a time). Ron's rules: Restore replaces everything
// but the Cloud Sync credentials (those merge only after asking); a part that's missing or empty restores as EMPTY,
// never as "keep what's here"; a backup is refused only when that would leave the library unusable, or when a part is
// there but isn't the right kind. Checks the parts, not the items inside them (TODO "Restore checks every book, folder
// and list inside a backup…"). Pure: loaded as a classic <script> (functions become global, like uiHelpers.js) and
// require()-able in Node for unit tests (test/backupCheck.test.js).

const _isTable = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const _absent = (v) => v === undefined || v === null;
const _org = (f) => (_isTable(f.organization) ? f.organization : {});
const _booksCarryTags = (f) => {
    const items = f.books && f.books.items;
    return Array.isArray(items) && items.some(b => b && Array.isArray(b.tags) && b.tags.length > 0);
};

// 7.37.0 (TODO #043 "One backup writer…", build step 1; Ron, 2026-12-10: the new writer stamps "3.0", a first number every
// version since 7.26 refuses) - THE highest first number of a version stamp this Restore reads. A higher one is a backup
// from a newer ReaderWrangler: refused with its own words (BACKUP_NEWER_TEXT), so every future major change can use them.
// Step 4 raises it to 3 — before anything writes "3.0" (the rule: no file says 3.0 until Restore reads 3.0).
const BACKUP_READS_UP_TO = 2;
const BACKUP_NEWER_TEXT = 'This backup was made by a newer version of ReaderWrangler. Reload this page to get it, then restore the backup again.';
// a version stamp's first number ("2.4" → 2), or null when it isn't a version ("3", ".3", a number, a word)
const _versionMajor = (v) => {
    const m = typeof v === 'string' && /^(\d+)\.\d/.exec(v);
    return m ? Number(m[1]) : null;
};
const _isMarker = (v) => _isTable(v) && v.missing === true;   // {"missing": true, "why": …} — a section that says it isn't there

// THE list of a backup's parts. `words`: what a refusal reads ("its folders"). `needed(file)`: a missing one is a problem.
// `orgKey` + `empty`: an organization part that restores as `empty` when the backup doesn't have it. 7.37.0 (#043): `id`
// names the section; `say` is what the Restore question calls it ("your folders"); `mayBeMissing`: a marker may stand in
// its place (`place(file)` — for the list of books and the collections the section's own object, not its items).
const BACKUP_PARTS = [
    { id: 'version', words: 'its version stamp', get: f => f.schemaVersion,
      ok: v => { const n = _versionMajor(v); return n !== null && n >= 2; }, needed: () => true },
    { id: 'books', words: 'its list of books', say: 'your books', mayBeMissing: true, place: f => f.books,
      get: f => (_isTable(f.books) ? f.books.items : f.books), ok: Array.isArray, needed: () => true },
    { id: 'organization', words: 'its organization', get: f => f.organization, ok: _isTable },
    { id: 'folders', words: 'its folders', say: 'your folders', mayBeMissing: true, orgKey: 'folders', empty: () => [], ok: Array.isArray },
    { id: 'bookLists', words: 'its Book Lists', say: 'your Book Lists', mayBeMissing: true, orgKey: 'bookLists', empty: () => [], ok: Array.isArray },
    { id: 'savedSearches', words: 'its Searches', say: 'your Searches', mayBeMissing: true, orgKey: 'savedSearches', empty: () => [], ok: Array.isArray },
    // without it, the books' tags vanish from the tag filter and the right-click Tags menu (both are built from it)
    { id: 'tagRegistry', words: 'its tag list', say: 'your tag list', mayBeMissing: true, orgKey: 'tagRegistry', empty: () => ({}), ok: _isTable,
      needed: _booksCarryTags },
    { id: 'blankImageBooks', words: 'its list of blank covers', say: 'your list of blank covers', mayBeMissing: true, orgKey: 'blankImageBooks',
      empty: () => [], ok: Array.isArray },
    { id: 'explorerSettings', words: 'its view settings', say: 'your view settings', mayBeMissing: true, orgKey: 'explorerSettings', ok: _isTable },
    { id: 'collections', words: 'its collections', say: 'your collections', mayBeMissing: true, get: f => f.collections,
      ok: v => _isTable(v) && Array.isArray(v.items) },
    { id: 'relay', words: 'its Cloud Sync credentials', say: 'your Cloud Sync credentials', mayBeMissing: true, get: f => f.relay, ok: _isTable },
];
const _value = (part, f) => (part.orgKey ? _org(f)[part.orgKey] : part.get(f));
const _place = (part, f) => (part.orgKey ? _org(f)[part.orgKey] : part.place ? part.place(f) : part.get(f));

// Every problem with a parsed backup, in the list's order: [{ words, issue: 'missing' | 'unreadable' | 'newer' }] ([] =
// fine). A version stamp from a newer ReaderWrangler is the one problem then: how to read the rest is that version's.
const backupProblems = (file) => {
    const f = _isTable(file) ? file : {};
    const major = _versionMajor(f.schemaVersion);
    if (major !== null && major > BACKUP_READS_UP_TO) return [{ words: 'its version stamp', issue: 'newer' }];
    const problems = [];
    for (const part of BACKUP_PARTS) {
        const v = _value(part, f);
        if (_absent(v)) {
            if (part.needed && part.needed(f)) problems.push({ words: part.words, issue: 'missing' });
        } else if (!part.ok(v)) {
            problems.push({ words: part.words, issue: 'unreadable' });
        }
    }
    return problems;
};

// The organization a restore applies: the backup's own, with every missing part as its empty value. A new object —
// the file is never changed; parts the list doesn't know are kept as they are.
const backupOrganization = (file) => {
    const org = { ..._org(_isTable(file) ? file : {}) };
    for (const part of BACKUP_PARTS) {
        if (part.orgKey && part.empty && _absent(org[part.orgKey])) org[part.orgKey] = part.empty();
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
// decided Ron + Claude, 2026-12-09). Restore reads them HERE and nowhere else: today the demo ("demo": true — the exact
// value, so a hand-edited word or number stays a normal backup); "One backup writer…" (#043, items 6–13) adds its own
// here — partial (a part that says it's missing, in its own place) and shareable (credentials left out) — as properties,
// never exclusive. Older versions don't read them: there the file restores as a normal backup.
// 7.37.0 (#043, build step 1 — BACKUP-MARKERS.md §4): it answers every property, worked out from the sections themselves:
//   demo        — "demo": true at the top
//   sections    — each section's state, by id: 'present' · 'absent' (an older backup never had it: "not in this backup")
//                 · 'marked' (it says it's missing, in its own place) · 'damaged' (there, but not the right kind; an
//                 organization that isn't an object damages each of its sections)
//   missing     — the marked and damaged ones, in the list's order: [{ section, words, why, how: 'marked' | 'damaged' }]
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
            missing.push({ section: part.id, words: part.say, why: typeof why === 'string' && why ? why : BACKUP_MARKED_WHY, how: 'marked' });
        } else if (state === 'damaged') {
            missing.push({ section: part.id, words: part.say, why: 'damaged', how: 'damaged' });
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

// THE writing of the markers — the other half of backupMarkers, beside it (7.36.0, Q-063; Ron, 2026-12-10): a backup saved
// while the demo is loaded is a demo file, like the published one — "demo": true at its top, and never a Cloud Sync Key
// (`relay`; Restore never takes one from a demo file either). Any other backup is returned as built. A new object: the
// one built is left as it was.
const withBackupMarkers = (data, markers) => {
    if (!(markers && markers.demo === true)) return data;
    const { relay, demo, ...rest } = data;   // the key left out; the mark put first, below
    return { demo: true, ...rest };
};

// Node export for unit tests (no-op in the browser classic-script context).
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { BACKUP_PARTS, BACKUP_READS_UP_TO, BACKUP_NEWER_TEXT, backupProblems, backupOrganization,
        backupRefusalText, backupMarkers, withBackupMarkers, countFolders };
}
