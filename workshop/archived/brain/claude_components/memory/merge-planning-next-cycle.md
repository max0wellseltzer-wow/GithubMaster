---
name: merge-planning-next-cycle
description: "Merge plan plans/MERGE_PLAN_2026-10-12.md; waves 1-4 LANDED (wave 4 = root a5d00c5, 2026-10-13); next = wave 5"
metadata:
  node_type: memory
  type: project
  originSessionId: 16effb71-a1da-4695-a88c-b0a475ec789a
  modified: 2026-10-13T02:33:45.537Z
---

Max 2026-10-12: "both and more ... decide how best to really get to merging our code", then "start the merge planning session".
The plan is on main: plans/MERGE_PLAN_2026-10-12.md (commits 891d09e, 9fd696c). The facts are in receipts/2026-10-12_branch_facts.json.
- 55 unmerged branches: 41 superseded or never-land, 10 real (+2 partial). It lays out 7 waves, with check_all only in wave 7 (tv-core batch: tv-blend into PROJECTS).
- 10-12: Max said "do what you recommend" (M1 park, M2 hold D87, M3 keep prompts/, M5 strict; M4 still his). WAVE 1 LANDED (26dd6ed). Next = wave 2.
- Live tree is dirty (state packet, chains, ideas/ move) so `tv_core.land` refuses; land by `git fetch <clone> HEAD && git merge --ff-only FETCH_HEAD` when files don't overlap.
- Max's questions M1-M5 (were): intelligent-gates land vs PARK (rec PARK); hold D87 (rule-5 downgrade); keep prompts/ protected; let him delete 43 remote branches (auto mode blocks Claude); strictness on third-party Kraken CSVs.
- Number claims: eager-cray -> D78-D80, bold-lamport -> D81-D90; tv-screener errata feeds E68, intraday E69/E70.
- Never land claude/d71-lift-d70 or claude/d72-lift-process-rules in ANY repo (they re-enable scripted Kraken pulls and lift D22).
- SLOPplans/ (all plan copies) landed 5961732; GitHub settings for tv-blend are done (default master, deploy key, DEPLOY_KEY_TV_BLEND).

**Why:** Max wants the parked work actually integrated, not left on branches.
**How to apply:** next session, re-check branch heads (they move), read the plan, start at the first wave not done. If Max says "do what you recommend", the plan's recommendation column is the default. Related: [[claude-mailbox]], [[autotrade-system]].

**2026-10-13 (autotrade-f8):** WAVE 4 LANDED, root main a5d00c5. bold-lamport's D79-D88 kept their numbers; eager-cray's D88/D89 became D154/D155 (D89 and D90 are unused; D156 = "Alpaca only for now", written by max-a1; the next free number is D157). tv-blend is at c4bf23c (Windows fixes E5/E6). The live checkout is still not fast-forwarded until Max restores shared/packets.chain.jsonl. Next: wave 5 (blocks/ tests on Windows first), wave 6, wave 7 (tv-core wip/max-a1/projects-lens-forge + check_all).

**2026-10-13 later (autotrade-f8):** WAVE 5 LANDED, root main 7005b5b (blocks/ 70 passed + mutants 50/51 on Windows; tv-desk check 32 passed against tv-tests 0e3f9f6). max-a1 archived the 43 branches (D157, main 488f988: 43 archive/* tags verified across root + 10 repos, d71/d72/brahmagupta heads gone; kept eager-cray x2, pc-only-snapshot). Next: wave 6 (five wirings, test-first), then wave 7.

**2026-10-14 (autotrade-f8, retiring):** wave 6 parked, NOT on main: root wip/autotrade-f8/wave6-part1 (6f56d1f: W1 W2 W4 W5, targeted tests green), tv-screener wip/autotrade-f8/w3-blocked-null (e27a78c: W3 date-blocked matched_null, 0.34 -> 0.09 on 100 worlds; needs full check, tests.json, errata E77). Pen was held by "adopt design rules v3 (D158)". F3 real-data split rate still unmeasured. Mailbox #41 has the details.
