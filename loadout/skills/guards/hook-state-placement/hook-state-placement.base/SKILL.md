---
name: hook-state-placement
description: Decides where a hook keeps state so it never shows as a stray git file, even from a plugin. Use when a hook writes a file, before a hook joins a plugin, or git status shows a hook's file untracked.
---

# Hook state placement

A hook that writes state has two questions to get right. Where is the repo? And how does its file stay out of git?
Both answers change when the hook runs from a plugin: it lives in a plugin cache, outside the repo, and no
installer ever ran to add a `.gitignore` line.

## 1. Find every write

Read the script for `write_text`, `open(..., "w"/"a")`, `mkdir`, `sqlite3.connect`, `json.dump`, log handlers.
List each path and how it is built.

## 2. The root

- Wrong from a plugin: `Path(__file__).parents[...]`, or the first parent that has `.claude/` or `.git/`. From a
  plugin cache that finds the cache.
- Right: `CLAUDE_PROJECT_DIR` (Claude Code gives it to every hook), then the event's `cwd`, then the script's own
  place only as a fallback for a copy installed inside the repo:
  ```python
  ROOT = next((p for p in HERE.parents if (p / ".git").exists()), HERE.parent)       # installed copy
  _SESSION = os.environ.get("CLAUDE_PROJECT_DIR")
  if _SESSION and Path(_SESSION).is_dir() and Path(_SESSION).resolve() not in (ROOT, *HERE.parents):
      ROOT = Path(_SESSION).resolve()                                                # run from a plugin
  ```

## 3. The place, by who reads the file

| The file is | Keep it in | How |
|---|---|---|
| read only by the hook (counters, seen-lists, per-session state) | the git folder | `git rev-parse --absolute-git-dir` (per worktree) or `--git-common-dir` (shared by worktrees). Never tracked, never shown. |
| opened by a person or read by other tools at a fixed path | its path in the working tree, excluded | at first write: if `git check-ignore -q <path>` fails, append it once to the file `git rev-parse --git-path info/exclude` names. Per clone, nothing to commit. |
| the plugin's own, the same for every repo (settings, caches, downloads) | the plugin data folder | `${CLAUDE_PLUGIN_DATA}` where Claude Code sets it for plugin hooks; check it is set, and fall back to the git folder. Per-repo state kept there needs the repo in its key, and loses one-per-worktree. |
| meant to be ignored by every clone of the repo | `.gitignore` | only when a commit is fine and an installer runs; a plugin cannot rely on it |

Prefer the first row for anything about one repo. The second keeps old paths working (other tools, existing installs). A `.gitignore` line
is the only choice that needs a commit, so it is the last one.

## 4. Test it

In a throwaway git repo (`git init`), run the hook twice with `CLAUDE_PROJECT_DIR` set to the repo and the
script outside it, as a plugin would, then check:

- `git status --porcelain --untracked-files=all` shows no state file;
- the exclude line, if used, is there exactly once after two runs;
- no `.gitignore` was written;
- the state is where the hook reads it back (the second run sees the first run's state).

Put that check in the script's selftest so it keeps holding. If a permission system refuses the test run,
say it is not shown; never claim the fix works from reading it.

## Report

```
SCRIPT:  <path>
WRITES:  <each path, and how its root is found>
ROOT:    ok | fixed (<from what to what>)
PLACE:   <git folder | info/exclude | .gitignore> for each, and why
TEST:    <the checks above, pass/fail>
```

## When

Decide and fix where a hook or helper script keeps its state so it never turns up as a stray file in git and still works when the script runs from a plugin - the git folder, the clone's .git/info/exclude, or .gitignore, and a root taken from CLAUDE_PROJECT_DIR. Use whenever a hook writes a file (json, sqlite, log, cache), before a hook goes into a plugin, when git status shows a hook's file as untracked, or when an installer adds a .gitignore line.
