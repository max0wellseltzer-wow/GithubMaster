"""x22 - what the x22 experiment presets measured, read from usage.txt alone (ticket 25, item 3).

    python -B <GithubMaster>/workshop/bench/x22GHM.py            # the table of every arm with rows, and the count without
    python -B <GithubMaster>/workshop/bench/x22GHM.py --selftest

Why: loadout/presets/experiments/x22/ holds 61 presets; no ticket read their rows. This prints one line per arm that
has rows: how many full runs it has (a run is one session through the sheet's phases 1 to 10; a session the bench
split into two processes is joined), how many runs were right, the median and range of a run's list cost, the same
against the base preset (lean-long) on the same sheet and model, the paired sign test from benchGHM.paired, and the
verdict. A verdict is RESULT only when both sides have at least 3 runs and the ranges do not touch (the rule in the
2026-11-24 contest); otherwise LEAD. Bare is compared when a bare row exists on the same sheet and model; none did.

What it reads: usage.txt (rows of arms named x22*), the presets' own step lists (to show what the cheapest arms
have in common), and benchGHM.paired for the sign test. It writes nothing.

Cost every session: none. It reads one file and runs no model.
"""

from __future__ import annotations

import collections
import json
import re
import runpy
import statistics
import sys
import types
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rowsGHM  # noqa: E402  the append-only logs, one file per row
from receiptsGHM import void_row  # noqa: E402  why a row can decide nothing

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
USAGE = HERE / "usage.txt"
BASE = "lean-long"


def api_cut(run: list[dict]) -> bool:
    """The API or a spending cap ended this session: no verdict on its arm. Dropping only the rows that failed is not enough: on
    2027-01-01 the API key ran out of credit in step 14 of two 15-step sessions, and their first 13 read as two whole losses."""
    return any(r.get("stop") == "api_error" or r.get("error") for r in run)


def usage_file_rows(path: Path = USAGE) -> list[dict]:
    """The log's rows that can decide something: no void row, no step of a session the API cut short. One arm of one sheet at
    a time, so sessions of two arms that end together are not taken for each other's steps."""
    rows, groups = [json.loads(line) for line in rowsGHM.lines(path) if line.strip()], {}
    for n, r in enumerate(rows):
        if r.get("phase"):
            groups.setdefault((r.get("arm"), r.get("sheet"), r.get("model")), []).append({**r, "_n": n})
    cut = {r["_n"] for group in groups.values() for run in runs_of(group) if api_cut(run) for r in run}
    return [r for n, r in enumerate(rows) if n not in cut and r.get("stop") != "api_error" and not r.get("error") and not void_row(r)]


def runs_of(rows: list[dict]) -> list[list[dict]]:
    """A run is a list of rows in phase order, starting at phase 1. A row whose phase does not go up starts a new run:
    the bench split one session into two processes (their timestamps are one second apart). Runs started side by side
    share one timestamp, so their rows come mixed: each row goes to the oldest run of that moment that waits for its
    phase. Until 2026-12-25 such runs were cut in pieces and each piece counted as a cheap whole run (spark-long on
    the headroom exam: 26 "runs" at $0.07). Which run of the moment a row lands in may be wrong; how many runs there
    are, and what they cost together, is not."""
    ordered = sorted(rows, key=lambda r: (r["t"], r.get("phase") or 0))
    runs = []
    for row in ordered:
        phase = row.get("phase") or 0
        beside = [run for run in runs if run[-1]["t"] == row["t"] and phase and run[-1].get("phase") == phase - 1]
        if beside:
            beside[0].append(row)
        elif runs and phase > (runs[-1][-1].get("phase") or 0):
            runs[-1].append(row)
        else:
            runs.append([row])
    return runs


def run_cost(run: list[dict]) -> float:
    return sum(float(r.get("cost_list_usd") or 0) for r in run)


def run_right(run: list[dict]) -> bool:
    return all(r.get("verdict") == "RIGHT" for r in run)


