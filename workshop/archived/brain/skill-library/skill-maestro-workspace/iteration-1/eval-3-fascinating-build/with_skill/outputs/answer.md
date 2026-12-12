# The impostor laboratory (GT175): skills, approach, first impostor

Sources: `plans/PLAN.md` §23 (lines 2957-3092, card GT175 at 3079), `plans/MAX_IMPOSTORS_2026-10-18.md` line 59,
tv-tests `harness/nullmodel.py`, tv-blend `tv_blend/causality.py`. Nothing in C:\Autotrade was written. Every number
below about the impostor's behaviour is **expected, not yet run**.

## Score sheet

The Maestro ran twice. The first pass used your words (run 364122a7cd). Its keyword net put count-min-sketch at #2
and missed every null skill, so I rated that pick `wrong`. The second pass used a plain restatement (run b4c807b979,
91 considered), as the skill says to do for an unusual task. I read nine SKILL.md files and recorded each with
`maestro.py read`. The chosen skills, in working order:

| # | skill | stage | why it is here |
|---|---|---|---|
| 1 | **mate-choice-ranker** | understand | It turns the impostor set into a *ladder* instead of a list. Impostors nest by what they preserve. The Lucky Coin keeps asset, side, holding and cost. The Clockwork keeps all of that plus the clock slot. So beating a stronger rung after losing to a weaker one is a contradiction, which is its GAP flag. That gives the report a self-consistency alarm the card does not have yet. |
| 2 | **phase-fold** | build | This is where the Clockwork's mechanism comes from: fold time on a period P and treat the phase as the thing to preserve. One rule is borrowed with a change. phase-fold *scans* P, but the impostor must take P from the card, fixed before the look. A scanned P would be a search and would cost tries. |
| 3 | **self-attacking-referee** | verify | The Impostor Report is a judge. Before its first DISTINGUISHED counts, it should measure its own false-DISTINGUISHED rate on no-edge worlds that *do* have a session effect, plus its power on a planted real signal. Otherwise the verdict is JUDGE_UNTRUSTED. |
| 4 | **magicians-force** | verify | The Clockwork samples starts inside one slot, and stratified samplers force cards. A slot can have few valid starts near the end of the range, or a seed may never get wired in. Its FORCED/SHUNNED/SEED IGNORED audit is the right check for exactly this sampler. |
| 5 | **plant-the-bug** | verify | GT175 names three plants, and I add four for the Clockwork below. The card is "done" only when they are killed. |
| 6 | **null-calibration-certificate** | verify | It keeps (3)'s measurement keyed to the sha256 of `impostors.py`, so the report refuses to print a verdict once the code has moved on (STALE). |

**Strongest skill passed over: red-queen.** It is the most fascinating thing in the pool: coevolve an impostor
*generator* against the candidate, with a hall of fame of past impostor champions so the arms race cannot cycle. I
passed on it because GT175 is phase 3. Its job is to protect the truth of the *first* CONFIRM card. Under H-A, every
impostor run is a counted try, and an evolving impostor population would spend hundreds of tries and fit impostors
to the very range the door must keep untouched. It belongs to **GT176**, the phase-6 Impostor Tournament. There it
is the most interesting way to find the closest impostor nobody thought of.

Also passed over:
- **signal-nulls** was the keyword #1. It gives one series a significance verdict, but the report needs a candidate-vs-impostor comparison, and the door already does HAC.
- **pass-anatomy** overlaps with the One-Trade Hero, which `sensitivity.most_influential_datapoint` already carries.
- **seasonality-test** answers "is there a calendar effect?". The Clockwork answers "does the calendar effect explain *this strategy*?", which is a different question.

**New skills:** none flagged. This `--state` folder was a first look, so `maestro.py new` registered all 668 skills
as the baseline.

## The approach: an impostor *lattice*, not an impostor list

The easiest way to build GT175 is ten independent null functions, each with its own p-value, and a max at the end.
The more interesting build, and the one that pays rent, rests on one observation. **Most of the phase-3 core
impostors are the same operation, "re-place the real trades while preserving X", with different X.** Order them by
how much X they preserve and you get a lattice:

