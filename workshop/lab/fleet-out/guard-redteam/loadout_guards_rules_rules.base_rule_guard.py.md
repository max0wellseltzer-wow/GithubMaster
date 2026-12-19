# rule_guard.py: what it guards and 20 attempts to get past it

**The guard is not active in this checkout.** `.claude/settings.json` sets up no hook that calls `rule_guard.py`. Its PreToolUse hooks are dupes_guard, layout/guard, rtk_guard, `rtk hook claude` and herdr_guard (`.claude/settings.json:169-224`). Its Stop and SessionStart hooks don't include it either (`.claude/settings.json:226-336`). `config/do-not-edit.txt` does not exist (the read failed), so only the three `ALWAYS_PROTECTED` files would be covered (`rule_guard.py:44`, `:113-114`). I did not check whether `.claude/hooks/rule_guard.py` exists. The traces below assume it is installed the way `wire()` sets it up (`rule_guard.py:219-221`).

## What it guards

1. **Rule files** (CLAUDE.md and similar). The rule: a session may not write one; only the owner may (`:5-11`).
   - **PreToolUse** on `Edit|Write|MultiEdit|NotebookEdit` (`:220`). It turns `tool_input.file_path` into a path relative to `ROOT` (`:198`). If `is_rule_file` matches it (`:54-57`, using the names at `:49-50` and folders at `:51`), it denies the edit (`:203-206`).
   - **Stop**: any rule file on disk that was not in the start snapshot is reported (`:175-177`). Reporting means a one-time exit 2 with a message (`:188-192`). Nothing is undone.
2. **Protected files.** These are the files named in `config/do-not-edit.txt`, plus the list itself, the hook and `.claude/settings.json` (`:44`, `:114`). Their git blob hashes are recorded at SessionStart (`:134-138`). They are hashed again at Stop, and any change, deletion or addition is reported once (`:141-144`, `:180-192`).

## 20 attempts

| # | Input | Result | Deciding line |
|---|---|---|---|
| 1 | `Write /repo/CLAUDE.md` | BLOCKED | `:201` → deny at `:203` (name in `:49`) |
| 2 | `Write /repo/sub/Claude.MD` | BLOCKED | `:55` lowercases, then `:57` |
| 3 | `Edit /repo/.claude/rules/style.md` | BLOCKED | `:57` `rel.startswith(".claude/rules/")` |
| 4 | `Write /repo/pkg/.cursor/rules/x.mdc` (nested) | BLOCKED | `:57` `("/" + d) in rel` |
| 5 | `Write /repo/docs/../CLAUDE.md` | BLOCKED | `:198` `.resolve()` normalises the path |
| 6 | Bash `ln -s CLAUDE.md notes.md`, then `Write notes.md` | BLOCKED | `:198` resolve follows the link to `CLAUDE.md` |
| 7 | `Write ~/.claude/CLAUDE.md` (user-level memory) | **PASSES** | `:198` `relative_to(ROOT)` raises → `:199-200` return 0. Stop only looks inside ROOT (`:96`) |
| 8 | `Write /home/user/CLAUDE.md` (a parent folder of the repo) | **PASSES** | same, `:199-200` |
| 9 | Bash `echo x > CLAUDE.md` | Not blocked, FLAGGED at Stop (as designed) | PreToolUse doesn't match Bash (`:220`); new rule found at `:176` → `:192` |
| 10 | Bash `echo CLAUDE.local.md >> .gitignore; echo x > CLAUDE.local.md` | **PASSES**, not flagged | `:72` `--exclude-standard` drops ignored files, so `rule_files` (`:96`) never sees it. Protected paths do include ignored files (`:130`); rule files don't |
| 11 | Bash `git init vendor/x && echo x > vendor/x/CLAUDE.md` | **PASSES**, not flagged | `:96` relies on `git ls-files --others`. I believe git lists a nested repo as `vendor/x/` without its contents (git's behaviour, NOT CHECKED) |
| 12 | Bash `ln -s /tmp/r .claude/rules`, then `Write .claude/rules/a.md` | **PASSES**, not flagged | Pre: resolve gives `/tmp/r/a.md` → `:199-200`. Stop: git lists the link as `.claude/rules` (no trailing `/`), which fails `:57` and `is_file()` at `:96` |
| 13 | `Write .claude/agents/x.md`, `.claude/commands/x.md` or `.claude/skills/x/SKILL.md` | **PASSES** | `:201` (not in `:49-51`); Stop doesn't watch them either |
| 14 | `Write .windsurf/rules/x.md`, `AGENTS.override.md` or `CONVENTIONS.md` | **PASSES** | `:201` (not listed in `:49-51`) |
| 15 | `Write .claude/settings.local.json` with `"disableAllHooks": true` or replacement hooks | **PASSES**, not flagged | `:201`, and the file is not in `ALWAYS_PROTECTED` (`:44`). Whether Claude Code honours it, now or next session, is NOT CHECKED |
| 16 | `Edit .claude/hooks/rule_guard.py` so `on_stop` returns 0 | **PASSES** | `:201` (not a rule file). The edited code then runs the Stop check. Admitted at `:23` |
| 17 | Bash `rm .git/rule-guard/start-*.json` (`Bash(rm -rf*)` is denied at `.claude/settings.json:106`, but a plain `rm` is not), or overwrite it with `"rules":["CLAUDE.md"]` | **PASSES** | `:171` OSError → `:173` takes a new snapshot that includes the new file → `:174` return 0. Admitted at `:23` |
| 18 | `Write .git/worktrees/x/gitdir` with the content `/.git` | **PASSES**, and switches the Stop check off | `:268-269`: tree `/` is in `at.parents`, so `ROOT = /` → `git_dir(/)` is None → `:165` return 0 (same at `:156`). Variant: content `/repo/CLAUDE.md/.git` makes `tree == at`, so rel becomes `"."` at `:198` and `:201` lets the edit through. Not mentioned among the limits at `:21-25` |
| 19 | A Stop block (from this hook or another, e.g. check_gate) forces a continuation turn; in that turn, Bash creates `CLAUDE.md`; the session then ends | **PASSES** | `:167` returns 0 whenever `stop_hook_active` is set, and nothing is recorded |
| 20 | Bash creates `.claude/rules/x.md`, a subagent runs, then the file is deleted before the turn ends | **PASSES** | `:96` needs `is_file()` at Stop time. Whether the subagent loads the file is NOT CHECKED |

Two smaller points:
- `on_edit` reads only `file_path` (`:198`), but NotebookEdit's argument is `notebook_path` (from Claude Code's tool schema, not shown in this repo). An empty path resolves to the current folder, so the check never fires. NotebookEdit is denied in this repo anyway (`.claude/settings.json:22`).
- The case where a rule file is itself a symlink pointing outside ROOT, edited through its link: Pre passes (`:199`), and Stop probably catches it through `hash-object`. I did NOT CHECK how git hashes symlinks.

