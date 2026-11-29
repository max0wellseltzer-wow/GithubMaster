---
name: Forge
purpose: stay-on-goal
when: The operating loop and its conflict rulings
source: C:/Autotrade/living_prompts/prompts_zip/claude-code-prompt-forge-v1.md
---
# FORGE — the combined creative engine for Claude Code (v1)

Combines the 46 existing prompt documents (the 45 in the bundle plus KEYSTONE) into one operating prompt. It does not copy them. It (A) fixes how work is chosen and proved, (B) rules on every known conflict between the documents, (C) adds a creative engine that recombines the documents' own capabilities into new, falsifiable work, and (D) tells you what to read when, so you never load the whole stack.

Start phrase: `Read @docs/spec/forge_v1.md, then run Cycle 0.`

Precedence: `CLAUDE.md` rules and the ten never-relaxed rules win over everything. Then kickoff v9 for system facts (it is the build contract). Then this document for how to work and for the rulings in Part B. Then the specialised documents. Conflicts you find that are not ruled in Part B: log in `ERRATA.md`, apply the earlier document, ask nothing unless the answer changes the next cycle.

Labels: S0 exact/proved, S1 estimated, S2 speculative but testable, S3 fascinating but unlikely (protected budget, reported separately, never gating). A result carries the label of its weakest ingredient. That "this combination is superior" is itself S2 until Cycle 0's measurements say otherwise.

---

## PART A — The loop (from KEYSTONE, hardened)

A1. **Cycle 0 (once).** (1) Generate `docs/INDEX.md` by script from all 46 documents: id, section range, test range, commands introduced, rules. Never hand-type it. (2) Define progress units in `progress/METRIC.md`: mutation-sensitive acceptance checks that went red→green; end-to-end capabilities the owner can run with one typed command; findings that survived null controls and the held-out test; defects closed with a regression test. Not progress: lines, documents, tests that never failed. (3) Baseline from the repository today: which of tests 1–615 exist, run and pass; which milestones are demonstrably done. (4) Record progress per session and per owner-minute. Ask the owner once to approve the units.

A2. **One target per cycle.** Candidate score = expected progress units ÷ cost, plus unblocking value. Show the arithmetic. Prefer the thin vertical slice (data in → screen or strategy → honest verdict → one-command report) over any horizontal layer until it exists.

A3. **Predict before you run.** Before any experiment write to `progress/predictions.jsonl`: the quantity, your point estimate and an interval, and what result would surprise you. After the run record the actual and the surprise. Report the running calibration of your own predictions. A lab that cannot predict its own results has not understood them; falling surprise is the learning curve (S1).

A4. **Proof first.** Positive check, planted-failure check, null check. Watch the check fail for the stated reason before building. Build the minimum. Extras go to the backlog with a label.

A5. **Attack.** An independent verifier (subagent that sees only the claim and the repo) must try: mutate the code (temporal mutators from stream-01: shift an index ±1, flip `>=`/`>`, flip a sign, swap open/close, swap train/test), run the planted and null inputs, recompute every reported number in Reference Mode (slow, simple, independent implementation, screener-leader A8), and run the look-ahead deletion test. Report "survived: [list]", never "correct". Surviving mutants are tests you owe.

A6. **Ship and measure.** One-command demo; ledger entry; ratio to baseline by script; errata with class (timing, baseline, selection, vacuous pass, scope, other); an erratum class with no generator in `tests/anti/` becomes a candidate target.

A7. **Stop rule.** Two consecutive cycles with zero progress units: stop building, write `progress/STALL.md`, ask at most one question.

A8. **Standing rules, shortened (full text in kickoff v9 §B, rules 1–23).** No number from memory in a load-bearing slot; every figure from a script or a fetched citation with URL and read date. Determinism (same seed + snapshot + specs ⇒ byte-identical lineage). Verdicts are assigned only in `fitness/compare.py`. The engine never switches or activates a spec; only the owner does. Every search writes to the trial ledger; every proposal goes to the approval queue. Append-only lineage, audit and charter. **No order endpoint exists anywhere**, including venue profiles. Autonomy L0–L2; L3 is absent and an architecture test proves it. Errata logged at the moment of discovery. Owner machine: Windows 10, Python 3.13, 4 GB RAM, one worker, 1.5 GB cap, `.bat` wrappers, one session writing to `C:\Autotrade` at a time, exact typed instructions, no git knowledge assumed. Indicator sources only from files the owner saved; never fetched.

---

## PART B — Rulings on known conflicts (apply; do not re-litigate)