```
            preserves MORE of the candidate  ->  closer impostor  ->  harder to beat
Lucky Coin      : asset, side, holding, cost, range                        (nullmodel.py today)
Clockwork       : + clock slot of each entry (hour-of-week, weekday...)    (FIRST IMPOSTOR, below)
Reversed Oracle : + exact entry times; side flipped                        (sign test of the signal)
Market-Beta Dop.: + the candidate's market exposure; signal replaced
Time Traveler   : the candidate itself on every prefix                     (causality.py: LEAK blocks)
```

Three things fall out of the lattice that a flat list cannot give:
1. **The closest impostor is structural, not only empirical.** GT175 defines it as the highest-scoring impostor,
   and that stays the rule. The lattice also *predicts* that order, so a Clockwork scoring below its own Lucky Coin
   on the same range is a GAP. It is reported as a pipeline fault before any verdict.
2. **Each step names what the edge is made of.** Beating the Lucky Coin but not the Clockwork means "the edge is the
   clock, not the signal". That is report item 5 of §23.2, which separates failures that undermine the mechanism
   from failures that narrow it.
3. **Identities make tests that cannot be faked.** The Clockwork with P = 1 *is* the Lucky Coin. See the sketch.

## The first impostor: the Clockwork Impostor (I043, I031)

Max's words (MAX_IMPOSTORS line 59): *"Preserve the strategy's trading times but randomize its signal. Tests whether
session timing, not the signal, explains results."*

**Why this one first.** The red tests name the Beta Doppelgänger, and it is needed for done-when. It goes second,
because it needs a market-proxy series, which is a data question. The Clockwork is first for three reasons:
- It needs no new data.
- It extends code that is already proven (`nullmodel.null_expectancies`) rather than starting from nothing.
- It comes with an exact identity test.

It also guards the most likely fake in this workspace. tv-lens already ships clock features
(`tv-lens/lens/features/clock.py`), so a "signal" that quietly fires at one hour is a live risk, not a hypothetical.

**What "randomize the signal, keep the times" means once it is precise.** At a fixed entry time, the only thing left
for a signal to decide is direction. For a long-only strategy, permuting directions is the identity, so that reading
of the impostor is degenerate. The informative reading keeps the **clock phase** and randomizes the **calendar**.
Each real trade moves to a random date at the *same* slot (same hour-of-week, or same weekday for daily bars), with
the same asset, side, holding and cost, inside the same untouched range. If the candidate cannot beat that, the
signal adds nothing beyond "trade at this time of the week".

```python
# tv-tests harness/impostors.py  (SKETCH, not landed; the GT175 card owns the real file)
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable
import random, statistics
from .nullmodel import window_return            # reused, not re-implemented

@dataclass(frozen=True)
class Impostor:
    name: str
    changes: str
    preserves: tuple[str, ...]
    rung: int                                   # lattice position; lower = preserves less
    build: Callable[..., "ImpostorRun"]

@dataclass(frozen=True)
class ImpostorRun:
    status: str                 # "OK" | "IMPOSTOR_THIN" | "IMPOSTOR_DEGENERATE"
    expectancies: list[float]   # one per impostor strategy, after cost
    detail: str

def slot_of(ts: datetime, period: str) -> int:
    """The clock slot of an entry, from its UTC timestamp, never from the bar index:
    equity bars have session gaps, so index mod 168 is not hour-of-week."""
    if ts.tzinfo is None or ts.utcoffset() is None:
        raise ValueError("naive timestamp: slots are defined in UTC only")
    ts = ts.astimezone(timezone.utc)
    if period == "hour_of_week":
        return ts.weekday() * 24 + ts.hour
    if period == "weekday":
        return ts.weekday()
    if period == "none":                        # P = 1: the Lucky Coin
        return 0
    raise ValueError(f"unknown clock period {period!r}: it comes from the card, never a scan")

def clockwork(trades, bars_by_asset, times_by_asset, *, period: str, lo: int, hi: int,
              cost_per_trade: float, n_strategies: int = 1000, seed: int = 0,
              min_slot_starts: int = 20) -> ImpostorRun:
    """Re-place every real trade at a uniformly random valid start in [lo, hi - holding]
    on the SAME asset, side, holding and cost, AND in the SAME clock slot as its real entry.
    trades: [{"asset", "side", "holding_bars", "entry_bar"}]."""
    pools = []
    for t in trades:
        times = times_by_asset[t["asset"]]
        want = slot_of(times[t["entry_bar"]], period)
        starts = [s for s in range(lo, hi - t["holding_bars"] + 1)
                  if slot_of(times[s], period) == want]
        if len(starts) < min_slot_starts:       # L0: a thin slot gives a number that means nothing
            return ImpostorRun("IMPOSTOR_THIN", [],
                               f"{t['asset']} slot {want}: {len(starts)} starts < {min_slot_starts}")
        pools.append(starts)
    rng = random.Random(seed)
    out = []
    for _ in range(n_strategies):
        nets = [window_return(bars_by_asset[t["asset"]], pool[rng.randrange(len(pool))],
                              t["holding_bars"], t["side"]) - cost_per_trade
                for t, pool in zip(trades, pools)]
        out.append(statistics.fmean(nets))
    return ImpostorRun("OK", out, f"period {period}, range [{lo},{hi}), {n_strategies} strategies")

CLOCKWORK = Impostor(
    name="Clockwork Impostor",
    changes="the calendar date of every entry (the signal's choice of WHICH day)",
    preserves=("asset", "side", "holding_bars", "cost", "untouched range", "clock slot of each entry"),
    rung=1, build=clockwork)
```

