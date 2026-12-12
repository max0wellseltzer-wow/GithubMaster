# Autotrade reactors, ranked by originality and usability

Nothing was run, so these are designs from reading the code and none has actual output yet. The weight column is my estimate from the code, not a measurement: LIGHT is safe beside a heavy job, MED should wait or be capped, and HEAVY needs the slot. Paths are under `C:\Autotrade\`.

Format: rank. name | path | what it does | feed -&gt; birth | weight

1. Protocol space | `fleet\fleet\protocols.py`, `simulate.py` | Scores all 34,560 points of a table product, named or not, with Pareto and sensitivity | Swap in skill dimensions (operator, phase, form, trigger) -&gt; unnamed points that beat named skills, as birth candidates. Its scores are graded S3 (model only) | LIGHT
2. Hindsight | `skill-library\skill-maestro\hindsight.py` | Pairs real prompts with skills then used; reports REACHED/BLIND/GONE, over-recommended skills and phase-driven skills | Feed current transcripts -&gt; skills that phase chooses but words can't see, plus description words, printed and never applied. Its data is self-report, so it can't be the proof | LIGHT once built
3. Finder-fox | `tv-tests\harness\finder_fox.py` | Runs cheats and real twins over seeded trials, counts crown rates, keeps a two-way gap ledger | Feed decoy skills and planted-right skills to maestro and librarian -&gt; a true list of finder blind spots, each gap a skill brief. Needs an adapter | LIGHT
4. Stated vs revealed | `experiments\sketches\2026-10-10_stated_vs_revealed.py` | Fits the threshold an actor really acts at and flags DRIFTED or FAITHFUL | Feed each skill's fit score and whether it was reached for -&gt; skills whose real use has drifted from their stated trigger, so split or rewrite them. Unverified sketch | LIGHT
5. Blind foundry and drills | `tv-forge\forge\blind.py`, `drills.py` | Sealed tokens, commit-then-reveal, a leakage gauge, no re-rolls | Hide skill names behind tokens and have a no-tools Claude choose from bodies -&gt; names that carry the skill vs bodies that do. Mechanism needs porting because the code is bar-bound | LIGHT CPU, costs tokens
6. Ablation | `skill-library\skill-maestro\maestro.py` (`ablate`; result in `references\LEARNING_LIMITS_2026-10-22.md`) | Removes ranking parts and labels each EARN, FREE or COST | Point it at sections of skills or memory layers -&gt; a kill list and thinner mutants. Needs a ground-truth eval | MED
7. Yield by method | `skill-library\lineage-ledger\lineage.py` + `tv-forge\forge\lifecycle.py` | 757 birth rows with chooser and operator; `shift()` compares before and after a date; `yield_table` counts survivors per method | Add skill stages (born, used, rated, retired) -&gt; which operator or chooser yields survivors, then breed from those. Correlational only | LIGHT
8. Hypercube | `tv-shapes\shapes\hyper.py` | Shows which axis holds the variation; separates plateau from spike | Cube of skill x phase x project x model -&gt; "it's the phase, not the skill" findings and lucky spikes. Some operations refuse sparse cubes | LIGHT
9. Coupling | `blocks\coupling.py` | Measures how long a computation remembers where its history started; flags NEVER COUPLES | Re-run maestro's ranking from ledgers cut at different start dates -&gt; whether its learning converges or just depends on its start. A surprise machine | MED (each run is an eval)
10. Null tournament | `experiments\
ull_tournament.py` | Runs luck tests on worlds with known truth, measuring real false-positive rate and power | Synthetic session worlds with clustered skill use -&gt; which null is valid before any skill-birth claim is tested. Builds on your rotation-null idea | LIGHT at low world counts
11. Crucible | `tv-core\tv_core\crucible.py` | Six gated phases: quote-checked extraction, run checks, generated items that each need a distinguishing test | Feed a skill's core claim -&gt; variant items with built-in kill tests. Head only read | LIGHT
12. Synergy | `tv-tests\harness\synergy.py` | Tests interaction beyond the parts with a null that preserves components | Skill A and B use x outcome -&gt; composites that really add, and refuted pairings. Owner ratings are thin | LIGHT-MED
13. Evolve loop | `tv-tests\harness\evolve.py` | Islands, crossover, a blind control arm, and "timing" fitness that stops drift riders winning | Genomes of trigger + operator + steps, base rate subtracted so popular skills earn nothing -&gt; breed vs blind excess. Reuse the design; the code needs bars | HEAVY as is, LIGHT as a port
14. Voices | `tv-screener\screener\voices.py`, `tv-tests\harness\sketches.py` | N_eff: how many signals are really independent | Skill x session firing matrix -&gt; how many voices the ~1,220 skills really are, merge lists and empty regions | LIGHT
15. Rot alarm | `tools\rot_watch.py`, `nodules\sequential_tests.py`, `cusum_changepoint.py` | E-process plus CUSUM, valid when read every night | Daily hit series per skill or note -&gt; ROT ALARM retirements that survive nightly peeking. Use the nodules directly | LIGHT
16. Null atlas | `tv-forge\forge\atlas.py` | Closes a search region when any edge the test could have missed is below cost | Use token cost as the cost and the eval's minimum detectable effect -&gt; a "don't breed here" map of skill families. Hard port | MED
17. Autopsy | `tv-tests\harness\autopsy.py` | Deflated Sharpe against true tries, CSCV overfit probability, cost fragility | Per-wave matrix of skill scores -&gt; how much the best of a birth wave is luck, and which waves to discard | LIGHT
18. Apprentice | `experiments\apprentice.py` | Learns chores from examples, with a shuffled-label twin exam and audited demotion | Feed prompt -&gt; skill labels or errata -&gt; chores needing no Claude, plus EXAM_BROKEN on luck-only tasks | LIGHT
19. Decision lab | `tv-lab\lab\conditions.py`, `score.py` | Hash-locked prompt cards, paired arms, scored against baselines | Same event with a skill's text in or out of the prompt -&gt; causal skill effect on calibration. Shipped `lab.toml` holds no cards, and it only covers forecasts | LIGHT CPU, API cost
20. Plant and rent | `tools\plant.py`, `tv-core\tv_core\rent.py` | Plants any text change and runs any command; bills guards RECEIPTED or DORMANT | Mutate SKILL.md rules, run a rehearsal as the test -&gt; rules no test can feel, as kill list. Edits files in place, so use a copy | MED
21. Token backtest | `tools\token_backtest.py` | Replays transcripts under what-ifs with a train/test split | Add a `scen()` per skill or habit -&gt; priced tips that survive the test window. Prices tokens, not quality | MED (scan), LIGHT (run)
22. Sutra prover | `tv-ledger\SUTRA.md`, `tv-ledger\rules\` | Z3 proves rule clauses never overlap and leave no gaps | Encode skill triggers numerically -&gt; proven collisions (merge) and gaps (missing skill). Numeric-only language | LIGHT
23. Wacky bench | `tv-blend\tv_blend\wacky\` (e.g. `lmsr_market.py`, `elo_duels.py`, `replicator.py`) | Stdlib oddities, each with a planted selftest and a `PROMOTED IF:` line | Run skill populations through market, duel and replicator dynamics -&gt; odd rankings, with `PROMOTED IF:` as a birth template. Only the package head read | LIGHT
24. Fascination overlay | `tv-core\tv_core\fascination.py`, `shared\fascination.chain.jsonl` | 139 rows; QUESTION, CANDIDATE and GRADE, keeping selection apart from evidence | Generated source x source crossings over skills and modules -&gt; sourced candidates with recorded DROPs. Use a separate chain | LIGHT
25. 18 personalities | `plans\beyond_the_plan_2026-10-13\plan_versions\vFINAL_current_plan_file.md` | Personas producing ideas in bulk (one wave: 6 personas, 1,080 ideas) | Aim at the skill library and filter with `nodules\minhash_fingerprint.py` -&gt; volume plus a duplicate kill. Token-hungry, and lineage notes say Claude-chosen waves bred duplicates | LIGHT CPU, high tokens

## Corrections and limits
- **Personalities:** the 18 are not in tv-blend; a grep there finds none. They live in the plan files above, and `plans\dreamy-rubin\INDEX.json` also mentions them under part D.
- **Curator missing:** the fascination rows cite `tools/curate.py`, but it isn't in `tools\`, `experiments\` or `tv-core\tools\`, so that generator may be gone.
- **Lineage doc is stale:** `lineage-ledger\SKILL.md` says the ledger starts empty, but it has 757 rows.
- **Biggest shared limit:** maestro's rule says only owner ratings count, and Claude's own choices are not evidence. Reactors 4, 7, 8, 12 and 14 lean on use data, so they can propose but not prove until ratings grow.
- **Not reactors on their own:**
  - `tools\bus.py` could trigger reactors through its `REACTIONS` map.
  - `tools\receipt.py` gives any reactor's output a citable record.
  - `tools\
