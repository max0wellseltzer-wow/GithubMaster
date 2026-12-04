"""route.resumepin: on a resumed session, says the cost-rate ratio when the model's price moved by 20% or more.

Card 178, bred from model-at-resume-check x route.allowance (symbiogenesis): the resume check warns that the model
changed; the allowance counts the spend; this child pins the rate to the model, so a resume on a dearer model shows the
new rate in one line.

Hook: SessionStart, wired by install.py with no matcher, because the stamp must be kept at every start. It reads the
model from the event ("model") and keeps it in the git folder (resumepin.json). Only on source "resume" does it compare
the stamped model with the current one, using prices.json beside this script (model -> rate). It prints one line when
the rate differs by 20% or more, and is silent on equal rates, unknown models and startups.

Cost every session: one hook run at each start; the line is at most 150 bytes. Measured: not measured.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(next((q / "kits" for q in HERE.parents if q.name == "loadout"), HERE)))
import hookkit as kit  # noqa: E402

STAMP, LIMIT = "resumepin.json", 0.20
TABLE = HERE / "prices.json"


def pin_table(path: Path) -> dict:
    try:
        got = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: float(v) for k, v in got.items() if isinstance(v, (int, float))} if isinstance(got, dict) else {}


def reply(ev: dict, table: Path = TABLE) -> dict | None:
    top, model = kit.root(ev), str(ev.get("model") or "")
    if not model:
        return None
    before = kit.load(top, STAMP, {}).get("model", "")
    kit.save(top, STAMP, {"model": model})
    if ev.get("source") != "resume" or not before or before == model:
        return None
    prices = pin_table(table)
    old, new = prices.get(before), prices.get(model)
    if not old or new is None:
        return None
    ratio = new / old
    if abs(ratio - 1) < LIMIT:
        return None
    return kit.context("SessionStart", f"[route.resumepin] {before} -> {model}: rate x{ratio:.2f}; the bill follows the new rate.")


def selftest() -> int:
    top = kit.sandbox()
    table = top / "prices.json"
    table.write_text(json.dumps({"opus": 15.0, "sonnet": 3.0, "sonnet-b": 3.3}), encoding="utf-8")
    ev = lambda **kw: {"hook_event_name": "SessionStart", "cwd": str(top), **kw}
    bad = ["a startup spoke"] * (reply(ev(source="startup", model="opus"), table) is not None)
    said = reply(ev(source="resume", model="sonnet"), table)
    bad += ["no ratio on a 5x price change"] * (said is None or "x0.20" not in said["hookSpecificOutput"]["additionalContext"])
    bad += ["spoke on a 10% change"] * (reply(ev(source="resume", model="sonnet-b"), table) is not None)
    bad += ["spoke on the same model"] * (reply(ev(source="resume", model="sonnet-b"), table) is not None)
    bad += ["spoke with no model"] * (reply(ev(source="resume"), table) is not None)
    return kit.report("ROUTE RESUMEPIN", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
