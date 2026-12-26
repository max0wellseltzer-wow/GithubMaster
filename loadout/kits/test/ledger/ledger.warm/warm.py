"""Did every arm start equally warm? Request 1 of each bench row, read from the transcript the row names.

    python warm.py <usage.txt> [--usd-in X]

A round is a task and a model as ledger.record keys them (sheet label, question, machine), so arms are compared
only inside one round. For each row, cache.probe's reader (budget.bill's first request) gives request 1: what it read from the prompt cache
and what it wrote to it. An arm that read nothing while it wrote paid a cold start: COLD, with the most that
cost it in units of the input price (each token written at request 1 priced as written less as read: 1.9 a
1-hour write, 1.15 a 5-minute one), and in dollars when --usd-in (dollars a million input tokens) is given.
A row whose transcript is not on this machine is counted as not measured, never passed. Exit 1 when an arm is COLD.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = None if HERE.parent.name == ".claude" else next((p for p in HERE.parents if p.name == "loadout"), None)   # in GithubMaster; installed (in .claude/hooks), None: all sits beside HERE and no folder above is asked
if LOADOUT:
    sys.path.append(str(LOADOUT))
    import settings_merge                                         # the one lookup: a piece by its name, at any depth
sys.path[:0] = [str(HERE)] + ([str(settings_merge.find_piece(n)) for n in ('ledger.record', 'budget.bill', 'cache.probe')] if LOADOUT else [])   # installed: beside it. Here: their pieces
import bill  # noqa: E402
import cache_probe  # noqa: E402  request 1 is cache.probe's reader, which is budget.bill's first request
import ledger  # noqa: E402


def request_one(transcript: str) -> dict | None:
    got = cache_probe.opening(Path(transcript)) if transcript else None
    return got and got[1]


def rounds(usage: Path, usd_in: float = 0.0) -> tuple[list[str], int]:
    """One block a round: a line a measured arm, then how many rows were not measured. Returns lines and COLD count."""
    by_round: dict[tuple, list] = {}
    for date, _kind, task, model, arm, _verdict, _usd, transcript, _sheet in ledger.usage_rows(usage):
        by_round.setdefault((task, model), []).append((date, arm, transcript))
    lines, cold = [], 0
    for (task, model), arms in sorted(by_round.items()):
        lines.append(f"[{task}|{model}]")
        missing = 0
        for date, arm, transcript in arms:
            first = request_one(transcript)
            if first is None:
                missing += 1
                continue
            wrote = first["write_1h"] + first["write_5m"]
            most = first["write_1h"] * (bill.UNITS["write_1h"] - bill.UNITS["read"]) + first["write_5m"] * (
                bill.UNITS["write_5m"] - bill.UNITS["read"])
            is_cold = first["read"] == 0 and wrote > 0
            cold += is_cold
            lines.append(f"  {date} {arm}: request 1 read {first['read']:,}, wrote {wrote:,}"
                         + (f"; COLD, overstated by at most {most:,.0f} input units"
                            + (f" (${most * usd_in / 1e6:.3f})" if usd_in else "") if is_cold else "; warm"))
        if missing:
            lines.append(f"  {missing} of {len(arms)} rows not measured: no transcript named, or not on this machine")
    return lines, cold


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("usage", type=Path)
    ap.add_argument("--usd-in", type=float, default=0.0, help="dollars a million input tokens, for the cost in dollars")
    a = ap.parse_args()
    if not ledger.has_rows(a.usage):
        sys.exit(f"REFUSED: no usage file at {a.usage}")
    out, n = rounds(a.usage, a.usd_in)
    print("\n".join(out + [f"{n} arm(s) paid a cold start"]))
    sys.exit(1 if n else 0)
