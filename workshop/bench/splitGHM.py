"""split - where an arm's dollars go, turn by turn and token kind by token kind, read from usage.txt alone (ticket 47).

    python -B workshop/bench/splitGHM.py --sheet "long-cloud-exam.toml e421333d6a2b" --model sonnet --repo f-proof --day 2026-12-04
    python -B workshop/bench/splitGHM.py ... --gap lean-long lean-bone     # A minus B, per turn and kind, and whether the runs part
    python -B workshop/bench/splitGHM.py ... --tokens                      # thousands of tokens in place of dollars
    python -B workshop/bench/splitGHM.py --selftest

What it prints: for every arm with rows of one sheet label and one model (narrowed by a repo path ending and a day when
given), one table: a row per turn (the sheet's phase: one usage row each), a column per token kind (input, cache
write, cache read, output) and the turn's whole cost, each cell the mean over the arm's runs with the range [min-max].
A last column counts the runs that compacted in that turn. Under it the run total, and the largest gap between a row's
own cost_list_usd and the price of its tokens (a receipt that the split adds up; it should be 0.0000).
With --gap A B: the mean of A minus the mean of B in every cell, the run totals of both, and per turn whether every run
of A cost more than every run of B (PARTS) or the ranges touch (overlap).

Why: ticket 43 found lean-long dearer than lean-bone on the same long task ($0.810 against $0.720 a run, sonnet, 5 runs
each) and no tool said where. receiptsGHM, x22GHM, atlasGHM and armsGHM read whole runs; none splits a run by turn and
token kind. It reuses x22GHM.runs_of (rows into runs) and budget.bill's own price table and cost() (dollars by kind), so a
price changes in one place.
What it reads: usage.txt, and loadout/kits/limit/budget/budget.bill/{bill.py,prices.json}. It writes nothing.
Cost every session: none. It runs only when asked, reads three files and starts no model.
Quality floor (written before the code): on a planted sheet with a known gap in one turn and one kind, the gap is found
there and nowhere else; the cells of a run add up to its rows' cost_list_usd; rows of another repo, day, model or
sheet never enter; a row whose model the table cannot price stops the tool rather than being priced at zero.
Measured: the 250 rows of ticket 43 (2026-12-04, f-proof): every row's price equals its cost_list_usd (ticket 47).
Not measured: rows with helpers (helpers_usd) or more than one model in a row are refused, not split (the selftest
plants one of each; ticket 43's rows hold neither).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
BILL = REPO / "loadout" / "kits" / "limit" / "budget" / "budget.bill"
sys.path.insert(0, str(HERE))
import x22GHM  # noqa: E402  (runs_of: rows into runs, one place)

SPEC = importlib.util.spec_from_file_location("bill", BILL / "bill.py")
bill = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bill)
PRICES = json.loads((BILL / "prices.json").read_text(encoding="utf-8"))
COLUMNS = ("input", "cache_write", "cache_read", "output")


def kind_dollars(row: dict, prices: dict = PRICES) -> dict:
    """One usage row as dollars by kind (COLUMNS), the two cache-write lifetimes priced apart then added.
    A row of several models, of helpers, or of a model the table has no line for stops the tool."""
    models = list(row.get("models") or {})
    if len(models) != 1 or row.get("helpers_usd"):
        raise SystemExit(f"REFUSED: a row of {models or 'no model'} with helpers {row.get('helpers_usd')}: not split")
    long_write = int(row.get("cache_write_1h") or 0)
    one = {"model": models[0], "input": int(row["in"]), "output": int(row["out"]), "cache_read": int(row["cache_read"]),
           "cache_write_5m": int(row["cache_write"]) - long_write, "cache_write_1h": long_write}
    got = bill.cost(prices, one)
    if got is None:
        raise SystemExit(f"REFUSED: no price for {models[0]} in prices.json")
    return {"input": got["input"], "cache_write": got["cache_write_5m"] + got["cache_write_1h"],
            "cache_read": got["cache_read"], "output": got["output"]}


def kind_tokens(row: dict) -> dict:
    """The same four kinds as tokens."""
    return {"input": row["in"], "cache_write": row["cache_write"], "cache_read": row["cache_read"], "output": row["out"]}


def pick_rows(rows: list[dict], sheet: str, model: str, repo: str = "", day: str = "") -> list[dict]:
    """Rows of one sheet label and model; a repo path that ends with `repo`, a timestamp that starts with `day`."""
    return [r for r in rows if r.get("sheet") == sheet and r.get("model") == model and r.get("phase")
            and str(r.get("repo", "")).rstrip("/").endswith(repo) and str(r.get("t", "")).startswith(day)]


def split_grid(rows: list[dict], tokens: bool = False) -> dict:
    """arm -> {"runs": [ {phase: {kind: value, "total": value, "compacted": bool}} ], "drift": largest |price - row|}."""
    out = {}
    for arm in sorted({r["arm"] for r in rows}):
        runs, drift = [], 0.0
        for run in x22GHM.runs_of([r for r in rows if r["arm"] == arm]):
            cells = {}
            for row in run:
                money = kind_dollars(row)
                drift = max(drift, abs(sum(money.values()) - float(row["cost_list_usd"])))
                cell = kind_tokens(row) if tokens else money
                cells[row["phase"]] = {**cell, "total": sum(cell.values()), "compacted": bool(row.get("compactions"))}
            runs.append(cells)
        out[arm] = {"runs": runs, "drift": drift}
    return out


def turn_values(runs: list[dict], phase, kind: str) -> list[float]:
    """One cell's value in every run (a run without that turn counts 0); phase None is the run total."""
    if phase is None:
        return [sum(c[kind] for c in run.values()) for run in runs]
    return [run[phase][kind] if phase in run else 0.0 for run in runs]


