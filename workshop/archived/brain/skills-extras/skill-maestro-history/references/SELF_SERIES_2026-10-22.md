# The self-application series, 2026-10-22 (v15 item 41)

The Maestro scored on four of its own improvement items, with concepts, plus one `play` on concert.py. Each run id is in the ledger (closed as a receipt, so it leaves no audit debt). Verdict per run is mine, written after reading the picks.

| run | item | picks | honest verdict |
|---|---|---|---|
| 708592ac13 | charter honesty (receipts) | receipt-report, watershed, numbers-pass | receipt-report and numbers-pass fit; watershed is a meaning-ballot misfit (segmenting a series is not auditing a ledger) |
| e658a9d674 | hindsight (learn from real use, blind) | mate-choice-ranker, mark-recapture | both misfits; NEEDED said 'learn: fit from a record of outcomes' has no skill (best 0.14). The library has demand-scan, which the finder found and the sheet missed |
| b5ff2a4679 | the inverse function | minimal-genome, mate-choice-ranker | minimal-genome is a cousin (set cover over needs), not the inverse; the inverse had to be written (inverse.py) |
| 708c681b41 | rehearse every pick on the real file | self-attacking-referee, symmetry-break | neither; command-tour and caste-split (the sources actually borrowed) were not in the top 2 |
| 63d4c9a578 | play on concert.py: audit a module for dead globals and undocumented commands | map-vs-territory (ECHO), max-lexicon, brittle-test-audit (ERROR), edit-distance | nothing SPOKE; suggest() found no tag for 'audit' so the sheet ran on words alone |

What this series shows: on the Maestro's own design items the sheet's top picks were right in 1 of 5 runs (the receipts item). The finder's FINDER ALSO SAYS line named skill-maestro itself on 3 of 4 (correct, and refused by the no-self-pick rule). These five are in the regret pool for the next hindsight build.

