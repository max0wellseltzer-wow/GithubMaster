# 2026-11-30 refresh: the installer from outside, and three x-apex leaders re-measured

Master at da087310. Everything below was run in this session; numbers are copied from the command output.

## 1. The one-line installer, run as a stranger

The README line, `curl -fsSL .../install/install.sh | sh`, in a throwaway `HOME` from `mktemp -d`.

| Step | Result |
|---|---|
| Install, as asked (`HOME=$TESTHOME`) | passed, exit 0; `ghm` at `$TESTHOME/.local/bin/ghm`. But setup said "kept at /home/user/GithubMaster": this container sets `GHM_HOME`, so it was not a stranger's run. |
| Install again with `GHM_HOME`, `GHM_OWNER`, `GHM_HANDOFF_DIR` unset | passed, exit 0; "GithubMaster 0.1.0 is kept at $HOME/.githubmaster/home" |
| `ghm doctor <empty folder>` | exit 1: `nothing  <folder> has no .claude folder: it is not a workspace, or the path is wrong` / `NOT ALIVE: 1 faults`. Expected for an empty folder. |
| `ghm uninstall <empty folder>` | exit 0: `GithubMaster recorded nothing here (no config/stack.txt, no .claude/preset.txt). Nothing to do.` |
| "Open a NEW terminal, then: ghm init" | **failed** before the fix: a new login shell said `bash: line 1: ghm: command not found` |

The bug: install.sh puts `~/.local/bin` first on its own PATH, so `uv tool update-shell` printed
"Executable directory ... is already in PATH" and wrote no shell profile. Fixed by running update-shell with the
PATH the script was started with. After the fix, in a fresh HOME: `.bashrc` and `.bash_profile` are written, and
`env -i HOME=... PATH=/usr/bin:/bin bash -l -c 'command -v ghm'` finds it.

## 2. Bench refresh

| Leader | Run | Verdict | Cost | P(best) before | P(best) after | Still leads |
|---|---|---|---|---|---|---|
| x-apex, headroom-exam, haiku | 12:27 | RIGHT | $0.08 | 100% | 82% | yes (OPEN) |
| x-apex, long-cloud-exam, sonnet | 12:36 | WRONG (9/10 checks) | $0.57 | 97% | 1% | **no**: lean-long leads at 80%, itself marked REMEASURE |
| x-apex, headroom-exam, sonnet | 12:41 | RIGHT | $0.39 | 97% | 96% | yes (SETTLED) |

Spent: $1.04.

The pieces these three runs were made on (their own rows of that day in `workshop/bench/usage.d/`):

pieces_sha: x-apex 5342b96b3178

Not run:
- lean-long on plain.toml and p13.toml (haiku): their repo, x-e7, was a scratch copy of GithubMaster on branch
  `x-e7` (merged in 262bc2b; its tip before the results commit was 6843baae). The bench rows record no commit for
  the exam repo, so its exact state cannot be proved, and the task said to run them only if it could be rebuilt
  with certainty.
- lean-long on long-exam-5m.toml: ran on Max's Autotrade repo, which is not in this container.

## Open

- long-cloud on sonnet: x-apex lost its lead after one WRONG run. The new leader, lean-long ($0.849 a run), is
  itself measured before its pieces last changed.
- x-e7: if 6843baae is accepted as its state, rows 4-5 cost about $0.05 together.
