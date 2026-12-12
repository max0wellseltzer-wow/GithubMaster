"""read_spec - the in-between nearer code: the letter of every explicit constraint, intent only to fill gaps, and
every inference stated out loud (backs the read-as-spec skill; the default reading mode).

Built from both poles, copying neither:
  from read-as-code:  statements, quantities, negations, ordering, scope - all binding exactly
                      code's ERRORS (unresolved 'that', vague 'some') become INFERENCES: pick the most likely
                      reading, and say which one you picked in the reply ("I took 'that' to mean X")
  from read-as-human: hyperbole and soft asks are flagged so they're not treated as exact specs or as orders;
                      emotion is ignored for scope (it doesn't add work)

    from read_spec import spec_read
    spec_read(prompt)   # -> {binding, inferences_to_state, optional, hyperbole_flagged}
    python read_spec.py --selftest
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


def spec_read(prompt: str) -> dict:
    c, h = code_read(prompt), human_read(prompt)
    return {"binding": {"statements": [s["clause"] for s in c["statements"] if not s.get("optional")],
                        "quantities": c["quantities"], "negations": c["negations"], "ordering": c["ordering"],
                        "scope": c["scope"]},
            "inferences_to_state": [f"{e['error']} in {e['clause']!r}: pick the most likely reading and SAY it"
                                    for e in c["errors"]],
            "optional": c["optional"] + [s for s in h["soft_asks"] if s not in c["optional"]],
            "hyperbole_flagged": h["hyperbole"], "goals": h["goals"]}


def _selftest() -> bool:
    ok = {}
    r = spec_read("fix that and add some tests. Do not touch tv-screener.")
    ok["code's errors become inferences to state, not stops"] = len(r["inferences_to_state"]) == 2
    ok["explicit negation stays binding"] = r["binding"]["negations"][0]["not"].startswith("touch")
    r2 = spec_read("build 5 skills, maybe even some inbetweeners")
    ok["exact quantity binding, 'maybe' clause optional"] = (
        any(q["n"] == 5 for q in r2["binding"]["quantities"]) and r2["optional"])
    r3 = spec_read("you are giving me literally hundreds more, keep going")
    ok["hyperbole flagged, not taken as a count"] = r3["hyperbole_flagged"] == ["literally hundreds"]
    r4 = spec_read("I need you to be upfront when you run out")
    ok["the stated goal is carried for gap-filling"] = any("upfront" in g for g in r4["goals"])
    try:
        spec_read("")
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
    print(json.dumps(spec_read(" ".join(argv)), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
