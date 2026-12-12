"""horizon-line - separate what falls inside the next decision horizon from what lies beyond it (backs horizon-line).

    python horizon_line.py --selftest
    python horizon_line.py <file|plan|text> [--opt horizon=7 --opt pace=1 --opt today=2026-10-16] [--json]
Each plan step or text sentence gets a days-ahead estimate parsed from time words ("today", "tomorrow", "next week",
"in 3 months", "Q3", "eventually", ISO dates). Plan steps with no time word are placed by assumed pace (step i at
i*pace days, marked 'assumed'); text sentences with no time word stay 'undated'. Inside = days <= horizon.
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "horizon-line"
UNIT = {"day": 1, "week": 7, "month": 30, "quarter": 91, "year": 365, "hour": 1 / 24}
FIXED = [(r"\b(?:now|today|tonight|asap|immediately|right away|this morning|this afternoon)\b", 0),
         (r"\btomorrow\b", 1), (r"\bthis week(?:end)?\b", 3), (r"\bnext week\b", 7), (r"\bsoon\b", 7),
         (r"\bthis month\b", 15), (r"\bnext month\b", 30), (r"\bnext quarter\b|\bq[1-4]\b", 91),
         (r"\bthis year\b", 180), (r"\bnext year\b", 365),
         (r"\b(?:eventually|someday|some day|later|long[- ]term|one day|in the future)\b", 9999)]
_REL = re.compile(r"\b(?:in|within|after)\s+(\d+(?:\.\d+)?|a|an|one|two|three|four|six)\s+(hour|day|week|month|quarter|year)s?\b", re.I)
_ISO = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)\b")
_WORDN = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "six": 6}


def days_ahead(s: str, today: dt.date):
    """Smallest days-ahead mentioned in s, or None. Past dates count as 0 (already due)."""
    low, found = s.lower(), []
    for m in _REL.finditer(low):
        q = m.group(1)
        found.append((float(q) if q[0].isdigit() else _WORDN[q]) * UNIT[m.group(2)])
    for m in _ISO.finditer(low):
        try:
            found.append(max(0, (dt.date(*map(int, m.groups())) - today).days))
        except ValueError:
            pass
    for pat, d in FIXED:
        if re.search(pat, low):
            found.append(d)
    return min(found) if found else None


def apply(subject, kind=None, horizon=7, pace=1, today=None, **opts) -> dict:
    k, v = load_subject(subject, kind)
    if k == "text":
        units = sentences(v)
    elif k == "plan":
        units = list(v)
    else:
        raise ValueError(f"horizon-line reads a plan or text, not {k}")
    if not units:
        raise ValueError("horizon-line needs at least one step or sentence")
    today = dt.date.fromisoformat(str(today)) if today else dt.date.today()
    horizon = float(horizon)
    rows = []
    for i, u in enumerate(units):
        d, how = days_ahead(u, today), "stated"
        if d is None and k == "plan":
            d, how = i * float(pace), "assumed"
        rows.append((u, d, how))
    inside = [r for r in rows if r[1] is not None and r[1] <= horizon]
    beyond = [r for r in rows if r[1] is not None and r[1] > horizon]
    undated = [r for r in rows if r[1] is None]
    f = [{"what": f"INSIDE ({r[1]:g}d, {r[2]}): {r[0][:110]}", "zone": "inside", "days": r[1]} for r in sorted(inside, key=lambda r: r[1])]
    f += [{"what": f"BEYOND ({'vague' if r[1] >= 9999 else f'{r[1]:g}d'}, {r[2]}): {r[0][:110]}", "zone": "beyond", "days": r[1]}
          for r in sorted(beyond, key=lambda r: r[1])]
    f += [{"what": f"UNDATED: {r[0][:110]}", "zone": "undated"} for r in undated]
    nearest = min(beyond, key=lambda r: r[1])[0][:60] if beyond else None
    summ = (f"{len(inside)} inside the {horizon:g}-day horizon, {len(beyond)} beyond, {len(undated)} undated"
            + (f"; the line falls before '{nearest}'" if nearest else ""))
    return view(NAME, k, f, summ, inside=len(inside), beyond=len(beyond), undated=len(undated), horizon=horizon,
                assumed=sum(r[2] == "assumed" for r in rows), first_beyond=nearest)


def _selftest() -> bool:
    ok, t0 = {}, "2026-10-16"
    p = apply(PROBES["plan"], today=t0, horizon=3)
    ok["probe plan (no time words, pace 1d, horizon 3): 4 inside, 2 beyond, all assumed"] = (
        p["stats"]["inside"] == 4 and p["stats"]["beyond"] == 2 and p["stats"]["assumed"] == 6)
    tx = apply(PROBES["text"], today=t0)
    ok["probe text: 'next week' launch is inside a 7-day horizon, the rest undated"] = tx["stats"]["inside"] == 1 and tx["stats"]["undated"] >= 4
    plan = ["fix the cache today", "review in 2 weeks", "rewrite the engine eventually", "ship by 2026-10-20", "call the broker tomorrow"]
    v = apply(plan, today=t0)
    ok["planted plan: today/tomorrow/Oct-20 inside, 2 weeks and eventually beyond"] = (
        v["stats"]["inside"] == 3 and v["stats"]["beyond"] == 2 and v["stats"]["first_beyond"].startswith("review"))
    ok["days_ahead parses 'within three months' as 90 and a past date as 0"] = (
        days_ahead("within three months", dt.date(2026, 10, 16)) == 90 and days_ahead("by 2026-01-01", dt.date(2026, 10, 16)) == 0)
    ok["widening the horizon to 400 days pulls 'in 2 weeks' inside"] = apply(plan, today=t0, horizon=400)["stats"]["beyond"] == 1
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
