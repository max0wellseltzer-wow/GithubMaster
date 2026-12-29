# What GHM does, and who covers each part

GithubMaster (GHM) is Max's kit of pieces (guards, checks, kits, starts) that set up a workspace for Claude Code
sessions, plus a bench that proves the pieces stack and pay. It runs behind one command, `ghm`. Counted on master
7ee64536: 129 *GHM.py tools, 112 `ghm` command rows in CONTRACT.md, 347 pieces, 56 stacks, 244 presets, 346
catalogue skills and 52 repo skills, 15 workflows and 5 repo agents.

| Area | What it does | Main tools | Meter | Agent |
|---|---|---|---|---|
| Pieces | hooks that guard, check, trim, remember and steer a session | loadout/guards, checks, kits, starts; PIECES.md | ladder.p3plus, ladder.no_selftest | wake, sharpen |
| Stacks and presets | install a named set of pieces in a workspace, or a whole way of working | applyGHM, presetGHM, everywhereGHM, readyGHM | pieces.unreachable | wake |
| Bench | exams under each arm; which pieces pay, what to buy next, the default preset | benchGHM, seriesGHM, nextGHM, crownGHM, creditGHM, atlasGHM, ladderGHM, stampGHM, evolveGHM | bench.missing, vows.owed, bench.unstamped | bench-buyer, wake |
| Self-proof gate | the proofs a change must pass | verifyGHM, checkupGHM, provenGHM, speedGHM, surfaceGHM, mutantsGHM, vaccineGHM, noargsGHM | verify.failed, guards.unnoticed | sharpen, every agent as a guard |
| The front door | one command, its contract, plain-words search | ghmGHM, CONTRACT.md, hearGHM, goldenGHM, contractdiffGHM, apps/mcp | surface.unpinned, docs.dead_refs, finder.held_miss | door-keeper |
| Skills | the catalogue, its listing and the installer | skillsGHM, loadout/skills, .claude/skills | skills.over_cap, skills.no_trigger | skill-tuner |
| Workspace care | is a workspace alive, what hurts, fix and sync it | doctorGHM, the clinicians (acupuncturist to somnologist), nurseGHM, upstreamGHM, bisectGHM, gauntletGHM | fleet.faults, clinic.findings | fleet-keeper, clinic-rounds |
| Many sessions and PRs | census, bring PRs level, fold branches | loadout/fleetGHM, firesGHM, claimGHM | prs.undecided, prs.conflicting | pr-lander |
| Notes for later sessions | undone work, Max's asks, handoffs, vaults | UNDONE.md, ASKED.md, memory/, handoffs/, workshop/vaults | undone.triage, undone.waits_max, asked.open | undone-sweeper |
| Unattended work | nightly fix, issue-to-PR, owner's weekly page, capped runs | cloud-environment/nightshift, factory.line, weeklyGHM, awayGHM, workshop/lab | glue.unrouted | loom |
| Cost and usage | what sessions spent and where | usageGHM, scoreGHM, pulseGHM, rhythmGHM, latestGHM | read by clinic-rounds | clinic-rounds |
| Apps | desktop, VS Code, phone UI, workbench, plugins, MCP server | apps/ | no meter of its own; their selftests sit in the verify gate | (gate only) |
| Research and lab | dated studies and trials | workshop/research, workshop/lab | none: a dated record, not a function | none |

Gaps, stated plainly. The apps have no meter beyond their selftests, so no agent claims a 5x for them. The research
folders are a record and are not targeted. Speed is held by speedGHM's budgets inside the verify gate and is not a
5x target. Nightshift, away and the evolver spend money on a schedule or a key: no agent here starts, schedules or
changes them. The one change to them is step 4d in nightshift's task.md, made on this branch.
