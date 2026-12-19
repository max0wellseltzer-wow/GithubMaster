I checked every path:line the report cites against `loadout/guards/rules/rules.base/rule_guard.py` and `.claude/settings.json`. Nearly all claims hold. I found no false claim, but two are stated more firmly than the lines support.

## Claims checked and true
- **Not wired:** the PreToolUse groups at `.claude/settings.json:169-224` are dupes_guard, layout/guard, rtk_guard, `rtk hook claude` and herdr_guard. Stop and SessionStart (`:226-336`) don't include rule_guard. I also confirmed that `config/do-not-edit.txt` and `.claude/hooks/rule_guard.py` don't exist (both reads failed).
- **Code references are right:** `ALWAYS_PROTECTED` (`rule_guard.py:44`), `read_globs` (`:113-114`), `wire()` and its matcher (`:219-221`), `on_edit` resolving and taking `relative_to` (`:198-200`) then denying (`:203-206`), `is_rule_file` (`:54-57`), `RULE_NAMES`/`RULE_DIRS` (`:49-51`), the Stop flow (`:175-192`), `--exclude-standard` (`:72`), the ignored files included at `:130`, `stop_hook_active` (`:167`), and the snapshot fallback (`:171-174`).
- **Rows 1–9 and 13–16:** these follow from the code as written. `CONVENTIONS.md`, `AGENTS.override.md`, `.windsurf/rules/` and `.claude/agents|commands|skills` are not in `:49-51`.
- **Row 18 holds:** joining `.git/worktrees/x` with `/.git` gives `/.git`, whose parent is `/`. `/` is a parent of every absolute path, so `ROOT=/` (`:268-269`). `git_dir(/)` is then None, so Stop and Start return 0 (`:165`, `:156`). The variant `/repo/CLAUDE.md/.git` gives `ROOT == at`, so rel is `"."` and the edit passes at `:201`. The limits at `:21-25` don't mention this.
- **Settings references:** `Bash(rm -rf*)` is at `.claude/settings.json:106` and `NotebookEdit` is at `:22`. The hooks block is at `:168-381` and `install()` is at `rule_guard.py:241-250`.
- **Fix 7:** the `reported` map (`:181-183`) does stop repeat blocks when the hash hasn't changed, as claimed.

## Unsupported or imprecise claims
1. **Row 17, "overwrite it with `"rules":["CLAUDE.md"]`":** this variant is credited to "`:171` OSError → `:173` … `:174` return 0". An overwritten but valid JSON file raises no OSError. That variant gets past the check through `spared` at `:175-176`, not `:171-174`. The verdict (PASSES) is right, but the cited line is wrong for that half of the row.
2. **Row 12, "git lists the link as `.claude/rules` (no trailing `/`)":** this is git's behaviour and nothing in the repo shows it. Unlike row 11, it isn't marked NOT CHECKED. The `is_file()` half of the reason (`:96`) is supported.
3. **Row 19, "nothing is recorded":** `:167-168` does return before any write, so this is true. But calling the result "PASSES" assumes there is no later non-active Stop in the same session. The row's "the session then ends" covers that, so this is only a minor caveat.
4. **Smaller point 1:** the claim that NotebookEdit uses `notebook_path` is outside knowledge, and the report labels it that way, so it is acceptable.

The `rules.base/install.py` claim is marked NOT CHECKED. I did not check git's handling of symlinks or nested repos either.

VERDICT: 4 keep
