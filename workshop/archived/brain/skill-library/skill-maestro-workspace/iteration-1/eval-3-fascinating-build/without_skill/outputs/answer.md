# GT175, the impostor laboratory: which skills, the most interesting approach, and the first impostor

2026-10-18. Read-only on C:\Autotrade. Sources: `plans/PLAN.md` §23 (lines 2957-3101), `tv-tests/harness/nullmodel.py`,
`tv-tests/harness/sensitivity.py`, `tv-tests/harness/gates.py`, `tv-blend/tv_blend/causality.py`, and the SKILL.md
files named below. Nothing here has been run. Everything below is a design (S0: proposed, not measured).

---

## 1. What the card asks for, briefly

GT175 (PLAN.md line 3079) asks for `tv-tests/harness/impostors.py`, which has two parts:
- an `IMPOSTORS` registry, where each entry has a name, what it changes, what it preserves, and a builder;
- `report(candidate, impostors) -> ImpostorReport`.

The card sets these rules:
- every impostor goes through the same door, at the same costs (1x and 2x), on the same untouched range;
- each impostor run is one counted try (H-A);
- the closest impostor is the one with the highest score;
- the three verdicts are DISTINGUISHED, INCONCLUSIVE and NOT_DISTINGUISHED;
- if the Reversed Oracle wins in both directions, the result is `LEAK_OR_SELECTION`, which blocks the card.

The card has two red tests:
1. A pure-beta plant must read NOT_DISTINGUISHED.
2. A planted leak must be caught by the Time Traveler.

It also names three plants:
1. impostors scored on a different range;
2. the weakest impostor chosen as the "closest";
3. the guardrail sentence dropped.

**The easy build** is a for-loop over ten wrappers around functions that already exist (`null_expectancies`, `cost_fragility`, `most_influential_datapoint`, `causality.certify`), followed by taking the max and comparing it to a threshold. It would pass the card. It would also be weak in one particular way. Each impostor is a single fixed stand-in for a boring explanation, so a candidate only has to beat one weak version of "it's just beta" or "it's just the clock". Beating a weak impostor is the same mistake as beating a weak baseline, and that is the mistake GT175 exists to stop.

## 2. The approach I recommend: the Forgers' Guild

The core idea is to stop treating an impostor as a fixed function. Treat it as a forger working under a constraint:

