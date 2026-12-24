"""spend.burn: Prints turns left at the pace of the last five turns.

    UserPromptSubmit hook:  python -S -B .claude/hooks/spend_burn.py --hook     prints 'turns left: N'
    python spend_burn.py --selftest

Reads scratch/spend/turns.csv (written by spend.perturn: turn,tokens,tag,session), the rows of the newest session. N = (budget - tokens so far) / mean of the
last 5 turns' tokens. The budget is GHM_BURN_TOKENS, default 500000. Silent with no csv, fewer than 2 turns logged,
or a zero mean. At or past the budget it says 'turns left: 0'. Without spend.perturn it never speaks.
Why: card 128, bred from budget.forecast x budget.meter: the forecast gives a total, the meter a past; the burn
rate gives turns left at the current pace.
Cost every session: about 20 bytes a prompt; one hook run a prompt.
Measured: not measured. Dies if it is off by more than 30% on 5 of 10 sessions.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

CSV = Path("scratch") / "spend" / "turns.csv"


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "UserPromptSubmit":
        return None
    try:
        rows = [r.split(",") for r in (kit.root(ev) / CSV).read_text(encoding="utf-8").splitlines()[1:] if r.strip()]
        used = [int(r[1]) for r in rows if r[3:] == rows[-1][3:]]
    except (OSError, ValueError, IndexError):
        return None
    if len(used) < 2:
        return None
    pace = sum(used[-5:]) / len(used[-5:])
    if pace <= 0:
        return None
    budget = int(os.environ.get("GHM_BURN_TOKENS") or 500000)
    return kit.context("UserPromptSubmit", f"turns left: {max(0, int((budget - sum(used)) / pace))}")


def selftest() -> int:
    top = kit.sandbox()
    os.environ["GHM_BURN_TOKENS"] = "10000"
    ev = {"hook_event_name": "UserPromptSubmit", "cwd": str(top)}
    bad = []
    bad += ["spoke with no csv"] * (reply(ev) is not None)
    (top / CSV).parent.mkdir(parents=True)
    (top / CSV).write_text("turn,tokens,tag\n1,900,-\n", encoding="utf-8")
    bad += ["spoke on one turn"] * (reply(ev) is not None)
    (top / CSV).write_text("turn,tokens,tag\n" + "".join(f"{i},{t},-\n" for i, t in enumerate(
        [5000, 500, 500, 500, 500, 500], 1)), encoding="utf-8")                  # used 7500, last five 500: 5 left
    out = reply(ev)
    bad += [f"wrong count: {out}"] * (not out or "turns left: 5" not in str(out))
    (top / CSV).write_text("turn,tokens,tag\n1,6000,-\n2,6000,-\n", encoding="utf-8")
    bad += ["not 0 past the budget"] * ("turns left: 0" not in str(reply(ev)))
    (top / CSV).write_text("turn,tokens,tag,session\n1,9000,-,old\n2,9000,-,old\n1,1000,-,new\n2,1000,-,new\n", encoding="utf-8")
    bad += [f"an older session's turns counted: {reply(ev)}"] * ("turns left: 8" not in str(reply(ev)))
    bad += ["spoke on a Stop"] * (reply({**ev, "hook_event_name": "Stop"}) is not None)
    return kit.report("spend.burn", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
