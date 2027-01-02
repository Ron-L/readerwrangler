# Tests: the query parameter rule — anything a person or contributor sets by hand goes through ONE routine and ONE reader.
# tags: query-parameters, contributor, tier 1
# covers: copy-rules.js, environment.js, readerwrangler.html, readerwrangler.js, mobile.js, bookmarklet-nav-hub.js, amazon-library-fetcher.js, amazon-collections-fetcher.js, amazon-wishlist-fetcher.js, series-page-fetcher.js, author-bibliography-fetcher.js, reset.html, reset.js, index.html, features.html, tutorials.html, changelog.html, security.html, logkit/logger.js, logkit-settings.js, uiHelpers.js, storage.js, relay-client.js
# Run: python test/test_switch_rule.py
#
# The rule (Ron, 2027-01-01 — CLAUDE.md: anything a person or contributor sets by hand — a query parameter (the ?name=value
# part of a page's address) or a stored value — accepts true/on/set/yes and false/off/reset/no, any case, read by one shared
# function; inside the code it's only true or false). And (Ron, 2027-01-01) ONE routine for every query parameter:
# copy-rules.js applyQueryParameters reads the address, translates the word, saves it and takes it out — the app, the
# bookmarklet's menu and the logging kit all call it. The word table and the routine are tested by test/copyRules.test.js
# (COPYRULES-007 switchValue's full table, COPYRULES-009–012 the routine); this file keeps the REST of the code going
# through them. A tier-1 test, not a commit check (Law 23: the rule hasn't failed yet — a test is the price of a once-seen
# failure, and it hasn't been seen once).
#
#   SWITCH-001 — the page's address (searchParams.get, a URLSearchParams made from a query, location.search) is read only
#                inside copy-rules.js applyQueryParameters — or on the allow-list below, each entry naming its file and why
#                that part of the address is no query parameter with a word (a file name, a request's own query…).
#   SWITCH-002 — no stored setting is compared by hand with an on/off word: getItem(…) — or a variable assigned from it, a
#                few lines later — against a quoted true/false/on/off/yes/no/set/reset (any case, ===, ==, !==, !=).
#   SWITCH-003 — the checks themselves catch the shapes they're for (deliberate bad examples, below) — so a pass means
#                something.
#
# What it CAN'T catch (said here so nobody leans on it for these): a word built from pieces ('o' + 'n'); a comparison more
# than a few lines from the getItem, or of a value passed through another function first; a switch statement or
# .includes() on the stored text; a setting read out of a JSON blob; an address read some other way (new URL(…) with
# url.search, a regular expression on location.href). The relay worker (relay/) is a server, not a page: its request's
# query is its protocol, out of scope.
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "git-hooks"))
sys.path.insert(0, os.path.join(ROOT, "test", "ui"))
from shipped_paths import is_shipped_source   # noqa: E402
from harness import check, done, test   # noqa: E402

WORDS = "true|false|on|off|yes|no|set|reset"
VAR_NEAR = 6  # lines after `x = …getItem(…)` in which a comparison of x counts as a comparison of the stored text
ROUTINE_FILE, ROUTINE = "copy-rules.js", "function applyQueryParameters("

# Address parts that are NOT query parameters with a word: (file, a piece of the line, why). A read matching none of these
# must be inside the routine. An entry that matches nothing fails too (it has gone stale).
ALLOW = [
    ("readerwrangler.html", "searchParams.get('restore_saved')",
     "#018's file name to ask for after Save, reset and restore… — a name, not a word the routine could translate"),
    ("mobile.js", "window.location.pathname + window.location.search",
     "rewrites the address keeping its query as it is (history.replaceState) — reads no query parameter"),
    ("relay-client.js", "new URLSearchParams(url.search)",
     "the query of a request to the cloud server, signed as it is — the protocol's, not the page's address"),
]

ADDRESS = re.compile(r"searchParams\.get\(|new URLSearchParams\((?!\s*\{)|location\.search")
DIRECT = re.compile(r"getItem\([^()]*\)\s*(?:===?|!==?)\s*['\"](?:%s)['\"]|['\"](?:%s)['\"]\s*(?:===?|!==?)\s*[\w.]*getItem\("
                    % (WORDS, WORDS), re.I)
ASSIGNED = re.compile(r"\b(?:const|let|var)\s+(\w+)\s*=\s*([^;\n]*)getItem\(")


def routine_lines(name, lines):
    """The line numbers (0-based) of applyQueryParameters' body — in copy-rules.js only; from its declaration to the first
    line after it that closes a top-level function ('}' in column 0)."""
    if name != ROUTINE_FILE:
        return range(0)
    for i, line in enumerate(lines):
        if line.startswith(ROUTINE):
            for j in range(i + 1, len(lines)):
                if lines[j].startswith("}"):
                    return range(i, j + 1)
    return range(0)


