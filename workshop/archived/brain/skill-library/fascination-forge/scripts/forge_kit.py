"""forge_kit - the three harnesses this workspace found most fascinating, as code (stdlib only).

  EVO's red team       noise_crowning(): run a detector on many worlds with NO edge; if it "finds" something more
                       often than alpha + 3 standard errors, the detector is BREACHED - a finding about the evaluator,
                       never a strategy to ship (protocols/EVO_protocol_v0_1.md; tv-tests harness/evolve.red_team).
  MARKET FIRE's gates  KillLog / Verdict: every candidate ends in a named bin, gates in order REAL -> KNOWN -> NET ->
                       COUNTERPARTY -> RUIN; with the power requirement MARKET FIRE lacked (UNDERPOWERED is not DEAD).
  CAGEWRIGHT's burn    burned(): the three most obvious configurations are named up front and refused before any
                       evaluation, so the search space starts where the defaults end.
  and the workspace's own ARMED TRIPWIRE: armed() - a planted world where the effect is real MUST fire, or every
                       other result of the detector is VOID.

Usage from a sketch:
    from forge_kit import armed, noise_crowning, KillLog
    ok = armed(lambda: detect(planted_world()), positive="EDGE")
    meter = noise_crowning(lambda seed: detect(noise_world(seed)), positive="EDGE", trials=200, alpha=0.05)
Run: python -I forge_kit.py   -> SELFTEST PASS
"""
from __future__ import annotations

import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

VERDICTS = ("VOID", "DEAD_NOT_REAL", "UNDERPOWERED", "DEAD_KNOWN", "DEAD_NET", "DEAD_NO_COUNTERPARTY", "DEAD_RUIN",
            "SURVIVOR_TO_FORWARD_TEST")
GATES = ("REAL", "KNOWN", "NET", "COUNTERPARTY", "RUIN")


def armed(run_planted: Callable[[], str], positive: str | Iterable[str]) -> bool:
    """The armed tripwire: the detector, run on a world where the effect is planted, must return a positive status.
    False means every other result of this detector is VOID."""
    pos = {positive} if isinstance(positive, str) else set(positive)
    return run_planted() in pos


@dataclass(frozen=True)
class Meter:
    trials: int
    crowned: int
    rate: float
    limit: float          # alpha + 3 standard errors at alpha
    status: str           # CALIBRATED | BREACHED

    def line(self) -> str:
        return (f"noise crowning: {self.crowned}/{self.trials} = {self.rate:.3f} vs limit {self.limit:.3f} "
                f"-> {self.status}")


def noise_crowning(run_noise: Callable[[int], str], positive: str | Iterable[str], trials: int = 200,
                   alpha: float = 0.05, seed0: int = 1) -> Meter:
    """EVO's red team as a standing meter: how often does the detector crown an edge in worlds that have none?"""
    pos = {positive} if isinstance(positive, str) else set(positive)
    crowned = sum(run_noise(seed0 + i) in pos for i in range(trials))
    limit = alpha + 3 * math.sqrt(alpha * (1 - alpha) / trials)
    rate = crowned / trials
    return Meter(trials, crowned, rate, limit, "BREACHED" if rate > limit else "CALIBRATED")


def burned(config: dict, burn_list: list[dict]) -> str | None:
    """CAGEWRIGHT's burned answers: the name of the burned default this config matches (every key equal), else None.
    Callers refuse a burned config BEFORE evaluating it, so it never enters the tries count as a fake discovery."""
    for burn in burn_list:
        if all(config.get(k) == v for k, v in burn.items() if k != "name"):
            return str(burn.get("name", "burned default"))
    return None


@dataclass
class KillLog:
    """MARKET FIRE's kill log: candidates move through the gates in order; the first failing gate names the bin.
    A REAL gate with too little power returns UNDERPOWERED instead of DEAD_NOT_REAL (dead is not 'too small to see')."""
    entries: list[dict] = field(default_factory=list)

    def judge(self, name: str, *, tripwire_fired: bool, real: bool | None, power: float | None,
              known: bool = False, net_positive: bool = True, footprint: str | None = None,
              ruin_ok: bool = True) -> str:
        if not tripwire_fired:
            verdict = "VOID"
        elif real is None or (not real and (power is None or power < 0.8)):
            verdict = "UNDERPOWERED"
        elif not real:
            verdict = "DEAD_NOT_REAL"
        elif known:
            verdict = "DEAD_KNOWN"
        elif not net_positive:
            verdict = "DEAD_NET"
        elif not footprint:
            verdict = "DEAD_NO_COUNTERPARTY"
        elif not ruin_ok:
            verdict = "DEAD_RUIN"
        else:
            verdict = "SURVIVOR_TO_FORWARD_TEST"
        self.entries.append({"name": name, "verdict": verdict, "power": power, "footprint": footprint})
        return verdict

    def lines(self) -> list[str]:
        return [f"{e['name']:<36} {e['verdict']}" for e in self.entries]


