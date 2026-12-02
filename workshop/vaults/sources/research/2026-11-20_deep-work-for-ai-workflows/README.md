# Research, 2026-11-20: Deep Work crossed with AI sessions

Question: what do Cal Newport's Deep Work and 7 articles read in full (METR, Chroma, Breunig, Anthropic, Osmani,
Gloria Mark, Newport) say GithubMaster should add, so sessions waste less? Five research agents, one writer.
Facts are tagged `[V]` read on the primary page, `[S]` secondary or snippet, UNVERIFIED not confirmed.

| file | what it is |
|---|---|
| `REPORT.md` | the answer: 7 core articles, a fact-check of the video, the map of 10 methods to agent mechanisms, 7 ranked pieces, how to organize by session type, a scoreboard |
| `notes/1_deep_work_human_science.md` | Newport's methods and the studies behind them (attention residue, interruptions, planning fallacy) |
| `notes/2_context_engineering_machine_side.md` | how models do with long or crowded context, caching prices, compaction |
| `notes/3_human_ai_workflow_practice.md` | METR, parallel agents, Claude Code's own best-practice and cost pages |
| `notes/4_githubmaster_inventory_and_gaps.md` | every piece mapped to a Deep Work method, the gaps, what was already rejected and why |
| `notes/5_full_reads_verification.md` | the blocked articles read in full later; 9 earlier claims corrected |

## What was built from it

| report's rank | built as | note |
|---|---|---|
| 1 shutdown stub | `loadout/kits/shutdown/shutdown.stub/` | a kit, not a check: it gives no verdict. Stubs go in the checkout's git folder, so the doctor never sees them as another session's uncommitted work |
| 2 goal line | `loadout/kits/goal/goal.line/` | as proposed |
| 3 usage report | `loadout/usageGHM.py` | the report called it rentGHM; renamed so the name says what it shows |
| 4 hook meter | `workshop/bench/benchGHM.py --meter <repo>` | prints only: a new page in `workshop/bench/` is outside the layout |
| 1's variant | `loadout/kits/remember/shutdown/shutdown.stub+ask/` | built 2026-11-27, Max: "build your favorite". The same hook with `--ask` at Stop; in the five session presets |
| session types | `loadout/presets/experiments/rhythm/{plan,deep,batch,review,away}.json` | built 2026-11-30 on the `rhythm` stack (another session built it). One list of pieces, so a switch leaves nothing behind; limits are starting values, unmeasured |
| 7 briefs | `loadout/kits/shrink/briefs/briefs.base/` | built 2026-11-30. Start text under one runner and budget, resume shows only what changed: resume 2,623 B -> 752 B, 0 B unchanged, on a `full` workspace; fresh start unchanged. `--undo` restores the hooks |

Left, and why: ranks 5-7 (cold-cache hold, lanes, briefs) wait for the numbers ranks 3-4 now give, as the
report says. On 2026-11-27 Max asked for the favorite first and to be reminded of the rest: briefs (rank 7) and
the `rhythm` stack with its five session-type presets are next, on his word. The `rhythm` stack and the session-type presets, and every scoreboard line's threshold, are the
owner's call. Both new kits are in the `full` stack, and so in `knowing` (the owner's ruling, 2026-11-20).
`STACKS.md` measures them only after the next full bench run on the owner's PC.