```
### make the Maestro's charter honest: every DONE item must have a receipt command that prints it
MAESTRO 708592ac13: 3 picks from 39 [ORGANIZED, not VERIFIED]  | debt 17 run(s): `maestro.py debt`
  1. receipt-report               [words] S3 Files are ground truth, never memory - how to write the fina
       run: python ~/.claude/skills/receipt-report/receipt_ledger.py report.json   # renders the report, then PROBLEMS
  2. watershed                    [meaning] S3 Segment a series into basins separated by its valleys - each
       run: invoke /watershed (the Skill tool; it has no script of its own)
  3. numbers-pass                 S3 verify role
       run: python C:\Users\the user\.claude\skills\numbers-pass/scripts/numbers_check.py {subject} <evidence.txt>
FINDER ALSO SAYS (judge these too): skill-maestro, vacuous-success-audit
SPARK (one to invent with): combine-parents=blind-men-elephant, analogize=kingdom-sweep, generate-variants=anthropic-skills:pdf, explore-curiosity=api-probe, name-coin=anthropic-skills:chrome-browser, evolve-iterate=anneal, reframe-viewpoint=alien-anthropologist

### learn what sessions actually used after each prompt, blind to the Maestro's own ratings
MAESTRO e658a9d674: 2 picks from 39 [ORGANIZED, not VERIFIED]  | debt 19 run(s): `maestro.py debt`
  1. mate-choice-ranker           [meaning] S3 Rank plays by the costliest null each one beats instead of b
       run: python mate_choice.py plays.json [--json]
  2. mark-recapture               S3 verify role
       run: python mark_recapture.py --counts 30 40 12
FINDER ALSO SAYS (judge these too): skill-maestro, mutation-audit, max-lexicon
NEEDED: 'learn: fit from a record of outcomes' (best double-exposure 0.14)
SPARK (one to invent with): combine-parents=blind-men-elephant, analogize=kingdom-sweep, generate-variants=anthropic-skills:pdf, explore-curiosity=api-probe, name-coin=anthropic-skills:chrome-browser, evolve-iterate=anneal, reframe-viewpoint=alien-anthropologist
ODDS: 4 similar past run(s), none tried on its subject: untested; try the picks this time (`rehearse`) or skip the Maestro

### the opposite of picking skills for a task: for one skill, which tasks it served and should have served
MAESTRO b5ff2a4679: 2 picks from 39 [ORGANIZED, not VERIFIED]  | debt 21 run(s): `maestro.py debt`
  1. minimal-genome               [words] S3 Compute the smallest set of skills that still serves every n
       run: python minimal_genome.py --k 3                    # self-pitch needs over ~/.claude/skills (no args = selftest
  2. mate-choice-ranker           [meaning] S3 Rank plays by the costliest null each one beats instead of b
       run: python mate_choice.py plays.json [--json]
FINDER ALSO SAYS (judge these too): skill-maestro, anthropic-skills:deep-research
NEEDED: 'verify: compare with what was really used' (best freeze-frame 0.12)
SPARK (one to invent with): combine-parents=blind-men-elephant, analogize=kingdom-sweep, generate-variants=anthropic-skills:pdf, explore-curiosity=api-probe, name-coin=anthropic-skills:chrome-browser, evolve-iterate=anneal, reframe-viewpoint=alien-anthropologist
ODDS: a pick worked on 1 of 1 judged similar run(s) (100%, 95% [0.21, 1.00]); 4 untried; too few judged runs to say

### run every pick on the real file at once and judge what each printed
MAESTRO 708c681b41: 2 picks from 39 [ORGANIZED, not VERIFIED]  | debt 23 run(s): `maestro.py debt`
  1. self-attacking-referee       [words] S2 Make any judge - a significance test, a metric threshold, a 
       run: python scripts/null_audit_sweep.py run builtin:per_stock_scatter --worlds 100      # 0.32 / 0.06 -> FAILS_ON_C
  2. symmetry-break               [meaning] S3 Pick exactly one option from a perfect tie - deterministical
       run: invoke /symmetry-break (the Skill tool; it has no script of its own)
FINDER ALSO SAYS (judge these too): safe-bulk-edit, lock-preflight
NEEDED: 'verify: judge output not exit code' (best crace 0.23)
SPARK (one to invent with): combine-parents=blind-men-elephant, analogize=kingdom-sweep, generate-variants=anthropic-skills:pdf, explore-curiosity=api-probe, name-coin=anthropic-skills:chrome-browser, evolve-iterate=anneal, reframe-viewpoint=alien-anthropologist
ODDS: 3 similar past run(s), none tried on its subject: untested; try the picks this time (`rehearse`) or skip the Maestro

### play
PLAY 1/4 concepts: world: (none suggested; the task shares no word with the vocabulary)
PLAY 2/4 score run 63d4c9a578: 4 picks from 40: map-vs-territory, max-lexicon, brittle-test-audit, edit-distance
PLAY 3/4 chain: SCORE for run 63d4c9a578: 4 step(s), subject concert.py read as CODE
PLAY 4/4 rehearsal on concert.py: 2 probe(s) ran, 2 pick(s) have no probe
PLAY 63d4c9a578: "audit a python module for dead globals and undocumented commands" -> 4 picks [ORGANIZED, not VERIFIED]
  concepts: world: (none suggested; the task shares no word with the vocabulary)
  1. map-vs-territory             ECHO   exit 0 26 line(s) 1.3s  [map-vs-territory] (code) 0 documented numbers checked: 0 dr
  2. max-lexicon                  no probe
  3. brittle-test-audit           ERROR  exit 1 18 line(s) 1.9s  Traceback (most recent call last):
  4. edit-distance                no probe
  spoke on the subject: none; read those SKILL.md files, then `maestro.py fit 63d4c9a578 <skill> works|misfit "why"` for each pick that ran
  NEXT: `maestro.py chain 63d4c9a578 --subject FILE` for the ordered pipeline; `ponder 63d4c9a578`; `rate 63d4c9a578 <skill> useful|unused|wrong` when the work is done
```