def presets_named(name: str) -> dict | None:
    """The preset JSON called `name` under loadout/presets/ (the first one found), or None."""
    for path in sorted((REPO / "loadout" / "presets").rglob(f"{name}.json")):
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def preset_steps(name: str) -> set[str]:
    preset = presets_named(name) or {}
    return {str(step).split()[0] for step in preset.get("pieces") or []}


def x22_sheet(rows: list[dict]) -> str:
    """The sheet the most x22 rows ran on."""
    count = collections.Counter(r.get("sheet") for r in rows if str(r.get("arm", "")).startswith("x22"))
    return count.most_common(1)[0][0]


def table(rows: list[dict], bench) -> tuple[list[str], dict]:
    sheet = x22_sheet(rows)
    on_sheet = [r for r in rows if r.get("sheet") == sheet]
    model = collections.Counter(r.get("model") for r in on_sheet if str(r.get("arm", "")).startswith("x22")).most_common(1)[0][0]
    by_arm = collections.defaultdict(list)
    for r in on_sheet:
        if r.get("model") == model:
            by_arm[r["arm"]].append(r)
    arms = {arm: runs_of(v) for arm, v in by_arm.items()}
    base_runs = arms.get(BASE, [])
    base_costs = [run_cost(run) for run in base_runs]
    base_med = statistics.median(base_costs) if base_costs else None
    bare = arms.get("bare")
    bare_text = "no bare row on this sheet and model" if not bare else ""
    lines = [f"sheet `{sheet}`, model {model}; base = {BASE} ({len(base_runs)} runs, median ${base_med:.4f}, range "
             f"${min(base_costs):.4f}-${max(base_costs):.4f}); {bare_text or 'bare is on this sheet'}",
             "",
             "| arm | runs | right | median run $ | range $ | vs base median | paired vs base (sign test) | verdict |",
             "|---|---|---|---|---|---|---|---|"]
    summary = {}
    for arm in sorted(arms, key=lambda a: statistics.median(run_cost(x) for x in arms[a])):
        if not arm.startswith("x22") and arm != BASE:
            continue
        costs = [run_cost(run) for run in arms[arm]]
        right = sum(run_right(run) for run in arms[arm])
        med = statistics.median(costs)
        rng = (min(costs), max(costs))
        vs = "" if base_med is None else f"{(med / base_med - 1) * 100:+.0f}%"
        paired_line = bench.paired(arm, BASE, model=model, sheet=sheet)
        p_value = re.search(r"sign test p = ([0-9.]+)", paired_line[0]) if paired_line else None
        sign = (f"{paired_line[0].split('|')[0].strip()}, p = {p_value.group(1)}" if p_value else "none")
        base_ranges_touch = base_costs and not (rng[1] < min(base_costs) or rng[0] > max(base_costs))
        if len(arms[arm]) >= 3 and len(base_runs) >= 3 and not base_ranges_touch:
            verdict = "RESULT"
        else:
            verdict = "LEAD (too few runs or ranges touch)" if arm != BASE else "base"
        summary[arm] = {"runs": len(arms[arm]), "median": med, "steps": preset_steps(arm)}
        lines.append(f"| {arm} | {len(arms[arm])} | {right}/{len(arms[arm])} | {med:.4f} | {rng[0]:.4f}-{rng[1]:.4f} | "
                     f"{vs} | {sign} | {verdict} |")
    lines.append("")
    if bare:
        lines.append("bare rows on this sheet: " + str(len(bare)))
    return lines, summary


def cheapest_in_common(summary: dict, count: int = 5) -> list[str]:
    """The `count` cheapest arms by median run cost, and the preset steps they all share and each one's own."""
    ranked = sorted(summary.items(), key=lambda pair: pair[1]["median"])[:count]
    names = [name for name, _ in ranked]
    common = set.intersection(*(summary[name]["steps"] for name in names)) if names else set()
    out = [f"the {count} cheapest by median run cost: " + ", ".join(f"{n} (${summary[n]['median']:.4f})" for n in names),
           "steps all five share: " + (", ".join(sorted(common)) or "none")]
    for name in names:
        own = sorted(summary[name]["steps"] - common)
        out.append(f"  {name}: its own steps against the five's shared set: {', '.join(own) or 'none'}")
    return out