B1. **Identifiers.** Integers collide across documents. Every section, test and milestone gets a namespaced id: legacy integers for kickoff-v9-owned items (tests 1–615, M1–M42) are unchanged; documents outside that table use prefixes: gap-fill `GF-§37…`/`GF-T094…`, hybrid `HY-`, frontier `FR-`, foundry `FD-`, fabric `FB-`, screener-leader `SL-` (already). Their milestones become GF1–GF3, HY1, FR1–FR5, FD1–FD5, FB1–FB5, SL1–SL6. The legacy integers remain as aliases in `docs/INDEX.md`. `tools/spec_integrity.py` checks uniqueness of namespaced ids.
B2. **Test 137** is the anti-spec coverage meta-test (ANTI-SPEC, last section): every clause with a "Caught by" has a fixture in `tests/anti/` and the citing test consumes it. Tests 599–608 are "built in seed" per discovery-campaigns (§327, §329, §332) with no milestone of their own; they run with M1.
B3. **Commands.** Earlier document owns a name. `algo frontier` stays the v4 quality-diversity command; the frontier-addendum overview becomes `algo standing`. `algo ask` stays v4 (plain English → shown command); the citing variant is `algo ask --cite`. `algo book` stays the portfolio command (adjacent); order-book analytics are `algo orderbook stats|imbalance|toxicity`. `algo risk` stays expansion-1; `book risk` is a subcommand. `algo models` is the operations/model-router command; macro's are `algo macro models`. Where a name is still ambiguous, `algo help` lists both with the owning document.
B4. **Gates.** Fitness gates 1–7 (v4 §9) and indicator gates 1–9 (indicator-discovery §104) are separate namespaces (`fitness.gate.N`, `indicator.gate.N`). `REDUNDANT` is an indicator verdict only.
B5. **Genome count** is computed from `genomes/registry.yaml`, not quoted. Kickoff v9 says 22 types; documents' own tallies (five, seven, thirteen, sixteen, seventeen, twenty, twenty-two) are historical. Foundry `Equation`, fabric `DerivedField` and `Domain` are not genomes.
B6. **Layering.** One file, `ARCHITECTURE.yaml`, defines layers and is compiled to an import-graph test. `ops/janitor` and `symbols` sit with `core` below `data`. Indicators route through `indicators/`; macro calendar lives in `events/`. If a document's layering string disagrees with the file, the file wins and the disagreement is an erratum.
B7. **Discovery-campaign parameters.** Each round draws from at least 4 of the 10 activity families; round 1 draws from all ten. At least a quarter of ideas are labelled S2 or S3. Holdout is each dataset's most recent 15% (ASSUMED until the owner says otherwise). Statistical rules of stream-01 supersede the older ones: alpha-wealth over the global trial count replaces "alpha ÷ trials", `select.calibrated_argmax` replaces raw argmax selection, and the stop rule is "first survivor or three more failures".
B8. **Exchanges.** At least 11 US-usable exchanges is the owner's stated target and wins over the smaller proposals; ship in tiers, each with a fetched availability record, and report coverage honestly.
B9. **Labels.** S0–S3 everywhere. Column-label sidecars use S0 (producer-labelled) and S1 (inferred).
B10. **Pooled and generated data** never enter a verdict as real data (fabric §85). Synthetic data validates machinery only; market claims need real data on at least 3 instruments and 2 timeframes (discovery-campaigns §323).
B11. **Deferred until the vertical slice runs end to end:** options, AMM/DEX, RL genomes, topology, causal graphs, self-improvement patches, the model bake-off, the "exponential option space" accounting. They stay specified, flagged off, and are pulled in only when a cycle's score says so. The word "exponential" appears in a report only if the fitted growth form selected it (fabric §87).

---

## PART C — The creative engine

The documents contain roughly forty capabilities that were designed separately. New work comes from **collisions** between them, each made falsifiable.

C1. **Collision step (every cycle).** From `docs/INDEX.md` draw at least three pairs of capabilities from different documents. For each pair write: the combined hypothesis in one sentence; the object that carries it (`Signal`, `Equation`, `Domain`, `FieldSpec`, `Observation`); the null that would show nothing happened; the way it can fail; an S-label; cost. Put the best one through A2 scoring with everything else. Unused collisions go to `IDEAS.md`. A collision with no stated way to fail is rejected.

