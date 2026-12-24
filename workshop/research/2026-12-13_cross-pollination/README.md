# Cross-pollination: GithubMaster's history against outside work (2026-12-13)

Asked by Max: read the history, cross it with outside research and code, and make the most useful and interesting
things out of the building blocks GHM already has, using GHM on GHM itself.

Sources:
- Git history: 1,737 commits from 2026-11-18 to 2026-12-13.
- PROOF.md, the research reports and the handoffs.
- Outside work, taken from training knowledge. This session had no web access, so none of it was checked live.
  The arXiv numbers below are from memory and must be checked before anyone cites them.

## 1. The history in five eras
| Dates | Era | What happened |
|---|---|---|
| 11-18..23 | bootstrap | fractal kit (PR 1), herdr.verbs, ready/usage, graphify arrives |
| 11-24..28 | the big build | 170 and 171 commits a day; about 520 headless sessions (harness-stacking); $ per RIGHT run becomes the score (cost-per-right); breath.ladder |
| 11-30..12-04 | proving | tournaments; six lace studies; the first clinic; 364 commits on 12-04. Direction turns from building pieces to proving and pruning them |
| 12-05..10 | pruning | lace 6-9, the 166 picks, quieter days |
| 12-11..13 | self-measuring | redteam rounds; soup and its scoreboard; retire-noise forge (any-row COSTS was noise 37.5% of the time, odds() 5.8%); soup-champion becomes the default; ports of PRs 224 to 311 |

Pain points that keep coming back (counts are commit subjects that match):
- stale copies: 185
- Windows: 127
- start-load growth: 49

## 2. Outside ideas mapped onto blocks that already exist
| Outside idea (unverified) | Its mechanism | GHM block it lands on | State |
|---|---|---|---|
| GEPA, arXiv 2507.19457 | keep every candidate that is best on at least one instance (a per-instance Pareto front) | `yieldGHM`, `nextGHM.arms_of` | **built: `yieldGHM.py route`** |
| "AI Agents That Matter", arXiv 2407.01502 | report the accuracy-vs-cost Pareto front, not one score | the same verb, on one-question sheets | **built** |
| Fishtest SPRT | trinomial or pentanomial GSPRT where draws carry no information; *simplification* tests (elo0 < 0) to remove code | `benchGHM.sprt` (Wald, binomial: a tie counts as a loss, and one WRONG ends the test) and `retireGHM` | next bet: retire as a non-regression SPRT |
| tau-bench pass^k, arXiv 2406.12045 | the chance that all k tries succeed | `armsGHM` (a winner only if EVERY run is RIGHT) is pass^n already | `route` uses the shrunk rate |
| Shapley values, fractional factorial screens | attribution where leave-one-out misses redundant pairs | `creditGHM` (ridge fit, groups pieces that always go together), `retire` | next bet: a Plackett-Burman sheet of arms |
| Manus KV-cache lessons | a stable prompt prefix: no timestamps, deterministic order | `start_bytes`, SessionStart hooks | next bet: diff two SessionStart outputs of one preset |
| ACE (evolving playbooks) | helpful and harmful counters on each bullet | `memory/` notes (append-only), `evolveGHM` bets | next bet: counters from bench rows |
| Aider repo map | personalized PageRank over tree-sitter def-ref edges, fitted to a token budget by binary search | fractal and graphify start maps | next bet: seed the map from the prompt's identifiers |
| Darwin Godel Machine | an archive of every variant; parents sampled with a novelty penalty; it reports objective hacking | `soupGHM` islands, `evolveGHM` | already has islands; the hacking warning matches PROOF's exam-copy leak (`git show HEAD~1:`) |

## 3. Built: `python -B workshop/bench/yieldGHM.py route [WORDS]`
For each sheet and each (model, arm) cell, `route`:
1. shrinks each question's RIGHT rate to (right+1)/(runs+2);
2. finds every question's Pareto front of rate against cost;
3. searches the fronts exactly for the route with the lowest price (sum of mean cost divided by the product of the rates);
4. names the cells that are dominated everywhere.

Its limits are in the docstring:
- it picks and scores on the same rows, so its figure is an upper bound;
- a cell needs 2 or more runs per question.

The selftest has 5 new checks; they failed before the code and pass now.

### What it found on the bench's 10,562 rows (run 2026-12-13)
1. **Routing by question would buy almost nothing.** Only recall-exam has more than one question with 2 or more
   cells, and routing there gains 1.03x ($0.064 to $0.062 per RIGHT run). Every other sheet with races has one
   question per whole session. One preset per kind of task is enough. Do not build a per-question router.
2. **Most cells are dominated.**
   - headroom-exam (haiku): only s22-all and x-apex are on the front, out of 22 cells.
   - wide-exam (sonnet): lead-helpers and sure-quality are on the front; bare, race-cards and race-map are not.
   - wide-resume-exam: 3 of 10 cells are on the front.
3. **Tension with the default.**
   - `soupGHM.py proven` says PROVEN for soup-champion: 8 runs beside 20 bare, cost x0.522.
   - On headroom-exam (haiku), soup-champion's newest pieces_sha has 2 runs and 1 of them is RIGHT, which shrinks to 0.50.
   - x-apex has 2 of 2 RIGHT at $0.089, and s22-all has 5 of 5 at $0.169.
   - Too thin for a verdict. The next run to buy is soup-champion on headroom-exam (haiku), until there are 5 runs.