def phases_of(grid: dict) -> list:
    return sorted({p for arm in grid.values() for run in arm["runs"] for p in run})


def split_lines(grid: dict, tokens: bool = False) -> list[str]:
    scale, unit = (1e-3, "k tokens") if tokens else (1.0, "$")
    fmt = (lambda v: f"{v * scale:,.1f}") if tokens else (lambda v: f"{v:.3f}")
    lines = []
    for arm, held in grid.items():
        runs = held["runs"]
        lines += [f"## {arm}: {len(runs)} runs, {unit}, mean [min-max] over the runs", "",
                  "| turn | " + " | ".join(COLUMNS) + " | turn total | compacted |", "|---" * (len(COLUMNS) + 3) + "|"]
        for phase in phases_of(grid) + [None]:
            cells = []
            for kind in COLUMNS + ("total",):
                vals = turn_values(runs, phase, kind)
                cells.append(f"{fmt(statistics.mean(vals))} [{fmt(min(vals))}-{fmt(max(vals))}]")
            done = "" if phase is None else str(sum(1 for run in runs if run.get(phase, {}).get("compacted")))
            lines.append(f"| {'run' if phase is None else phase} | " + " | ".join(cells) + f" | {done} |")
        lines += ["", f"largest |price of tokens - cost_list_usd| on a row: {held['drift']:.4f}", ""]
    return lines


def split_gap(grid: dict, a: str, b: str) -> list[dict]:
    """Per turn (and the run, phase None): mean of A minus mean of B in every kind, and whether the runs part."""
    out = []
    for phase in phases_of(grid) + [None]:
        line = {"turn": "run" if phase is None else phase}
        for kind in COLUMNS + ("total",):
            va, vb = turn_values(grid[a]["runs"], phase, kind), turn_values(grid[b]["runs"], phase, kind)
            line[kind] = statistics.mean(va) - statistics.mean(vb)
            if kind == "total":
                line["parts"] = "PARTS" if min(va) > max(vb) else ("PARTS (cheaper)" if max(va) < min(vb) else "overlap")
        out.append(line)
    return out


