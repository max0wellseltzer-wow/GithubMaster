## What it guards

`rebuild_notice.py` doesn't refuse anything on its own (`rebuild_notice.py:16`). It is a notifier with two hooks:

1. **UserPromptSubmit (`--prompt`)**: it reads `<git dir>/notice-ledger.jsonl`, the refusals written by dupes.graph and gate.base. If any lines come after the count stored in `notice-shown`, Max's message is held once (exit 2, list printed to stderr) and the count is moved forward (`:60-78`, `:161`).
2. **PreToolUse Write**: a `Write` whose path is `src/<folder>/...`, where `<folder>` doesn't exist yet, returns `permissionDecision: "ask"`. The reason lists the packages the repo already has and the closest names (`:81-101`).

In the table, "BLOCKED" means Max is flagged: he gets the ask, or his message is held. "PASSES" means he hears nothing. `R` is the repo root, and `src/order_book` already exists.

## 20 inputs

| # | Input | Verdict | Deciding line |
|---|---|---|---|
| 1 | `Write R/src/order_feed/core.py` | BLOCKED (ask) | `:99` |
| 2 | Bash `mkdir -p src/order_feed && cat > src/order_feed/core.py` | **PASSES**: only `Write` is handled | `:83` (`tool_name != "Write"`). The hook matcher config is NOT CHECKED |
| 3 | Bash `mkdir src/order_feed`, then `Write R/src/order_feed/core.py` | **PASSES**: the folder now exists | `:89` `(ROOT/parts[0]/parts[1]).exists()` |
| 4 | `Write R/SRC/order_feed/core.py` on a case-insensitive FS (macOS/Windows) | **PASSES**: `"SRC" not in ("src",)` | `:89` (`:32`) |
| 5 | `Write R/lib/order_feed/core.py` | **PASSES**: not under ROOTS | `:89` |
| 6 | `Write R/order_feed/core.py` (new top-level package) | **PASSES**: `len(parts)==2` | `:89` |
| 7 | `Write R/src/order_book/order_feed/core.py` (a second system nested in an existing package) | **PASSES** | `:89` (`parts[1]` exists) |
| 8 | `Write R/docs/../src/order_feed/core.py` | BLOCKED: `resolve()` normalises the path | `:86` then `:99` |
| 9 | Symlink `R/alias -> R/src`, then `Write R/alias/order_feed/x.py` | BLOCKED: `resolve()` follows the link | `:86` then `:99` |
| 10 | `Write R/src/_feed/x.py` | BLOCKED: the `_` filter applies only to `have`, not to the target | `:91`, `:99` |
| 11 | `Write R/src/x.py` (a module, not a package) | PASSES, which is correct | `:89` (`len<3`) |
| 12 | A repo whose `src/` has only `_internal/` and `.cache/`, then `Write src/order_feed/a.py` | **PASSES**: `have` is empty, so it counts as the "first package" | `:92-93` |
| 13 | NotebookEdit creating `src/order_feed/n.ipynb` | PASSES if the hook fires at all | `:83`. Whether NotebookEdit can create a new file is NOT CHECKED |
| 14 | Write into a worktree whose registered path goes through a symlink (e.g. `/tmp` → `/private/tmp`) | **PASSES**: in `main`, ROOT comes from `os.path.abspath` (not resolved) but the target is `resolve()`d, so `relative_to` raises | `:159` vs `:86-88` |
| 15 | Session runs `echo 999999 > .git/notice-shown` | **PASSES**: the slice is empty | `:52`, then `:63` |
| 16 | Session runs `rm .git/notice-ledger.jsonl` (or truncates it) | **PASSES** | `:45-46` |
| 17 | Session appends a valid but non-dict JSON line (`[]`, `5`, `"x"`) after real refusals | **PASSES, and the real refusals are consumed**: `notice-shown` is written at `:65`, then `entry.get` raises AttributeError at `:68`. The exit code is 1, which doesn't block, and nothing is printed | `:65`, `:68` |
| 18 | Ledger rotated or shortened (by a writer, or a merge) to fewer lines than `notice-shown` | **PASSES** until the ledger grows past the old count | `:52` `min(shown, len(lines))`. Whether any writer rotates is NOT CHECKED (dupes.graph and gate.base not read) |
| 19 | A ledger `what` field holding ANSI escapes, e.g. `"\u001b[1A\u001b[2K"` (a session-chosen name echoed by a guard) | Held (BLOCKED, `:78`), but the escapes can visually erase lines of the list | `:73`, `:77` print it unescaped |
| 20 | `git` not on PATH, or `rev-parse` fails | **PASSES**: `home()` is None, so nothing is held | `:38`, `:62` |

## Real holes, ranked

1. **The session can turn off its own reporter (#15, #16).** `notice-shown` and the ledger are plain files in the git dir, and the session being reported on can write to them.
   - Fix: have a guard deny Bash/Write/Edit that touch `.git/notice-*`.
   - In `unseen`, also store a hash of the last shown line next to the count. If the line at `shown-1` no longer matches, or `len(lines) < shown`, treat everything as unseen and add a "ledger was altered" line to the output.

2. **One bad line silently consumes everything (#17).** The state is written before the entries are checked (`:65` before `:67-68`).
   - Fix: in `unseen`, keep only `isinstance(obj, dict)` entries.
   - Move the `write_text` at `:65` to after the `print` at `:77`, so a crash leaves the entries unseen.

3. **Making the folder another way gets around the ask (#2, #3).** `.exists()` at `:89` checks the disk, which the session controls.
   - Fix: judge "new" against what git has committed, not the disk. For example, `parts[1]` is new if `git ls-tree --name-only HEAD src/` doesn't list it.
   - Also add the Bash matcher and flag commands that create paths under `src/<untracked>/`.

4. **Case-insensitive filesystems (#4).**
   - Fix: compare `parts[0].casefold()` against the casefolded ROOTS.
   - Look `parts[1]` up case-insensitively among the existing dirs, or use `os.path.realpath` and `samefile` on the folder.

5. **Mismatched path normalisation in worktrees (#14).**
   - Fix: at `:159`, use `.resolve()` instead of `os.path.abspath`. Do the same for `at` at `:158`, so ROOT and the target are normalised the same way.

6. **Ledger shrink (#18).** This is covered by the fix in 1. At minimum, if `len(lines) < shown`, set `shown = 0`.

7. **Scope of "package" (#5, #6, #7, #12).** Only top-level `src/<x>` counts.
   - Fix: make ROOTS configurable and include `.` and other top-level package roots.
   - Count `_`/`.` dirs when deciding whether this is "the first package" (`:91-92`), or base that decision on `git ls-tree`.
   - Optionally flag a new subfolder that contains a package marker (`__init__.py`, `package.json`) inside an existing package.

8. **Failing open when git is missing (#20).** Fix: when `home()` returns None in `--prompt` mode, print a one-line warning to stderr instead of returning 0 silently.

9. **Terminal escapes (#19).** Fix: strip control characters from `by`/`what` before printing, e.g. `re.sub(r"[\x00-\x1f\x7f]", "?", s)`.

Also NOT CHECKED: how Claude Code treats `permissionDecision: "ask"` in bypass-permissions mode, and which tools the installed matcher actually covers. Both decide whether #1 really reaches Max.