def selftest() -> bool:
    import random

    def detector(xs: list[float]) -> str:            # a deliberately naive mean-is-positive "edge" detector
        m = sum(xs) / len(xs)
        se = (sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5 / math.sqrt(len(xs))
        return "EDGE" if m / se > 1.645 else "NO_EDGE"

    def world(seed: int, drift: float) -> list[float]:
        rnd = random.Random(seed)
        return [rnd.gauss(drift, 0.01) for _ in range(500)]

    ok = armed(lambda: detector(world(7, 0.003)), "EDGE")
    honest = noise_crowning(lambda s: detector(world(s, 0.0)), "EDGE", trials=300)

    def peeker(seed: int) -> str:                    # a broken evaluator: picks the best of 20 noise sub-windows
        xs = world(seed, 0.0)
        return "EDGE" if any(detector(xs[i:i + 50]) == "EDGE" for i in range(0, 500, 25)) else "NO_EDGE"

    broken = noise_crowning(peeker, "EDGE", trials=100)
    log = KillLog()
    v = log.judge("naive drift", tripwire_fired=ok, real=False, power=0.35)
    burn = burned({"indicator": "rsi", "length": 14, "level": 30},
                  [{"name": "RSI-14 oversold", "indicator": "rsi", "length": 14, "level": 30}])
    print("tripwire:", ok, "|", honest.line(), "| peeker:", broken.line(), "| kill log:", v, "| burned:", burn)
    return ok and honest.status == "CALIBRATED" and broken.status == "BREACHED" and v == "UNDERPOWERED" \
        and burn == "RSI-14 oversold"


def _selftest() -> bool:
    """Hermetic checks, one PASS/FAIL line each: `python forge_kit.py --selftest` (exit 0 = all pass)."""
    import random

    def detector(xs: list[float]) -> str:            # naive mean-is-positive detector, one-sided z at 5%
        m = sum(xs) / len(xs)
        se = (sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5 / math.sqrt(len(xs))
        return "EDGE" if m / se > 1.645 else "NO_EDGE"

    def world(seed: int, drift: float, n: int = 400) -> list[float]:
        rnd = random.Random(f"forge_kit/selftest/{seed}")
        return [rnd.gauss(drift, 0.01) for _ in range(n)]

    def peeker(seed: int) -> str:                    # planted broken evaluator: best of 15 overlapping noise windows
        xs = world(seed, 0.0)
        return "EDGE" if any(detector(xs[i:i + 50]) == "EDGE" for i in range(0, 351, 25)) else "NO_EDGE"

    checks: dict[str, bool] = {}
    checks["armed: a planted drift fires the tripwire"] = armed(lambda: detector(world(0, 0.003)), "EDGE")
    checks["armed: a detector that never fires is NOT armed; iterable positives work"] = (
        not armed(lambda: "NO_EDGE", "EDGE") and armed(lambda: "WEAK", ["EDGE", "WEAK"]))
    honest = noise_crowning(lambda s: detector(world(s, 0.0)), "EDGE", trials=300, alpha=0.05)
    checks[f"noise_crowning: honest detector near nominal 5% on pure noise ({honest.line()})"] = (
        honest.status == "CALIBRATED" and 0.01 <= honest.rate <= honest.limit)
    broken = noise_crowning(peeker, "EDGE", trials=100, alpha=0.05)
    checks[f"noise_crowning: planted window-peeking evaluator is BREACHED ({broken.line()})"] = (
        broken.status == "BREACHED")
    checks["noise_crowning: limit = alpha + 3 SE"] = abs(
        noise_crowning(lambda s: "NO_EDGE", "EDGE", trials=100).limit - (0.05 + 3 * math.sqrt(0.05 * 0.95 / 100))) < 1e-12
    log = KillLog()
    got = [log.judge("void", tripwire_fired=False, real=True, power=0.9),
           log.judge("small", tripwire_fired=True, real=False, power=0.35),
           log.judge("unknown", tripwire_fired=True, real=None, power=0.95),
           log.judge("dead", tripwire_fired=True, real=False, power=0.9),
           log.judge("known", tripwire_fired=True, real=True, power=0.9, known=True),
           log.judge("net", tripwire_fired=True, real=True, power=0.9, net_positive=False),
           log.judge("nocp", tripwire_fired=True, real=True, power=0.9, footprint=None),
           log.judge("ruin", tripwire_fired=True, real=True, power=0.9, footprint="retail", ruin_ok=False),
           log.judge("ok", tripwire_fired=True, real=True, power=0.9, footprint="retail")]
    checks["KillLog: gates in order land each candidate in its named bin"] = got == [
        "VOID", "UNDERPOWERED", "UNDERPOWERED", "DEAD_NOT_REAL", "DEAD_KNOWN", "DEAD_NET", "DEAD_NO_COUNTERPARTY",
        "DEAD_RUIN", "SURVIVOR_TO_FORWARD_TEST"] and set(got) <= set(VERDICTS) and len(log.lines()) == 9
    burns = [{"name": "RSI-14 oversold", "indicator": "rsi", "length": 14, "level": 30}]
    checks["burned: the obvious default is refused, a variant is not"] = (
        burned({"indicator": "rsi", "length": 14, "level": 30, "extra": 1}, burns) == "RSI-14 oversold"
        and burned({"indicator": "rsi", "length": 21, "level": 30}, burns) is None)
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'} {name}")
    return all(checks.values())


if __name__ == "__main__":
    import sys
    if sys.argv[1:] and sys.argv[1] == "--selftest":
        sys.exit(0 if _selftest() else 1)
    print("SELFTEST PASS" if selftest() else "SELFTEST FAIL")