def gap_lines(gap: list[dict], a: str, b: str, tokens: bool = False) -> list[str]:
    fmt = (lambda v: f"{v / 1000:+,.1f}") if tokens else (lambda v: f"{v:+.3f}")
    lines = [f"## {a} minus {b} (means; {'k tokens' if tokens else '$'})", "",
             "| turn | " + " | ".join(COLUMNS) + " | turn total | runs |", "|---" * (len(COLUMNS) + 3) + "|"]
    for line in gap:
        lines.append(f"| {line['turn']} | " + " | ".join(fmt(line[k]) for k in COLUMNS + ("total",)) + f" | {line['parts']} |")
    return lines


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sheet", required=True, help="the sheet label as usage.txt writes it (name and hash)")
    ap.add_argument("--model", required=True)
    ap.add_argument("--repo", default="", help="keep rows whose repo path ends with this")
    ap.add_argument("--day", default="", help="keep rows whose timestamp starts with this (2026-12-04)")
    ap.add_argument("--arms", default="", help="comma list; all arms when empty")
    ap.add_argument("--gap", nargs=2, metavar=("A", "B"))
    ap.add_argument("--tokens", action="store_true")
    a = ap.parse_args(argv)
    rows = pick_rows(x22GHM.usage_file_rows(), a.sheet, a.model, a.repo, a.day)
    if a.arms:
        rows = [r for r in rows if r["arm"] in a.arms.split(",")]
    if not rows:
        print("no rows match")
        return 1
    grid = split_grid(rows, a.tokens)
    print("\n".join(split_lines(grid, a.tokens)))
    if a.gap:
        missing = [arm for arm in a.gap if arm not in grid]
        if missing:
            print("no rows for " + ", ".join(missing))
            return 1
        print("\n".join(gap_lines(split_gap(grid, *a.gap), *a.gap, a.tokens)))
    return 0


