# AI-in-trading failure modes — research → constitutional mapping (2026-10-05)

Sources fetched live today (misses logged per house rule): López de Prado lecture corpus
(quantresearch.org — 8 modes, quoted); FINRA algorithmic-trading guidance (5 governance
modes); FSB "Financial Stability Implications of AI", Nov 2024 (7 vulnerabilities, quoted).
Misses: BIS bulletin 92 was a bonds paper (wrong number — not re-guessed); two arXiv
fetches returned abstracts only. IN-HOUSE PRIMARY EVIDENCE: errata E1–E40 and today's
measurements — this system has already *observed* most LLM-cognitive modes directly.

Status legend: FIXED (mechanism live, evidence cited) · DESIGNED (in a build prompt,
phased) · PROPOSED (new constitutional text, needs Max).

## A. Statistical self-deception (López de Prado)
| Failure | Constitution here | Status |
|---|---|---|
| Backtest overfitting ("a back-test can always be fit") | Tries Log counts EVERY variant; pass needs p<0.05/#CONFIRM-ever; DSR from tries count; PBO+MinTRL (A6) | DESIGNED (tv-tests, prompt v1.2) |
| Selection bias under multiple testing ("most discoveries false") | same + card content-hash refusal (D32); EXPLORE/CONFIRM split | DESIGNED |
| Sharpe misuse under skew/kurtosis | expectancy/PF/drawdown/bootstrap instead of Sharpe-worship; DSR | DESIGNED · **P1: add Probabilistic Sharpe Ratio line to tv-tests batch v2** |
| Specification/collider errors (factor investing) | out of current scope; **P3: any future factor work enters only as tv-tests cards** (no ad-hoc regressions ever) | PROPOSED note |
| Non-stationarity / regime shift | regime gates (ADX thresholds pre-registered, ≥20% trades per regime); monthly re-test of CONFIRMed results with explicit retraction (D32) | DESIGNED |

## B. Data honesty
| Failure | Constitution | Status |
|---|---|---|
| Lookahead / leakage | closed-bars-only by exchange clock (D4); strict as-of evidence store (D12); forward-only scoring after training cutoff (D15) | FIXED (screener, measured) / DESIGNED (lab) |
| Survivorship bias | point-in-time universes frozen per run; delisting close-at-last-price (A6) | FIXED (freezing live) / DESIGNED (tests) |
| Silent data corruption / drift | check_bars, engine-data mismatch=BAD_DATA, cache-per-run, audits, verify_outputs (10/10 today), cross-venue probes (exp D) | FIXED, measured |
| Vendor revision/drift of sources | UNVERIFIED re-verification rule; indicator drift monitor (SPEC); doc snapshots saved | FIXED-process |

## C. LLM-cognitive (in-house primary evidence)
| Failure | Observed here | Constitution | Status |
|---|---|---|---|
| Hallucinated facts/numbers | kraken cap cited from memory (caught); E39 instruments | no-number-from-memory rule; verify-live; claim tracker w/ calibration (guard #14) | FIXED-process / DESIGNED |
| Premature/false claims | E30, E40 (registered-before-green) | checklog-only passes; hook; tests.json self-check (caught me 3×) | FIXED, demonstrated |
| Misreading instructions | E38 anchor churn | forced A/B readback on ambiguity; **P2: standing readback log as D46** | FIXED-informal · PROPOSED formal |
| Self-tracking trust | the premise | D13: rules re-executed, claims re-checked, ledger's clock judges | FIXED (constitutional axiom) |
| Context loss / memory drift | — | D40 files-not-recollection; STATE_PACKET after every step | FIXED |
| Nondeterminism | — | ledger stability check: same inputs resent → same action, repeat rate reported | DESIGNED |
| Correlated-LLM errors (same training → same mistake) | MARKET FIRE [S3] | D30 cross-model review; tv-lab conditions across models; any-LLM actor scheme (SPEC) | DESIGNED |
| Contamination (model "knows" the backtest period) | — | D15: only post-cutoff forward data scores | DESIGNED |

## D. Execution & market reality
| Failure | Constitution | Status |
|---|---|---|
| Ignored costs/slippage/borrow | D21 cost model, double-cost COST-FRAGILE label, liquidity tiers | DESIGNED |
| Fill fantasy | next-bar fills, partial fills by volume share, recorded delay (D36) | DESIGNED |
| Capacity / market impact | MARKET FIRE G3 capacity question · **P1b: explicit capacity statement per card → tv-tests batch v2** | PROPOSED line |
| Paper-vs-live gap | phases: paper only until D22's written rule exists; 48h forward run gate | FIXED (constitutional) |

## E. Systemic & governance (FSB, FINRA)
| Failure | Constitution | Status |
|---|---|---|
| Third-party concentration | "no single external source may be a SPOF" (shared rules); 2 venues + CSV + planned MCP | FIXED-principle |
| Herding/market correlations | we are price-takers at research scale; crowding addressed via MARKET FIRE G2 (KNOWN = crowded) | DESIGNED (lab) |
| Misaligned AI acting beyond bounds | THE WALL; D1 terms; D22 no-orders-ever until written rule; budget caps stop the lab | FIXED (constitutional) |
| Fraud/disinfo as model input | tv-harvest provenance (three times per record, known_time from store's own clock) | DESIGNED |
| Testing gaps / change management (FINRA) | tests.json registry (113), checklog-recorded passes, PROMPTS_CHANGELOG, pinned deps, mutation testing (running at this moment), monthly re-validation | FIXED, measured |
| Runaway algorithm / kill switch | screener cannot place orders — the capability does not exist in the codebase; lab spending cap halts; watchdog MISSED alarms | FIXED (by absence) / DESIGNED |
| Opacity/explainability | every row carries rule+threshold+window+hashes; verdict details; report --explain (aspect 10) | FIXED core / route |

## The three proposals needing Max (everything else is live or already phased)
P1. tv-tests prompt batch v2 (weekly window): add Probabilistic Sharpe Ratio beside DSR/PBO,
    and an explicit capacity statement (max size before own impact erases the edge) per card.
P2. D46 readback convention: every work-triggering instruction gets one logged line —
    "read as X; acting unless corrected" — giving tv-guard's plan-vs-actions a reading trail.
P3. Factor-style analyses are permitted only as tv-tests cards (collider/specification traps
    never enter ad hoc).

Honest limit, standing: no constitution makes failure impossible; this one makes every
listed mode either structurally absent (no order path exists), fail-closed (refusal beats
guess), or measured-with-haircuts (tries counted, forward-only, costs on). The cadences —
red team, review, mutation, monthly re-validation, cross-model audit — are the enforcement.
