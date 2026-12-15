"""Thermostat on the next turn's price: silent under the band, a hint inside it, a seal-and-/clear order above it.

    UserPromptSubmit hook:  python -S -B .claude/hooks/budget_thermostat.py --hook
    python budget_thermostat.py --selftest

Reads next_turn_usd_at_read_price from .claude/state/price.json (budget.meter writes it; .claude/price.json is read
when that is missing). Band: GHM_BAND_LOW (default 0.10) to GHM_BAND_HIGH (default 0.25) dollars. It speaks when the
band changes, not every turn: inside, it tells the lead to hand wide reading to a haiku helper (card 041, route.reader);
above, to seal a handbrief (packet.brief) and /clear. A file with no price, or a "fault", is silence.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FILES = (Path(".claude/state/price.json"), Path(".claude/price.json"))


def price(top: Path) -> float | None:
    for rel in FILES:
        try:
            got = json.loads((top / rel).read_text(encoding="utf-8")).get("next_turn_usd_at_read_price")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(got, (int, float)):
            return float(got)
    return None


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    usd = price(top)
    if usd is None:
        return None
    low, high = float(os.environ.get("GHM_BAND_LOW", "0.10")), float(os.environ.get("GHM_BAND_HIGH", "0.25"))
    band = "above" if usd > high else "inside" if usd >= low else "under"
    state = kit.load(top, "thermostat.json")
    kit.save(top, "thermostat.json", {"band": band})
    if band == "under" or state.get("band") == band:
        return None
    if band == "inside":
        text = (f"[thermostat] next turn ~${usd:.3f}, inside the band (${low:g}-${high:g}): hand wide reading to a "
                "haiku helper and read one card back (card 041).")
    else:
        text = (f"[thermostat] next turn ~${usd:.3f}, above ${high:g}: seal a handbrief of at most 600 tokens "
                "(closed, never) now, then /clear and resume from it.")
    return kit.context("UserPromptSubmit", text)


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "UserPromptSubmit", "cwd": str(top), "prompt": "go"}
    put = lambda v: (top / ".claude/state").mkdir(parents=True, exist_ok=True) or (top / ".claude/state/price.json").write_text(json.dumps(v))
    bad = ["spoke with no file"] * (reply(ev) is not None)
    put({"next_turn_usd_at_read_price": 0.02})
    bad += ["spoke under band"] * (reply(ev) is not None)
    put({"next_turn_usd_at_read_price": 0.15})
    said = reply(ev)
    bad += ["silent inside"] * (not said or "041" not in said["hookSpecificOutput"]["additionalContext"])
    bad += ["repeated inside"] * (reply(ev) is not None)
    put({"next_turn_usd_at_read_price": 0.40})
    said = reply(ev)
    bad += ["silent above"] * (not said or "/clear" not in said["hookSpecificOutput"]["additionalContext"])
    put({"fault": "no request"})
    bad += ["spoke on fault"] * (reply(ev) is not None)
    return kit.report("BUDGET THERMOSTAT", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
