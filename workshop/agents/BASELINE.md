# Baseline and 5x targets

Measured on master 7ee64536 (2026-12-29) with GHM's own tools, through `agentsGHM.py board`. The "branch" column is
this branch after the work done up front. Run `python -B workshop/agents/agentsGHM.py board --slow` for the
numbers now.

What 5x means here. A function's quality is rarely one number, so each function gets a meter GHM already has.
Where the meter counts defects (faults, misses, unpinned rows), 5x means a fifth of the defects. Where it counts proven
things (pieces that ran in a paid session), 5x means five times as many. A target that only guards against a
regression is marked as a guard, not a gain.

| Function | Meter (agentsGHM) | Read by | Master | Branch | Target | Gain | Agent |
|---|---|---|---|---|---|---|---|
| Pieces run in real sessions | ladder.p3plus | ladderGHM.py | 15 of 347 | 15 | 75 or more | 5x | wake |
| Pieces have a selftest | ladder.no_selftest | ladderGHM.py (P-1) | 6 | 6 | 1 or fewer | 6x fewer | wake |
| Pieces reachable from a stack or preset | pieces.unreachable | lookGHM.py unused | 16 | 16 | 3 or fewer | 5.3x fewer | wake |
| Default preset settled | bench.missing | crownGHM.py missing keel | 11 lines | 11 | 2 or fewer | 5.5x fewer | bench-buyer |
| Written promises measured | vows.owed | wave-system vows.py | 6 | 6 | 1 or fewer | 6x fewer | bench-buyer |
| Verdicts tied to a piece version | bench.unstamped | stampGHM.py check | 13 of 13 | 13 | 2 or fewer | 6.5x fewer | bench-buyer |
| Guards notice their own breakage | guards.unnoticed | wave-system forged.py | 63 of 336 | 63 | 12 or fewer | 5.3x fewer | sharpen |
| The ghm surface is pinned | surface.unpinned | ghm api commands | 27 of 112 | 27 | 5 or fewer | 5.4x fewer | door-keeper |
| Docs name only what exists | docs.dead_refs | wave-system manual.py gone | 11 | 4 | 2 or fewer | 5.5x fewer | door-keeper |
| Plain-words finder | finder.held_miss | hearGHM.py --exam (held set) | 38 of 70 | 38 | 38 or fewer | guard | door-keeper, skill-tuner |
| Skills fit Claude Code's listing | skills.over_cap | checkupGHM descriptions | 285 of 373 | 285 | 57 or fewer | 5x fewer | skill-tuner |
| Skills say when to use them | skills.no_trigger | checkupGHM descriptions | 15 | 15 | 0 | all | skill-tuner |
| Open PRs brought to a decision | prs.undecided | GitHub API, card marker | 29 | 29 | 5 or fewer | 5.8x fewer | pr-lander |
| Open PRs conflict-free | prs.conflicting | GitHub mergeable_state | 4 | 4 | 0 | all | pr-lander |
| Undone items sorted | undone.triage | UNDONE.md headers | 94 | 94 | 19 or fewer | 5x fewer | undone-sweeper |
| Undone items waiting on Max | undone.waits_max | UNDONE.md headers | 165 | 165 | none: Max decides | shown, not targeted | weekly page, undone-sweeper's menu |
| Sibling workspaces healthy | fleet.faults | doctorGHM.py per sibling | 21 | 21 | 4 or fewer | 5.3x fewer | fleet-keeper |
| Vendored skill-maestro current | fleet.maestro_behind | CHANGELOG versions | 1 (v20.1.6 vs v20.2.2) | 1 | 0 | all | fleet-keeper |
| Findings reach a consumer (glue) | glue.unrouted | agentsGHM PAIRS | 20 of 27 | 11 | 4 or fewer | 5x fewer | loom |
| The gate holds | verify.failed | verifyGHM.py --json | 1 (speed) | 0 (VERIFY OK, 8 proofs) | 0 | guard | wake, loom, sharpen, door-keeper, skill-tuner |
| Workspace clinic | clinic.findings | ghm clinic over ghm list | Max's PC only | Max's PC only | 20% of launch | 5x fewer | clinic-rounds |
| Max's asks answered | asked.open | ASKED.md | 14 | 14 | shown on the weekly page | none | (routed, not owned) |

Why two numbers have no target. A target of 33 on the items waiting on Max (the first draft had one) could only be
met by an agent closing his decisions for him, and an agent editing a meter could meet any target. So the waits are
shown on the weekly page and in undone-sweeper's menu, and the meters are protected (RULES.md, JUDGES in agentsGHM.py).

Notes on the numbers.

- The PR figures were read through GitHub on 2026-12-29: 29 open, 0 carded, 4 dirty (638, 587, 579, 534), median
  merge time 2.1 h over the last 97 merged. The sandbox that built this branch gets HTTP 403 from GitHub's REST API,
  so board prints "GitHub not read" there. On Max's PC, or with GH_TOKEN set, it reads them.
- verify failed only `speed` at baseline: doctorGHM's selftest ran at 4.0x its budget while the machine was busy
  (547 s in total). On this branch, with the machine quieter, speed passed and verify printed VERIFY OK. Run it
  alone before reading a speed failure as a regression. The selftests passed (139 s), checkup gave 45
  checks and 0 faults, noargs held 428.
- fleet.faults is 7 per sibling with the cloud path symlink in place, and 9 per sibling without it.
- Other context, not targets: fulluse 87.7% stacked and 56.6% benched; hearGHM tune 93/110, fresh 25/30, real 42/56;
  UNDONE also lists 199 "a session could do it" items, which go to the factory through loom.
- The mutants run (mutantsGHM --all) was lost to a sandbox restart and is not in this baseline. sharpen measures with
  forged.py, which covers the same question for guards and checks.