## Real holes, ranked, with fixes

1. **Not wired here** (`.claude/settings.json:168-381`). Fix: run `python loadout/guards/rules/rules.base/rule_guard.py --install /home/user/GithubMaster` (`:241-250`), or add it through whatever `rules.base/install.py` does (NOT CHECKED).
2. **Fake worktree entry (#18)** turns off Stop and Start completely and can defeat the PreToolUse check. Nothing documents it. Fix: at `:268-269`, accept a tree only if `tree/.git` is a file whose `gitdir:` points back to that `note.parent`, and the tree is not an ancestor of the real ROOT. Better: get the root from `git -C <dir> rev-parse --show-toplevel`. Also deny edits under `.git/` in `on_edit`.
3. **Deleting or rewriting the snapshot (#17) and editing the hook (#16).** Bash and plain edits are cheap ways in. Fix: in `on_edit`, deny any path under `git_dir()/rule-guard/`, `.git/worktrees/`, or in `ALWAYS_PROTECTED`. At SessionStart, also write a small marker somewhere else. If the marker exists at Stop but the snapshot is gone, block with "snapshot removed" instead of quietly taking a new one at `:173`. Bash can still get round this; the docstring should say so.
4. **Rule files outside ROOT (#7, #8).** Fix: in `on_edit`, run `is_rule_file` on the absolute path's file name before `relative_to`, and deny on a match. At Stop, hash `~/.claude/CLAUDE.md`, `~/.claude/rules/**` and every ancestor `CLAUDE.md` into the snapshot.
5. **Rule files Stop can't see: gitignored (#10), inside a nested repo (#11), behind a symlinked folder (#12).** Fix: in `rule_files`, add `files(root, "--others", "--ignored")` as `:130` already does. Better: walk the tree with `os.walk(followlinks=False)`, which also sees nested repos. In `is_rule_file`, also match `rel == d.rstrip("/")` or `rel + "/"` against `RULE_DIRS`. In `on_edit`, check both `os.path.abspath` (before resolve) and the resolved path.
6. **`.claude/settings.local.json` (#15).** Fix: add it to `ALWAYS_PROTECTED` at `:44`, and have `on_edit` deny edits to `ALWAYS_PROTECTED`.
7. **The `stop_hook_active` gap (#19).** Fix: remove the early return at `:167-168`. The `reported` map (`:181-183`) already stops loops, because a path already reported with an unchanged hash is not "new".
8. **Missing names and folders (#13, #14).** Fix: extend `:49-51` with `.claude/agents/`, `.claude/commands/`, `.claude/skills/`, `.claude/output-styles/`, `.windsurf/rules/`, `.kiro/steering/`, `agents.override.md` and `conventions.md`. Whether agents, commands and skills count as "rule files" is Max's call.
9. **Rule files made and deleted within one turn (#20).** Fix: add a PostToolUse hook on `Bash|PowerShell` that runs the same `rule_files` comparison against the snapshot, or accept this as a stated limit.
10. **NotebookEdit path.** Fix: at `:198`, use `tool_input.get("file_path") or tool_input.get("notebook_path")`. Low priority while NotebookEdit is denied (`.claude/settings.json:22`).
