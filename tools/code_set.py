"""
code_set.py — which code set a folder of ReaderWrangler runs: "dev" or "prod" (TODO "The code set decides the cloud
server, the bookmarklets and the look — not contributor mode", id 20261231-1640, decided item 1; Ron, 2026-12-31).

A contributor's code is always some version of dev; a private user's copy has only the readerwrangler repo. So: "dev" when
any of the folder's git remotes points at the readerwranglerdev repo, else "prod" — and "prod" when git can't be asked
(no git, not a repository, an error): a copy that can't tell behaves as production, as a self-hoster's does.

The ONE rule, read by:
  serve.py           — answers the page's codeset.js with it (worked out once, at start-up, and printed in its window)
  tools/copies.py    — a working copy gets the main folder's dev remote, so serve.py in the copy answers "dev" too
Tested by test/test_serve.py (SERVE-010–012) and test/test_copies.py (COPY-015).
"""
import os
import subprocess

DEV_REPO = "readerwranglerdev"     # in the dev repo's address (github.com/Ron-L/readerwranglerdev); never in prod's


def parse_remotes(text):
    """`git remote -v`'s lines → [(name, url)], each remote once, in git's order (it lists fetch and push)."""
    seen = []
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) >= 2 and (parts[0], parts[1]) not in seen:
            seen.append((parts[0], parts[1]))
    return seen


def remotes(folder, run=subprocess.run):
    """The folder's git remotes, [(name, url)] — [] when git can't be asked. git's own variables (GIT_DIR…, set while a
    git hook runs) would answer for THAT repository, not this folder's, so they're left out."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        r = run(["git", "remote", "-v"], cwd=folder, capture_output=True, text=True, timeout=10, env=env)
    except (OSError, subprocess.SubprocessError):
        return []
    return parse_remotes(r.stdout) if r.returncode == 0 else []


def dev_remotes(pairs):
    """The remotes that point at the dev repo."""
    return [(name, url) for name, url in pairs if DEV_REPO in url.lower()]


def code_set(pairs):
    """"dev" if any remote points at the dev repo, else "prod"."""
    return "dev" if dev_remotes(pairs) else "prod"
