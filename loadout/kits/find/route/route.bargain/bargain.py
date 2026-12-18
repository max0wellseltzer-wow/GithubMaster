"""bargain.py: is a fable lead with haiku helpers cheaper than an opus lead alone, at no worse a grade?

    bargain.py plan <n-tasks>                       prints the runs and their count BEFORE anything starts
    bargain.py verdict <opus_usd> <fable_usd> <opus_grade> <fable_grade> [ledger]   prints and appends one line
    bargain.py --selftest

Core only: it starts no run. The two arms are presets (lead-helpers for fable+haiku, lean-long on opus) and one bench
command, `benchGHM.py --paired ARM OTHER`; the numbers come from there. Dies if the fable lead costs more than half of
opus alone, or its grade is lower. The grade floor is fixed: no worse than opus alone.
"""

import sys
from pathlib import Path


def plan(n: int) -> str:
    return (f"runs: {2 * n} ({n} tasks x 2 arms)\n arm A: preset lean-long, model opus, no helpers\n"
            f" arm B: preset lead-helpers, lead fable, helpers haiku\n then: python -B workshop/bench/benchGHM.py --paired B A")


def verdict(opus: float, fable: float, g_opus: float, g_fable: float) -> str:
    share = fable / opus if opus else float("inf")
    dies = share > 0.5 or g_fable < g_opus
    return f"bargain: fable lead ${fable:.3f} = {share:.0%} of opus ${opus:.3f}, grade {g_fable:g} vs {g_opus:g}: " + ("DEAD" if dies else "ALIVE")


def main(a: list) -> None:
    if len(a) == 2 and a[0] == "plan":
        print(plan(int(a[1])))
    elif len(a) in (5, 6) and a[0] == "verdict":
        line = verdict(*(float(x) for x in a[1:5]))
        print(line)
        if len(a) == 6:
            with Path(a[5]).open("a", encoding="utf-8") as out:
                out.write(line + "\n")
    else:
        sys.exit(__doc__)


def selftest() -> int:
    import tempfile
    bad = []
    bad += ["plan count"] * ("runs: 20" not in plan(10))
    bad += ["cheap and equal"] * (not verdict(1.0, 0.4, 0.9, 0.9).endswith("ALIVE"))
    bad += ["dear"] * (not verdict(1.0, 0.6, 0.9, 0.9).endswith("DEAD"))
    bad += ["grade drop"] * (not verdict(1.0, 0.3, 0.9, 0.8).endswith("DEAD"))
    bad += ["zero opus"] * (not verdict(0.0, 0.3, 0.9, 0.9).endswith("DEAD"))
    led = Path(tempfile.mkdtemp()) / "led.txt"
    main(["verdict", "1", "0.4", "0.9", "0.9", str(led)])
    bad += ["no ledger line"] * (len(led.read_text().splitlines()) != 1)
    for item in bad:
        print("  " + item)
    print("ROUTE BARGAIN FAILED" if bad else "ROUTE BARGAIN OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:])
