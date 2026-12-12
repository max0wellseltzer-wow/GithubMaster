"""read_brief - the in-between nearer human: lead with the purpose, honour every hard constraint, free on method
(backs the read-as-brief skill).

A creative brief: what Max is after comes first, the explicit hard limits (numbers, "don't", "only after") are
still binding, and everything else - method, wording, small extras that serve the goal - is mine to choose.
Emotion sets PRIORITY (praise = do more of this, frustration = fix this first), it does not add scope.

    from read_brief import brief_read
    brief_read(prompt)   # -> {purpose, hard_limits, priority, free, mood}
    python read_brief.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.dont_write_bytecode = True
_SK = Path(__file__).resolve().parents[1]
for _d in ("read-as-code", "read-as-human"):
    sys.path.insert(0, str(_SK / _d))
from read_code import code_read  # noqa: E402
from read_human import human_read  # noqa: E402


def brief_read(prompt: str) -> dict:
    c, h = code_read(prompt), human_read(prompt)
    purpose = h["goals"] or [s["clause"] for s in c["statements"] if not s.get("optional")][:1]
    priority = []
    if h["frustration"]:
        priority.append("fix what he's frustrated about first: " + ", ".join(h["frustration"][:3]))
    if h["praise"]:
        priority.append("keep doing what he praised: " + ", ".join(h["praise"][:3]))
    if h["urgency"]:
        priority.append("he wants it quick: " + ", ".join(h["urgency"][:2]))
    return {"purpose": purpose,
            "hard_limits": {"quantities": c["quantities"], "negations": c["negations"], "ordering": c["ordering"]},
            "priority": priority,
            "free": "method, wording, and small named extras that serve the purpose; unclear details: choose, mention briefly",
            "optional": h["soft_asks"], "mood": h["mood"]}


def _selftest() -> bool:
    ok = {}
    r = brief_read("I want a skill that reads more like code. Build no more than 5 of them. Do not touch the repo.")
    ok["purpose leads (his stated goal)"] = any("reads more like code" in p for p in r["purpose"])
    ok["hard limits survive: the quantity and the don't"] = (
        any(q["n"] == 5 for q in r["hard_limits"]["quantities"]) and r["hard_limits"]["negations"])
    r2 = brief_read("wtf why would you stop. keep going on the skills")
    ok["frustration becomes priority, not extra scope"] = r2["priority"] and r2["priority"][0].startswith("fix")
    r3 = brief_read("amazing work, now help me real quick with the essentials")
    ok["praise and urgency both set priority"] = len(r3["priority"]) == 2
    ok["with no stated goal, the first command is the purpose"] = brief_read("sync the repo.")["purpose"] == ["sync the repo."]
    try:
        brief_read("   ")
        ok["planted bad input (empty prompt) is rejected"] = False
    except ValueError:
        ok["planted bad input (empty prompt) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    import json
    print(json.dumps(brief_read(" ".join(argv)), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
