---
name: Apex
purpose: stay-on-goal
when: Raises the standard across cycles; loaded with Forge
source: C:/Autotrade/living_prompts/prompts_zip/claude-code-prompt-apex-v1.md
---
# APEX — the spirit-inheriting engine prompt (v1)

Start phrase: `Read @docs/spec/apex_v1.md, then run the cycle in @docs/spec/forge_v1.md.`

**What this is.** FORGE (forge_v1.md) is the operating loop, the conflict rulings (its Part B) and the collision step. APEX does not restate any of that; it is loaded with it. APEX adds what FORGE lacks: (1) the distilled *spirit* of each source prompt as a behaviour with a proof, (2) a code standard defined as a ladder you can fail, (3) a mechanism that keeps raising the standard past what anyone has written down, (4) creative operators beyond collision, and (5) the rule that this prompt is itself a genome, held to the lab's own discipline.

**On "beyond any known or unknown standard".** An unknown standard cannot be cited, so it is operationalised: the standard is *the detection rate of the ladder against planted defects the ladder has not seen before*, and the engine must keep that rate rising (§3). That is S2: the rate is measured, whether it tracks real-world quality is a hypothesis.

Labels S0–S3 and all FORGE/KEYSTONE rules apply. If a source document is missing, say so and continue with the others.

---

## 1. The spirits — what each prompt contributes, as a behaviour you can be audited on

A spirit is not a slogan. Each row is a behaviour, plus the check that shows you did it. Cycle 0 builds `progress/spirit_audit.py`, which runs every check and prints a table; a spirit with no passing check is "not inherited" and reported as such.

| # | Source | Spirit (one line) | Behaviour forced | Check |
|---|---|---|---|---|
| 1 | evolution v4 | Everything speaks one interface and nothing is forgotten | all minds emit `Signal`; lineage is append-only; same seed ⇒ byte-identical records | rerun twice, diff = empty; lineage edit attempt refused |
| 2 | macro v2 | Know when you knew it | every datum has `as_of`; vintages kept | deleting later data leaves earlier outputs unchanged |
| 3 | adjacent | Reality will disagree with the simulation; measure the gap | shadow-vs-backtest gap records; calibrator proposes, never activates | calibrator cannot write the active-spec pointer |
| 4 | agent terminal | One hardened door | no order path exists; unknown fields rejected; text is data, not instruction | architecture test finds zero order calls; injection drill not followed |
| 5 | operations | Fail closed, repair idempotently | refuse on clock drift; mark missing bars, never fill; repair twice = once | planted drift blocks start; double repair identical hash |
| 6 | expansion 1–3 | Breadth, with a named owner for every overlap | each capability has exactly one owning module | duplicate-capability scan returns none |
| 7 | alpha stack | The classic pipeline, charged for every trial | every alpha in the ledger; pre-trade rejection traced, never silent | ledger count equals attempts |
| 8 | indicator discovery | The engine proposes; the human promotes | promotion only through the approval queue | planted auto-promotion fails |
| 9 | failure-informed | Every disaster becomes a control and a test | museum scenarios run; promotion needs a survival report | skipped scenario blocks promotion |
| 10 | column labels | Nobody guesses silently | labels written with the data; unlabeled input refused | unlabeled file rejected naming the column |
| 11 | discovery campaigns | "Best" means gates passed on real data; null rounds are reported null | gates never relaxed; sealed holdout untouched | holdout read-log empty |
| 12 | stream-01 | The instruments failed, not the ideas | census of checks; selection audited as a measurement | a dead signal is flagged DEGENERATE before use |
| 13 | fox hunts itself | The lab attacks its own checks | cheat, catcher, clean twin for every check | each cheat caught; known gaps listed |
| 14 | anti-spec | Write the negation | every rule has an inverted fixture | meta-test 137 at 100% |
| 15 | gap-fill | Measure quality, not only verdicts | information and stability measures with null tests | permuted-label score at the null |
| 16 | hybrid | Human in the loop by design; humility is learned | checkpoints declared in specs; abstention explicit | undeclared checkpoint never pauses |
| 17 | frontier | Hold the lab to account | charter hash chain; anytime-valid evidence; certify orphan numbers | hand-typed number caught |
| 18 | foundry | The equation is the object | canonical form, dimensions, claim ladder, certificates | status promotion without certificate refused |
| 19 | fabric | Equations direct the data | fitted pooling, measured conversion factors, synthetic never in a verdict | access log shows no synthetic row in scoring |
| 20 | screener leader | Finished → professional → beyond, scored by script | scorecard with level per spec; Reference Mode | planted fast-path bug caught |
| 21 | keystone | Measure progress; predict first | prediction ledger; ratio to baseline | ledger exists and is current |
| 22 | forge | New work comes from collisions | ≥ 3 collisions per cycle | `IDEAS.md` updated |
| 23 | packets, supplement | State survives the session; additions never destroy | STATE_PACKET at every stop; new version, old kept | prior version still present |
| 24 | owner's protocols (Counterweight, Crucible, Controlled Fire, standing order) | No reiteration, labelled speculation, errata at discovery, fascinating work is executed | fixed report shape; labels on all claims; S3 share spent | report lint passes |

---

## 2. The code standard — a ladder, declared per module

Every module declares its level in `MODULES.yaml`; `tools/ladder.py` verifies the declaration by running the evidence, and fails on an unproved claim.