ightly.py` could host light steps, but its refresh step is memory-hungry.
  - `tools\doctor.py` only runs health checks.

## What I didn't get to
- **Listed only, or barely read:**
  - tv-exec and tv-lens are listed only; `lens\blind` and `compose` look worth a look.
  - tv-forward got one head and tv-harvest one doc.
  - For tv-desk I read `fan.py`'s head; it looked weak as a reactor.
  - For quality-kit I read the README only; its `document` scorecard could kill SKILL.md files.
- **Rotation null:** I did not open `tv-tests\harness\strategy.py`, and saw `gauntlet` only through `experiments_youtube\run_gauntlet.py`. The Glob cut off past 100 files, so `strategy.py` never appeared; its existence is inferred from imports.
- **Guard chain:** I read only the `guard\hooks.py` head. It logs allow and block decisions. A dated note in `tv_core\organism.py` says the recorder wasn't installed, and I didn't check whether that's still true.
- **Other gaps:**
  - The `tests.json` manifests were skipped.
  - Most blocks, nodules and experiments beyond those named were not opened.
  - `mods\` holds two guardrail files with skill and prompt labels, and `screens\` has saved filters and pre-registrations; neither is a reactor as it stands.
  - `shared\playbooks` got one playbook's first steps, and maestro's `debt` got a grep only.
