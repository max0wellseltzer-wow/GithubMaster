"""quota - deliver Max's "N of each" prompts exactly (backs the quota-prompt skill).

Max often asks in quotas: "2 of your favorite tasks, 2 of your favorite specifications, 2 of your favorite
remodelings...", "44 favorite next steps", "no less than 33 strategies and 11 personalities". This turns the prompt
into slots (reusing literal-execution's parser), lets you fill each slot with an item and its evidence, and checks
the ledger: every category has exactly its count, no item counted twice (in one category or across categories),
and every item carries evidence that it was DONE, not just named.

    from quota import slots, check_ledger
    s = slots(prompt)                                   # {"tasks": 2, "specifications": 2, ...}
    check_ledger(s, {"tasks": [("item", "evidence"), ...], ...})
    python quota.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "literal-execution"))
from literal_parse import parse  # noqa: E402


def slots(prompt: str) -> dict:
    out = {}
    for q in parse(prompt)["quantities"]:
        out[q["of"]] = out.get(q["of"], 0) + q["n"]
    if not out:
        raise ValueError("no 'N of X' quota found in the prompt")
    return out


def _norm(s):
    return re.sub(r"\W+", " ", s.lower()).strip()


def check_ledger(want: dict, ledger: dict) -> dict:
    problems, seen = [], {}
    for cat, n in want.items():
        items = ledger.get(cat, [])
        if len(items) != n:
            problems.append(f"{cat}: {len(items)} delivered, {n} asked")
        for item, evidence in items:
            k = _norm(item)
            if k in seen:
                problems.append(f"{cat}: {item!r} already counted under {seen[k]}")
            seen[k] = cat
            if not str(evidence or "").strip():
                problems.append(f"{cat}: {item!r} has no evidence it was done")
    extra = sorted(set(ledger) - set(want))
    problems += [f"{c}: category not asked for" for c in extra]
    return {"problems": problems, "ok": not problems}


def _selftest() -> bool:
    ok = {}
    prompt = ("proceed with 2 of your favorite tasks, 2 of your favorite specifications, 2 of your favorite "
              "remodelings and no less than 33 strategies")
    s = slots(prompt)
    ok["slots read from Max's quota prompt"] = s == {"tasks": 2, "specifications": 2, "remodelings": 2, "strategies": 33}
    good = {"tasks": [("fix ledger", "commit a1"), ("sync skills", "commit b2")],
            "specifications": [("spec A", "file x"), ("spec B", "file y")],
            "remodelings": [("split X", "commit c3"), ("merge Y", "commit d4")],
            "strategies": [(f"strategy {i}", f"doc#{i}") for i in range(33)]}
    ok["a complete ledger passes"] = check_ledger(s, good)["ok"]
    short = dict(good, tasks=[("fix ledger", "commit a1")])
    ok["planted short category is caught with its count"] = "tasks: 1 delivered, 2 asked" in check_ledger(s, short)["problems"]
    dup = dict(good, specifications=[("spec A", "x"), ("Fix ledger", "y")])
    ok["the same item counted in two categories is caught"] = any("already counted" in p for p in check_ledger(s, dup)["problems"])
    noev = dict(good, remodelings=[("split X", ""), ("merge Y", "commit d4")])
    ok["an item named but not shown done is caught"] = any("no evidence" in p for p in check_ledger(s, noev)["problems"])
    try:
        slots("make the code better")
        ok["planted bad input (no quota in prompt) is rejected"] = False
    except ValueError:
        ok["planted bad input (no quota in prompt) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    for cat, n in slots(open(argv[0], encoding="utf-8").read()).items():
        print(f"{n:>3}  {cat}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
