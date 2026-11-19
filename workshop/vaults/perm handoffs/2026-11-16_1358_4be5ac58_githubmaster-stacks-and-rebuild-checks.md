# Handoff: GithubMaster, 2026-11-16 (self-guard, stacks, rebuild checks, vaults)

For a fresh agent continuing in `C:\GithubMaster`. This file only points and adds what is written nowhere else.

## Read these first (they hold the state; nothing here repeats them)

| What | Where |
|---|---|
| The repo's map: kinds, checks, stacks, worktrees, how it guards itself | `C:\GithubMaster\README.md` |
| Every piece, what it is, what it needs, which stacks hold it (generated) | `C:\GithubMaster\workshop\maps\PIECES.md` |
| What stacks on what, and what each stack costs (generated) | `C:\GithubMaster\workshop\bench\STACKS.md` |
| This session's note: what is true now, the other repos, what is open | `C:\brain\brain\handoffs\2026-11-16_1320_4be5ac58_githubmaster-self-guard.md` |
| What changed, commit by commit (17 commits) | `git -C C:/GithubMaster log 7b1b37e..HEAD` |
| Max's standing rulings, in his words | `C:\Program Files\ClaudeCode\sacred\max-rulings.md`, and `loadout/practices/README.md` |
| Where a new file or folder may go | `C:\Program Files\ClaudeCode\sacred\new-files-and-folders.md` |

GithubMaster's tree is clean except `Slopvault1/` (Max's vault, untracked). Nothing is pushed anywhere.

## Waiting on Max (asked, not answered)

1. Commit, by name, the files left uncommitted in other repos? Recommended yes. They are:
   - `C:\autotrade.2`: `.claude/hooks/stop_check.py` (changed) and new `dupes_guard.py`, `dupes_check.py`, `island_check.py`, `judge_check.py` beside it. Other uncommitted files there are not this session's.
   - `C:\Autotrade.3`: `config/stack.txt` (new), `config/allowed-new.txt` (one line).
   - `C:\brain`: the handoff note named above.
2. Leave `C:\Autotrade` untouched (his directory marks it archived, read-only; he also said "apply to autotrade")? Recommended yes.
3. Build an `incidents` kind next: each real mistake becomes a case the bench replays against the guards? Recommended yes.
4. Make `deny.base` ask Max before every `git commit`? Recommended yes.
5. Where did he see "python did not find the executable"? Not reproduced: every `python` runs, the pre-commit hook passes through PowerShell, Token Optimizer's hooks run.

## Not done

- `Slopvault1/` is still at the repo root. Move it to `workshop/vaults/` only when Obsidian is closed (it was open all session).
- The two canvases were checked against the JSON Canvas format, never seen inside Obsidian.
- Other kinds bred but not built: `briefs` (one budgeted piece owns what a session reads at start), `lanes` (one session, one worktree, one claimed set of folders).
- Known weak spots: installers only add (no way to remove a piece); the skeleton exists twice (text in `seed.py`, files in `project.base`); `apply.py` is 69 lines.

## What Max said this session (obey these; quoted exactly)

- "Do not over engineer or slop up our githubmaster folder whatever you do."
- "my github master which is above all essential to stay concise and clean" (said after a handoff was written into it: GithubMaster holds no handoffs, prompts or session notes).
- "Keep 8" (send-backs before the gate shuts a response down).
- "I wish you wouldn't bother me with the bad reasoning I have specifically asked you not to force upon me." (report results, not self-analysis).
- "no weak nonapplicable tests" (prove on his real repos and data, not invented fixtures).
- "who told you gates only get one attempt?" (do not pick a number or word a rule for him; ask).

Also learned: a new folder is his decision, ask first; do not commit in a repo he did not say to commit in; never put his name on words he did not type.

## How work goes here (costly to rediscover)

- A hook refuses heredocs and `python -c` that contain a backslash. Write the script to the scratchpad with the Write tool and run the file.
- `git add -A` is refused. Add files by name.
- In GithubMaster, sessions cannot edit `config/checks.txt`, `config/twins-allowed.txt`, `.githooks/pre-commit`, `.claude/settings.json`, nor run any `git config ... core.hooksPath` command, even to read it. If one of those must change, Max does it.
- Every Write and Edit in GithubMaster goes through the dupes guard: it refuses twin names and prints a hint naming files that share a new file's words.
- Every commit runs the gate (about 15 seconds). The full bench takes about 9 minutes: run it in the background and do not edit `loadout/` while it runs, or it reports false failures.
- `general-purpose` subagents are denied by his settings. `lean-worker` is the substitute.
- The lean small-model call (no tools, hooks, plugins or settings; about 2,000 tokens fixed, 2 seconds) is `ask()` in `loadout/checks/rebuild/rebuild.judge/judge_check.py`. Reuse it; do not write another.
- This session worked under a rule Max asked it to set for itself: every new file uses existing GithubMaster code, stays at 60 lines or fewer, and is proven on his real repos. It caught two real bugs.

## Suggested skills

- `caveman:ultracave`: the reply style he switched on; it stays on until he says stop.
- `mattpocock-skills:grilling`: he asks for "grill-me" rounds. Number the questions, give a recommended answer, word each so yes accepts it.
- `graphify`: `graphify-out/graph.json` exists (623 nodes, docs included). Query it before reading files.
- `librarian`: finds his library skills by name. Ones he names: `cross-breed`, `fascination-forge`, `mutation-forge`, `word-sex`.
- `skill-maestro`: he invokes it. Run `score`, then rate each pick afterwards; it reports unrated runs as debt.
- `superpowers:verification-before-completion`: before saying anything is done or passing.
- `mattpocock-skills:handoff`: for the next handoff. It goes in Temp or `C:\brain\brain\handoffs`, never in GithubMaster.
