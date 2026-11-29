"""Holdout calendar audit: do the bars that SELECT a row, template or parameter ever reappear in the out-of-sample
window that JUDGES it? Pure stdlib. Three modes:

  calendar  UNITS --unit-split 0.7|@IDX|DATE --pooled-cut 0.7|@IDX|DATE [--common-end] [--step 1w] [--json]
                  [--unit-round floor|round|ceil] [--pooled-round floor|round|ceil]
            UNITS is a CSV or JSON table (name, bars, first, last; any of them may be missing) or a text file holding
            an observatory 'series bars years' block. Per unit: CLEAN, LEAKS k bars, or UNASSESSED (no time to place
            it). Then 'k of N leak', the median and max overlap, the share of pooled-OOS bar-observations that were
            in-sample for selection, and the one calendar cut that fixes it.
            --unit-split is each unit's IN-SAMPLE rule: a fraction of its OWN bars, @IDX on the union calendar, or a
            date. --pooled-cut is where the pooled out-of-sample starts: a fraction of the UNION calendar (int), @IDX,
            or a date. Both are REQUIRED (exit 2 without them): a log does not record its engine's split rule, and the
            verdict judges the rules given, which the report prints. Bars-only units are placed only with --common-end
            (all series end on the same bar). Times: ISO dates, YYYYMMDD, a bare year, or epoch seconds after 1990
            (an earlier number is refused as ambiguous). A unit whose bars disagree with its first..last span, or that
            spans under 2 bars, is UNASSESSED; a pooled cut at or after the calendar's end is UNASSESSED.
            A fraction is turned into a bar count by --unit-round / --pooled-round, both floor by default (one rule
            for both, so a classic single-series split is CLEAN at every length). Give your engine's own rounding:
            wild before 979fd041 split each market with round() (half-to-even) and cut the pool with int() (floor),
            i.e. --unit-round round --pooled-round floor.
  plant     --out FILE.csv [--bars 1000] [--split 0.7] [--start EPOCH] [--step 1h]
            A CSV flat at 100 for the first split share of bars, then 100 + 5 sin(i/3). Any rule that cannot fire on
            a constant price has zero in-sample activity on it, so every in-sample number must be 0.
  check     RESULT.json [--metric NAME ...] [--live NAME ...] [--ignore NAME ...]
            Reads any engine's result on the planted CSV and flags HOLDOUT_LEAK for every selection metric that is
            nonzero where it can only be nonzero if computed over the holdout, plus SELECTION_METRIC_SPANS_HOLDOUT
            for a selection metric with no _is/_oos split. A flag is proven only in a record whose in-sample
            exposure (exposure_is, or the --live column) is present and 0; without it the flag is SUSPECT and the
            verdict UNASSESSED. A record whose in-sample exposure is above 0 is not informative and is skipped; one
            proven record gives HOLDOUT_LEAK, otherwise any such record makes the verdict UNASSESSED. A non-finite
            value or a return-like metric at exactly 1.0 (an equity multiple?) is never proven: noted or SUSPECT.
            PASS also needs one in-vocabulary _is or unsplit selection metric judged in a record not live on the flat
            part, and no out-of-vocabulary _is column that moved there (UNASSESSED, named: --metric it or --ignore it).

  python holdout_calendar_audit.py --selftest

Exit codes: 0 clean or pass, 1 leak found, 2 usage error, 3 UNASSESSED (no leak seen, but something could not be
placed or the plant was not informative).
"""
from __future__ import annotations

import contextlib
import csv
import io
import os
import tempfile
import json
import math
import re
import statistics
import sys
from datetime import datetime, timezone

# ----------------------------------------------------------------------------------------------------------- parsing