def main() -> int:
    bench = types.SimpleNamespace(**runpy.run_path(str(HERE / "benchGHM.py"), run_name="benchGHM"))
    rows = usage_file_rows()
    lines, summary = table(rows, bench)
    print("\n".join(lines))
    print()
    print("\n".join(cheapest_in_common({k: v for k, v in summary.items() if k != BASE})))
    print()
    presets = sorted(p.stem for p in (REPO / "loadout" / "presets" / "experiments" / "x22").glob("*.json"))
    with_rows = sorted(a for a in {r.get("arm") for r in rows} if a in presets)
    print(f"x22 presets: {len(presets)}; with a row in usage.txt: {len(with_rows)}; with none: {len(presets) - len(with_rows)}")
    print("without a row: " + ", ".join(p for p in presets if p not in with_rows))
    return 0


def selftest() -> int:
    """Can fail: a run split across two processes must join; a split that goes back to phase 1 must start a new run."""
    failed = []

    def check(label, ok):
        print(("ok   " if ok else "FAIL ") + label)
        if not ok:
            failed.append(label)

    def row(phase, t, cost, verdict="RIGHT"):
        return {"arm": "a", "phase": phase, "t": t, "cost_list_usd": cost, "verdict": verdict}

    one = [row(p, "2026-11-25T05:00:00", 0.1) for p in range(1, 11)]
    check("ten phases in order make one run", len(runs_of(one)) == 1)
    mixed = [{"t": "2026-12-13T08:00:00", "phase": n, "of": k} for k in range(3) for n in range(1, 7)]
    check("three runs started side by side are three whole runs", [len(run) for run in runs_of(mixed)] == [6, 6, 6])
    two = [row(p, "2026-11-25T05:00:00", 0.1) for p in range(1, 3)] + [row(p, "2026-11-25T05:00:01", 0.1) for p in range(3, 11)]
    check("a session split after phase 2 into a second process joins into one run", len(runs_of(two)) == 1)
    twice = one + [row(p, "2026-11-25T06:00:00", 0.1) for p in range(1, 11)]
    check("a second pass from phase 1 is a second run", len(runs_of(twice)) == 2)
    check("run cost is the sum of its rows", abs(run_cost(one) - 1.0) < 1e-9)
    check("a run with one wrong row is not right", not run_right(one[:9] + [row(10, "2026-11-25T05:00:00", 0.1, "WRONG")]))
    check("the sheet is the one the most x22 rows ran on",
          x22_sheet([{"arm": "x22-a", "sheet": "s1"}, {"arm": "x22-b", "sheet": "s1"}, {"arm": "x22-c", "sheet": "s2"}]) == "s1")
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / "usage.txt"
        log.write_text(json.dumps(row(1, "t", 0.1)) + "\n" + json.dumps({**row(1, "t", 0.0, "WRONG"), "stop": "api_error"}) + "\n"
                       + json.dumps({**row(1, "t", 0.1, "WRONG"), "escaped": 2}) + "\n", encoding="utf-8")
        check("an api_error or a void row is not loaded", [r["verdict"] for r in usage_file_rows(log)] == ["RIGHT"])
        ended = [{**row(n, "2027-01-01T04:40:52", 0.1), **({"stop": "api_error"} if n == 3 else {})} for n in (1, 2, 3)]
        whole = [row(n, "2027-01-01T05:10:00", 0.2) for n in (1, 2, 3)]
        log.write_text("".join(json.dumps(r) + "\n" for r in ended + whole), encoding="utf-8")
        check("of a session the API cut short no step is loaded", usage_file_rows(log) == whole)
    print("x22 selftest: " + ("ALL OK" if not failed else f"{len(failed)} FAILED: " + "; ".join(failed)))
    return 0 if not failed else 1


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    sys.exit(main())