def address_problems(name, text):
    """Each address read in `text` that is neither inside the routine nor allowed; and the allow-list entries of this file
    that matched (so stale ones can be found)."""
    lines = text.split("\n")
    inside = routine_lines(name, lines)
    problems, used = [], set()
    for i, line in enumerate(lines):
        if not ADDRESS.search(line) or i in inside:
            continue
        allowed = [k for k, (f, piece, _) in enumerate(ALLOW) if f == name and piece in line]
        if allowed:
            used.update(allowed)
            continue
        problems.append(f"{name}:{i + 1}: {line.strip()[:110]}")
    return problems, used


def stored_problems(name, text):
    """Each stored setting compared by hand with an on/off word: directly, or through a variable assigned from getItem."""
    lines = text.split("\n")
    problems = []
    for i, line in enumerate(lines):
        if DIRECT.search(line):
            problems.append(f"{name}:{i + 1}: {line.strip()[:110]}")
        m = ASSIGNED.search(line)
        if m and "switchValue(" not in m.group(2):
            var = re.escape(m.group(1))
            compared = re.compile(r"\b%s\s*(?:===?|!==?)\s*['\"](?:%s)['\"]|['\"](?:%s)['\"]\s*(?:===?|!==?)\s*%s\b"
                                  % (var, WORDS, WORDS, var), re.I)
            for j in range(i, min(len(lines), i + VAR_NEAR + 1)):
                if compared.search(lines[j]):
                    problems.append(f"{name}:{j + 1}: {lines[j].strip()[:110]}  (the stored {m.group(1)} from line {i + 1})")
    return problems


def scanned():
    names = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    return [n for n in names if is_shipped_source(n) and n.endswith((".js", ".html")) and not n.startswith("relay/")]


def read(name):
    return open(os.path.join(ROOT, name), encoding="utf-8", errors="replace").read()


def address_read_only_by_the_routine():
    problems, used = [], set()
    for name in scanned():
        p, u = address_problems(name, read(name))
        problems += p
        used |= u
    stale = [f"{ALLOW[k][0]}: {ALLOW[k][1]}" for k in range(len(ALLOW)) if k not in used]
    check(not problems, f"{len(problems)} read(s) of the address outside copy-rules.js applyQueryParameters — apply a query "
          "parameter through it, or (a part with no word to translate) add it to ALLOW with why:\n      "
          + "\n      ".join(problems))
    check(not stale, f"allow-list entries that match nothing any more — remove them: {stale}")
test("SWITCH-001", "the page's address is read only inside applyQueryParameters, or in an allowed part that has no word to "
     "translate (its file and why)", address_read_only_by_the_routine)


def no_stored_setting_compared_by_hand():
    problems = []
    for name in scanned():
        problems += stored_problems(name, read(name))
    check(not problems, f"{len(problems)} stored setting(s) compared by hand with an on/off word — read it with "
          "switchValue(…) (copy-rules.js) instead:\n      " + "\n      ".join(problems))
test("SWITCH-002", "no stored setting is compared by hand with an on/off word (getItem(…) or a variable holding it)",
     no_stored_setting_compared_by_hand)

# Deliberate bad examples — each must be caught; the good ones must not be.
BAD_ADDRESS = "var p = new URL(location.href).searchParams.get('contributor');\nvar on = switchValue(p);\n"
GOOD_ADDRESS = "function applyQueryParameters(definitions, page) {\n    var search = location.search;\n}\n"
BAD_IN_RULES = GOOD_ADDRESS + "function elsewhere() {\n    return location.search;\n}\n"
BAD_STORED = [
    "if (localStorage.getItem('readerwrangler-contributor') === 'on') go();",
    "if ('TRUE' == storage.getItem(KEY)) go();",
    "const v = localStorage.getItem(KEY);\nfoo();\nreturn v !== 'Off';",
    "let saved = window.localStorage.getItem('x') || '';\nif (saved == \"yes\") go();",
]
GOOD_STORED = [
    "if (switchValue(localStorage.getItem('readerwrangler-contributor')) === true) go();",
    "const v = switchValue(localStorage.getItem(KEY));\nreturn v === false;",
    "if (localStorage.getItem('readerwrangler-theme') === 'dark') go();",
    "const v = localStorage.getItem(KEY);\nreturn v === 'auto';",
]


def the_checks_catch_what_they_are_for():
    check(address_problems("fixture.js", BAD_ADDRESS)[0], "a query parameter read by hand (even through switchValue) is caught")
    check(not address_problems("copy-rules.js", GOOD_ADDRESS)[0], "a read inside applyQueryParameters passes")
    check(len(address_problems("copy-rules.js", BAD_IN_RULES)[0]) == 1, "a read in copy-rules.js outside the routine is caught")
    check(address_problems("fixture.js", GOOD_ADDRESS)[0], "the routine's name anywhere but copy-rules.js earns nothing")
    for bad in BAD_STORED:
        check(stored_problems("fixture.js", bad), f"should be caught: {bad!r}")
    for good in GOOD_STORED:
        check(not stored_problems("fixture.js", good), f"should pass: {good!r}")
test("SWITCH-003", "the checks catch an address read outside the routine and a stored value compared by hand (direct, "
     "reversed, any case, through a variable) — and pass the routine's reads, switchValue's and other words",
     the_checks_catch_what_they_are_for)

done()
