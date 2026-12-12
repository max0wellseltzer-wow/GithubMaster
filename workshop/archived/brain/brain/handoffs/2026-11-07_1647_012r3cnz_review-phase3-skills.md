# Handoff: wild reviewed and fixed, phase 3 closed, four limits answered, prompts and skills mined (session 012r3cnz)
Status: RESUMED by 012r3cnz on 2026-11-08
Continues: 2026-11-07_0805_c853c4f4_wild-power-observatory.md

Read this first, then root `CLAUDE.md` (eight limits). Everything is on branch `claude/serene-brown-msrm19` in two repos:
Autotrade ([PR #110](https://github.com/max0wellseltzer-wow/Autotrade/pull/110), draft) and autotrade-tv-tests
([PR #10](https://github.com/max0wellseltzer-wow/Autotrade-tv-tests/pull/10), draft). Both are pushed and both are watched.

## Max's asks this session
1. "ADress the following fully": four claims (hourly MDE about 16; 38 markets worth 3.4; no edge beyond luck at 8%;
   H-TREND-1 at 27% power and 292 weeks). Answered in `ideas/SESSION_IMPROVEMENTS_LEDGER_2026-11-07.md` part 3.
2. "/btw you have all the keys and the alpaca access": no. This cloud session has no Alpaca or exchange keys, and none
   is needed for the research. The paper key lives on the PC; a live key must never be in a session (limit 2).
3. A pasted handoff path (`2026-11-07_0838_012r3cnc_after-114.md`): read, its next step done (phase 3 checked, then built).
4. "edit our prompts slightly so the specifics are blank ... then save all the unsaved prompts": `saved_prompts/`.
5. "mine this session for useful buildable skills using any number of prompts and harnesses and other /skills".

## What landed (branch claude/serene-brown-msrm19; pushed, HEAD == origin)
| commit | what |
|---|---|
| 979fd041 | wild/: the 18 code findings of an 88-agent review of PR #110, each fix re-checked by a second agent; 187 tests |
| 434cede1, 4fc8cd79 | decisive runs v1 and v2 (`wild/runs/2026-11-07/address_four_limits*`), chain seq 4-7 (corrections only appended) |
| d5770860 | every overturned claim corrected beside the old figure (README, two skills, ledger part 3, plan §51, brain) |
| c89f9cd3 | plan: GT321-GT323, GT325-GT331, GT355, GT483 BUILT and VERIFIED, "lands when its PR merges" |
| tv-tests 20ee1cf..85bb764 | the ten tv-tests cards (PR #10), each red-first, plant killed, verifier CONFIRMED |
| 98ee39da | `saved_prompts/`: 31 prompts, 15 agent briefs, 3 workflow scripts verbatim; 21 templates with blanks |
| c7e20f43 | four mined skills in `skill-library/`: epoch-literal-dater, equity-trade-telescope, hook-demand-triage, section-ref-gloss |
| 63c2a8c6 | `skill-incubator/`: six mined skills with their open false verdicts listed, outside the librarian's reach |
| 621ccfd8 | main through #114 merged in; PLAN_MD_KERNEL rebuilt |

Receipts at 621ccfd8 and after: plans + wild + touched tools 389 passed; tv-tests full suite 825 passed, 3 failed (the
same 3 fail on master here: no `forge` module, no `experiments/` rehearsal script); `outside_guard diff` GATE OK; seal
OK; HISTORY OK; KERNEL_OK; INCONSISTENCIES 0; SAME_PAGE; hypotheses chain read_verified, 8 entries.

## The results that matter (all re-run on the fixed code)
- **No backtest edge anywhere tested.** The old "8% false survivors" was a leak in the gate (the holdout overlapped
  selection; the DSR counted correlation twice). Fixed: 0 of 440 null verdicts pass, 0 of 11 templates on Kraken 38,
  0 of 11 on 330 Binance weekly markets, 0 of 11 on 10 Binance hourly majors.
- **Power is no longer the excuse.** 9 years of hourly bars see a Sharpe of 0.82 (from about 16); 235 Binance markets
  are worth 30.8 independent bets once the market factor is removed (3.6 for direction).
- **H-TREND-1R FAILS as sealed:** 287 new markets, 380 weeks, book Sharpe 0.46, one-sided t p 0.107 (chain seq 6). Seq 4
  and 5 used a cutoff that was 2025-11-07, not 2026-11-07; found by hand after the review, corrected by a new entry.
- Worth keeping: a matched null that passes far above alpha is reporting a leak in the gate, not luck.
- Worth keeping: re-derive every epoch constant's date before trusting a score (the year-early cutoff passed 88 reviewers).
- Worth keeping: "open" in a card audit read from a shallow clone can mean "landed, unseen"; unshallow before counting.

## Exact next step
1. Read the PR #110 description and Autotrade-tv-tests#10; if Max has merged them, run
   `python plans/card_audit.py --path` on main and change the 12 cards' "BUILT and VERIFIED" lines to LANDED with the
   merge shas.
2. Graduate an incubating skill: pick `skill-incubator/history-depth-gate` (1 open finding), fix its OPEN_FINDINGS.md item
   with a red-first selftest case, have a fresh agent attack it, and move it to `skill-library/` only if nothing is found.
3. Phase 6 is next in the plan (450 open cards; critical path GT230 -> ... -> GT250; GT10 unlocks the most). Check
   first, build second, as this session did for phase 3.

## Only Max can do
- Merge PR #110 and Autotrade-tv-tests#10 (phase 3's twelve cards land with them).
- GT586: whether `wild/` stays under the outside guard's diff gate (nothing is blocked; a session may not loosen it).
- GT584: reseal `experiments/test_nightly.py` so the nightly can run the twins gauge and the scorer.
- GT583: a terms reading for Stooq, for breadth that is independent for direction, the one lever left that could change
  the money answer.
- `tests/plants/gt198_reserved.json` in tv-core stays stale on purpose: it mutates the dict that guards
  `place_real_order` (limit 2). Repair it, leave it, or rule that a test fixture is outside the limit.
- The other session's question (contact this session or not): this session is the one it was told not to touch; no
  message is needed, since the handoffs and PRs carry everything. A one-word "no" closes it.

## Current state
- Correction to the previous note (`2026-11-07_0805_c853c4f4_wild-power-observatory.md`): its "wild/tests: 67 passed"
  was 57 then (review finding 20), and its "8%" and "1.25" claims are overturned above.
- Clones in this container: `/home/user/autotrade-tv-{core,tests,blend,screener}` (unshallowed, every branch fetched)
  and symlinks `/home/user/{tv-core,tv-tests,tv-blend,tv-screener,tools}` for the sibling layout. tv-tests'
  `data/tries.chain.jsonl` (gitignored) got two real try entries when the integrate suite ran `to_door`.
- Binance Vision's monthly 1w files end with 2026-06 (the last bar opened 2026-06-29); the cache is in `wild/cache/`
  (gitignored).
