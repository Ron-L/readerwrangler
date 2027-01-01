# Tests: no shipped file makes a claim we've found to be false.
# tags: words, tier 1
# covers: readerwrangler.js, mobile.js, index.html, features.html, tutorials.html, security.html, readerwrangler.html, bookmarklet-nav-hub.js, amazon-library-fetcher.js, amazon-collections-fetcher.js, amazon-wishlist-fetcher.js, author-bibliography-fetcher.js, series-page-fetcher.js
# Run: python test/test_retired_claims.py
#
# 2026-11-29 (outside review 4 found it): 7.31.2 corrected the Regenerate confirmation and the security page, but two
# more sentences in the app still said regenerating locks the old key out — the fix covered the one box, not every
# place that said the same. And since "the cloud is a server, not a relay" (2026-11-29), its copy isn't "temporary".
# A wording fix adds its false claim here, so every shipped file is searched — by this test, not by memory. Until the
# planned "retired words" commit check (Cloud Sync rename) also holds claims, this list is where they live.
# 2026-11-30 (Ron, 7.31.4 post-mortem): a claim goes in the moment it's FOUND, not when it's fixed — "no cloud storage,
# no tracking" waited ten days in the TODO. The test then fails until every sentence saying it is fixed: filing is fixing.
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "git-hooks"))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from shipped_paths import is_shipped_source   # noqa: E402
from harness import check, done, test   # noqa: E402