_STEP_UNITS = {"": 1, "s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}


def parse_step(text: str | None) -> float | None:
    if text is None:
        return None
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([smhdw]?)\s*", str(text).lower())
    if not m:
        raise ValueError(f"step {text!r}: use seconds or a number with s/m/h/d/w, e.g. 1w, 4h")
    return float(m.group(1)) * _STEP_UNITS[m.group(2)]


# Epoch seconds before 1990-01-01 are refused: such a number is far more likely a date written as digits (20150105,
# 2015) or a typo than a real bar time, and reading it as 1970 collapses the union calendar to a bar or two.
_EPOCH_MIN = 631152000.0


def _number_time(x: float, raw) -> float:
    if not math.isfinite(x):
        raise ValueError(f"time {raw!r} is not finite")
    if x >= 0 and x == int(x):
        d = str(int(x))
        if len(d) == 4:                              # a bare year: 1 Jan, UTC
            return datetime(int(d), 1, 1, tzinfo=timezone.utc).timestamp()
        if len(d) == 8:                              # YYYYMMDD
            try:
                return datetime(int(d[:4]), int(d[4:6]), int(d[6:]), tzinfo=timezone.utc).timestamp()
            except ValueError:
                raise ValueError(f"time {raw!r}: 8 digits but not a valid YYYYMMDD date") from None
    if x > 1e11:                                     # epoch milliseconds
        x /= 1000.0
    if x < _EPOCH_MIN:
        raise ValueError(f"time {raw!r}: read as epoch seconds it is before 1990, which is ambiguous (a date written "
                         f"as digits?); write YYYY-MM-DD, YYYYMMDD, a bare year, or epoch seconds after 1990")
    return x


def parse_time(v) -> float | None:
    """Epoch seconds after 1990 (milliseconds above 1e11), a bare year (2015), YYYYMMDD (20150105, also as a number)
    or an ISO date/time, UTC when naive. None/empty -> None. Any other number raises ValueError (ambiguous)."""
    if v is None:
        return None
    if isinstance(v, bool):
        raise ValueError(f"time {v!r} is not a time")
    if isinstance(v, (int, float)):
        return _number_time(float(v), v)
    s = str(v).strip()
    if not s:
        return None
    try:
        x = float(s)
    except ValueError:
        pass
    else:
        return _number_time(x, v)
    if re.fullmatch(r"\d{4}-\d{2}", s):          # year-month: the first of that month
        s += "-01"
    d = datetime.fromisoformat(s.replace("Z", "+00:00").replace(" ", "T"))
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.timestamp()


def parse_rule(text) -> tuple[str, float]:
    """'0.7' -> ('frac', 0.7); '@478' -> ('index', 478); '2023' or '2023-06' -> that year's / month's first day;
    20230605 or epoch seconds after 1990 -> that time; anything else -> ('time', epoch of the ISO date)."""
    s = str(text).strip()
    if s.startswith("@"):
        return "index", int(s[1:])
    try:
        x = float(s)
    except ValueError:
        return "time", parse_time(s)
    if 0 < x < 1:
        return "frac", x
    try:
        return "time", parse_time(s)
    except ValueError as e:
        raise ValueError(f"rule {text!r}: a fraction in (0, 1), @INDEX on the union calendar, or a time (YYYY, "
                         f"YYYY-MM, YYYY-MM-DD, YYYYMMDD, a full ISO time, or epoch seconds after 1990): {e}") from None


def rule_text(rule: tuple[str, float], what: str, rounding: str) -> str:
    """How a parsed rule reads in the report."""
    kind, v = rule
    if kind == "frac":
        return f"{v:g} of {what} ({rounding})"
    if kind == "index":
        return f"union index @{int(v)}"
    return datetime.fromtimestamp(v, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


_NAME = ("name", "unit", "symbol", "series", "market", "id")
_BARS = ("bars", "n", "count", "length", "n_bars")
_FIRST = ("first", "start", "first_open", "from", "begin")
_LAST = ("last", "end", "last_open", "to")


def _pick(row: dict, keys) -> object:
    low = {str(k).strip().lower(): v for k, v in row.items()}
    for k in keys:
        if k in low and low[k] not in (None, ""):
            return low[k]
    return None


def _unit(row: dict, i: int) -> dict:
    bars = _pick(row, _BARS)
    return {"name": str(_pick(row, _NAME) or f"unit{i}"),
            "bars": int(float(bars)) if bars is not None else None,
            "first": parse_time(_pick(row, _FIRST)), "last": parse_time(_pick(row, _LAST))}


def parse_observatory(text: str) -> list[dict]:
    """The 'series bars years ...' block an observatory run prints: one unit per line until the first blank line."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if re.match(r"^\s*series\s+bars\s+years\b", line):
            out = []
            for row in lines[i + 1:]:
                m = re.match(r"^(\S+)\s+(\d+)\s+\d+(?:\.\d+)?\b", row)
                if not m:
                    break
                out.append({"name": m.group(1), "bars": int(m.group(2)), "first": None, "last": None})
            return out
    return []


def load_units(path: str) -> list[dict]:
    with open(path, encoding="utf-8-sig") as f:
        text = f.read()
    if path.lower().endswith(".json") or text.lstrip()[:1] in "[{":
        data = json.loads(text)
        if isinstance(data, dict):
            data = [({"name": k, "bars": v} if isinstance(v, (int, float)) else {"name": k, **v})
                    for k, v in data.items()]
        return [_unit(r, i) for i, r in enumerate(data)]
    obs = parse_observatory(text)
    if obs:
        return obs
    rows = list(csv.DictReader(io.StringIO(text)))
    return [_unit(r, i) for i, r in enumerate(rows)]


# ---------------------------------------------------------------------------------------------------------- calendar

def place(units: list[dict], step: float | None, common_end: bool) -> tuple[list[dict], float | None]:
    """Put every unit on one gapless union calendar of integer bar indices. Returns (placed units, t0) where t0 is
    the time of index 0 (None when no unit carries a time). A unit that cannot be placed gets 'why'."""
    dated = [u for u in units if u["first"] is not None or u["last"] is not None]
    if dated and step is None:
        raise ValueError("units carry times: pass --step (the bar length, e.g. 1w)")
    t0 = None
    if dated:
        starts = []
        for u in dated:
            if u["first"] is not None:
                starts.append(u["first"])
            elif u["bars"] is not None:
                starts.append(u["last"] - (u["bars"] - 1) * step)
        t0 = min(starts) if starts else min(u["last"] for u in dated)
    out = []
    for u in units:
        p = dict(u, s=None, e=None, why=None)
        if u["first"] is not None or u["last"] is not None:
            s = round((u["first"] - t0) / step) if u["first"] is not None else None
            e = round((u["last"] - t0) / step) if u["last"] is not None else None
            if s is not None and e is not None and u["bars"] is not None and e - s + 1 != u["bars"]:
                # bars, first and last disagree: missing bars, duplicates or a wrong --step. The overlap would follow
                # whichever one is believed, so neither is: UNASSESSED
                p["why"] = (f"bars {u['bars']} but first..last spans {e - s + 1} bars at this --step: gaps in the "
                            f"series or a wrong --step")
                out.append(p)
                continue
            if s is None and u["bars"] is not None:
                s = e - u["bars"] + 1
            if e is None and u["bars"] is not None:
                e = s + u["bars"] - 1
            if s is None or e is None:
                p["why"] = "only one end time and no bar count"
            elif e < s:
                p["why"] = "last is before first"
            elif e - s + 1 < 2:
                p["why"] = f"spans {e - s + 1} bar at this --step: a wrong --step or wrong times"
            else:
                p["s"], p["e"] = s, e
        elif u["bars"] is None:
            p["why"] = "no bars and no times"
        elif not common_end:
            p["why"] = "bars without a first or last time (pass --common-end if every series ends on the same bar)"
        out.append(p)
    ends = [p["e"] for p in out if p["e"] is not None]
    end = max(ends) if ends else max((p["bars"] for p in out if p["bars"] and p["why"] is None), default=0) - 1
    for p in out:
        if p["s"] is None and p["why"] is None:
            p["e"], p["s"] = end, end - p["bars"] + 1
    lo = min((p["s"] for p in out if p["s"] is not None), default=0)
    if lo != 0:
        for p in out:
            if p["s"] is not None:
                p["s"], p["e"] = p["s"] - lo, p["e"] - lo
        if t0 is not None:
            t0 += lo * step
    for p in out:
        if p["s"] is not None:
            p["bars"] = p["e"] - p["s"] + 1
    return out, t0


# Plain floor/ceil on the float product, exactly as an engine's int(0.7 * n) / math.ceil does: no epsilon, because
# 0.7*330 = 230.99999999999997 and int() gives 230 there. One shared rule stays CLEAN (both sides use the same product).
_ROUNDERS = {"floor": math.floor, "ceil": math.ceil,
             "round": lambda x: int(round(x))}       # round = Python's half-to-even, as int(round(T * 0.7)) does


def _rounder(mode: str):
    if mode not in _ROUNDERS:
        raise ValueError(f"rounding {mode!r}: use floor, round or ceil")
    return _ROUNDERS[mode]


def _time_to_index(t: float, t0: float | None, step: float | None) -> int | None:
    if t0 is None or step is None:
        return None
    return math.ceil((t - t0) / step - 1e-9)


def audit(units: list[dict], unit_split, pooled_cut, step: float | None = None, common_end: bool = False,
          unit_round: str = "floor", pooled_round: str = "floor") -> dict:
    """The calendar audit. unit_split / pooled_cut are rule strings (see parse_rule) or ('kind', value) tuples.
    unit_round / pooled_round turn a fraction into a bar count (floor, round = half-to-even, ceil)."""
    ur, pr = _rounder(unit_round), _rounder(pooled_round)
    us = unit_split if isinstance(unit_split, tuple) else parse_rule(unit_split)
    pc = pooled_cut if isinstance(pooled_cut, tuple) else parse_rule(pooled_cut)
    placed, t0 = place(units, step, common_end)
    ok = [p for p in placed if p["why"] is None]
    U = max((p["e"] for p in ok), default=-1) + 1
    res = {"units": placed, "U": U, "t0": t0, "step": step, "cut": None, "verdict": "UNASSESSED", "why": None,
           "unit_round": unit_round, "pooled_round": pooled_round,
           "rules": "unit in-sample ends at " + rule_text(us, "each unit's own bars", unit_round)
                    + "; pooled out-of-sample starts at " + rule_text(pc, "the union calendar", pooled_round)}
    if not ok:
        res["why"] = "no unit could be placed on a calendar"
        return res
    if pc[0] == "frac":
        cut = pr(pc[1] * U)
    elif pc[0] == "index":
        cut = int(pc[1])
    else:
        cut = _time_to_index(pc[1], t0, step)
        if cut is None:
            res["why"] = "pooled cut is a date but the calendar has no times"
            return res
    if cut >= U:
        res["why"] = (f"the pooled out-of-sample starts at index {cut}, at or after the calendar's end ({U} bars): "
                      f"there is no out-of-sample to judge")
        return res
    cut = max(0, cut)
    res["cut"] = cut
    for p in placed:
        if p["why"] is not None:
            p["verdict"], p["leak"] = "UNASSESSED", None
            continue
        if us[0] == "frac":
            ise = p["s"] + ur(us[1] * p["bars"])
        elif us[0] == "index":
            ise = int(us[1])
        else:
            ise = _time_to_index(us[1], t0, step)
            if ise is None:
                p["why"], p["verdict"], p["leak"] = "unit split is a date but the calendar has no times", \
                    "UNASSESSED", None
                continue
        ise = max(p["s"], min(p["e"] + 1, ise))
        p["is_end"] = ise
        p["leak"] = max(0, ise - max(cut, p["s"]))
        p["oos_obs"] = max(0, p["e"] + 1 - max(cut, p["s"]))
        p["verdict"] = "CLEAN" if p["leak"] == 0 else "LEAKS"
        # how much of the leak is rounding alone: the leak the same rules would give with the pooled cut's rounding
        p["rounding_only"] = False
        if us[0] == "frac" and pc[0] == "frac" and unit_round != pooled_round and p["leak"] > 0:
            same = max(p["s"], min(p["e"] + 1, p["s"] + pr(us[1] * p["bars"])))
            p["rounding_only"] = max(0, same - max(cut, p["s"])) == 0
    judged = [p for p in placed if p.get("leak") is not None]
    leaks = [p for p in judged if p["leak"] > 0]
    res.update(n=len(judged), k=len(leaks), unassessed=len(placed) - len(judged),
               median=statistics.median([p["leak"] for p in leaks]) if leaks else 0,
               max=max(leaks, key=lambda p: p["leak"]) if leaks else None,
               leaked_obs=sum(p["leak"] for p in judged), oos_obs=sum(p["oos_obs"] for p in judged))
    res["share"] = res["leaked_obs"] / res["oos_obs"] if res["oos_obs"] else 0.0
    res["rounding_only"] = [p["name"] for p in leaks if p.get("rounding_only")]
    # the fix: ONE calendar cut, the pooled one, ends every unit's in-sample
    res["fix_no_is"] = [p["name"] for p in judged if p["s"] >= cut]
    res["alt_cut"] = max((p["is_end"] for p in judged), default=cut)
    res["verdict"] = "LEAK" if leaks else ("UNASSESSED" if res["unassessed"] else "CLEAN")
    return res


def _date(i: int, res: dict) -> str:
    if res["t0"] is None:
        return ""
    return " (" + datetime.fromtimestamp(res["t0"] + i * res["step"], timezone.utc).strftime("%Y-%m-%d %H:%M") + ")"


def report(res: dict) -> str:
    L = []
    if res["cut"] is None:
        return "\n".join([f"HOLDOUT CALENDAR AUDIT: UNASSESSED - {res['why']}"]
                         + [f"  {p['name']:28s} UNASSESSED ({p['why']})" for p in res["units"] if p.get("why")]
                         + [f"VERDICT: UNASSESSED under the rules given ({res['rules']})"])
    U, cut = res["U"], res["cut"]
    L.append(f"HOLDOUT CALENDAR AUDIT: {len(res['units'])} units on a union calendar of {U} bars; pooled out-of-sample "
             f"starts at index {cut}{_date(cut, res)}, {U - cut} bars")
    L.append(f"RULES GIVEN (judged as given, not read from the engine): {res['rules']}")
    L.append(f"  {'unit':28s} {'first':>6s} {'last':>6s} {'bars':>6s} {'IS ends':>8s}  verdict")
    for p in res["units"]:
        if p.get("leak") is None:
            L.append(f"  {p['name']:28s} {'':>6s} {'':>6s} {'':>6s} {'':>8s}  UNASSESSED ({p['why']})")
            continue
        v = "CLEAN" if p["leak"] == 0 else f"LEAKS {p['leak']} bars"
        L.append(f"  {p['name']:28s} {p['s']:6d} {p['e']:6d} {p['bars']:6d} {p['is_end']:8d}  {v}")
    L.append(f"{res['k']} of {res['n']} leak" + (f" ({res['unassessed']} UNASSESSED)" if res["unassessed"] else "")
             + (f"; overlap median {res['median']:g}, max {res['max']['leak']} bars ({res['max']['name']})"
                if res["k"] else ""))
    L.append(f"share of pooled-OOS bar-observations that were in-sample for selection: {res['leaked_obs']} of "
             f"{res['oos_obs']} ({100 * res['share']:.1f}%)")
    if res.get("rounding_only"):
        L.append(f"  {len(res['rounding_only'])} of these leak ONLY because the unit split rounds "
                 f"({res['unit_round']}) and the pooled cut rounds ({res['pooled_round']}) differently: a real "
                 f"overlap if your engine does that, none if it uses one rule (give it with --unit-round / "
                 f"--pooled-round)")
    if res["k"]:
        L.append(f"FIX: one calendar cut for selection AND test: end every unit's in-sample at union index {cut}"
                 f"{_date(cut, res)}, where the pooled out-of-sample starts (unit split @{cut}); re-audit gives 0 of "
                 f"{res['n']} leak by construction.")
        if res["fix_no_is"]:
            L.append(f"     {len(res['fix_no_is'])} unit(s) start at or after the cut and get no in-sample: they cannot "
                     f"vote in selection: {', '.join(res['fix_no_is'][:8])}")
        L.append(f"     or keep the per-unit splits and start the pooled out-of-sample at index {res['alt_cut']}"
                 f"{_date(res['alt_cut'], res)}: it shrinks from {U - cut} to {U - res['alt_cut']} bars.")
    L.append(f"VERDICT: {res['verdict']} under the rules given ({res['rules']})")
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------------ plant, check

def plant_rows(bars: int = 1000, split: float = 0.7, start: float = 1577836800.0, step: float = 3600.0):
    k = int(round(bars * split))
    for i in range(bars):
        c = 100.0 if i < k else 100.0 + 5.0 * math.sin((i - k) / 3.0)
        yield int(start + i * step), c, c, c, c, 1.0


def write_plant(path: str, **kw) -> int:
    rows = list(plant_rows(**kw))
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", "open", "high", "low", "close", "volume"])
        for r in rows:
            w.writerow([r[0], *(repr(x) for x in r[1:])])
    return len(rows)


SELECTION = {"trades", "n_trades", "num_trades", "trade_count", "ntrades", "wins", "losses", "win_rate", "winrate",
             "hit_rate", "profit_factor", "pf", "avg_trade", "avg_win", "avg_loss", "sum_trade", "gross_win",
             "gross_profit", "gross_loss", "expectancy", "payoff", "sharpe", "sortino", "calmar", "cagr", "total",
             "total_return", "return", "ret", "pnl", "net_profit", "profit", "maxdd", "max_drawdown", "mdd"}
# exposure is NOT a selection metric here: its in-sample part is the liveness probe (was the rule in the market on
# the flat part at all?), and an unsplit 'exposure' is a descriptive column. Pass --metric exposure if you select on it.
PROBE = "exposure"
# return-like names: 0 at no activity when a return, 1.0 when an equity multiple - a 1.0 is SUSPECT, never proven
MULTIPLE = {"total", "total_return", "return", "ret"}
COUNT = {"trades", "n_trades", "num_trades", "trade_count", "ntrades"}
_IS_SUF = ("_is", "_in_sample", "_insample", "_train", "_sel", "_selection", "_fit")
_OOS_SUF = ("_oos", "_out_of_sample", "_outsample", "_holdout", "_test", "_fwd")
_IS_PRE = ("is_", "in_sample_", "insample_", "train_")
_OOS_PRE = ("oos_", "holdout_", "test_", "out_of_sample_")


def split_tag(key: str) -> tuple[str, str]:
    """('trades_is') -> ('trades', 'is'); ('oos_sharpe') -> ('sharpe', 'oos'); ('trades') -> ('trades', '')."""
    k = key.lower()
    for tag, sufs, pres in (("is", _IS_SUF, _IS_PRE), ("oos", _OOS_SUF, _OOS_PRE)):
        for s in sufs:
            if k.endswith(s) and len(k) > len(s):
                return k[: -len(s)], tag
        for s in pres:
            if k.startswith(s) and len(k) > len(s):
                return k[len(s):], tag
    return k, ""


def _num(v) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return None if math.isnan(v) else float(v)


# a child dict named for a window ({"is": {...}, "oos": {...}}) is that window's metrics: its scalars are read as
# '<key>_is' / '<key>_oos' in the parent record, so the in-sample exposure there is the probe
_WIN_IS = {"is", "in_sample", "insample", "train", "sel", "selection", "fit"}
_WIN_OOS = {"oos", "out_of_sample", "outsample", "holdout", "test", "fwd"}
_WIN_FULL = {"full", "all"}


def _is_scalar(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def records(obj, path: str = "$", metrics: set | None = None):
    """Flat {key: number} records from any JSON: a dict of scalars, a columnar dict of equal-length lists, a list of
    row dicts, a dict nested by window ({is: {...}, oos: {...}}), or any nesting of these. With `metrics` (base
    names), lists are read as columns only when a metric is among them; a list beside scalar metrics that is not a
    metric (an equity curve) is a series, not rows."""
    if isinstance(obj, list):
        for i, x in enumerate(obj):
            yield from records(x, f"{path}[{i}]", metrics)
        return
    if not isinstance(obj, dict):
        return
    scal = {k: v for k, v in obj.items() if _is_scalar(v)}
    folded = set()
    for k, v in obj.items():
        tag = "is" if str(k).lower() in _WIN_IS else "oos" if str(k).lower() in _WIN_OOS else None
        if tag and isinstance(v, dict) and any(_is_scalar(x) for x in v.values()):
            folded.add(k)
            for ik, iv in v.items():
                if _is_scalar(iv):
                    scal.setdefault(f"{ik}_{tag}", iv)
        elif (isinstance(v, dict) and v and all(_is_scalar(x) for x in v.values())
              and {str(x).lower() for x in v} <= _WIN_IS | _WIN_OOS | _WIN_FULL
              and {str(x).lower() for x in v} & (_WIN_IS | _WIN_OOS)):
            # metric-major nesting ({"trades": {"is": 0, "oos": 47}}): read as trades_is / trades_oos (full/all as
            # the unsplit trades)
            folded.add(k)
            for ik, iv in v.items():
                w = str(ik).lower()
                scal.setdefault(k if w in _WIN_FULL else f"{k}_{'is' if w in _WIN_IS else 'oos'}", iv)
    cols = {k: v for k, v in obj.items() if isinstance(v, list) and v and all(
        isinstance(x, (int, float)) or x is None for x in v)}
    if cols and metrics is not None:
        mcols = {k: v for k, v in cols.items() if split_tag(k)[0] in metrics or k.lower() in metrics}
        if mcols:
            n = max(len(v) for v in mcols.values())
            cols = {k: v for k, v in cols.items() if k in mcols or len(v) == n}
        else:
            cols = {}
    if cols:
        n = max(len(v) for v in cols.values())
        for i in range(n):
            yield f"{path}[row {i}]", {**scal, **{k: v[i] for k, v in cols.items() if i < len(v)}}
    elif scal:
        yield path, scal
    for k, v in obj.items():
        if k in folded:
            continue
        if isinstance(v, dict) or (isinstance(v, list) and v and isinstance(v[0], (dict, list))):
            yield from records(v, f"{path}.{k}", metrics)


def check(result, extra: tuple = (), live: tuple = (), ignore: tuple = ()) -> dict:
    """Judge an engine's result on the plant. A nonzero in-sample (or unsplit) selection metric is a HOLDOUT_LEAK only
    when the same record proves the rule was out of the market on the flat part: its in-sample exposure (exposure_is,
    or a column named with --live) is present and 0. Without that probe a nonzero value could be the rule trading the
    flat price, so it is SUSPECT and the verdict UNASSESSED (Limit 0: a status, not an unproven verdict).
    PASS needs at least one in-vocabulary in-sample or unsplit selection metric judged in an informative record, and
    no unknown in-sample (_is) column that moved under a 0 probe (name it with --metric, or --ignore it)."""
    ign = {m.lower() for m in ignore}
    sel = (SELECTION | {m.lower() for m in extra}) - ign
    live_names = {m.lower() for m in live}
    judged, unjudged_is, unjudged_full = set(), {}, set()
    flags, suspects, seen, moved, has_split, nonfinite = {}, {}, {}, set(), set(), {}
    fired = False
    live_records = 0
    recs = list(records(result, metrics=sel | {PROBE} | live_names))
    for path, rec in recs:
        tags = {}
        for k in rec:
            base, tag = split_tag(k)
            tags.setdefault(base, set()).add(tag)
        probe = None
        for k, v in rec.items():
            base, tag = split_tag(k)
            if k.lower() in live_names or (base == PROBE and tag == "is"):
                x = _num(v)
                if x is not None:
                    probe = max(probe or 0.0, abs(x))
        # probe 0: the rule was out of the market on the flat part, so a moved value is PROVEN to come from the
        # holdout. probe > 0: the rule traded the flat price, so this record cannot separate in-sample from holdout
        # and is not informative (neither flag nor suspect). No probe: SUSPECT.
        if probe is not None and probe > 1e-12:
            live_records += 1
            out = None
        else:
            out = flags if probe is not None else suspects
        # trade count per window in this record: a non-finite ratio (x/0 -> inf) beside a zero count is the engine's
        # no-trade default, not a move; beside no count it is unproven (SUSPECT), never a proven leak
        zero_count = {}
        for k, v in rec.items():
            base, tag = split_tag(k)
            x = _num(v)
            if base in COUNT and x is not None and math.isfinite(x):
                zero_count[tag] = zero_count.get(tag, True) and x == 0
        for k, v in rec.items():
            x = _num(v)
            base, tag = split_tag(k)
            if x is not None and not math.isfinite(x):
                if base in sel:
                    seen[k] = seen.get(k, 0) + 1
                    if out is None:
                        pass                     # live record: not informative, as for every other value
                    elif zero_count.get(tag):
                        nonfinite.setdefault(k, "non-finite beside a zero trade count: read as the engine's "
                                                "no-trade default (x/0), not as a move")
                    else:
                        nonfinite[k] = "non-finite with no zero trade count in its window: not judged as a move"
                        if tag in ("is", ""):
                            suspects.setdefault(k, [set(), 0])[0].add("NON_FINITE")
                            suspects[k][1] += 1
                continue
            nz = x is not None and abs(x) > 1e-12
            if nz and tag != "is" and (base in sel or base == PROBE):
                fired = True
            if base not in sel:
                # out of the vocabulary: never judged, but never silently passed either when it is an in-sample
                # column that moved where the rule was proven out of the market (probe 0)
                if (out is not None and nz and base != PROBE and k.lower() not in live_names
                        and k.lower() not in ign and base not in ign):
                    if tag == "is":
                        unjudged_is[k] = unjudged_is.get(k, 0) + 1
                    elif tag == "":
                        unjudged_full.add(k)
                continue
            if out is not None and x is not None and tag in ("is", "") \
                    and not (base in MULTIPLE and x == 1.0):
                judged.add(k)
            seen[k] = seen.get(k, 0) + 1
            if nz:
                moved.add(k)
            if out is not None and base in MULTIPLE and tag in ("is", "") and x == 1.0:
                # exactly 1.0 is an equity MULTIPLE at no activity (1.0 = unchanged), or a 100% return: unproven
                suspects.setdefault(k, [set(), 0])[0].add("MULTIPLE_AT_1")
                suspects[k][1] += 1
                continue
            if tag == "":
                split = "is" in tags[base]
                if split:
                    has_split.add(k)
                if nz and not split and out is not None:
                    out.setdefault(k, [set(), 0])[0].update({"HOLDOUT_LEAK", "SELECTION_METRIC_SPANS_HOLDOUT"})
                    out[k][1] += 1
            elif tag == "is" and nz and out is not None:
                out.setdefault(k, [set(), 0])[0].add("HOLDOUT_LEAK")
                out[k][1] += 1
    # notes are about a key over ALL records, so a key flagged in any record gets no note
    notes = {}
    for k in seen:
        if k in flags or k in suspects:
            continue
        base, tag = split_tag(k)
        if tag != "":
            continue
        if k in has_split:
            notes[k] = "full-series column beside its _is split: fine to report, never select on it"
        elif k not in moved:
            notes[k] = "no _is/_oos split in its name; did not move on this plant - say which window it covers"
    for k, v in nonfinite.items():
        if k not in flags and k not in suspects:
            notes[k] = v
    for k in unjudged_full:
        notes.setdefault(k, "not in the vocabulary, moved, not judged: if it is a selection input, name it with "
                            "--metric (an unsplit one then needs an _is sibling)")
    for path, rec in recs:
        for k in rec:
            if split_tag(k) == (PROBE, "") and PROBE not in sel:
                notes.setdefault(k, "unsplit exposure: read as descriptive, not judged (--metric exposure if you "
                                    "select on it)")
    if not recs:
        verdict, why = "UNASSESSED", "no numeric fields found"
    elif flags:
        verdict, why = "HOLDOUT_LEAK", None
    elif live_records:
        verdict, why = "UNASSESSED", "in-sample exposure is nonzero: the rule fires on a flat price, so the plant " \
                                     "cannot separate in-sample from holdout; use a rule that needs price movement"
    elif unjudged_is:
        verdict, why = "UNASSESSED", (f"{', '.join(sorted(unjudged_is))} moved on the flat in-sample (in a record "
                                      f"not shown live there), but is not in the vocabulary: name it with "
                                      f"--metric if it selects (then it is judged), or --ignore it if it does not")
    elif not fired:
        verdict, why = "UNASSESSED", "no selection metric or out-of-sample exposure moved anywhere: the rule never " \
                                     "traded on the plant (or its metrics are named outside the vocabulary)"
    elif suspects and all(v[0] <= set(_SUSPECT_WHY) for v in suspects.values()):
        verdict, why = "UNASSESSED", "; ".join(sorted({_SUSPECT_WHY[t] for v in suspects.values() for t in v[0]}))
    elif suspects:
        verdict, why = "UNASSESSED", "a selection metric moved where only the holdout can move it, but no in-sample " \
                                     "exposure is reported, so a rule trading the flat part cannot be ruled out; " \
                                     "report exposure_is (or name the column with --live NAME)"
    elif not judged:
        verdict, why = "UNASSESSED", "no in-vocabulary in-sample (_is) or unsplit selection metric was judged in a " \
                                     "record with in-sample exposure 0: nothing that could select was checked; " \
                                     "name your selection metrics with --metric"
    else:
        verdict, why = "PASS", None
    return {"verdict": verdict, "why": why, "flags": {k: sorted(v[0]) for k, v in flags.items()},
            "judged": sorted(judged), "unjudged": sorted(unjudged_is),
            "suspects": {k: sorted(v[0]) for k, v in suspects.items()},
            "rows": {k: (v[1], seen.get(k, 0)) for k, v in {**suspects, **flags}.items()},
            "notes": notes, "records": len(recs), "live_records": live_records}


_SUSPECT_WHY = {
    "NON_FINITE": "an in-sample (or unsplit) selection metric is non-finite (inf) with no zero trade count beside it, "
                  "so a no-trade x/0 default cannot be told from holdout data; report trades_is in the same record",
    "MULTIPLE_AT_1": "a return-like in-sample (or unsplit) metric is exactly 1.0: an equity multiple at no activity "
                     "or a 100% return cannot be told apart; report returns (0 at no activity), not multiples"}
_SUSPECT_SHORT = {"NON_FINITE": "non-finite, no zero trade count beside it",
                  "MULTIPLE_AT_1": "exactly 1.0: an equity multiple at no activity?"}


def check_report(c: dict) -> str:
    L = [f"PLANT CHECK: {c['records']} record(s)"]
    for k, v in sorted(c["flags"].items()):
        n, of = c["rows"][k]
        L.append(f"  {k:24s} {' + '.join(v)}" + (f"  (in {n} of {of} records)" if of > 1 else ""))
    for k, v in sorted(c["suspects"].items()):
        n, of = c["rows"][k]
        L.append(f"  {k:24s} SUSPECT {' + '.join(v)} (unproven: "
                 + (_SUSPECT_SHORT[v[0]] if len(v) == 1 and v[0] in _SUSPECT_SHORT
                    else "no in-sample exposure in that record") + ")"
                 + (f"  (in {n} of {of} records)" if of > 1 else ""))
    for k, v in sorted(c["notes"].items()):
        L.append(f"  {k:24s} note: {v}")
    if c.get("live_records"):
        L.append(f"  {c['live_records']} of {c['records']} record(s) had nonzero in-sample exposure (the rule traded "
                 f"the flat part): not informative, not judged")
    for k in c.get("unjudged", []):
        L.append(f"  {k:24s} UNJUDGED: an in-sample column outside the vocabulary moved on the flat part; name it "
                 f"with --metric, or --ignore it")
    if c["verdict"] == "PASS":
        L.append(f"  judged: {', '.join(c['judged'])}")
    L.append(f"VERDICT: {c['verdict']}" + (f" - {c['why']}" if c["why"] else ""))
    return "\n".join(L)


# ---------------------------------------------------------------------------------------------------------- selftest

# The 38 Kraken weekly bar counts of wild/runs/2026-11-07/observatory_weekly_38_final.txt (POWER FIRST block); every
# series ends on the same week, so the union calendar is 683 weeks (XBTUSD's).
OBS38 = """series                         bars  years  MDE all  MDE oos
kraken:XBTUSD:10080 683 13.07
kraken:ETHUSD:10080 587 11.23
kraken:LTCUSD:10080 680 13.01
kraken:XRPUSD:10080 494 9.45
kraken:XLMUSD:10080 512 9.79
kraken:BCHUSD:10080 484 9.26
kraken:ETCUSD:10080 537 10.27
kraken:XMRUSD:10080 514 9.83
kraken:ZECUSD:10080 523 10.00
kraken:DASHUSD:10080 500 9.56
kraken:ADAUSD:10080 423 8.09
kraken:DOTUSD:10080 325 6.21
kraken:LINKUSD:10080 372 7.11
kraken:ATOMUSD:10080 394 7.53
kraken:ALGOUSD:10080 355 6.78
kraken:XTZUSD:10080 421 8.05
kraken:TRXUSD:10080 348 6.65
kraken:DOGEUSD:10080 359 6.86
kraken:UNIUSD:10080 316 6.04
kraken:AAVEUSD:10080 308 5.88
kraken:COMPUSD:10080 330 6.31
kraken:FILUSD:10080 316 6.04
kraken:MANAUSD:10080 308 5.88
kraken:SNXUSD:10080 320 6.11
kraken:KSMUSD:10080 320 6.11
kraken:GNOUSD:10080 497 9.51
kraken:BATUSD:10080 376 7.19
kraken:QTUMUSD:10080 423 8.09
kraken:SCUSD:10080 370 7.07
kraken:NANOUSD:10080 366 7.00
kraken:LSKUSD:10080 364 6.96
kraken:KAVAUSD:10080 330 6.31
kraken:OMGUSD:10080 367 7.01
kraken:STORJUSD:10080 330 6.31
kraken:EURUSD:10080 347 6.63
kraken:GBPUSD:10080 347 6.63
kraken:AUDUSD:10080 334 6.38
kraken:PAXGUSD:10080 367 7.01
"""

# wild.backtest.run(Rule(close > 102, max_hold=2), plant, holdout=0.3) on the review's t5.py plant (1000 bars, flat
# for 700). PRE: the code before 979fd041 (finding 3: trades 47, win_rate 0.34, profit_factor 0.147 with
# exposure_is 0). HEAD: after 979fd041 (trades split into _is/_oos; unsuffixed kept as the full-series figure).
_NAN = float("nan")
T5_PRE = {"total_is": 0.0, "sharpe_is": 0.0, "exposure_is": 0.0, "sharpe_oos": -37.46347996802471,
          "exposure_oos": 0.31333333333333335, "trades": 47.0, "win_rate": 0.3404255319148936,
          "avg_trade": -0.015530857947015014, "profit_factor": 0.14678774808489395, "dsr": _NAN}
T5_HEAD = {"total_is": 0.0, "sharpe_is": 0.0, "exposure_is": 0.0, "sharpe_oos": -37.46347996802471,
           "exposure_oos": 0.31333333333333335, "trades": 47.0, "trades_is": 0.0, "trades_oos": 47.0,
           "win_rate": 0.3404255319148936, "avg_trade": -0.015530857947015014, "profit_factor": 0.14678774808489395,
           "win_rate_is": _NAN, "avg_trade_is": _NAN, "profit_factor_is": _NAN, "win_rate_oos": 0.3404255319148936,
           "avg_trade_oos": -0.015530857947015014, "profit_factor_oos": 0.14678774808489395, "dsr": _NAN}


def _toy_trades(closes, lo: int, hi: int, level: float = 102.0, max_hold: int = 2) -> tuple[int, int, int]:
    """(trades, wins, bars held) of 'long when close > level, exit after max_hold bars' over closes[lo:hi]."""
    n = wins = held = 0
    i = lo
    while i < hi - 1:
        if closes[i] > level:
            j = min(i + max_hold, hi - 1)
            n += 1
            wins += closes[j] > closes[i]
            held += j - i
            i = j + 1
        else:
            i += 1
    return n, wins, held


def _raises(fn, *a) -> bool:
    try:
        fn(*a)
    except ValueError:
        return True
    return False


def _selftest() -> int:
    ok = total = 0

    def t(name: str, cond: bool, detail: str = "") -> None:
        nonlocal ok, total
        total += 1
        ok += bool(cond)
        print(f"  [{'ok' if cond else 'FAIL'}] {name}" + (f": {detail}" if detail else ""))

    units = parse_observatory(OBS38)
    wild = {"unit_round": "round", "pooled_round": "floor"}   # the 2026-11-07 code: backtest round(), observatory int()
    r = audit(units, "0.7", "0.7", common_end=True, **wild)
    by = {p["name"].split(":")[1]: p for p in r["units"]}
    t("parse 38 units, union 683 weeks", len(units) == 38 and r["U"] == 683, f"{len(units)} units, U={r['U']}")
    t("pooled OOS starts at index 478", r["cut"] == 478, f"cut={r['cut']}")
    t("37 of 38 leak (finding 7)", r["k"] == 37 and r["n"] == 38, f"{r['k']} of {r['n']}")
    t("median overlap about 95 weeks", abs(r["median"] - 95) <= 1, f"median={r['median']}")
    t("max overlap 113 weeks (the 308-bar markets)", r["max"]["leak"] == 113 and r["max"]["bars"] == 308,
      f"max={r['max']['leak']} at {r['max']['name']}")
    u = by["UNIUSD"]
    t("UNIUSD 316 bars: IS ends 95 weeks before the end, pooled OOS starts 205 before",
      u["bars"] == 316 and 683 - u["is_end"] == 95 and 683 - r["cut"] == 205 and u["leak"] == 110,
      f"IS end {u['is_end']}, leak {u['leak']}")
    t("XBTUSD (the longest, sets the calendar) is CLEAN", by["XBTUSD"]["verdict"] == "CLEAN")
    t("share of pooled-OOS observations that were in-sample is large", r["share"] > 0.3,
      f"{r['leaked_obs']} of {r['oos_obs']} = {100 * r['share']:.1f}%")
    fix = audit(units, f"@{r['cut']}", "0.7", common_end=True, **wild)
    t("the one-cut fix gives 0 of 38", fix["k"] == 0 and fix["n"] == 38 and fix["verdict"] == "CLEAN",
      f"{fix['k']} of {fix['n']}")
    alt = audit(units, "0.7", f"@{r['alt_cut']}", common_end=True, **wild)
    t("the alternative (pooled cut moved late) also gives 0 of 38", alt["k"] == 0, f"pooled cut @{r['alt_cut']}")
    lens = range(300, 1400)
    solo = [n for n in lens if audit([{"name": "solo", "bars": n, "first": None, "last": None}], "0.7", "0.7",
                                     common_end=True)["verdict"] != "CLEAN"]
    t("single series, classic 70/30 split: CLEAN at every length 300-1399 (no false alarm)", not solo,
      f"false alarms at {solo[:5]}")
    eq = [n for n in (1001, 1005)
          if audit([{"name": f"m{i}", "bars": n, "first": None, "last": None} for i in range(3)], "0.7", "0.7",
                   common_end=True)["verdict"] != "CLEAN"]
    t("equal-length multi-series at 1001 and 1005 bars: CLEAN", not eq, f"false alarms at {eq}")
    mix = audit([{"name": "solo", "bars": 1005, "first": None, "last": None}], "0.7", "0.7", common_end=True, **wild)
    t("mixed rounding (round vs floor) at 1005 bars: LEAKS 1, named as rounding-only",
      mix["k"] == 1 and mix["units"][0]["leak"] == 1 and mix["rounding_only"] == ["solo"])
    d38 = audit(units, "0.7", "0.7", common_end=True)
    d38by = {p["name"].split(":")[1]: p for p in d38["units"]}
    t("the 38 with one rounding rule still leak 36 of 38, max 112 (the leak is the calendar, not the rounding); "
      "LTCUSD (680 bars, int(0.7*680) = 475) ends IS at the cut 478 and is CLEAN, its wild 1-bar leak is rounding-only",
      d38["k"] == 36 and not d38["rounding_only"] and d38["max"]["leak"] == 112
      and d38by["LTCUSD"]["leak"] == 0 and by["LTCUSD"]["leak"] == 1 and "kraken:LTCUSD:10080" in r["rounding_only"],
      f"{d38['k']} of {d38['n']}, max {d38['max']['leak']}, LTCUSD {d38by['LTCUSD']['leak']}")
    miss = audit([{"name": "a", "bars": 500, "first": None, "last": None},
                  {"name": "b", "bars": 300, "first": None, "last": None}], "0.7", "0.7")
    t("bars without times and no --common-end: UNASSESSED, not CLEAN", miss["verdict"] == "UNASSESSED")
    wk = 604800
    dated = [{"name": "old", "bars": None, "first": parse_time("2013-01-07"), "last": parse_time("2026-02-02")},
             {"name": "young", "bars": 316, "first": None, "last": parse_time("2026-02-02")}]
    d = audit(dated, "0.7", "0.7", step=wk)
    t("dated units place the same as bar counts (young leaks, old clean)",
      d["units"][0]["verdict"] == "CLEAN" and d["units"][1]["verdict"] == "LEAKS", report(d).splitlines()[0][:60])
    dd = audit(dated, "2023-06-05", "2023-06-05", step=wk)
    t("a shared DATE for split and cut is CLEAN", dd["verdict"] == "CLEAN")

    closes = [r_[4] for r_ in plant_rows(1000, 0.7)]
    t("plant: flat 100 for 700 bars, oscillates after",
      set(closes[:700]) == {100.0} and max(closes[700:]) > 104, f"max after {max(closes[700:]):.2f}")
    n, w, h = _toy_trades(closes, 0, 1000)
    ni, wi, hi = _toy_trades(closes, 0, 700)
    no, wo, ho = _toy_trades(closes, 700, 1000)
    full = {"exposure_is": hi / 700, "trades": n, "win_rate": w / n if n else _NAN}
    c = check(full)
    t("toy full-series counter: trades > 0 while in-sample exposure is 0, flagged on trades and win_rate",
      n > 0 and full["exposure_is"] == 0 and c["verdict"] == "HOLDOUT_LEAK"
      and {"trades", "win_rate"} <= set(c["flags"]), f"trades {n}, flags {sorted(c['flags'])}")
    split = {"exposure_is": hi / 700, "trades_is": ni, "win_rate_is": wi / ni if ni else _NAN,
             "trades_oos": no, "win_rate_oos": wo / no if no else _NAN}
    c2 = check(split)
    t("toy in-sample-only counter passes", c2["verdict"] == "PASS", f"trades_is {ni}, trades_oos {no}")
    c3 = check(T5_PRE)
    t("replay t5.py on the pre-979fd041 engine: HOLDOUT_LEAK on trades, win_rate, avg_trade, profit_factor",
      c3["verdict"] == "HOLDOUT_LEAK" and set(c3["flags"]) == {"trades", "win_rate", "avg_trade", "profit_factor"}
      and all("SELECTION_METRIC_SPANS_HOLDOUT" in v for v in c3["flags"].values()), f"{sorted(c3['flags'])}")
    c4 = check(T5_HEAD)
    t("replay t5.py on the fixed engine (979fd041): PASS", c4["verdict"] == "PASS", f"notes {len(c4['notes'])}")
    c5 = check({"exposure_is": 0.4, "trades": 12})
    t("a rule live on the flat in-sample: UNASSESSED, not PASS", c5["verdict"] == "UNASSESSED")
    c6 = check({"table": {"sharpe_is": [0.0, 0.0], "exposure_is": [0.0, 0.0], "trades": [0, 5]}})
    t("a columnar multi-row table is read row by row", c6["verdict"] == "HOLDOUT_LEAK" and "trades" in c6["flags"])
    c7 = check([{"sharpe_is": 0, "sharpe_oos": -3, "exposure_is": 0, "n_trades": 12},
                {"sharpe_is": 0, "sharpe_oos": 1, "exposure_is": 0, "n_trades": 0}])
    t("multi-row: a key flagged in one row gets no 'did not move' note from another",
      c7["verdict"] == "HOLDOUT_LEAK" and "n_trades" in c7["flags"] and "n_trades" not in c7["notes"]
      and c7["rows"]["n_trades"] == (1, 2), f"notes {sorted(c7['notes'])}")
    c8 = check({"sharpe_is": 0, "trades_is": 5, "trades_oos": 30, "sharpe_oos": 1})
    t("no in-sample exposure reported: a moved trades_is is SUSPECT, verdict UNASSESSED (not HOLDOUT_LEAK)",
      c8["verdict"] == "UNASSESSED" and not c8["flags"] and "trades_is" in c8["suspects"])
    c9 = check({"sharpe_is": 0, "sharpe_oos": -1, "trades_is": 0, "trades_oos": 30, "exposure": 0.3})
    t("a clean split engine with a descriptive unsplit 'exposure' column: PASS", c9["verdict"] == "PASS"
      and not c9["flags"], f"{c9['verdict']} {sorted(c9['flags'])}")
    c10 = check({"sharpe_is": 0, "trades": 9, "bars_held_is": 0}, live=("bars_held_is",))
    t("--live names another in-sample liveness column", c10["verdict"] == "HOLDOUT_LEAK" and "trades" in c10["flags"])
    c11 = check({"exposure_is": 0.4, "trades": 12, "sharpe_is": 1.2})
    t("a record live on the flat part (exposure_is > 0) proves nothing: no HOLDOUT_LEAK line, UNASSESSED",
      c11["verdict"] == "UNASSESSED" and not c11["flags"] and not c11["suspects"] and c11["live_records"] == 1
      and "HOLDOUT_LEAK" not in check_report(c11), f"flags {sorted(c11['flags'])}")
    c12 = check([{"exposure_is": 0.4, "exposure_oos": 0.3, "trades": 60, "sharpe_is": 1.2, "sharpe_oos": 0.1},
                 {"exposure_is": 0, "exposure_oos": 0.3, "trades": 47, "sharpe_is": 0, "sharpe_oos": -3}])
    t("grid with one live row and one proven row: HOLDOUT_LEAK on trades in 1 of 2 records, live row not flagged",
      c12["verdict"] == "HOLDOUT_LEAK" and set(c12["flags"]) == {"trades"} and c12["rows"]["trades"] == (1, 2)
      and c12["live_records"] == 1, f"{c12['verdict']} {sorted(c12['flags'])} rows {c12['rows']}")
    near = audit([{"name": "old", "bars": 1000, "first": None, "last": None},
                  {"name": "young", "bars": 301, "first": None, "last": None},
                  {"name": "late", "bars": 300, "first": None, "last": None}], "0.7", "0.7", common_end=True)
    t("FIX names only units starting at or after the cut (index 699 keeps 1 in-sample bar under @700)",
      near["cut"] == 700 and near["fix_no_is"] == ["late"], f"cut {near['cut']}, named {near['fix_no_is']}")
    halves = {n: audit([{"name": "s", "bars": n, "first": None, "last": None}], "0.7", "0.7", common_end=True,
                       **wild)["k"] for n in (305, 315, 1005, 1015)}
    t("wild rounding at exact .5: half-to-even, so 305 and 1005 leak 1, 315 and 1015 are CLEAN",
      halves == {305: 1, 315: 0, 1005: 1, 1015: 0}, f"{halves}")
    # 0.7*330 = 230.99999999999997 in floating point: the engine's int() gives 230, round() gives 231
    s330 = audit([{"name": "s", "bars": 330, "first": None, "last": None}], "0.7", "0.7", common_end=True, **wild)
    t("wild rounding at 330 bars (0.7*330 = 230.999... in floats): pooled cut int() = 230, IS 231, LEAKS 1",
      s330["cut"] == 230 and s330["units"][0]["is_end"] == 231 and s330["k"] == 1, f"cut {s330['cut']}, k {s330['k']}")
    bs = audit([{"name": "big", "bars": 700, "first": None, "last": None},
                {"name": "small", "bars": 400, "first": None, "last": None}], "0.7", "0.7", common_end=True, **wild)
    t("wild rounding, big 700 / small 400: pooled cut int(489.999...) = 489, big LEAKS 1, small LEAKS 91",
      bs["cut"] == 489 and [p["leak"] for p in bs["units"]] == [1, 91], f"cut {bs['cut']}, "
      f"leaks {[p['leak'] for p in bs['units']]}")
    engine = [n for n in range(2, 3000) if audit([{"name": "s", "bars": n, "first": None, "last": None}], "0.7",
                                                 "0.7", common_end=True, **wild)["k"]
              != (1 if int(round(0.7 * n)) > int(0.7 * n) else 0)]
    t("wild rounding, single series 2-2999: leaks exactly when the engine's round(0.7n) > int(0.7n)", not engine,
      f"disagrees at {engine[:5]}")
    # skeptic round 2: a clean split engine must not get a proven HOLDOUT_LEAK from an inf no-trade default
    inf = float("inf")
    c13 = check({"exposure_is": 0.0, "trades_is": 0, "trades_oos": 47, "profit_factor_is": inf,
                 "profit_factor_oos": 0.15, "sharpe_is": 0.0, "sharpe_oos": -3})
    t("clean split engine, profit_factor_is = inf beside trades_is 0 (x/0 no-trade default): PASS, not HOLDOUT_LEAK",
      c13["verdict"] == "PASS" and not c13["flags"] and "profit_factor_is" in c13["notes"], f"{c13['verdict']}")
    c14 = check({"exposure_is": 0.0, "sortino_is": inf, "sharpe_is": 0.0, "sharpe_oos": -3, "trades_oos": 47})
    t("inf in-sample ratio with no in-sample trade count: SUSPECT NON_FINITE, UNASSESSED (never a proven leak)",
      c14["verdict"] == "UNASSESSED" and not c14["flags"] and c14["suspects"].get("sortino_is") == ["NON_FINITE"],
      f"{c14['verdict']} {c14['suspects']}")
    c15 = check({"exposure_is": 0.0, "trades": 47, "profit_factor": inf, "sharpe_is": 0, "sharpe_oos": -3})
    t("unsplit trades 47 beside an inf unsplit profit_factor: still HOLDOUT_LEAK on trades (inf does not hide it)",
      c15["verdict"] == "HOLDOUT_LEAK" and "trades" in c15["flags"] and "profit_factor" not in c15["flags"],
      f"{c15['verdict']} {sorted(c15['flags'])}")
    c16 = check({"exposure_is": 0.0, "trades_is": 0, "trades_oos": 47, "total_is": 1.0, "total_oos": 0.9,
                 "sharpe_is": 0.0, "sharpe_oos": -3})
    t("total_is = 1.0 (an equity multiple at no activity): SUSPECT, UNASSESSED, not a proven HOLDOUT_LEAK",
      c16["verdict"] == "UNASSESSED" and not c16["flags"] and "total_is" in c16["suspects"], f"{c16['verdict']}")
    c17 = check({"exposure_is": 0.0, "trades_is": 0, "trades_oos": 47, "total_is": 0.12, "sharpe_is": 0.0})
    t("total_is = 0.12 on the flat part (not 1.0): still HOLDOUT_LEAK", c17["verdict"] == "HOLDOUT_LEAK"
      and "total_is" in c17["flags"], f"{c17['verdict']}")
    c18 = check({"is": {"trades": 0, "exposure": 0.0, "sharpe": 0.0}, "oos": {"trades": 47, "exposure": 0.3,
                                                                           "sharpe": -3}})
    t("result nested by window {is: {...}, oos: {...}}, clean: PASS (in-sample exposure read from 'is')",
      c18["verdict"] == "PASS" and c18["records"] == 1, f"{c18['verdict']}, {c18['records']} record(s)")
    c19 = check({"is": {"trades": 47, "exposure": 0.0, "win_rate": 0.34}, "oos": {"trades": 47, "exposure": 0.3}})
    t("result nested by window, leaking: HOLDOUT_LEAK on trades_is and win_rate_is", c19["verdict"] == "HOLDOUT_LEAK"
      and set(c19["flags"]) == {"trades_is", "win_rate_is"}, f"{c19['verdict']} {sorted(c19['flags'])}")
    c20 = check({"exposure_is": 0.0, "trades": 47, "sharpe_is": 0, "sharpe_oos": -3, "equity": [1.0] * 5})
    t("an equity curve beside scalar metrics is a series, not 5 rows: 1 record, no '(in 5 of 5)'",
      c20["records"] == 1 and c20["verdict"] == "HOLDOUT_LEAK" and "of 5 records" not in check_report(c20),
      f"{c20['records']} record(s)")
    c21 = check({"grid": {"exposure_is": [0.0, 0.0], "trades": [0, 5], "equity": [1.0, 1.0, 1.0]}})
    t("a metric grid beside a curve of another length: rows from the metric columns only", c21["records"] == 2
      and c21["rows"].get("trades") == (1, 2), f"{c21['records']} records, rows {c21['rows']}")
    yr = (parse_rule("2023"), parse_rule("2023-06"), parse_rule("2023-01-01"))
    t("a bare year and a year-month are dates (2023 -> 2023-01-01, 2023-06 -> 2023-06-01)",
      yr[0] == yr[2] == ("time", 1672531200.0) and yr[1] == ("time", 1685577600.0), f"{yr}")
    # ---- skeptic round 3: each case below was red before its fix
    def cli(args: list[str]) -> tuple[int, str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rc = main(args)
        return rc, buf.getvalue()

    with tempfile.TemporaryDirectory() as tmp:
        log = os.path.join(tmp, "observatory_v4.txt")
        with open(log, "w") as f:
            f.write("POWER FIRST\n" + OBS38 + "\n")
        rc, txt = cli(["calendar", log, "--common-end"])
        t("a log with no split rule given (the v4 calendar-cut engine's): exit 2 asking for the rules, no LEAK",
          rc == 2 and "LEAK" not in txt and "--unit-split" in txt, f"exit {rc}")
        rc, txt = cli(["calendar", log, "--common-end", "--unit-split", "0.7", "--pooled-cut", "0.7"])
        last = txt.strip().splitlines()[-1]
        t("rules given: the VERDICT line names them (judged as given, not read from the engine)",
          rc == 1 and last.startswith("VERDICT: LEAK under the rules given") and "0.7 of each unit's own bars" in last,
          last[:80])
        rc, txt = cli(["calendar", log, "--common-end", "--unit-split", "@478", "--pooled-cut", "0.7"])
        t("the v4 engine's own rule (one calendar cut, @478): CLEAN, exit 0", rc == 0 and "VERDICT: CLEAN" in txt,
          f"exit {rc}")
    t("YYYYMMDD and a bare year are dates, as text or number; an epoch before 1990 is refused",
      parse_time("20150105") == parse_time(20150105) == parse_time("2015-01-05")
      and parse_time(2015) == parse_time("2015") == parse_time("2015-01-01")
      and all(_raises(parse_time, v) for v in (86400, "1500000", 20151305)), f"{parse_time('20150105')}")
    ymd = [{"name": "OLD", "bars": None, "first": parse_time("20150105"), "last": parse_time("20241230")},
           {"name": "YOUNG", "bars": None, "first": parse_time("20200106"), "last": parse_time("20241230")}]
    a_ymd = audit(ymd, "0.7", "0.7", step=86400)
    t("YYYYMMDD units at --step 1d: a real calendar (YOUNG leaks), not a 2-bar 1970 calendar called CLEAN",
      a_ymd["U"] > 3000 and a_ymd["verdict"] == "LEAK" and a_ymd["units"][1]["verdict"] == "LEAKS",
      f"U {a_ymd['U']}, {a_ymd['verdict']}")
    yrs = [{"name": "OLD", "bars": None, "first": parse_time("2015"), "last": parse_time("2024")},
           {"name": "YOUNG", "bars": None, "first": parse_time("2020"), "last": parse_time("2024")}]
    a_yr = audit(yrs, "0.7", "0.7", step=wk)
    t("bare-year units at --step 1w: a real calendar (YOUNG leaks), not a 1-bar calendar called CLEAN",
      a_yr["U"] > 400 and a_yr["verdict"] == "LEAK", f"U {a_yr['U']}, {a_yr['verdict']}")
    gap = audit([{"name": "OLD", "bars": None, "first": parse_time("2015-01-05"), "last": parse_time("2024-12-23")},
                 {"name": "YOUNG", "bars": 200, "first": parse_time("2020-01-06"), "last": parse_time("2024-12-23")}],
                "0.7", "0.7", step=wk)
    t("bars 200 but first..last spans 260 weeks (gaps or a wrong --step): YOUNG UNASSESSED, verdict UNASSESSED",
      gap["units"][1]["verdict"] == "UNASSESSED" and "spans 260" in gap["units"][1]["why"]
      and gap["verdict"] == "UNASSESSED", f"{gap['units'][1].get('why')}")
    one = audit([{"name": "OLD", "bars": None, "first": parse_time("2015-01-05"), "last": parse_time("2024-12-30")},
                 {"name": "TINY", "bars": None, "first": parse_time("2024-01-01"), "last": parse_time("2024-01-02")}],
                "0.7", "0.7", step=wk)
    t("a unit spanning 1 bar at --step (wrong step or times): UNASSESSED, not CLEAN",
      one["units"][1]["verdict"] == "UNASSESSED" and one["verdict"] == "UNASSESSED", f"{one['units'][1].get('why')}")
    late = audit(dated, "0.7", "2030-01-07", step=wk)
    t("a pooled cut after the calendar's end (no out-of-sample at all): UNASSESSED, not CLEAN",
      late["verdict"] == "UNASSESSED" and late["cut"] is None, f"{late['verdict']}")
    t("an epoch second as a rule (score.py's 1793232000) is a time; 20230605 is a date",
      parse_rule("1793232000") == ("time", 1793232000.0) and parse_rule("20230605") == parse_rule("2023-06-05"),
      f"{parse_rule('1793232000')}")
    ca = check({"exposure_is": 0, "exposure_oos": 0.31, "total_trades": 47, "sharpe_ratio_is": 1.4})
    t("only out-of-vocabulary metrics, one _is column moved on the flat part: UNASSESSED naming it, not PASS",
      ca["verdict"] == "UNASSESSED" and ca["unjudged"] == ["sharpe_ratio_is"] and "total_trades" in ca["notes"],
      f"{ca['verdict']} {ca['unjudged']}")
    cb = check({"exposure_is": 0, "exposure_oos": 0.31})
    t("a probe and out-of-sample movement but no selection metric at all: UNASSESSED, not a vacuous PASS",
      cb["verdict"] == "UNASSESSED" and not cb["judged"], f"{cb['verdict']}")
    cg = check({"exposure_is": 0, "exposure_oos": 0.31, "trades_is": 0, "trades_oos": 47, "sharpe_ratio_is": 1.4},
               ignore=("sharpe_ratio_is",))
    t("--ignore names an out-of-vocabulary _is column that is not a selection input: PASS on the judged trades_is",
      cg["verdict"] == "PASS" and cg["judged"] == ["trades_is"], f"{cg['verdict']}")
    ce = check({"trades": {"is": 0, "oos": 47}, "exposure": {"is": 0, "oos": 0.3}})
    cf = check({"trades": {"is": 47, "oos": 47}, "exposure": {"is": 0, "oos": 0.3}})
    t("metric-major nesting {trades: {is, oos}, exposure: {is, oos}}: PASS when clean, HOLDOUT_LEAK when leaking",
      ce["verdict"] == "PASS" and cf["verdict"] == "HOLDOUT_LEAK" and "trades_is" in cf["flags"],
      f"{ce['verdict']} / {cf['verdict']}")
    print(f"selftest {ok}/{total}")
    return 0 if ok == total else 1


# --------------------------------------------------------------------------------------------------------------- CLI

def _opt(argv: list[str], name: str, default=None):
    if name in argv:
        i = argv.index(name)
        if i + 1 >= len(argv):
            raise ValueError(f"{name} needs a value")
        return argv[i + 1]
    return default


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if "--selftest" in argv:
        return _selftest()
    mode, rest = argv[0], argv[1:]
    try:
        if mode == "calendar":
            if not rest or rest[0].startswith("--"):
                raise ValueError("calendar needs a UNITS file")
            missing = [o for o in ("--unit-split", "--pooled-cut") if o not in rest]
            if missing:
                # no default: a log does not record how its engine split each unit, and an assumed rule judges the
                # assumption, not the engine (a per-unit 0.7 default called a calendar-cut engine 37 of 38 LEAK)
                raise ValueError(f"calendar needs {' and '.join(missing)}: say how YOUR engine splits each unit and "
                                 f"where its pooled out-of-sample starts (e.g. --unit-split 0.7 for 70% of each "
                                 f"unit's own bars, --unit-split 2023-06-05 or @478 for one calendar cut); the "
                                 f"verdict judges the rules given, not the engine that wrote the log")
            res = audit(load_units(rest[0]), _opt(rest, "--unit-split"), _opt(rest, "--pooled-cut"),
                        step=parse_step(_opt(rest, "--step")), common_end="--common-end" in rest,
                        unit_round=_opt(rest, "--unit-round", "floor"),
                        pooled_round=_opt(rest, "--pooled-round", "floor"))
            if "--json" in rest:
                print(json.dumps({k: v for k, v in res.items() if k != "max"} | {
                    "max_unit": res["max"]["name"] if res.get("max") else None}, default=str, indent=1))
            else:
                print(report(res))
            return {"LEAK": 1, "CLEAN": 0}.get(res["verdict"], 3)
        if mode == "plant":
            out = _opt(rest, "--out")
            if not out:
                raise ValueError("plant needs --out FILE.csv")
            bars, split = int(_opt(rest, "--bars", "1000")), float(_opt(rest, "--split", "0.7"))
            n = write_plant(out, bars=bars, split=split, start=float(_opt(rest, "--start", "1577836800")),
                            step=parse_step(_opt(rest, "--step", "1h")))
            print(f"planted {out}: {n} bars, flat at 100 for the first {int(round(n * split))}, then 100 + 5 sin(i/3). "
                  f"Run your engine with the same in-sample share ({split}) and a rule that cannot fire on a constant "
                  f"price, then: check RESULT.json")
            return 0
        if mode == "check":
            if not rest or rest[0].startswith("--"):
                raise ValueError("check needs a RESULT.json")
            with open(rest[0]) as f:
                result = json.load(f)
            extra = tuple(rest[i + 1] for i, a in enumerate(rest) if a == "--metric" and i + 1 < len(rest))
            live = tuple(rest[i + 1] for i, a in enumerate(rest) if a == "--live" and i + 1 < len(rest))
            ignore = tuple(rest[i + 1] for i, a in enumerate(rest) if a == "--ignore" and i + 1 < len(rest))
            c = check(result, extra, live, ignore)
            print(check_report(c))
            return {"HOLDOUT_LEAK": 1, "PASS": 0}.get(c["verdict"], 3)
    except (ValueError, OSError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"unknown mode {mode!r}; use calendar, plant, check or --selftest", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