def selftest() -> int:
    """Can fail: a planted gap must be found in its turn and kind only; prices must add up; foreign rows stay out."""
    failed = []

    def check(label, ok):
        print(("ok   " if ok else "FAIL ") + label)
        if not ok:
            failed.append(label)

    model = "claude-sonnet-5-5"
    rate = PRICES["models"][model]

    def row(arm, phase, t, out=1000, write_1h=2000, repo="/x/f-proof", day="2026-12-04", sheet="s", mdl="sonnet"):
        cost = (10 * rate["in"] + out * rate["out"] + 50000 * rate["read"]
                + write_1h * rate["in"] * PRICES["write_1h_times_input"] + 300 * rate["in"] * PRICES["write_5m_times_input"]) / 1e6
        return {"arm": arm, "phase": phase, "t": f"{day}T{t}", "repo": repo, "sheet": sheet, "model": mdl,
                "models": {model: cost}, "in": 10, "out": out, "cache_read": 50000, "cache_write": write_1h + 300,
                "cache_write_1h": write_1h, "cost_list_usd": cost, "compactions": 1 if (arm, phase, t) == ("a", 2, "07:00:00") else 0}

    # A's output: turn 1 900/1000/1400 (a small gap that overlaps B's 1000), turn 2 5000/5000/6800 (mean 5600 is not
    # the median 5000, so a median in place of the mean is caught); B is 1000 in both turns.
    rows, out1, out2 = [], {"07": 900, "08": 1000, "09": 1400}, {"07": 5000, "08": 5000, "09": 6800}
    for t in ("07:00:00", "08:00:00", "09:00:00"):
        rows += [row("a", 1, t, out=out1[t[:2]]), row("a", 2, t, out=out2[t[:2]]), row("b", 1, t.replace(":00:", ":30:")),
                 row("b", 2, t.replace(":00:", ":30:"))]
    foreign = [row("a", 1, "10:00:00", repo="/x/other"), row("a", 1, "10:00:00", day="2026-12-03"),
               row("a", 1, "10:00:00", sheet="s2"), row("a", 1, "10:00:00", mdl="haiku"),
               {**row("a", 1, "10:00:00"), "phase": None}]
    kept = pick_rows(rows + foreign, "s", "sonnet", "f-proof", "2026-12-04")
    check("rows of another repo, day, sheet or model, or with no phase, stay out", len(kept) == len(rows))
    grid = split_grid(kept)
    check("three runs an arm, two turns a run", [len(grid[x]["runs"]) for x in "ab"] == [3, 3]
          and all(sorted(run) == [1, 2] for x in "ab" for run in grid[x]["runs"]))
    check("the price of every row's tokens is its cost_list_usd", max(grid[x]["drift"] for x in "ab") < 1e-12)
    off = split_grid([{**rows[0], "cost_list_usd": rows[0]["cost_list_usd"] + 0.01}] + rows[1:])
    check("a row whose cost_list_usd is off by 0.01 shows as drift 0.01", abs(off["a"]["drift"] - 0.01) < 1e-9)
    check("the cache write is both lifetimes, each at its own price",
          abs(kind_dollars(rows[0])["cache_write"] - (2000 * rate["in"] * 2.0 + 300 * rate["in"] * 1.25) / 1e6) < 1e-12)
    gap = {line["turn"]: line for line in split_gap(grid, "a", "b")}
    want1 = (statistics.mean(out1.values()) - 1000) * rate["out"] / 1e6
    want2 = (statistics.mean(out2.values()) - 1000) * rate["out"] / 1e6
    check("the planted gaps are found in turn 1 and turn 2, output, as means",
          abs(gap[1]["output"] - want1) < 1e-12 and abs(gap[2]["output"] - want2) < 1e-12)
    check("and nowhere else", all(abs(gap[p][k]) < 1e-12 for p in (1, 2) for k in COLUMNS if k != "output"))
    check("a turn where every run of A costs more parts", gap[2]["parts"] == "PARTS" and gap[1]["parts"] == "overlap")
    back = {line["turn"]: line for line in split_gap(grid, "b", "a")}
    check("a turn where every run of A costs less parts the other way", back[2]["parts"] == "PARTS (cheaper)"
          and back[1]["parts"] == "overlap")
    check("the run line holds the whole gap, every turn", abs(gap["run"]["total"] - want1 - want2) < 1e-12)
    short = [{1: {kind: 1.0 for kind in COLUMNS}, 2: {kind: 3.0 for kind in COLUMNS}}, {1: {kind: 1.0 for kind in COLUMNS}}]
    check("a run missing a turn counts 0 there", turn_values(short, 2, "output") == [3.0, 0.0])
    for label, bad in (("helpers", {**rows[0], "helpers_usd": 0.5}),
                       ("two models", {**rows[0], "models": {model: 0.1, "claude-haiku-4-5": 0.1}})):
        try:
            kind_dollars(bad)
            check(f"a row with {label} is refused", False)
        except SystemExit:
            check(f"a row with {label} is refused", True)
    flat = {kind: 0.0 for kind in COLUMNS}
    mixed = {"a": {"runs": [{1: {**flat, "output": 1.0, "total": 1.0}}, {1: {**flat, "output": 5.0, "total": 5.0}}]},
             "b": {"runs": [{1: {**flat, "output": 2.0, "total": 2.0}}, {1: {**flat, "output": 2.0, "total": 2.0}}]}}
    check("a dearer mean whose runs overlap does not part", split_gap(mixed, "a", "b")[0]["parts"] == "overlap")
    tied = {"a": mixed["b"], "b": mixed["b"]}
    check("runs that tie do not part", split_gap(tied, "a", "b")[0]["parts"] == "overlap")
    check("the compacted run is counted in its turn", any("| 2 |" in l and l.rstrip().endswith("| 1 |")
                                                          for l in split_lines({"a": grid["a"]})))
    tok = split_grid(kept, tokens=True)
    check("--tokens counts tokens", tok["a"]["runs"][0][1]["cache_write"] == 2300 and tok["a"]["runs"][0][1]["output"] == 900)
    try:
        kind_dollars({**rows[0], "models": {"claude-unknown-9": 1.0}})
        check("a model with no price stops the tool", False)
    except SystemExit:
        check("a model with no price stops the tool", True)
    print("split selftest: " + ("ALL OK" if not failed else f"{len(failed)} FAILED: " + "; ".join(failed)))
    return 0 if not failed else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    sys.exit(main(sys.argv[1:]))
