"""budget.tide: after a pause longer than the cache's lifetime, price re-reading the context against a fresh start.

    UserPromptSubmit hook:  python -S -B .claude/hooks/budget_tide.py --hook
    python budget_tide.py --selftest

Reads .claude/state/price.json (budget.meter: context_tokens, next_turn_usd_cold, write_lifetime 5m or 1h). It keeps
the time of the last prompt in the git folder (budget-tide.json). At a prompt after a pause past the lifetime it weighs
two roads: go on (the whole context written to the cache again: next_turn_usd_cold) or a fresh start (what this
session itself opened with, its first request's size, or 15,000 tokens when that cannot be read, and a packet of
GHM_TIDE_RESTART tokens, 8000 unset, at the same dollars per context token). It speaks only when
the fresh start saves a third or more: less does not pay for writing a packet. It advises, never acts. Silent on the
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


OPENING, WORTH = 15_000, 2 / 3      # tokens a session opens with when unread; a fresh start at most this share of going on


def opening(path: str) -> int:
    """The size of the session's first request: Claude Code's own text, the start files and the first prompt."""
    try:
        with Path(path).open("rb") as handle:
            for line in handle.read(400_000).splitlines():
                use = (json.loads(line).get("message") or {}).get("usage") if b'"usage"' in line else None
                size = sum(int(use.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")) if use else 0
                if size:
                    return size
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return OPENING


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
    restart += min(opening(str(ev.get("transcript_path") or "")), OPENING * 4)     # a first prompt with a long paste is not the opening
    fresh = cold / size * restart
    if fresh > cold * WORTH:
        return None
    pause = int((now - last) // 60)
    return kit.context("UserPromptSubmit", f"budget.tide: {pause} min since the last prompt (cache lifetime {life // 60} min). "
                       f"Going on re-writes {size:,} tokens: ${cold:.2f}. A fresh start at {restart:,} tokens: about ${fresh:.2f}. "
                       "Cheaper: a fresh start from a packet; tell the owner. Advice only.")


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
    bad += ["silent after a 66 min pause"] * (not got or "fresh start from a packet" not in json.dumps(got) or "$0.23" not in json.dumps(got))
    talk = top / "t.jsonl"
    talk.write_text('{"type": "user"}\n' + json.dumps({"message": {"usage": {"input_tokens": 2, "cache_creation_input_tokens": 21998}}}) + "\n", encoding="utf-8")
    for size, want in ((24000, ""), (40000, ""), (100000, "about $0.30. Cheaper: a fresh start from a packet")):   # a fresh start is 30,000
        path.write_text(json.dumps({"context_tokens": size, "next_turn_usd_cold": size / 1e5, "write_lifetime": "1h"}), encoding="utf-8")
        got = json.dumps(reply({**ev, "transcript_path": str(talk)}, 7100 + size) or "")
        bad += [f"at {size} tokens it said {got}"] * (want not in got if want else got != '""')
        reply(ev, 7100)
    path.write_text(json.dumps({"context_tokens": 5000, "next_turn_usd_cold": 0.05, "write_lifetime": "5m"}), encoding="utf-8")
    got = reply(ev, 100 + 3000 + 4000 + 400)
    bad += ["small context: it sent the owner to a fresh start"] * (got is not None)
    path.write_text(json.dumps({"context_tokens": 5000, "next_turn_usd_cold": "unknown-model"}), encoding="utf-8")
    bad += ["spoke on an unknown model"] * (reply(ev, 99999) is not None)
    return kit.report("budget.tide", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
