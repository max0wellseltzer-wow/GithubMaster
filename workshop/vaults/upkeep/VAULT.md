# What this folder is for

The commands to remember when GithubMaster is changed or updated, so nobody has to be told them twice. Made on
Max's word, 2026-11-20: "record a folder in git hub master that tells us all useful commands we need to
remember when updating git hub master". Nothing here is read at session start and nothing is wired to it.

Every command is run from the GithubMaster checkout (or a worktree of it). In PowerShell, `$HOME` is
`C:\Users\Max`.

| File | What it is |
|---|---|
| `VAULT.md` | this page |
| `hook_time.py` | per hook: runs, hours, seconds per run, how often it timed out, read from session transcripts |
| `hook_run.py` | runs every hook in a repo's settings once, now, and times it |
| `rulings.py` | Max's words pulled from the handoff notes: proposed practice rows, the asks done / closed / open, and every quote of his in code and docs checked against a note; writes nothing |

## Before a change: is everything well

| To know | Run |
|---|---|
| a workspace's pieces are present, current and running | `python loadout/doctorGHM.py .` |
| GithubMaster's own 29 checks | `python workshop/bench/checkupGHM.py` |
| every piece's own selftest (seconds) | `python workshop/bench/benchGHM.py --selftests` |
| every pair of pieces and every stack (slow) | `python workshop/bench/benchGHM.py` |
| where something is, before grep or opening files | `python loadout/kits/find/fractal/fractal.base/fractal.py find "<words>"`, then `open "<id>"` |
| what a change would touch | `graphify affected <name>` |

## After a change: before it is committed

| To do | Run |
|---|---|
| the gate: every line of `config/checks.txt` must pass (the pre-commit hook runs the same) | `python -S -B loadout/checks/gate/gate.base/check_gate.py --run` |
| the gate is switched on in this clone | `git config core.hooksPath .githooks` |
| rename something everywhere it is known (shows every place; `--do` changes them) | `python loadout/renameGHM.py <old> <new>` |

## Making something new

| To do | Run |
|---|---|
| start a new piece, stack, preset, map or ticket, and get the steps that finish it | `python -B workshop/build/makeGHM.py` (folder `workshop/build/`, its README first) |
| lint one preset | `python -B workshop/build/makeGHM.py check-preset <preset>` |

## Settings and presets

| To do | Run |
|---|---|
| see the stacks and starts, and what to type | `python loadout/applyGHM.py` |
| list the presets / see one | `python loadout/presets/presetGHM.py list` / `show <preset>` |
| apply a preset to another repo (not to GithubMaster itself: it would copy hooks twice and repoint `.mcp.json`) | `python loadout/presets/presetGHM.py apply <preset> <repo>` |
| add a hook, deny rule, env value or plugin switch to a settings file without removing anything | `loadout/settings_merge.py`: `merge()`, `env()`, `plugins()` |

GithubMaster runs its own pieces from `loadout/`, not from copies in `.claude/hooks/`. Its token-saving
settings (solo-recall's output limits, web plugins off, fractal, trim and cache hooks) are in the committed
`.claude/settings.json`, so every worktree has them; `.claude/settings.local.json` reaches one checkout only.

## Hooks that time out

Plugin hooks ship limits of 5 to 30 s; on this PC they run slower than that when many sessions are open.

| To do | Run |
|---|---|
| which hooks timed out, last 3 days | `python -I -B workshop/vaults/upkeep/hook_time.py 3 C--GithubMaster` on Windows, `... 3 -home-user-GithubMaster` on a Linux clone at `/home/user/GithubMaster` (days back, then transcript folder prefix; `ls ~/.claude/projects` shows yours; a wrong prefix prints 0 runs) |
| time GithubMaster's own hooks now | `python -B workshop/vaults/upkeep/hook_run.py .` |
| raise the plugin limits again, after any plugin or marketplace update | `python $HOME\.claude\hook-limit-backups\raise_limits.py --apply` |
| see what it would raise, changing nothing | `python $HOME\.claude\hook-limit-backups\raise_limits.py` |
| put the shipped limits back | `python $HOME\.claude\hook-limit-backups\raise_limits.py --restore <YYYY-MM-DD>` |

`raise_limits.py` raises both copies Claude Code reads: the installed one in `plugins/cache/` and the
plugin's copy in its marketplace (`plugins/marketplaces/<name>/`, or the source folder of a directory
marketplace). Raising only the cache left the timeouts in place until 2026-11-20. New limits apply to
sessions started afterwards.

## Landing a worktree's work

| To do | Run |
|---|---|
| bring a worktree up to master | `git merge --ff-only master` (in the worktree) |
| put a worktree branch on master (Max's yes first) | `git -C "$GHM_HOME" merge --ff-only <branch>` (`GHM_HOME` is set in `.claude/settings.json`; on Windows, `C:/GithubMaster`) |

A session commits or merges only on Max's yes.
