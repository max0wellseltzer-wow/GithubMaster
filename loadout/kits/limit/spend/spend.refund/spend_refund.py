"""spend.refund: carries up to 20% of last session's unused budget into this one.

    SessionStart hook:  python -S -B .claude/hooks/spend_refund.py --hook
    python spend_refund.py --selftest

Card 138 (bred: budget.window x token-bank-balance-check, symbiogenesis). The base cap is GHM_SPEND_CAP (default
3000000, input-token equivalents as in budget.bill's units). bank.json (in the git folder, never tracked) names the
previous session's transcript; at the next start the hook prices it, takes what was left (base minus spent, never below
0), adds at most 20% of the base, and says "[spend.refund] cap N (base M + K carried)". Then it records this
session's transcript for the next start. The cap never passes 120% of base. Silent when nothing was left, nothing was
recorded, or the transcript is gone. It states the cap; nothing enforces it (pair with budget.cap or spend.halfway).
Cost every session: about 60 bytes at start when something carries; 0 otherwise. Measured: not measured.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "budget" / "budget.bill")] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402
import bill  # noqa: E402

BANK, SHARE = "bank.json", 0.2


def base() -> float:
    text = os.environ.get("GHM_SPEND_CAP", "")
    return float(text) if text.replace(".", "", 1).isdigit() and float(text) > 0 else 3_000_000.0


def left_over(path: str | None) -> float:
    """What the session behind this transcript left of the base cap; 0 when it cannot be read."""
    try:
        rows = [bill.turn_of(r) for r in bill.requests(Path(path))] if path else []
    except (OSError, ValueError):
        return 0.0
    return max(0.0, base() - bill.units(bill.add(rows), 5.0)) if rows else 0.0


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SessionStart":
        return None
    top = kit.root(ev)
    last = kit.load(top, BANK, {}).get("transcript")
    if ev.get("transcript_path"):
        kit.save(top, BANK, {"transcript": ev["transcript_path"]})
    extra = min(left_over(last), SHARE * base())
    if extra <= 0:
        return None
    return kit.context("SessionStart", f"[spend.refund] cap {round(base() + extra)} (base {round(base())} + {round(extra)} carried)")


def selftest() -> int:
    import json
    top = kit.sandbox()
    old = top / "old.jsonl"
    use = lambda n, tokens: json.dumps({"type": "assistant", "message": {"id": f"m{n}", "model": "x", "usage": {"input_tokens": tokens}}})
    ev = lambda **kw: {"hook_event_name": "SessionStart", "cwd": str(top), **kw}
    os.environ["GHM_SPEND_CAP"] = "1000"
    old.write_text(use(1, 100) + "\n", encoding="utf-8")
    bad = ["spoke with no bank"] * (reply(ev(transcript_path=str(old))) is not None)
    said = reply(ev(transcript_path=str(top / "new.jsonl")))
    bad += [f"900 left should carry 200: {said}"] * (said is None or "cap 1200" not in str(said))
    old.write_text(use(1, 1500) + "\n", encoding="utf-8")
    kit.save(top, BANK, {"transcript": str(old)})
    bad += ["carried from an overspent session"] * (reply(ev()) is not None)
    kit.save(top, BANK, {"transcript": str(top / "gone.jsonl")})
    bad += ["spoke for a missing transcript"] * (reply(ev()) is not None)
    bad += ["spoke on another event"] * (reply({"hook_event_name": "Stop", "cwd": str(top)}) is not None)
    return kit.report("spend.refund", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
