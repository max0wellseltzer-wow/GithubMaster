"""tides.py: a tide table for the repo (Deck idea 206): in which hours do changes come in?

A tide table is worth printing only if tomorrow's water keeps to it. So the table is drawn from the older 70% of days and judged on
the rest: for each later commit, how likely did the table say its hour was, against a table with every hour the same?

    python -B tides.py               the table, in New York time, and what it is worth on days it never saw
    python -B tides.py --selftest

A session at work makes commits by the dozen, so the unit is an hour with any commit in it and not a commit. Reads git only.
"""
from __future__ import annotations

import math
import sys
from collections import Counter
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from quakes import commits


def hours() -> list[tuple[int, int]]:
    """(day, hour of the day in New York) of every hour that has a commit, in order."""
    there = sorted({int(t) for t, _, _ in commits()})
    local = [datetime.fromtimestamp(h * 3600, timezone.utc).astimezone(ZoneInfo("America/New_York")) for h in there]
    return [(d.toordinal(), d.hour) for d in local]


def table(wet: list[tuple[int, int]]) -> list[float]:
    """The share of worked hours that fall in each hour of the day, each hour leaning a little on its neighbours."""
    n = Counter(h for _, h in wet)
    raw = [.25 * n[(h - 1) % 24] + .5 * n[h] + .25 * n[(h + 1) % 24] + .5 for h in range(24)]
    return [x / sum(raw) for x in raw]


def report() -> dict:
    wet = hours()
    days = sorted({d for d, _ in wet})
    cut = days[int(len(days) * .7)]
    old, new = [w for w in wet if w[0] < cut], [w for w in wet if w[0] >= cut]
    drawn = table(old)
    return {"hours": len(wet), "days": len(days), "worth": sum(math.log(24 * drawn[h]) for _, h in new) / len(new), "table": table(wet),
            "chance": [sum(h == k for _, h in wet) / len(days) for k in range(24)], "tested": len(new)}


def selftest() -> int:
    t = table([(d, 9) for d in range(50)])
    assert abs(sum(t) - 1) < 1e-9 and t[9] == max(t) and abs(t[8] - t[10]) < 1e-9 and t[8] > t[3] > 0
    print("TIDES OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv:
        print(__doc__)
        return 2
    got = report()
    for h, share in enumerate(got["chance"]):
        print(f"{h:02}:00  {share:4.0%}  {'~' * round(share * 40)}")
    print(f"{got['hours']} worked hours in {got['days']} days; on {got['tested']} later ones the table beats a flat one by {got['worth']:+.2f} nats an hour")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
