# Handoff: lean-long preset, after the leave-one-out batch, 2026-11-23

Supersedes `C:\Users\Max\AppData\Local\Temp\handoff-lean-long-2026-11-23.md` (read it for traps and Max's standing rules; not repeated here).

## Where
- Work lives in worktree `C:\GithubMaster\.claude\worktrees\token-savings-optimization-a72485`, branch `claude/jolly-bouman-80ef8c`. Last commit `f788ef6` (bench rows, rent table, ticket 06). Working tree clean except `scratch/` (never commit). Nothing pushed.
- This session's own worktree `continue-handoff-work-45c794` is empty; do the work in the one above.
- The background batch finished; do not re-run it.

## Results (one run each, sonnet, `modelUsage` counts)
Full tables: `workshop/vaults/wayfinder/first-whole-preset/06-measuring-harness.md` (end of file). Raw rows: `workshop/bench/usage.txt`.
- All arms RIGHT.
- Long task cost $: bare 0.630, lean-long 0.545, ~tools.lean 0.393, ~reads.once 0.182, ~trim.pointer 0.319.
- Resume (phases 1+2) $: bare 0.489, lean-long 0.366, ~packet.state 0.383.
- `--rent`: absence of reads.once -0.196, trim.pointer -0.059, tools.lean +0.015, packet.state -0.001 / +0.018.
- Reading: no piece shows a receipt; variance is large (lean-long long-task cost was $0.211 in an earlier run, $0.545 now). Nothing cut.

## Next
1. Waiting on Max: rerun each arm 2x more before deciding any cut (recommended), or cut now. Ask first if still unanswered.
2. If rerun: same commands as in the old handoff (long-exam.toml arms, resume-exam.toml arms, then `--rent`); ~$0.2-0.75 and 5-12 min per arm; run in background; commits take 2-3 min (gate), run in background.
3. Cut any piece whose leave-one-out repeatedly shows no receipt (Max: no fat in GithubMaster).
4. Ticket 07 (preset draft) after 08 arms; remaining arms in 08: haiku reading subagents, Codex plugin, graphify MCP query, rent ledger.

## Waiting on Max (unchanged)
- Duplicate `loadout/kits/deny/deny.tools` (worktree `gifted-lamarr-1781ec`, uncommitted) vs `tools.lean`: dupes guard will refuse both at merge; which stays? Do not edit that worktree.
- That session changed Max's user settings (16 plugins off, skills copied to `C:/brain/skill-library`).
- 4 inert hook files in `C:\GithubMaster\.git\hooks\`; fractal.base's `fractal-out/` fails Autotrade.3's filing check.

## Suggested skills
- `superpowers:verification-before-completion` before claiming any result.
- `librarian` for Max's custom skills (`land-a-change`, `finish-everything`).
- `mattpocock-skills:grilling` if a cut decision needs Max.
- `caveman:caveman` (ultracave mode on).
