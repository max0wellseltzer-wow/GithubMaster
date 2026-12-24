# Wave 3, H: turn built-but-off into used, measured (2026-12-19)

## Numbers
| | before | after |
|---|---|---|
| `fulluseGHM.py` OVERALL | 43.9 % | 43.9 % |
| hooks part | 37/75 (49.3 %) | 33/67 (49.3 %) |
| start text, `switchboard.py run SessionStart` (startup event, steady 2nd run) | 3,683 B | 3,494 B (-189 B) |
| start wall time (2 runs) | 18.3 s, 15.7 s | 13.7 s, 15.2 s |

- 43.9 %, not STATUS.md's 28.1 %: this container has no Deck (that part is n/a, so 4 parts are averaged, not 5) and only 2-3 transcripts.
  `workshop/maps/PIECES.md` is no longer committed (0012ec41): `python -B workshop/bench/benchGHM.py --map` must run first or fulluseGHM crashes.
- The hooks part stays level: the 8 slots switched off were copies of hooks that still run. Both the count of hooks that ran and the count of hooks fell (37/75 to 33/67).
- After: 3,494 B with the "THIS FOLDER ALREADY HOLDS UNCOMMITTED WORK" doctor line (259 B) taken out, because my own edit made the tree dirty and the before run had a clean tree. That line is doctor's normal output in any dirty tree.

## What was already on (STATUS.md, "Switched on 2026-12-18")
cache.startpack (`.claude/startpack.txt`, 16 hooks), the rejected.py Stop step (`Stop:rejected`) and `Stop:loom_deck.hook` were already slots in `.claude/switchboard.json`. Nothing more to switch on for these.

## Switched (all through `python -B .claude/hooks/switchboard.py off SLOT`; settings.json is deny-listed and was not touched)
| slot | why (evidence) |
|---|---|
| SessionStart:doctorGHM.start | The same command is the `first` line of `.claude/startpack.txt`, so doctor ran twice at every start (13.6 s each). Its line was printed twice: before, `doctorGHM: 1 known fault here ...` appeared 2 times; after, once. That accounts for the whole -189 B. |
| SessionStart:readyGHM.start | Same command in startpack.txt. Ran twice and wrote `.claude/preset.*` and settings.local.json twice. 0 B of start text. |
| SessionStart:state_packet | Same command in startpack.txt. Ran twice. |
| SessionStart:plan_guard | Same command (through hookrun) in startpack.txt. Ran twice. |
| UserPromptSubmit:plan_guard~2, PreToolUse/Stop/UserPromptSubmit:save_ladder~2 | Plain copies of slots that run the same script through `loadout/hookd/hookrun`. STATUS #5: the hookd version is byte-identical (HOOKD OK). The `~2` copies came back with merge f58a9e3f ("every switchboard slot of both sides"), so each prompt, tool call and stop ran save_ladder twice. |

To undo: `python -B .claude/hooks/switchboard.py on SLOT`.

## Not switched, and why
- **compactpack (#10)**: build-A.md measured 2,171 B for the hooks run separately and 2,172 B folded. The only gain was 4 Python starts. The switchboard already gives PreCompact a single settings entry, and compactpack would add a runner process. No net win, so it stays off.
- **startpack demote, and ablate's finding that 10 of 15 hooks say nothing**: `cache_startpack.py demote .` returns "nothing to demote". The ledger has 2 starts, and the tool's own floor is 5 (build-A.md: before that floor was added, it proposed doctor, fractal and graph_map). A hook that says nothing at a fresh start still speaks later (state_packet, goal_line). Waiting for 5+ starts, then rerunning `demote`.
- **graphify.route (#8)**: its docstring says "Measured: not measured". It would add about 200 B per Grep, and fractal and graph start text already do the routing. No evidence of a win.
- **reads.deckx (#9), day-start, day-end, loom bridge**: these need Deck, which is not installed in this container.
- **ghm mcp (#41)**: wiring it means editing `.mcp.json`, which is denied to sessions.
- **Day chains (#72, #73)**: already shipped as built-in starters in `ghm chain list`, so there was nothing to save. `ghm chain run rent-day /home/user/GithubMaster` ran here: prune said nothing (no transcripts), fit gave full+recall+quality+history+probes, and clinic found 2 things (pharmacist: `shop` undeclared in a caveman-vs-raw fixture; optometrist: 13 tall or wide files). `ghm chain on` is a trigger for each machine, which makes it Max's call.

## Sibling repos: recommendation only, nothing applied (`ghm fit`, then `ghm plan <ws> <stack>`)
| repo | fit says | plan (pieces, blockers) |
|---|---|---|
| assay | frugal + quality (1 test file, no CI, 12 commits) | frugal: 12 pieces; obsidian missing (stops obsidian.base) |
| autotrade.2 | full + quality + probes (45 tests, CI) | full: 23 pieces; obsidian and hc (herdr-core) missing (stops obsidian.base+dash, fractal.obsidian, fractal.herdr) |
| brain | frugal + recall + quality (25,345 files, 772 tests) | frugal: 12 pieces; obsidian missing |
| maestro-companions | frugal + quality | frugal: 12 pieces; obsidian missing |
| skill-maestro | frugal (no tests) | frugal: 12 pieces; obsidian missing |
| science-personas | frugal (34 files) | frugal: 12 pieces; obsidian missing |

`ghm prune`: "0 of 0 installed pieces unheard in 0 transcripts" (prune finds no transcripts here, though fulluseGHM finds 3 under ~/.claude/projects). That path mismatch is worth a look.

## Proofs
- `switchboard.py --selftest`: ok. `surfaceGHM.py`: SURFACE HOLDS (50 commands).
- `verifyGHM.py`: **VERIFY FAILED: checkup, start**. Neither failure comes from this change:
  - checkup: "brain's .claude/hooks/graph_fresh.py differs from loadout/.../graph_fresh.py". That is in a sibling repo, which this task does not touch.
  - Second run, with other agents' uncommitted work in the same tree: VERIFY FAILED: gate, checkup, speed, start.
    - gate: dupes_check flags `ghm_start.py`, `pr_census.py` and `streak_return.py`, which are other sessions' files.
    - speed: SessionEnd ran over 2x its budget while about 250 Python processes were running.
  - start: the spark-savers* presets are 5-20 B over their 2,800 budget. I put the original switchboard.json back and reran `benchGHM.py --startgate spark-savers`: still 2,805 B, the same as with the change, so it does not come from this edit. The amount over grows with the length of the preset name.