> An impostor is a constraint ("you may only see the market index", "you may only see the clock", "your data is
> k bars stale", "you get the candidate's trade times but not its signal") plus a budget to search inside it.
> The forger's job is to reproduce the candidate's evidence as closely as it can. The closest impostor is the best
> forgery the guild could produce, not the best entry in a fixed list.

Each class of impostor gets one or more rungs, with the cheapest first:

| rung | name | what it changes | what it preserves |
|---|---|---|---|
| 0 | static | the candidate's timing is removed | one summary statistic (beta, trade count, time in market) |
| 1 | matched | timing is random or driven by a constraint-only rule | exposure profile: trade count, long/short mix, holding times |
| 2 | forged | a search inside the constraint, with the **same try budget the candidate's finder used** (read from the Tries Log) | the candidate's training-range behaviour, which the forger tries to imitate |

There are four reasons this is worth the extra work.

1. **It is fair in a way a list cannot be.** If the candidate came out of 200 tries, the beta-only forger also gets 200 tries. That generalises the "Search-Process Impostor" (I067) to every impostor class, and it answers Max's "could this be selection?" (I034) directly. If 200 tries of market-only rules forge the result just as well, the candidate's own 200 tries are the likely explanation.
2. **Forgers are fitted only on the training range.** They are then frozen and scored next to the candidate on the untouched range. The holdout is looked at once, together (H-B, and plant 1 of the card).
3. **Impostors obey the same laws as the candidate.** Each forger's output goes through `tv_blend.causality.certify` (the Time Traveler) before it is scored. A forger that leaks is disqualified with `IMPOSTOR_LEAK`, so it is never allowed to "win" by cheating.
4. **The guild remembers (phase 6, GT176).** A forger that matched one card is kept in a hall of fame and is tried first against every later card. Over time this builds a record of which boring explanations keep fooling us. It also gives §23.6 #4, "null drift", a natural home: the hall-of-fame champions' scores tracked over time.

### The three-way verdict as one statistical object

The card's "beats the closest impostor by more than the door's own uncertainty" maps directly onto the Hansen-Lunde-Nason **Model Confidence Set**, run on the untouched range with loss = -(net return per period):

| MCS outcome at alpha | verdict |
|---|---|
| the set is {candidate} only | DISTINGUISHED |
| the candidate and at least one impostor are both in the set | INCONCLUSIVE |
| the candidate is excluded (an impostor is significantly better) | NOT_DISTINGUISHED |

Next to that, the report prints a **paired** Jobson-Korkie-Memmel test of the candidate against the closest impostor on the same dates, with a circular-block-bootstrap confidence interval. The correlation between the two is high by design, because a forger imitates the candidate, so a paired test is far sharper than comparing two separate Sharpe intervals.

### Mechanism impostors and scope impostors (report item 5)

Each impostor is tagged with a kind:
- **MECHANISM**: these keep the world fixed and remove the claimed information (Lucky Coin, Clockwork, Beta Doppelgänger, Stale Twin, Reversed Oracle, Strategy Shadow).
- **SCOPE**: these keep the strategy fixed and change the world (Cost Pessimist, universe, era, regime).

Losing to a MECHANISM impostor undermines the claim and gives NOT_DISTINGUISHED. Failing under a SCOPE impostor only narrows where the claim holds, and the report prints the narrowed scope. This tag is how item 5 gets answered mechanically instead of by a sentence someone writes.

### The report is refereed before its verdicts count

Before any real card is judged, the Impostor Report itself runs on planted worlds with a known answer:
- pure beta: must be NOT_DISTINGUISHED;
- market timing disguised as alt-data: must be NOT_DISTINGUISHED, and only the rung-2 forger catches it;
- a genuine residual signal plus beta: must be DISTINGUISHED, with measured power;
- a planted leak: must give LEAK.

The report prints its own false-DISTINGUISHED rate (with a Wilson interval) and its power. If false alarms come in above alpha, every verdict is withheld as `JUDGE_UNTRUSTED`. This is L0 applied to the laboratory itself.

## 3. Skills to use (from C:\Users\Max\.claude\skills), and what each one does here

### Load-bearing: the design depends on these

| skill | role in GT175 |
|---|---|
| **forgery-plan** | The central idea of the design: take the faker's side. Its rubric of open routes for a claim (search-then-report-best, look-ahead, one regime window, cost blindness...) decides which impostor classes a given card has to face. A route the card's fields already close is skipped, with the reason printed. |
| **model-confidence-set** (`mcs.py`) | The three-way verdict (table above). It uses one shared circular block bootstrap, so autocorrelation and the correlation between candidate and impostor are kept. |
| **sharpe-diff** (`sharpe_diff.py`) | The paired margin of candidate over closest impostor. Memmel's correction uses their correlation, which is high on purpose. |
| **self-attacking-referee** | Measures the report's own false alarms and power on the planted worlds above, and withholds verdicts as JUDGE_UNTRUSTED when needed. Its null tournament also chooses the block length and the bootstrap. |
| **light-cone** (+ tv-blend `causality.certify`) | The Time Traveler for the candidate, and the law that every forger must also be causal (`IMPOSTOR_LEAK`). |
| **red-queen** (`redqueen.py`) | Supplies the hall of fame and the master-tournament diagnostic. **Used one-sided**: the candidate is frozen and only the forgers search, because evolving the candidate against its own holdout would be snooping. The cross-card hall of fame belongs in GT176. |
| **finder-tries-counter** / **deflated-sharpe** | Read the candidate's actual try count, which becomes the forger's budget. If the count cannot be read, the status is `BUDGET_UNKNOWN` and rung 2 is not run, never guessed. |
| **plant-the-bug** | The card's three plants, and one more of mine: a forger fitted on the untouched range instead of the training range. Each must turn a test red. |

### Supporting: cheap checks that pay for themselves

| skill | role |
|---|---|
| **mate-choice-ranker** | Report item 2 as a ladder: the costliest impostor rung the candidate beats, with the GAP flag when it passes a costly forger after failing a cheap one (in which case check the impostors). |
| **swiss-cheese** | An impostor x planted-fault catch matrix. It shows which impostor is the only one catching some fault (that impostor cannot be dropped) and which ones are redundant. |
| **magicians-force** + **rising-sequences** | Audit the random draws of the Lucky Coin and Clockwork impostors. A biased shuffle quietly produces a weak impostor. |
| **pre-register** | Freeze the impostor set, the grids, the budgets and alpha before the look, and push before the look (the R1 procedure). |
| **regime-split** | The regime impostor (I069) and report item 4. |

### Considered and rejected

- **evolution-arena** and **mutation-forge**: they evolve the candidate, which this card must never do.
- **chess-ladder** and **swiss-pairing**: they are built for many-versus-many ratings. That is the full tournament in GT176, not this card.
- **pareidolia-check**: it is about chart-shape detectors, not strategy returns.

## 4. The first impostor: the Market-Beta Doppelgänger (I044)

**Why this one goes first.**
- The card's first red test is the pure-beta plant.
- I018 says the beta, clock and cost impostors run first.
- Beta is the most common boring explanation for a long-biased trend result, and trend is the one lane that has replicated (2026-10-13 research spine).
- It is also the clearest demonstration of why the forger rungs matter: a static beta impostor catches the crude plant but misses market timing dressed up as alt-data.

**Constraint:** the only information allowed is the market index's own bars, up to and including bar t. The candidate's asset, signal and features are forbidden.

| rung | builder | changes | preserves |
|---|---|---|---|
| D0 static | hold `beta_hat * market` every bar, with beta_hat from an OLS fit of candidate net returns on market returns over the **training range** | all timing | average market exposure |
| D1 matched | exposure on/off follows a random-block schedule with the candidate's time-in-market fraction and long/short mix | the timing source | how often and how long it is exposed |
| D2 forged | search a predeclared grid of market-only rules (market above its k-bar mean, k in the grid; sign of the market's k-bar return; market-vol-targeted exposure) for the one whose **training-range** positions best match the candidate's (correlation of positions), using at most N_tries rules, where N_tries is the candidate's try count | the signal | the candidate's training-range behaviour |

Each rung is causal-certified, then frozen, then run on the untouched range through the same door at 1x and 2x cost. Each run is one counted try.

### Sketch: `tv-tests/harness/impostors.py` (first slice)

```python
"""The impostor laboratory (GT175). An impostor is a CONSTRAINT plus a search budget: it tries to
forge the candidate's evidence without the candidate's mechanism. Guardrail (printed on every report):
an impostor that fails does not prove the strategy is genuine; it only rules out that one alternative
explanation."""
from __future__ import annotations
import statistics
from dataclasses import dataclass, field
from typing import Callable, Literal, Sequence

GUARDRAIL = ("An impostor that fails does not prove the strategy is genuine; "
             "it only rules out that one alternative explanation.")
Verdict = Literal["DISTINGUISHED", "INCONCLUSIVE", "NOT_DISTINGUISHED",
                  "LEAK_OR_SELECTION", "JUDGE_UNTRUSTED", "BUDGET_UNKNOWN"]

@dataclass(frozen=True)
class Candidate:
    positions_train: Sequence[float]   # candidate exposure per bar, training range
    net_train: Sequence[float]         # candidate net returns per bar, training range
    net_test: Sequence[float]          # untouched range, scored once, alongside the impostors
    tries: int | None                  # from the Tries Log (finder-tries-counter); None -> BUDGET_UNKNOWN

@dataclass(frozen=True)
class World:
    market_train: Sequence[float]      # market per-bar returns, training range
    market_test: Sequence[float]       # same range as candidate.net_test, identical dates
    cost_per_turn: float               # the door's cost; the report runs 1x and 2x

@dataclass(frozen=True)
class Impostor:
    name: str
    kind: Literal["MECHANISM", "SCOPE"]
    changes: str
    preserves: str
    rung: int                          # 0 static, 1 matched, 2 forged
    build: Callable[[Candidate, World], Callable[[Sequence[float]], list[float]]]
    # build() sees TRAINING data only and returns a frozen rule: market bars -> positions.

def _ols_beta(y: Sequence[float], x: Sequence[float]) -> float:
    mx, my = statistics.fmean(x), statistics.fmean(y)
    vx = sum((a - mx) ** 2 for a in x)
    if vx == 0:
        raise ValueError("market has zero variance on the training range: BETA_UNDEFINED")
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / vx

def _beta_static(c: Candidate, w: World):
    b = _ols_beta(c.net_train, w.market_train)               # fitted on training only
    return lambda market: [b] * len(market)                  # constant exposure, no timing

def _ma_rule(k: int):
    def rule(market: Sequence[float]) -> list[float]:
        out, run = [], []
        for r in market:                                      # position for bar t uses bars < t only
            out.append(1.0 if len(run) >= k and sum(run[-k:]) > 0 else 0.0)
            run.append(r)
        return out
    return rule

MARKET_RULE_GRID = [("ma_sign", k) for k in (5, 10, 20, 50, 100, 200)]   # predeclared, pre-registered

def _beta_forged(c: Candidate, w: World):
    if c.tries is None:
        raise LookupError("BUDGET_UNKNOWN")                    # never guess the forger's budget
    grid = MARKET_RULE_GRID[: max(1, c.tries)]                # equal budget, never more than the candidate had
    def match(rule) -> float:                                  # imitation score on TRAINING range only
        p = rule(w.market_train)
        return statistics.correlation(p, c.positions_train) if len(set(p)) > 1 else -1.0
    best = max((_ma_rule(k) for _, k in grid), key=match)
    b = _ols_beta(c.net_train, w.market_train)
    return lambda market: [b * x for x in best(market)]

BETA_DOPPELGANGER = [
    Impostor("beta_doppelganger.D0", "MECHANISM", "all timing removed",
             "average market exposure (training-range beta)", 0, _beta_static),
    # D1 (exposure-matched random schedule) reuses nullmodel's matched-draw shape; omitted from this sketch.
    Impostor("beta_doppelganger.D2", "MECHANISM", "signal replaced by the best market-only rule",
             "training-range positions, with search budget = candidate tries", 2, _beta_forged),
]

def run_impostor(imp: Impostor, c: Candidate, w: World, cost_mult: float) -> list[float]:
    rule = imp.build(c, w)                                   # frozen before the test range is touched
    # causality.certify(rule) goes here: a leaking forger -> IMPOSTOR_LEAK, disqualified, never "closest"
    pos = rule(w.market_test)
    nets, prev = [], 0.0
    for p, r in zip(pos, w.market_test):
        nets.append(p * r - abs(p - prev) * w.cost_per_turn * cost_mult)
        prev = p
    # harness.tries.record(...) here: one counted try per impostor run (H-A)
    return nets

# report(): run every impostor at 1x and 2x on the SAME range as candidate.net_test (assert equal length
# and identical date keys: plant 1), closest = argmax score (plant 2 asserts it is never argmin),
# verdict from mcs.py over loss = -nets, paired sharpe_diff vs the closest, GUARDRAIL appended
# (plant 3 deletes it -> test red), and the whole report gated by self-attacking-referee's audit.
```

### The red tests the first impostor must turn red, then green

1. **pure_beta_plant**: the candidate's nets are `1.2 * market` with a fake "signal".
   - Today, against a cash baseline, this gives DISTINGUISHED. That is the failure.
   - With D0, the candidate and D0 are the same series, so the MCS keeps both (or drops the candidate after costs), giving NOT_DISTINGUISHED or INCONCLUSIVE. **The card requires NOT_DISTINGUISHED**, so the test pins the tie-handling rule as well: when the two are equal within the paired interval and the candidate pays more turnover, the impostor wins.
2. **disguised_timing_plant**: the candidate is "long when the market's 50-bar sum > 0", wrapped in an alt-data name.
   - D0 misses it, which is expected and kept on record.
   - D2 finds k = 50 inside a budget of 6 or more, giving NOT_DISTINGUISHED.
   - This is the test that shows the forger rung is needed.
3. **genuine_residual_plant** (positive control): the candidate carries planted information about the asset's market residual.
   - It must read DISTINGUISHED against all rungs.
   - Its power is measured across seeds by self-attacking-referee and printed. Power that was not measured is UNMEASURED, not 0.
4. **forger_on_holdout** (plant): `build()` is given the test range. A test asserting that build only ever receives training arrays must go red.

## 5. Open points for Max (questions, not rulings)

1. **Which family do forger tries count in?** H-A says each run is a counted try. If forger tries are added to the candidate's own family, they deflate the candidate for work the laboratory did. My recommendation is a separate `impostor/<card>` family in the Tries Log, which keeps them counted but not charged to the candidate. This needs your ruling.
2. **The rung-2 forger and the hall of fame against phase 3's budget.** GT175 is cost M and is phase 3. My recommendation:
   - In GT175: D0 and D2 for beta, plus the other core impostors at rungs 0-1, and the MCS verdict with its referee.
   - In GT176 (phase 6): forgers for the clock and stale classes, and the cross-card hall of fame.
3. **Tie rule**: when the candidate equals an impostor within the interval, the impostor wins. Red test 1 needs this. It is stricter than "INCONCLUSIVE on overlap" in the card's wording, so the card text or the test has to give way. This needs your choice.
