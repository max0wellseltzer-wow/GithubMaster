"""an_scoreboard - turn competitor claims into an honest scoreboard with a 1.8x target per row (backs an-scoreboard).

Input: CSV (header row) or JSONL, one claim per row, fields
    competitor, claim (quoted text), metric, value, unit, direction (higher|lower), source (URL or document),
    label (MEASURED | STATED_ONLY | NOT_MEASURABLE), measured_value, receipt, timing, ours
Checks per row:
  BAD_LABEL            label is not one of the three
  NO_SOURCE            no source for the claim
  STATED_AS_MEASURED   label STATED_ONLY, yet the row carries a measured_value or the claim text says measured /
                       benchmarked / we tested / independently verified
  UNBACKED             label MEASURED without a measured_value, or without a receipt (with --root: a receipt file that
                       does not exist)
  NO_TIMING            a numeric claim (MEASURED or STATED_ONLY) with no timing method
  NUMBER_ON_UNMEASURABLE  NOT_MEASURABLE with a value
The target is value x factor (direction higher) or value / factor (lower), factor --factor (1.8). With `ours`, the row
says BEAT or MISS against the target. Prints a markdown scoreboard; with --strict any finding exits 1.

    python an_scoreboard.py CLAIMS.csv [--factor 1.8] [--root DIR] [--strict]
    python an_scoreboard.py --selftest
Exit 0 board printed (no findings, or not --strict), 1 findings under --strict, 2 bad arguments.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import tempfile
from pathlib import Path

LABELS = {"MEASURED", "STATED_ONLY", "NOT_MEASURABLE"}
MEASURED_WORDS = re.compile(r"\b(measured|benchmarked|we tested|independently verified|in our tests|we timed)\b", re.I)


def read_rows(p: Path) -> list:
    if p.suffix.lower() == ".jsonl":
        return [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    with p.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _f(v):
    try:
        return float(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


def score(rows, factor=1.8, root=None) -> list:
    out = []
    for i, r in enumerate(rows, 1):
        r = {k: (str(v).strip() if v is not None else "") for k, v in r.items()}
        f = []
        label = r.get("label", "").upper()
        val, meas, ours = _f(r.get("value")), _f(r.get("measured_value")), _f(r.get("ours"))
        if label not in LABELS:
            f.append("BAD_LABEL")
        if not r.get("source"):
            f.append("NO_SOURCE")
        if label == "STATED_ONLY" and (meas is not None or MEASURED_WORDS.search(r.get("claim", ""))):
            f.append("STATED_AS_MEASURED")
        if label == "MEASURED":
            rec = r.get("receipt", "")
            if meas is None or not rec or (root is not None and not (Path(root) / rec).is_file()):
                f.append("UNBACKED")
        if label in ("MEASURED", "STATED_ONLY") and val is not None and not r.get("timing"):
            f.append("NO_TIMING")
        if label == "NOT_MEASURABLE" and val is not None:
            f.append("NUMBER_ON_UNMEASURABLE")
        base = meas if (label == "MEASURED" and meas is not None) else val
        lower = r.get("direction", "higher").lower().startswith("low")
        target = None if base is None else (base / factor if lower else base * factor)
        verdict = ""
        if target is not None and ours is not None:
            verdict = "BEAT" if (ours <= target if lower else ours >= target) else "MISS"
        out.append({"row": i, "competitor": r.get("competitor", ""), "metric": r.get("metric", ""), "label": label,
                    "base": base, "unit": r.get("unit", ""), "target": target, "lower": lower, "ours": ours,
                    "verdict": verdict, "findings": f})
    return out


def render(board, factor) -> str:
    lines = [f"| # | competitor | metric | label | their value | target ({factor}x) | ours | verdict | findings |",
             "|---|---|---|---|---|---|---|---|---|"]
    for b in board:
        t = "" if b["target"] is None else f"{'<=' if b['lower'] else '>='} {b['target']:g} {b['unit']}".strip()
        lines.append(f"| {b['row']} | {b['competitor']} | {b['metric']} | {b['label']} | "
                     f"{'' if b['base'] is None else f'{b['base']:g}'} {b['unit']} | {t} | "
                     f"{'' if b['ours'] is None else f'{b['ours']:g}'} | {b['verdict']} | {', '.join(b['findings'])} |")
    return "\n".join(lines)


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    args, o = list(argv), {}
    try:
        for fl in ("--factor", "--root"):
            if fl in args:
                i = args.index(fl)
                o[fl] = args[i + 1]
                del args[i:i + 2]
        strict = "--strict" in args
        args = [a for a in args if a != "--strict"]
        if len(args) != 1 or not Path(args[0]).is_file():
            raise ValueError("need one CLAIMS file")
        factor = float(o.get("--factor", 1.8))
        board = score(read_rows(Path(args[0])), factor, o.get("--root"))
    except (ValueError, OSError, json.JSONDecodeError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(render(board, factor))
    n = sum(len(b["findings"]) for b in board)
    print(f"{len(board)} claim(s), {n} finding(s), {sum(b['verdict'] == 'BEAT' for b in board)} BEAT, "
          f"{sum(b['verdict'] == 'MISS' for b in board)} MISS")
    return 1 if (strict and n) else 0


def _selftest() -> bool:
    ok = {}
    rows = [
        {"competitor": "A", "claim": "p50 latency 120 ms", "metric": "latency", "value": "120", "unit": "ms",
         "direction": "lower", "source": "https://a.example/blog", "label": "STATED_ONLY", "timing": "their blog, unstated",
         "ours": "60"},
        {"competitor": "B", "claim": "We measured 900 req/s on our cluster", "metric": "throughput", "value": "900",
         "unit": "req/s", "direction": "higher", "source": "https://b.example", "label": "STATED_ONLY",
         "timing": "vendor"},
        {"competitor": "C", "claim": "1000 req/s", "metric": "throughput", "value": "1000", "unit": "req/s",
         "direction": "higher", "source": "https://c.example", "label": "MEASURED", "measured_value": "800",
         "receipt": "r/c.json", "timing": "wrk 60 s x 5, median", "ours": "1500"},
        {"competitor": "D", "claim": "best UX", "metric": "ux", "source": "", "label": "NOT_MEASURABLE", "value": "9"},
        {"competitor": "E", "claim": "2x faster", "metric": "speed", "value": "2", "label": "measured-ish",
         "source": "x"},
        {"competitor": "F", "claim": "500 qps", "metric": "qps", "value": "500", "label": "MEASURED", "source": "s",
         "timing": "t"},
    ]
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "r").mkdir()
        (Path(td) / "r" / "c.json").write_text("{}", encoding="utf-8")
        b = {x["competitor"]: x for x in score(rows, 1.8, td)}
        ok["a lower-is-better target divides by 1.8 and ours 60 <= 66.7 is BEAT"] = (
            abs(b["A"]["target"] - 120 / 1.8) < 1e-9 and b["A"]["verdict"] == "BEAT" and b["A"]["findings"] == [])
        ok["a STATED_ONLY claim written as measured is STATED_AS_MEASURED"] = "STATED_AS_MEASURED" in b["B"]["findings"]
        ok["a MEASURED row targets our measurement (800 x 1.8 = 1440) and 1500 BEATs"] = (
            abs(b["C"]["target"] - 1440) < 1e-9 and b["C"]["verdict"] == "BEAT" and b["C"]["findings"] == [])
        ok["no source and a number on NOT_MEASURABLE are flagged"] = {"NO_SOURCE", "NUMBER_ON_UNMEASURABLE"} <= set(
            b["D"]["findings"])
        ok["an unknown label is BAD_LABEL and a number without timing is not checked for it"] = (
            b["E"]["findings"] == ["BAD_LABEL"])
        ok["MEASURED without a measured value or receipt is UNBACKED"] = "UNBACKED" in b["F"]["findings"]
        rows[2]["receipt"] = "r/missing.json"
        ok["with --root a receipt file that does not exist is UNBACKED"] = "UNBACKED" in score(rows, 1.8, td)[2]["findings"]
        rows[0]["ours"] = "70"
        ok["ours above a lower-is-better target is MISS"] = score(rows, 1.8)[0]["verdict"] == "MISS"
        rows[0]["timing"] = ""
        ok["a numeric claim without timing is NO_TIMING"] = "NO_TIMING" in score(rows, 1.8)[0]["findings"]
        p = Path(td) / "claims.csv"
        with p.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=sorted({k for r in rows for k in r}))
            w.writeheader()
            w.writerows(rows)
        import contextlib, io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc0 = main([str(p)])
            rc1 = main([str(p), "--strict"])
        ok["CSV input renders a markdown board; --strict exits 1 on findings"] = (
            rc0 == 0 and rc1 == 1 and "| 3 | C | throughput | MEASURED |" in buf.getvalue())
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
