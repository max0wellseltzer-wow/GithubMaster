"""drift.py [forecast.log]: how wrong were the forecasts? The error per task and the mean, with its sample size.

    python -S -B .claude/hooks/drift.py [path]      default path: .claude/state/forecast.log
    python drift.py --selftest

Card 136 (meter.drift; bred: budget.forecast x cost-myth-test, crossover; budget.forecast does not exist here). Builds
the core only: it scores a log, it does not write one. Each line is "task,forecast,final" (tokens; a header and lines
that are not numbers are skipped). Prints "task: forecast F, final A, error +E%" with E = (final - forecast) / forecast,
then "mean absolute error X% over n forecasts". Under 5 forecasts it adds "(under 5: no trend)". No log or no valid
line: prints nothing, exits 1. Cost every session: 0 at start. Measured: not measured.
"""

from __future__ import annotations

import sys
from pathlib import Path


def scored(path: Path) -> list[tuple[str, float, float]]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    found = []
    for cells in (line.split(",") for line in lines):
        try:
            if len(cells) >= 3 and float(cells[1]) > 0:
                found.append((cells[0].strip(), float(cells[1]), float(cells[2])))
        except ValueError:
            continue
    return found


def report(found: list[tuple[str, float, float]]) -> list[str]:
    errors = [(final - guess) / guess * 100 for _, guess, final in found]
    out = [f"{task}: forecast {guess:g}, final {final:g}, error {err:+.0f}%" for (task, guess, final), err in zip(found, errors)]
    mean = sum(abs(e) for e in errors) / len(errors)
    return out + [f"mean absolute error {mean:.0f}% over {len(errors)} forecasts" + (" (under 5: no trend)" if len(errors) < 5 else "")]


def main(argv: list[str]) -> int:
    found = scored(Path(argv[0]) if argv else Path(".claude") / "state" / "forecast.log")
    if not found:
        return 1
    print("\n".join(report(found)))
    return 0


def selftest() -> int:
    import tempfile
    here = Path(tempfile.mkdtemp()) / "forecast.log"
    here.write_text("task,forecast,final\nfix,100,150\ndocs,200,100\nbad,x,1\nzero,0,5\n", encoding="utf-8")
    out = report(scored(here))
    bad = [f"error per task wrong: {out}"] * (out[0] != "fix: forecast 100, final 150, error +50%" or "-50%" not in out[1])
    bad += [f"mean line wrong: {out[-1]}"] * (out[-1] != "mean absolute error 50% over 2 forecasts (under 5: no trend)")
    here.write_text("\n".join(f"t{n},100,110" for n in range(5)) + "\n", encoding="utf-8")
    bad += ["five forecasts still say no trend"] * ("no trend" in report(scored(here))[-1])
    bad += ["scored a missing file"] * (main([str(here) + "x"]) != 1)
    for item in bad:
        print("  " + item)
    print("meter.drift FAILED" if bad else "meter.drift OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
