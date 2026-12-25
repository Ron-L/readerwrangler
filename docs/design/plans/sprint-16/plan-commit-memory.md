# Plan — "The TODO page's commit message remembers its changes across a restart" (id 20261224-1100, Backlog)

> **Not in sprint 16** (Ron, 2026-12-25: the sprint filled at about 12 days). Planned against main at 7.37.0 — **re-check
> against the code before its check-in**; sprint 16's changes may move it.


Phase 1 of sprint 16 (read-only), 2026-12-24. Nothing in the repository was changed.

## 0. What is true today (verified in `tools/todo_editor.py`)

- `Editor.actions` is a list kept in memory: `[(what, version before, version after)]`, one entry per page change since
  the last commit. `change()` appends to it. `undo_last()` pops it, or appends "undid: …". `commit()` empties it.
  `commit_message()` prunes it: entries up to one whose "after" equals the committed TODO.md are dropped, and when
  the file equals HEAD the list is emptied.
- The message is built from that list. If the list is empty but TODO.md differs from HEAD, the message is
  "TODO: changes made outside the TODO page". So after a restart, every page change shows only as that line: the
  task's bug.
- Versions are fingerprints of the whole file (`tf.version`, sha256 of the bytes), so a saved list can be checked
  against the file after a restart: the chain of before → after versions either still leads to today's file or it
  doesn't. The code already uses that chain to add "TODO.md also holds changes made outside the page".
- `commit_message()` changes `self.actions` **outside** the lock, while `change()` changes it inside. That's harmless
  in memory today, but it matters once the list is also written to a file.
- The editor works on the **main folder's** TODO.md (`copies.main_folder`), or on `RW_TODO_FILE` in the tests. The
  folder may be on a sprint branch, and the page says which.

## 1. The task's list

No numbered list. Its sentence: "Keep the list beside TODO.md until the commit."

| Asked | Covered by |
|---|---|
| The commit message still lists the page's changes after the page's program is closed and started again | Steps 1–2 |
| Kept beside TODO.md | Step 1 (`.todo-page-changes.json` in TODO.md's folder, git-ignored) |
| …until the commit | Step 3 (emptied and removed at the page's commit, and when TODO.md is committed some other way) |

## 2. The build list (each step: its failing test first)

1. **The list is saved beside TODO.md and read back at start.**
   *Test first (TODOEDIT-011, tier 1; numbers to be set at build, since #156 plans a TODOEDIT-010):* in a throwaway repo
   (as TODOEDIT-006 makes), start server A and make two changes. Stop A and start server B on the same file.
   `/api/commit-message` gives **exactly** the message A would have given ("TODO, from the TODO page: 2 changes …").
   It fails today: B says "changes made outside the TODO page".
   *Build:* `Editor.__init__` loads the list from `<TODO.md's folder>/.todo-page-changes.json`. Every change to
   `self.actions` goes through one method, `_keep(actions)`, which sets the list and writes the file (written beside
   it, then swapped in, as `write()` does for TODO.md, with the same retry on a busy file). An empty list removes the
   file. The saved shape: `{"branch": …, "base": <TODO.md's committed version when the list began>, "actions":
   [[what, before, after], …]}`. `.gitignore` gets the file's name.
2. **A saved list that no longer fits is dropped, never trusted.**
   *Test first (TODOEDIT-012):*
   (a) Committed elsewhere at exactly the page's last state (e.g. from VS Code) → after a restart, nothing is listed.
   That is the existing prune, now across a restart.
   (b) Committed elsewhere **with** an outside edit too → the list is dropped, and the message is "changes made outside
   the TODO page" (rule: TODO.md's committed version moved away from `base`, and no saved "after" equals it). The page
   never re-lists changes that are already committed.
   (c) The list was made on branch `sprint-x`, and the folder is now on `sprint-y` → not used.
   (d) A damaged or half-written file → ignored without an error. The message falls back to the outside line, and the
   next change writes a good file.
   (e) An outside edit made *after* restarting, on top of the saved changes → the saved changes are listed **plus**
   "TODO.md also holds changes made outside the page" (the existing chain rule).
   *Build:* the checks run when the list is loaded and in `commit_message()`. All of `commit_message()`'s pruning
   moves under the lock.
3. **The commit empties it.**
   *Test first (in TODOEDIT-011):* Commit from the page → the file is gone. A restart lists nothing. A failed commit
   (git refuses) → the file and the list stay as they were.
   *Build:* `commit()` calls `_keep([])` only on success, as it empties the list today.
4. **Undo after a restart** stays as today: nothing of the page's to undo (Question 1). TODOEDIT-005 is untouched.
5. **Docs:** the docstring's "Commit…" bullet ("kept beside TODO.md until the commit, across restarts") and
   TODO-EDITOR.md "As built", one line each.

## 3. Technical choices (one line of why each)

1. **One small file beside TODO.md, git-ignored** (as the task says): the list lives where the file lives, so a copy's
   test fixture or `RW_TODO_FILE` gets its own, and nothing reaches a commit.
2. **Versions, not times, decide whether the saved list still fits**: the list already chains by whole-file
   fingerprints, and a time can't tell "committed" from "edited".
3. **When in doubt, drop the list**: a message that says "changes made outside the page" under-claims, and Ron edits it.
   One that re-lists already-committed changes would put false words into git history.
4. **One method writes both the list and the file** (`_keep`): every path that changes the list today (change, undo,
   prune, commit) goes through it, so none can forget the file.
5. **The file is written beside, then swapped in, with a retry on a busy file**: the same reason as TODO.md's own
   write. A crash can't leave half a list, and Windows' brief locks aren't errors.
6. **Undo's copies of the file aren't saved**: each holds the whole of TODO.md (up to 20 × ~580 KB). After a restart,
   VS Code's view of uncommitted changes is the way back.

## 4. Words Ron sees

None new. The Commit box shows the same message it would have shown before the restart. (Optional, not planned: a note
in the box when a saved list was dropped, "changes from before the page was restarted were already committed". It says
little that "changes made outside the page" doesn't.)

## 5. Questions for Ron

1. **Should Undo also survive a restart?** Today Undo covers the page's own last changes while it runs. Keeping it
   across a restart means saving a whole copy of TODO.md for each of the last 20 changes, beside the file.
   Recommend: no. The commit message remembers (this task), and after a restart VS Code's view of the uncommitted
   change shows and can undo anything. Undo stays for the slip of the mouse a moment ago.

## 6. Risks

1. **Two page servers on one file**: they can't both run (one per port, and a second start opens the first's page), and
   the tests use free ports and their own folders. A server started on another port by hand would share the list file.
   The last writer wins, and the version chain catches the mismatch (outside line). Accepted.
2. **The file in the main folder**: Ron may see `.todo-page-changes.json` in VS Code's explorer (greyed: ignored). It
   is harmless and disappears at each commit.
3. **The release step** (`--release`) writes TODO.md outside the page. Its change shows as "changes made outside the
   page", as today. Unchanged.

## 7. Size

**S (a few hours for a human developer)**: about 40 lines in `Editor` (load, `_keep`, the fit checks), one `.gitignore`
line, two tier-1 tests using TODOEDIT-006's throwaway repo, and two doc lines. No page change, so no tier-2 test is
needed. TODOPAGE-005 still covers the box.

## Noticed, not in scope

1. `commit_message()` pruning `self.actions` outside the lock is a small race with `change()` today. It is fixed as part
   of step 2 (quicker to fix than to file).