# (the false claim as a pattern, why it's false, when it was retired)
RETIRED_CLAIMS = [
    (r"becomes inaccessible", "regenerating leaves the old key working (7.31.2, 7.31.3)"),
    (r"invalidates? (the |your )?current bookmarklet", "regenerating leaves the old bookmarklet working (7.31.3)"),
    (r"revokes? the old channel", "regenerating doesn't revoke anything (7.31.2)"),
    (r"temporary copy", "the cloud keeps your library — a server, not a relay (2026-11-29, 7.31.3)"),
    # outside review 4, item 1 (Ron, 2026-11-30)
    (r"open[\s-]source", "the license forbids selling copies (Commons Clause) — say 'the source is public'"),
    (r"compare Amazon's view", "the picture is ReaderWrangler's own Inbox — 'much like Amazon's own view'"),
    (r"Refresh Library Data", "no such button — it's Download Library"),
    (r"Restore a backup</strong> \(Welcome screen", "a newcomer's Welcome screen has no such choice — File → Restore Backup…"),
    (r'class="video-embed-placeholder"', "an empty video box — no video exists until the screen capture pass"),
    (r"Video coming soon", "the landing page's empty box — a picture of an organized library instead (2026-11-30)"),
    (r"It's Free!", "the button says 'Get Started — Free', calmly (Ron, 2026-11-30)"),
    (r"No Amazon account\?", "the demo is for the hesitant Kindle owner — 'Not ready yet? Try the Demo Library first'"),
    (r"no account (needed|required)", "they need their Amazon account — say 'No sign-up' (GLOSSARY, 2026-11-30)"),
    # 2026-12-06 (outside review 4 question 10): the nine video boxes left the Tutorials page on 2026-11-30 — no video
    # exists, but three doors still promised them
    (r"Watch Tutorials", "no tutorial videos exist — Help's menu item leads to a page without one (2026-12-06)"),
    (r"tutorial videos", "no tutorial videos exist — the bookmarklet menu's tip promised them (2026-12-06)"),
    (r"Video tutorials for ReaderWrangler", "the Tutorials page's own description — it has no videos (2026-12-06)"),
    # 2026-12-06 (Ron, 11-20: "hyperbole"; outside review 4's Features-page item): other tools read the Amazon library
    # without files too (outside review 1 found a Chrome extension) — never "the only"
    (r"only tool", "other tools read Amazon libraries too — say 'made for Amazon Kindle libraries'"),
    (r"All other ebook organizers|they all require local", "not all of them do — say 'Most ebook organizers…'"),
    # 2026-12-24 (7.37.0, Q-070 — Ron approved the new sentence): Restore keeps what a backup doesn't have (best effort)
    (r"puts? back exactly the backup", "Restore keeps your parts a backup doesn't have, and shows what it will "
                                      "replace, keep and add (7.37)"),
    # 2026-12-25 (Ron: Chrome's model read "re-pair your phone" as "Repair") — say "pair … again"; "repair" meaning fix is fine
    (r"re-pair", "say 'pair … again' — 're-pair' reads as 'repair' (GLOSSARY, 2026-12-25)"),
    (r"won't let you sort", "Amazon's Your Books page sorts by author, title or date bought — say 'sortable only by…' "
                            "(Ron, 2026-12-06, outside review 4 question 16)"),
    (r"File menu turns red", "it never did — books waiting ask in a window, and the ball beside File turns blue (Ron, "
                             "2026-12-04, found in the recovery steps while building the waiting-books window)"),
    (r"sample library", "'Sample' is Amazon's word for a Kindle sample — say 'Demo Library' (GLOSSARY, 2026-11-30)"),
    # TODO "A one-day truth-and-safety release" item 9 (outside review 1, 2026-11-20), still live until 2026-11-30
    (r"no cloud storage", "your cloud library IS stored — encrypted, readable only with your key (2026-11-29)"),
    (r"no tracking", "a visit counter runs — say what's true: no cookies, nothing that identifies you"),
    (r"no accounts\b", "they need their Amazon account — say 'No sign-up' (GLOSSARY, 2026-11-30)"),
    # found 2026-12-02 in the landing page's "how it works" cards (a picture for outside review 4 item 4)
    (r"Everything stays on your device", "your cloud library keeps an encrypted copy — a server, not a relay (2026-11-29)"),
    (r"encrypted relay to your local browser", "the library is stored in your cloud library, not passed through"),
    # 2026-12-10 (the backup-markers design review): #019's held build says changes aren't saved while the folders
    # can't be read — but only the organization data and the cloud sends pause; a book's tags, notes and ratings still
    # save. Caught here so the strip's words are fixed before #019 ships.
    (r"changes aren't being saved", "only the folders, Book Lists and Searches pause — a book's own changes still save"),
    # 2026-12-08 (the TODO re-review, reading "Series positions: one Position dialog…"; TODO #28 item 19)
    (r"e\.g\., 1, 1\.5", "the Position boxes take one number — a typed comma never appears; say 'e.g., 3 or 2.5'"),
    # 2026-12-09 (review queue Q-053, Ron): at 30 seconds an Import said it failed while it went on and later finished
    (r"Import timed out after", "an Import past its 30 seconds goes on — say it's taking longer and goes on (7.35.0)"),
    # 2026-12-09 (Ron): the "already running" refusal promised the end "in a moment" — an Import past its 30 seconds can
    # run for minutes (its hard stop is at 3)
    (r"it will finish in a moment", "a running Import can take minutes — say \"you'll see when it's done\" (7.35.0)"),
    # 2026-12-25 (#206 step C, plan-206.md): Save Backup is built from storage, never the screen — after a failed start it
    # saves the whole library (what can be read, marked if not), so "save a backup now" is safe advice again
    # 2026-11-22 (outside review 3, item 4 — found then, filed 2026-12-25 with #018): the "Something went wrong" screen and
    # the reset page named damaged data as the cause of a start that failed — a guess, rarely true (a download that
    # didn't arrive, or the app's own error), and it steered people to a reset that erases everything
    (r"damaged data", "a failed start is rarely the data — say what's known: it couldn't load, or it stopped with an "
                      "error (#018, 7.38)"),
    # 2026-12-27 (Ron, plan-019 decided item 9): the paused-saving box's advice went — the backup's own name says
    # "(incomplete)" now, so the sentence only repeated it
    (r"A backup saved now will be incomplete", "the backup's name says '(incomplete)' itself (#206) — the advice went (#019)"),
    # 2026-12-22 (the backup chain's check-in, decided item 8; #019 sprint 16): the held build's box said the app "isn't
    # saving any changes" while the folders couldn't be read — a book's own changes still save
    (r"isn't saving any changes", "only the folders, Book Lists and Searches pause — a book's own changes still save (#019)"),
    # 2026-12-24 (#206, Ron's decided item 2): a Restore whose send to the cloud failed said "…restored and synced to the
    # cloud." — false only THEN (the same sentence is true after a send that worked), so no pattern here can hold it: the
    # screen test does — test/ui/test_cloud_copy.py CLOUDCOPY-004 (a failed send's receipt never says "synced").
    (r"Don't save a backup now", "Save Backup reads storage, not the screen — a backup after a failed start is whole "
                                 "(#206, 7.38)"),
    # 2026-12-29 ("Restore, made whole", plan step 8): Restore from Cloud Sync takes the organization back from the cloud
    # library — the sentences that said only a backup file could (GLOSSARY's "your cloud library", the help notes, the
    # User Guide's FAQ) went false with it
    (r"once the app can take it back", "Restore from Relay… takes your organization back from your cloud library (7.40.0)"),
    (r"organization only from a backup file", "Restore from Relay… brings the organization back too (7.40.0)"),
    (r"until then, Save Backup is your backup", "your cloud library is a backup of your books AND organization now (7.40.0)"),
    (r"Bringing your organization back from your cloud library is planned", "it's built — File → Restore from Relay… (7.40.0)"),
    # the cloud light's hover: the computer's copy goes to the cloud library (read by the phone and by Restore from Cloud
    # Sync), and it said so even when a change had only been kept here
    (r"synced to mobile", "say 'Every change has reached your cloud library' (7.40.0 — uiHelpers.js CLOUD_LIGHT)"),
    # 2026-12-31 (TODO "The code set decides the cloud server, the bookmarklets and the look — not contributor mode"):
    # contributor mode picks only "who" now — the dev relay is the CODE SET's (a copy of the dev code), flag or not
    (r"Contributor mode: this local copy uses the DEV relay", "the code set picks the relay, not contributor mode (7.41.0)"),
    (r"contributor mode share this store", "local copies of the DEV CODE share the dev store, flag or not (7.41.0)"),
    # Ron's words replaced them (2026-12-31: "approved"; GLOSSARY.md) — "relay" and "this store" said nothing to a person
    (r"It uses the DEV relay\.", "say 'It keeps its cloud library on the dev cloud server, apart from real people's "
                                 "libraries.' (Ron, 2026-12-31)"),
    (r"local copies of the dev code share this store", "say Ron's Data Status line: 'Copies running the dev code … keep "
                                                      "their cloud library in the dev cloud server's own storage…'"),
    # 2026-12-31 (Ron, approved with "Every count says who and which copy"): the private user's copy's tip, in those words
    (r"It uses the normal \(production\) relay\.", "say 'It keeps its cloud library on the production cloud server, "
                                                  "where real people's libraries live.' (Ron, 2026-12-31)"),
    # 2027-01-01 (Ron: "teach true/false, not on/off") - the DEV LOCAL mark's tip, its last sentence
    (r"To clear the flag, open the app once with \?contributor=off", "say 'To turn the flag off, open the app once with "
                                                                    "?contributor=false.' (Ron, 2027-01-01)"),
]


def shipped_files():
    names = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    return [n for n in names if is_shipped_source(n) and n.lower().endswith((".js", ".html", ".htm"))]


def no_retired_claims():
    hits = []
    for name in shipped_files():
        text = open(os.path.join(ROOT, name), encoding="utf-8", errors="replace").read()
        for pattern, why in RETIRED_CLAIMS:
            for m in re.finditer(pattern, text, re.I):
                line = text.count("\n", 0, m.start()) + 1
                hits.append(f"{name}:{line} says {m.group(0)!r} — {why}")
    # the count first: the harness shows only a failure's first lines, so a long list is cut off
    check(not hits, f"{len(hits)} retired claim(s) still in shipped files:\n      " + "\n      ".join(hits))
test("CLAIM-001", "no shipped file makes a claim retired as false", no_retired_claims)


def list_is_scanned():
    files = shipped_files()
    check("readerwrangler.js" in files and "security.html" in files and "mobile.js" in files,
          f"the scan covers the app, the phone page and the site's pages: {len(files)} files")
test("CLAIM-002", "the scan reaches the app, the phone page and the site's pages", list_is_scanned)

done()