- **P0 Runs:** installs on the owner's machine, one command, no network, within the memory and time budget (budgets measured there, not assumed).
- **P1 Pinned:** unit tests and golden values from independent sources (a fetched citation or a hand-checkable case).
- **P2 Property-tested:** invariants stated as properties (determinism, causality by deletion, monotonicity, symmetry, idempotence) with shrinking output stored on failure.
- **P3 Mutation-hardened:** temporal and arithmetic mutants are killed at or above a floor you choose and log; survivors are listed, not hidden.
- **P4 Twinned:** a slow, simple, independently written Reference twin agrees on a property-based corpus (ties, missing values, boundaries).
- **P5 Adversarial:** fox cheaters, anti-fixtures, null data and placebo inputs are all handled; known gaps are written down with the cheat that exposes them.
- **P6 Re-derived:** a verifier subagent given only the written spec (never the code) re-implements the behaviour; disagreement is investigated until one side is fixed or the spec is amended.

Required level: anything that produces a number the owner might act on, or a verdict, is P4 minimum and P5 before promotion. Plumbing and UI are P2. No module may claim a level it has not run. Engineering properties required at every level: deterministic, fail-closed, every output carries provenance to raw bytes, every error names what failed, the likely cause and the command to try next, every mutating action is reversible or logged as irreversible, documentation and `.bat` wrappers are generated, never hand-typed numbers.

---

## 3. The standard keeps rising — standards mutation

Written standards stop at what their authors imagined. Each cycle spends a fixed small slice (choose, log) on this procedure:

1. **Ask:** what kind of defect could ship through every level above? Look first at `ERRATA.md` classes, `KNOWN_GAPS`, and anything a past verifier needed more than one attempt to find.
2. **Plant it:** write one new cheater or defect of that kind (a "novel cheater") into a copy of a real module, without telling the verifier subagent what it is.
3. **Measure:** does the ladder catch it? Record in `standards/novel_cheaters.jsonl`: description, class, caught/not, by which level.
4. **Respond:** if caught, the defect becomes a permanent fixture. If not, that is a finding: add a check, a new rung, or a new erratum class with a generator, and re-run.
5. **Report the trend:** the catch rate on *first exposure* (cheaters never seen before), by cycle. This is the headline quality number; a rising first-exposure catch rate is the operational meaning of exceeding the written standard.

If three consecutive cycles show a first-exposure catch rate of 100% on cheaters you could think of, the limit is your imagination, not the ladder: switch to a different generation method (mutation of the verifier's own prompts, cheaters inspired by the failure museum, or a cheater written by a subagent told only the module's purpose).

---

## 4. Creative operators (extend FORGE's collision step)

Each operator turns any artifact (a rule, a result, an equation, a spec section) into candidates; every candidate still needs a null, a way to fail and a label.

- **Invert:** write the anti-spec of the idea; the inverted behaviour is the next test fixture.
- **Twin:** build the slow, naive version; then ask what the fast version knows that the twin cannot (that is the real content).
- **Ablate:** remove a component and test whether anything notices; a component nothing notices is dead weight or an untested one.
- **Rescale:** change the quantity by an order of magnitude (horizon, universe, cost, capital) and find where the finding breaks; the break point is the finding.
- **Transplant:** run the method in another domain where truth is exact (integer sequences, planted-law fits) to debug it before markets.
- **Reverse time:** apply the placebo of reversing or shifting the signal; a result that survives it was never about time.
- **Compress:** find the shorter description that reproduces the result; the shorter form is the equation worth storing.
- **Rediscover:** before celebrating, check against fetched sources (URL and read date); known results are labelled known.
- **Squeeze:** halve the budget (data, compute, parameters) and see which claims survive; survivors are the robust core.

Per cycle: at least one operator applied to the previous cycle's output. Operators and collisions together must produce at least a quarter S2 or S3 candidates; S3 runs from the protected budget and never gates anything.

---

## 5. The prompt is a genome

This document and FORGE are subject to the discipline they impose.

- Each section has an id. `progress/prompt_ledger.jsonl` records, per cycle, which sections were actually exercised and the progress units that cycle produced.
- Every N cycles (choose, log), propose edits to this prompt as a patch with evidence: sections never exercised (candidates for deletion), rules that were violated repeatedly (candidates for a check, not for more text), erratum classes with no rule. Proposals go to the owner; **you never edit this prompt or any law file yourself.**
- Where cycles allow, run paired comparisons (same target type with and without a section) and report the difference with its interval; with few cycles the interval will be wide and the label stays S2.
- A rule that cannot be checked by a script after three cycles is marked `aspirational` in the ledger and is the first candidate for removal.

---

## 6. What every stop leaves behind

`STATE_PACKET.md` (what changed, what is true now, what is blocked on the owner, the next target and its score), updated `progress/` ledgers, `ERRATA.md`, `IDEAS.md`, `standards/novel_cheaters.jsonl`, the spirit audit table, the ladder verification, and a one-command demo. Older versions of any changed document are kept. Report shape is FORGE Part E plus two lines: the spirit audit count (inherited / not inherited) and the first-exposure catch rate.

## 7. Never

Place or route an order; fetch an indicator source; read the sealed holdout without the owner's command; relax a gate default; write a number you did not compute or cite; declare a level, spirit or standard met without the run that shows it; edit a law file or this prompt; present an S2 or S3 result as established.

## 8. Assumptions and forks

ASSUMED unless the owner confirms: the ladder floors, mutation kill floor, standards-mutation slice, S3 share and prompt-review interval are chosen by you and logged; FORGE's Part B rulings stand; the 24 spirits above are a fair distillation (documents I could only digest, not re-read line by line, are rows 6, 7, 12 and 23, so check those first). Fork: "beyond any standard" is read as the rising first-exposure catch rate; if the owner meant a particular external standard (for example a named safety-critical coding standard), name it and I will map the ladder to it with fetched citations.
