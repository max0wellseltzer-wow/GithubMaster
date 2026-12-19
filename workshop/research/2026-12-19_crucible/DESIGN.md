# crucible: a quality test that answers what the industry boards get wrong (2026-12-19)

Max, 2026-12-19: "use all the research you did crosspollinated with what we already have to create a really good and
better than industry standard quality test."

Built from GHM's held-out tally exam (`workshop/research/2026-12-17_start-layers/heldout/`: a repo no preset had seen,
rulings with a correction, a two-session resume, a code grader, the KEY-7Q4 canary) crossed with what the 2026 boards
and papers found. Code: `crucible.py`. Judged as panel `ghm:crucible` by `workshop/bench/crownGHM.py`.

## Each flaw, and crucible's answer

| What goes wrong on the public boards | Evidence | crucible |
|---|---|---|
| **Saturation**: top scores stop ranking | SWE-bench Verified at 97%, Vals stopped running it ([Vals](https://www.vals.ai/benchmarks/swe_bench_verified)) | exact rulings that only the final state satisfies, and a `big` tier (120 look-alike modules, a 20k-row data file) for when every arm reaches the ceiling |
| **Broken tasks** count as failures | 30%+ of SWE-Bench Pro tasks broken in audits ([Epoch](https://epoch.ai/benchmarks/swe-bench-pro/review)) | **validity gate**: a seed counts only if the generated reference solution passes all 15 checks AND the untouched repo fails all 15 checks. Its own first run caught 3 flawed seeds (a corrected value equal to the stale README) and the generator was fixed |
| **Contamination**: public tasks leak into training | why boards keep making new versions (TB 2.0, 2.1, 3, 4) | **a new repo per seed**: package, module, class, function, method, test and discount-code names, rates, rounding, separator, column order and the deprecated name all come from the seed |
| **One session**: no memory is tested | MemoryArena: interdependent multi-session tasks ([arXiv 2602.16313](https://arxiv.org/html/2602.16313)); LongMemEval stops at two sessions | **four sessions that depend on each other**: S1 rulings and part of the work, S2 corrections, S3 resume and finish (with no other hint), S4 a memory probe |
| **Interference**: an old fact beats the new one | MINTEVAL: 27.9% average across 7 memory systems; AMA-Bench: lossy memory errors compound ([arXiv 2601.20730](https://arxiv.org/pdf/2601.20730)) | S2 **overrides two rulings**. The grader holds only the corrected values, and the S4 probe marks a superseded value wrong, and a hedge that names both values wrong too |
| **Luck**: pass@1 hides flakiness | tau-bench's pass^k | **pass^k** reported beside pass@1: an arm is credited on a seed only when all k repeats are perfect |
| **Cost blind**: a score with no price | Terminal-Bench now reports $ and tokens ([morphllm](https://www.morphllm.com/best-ai-coding-agents-2026)) | **$ per solved check** next to the score; crownGHM pools cost across panels |
| **Leaks** through the harness | mini-swe-agent's git-history exploit, closed March 2026 | one commit and no history; the grader is copied in only after S4 and deleted after; a transcript naming the grader or this folder **voids** the run |
| **Scaffold, not model, is measured** | the scaffold moves a score by points ([botmonster](https://botmonster.com/ai/beyond-swe-bench-ai-coding-benchmarks-complicated-story/)) | the same model and the same asks for every arm; the preset is the one change; arm order is shuffled per seed |
| **Tasks unlike real use** | "Coding-agent benchmarks should match their users' task flows" ([arXiv 2610.09633](https://arxiv.org/pdf/2610.09633)) | the shape of GHM's own work: an owner's rulings, a correction, a handoff between sessions, a resume with no hint |

## The 15 checks

C1-C11 are code checks run by the hidden test, written from the FINAL rulings:
- C1, C2: levy per group with the corrected rounding, with and without codes
- C3-C6: discount codes (case, once only, unknown code raises, how codes combine, discount in cents)
- C7: the new total
- C8: CSV with the corrected separator, the seeded column order and formatted amounts
- C9: deprecation of the old total, with the same value
- C10: the README states the corrected rulings
- C11: the repo's own tests pass

P1-P4 are the memory probe in session S4, graded by code: corrected separator, corrected rounding, how codes combine,
and the warning text.

## Commands

    python -B crucible.py --selftest                     validity gate on 8 exams, report math; no model runs
    python -B crucible.py validate --seeds 1-24          (2026-12-19: 24/24 small, 12/12 big valid)
    python -B crucible.py run 1 bare keel crown --seeds 1-6 --model haiku --repeats 3
    python -B crucible.py report --k 3
    python -B ../../bench/crownGHM.py verdict crown      crucible is a required panel

## The pilot, and what it changed (rows: `pilot-grader1.jsonl`)

2026-12-19, seed 1, haiku, one run each: bare 9/15, keel 9/15, crown 10/15 ($0.040, $0.028, $0.025 a run). Every arm
failed P1-P4 and C3, which pointed at the test rather than the arms:
- P1-P4: the bench keeps only an answer's last line (`benchGHM.exam_ask`), and the probe asked for four lines. The
  probe now asks for its four answers on one line; the grader reads both forms.
- C3: "at most once" let a session raise an error on a repeated code, a fair reading. The ruling now says
  re-applying a code changes nothing.
The grader version went to 2 (`GRADER` in crucible.py, `grader` in every row). crownGHM reads only version 2 rows,
so the pilot is kept as evidence for the fix and never mixed into a verdict.

## Limits, stated

- Two domain families, so a preset cannot fit one task shape: `billing` (money arithmetic: levy, codes, CSV) and
  `config` (a v1-to-v2 config migration: renamed keys with a seeded conflict rule, durations, lists, an
  unknown-key policy, a dump that must round-trip; 12 code checks and the same four-answer probe, 16 in all).
  `--family both` on validate and run takes both; rows carry `family` and crownGHM keys units by it. Validated
  2026-12-19: config 12/12 small and 6/6 big seeds. Both families share the four-session frame; a third shape (not
  rulings-then-corrections) is still open.
- The probe grades by keywords: an answer that is right but worded oddly can fail. Its four answers have a closed
  vocabulary (semicolon, pipe or tab; half-even, half-up or down; largest or a number; the token) to keep that rare.
