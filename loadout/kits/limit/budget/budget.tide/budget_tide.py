"""budget.tide: after a pause longer than the cache's lifetime, price re-reading the context against a fresh start.

    UserPromptSubmit hook:  python -S -B .claude/hooks/budget_tide.py --hook
    python budget_tide.py --selftest

Reads .claude/state/price.json (budget.meter: context_tokens, next_turn_usd_cold, write_lifetime 5m or 1h). It keeps
the time of the last prompt in the git folder (budget-tide.json). At a prompt after a pause past the lifetime it names
the cheaper of: go on (the whole context written to the cache again: next_turn_usd_cold) or a fresh start (a packet
of GHM_TIDE_RESTART tokens, 8000 unset, at the same dollars per context token). It advises, never acts. Silent on the
first prompt, inside the lifetime, with no meter file, or when a price is "unknown-model" or missing.
The fresh start is estimated at the cold turn's dollars per context token: that ratio holds the answer's cost too, so
the estimate runs a little high.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402


def reply(ev: dict, now: float | None = None, env: dict | None = None) -> dict | None:
    now, env, top = time.time() if now is None else now, os.environ if env is None else env, kit.root(ev)
    if ev.get("hook_event_name") != "UserPromptSubmit":
        return None
    last = kit.load(top, "budget-tide.json").get("t")
    kit.save(top, "budget-tide.json", {"t": now})
    try:
        meter = json.loads((top / ".claude" / "state" / "price.json").read_text(encoding="utf-8"))
        cold, size = float(meter["next_turn_usd_cold"]), int(meter["context_tokens"])
        life = 3600 if str(meter.get("write_lifetime", "1h")).startswith("1h") else 300
        restart = int(env.get("GHM_TIDE_RESTART") or 8000)
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if last is None or now - last <= life or size < 1:
        return None
    fresh = cold / size * restart
    pause = int((now - last) // 60)
    pick = "a fresh start from a packet" if fresh < cold else "going on"
    return kit.context("UserPromptSubmit", f"budget.tide: {pause} min since the last prompt (cache lifetime {life // 60} min). "
                       f"Going on re-writes {size:,} tokens: ${cold:.2f}. A fresh start at {restart:,} tokens: about ${fresh:.2f}. "
                       f"Cheaper: {pick}. Advice only.")


def selftest() -> int:
    top = kit.sandbox()
    (top / ".claude" / "state").mkdir(parents=True)
    ev = {"hook_event_name": "UserPromptSubmit", "cwd": str(top)}
    path = top / ".claude" / "state" / "price.json"
    bad = ["spoke with no meter file"] * (reply(ev, 0) is not None)
    path.write_text(json.dumps({"context_tokens": 200000, "next_turn_usd_cold": 2.0, "write_lifetime": "1h"}), encoding="utf-8")
    bad += ["spoke at the first prompt"] * (reply(ev, 100) is not None)
    bad += ["spoke inside the lifetime"] * (reply(ev, 100 + 3000) is not None)
    got = reply(ev, 100 + 3000 + 4000)
    bad += ["silent after a 66 min pause"] * (not got or "fresh start from a packet" not in json.dumps(got) or "$0.08" not in json.dumps(got))
    path.write_text(json.dumps({"context_tokens": 5000, "next_turn_usd_cold": 0.05, "write_lifetime": "5m"}), encoding="utf-8")
    got = reply(ev, 100 + 3000 + 4000 + 400)
    bad += ["small context: did not name going on"] * (not got or "Cheaper: going on" not in json.dumps(got))
    path.write_text(json.dumps({"context_tokens": 5000, "next_turn_usd_cold": "unknown-model"}), encoding="utf-8")
    bad += ["spoke on an unknown model"] * (reply(ev, 99999) is not None)
    return kit.report("budget.tide", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
