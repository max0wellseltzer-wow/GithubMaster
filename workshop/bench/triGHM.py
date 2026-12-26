"""triGHM - the bench ledger (usage.txt) through Deck's `tri`: each preset against bare, measured three ways.

    python -B workshop/bench/triGHM.py [--control bare] [--treat ARM]... [--min-cells 5] [--metric M[:higher]]...
    python -B workshop/bench/triGHM.py --plan [--control bare] [--effect 0.2]     runs per arm the next round needs
    python -B workshop/bench/triGHM.py --selftest

A gap between two arms can be a real saving or the drift two identical arms show by chance. Deck's `tri`
(deck/tri.py) measures one effect three ways and says where they disagree:
    mean   treat against control, mean against mean, bootstrap 95% interval
    rank   Hodges-Lehmann shift with a permutation test: one wild run cannot carry it
    null   the A/A floor: control runs split at random again and again; the real gap must sit outside 95% of those
Three alike is a verdict (BETTER, WORSE, NOISE); otherwise SPLIT. Runs are compared only within one cell
(model | sheet | question), so the gap between questions is not counted as noise. usage.txt has no null-twin arm,
so the floor comes from the control's own repeats (Deck calls that the weaker floor).

What it adds to `benchGHM.py --odds` and `--rent` (does a preset beat bare?) and creditGHM (which piece inside it):
the A/A floor and the rank way beside the mean, so a gap is called only when three independent ways agree.

Why here and not a copy: one build (workshop/maps/DEEPER.md, "No second copy"). Deck owns the statistics; this file
shapes GHM's rows for it and reads its JSON. Deck is found the way asks.py finds it (asks.find_deck): GHM_DECK,
`deck` on PATH, else `python -m deck` in DECK_SRC or a deck folder beside this repo. Not found: one line, exit 0.
Bred 2026-12-18 in the Deck x GHM cross-pollination (workshop/research/2026-12-18_deck-graft/): six library skills
reached deck/tri.py on their own. Writes nothing but one temp file. No model, no tokens.
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
USAGE = ROOT / "workshop" / "bench" / "usage.txt"
sys.path.insert(0, str(ROOT / "workshop" / "vaults" / "sessions"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rowsGHM  # noqa: E402  the log is a folder of rows (usage.d/); reading usage.txt itself failed until 2026-12-25
METRICS = ["cost_list_usd", "turns", "right:higher"]


def tagged(path: Path) -> list[dict]:
    """usage.txt rows that name an arm, each given `cell` (model|sheet|q) and `right` (verdict RIGHT)."""
    out = []
    for text in rowsGHM.lines(path):
        try:
            r = json.loads(text)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("arm") and r.get("stop") != "api_error":   # a run the API killed is no verdict (armsGHM.load)
            r["cell"] = f"{r.get('model')}|{r.get('sheet')}|{r.get('q')}"
            r["right"] = r.get("verdict") == "RIGHT"
            out.append(r)
    return out


def arms_beside(rows: list[dict], control: str, min_cells: int) -> list[tuple[str, int]]:
    """[(arm, cells it shares with control)] for arms sharing at least min_cells, most shared first."""
    cells = collections.defaultdict(set)
    for r in rows:
        cells[r["cell"]].add(str(r["arm"]))
    count = collections.Counter(a for arms in cells.values() if control in arms for a in arms - {control})
    return [(a, n) for a, n in sorted(count.items(), key=lambda kv: (-kv[1], kv[0])) if n >= min_cells]


def table_line(r: dict) -> str:
    """One row of the table from one `deck tri --json` result."""
    if r.get("verdict") == "TOO FEW":
        return f"{r['treat']:<16} {r['metric']:<14} TOO FEW  ({r.get('why', '')})"
    calls = "/".join(r["ways"][k]["call"][0] for k in ("mean", "rank", "null"))
    return (f"{r['treat']:<16} {r['metric']:<14} {r['verdict']:<7} {calls:<6} "
            f"{r['treat_mean']:>9.4g} vs {r['control_mean']:<9.4g} cells {r['strata']:>3}  n {r['n_treat']}/{r['n_control']}")


def deck_or_none():
    import asks
    found = asks.find_deck()
    return (found if found[0] else None), asks


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--control", default="bare")
    ap.add_argument("--treat", action="append", default=[])
    ap.add_argument("--min-cells", type=int, default=5)
    ap.add_argument("--metric", action="append", default=[])
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--effect", default="0.2")
    ap.add_argument("--usage", type=Path, default=USAGE)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    deck, asks = deck_or_none()
    if not deck:
        print("triGHM: Deck not found (GHM_DECK, `deck` on PATH, DECK_SRC, or ../deck); nothing measured")
        return 0
    rows = tagged(a.usage)
    treats = [(t, 0) for t in a.treat] or arms_beside(rows, a.control, a.min_cells)
    flags = [x for m in (a.metric or METRICS) for x in ("--metric", m)]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "rows.jsonl"
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        if a.plan:
            print(asks.deck_run(deck, "tri", str(path), "--plan", "--control", a.control, "--by", "cell",
                                "--effect", a.effect, *flags).rstrip())
            return 0
        print(f"TRI {len(rows)} rows, control {a.control}, within cell (model|sheet|q); calls = mean/rank/null")
        for treat, _ in treats:
            got = json.loads(asks.deck_run(deck, "tri", str(path), "--treat", treat, "--control", a.control,
                                           "--by", "cell", *flags, "--json"))
            for r in got if isinstance(got, list) else [got]:
                print(table_line(r))
    return 0


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        usage = Path(tmp) / "usage.txt"
        fake = []
        for i in range(12):
            for q in ("a", "b"):
                fake.append({"arm": "bare", "model": "m", "sheet": "s", "q": q, "verdict": "RIGHT",
                             "cost_list_usd": 1.0 + (i % 3) * 0.01, "turns": 10 + i % 2})
                fake.append({"arm": "lean", "model": "m", "sheet": "s", "q": q, "verdict": "RIGHT",
                             "cost_list_usd": 0.5 + (i % 3) * 0.01, "turns": 5 + i % 2})
        fake.append({"arm": "bare", "model": "m", "sheet": "s", "q": "a", "verdict": "WRONG", "cost_list_usd": 0.0,
                     "stop": "api_error"})      # an api_error row must not be counted (48 below)
        usage.write_text("\n".join(json.dumps(r) for r in fake) + "\nnot json\n", encoding="utf-8")
        rows = tagged(usage)
        bad += [f"rows {len(rows)}"] * (len(rows) != 48)
        bad += [f"cell {rows[0]['cell']}"] * (rows[0]["cell"] != "m|s|a")
        bad += [f"beside {arms_beside(rows, 'bare', 2)}"] * (arms_beside(rows, "bare", 2) != [("lean", 2)])
        bad += ["min-cells"] * (arms_beside(rows, "bare", 3) != [])
        sample = {"treat": "lean", "metric": "turns", "verdict": "BETTER", "treat_mean": 5.5, "control_mean": 10.5,
                  "strata": 2, "n_treat": 24, "n_control": 24,
                  "ways": {k: {"call": "BETTER"} for k in ("mean", "rank", "null")}}
        bad += [f"table {table_line(sample)!r}"] * ("BETTER  B/B/B" not in table_line(sample))
        if os.environ.get("TRIGHM_DECK_TEST") == "1" and deck_or_none()[0]:   # live Deck call: Deck may be absent
            import contextlib
            import io
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                main(["--usage", str(usage), "--metric", "turns", "--min-cells", "2"])
            bad += [f"live {out.getvalue()!r}"] * ("lean             turns          BETTER" not in out.getvalue())
    print("triGHM selftest: " + ("ok" if not bad else "FAILED " + "; ".join(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as fault:
        if type(fault).__name__ != "DeckFault":      # asks.DeckFault: a `deck` on PATH that cannot run; its last words say why
            raise
        print(f"triGHM: {str(fault).split(': Traceback')[0]} ({str(fault).rsplit('  ', 1)[-1][-90:]}); nothing measured")
        sys.exit(2)
