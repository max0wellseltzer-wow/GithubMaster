**Verdict: clean.** I found no shell injection, unsafe subprocess or eval, path traversal, secrets, or unsafe deserialisation in `cave.py`. The only file it writes in normal use is outside the workspace on purpose. Below are three low-severity robustness issues.

## What I checked

| Area | Result | Evidence |
|---|---|---|
| Shell / subprocess / eval / exec | None. The only imports are `json, os, re, sys, time, pathlib` (and `tempfile` in the selftest). No `subprocess`, `os.system`, `eval`, `exec` or `compile` call appears. | `cave.py:24-29`, `cave.py:135` |
| Deserialisation | JSON only, no pickle/yaml/marshal. Stdin is parsed with `json.loads` and anything that isn't a dict is replaced by `{}`. The state file is parsed with `json.loads`, and entries that aren't dicts are dropped. | `cave.py:206-210`, `cave.py:75-79` |
| Path traversal | None. `session_id` from stdin is used only as a dict key, never in a path. Every path is a fixed constant under the plugin folder, or the store path. | `cave.py:31-32`, `cave.py:70`, `cave.py:90`, `cave.py:109` |
| Untrusted prompt text | Only checked against fixed regexes. It is never stored, logged or echoed back. None of the regexes has nested quantifiers, so there is no ReDoS risk. | `cave.py:35-44`, `cave.py:115-129` |
| Secrets in code | None. The string constants are fixed instruction text. | `cave.py:46-60` |
| Secrets in logs/output | The output is hook JSON with fixed lines. The status lines print the absolute path and size of `SKILL.md` (not secret). The error path prints the exception type and message. | `cave.py:102-104`, `cave.py:131`, `cave.py:212` |
| Files written | Only `state.json` and `state.tmp` in `$CLAUDE_PLUGIN_DATA`, or `~/.claude/caveman-ghm` if that variable isn't set. That is outside the workspace, as designed (the docstring at `cave.py:16-17` says so). The file holds only `{session_id: {mode, at}}`. The selftest writes only into a `TemporaryDirectory`. | `cave.py:70`, `cave.py:88-95`, `cave.py:137-138` |

## Findings (all Low, robustness rather than exploitable)

1. **A bad state file breaks every prompt** (`cave.py:79`)
   - **How it's reached:** if `state.json` holds valid JSON where an entry's `"at"` isn't a number (e.g. `{"x":{"at":"abc"}}` or `{"x":{"at":null}}`), `float(...)` raises `ValueError` or `TypeError`. `load()` only catches errors from the read and parse at `cave.py:75-77`, not this one.
   - **Effect:** `main` catches it at `cave.py:211-212`, so the prompt still goes through, but every hook call returns only a "hook failed" message. The reminder, steps and explain lines are never given, and the file is never rewritten because `set_mode` calls `load()` first (`cave.py:89`). Someone has to delete the file by hand.
   - **Fix:** wrap the filter in `try/except (TypeError, ValueError)`, or check `isinstance(v.get("at"), (int, float))` before converting.

2. **One temp file name shared by all sessions** (`cave.py:94-95`)
   - **How it's reached:** two sessions toggling at the same moment both write `state.tmp`. Then `os.replace` keeps only the last writer, so one session's on/off is lost. If the data folder could be written by another user, a planted symlink at `state.tmp` would redirect the write.
   - **Effect:** low, because the folder is normally the user's own.
   - **Fix:** create the temp file with `tempfile.NamedTemporaryFile(dir=path.parent, delete=False)` (unique name, `O_EXCL`), then `os.replace` it.

3. **Sessions without an ID share one switch** (`cave.py:109`)
   - **How it's reached:** if the input has no `session_id`, the key is `""`, so all such sessions share one on/off setting.
   - **Effect:** wrong mode only, not a security problem.
   - **Fix:** if `session` is empty, don't call `set_mode` and use the default mode.

## Not checked

- `hooks/hooks.json`: NOT CHECKED. Any shell injection in how the hook commands are built would live there. This file only reads it in the selftest (`cave.py:188-189`).
- `skills/caveman/SKILL.md` and `.claude-plugin/plugin.json`: NOT CHECKED (they are trusted plugin files that this script reads).
- Whether Claude Code always sets `CLAUDE_PLUGIN_DATA` to a folder only the user can write to: NOT CHECKED.
