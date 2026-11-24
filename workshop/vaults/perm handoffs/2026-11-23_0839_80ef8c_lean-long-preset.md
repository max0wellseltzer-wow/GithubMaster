# Handoff: lean-long preset (longer and cheaper), 2026-11-23

## Where
- Worktree: `C:\GithubMaster\.claude\worktrees\token-savings-optimization-a72485`, branch `claude/jolly-bouman-80ef8c`.
- Last commit `3a45b46` (gate OK). Earlier this-session commits cherry-picked onto it: `17857d7`, `22a0e66`, `1e0d1e7`, `debd78b`.
- Uncommitted: `workshop/bench/usage.txt`, `workshop/bench/exams.txt` (bench rows still being appended). `scratch/` never committed.
- Nothing pushed.

## Read first (do not re-derive)
- `workshop/vaults/wayfinder/first-whole-preset/MAP.md`: the map, Max's rulings quoted (incl. "longer and cheaper is for sure the first build...", and stackables "allowed unless it changes what the preset fixes").
- `.../08-implements-as-arms.md` (arms list), `.../09-what-the-prefix-costs.md` (research + start-load measurements), `.../03-the-task-set.md`, `.../06-measuring-harness.md`.
- Pieces built: `loadout/kits/tools/tools.lean`, `loadout/kits/reads/reads.once`, `loadout/kits/packet/packet.state`, `loadout/kits/trim/trim.pointer` (pytest cut), preset `loadout/presets/lean-long.json`. Each docstring says what, why, measured numbers.
- Bench: `workshop/bench/benchGHM.py` `--exam ... --arm <preset>` / `--arm <preset>~<piece>` (leave-one-out), `--rent`, `--startload <repo>`; reads `modelUsage` now.

## Running when this was written
Background job (may have finished): leave-one-out on long task (`bare`, `lean-long`, `lean-long~tools.lean`, `~reads.once`, `~trim.pointer`), then task 4 resume (`resume-exam.toml`: `bare`, `lean-long`, `lean-long~packet.state`), then `--rent`. Rows land in `workshop/bench/usage.txt` (rows with `"usage_from": "modelUsage"` are the trustworthy token counts; cost_list_usd is always whole). If not finished, re-run:
```
python -B workshop/bench/benchGHM.py --exam C:/Autotrade.3 --questions workshop/vaults/wayfinder/first-whole-preset/long-task/long-exam.toml --model sonnet --arm bare --arm lean-long --arm "lean-long~tools.lean" --arm "lean-long~reads.once" --arm "lean-long~trim.pointer"
python -B workshop/bench/benchGHM.py --exam C:/Autotrade.3 --questions workshop/vaults/wayfinder/first-whole-preset/long-task/resume-exam.toml --model sonnet --arm bare --arm lean-long --arm "lean-long~packet.state"
python -B workshop/bench/benchGHM.py --rent
```
Each sonnet arm ~$0.2-0.75, 5-12 min. Commits take ~2-3 min (gate runs all selftests); run them in the background.

## Results so far (one run each = lead, not proof)
Long task, tools on, cost from billed total: bare $0.314 / 508 s; solo-recall $0.218 / 752 s; lean-long $0.211 / 379 s; all RIGHT. Token columns of those three rows are partial (old parser).

## Next
1. Record the batch's rows + rent table in ticket 06 / 09; commit usage.txt and exams.txt.
2. Cut any piece whose leave-one-out shows no receipt (Max: no fat in GithubMaster).
3. More runs per arm before calling anything a result (variance is large: bare cost $0.75 one day, $0.31 the next).
4. Ticket 07 (preset draft) after 08 arms; Max's other remaining arms in 08: haiku reading subagents, Codex plugin, graphify MCP query, rent ledger.

## Waiting on Max
- **Duplicate:** the session in `C:\GithubMaster\.claude\worktrees\gifted-lamarr-1781ec` (branch `claude/githubmaster-refactor-932f78`) built `loadout/kits/deny/deny.tools` (staged, uncommitted), the same job as `tools.lean`, and put it in solo-recall. The dupes guard will refuse both at merge. Asked Max which stays; no answer yet. Do not edit that worktree.
- That session also changed Max's user settings (16 plugins off, skills copied to `C:/brain/skill-library`), per its ticket 08 note "Max's 'Yes to all' to round 4".
- Older open items: 4 inert hook files in `C:\GithubMaster\.git\hooks\` (Graphify installer); fractal.base's `fractal-out/` fails Autotrade.3's filing check (`tools/filing_check.py` allows only `graphify-out`).

## Traps learned (don't repeat)
- Denying `ToolSearch` loads every deferred schema: start 32,998 -> 58,533 tokens.
- A project-level `skillListingBudgetFraction` changed nothing; plugin skills ignore `skillOverrides`.
- `usage` in the result event can be partial; use `modelUsage`.
- Cache writes are the 1-hour kind (2x input price).
- Hooks: PostToolUse `updatedToolOutput` works for Bash and Read (probed). Hooks copied into repos must be standalone (dupes guard refused a `git_dir` twin; inline the git call).
- Heredocs with backslashes are refused by a hook: write scripts to the scratchpad with Write, then run them.
- `CLAUDE_CODE_AUTO_COMPACT_WINDOW` floor is 100000.

## Max's standing rules
Never report a value you can't prove; emit a status. Don't trust the AI about itself. Don't make up Max's instructions. Keep GithubMaster concise and clean; no slop. Count the cost of saving measures. Commit when done.

## Suggested skills
- `librarian` (Max's custom skills, e.g. `land-a-change`, `finish-everything`).
- `superpowers:verification-before-completion` before claiming any result.
- `mattpocock-skills:grilling` if a design decision needs Max.
- `caveman:caveman` (Max runs ultracave mode).
