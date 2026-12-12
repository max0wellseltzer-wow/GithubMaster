"""egg_lay - lay a dormant offspring that hatches only when its conditions are met (backs the egg-lay skill).

Reproduction here is egg-laying: you deposit a self-contained, frozen offspring NOW and it hatches LATER,
when the environment is right - an amniote egg waiting for warmth. For skills/work that means: commit the
spec of a thing before building it (freeze its 'genome'), attach an explicit HATCH condition, and only
build it when the condition is satisfied. This pairs the pre-register discipline (freeze before) with a
dormancy trigger. Pure stdlib.

    from egg_lay import lay_egg, is_hatchable
    python egg_lay.py --selftest     # 5/5; an egg will NOT hatch early, and the genome hash is content-sensitive
"""
from __future__ import annotations

import hashlib
import sys

_OPS = {">=": lambda a, b: a >= b, ">": lambda a, b: a > b, "<=": lambda a, b: a <= b,
        "<": lambda a, b: a < b, "==": lambda a, b: a == b, "exists": lambda a, b: a is not None}


def lay_egg(name: str, spec_text: str, hatch_key: str, hatch_op: str, hatch_value=None) -> dict:
    """Deposit a dormant offspring: its name, a frozen spec, a sha256 of that spec (the genome, so tampering
    shows), and the hatch condition (a key in the future context, an operator, and a threshold)."""
    if hatch_op not in _OPS:
        raise ValueError(f"unknown hatch op {hatch_op!r}; use one of {list(_OPS)}")
    genome = hashlib.sha256(spec_text.encode("utf-8")).hexdigest()
    return {"name": name, "spec": spec_text, "genome_sha256": genome,
            "hatch": {"key": hatch_key, "op": hatch_op, "value": hatch_value}, "state": "dormant"}


def is_hatchable(egg: dict, context: dict) -> bool:
    """Has the egg's environment arrived? Evaluate the hatch condition against the context. Missing key or a
    tampered genome -> not hatchable (stay dormant rather than hatch on bad information)."""
    h = egg.get("hatch", {})
    if hashlib.sha256(egg.get("spec", "").encode("utf-8")).hexdigest() != egg.get("genome_sha256"):
        return False                       # genome was altered after laying -> refuse to hatch
    if h.get("key") not in context:
        return False
    return _OPS[h["op"]](context[h["key"]], h.get("value"))


def _selftest() -> bool:
    ok = {}
    egg = lay_egg("longhold_runner", "spec: run the 12k x 5y panel", "free_mb", ">=", 1000)
    ok["egg will NOT hatch early (free_mb 500 < 1000)"] = (is_hatchable(egg, {"free_mb": 500}) is False)
    ok["egg hatches when the condition is met (free_mb 1500)"] = (is_hatchable(egg, {"free_mb": 1500}) is True)
    ok["egg stays dormant if the condition key is absent"] = (is_hatchable(egg, {"other": 1}) is False)
    # genome integrity: tampering with the spec after laying blocks hatching
    tampered = dict(egg, spec="spec: run something else entirely")
    ok["a tampered genome refuses to hatch"] = (is_hatchable(tampered, {"free_mb": 9999}) is False)
    ok["genome hash is content-sensitive"] = (
        lay_egg("x", "aaa", "k", "exists")["genome_sha256"] != lay_egg("x", "bbb", "k", "exists")["genome_sha256"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("egg_lay is a library: from egg_lay import lay_egg, is_hatchable")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