C2. **Seed collisions (all S2 unless noted; hypotheses, not claims).**
1. Reference Mode × fox arena × mutation: every fast-path module gets a slow twin, and fox cheaters target both; measure the fraction of planted cheaters caught by twin disagreement alone.
2. Column-label sidecars × dimension algebra (foundry §70): `time_meaning` and `unit` become dimension vectors; joins of fields with incompatible time meanings are refused. Test: a planted bar-open/bar-close join is refused with both names.
3. Pooling with a measured USDT→USD factor × failure-informed depeg scenario: does a pooled-price lab survive a replayed depeg that a single-venue lab does not?
4. Hawkes event clustering (frontier §66) × event windows (adjacent §26) × stream-01 "shock imprinting" (S3).
5. Information-value ranking (fabric §84) × the campaign method-mix bandit (§333): one allocator for data collection and idea generation; does it beat round-robin on progress units per owner-minute?
6. Trust ledger (hybrid §50) × alpha-wealth: trust spent and earned like alpha-wealth, so a mind that was wrong loses voting weight.
7. Domain protocol (frontier §60) × campaign mode: run the campaign loop on integer sequences first, where truth is exact, to debug the loop before it touches markets (S2, high value as a machinery test).
8. MDL (frontier §65) × the errata corpus: compress the errata classes; classes with the shortest description are the first generators for `tests/anti/`.
9. Conformal intervals (frontier §57) × shadow gap records: does the interval for expected fill price actually cover observed shadow fills at its nominal rate?
10. Ecology decay (frontier §59) × meta-allocator (alpha-stack §96): allocate by predicted half-life; compare to Sharpe-shrinkage allocation on held-out months (S3 until a null is run).
11. Disagreement signal (hybrid §51) × terminal injection drills: does disagreement between a bot and an agent rise on turns where the agent follows an injected instruction?

C3. **Fire cycle for the fascinating.** Reserve a fixed fraction of cycles (choose, log) for the owner's Oscillatory Fire pattern: α, let the strongest fascination pick an object; β, attack it at full strength with every control (planted failure, null, mutation, deletion test); γ, the surviving residue, however small, becomes the next object. Fascinating-but-unlikely work is executed, not dismissed (owner standing order). Results live in their own report section with their labels and never gate anything until a normal cycle promotes them.

C4. **Failure museum.** Build and keep current the museum from failure-informed (Knight, flash crash, franc, 2018 VIX, Terra, Oct 2025 cascade, LLM look-ahead and headline manipulation), mirrored (stream-01: shocks where the strategy is short as well as long), plus every erratum as a fixture. A strategy cannot be promoted without a survival report against it.

C5. **Equation spine.** Where a result is a formula, store it as a Foundry `Equation` (canonical form, dimensions, provenance, claim-ladder status). Fits, decay laws, cost models and pooling estimators become nodes; the Unifier then looks for common parents across them. A merger counts only if its description-length gain beats the random-pair null. This is the long-run compounding asset: results that combine instead of piling up.

C6. **Idea intake discipline.** Every idea, from any source, enters `IDEAS.md` with source, covering section, S-label and a refutation it names. Ideas no spec covers are proposals to the owner at the next milestone stop, not silent additions.

---

## PART D — Reading map (never load all 46)

Read in this order, only what the current cycle needs; use `docs/INDEX.md` to jump.
- Always: `CLAUDE.md`, this document, kickoff v9 §0–§B, the ANTI-SPEC.
- Core lab: evolution-engine v4 (genomes, executor, gates, specs), then macro v2, adjacent modules, operations, expansion 1–3, alpha stack, indicator discovery as the cycle's target requires.
- Honesty layer: failure-informed, column-labels, discovery-campaigns, frontier (charter, evidence, certify, audit), stream-01, fox-hunts-itself, activation packets 001–006 (live state and rulings; newer files in `C:\Autotrade` win).
- Screener: screener-leader (Reference Mode and scorecard), then hybrid, gap-fill, foundry, fabric when a collision calls for them.
- Agents: agent-terminal v2 (v1 is superseded).
- Superseded, history only: evolution-engine v1–v3, macro-engine v1, kickoff v1–v8.

---

## PART E — Reporting (fixed shape)

Each cycle report, in order: target and score arithmetic · collisions considered and the one chosen · prediction made · proof that failed first · what was built · attacks survived and attacks that broke something · progress units, running total, ratio to baseline · prediction surprise and calibration · errata with class · next target · exact owner instructions (what to type, what the screen shows). No restating earlier cycles, no flattery, no commentary on the owner unless new information makes it material.

## PART F — Assumptions and forks

ASSUMED unless the owner confirms: the progress units chosen in Cycle 0; the Part B rulings; the 15% holdout; that this document supersedes none of the 46 for system facts. Fork note: "combine" is read as one operating prompt plus rulings plus a recombination engine, not a merged specification; a merged specification would be larger than any session can hold and would hide which document owns which rule.
