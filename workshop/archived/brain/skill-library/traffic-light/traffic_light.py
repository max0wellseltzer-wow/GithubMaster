"""traffic-light - colour items red, amber or green by rule and write an HTML board (backs traffic-light).

    python traffic_light.py --selftest
    python traffic_light.py <items.json|table.csv> [--opt rules="sharpe>=1:green;drawdown>0.3:red"] [--opt out=board.html] [--json]
Rules: `column op value:colour` joined by ';' (op one of >= <= > < ==). An item takes the WORST colour among the rules
it matches (red > amber > green); an item no rule matches is amber. Without rules, each numeric column is split into
terciles with its direction guessed from the name (drawdown, turnover, cost, loss, error, latency, slippage, vol,
age, fail = lower is better): best third green, middle amber, worst third red; the item takes the mean cell
colour (0 green, 1 amber, 2 red; < 0.67 green, < 1.34 amber, else red), so one bad column alone does not paint it red.
The board is a self-contained HTML table (one row per item, one coloured cell per column) with the colour counts.
"""
from __future__ import annotations

import hashlib
import html
import re
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, label_of, load_subject, numeric_columns, quantile, report, run_cli, view  # noqa: E402

NAME = "traffic-light"
RANK = {"green": 0, "amber": 1, "red": 2}
HEX = {"green": "#2e7d32", "amber": "#f9a825", "red": "#c62828"}
LOWER = re.compile(r"drawdown|\bdd\b|turnover|cost|loss|error|latency|slippage|vol|age|fail|stale", re.I)
OPS = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, "<": lambda a, b: a < b,
       "==": lambda a, b: a == b}
RULE = re.compile(r"^\s*([\w\-. ]+?)\s*(>=|<=|==|>|<)\s*([-+]?\d*\.?\d+)\s*:\s*(green|amber|red)\s*$", re.I)


def parse_rules(text: str) -> list:
    out = []
    for part in filter(str.strip, re.split(r"[;\n]", text)):
        m = RULE.match(part)
        if not m:
            raise ValueError(f"bad rule {part!r}; want column op value:colour")
        out.append((m.group(1), m.group(2), float(m.group(3)), m.group(4).lower()))
    return out


def apply(subject, kind=None, rules: str = "", out: str = "", **opts) -> dict:
    k, items = load_subject(subject, kind)
    if k not in ("items", "table"):
        raise ValueError(f"{NAME} reads items or a table, not {k}")
    cols = numeric_columns(items)
    if not cols:
        raise ValueError(f"{NAME} needs numeric columns")
    rs = parse_rules(rules) if rules else []
    for c, *_ in rs:
        if c not in cols:
            raise ValueError(f"rule column {c!r} is not a numeric column ({cols})")
    cells = [{} for _ in items]
    if rs:
        for i, it in enumerate(items):
            for c, op, v, col in rs:
                if OPS[op](float(it[c]), v):
                    if c not in cells[i] or RANK[col] > RANK[cells[i][c][0]]:
                        cells[i][c] = (col, f"{c} {op} {v:g}")
    else:
        for c in cols:
            vals = [float(it[c]) for it in items]
            q1, q2 = quantile(vals, 1 / 3), quantile(vals, 2 / 3)
            low = bool(LOWER.search(c))
            for i, v in enumerate(vals):
                good, bad = (v <= q1, v >= q2) if low else (v >= q2, v <= q1)
                cells[i][c] = ("green" if good and not bad else "red" if bad and not good else "amber",
                               f"{c} {'low' if low else 'high'}-is-good tercile")
    f, counts = [], {"green": 0, "amber": 0, "red": 0}
    for i, it in enumerate(items):
        if cells[i] and not rs:
            avg = sum(RANK[v[0]] for v in cells[i].values()) / len(cells[i])
            colour = "green" if avg < 2 / 3 else "amber" if avg < 4 / 3 else "red"
            why = "cells " + ", ".join(f"{c} {v[0]}" for c, v in cells[i].items())
        elif cells[i]:
            worst_c = max(cells[i], key=lambda c: RANK[cells[i][c][0]])
            colour, why = cells[i][worst_c][0], cells[i][worst_c][1]
        else:
            colour, why = "amber", "no rule matched"
        counts[colour] += 1
        f.append({"what": f"{colour.upper():5} {label_of(it, i)} - {why}", "item": label_of(it, i), "colour": colour,
                  "cells": {c: v[0] for c, v in cells[i].items()}, "row": i})
    f.sort(key=lambda d: (-RANK[d["colour"]], d["item"]))
    rows = "".join("<tr><th>" + html.escape(d["item"]) + f"</th><td style='background:{HEX[d['colour']]}'>{d['colour']}</td>"
                   + "".join(f"<td style='background:{HEX.get(d['cells'].get(c), '#eee')}'>{html.escape(str(items[d['row']][c]))}</td>" for c in cols)
                   + "</tr>" for d in f)
    page = ("<!doctype html><meta charset='utf-8'><title>Traffic light board</title><style>body{font-family:sans-serif;background:#fff}"
            "td,th{padding:4px 10px;color:#000}</style>"
            f"<p>{counts['red']} red, {counts['amber']} amber, {counts['green']} green</p><table><tr><th>item</th><th>status</th>"
            + "".join(f"<th>{html.escape(c)}</th>" for c in cols) + "</tr>" + rows + "</table>")
    path = Path(out) if out else Path(tempfile.gettempdir()) / ("traffic_light_" + hashlib.sha1(page.encode()).hexdigest()[:8] + ".html")
    path.write_text(page, encoding="utf-8")
    return view(NAME, k, f, f"{counts['red']} red, {counts['amber']} amber, {counts['green']} green "
                f"({'rules' if rs else 'tercile'} mode); board at {path}", file=str(path), **counts)


def _selftest() -> bool:
    ok = {}
    tmp = Path(tempfile.gettempdir())
    p = apply(PROBES["items"], out=str(tmp / "tl_selftest_probe.html"))
    by = {d["item"]: d for d in p["findings"]}
    ok["probe tercile mode: every item is coloured and red is listed first"] = (
        len(by) == 5 and p["findings"][0]["colour"] == "red")
    ok["probe: drawdown is lower-is-better (pm-calibration's 0.05 cell is green)"] = by["pm-calibration"]["cells"]["drawdown"] == "green"
    page = Path(p["stats"]["file"]).read_text(encoding="utf-8")
    ok["probe: HTML board has one row per item and the counts line"] = page.count("<tr><th>") == 6 and "red," in page
    q = apply(PROBES["items"], rules="sharpe>=1:green; sharpe<0.5:red; drawdown>0.3:red", out=str(tmp / "tl_selftest_rules.html"))
    qb = {d["item"]: d["colour"] for d in q["findings"]}
    ok["planted rules: trend green, reversion red (sharpe), momentum red (drawdown), carry amber (no match)"] = (
        qb == {"trend": "green", "reversion": "red", "momentum": "red", "carry": "amber", "pm-calibration": "red"})
    ok["worst colour wins when two rules match"] = apply(
        [{"name": "a", "x": 2.0}], rules="x>1:green;x>1.5:red", out=str(tmp / "tl_selftest_w.html"))["findings"][0]["colour"] == "red"
    for fn in ("probe", "rules", "w"):
        (tmp / f"tl_selftest_{fn}.html").unlink(missing_ok=True)
    bad = 0
    for args in (("x words", {"kind": "text"}), (PROBES["items"], {"rules": "sharpe is big"})):
        try:
            apply(args[0], **args[1])
        except ValueError:
            bad += 1
    ok["planted bad input (text subject, malformed rule) is refused"] = bad == 2
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
