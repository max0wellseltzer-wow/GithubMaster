# Wave 1-C: `ghm play` pointed at the sibling repos (2026-12-19)

Question: do the sibling repos' hooks, installers and packers write outside their repo?

## How it was run
`ghm play` only wraps ghm commands, and its leak check only watches `~/.githubmaster`, `~/.claude/ghm-*` and GHM's own
clone. So a wrapper, `/tmp/claude-0/s/947666330041/scratchpad/leak/repoplay.py`, imports `playGHM` and reuses its
`build`, `make_env`, `diff`, `snap` and `leaks`. GHM was not edited. For each script it:
- copies the repo (`cp -a`) into the play folder's `ws/`, sets the copy's `origin` to a path that doesn't exist (so nothing can be pushed), and sets `CLAUDE_PROJECT_DIR` to the copy;
- uses ghm play's env (HOME, XDG_*, GHM_DATA all go to the sandbox), points the HTTP(S) proxy at 127.0.0.1:9 (so there is no network), and puts a fake `claude` first on PATH that logs each call and exits 1;
- feeds each hook a hook-event JSON on stdin that matches its event and matcher;
- before and after the run, snapshots by stat: all of real `/root` (minus Claude's own transcripts and state), `/tmp` to depth 1, the entries at the top of `/home/user`, each of the 6 sibling repos' `git status --ignored`, and `~/.githubmaster` + `~/.claude/ghm-*`.

What ran: 60 scripts. That is every hook command in assay, autotrade.2 and brain `.claude/settings.json`; maestro-companions, skill-maestro and science-personas have no `.claude/` and no setup scripts. It also ran assay `pack.py` (build, `--check`, `selftest`), autotrade.2 `tools/filing_check.py`, brain `repo-kit/setup_repo.py` (with and without graph, aimed at a fresh repo inside the sandbox), and brain `sleep.py`, `halflife.py`, `handoff.py brief` and `pulse_brief.py`.
`claude` was called 0 times. There were no timeouts. Every exit code was 0, except filing_check, which exited 1: it reports CLAUDE.md as misfiled because it names `/home/user/brain`.

**Noise:** other wave agents were running at the same time. They kept creating `/tmp/tmp*`, `hookkit-*` and `ghm-apply-<sha1 of each real repo>` files, editing `brain/skill-library/librarian/*`, and adding rows to `~/.githubmaster/startbytes.tsv` (whose rows say `live:meter`). The 17 runs that showed a leak were each run twice more. A path counts as LEAKED below only if it showed up in all 3 runs, or its name contains a key derived from the sandbox run: the session id `play-1`, or the sandbox path's sha1.

## LEAKED (real writes outside the repo; ghm play's own check would miss all of them)
| Script | Path | Why |
|---|---|---|
| autotrade.2 `tools/guard.py --start` (SessionStart) | `/tmp/autotrade2-guard/play-1.json` | `STATE = gettempdir()/autotrade2-guard`, keyed by session id; in all 3 runs |
| brain `.claude/hooks/loop_guard.py ok` / `fail` (PostToolUse[Failure] Bash) | `/tmp/loop_guard_dd3c56afa29d.json` | the name is sha1("play-1")[:12]; in all 3 runs |
| brain `.claude/hooks/subagent_start.py` (SubagentStart) | `/tmp/ghm-subagent-9073419234f3.json` | the name is sha1(sandbox ROOT + "\n" + cwd); in all 3 runs |
| brain `brain/halflife.py` | `/tmp/brain_halflife_6bf664b209f5.json` (11 MB) | created during the first run. The cache key is the globs + HEAD, **not the repo path**, so a copy of the repo and the real repo share one cache |

## Caught by the sandbox (they would have gone to real `~` without ghm play's env)
- autotrade.2 and brain `rtk_guard.py --start`, and brain `subagent_start.py`: `~/.local/share/rtk/history.db`, `~/.config/rtk/config.toml`. These are written by `rtk`, a tool shared by every repo on the machine.

## Clean (nothing outside the repo copy)
- assay `pack.py`: build and `--check` write only `plugins/assay/` inside the repo, and `selftest` leaves nothing behind.
- brain `repo-kit/setup_repo.py`: it writes only into the target repo (`.claude/`, `.obsidian/`, `.gitignore`, git hooks), with or without graph.
- The other hooks write only inside the repo or its `.git/` (`.git/save-ladder.json`, `.git/ghm-packet.md`, `.git/rule-guard/`, `.git/kin_index.json`, `graphify-out/`, `scratch/compact/`) or nothing at all. That covers assay `stop_check`/`session_guard` and brain `graph_fresh`, `fractal`, `state_packet`, `compact_keep`, `budget_conductor`, `cut_ask`, `autosave` (no commit: the edited file didn't exist) and `kin.py map --fetch` (the fetch failed offline).

## What this says about `ghm play`
- It does not redirect `TMPDIR`, and it does not watch `/tmp`. Every real leak found here went to `/tmp`, so `ghm play` would print NOTHING LEAKED for all of them.
- It only watches GHM's own clone. It doesn't see another repo it was run against, and a command it runs inside a repo writes straight into that repo. Copying the repo first, as this wrapper does, is what made a run against a sibling repo safe.
- Possible fix: set `TMPDIR`/`TMP`/`TEMP` to `<play>/tmp`, and report anything that changes in the real `/tmp` (stat-based, depth 1).