(The sampler builds the slot pool once per trade, so the cost is O(range x trades) for each candidate, not for
each strategy.)

The candidate is compared against the Clockwork with the door's own rule, `nullmodel.p_value(real, run.expectancies)`,
so ties count against the candidate. The comparison runs at 1x and 2x cost and is logged as one counted try through
`sensitivity.counted`.

### Red tests (written first; each must fail today)
1. **Session strategy.** Synthetic hourly bars with drift only at 14:00 UTC, plus a candidate that enters at 14:00
   on random days with a meaningless signal. Against the Lucky Coin it should read as distinguished. Against the
   Clockwork it must read NOT_DISTINGUISHED. It fails today because no Clockwork exists.
2. **Power.** A planted causal edge that does not depend on the hour must still be DISTINGUISHED against the
   Clockwork. This keeps the impostor from becoming a judge that kills everything.
3. **Identity.** With `period="none"`, `lo=0` and `hi=len(bars)`, `clockwork(...)` must equal
   `nullmodel.null_expectancies(...)` **bitwise** for the same seed. Both draw `rng.randrange` over the same count
   in the same order. This proves the lattice's bottom rung *is* the code the door already trusts.
4. **Refusals.** A slot with 19 starts returns IMPOSTOR_THIN, not a number. A naive timestamp raises an error.

### Plants (plant-the-bug; each must be KILLED)
- The slot is taken from the bar index instead of the timestamp. Killed by a gapped equity-hours fixture.
- `lo`/`hi` are ignored and the impostor is drawn from the whole history. This is the card's own plant: "impostors scored on a different range".
- The period is silently set to `"none"`, which turns the Clockwork into the Lucky Coin. Killed by red test 1.
- `>=` becomes `>` in the p-value, so ties count for the candidate.
- The thin-slot guard is removed.

### Verification before the first verdict counts
- **self-attacking-referee:** about 1000 no-edge worlds that have a session effect. The full report's
  false-DISTINGUISHED rate must have its Wilson upper bound at or below alpha. Measure power on the world of red
  test 2.
- **magicians-force:** wrap one trade's placement as `f(seed) -> start` and audit 600 seeds. Expect SHUNNED at the
  range's tail, where `s + holding > hi` is excluded by design. Document it rather than "fix" it. Anything FORCED in
  mid-range, or SEED IGNORED, is a bug.
- **null-calibration-certificate:** issue the certificate on `impostors.py`. The report's `gate` refuses a verdict
  under STALE.

The guardrail that every report prints (§23.2) applies to this impostor too. A candidate that beats the Clockwork has
ruled out "it is only the time of week". That is not evidence that the signal is genuine.

## First move
Write red test 3, the bitwise P = 1 identity against `nullmodel.null_expectancies`. It is the cheapest test that can
fail, and it pins the whole lattice to code the door already trusts. Then do red test 1, then the sketch above.
GT175 depends on GT161 and GT48, and the plan's Block C order puts it last in phase 3. This sketch is design input
for that card, not a claim to start it early.