4. **Two tools pick differently on wide-exam.**
   - `yieldGHM` (no verb) picks bare@sonnet, because of its floor rule plus price draws.
   - `route` puts bare off the front.
   - The difference is the quality floor: yield needs a pick's RIGHT share to be within 10% of the baseline's, while
     route ranks by the shrunk rate. This is not a bug, but each tool should name the other's answer when they differ.

## 4. GHM run on GHM itself (2026-12-13)
| Tool | Result |
|---|---|
| `ghm doctor .` | ALIVE, 0 faults |
| `ghm clinic .` | 8 of 9 clinicians clear; the optometrist found 14 things the agent cannot see (see below) |
| `retireGHM.py` | 0 retirements; reads.once has 1 COSTS row, called noise by odds() |
| `soupGHM.py proven` | PROVEN soup-champion (but see 3.3) |

The optometrist's 14 findings:
- usage.txt is 10,562 lines, so a plain Read sees 1 in 5;
- STACKS.md has a 17,557-character line;
- `compactions.json` is minified into one 58 KB line.

## 5. Next bets, cheapest first
1. Buy 3 more runs of soup-champion on headroom-exam (haiku). This settles 3.3.
2. Retire as a Fishtest *simplification* test. It accepts "without the piece is no worse than -delta", which needs
   fewer runs than proving a saving. It would reuse `benchGHM.sprt` with a three-way win, tie or loss count.
3. A SessionStart determinism check: start the same preset twice, diff the injected bytes, and treat every
   difference as a cache miss.
4. Let `yieldGHM` (no verb) print route's front beside its pick, so that the two answers in 3.4 sit side by side.

## 6. Everything else measured on the rows (2026-12-13)
Scope:
- 9,923 graded rows, collapsed by `armsGHM.whole_sessions` into 2,144 whole sessions.
- Each claim below gives its n.
- "Corrected" means a first reading that a second check overturned.

1. **The repo copy is a hidden variable.** One arm on one sheet costs different amounts on different copies of the repo:
   - wide-exam, bare on sonnet: 7 copies, means from $0.33 (n=1) to $0.65 (n=3). GithubMaster itself $0.57 (n=8), wide-read-task $0.48 (n=5).
   - recall-exam, bare on haiku: x-e0 $0.0050 (n=100), GithubMaster $0.0059 (n=30).

   Taking the first half against the second half in time gives +33% (permutation p<0.0001) on recall-exam and +20%
   (p=0.002) on wide-exam. That shift is mostly which copy ran when, not drift over time.

   17 of the 115 judged arm cells hold rows from 2 or more copies, for example headroom-exam (haiku) for bare, x-apex,
   s22-all and lean-long. nextGHM, yield and route pool them as one cell.

   The fix is Fishtest's pairing: compare arms on the same copy, or key a cell by (sheet, model, arm, copy).
2. **Corrected: WRONG runs are not cheaper than RIGHT ones.**
   - The first reading was a median WRONG/RIGHT cost ratio of 0.33 over 173 cells.
   - All 101 `api_error` sessions are from 2026-11-25. 100 of them are graded WRONG and 97 cost $0.
   - Without them the ratio is 0.96, and WRONG is dearer in 34 of 85 cells: no relation.
   - Only 1 api_error session is in a sheet as it stands now. Tools that read old sheet versions (retire, credit
     with history) still see a crashed API call as a WRONG answer.
3. **SPRT ties.** There are 103 exact cost ties between sessions, and every $0 one is an api_error. On current
   sheets, `benchGHM.sprt` counting a tie as a loss changes nothing today. It is only a latent bias.
4. **Cost noise sets how many runs are needed.**
   - Across the 99 cells with 5 or more RIGHT runs, the median coefficient of variation of cost is 0.18 (p90 0.42).
   - At 80% power, two-sided 5%, telling apart a 30% cost change needs about 6 runs an arm, 20% about 14, and 10% about 53.
   - Most cells have 2 to 5 runs, so any piece claim under about 25% is below what the bench can see today.
5. **Hooks are not where the time goes.** Hook time is at most 1.1% of wall time per arm (x-defs-where, n=10). The next highest are cx-memory 0.5% and s22-all 0.4%.
6. **The cache works.** The median session reads 92% of its input tokens from cache (p10 84%).
7. **Stop reasons.** 2,036 sessions completed, 101 ended in api_error (all on 11-25), and 7 were stopped by a stop hook.

## 7. Built from these findings (second pass)
| Stratagem | Change | Proof |
|---|---|---|
| Fishtest pairing | `nextGHM.arms_of` counts `copies`; `route` marks `[N copies]` | nextGHM selftest "an arm run on two repo copies says so" |
| Clean the instrument | `nextGHM.graded` drops `stop: api_error` | nextGHM selftest "a crashed API call is no verdict" |
| Power before verdicts | `powerGHM.py --cost`: runs an arm per cost change, from usage.txt's own CV | powerGHM selftest (CV 0.18: 13 runs for 20%, 51 for 10%) |
| Simplification tests | `retireGHM.py simplify PRESET PIECE [--margin]`; `benchGHM.sprt(margin, draws)` | retire selftest (no-effect piece gives SIMPLIFY, a 33% saving gives KEEP, other copies and old versions are not paired); a margin-0 mutant fails it |
| Pareto, not podium | `yieldGHM.py route` | yield selftest (5 checks) |

The lesson worth keeping: the only SIMPLIFY verdict found on real rows (lean-deep without reads.fence) came from
pooling older preset versions. Held to the newest version, it is MORE RUNS. Measuring correctly removed it.
