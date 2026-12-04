"""nap.blur: does the hour of day relate to tool errors once turn length is held fixed?

    python nap_blur.py TRANSCRIPT.jsonl [MORE.jsonl...]     prints the turns, the raw correlation of hour with errors,
                                                           and the partial correlation with tool count held fixed
    python nap_blur.py --selftest

Card 272, bred from watch.rhythm x bokeh (far crossover: partial out the other columns, then relate the hour). A turn
starts at a typed prompt; its hour is the prompt's timestamp (UTC), its turn length is the tool calls it made, and its
errors are the tool results marked is_error. The partial correlation is the correlation of the residuals after
regressing each of hour and errors on tool count. Run by hand: a SessionEnd hook is not wired (the card allows it,
this piece does not do it). Prints nothing useful below 3 turns with variation. Stdlib only; no model, no network.
Cost every session: 0 bytes at start (it runs only when called). Measured: not measured.
"""

from __future__ import annotations

import json
import statistics
import sys
from datetime import datetime
from pathlib import Path


def hour_of(stamp) -> int | None:
    try:
        return datetime.fromisoformat(str(stamp).replace("Z", "+00:00")).hour
    except ValueError:
        return None


def turns_of(rows: list) -> list:
    """One dict per turn: hour, tools, errors. A turn with no timestamp is left out."""
    out, cur = [], None
    for row in rows:
        msg = row.get("message") if isinstance(row, dict) else None
        if not isinstance(msg, dict):
            continue
        if msg.get("role") == "user" and isinstance(msg.get("content"), str):
            if cur is not None:
                out.append(cur)
            cur = {"hour": hour_of(row.get("timestamp")), "tools": 0, "errors": 0}
            continue
        for part in msg.get("content") if isinstance(msg.get("content"), list) and cur else []:
            if not isinstance(part, dict):
                continue
            cur["tools"] += part.get("type") == "tool_use"
            cur["errors"] += part.get("type") == "tool_result" and bool(part.get("is_error"))
    if cur is not None:
        out.append(cur)
    return [t for t in out if t["hour"] is not None]


def residuals(xs: list, zs: list) -> list:
    """xs with the straight-line effect of zs taken out."""
    mx, mz = statistics.fmean(xs), statistics.fmean(zs)
    var = sum((z - mz) ** 2 for z in zs)
    slope = sum((z - mz) * (x - mx) for x, z in zip(xs, zs)) / var if var else 0.0
    return [x - mx - slope * (z - mz) for x, z in zip(xs, zs)]


def correlate(xs: list, ys: list):
    if len(xs) < 3 or len(set(xs)) < 2 or len(set(ys)) < 2:
        return None
    return statistics.correlation(xs, ys)


def analyse(turns: list):
    """(raw, partial) correlations of hour with errors, or None with fewer than 3 usable turns."""
    if len(turns) < 3:
        return None
    hours = [float(t["hour"]) for t in turns]
    tools = [float(t["tools"]) for t in turns]
    errs = [float(t["errors"]) for t in turns]
    return correlate(hours, errs), correlate(residuals(hours, tools), residuals(errs, tools))


def main(paths: list) -> int:
    rows = []
    for name in paths:
        for line in Path(name).read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
    turns = turns_of(rows)
    print(f"turns {len(turns)}")
    got = analyse(turns)
    if got is None or got[0] is None:
        print("not enough turns with variation")
        return 1
    print(f"raw {got[0]:.3f}  partial {got[1]:.3f}" if got[1] is not None else f"raw {got[0]:.3f}  partial none")
    return 0


def selftest() -> int:
    bad = []
    bad += ["two turns gave an answer"] * (analyse([{"hour": 1, "tools": 1, "errors": 0}] * 2) is not None)
    perfect = [{"hour": h, "tools": t, "errors": h} for h, t in [(1, 5), (2, 1), (3, 4), (4, 2), (5, 3)]]
    raw, _ = analyse(perfect)
    bad += [f"raw of errors = hour was {raw}"] * (abs(raw - 1.0) > 1e-9)
    hours, tools = [1, 3, 5, 7, 9, 2], [4, 1, 3, 8, 2, 6]
    errs = [0, 1, 1, 3, 2, 1]
    r_xy = statistics.correlation(hours, errs)
    r_xz = statistics.correlation(hours, tools)
    r_yz = statistics.correlation(errs, tools)
    formula = (r_xy - r_xz * r_yz) / ((1 - r_xz ** 2) * (1 - r_yz ** 2)) ** 0.5
    got = analyse([{"hour": h, "tools": t, "errors": e} for h, t, e in zip(hours, tools, errs)])
    bad += [f"partial {got[1]} is not the formula {formula}"] * (abs(got[1] - formula) > 1e-6)
    return kit_report(bad)


def kit_report(bad: list) -> int:
    for item in bad:
        print("  " + item)
    print("nap.blur FAILED" if bad else "nap.blur OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        sys.exit("usage: nap_blur.py TRANSCRIPT.jsonl [MORE.jsonl...]")
    sys.exit(main(sys.argv[1:]))
