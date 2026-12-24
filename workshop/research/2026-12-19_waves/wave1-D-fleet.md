# Wave 1-D: the fleet across all 7 repos (2026-12-19, ~04:15 UTC)

Read-only. Sources: `ghm fleet census` / `collisions` / `leaks`, plus `git merge-tree --write-tree` to find real
textual conflicts. merge-tree writes objects only; it moves no refs and leaves the working tree alone.
Ages are counted from when each PR was opened. Census STATE goes by the age of the branch tip; LIVE means the tip is under 2 h old.

## Headline
- **25 open PRs** (24 after #471 merged mid-run): DONE 1, ONE MORE PASS 8, LIVE 14, STALE 2.
- **STALE: 2**: GithubMaster #443 and skill-maestro #1.
- **Census cannot see conflicts in LIVE PRs.** Classify returns LIVE before it checks `dirty`, so a conflicting branch
  with a fresh tip shows as LIVE. GithubMaster #441 is LIVE but conflicts with master.
- One branch name, `claude/amazing-mayer-hofhgm`, has an open "spark-long preset" PR in 6 repos (GHM's own preset rollout).
  It collides with existing PRs in brain (#71, conflict) and skill-maestro (#1, conflict). It also shares a file, without a textual conflict, with autotrade.2 (#4).

## Tool findings (bugs in GHM, not in the repos)
1. **`fleet census` assumes the base is `master`.** Every repo except GithubMaster uses `main`. Without `--base main` it fails with
   `compare/master...SHA 404` on 6/7 repos. Fix: default to `gh api repos/X --jq .default_branch`
   (`loadout/fleetGHM.py:60`, `loadout/skills/fleet/pr-census/pr_census.py:74`).
2. **`fleet collisions` runs selftests against the working tree, not the merged branches.** "selftest ok / 0 broken" only proves
   the checked-out branch is fine. merge-tree found 4 GithubMaster branches that conflict with master, and the tool reported 0 broken.
3. collisions lists one branch twice (`workshop/vaults/perm  changed by friendly-albattani-2i0fwx, friendly-albattani-2i0fwx`).
   It also reports benchGHM.py "selftest ok" although the output says `exam: base 0000… cannot be read here (fatal: not a tree`.
4. In census, LIVE takes priority over STALE/dirty (see the headline).

## GithubMaster (base master): 13 open at census time
| PR | Title | State | Age | vs master |
|---|---|---|---|---|
| 486 | route.reflex: more zero-token shortcuts, a built-in list | LIVE | 0 h | clean |
| 485 | Rescue work from three branches that never had a PR | LIVE | 0 h | clean |
| 484 | Bring back situations.router (PR 76 closed) | LIVE | 1 h | clean |
| 471 | bench: selftest that a folded start hook is… | LIVE → **merged 04:01** | 7 h | n/a |
| 470 | Readers of start and cloud hooks see switchboard slots | ONE MORE PASS (1 red check) | 7 h | **CONFLICT** (7 files: doctor.cloud, nap.timings, cache.lint, doctorGHM) |
| 465 | Batch 2: cut what every session pays at start | ONE MORE PASS (221 behind) | 7 h | **CONFLICT** (benchGHM.py, STACKS.md) |
| 464 | Seven more hook-wiring readers on hookkit.hooks_in_force | ONE MORE PASS (398 behind) | 7 h | **CONFLICT** (7 files: subagent_start x2, doctorGHM, presetGHM, settings_merge, ghm_strings, cache_startfile) |
| 459 | proteusGHM: promptfoo's attack strategies x the vaccine | LIVE | 8 h | clean |
| 446 | leanp --oneshot packs a small repo itself | LIVE | 16 h | clean |
| 443 | ghm says what to run next | **STALE** | 16 h | clean (but conflicts with 441 and 425 on doctorGHM.py) |
| 441 | One reader of hook wiring; layout guard covers shell writes | LIVE (masks dirty) | 16 h | **CONFLICT** (doctorGHM.py) |
| 425 | Stackable forge: flow.mod meta piece | LIVE | 18 h | clean |
| 402 | Add install/free: a pack for free Claude accounts | LIVE | 61 h | clean |

**Collisions:** `ghm fleet collisions`: 21 files changed by 2+ branches, "0 broken" (see tool finding 2).
- Hot spots: `workshop/bench/benchGHM.py` is touched by 5 branches (485, 471, 465, 459, 425).
  `loadout/doctorGHM.py` is touched by 5 (470, 464, 443, 441, 425).
  `subagent_start.py` (both copies) is touched by 3 (470, 464, 446). `.claude/preset.txt` is touched by 3 (465, 443, 425).
- merge-tree pairs: almost every pair that includes 470, 465 or 464 conflicts, because those three already conflict with master.
  Real branch-against-branch conflicts where both sides are clean against master: **443 x 425 on doctorGHM.py**.
  Also 441 x 443, 441 x 425, 441 x 485, and 441 x 471 on doctorGHM.py.
- Merge order that hurts least: the clean LIVE ones first, then 443 or 425 (whichever lands second redoes doctorGHM.py).
  464, 470 and 465 each need a master merge regardless.

## assay (base main)
| PR | Title | State | Age | vs main |
|---|---|---|---|---|
| 4 | Apply GithubMaster's spark-long preset | LIVE | 1 h | n/a |
| 1 | CI: run Assay's tests on Windows, macOS and Linux | ONE MORE PASS (2 behind) | 19 d | clean |

Collisions: none.

## autotrade.2 (base main)
| PR | Title | State | Age | vs main |
|---|---|---|---|---|
| 8 | Apply GithubMaster's spark-long preset | LIVE | 1 h | n/a |
| 7 | Add forgery_gauntlet | ONE MORE PASS (2 red checks) | 7 d | clean |
| 4 | dupes_guard: GithubMaster's faster index() | ONE MORE PASS (2 behind) | 14 d | clean |

Collisions: `.claude/hooks/dupes_guard.py` is changed by #8 and #4. merge-tree finds no textual conflict, but both bring
GHM's dupes_guard, so check that #8 doesn't overwrite #4's index().

## brain (base main)
| PR | Title | State | Age | vs main |
|---|---|---|---|---|
| 73 | graph_fresh: take GithubMaster's current copy | LIVE | 0 h | n/a |
| 72 | Move brain from frugal to spark-long; bring every hook up to date | LIVE | 1 h | n/a |
| 71 | subagent_start: card index only for apex agents | **DONE** | 23 h | clean |
| 69 | graph_fresh: put back the owner-only message | ONE MORE PASS (7 behind) | 4 d | clean |

Collisions: 2 files.
- `.claude/hooks/subagent_start.py`: **#71 (DONE) x #72 is a real conflict.** Whichever merges second must redo it.
- `.claude/hooks/graph_fresh.py` is changed by #73, #72 and #69. There is no textual conflict, but there is a semantic risk:
  #73 "takes GHM's current copy" and #72 "brings every hook up", and either could silently drop #69's owner-only message.

## maestro-companions (base main)
| PR | Title | State | Age |
|---|---|---|---|
| 3 | Apply GithubMaster's spark-long preset | LIVE | 1 h |

## skill-maestro (base main)
| PR | Title | State | Age | vs main |
|---|---|---|---|---|
| 6 | Apply GithubMaster's spark-long preset | LIVE | 1 h | n/a |
| 4 | Read hindsight stamps as UTC, not local time | ONE MORE PASS (1 behind) | 8 d | clean |
| 1 | v20.2.0: stdlib meaning fallback | **STALE** | 15 d | **CONFLICT** (plugin.json, README.md, CHANGELOG.md) |

Collisions: README.md is changed by #6 and #1. merge-tree shows #6 x #1 conflicting on plugin.json, README.md and CHANGELOG.md.
That is #1's version-bump conflict with main.

## science-personas (base main)
| PR | Title | State | Age |
|---|---|---|---|
| 3 | Apply GithubMaster's spark-long preset | LIVE | 1 h |

## Leaks
`ghm fleet leaks /home/user/<repo>`: `leaks: none in template folders` for all 7 repos.
