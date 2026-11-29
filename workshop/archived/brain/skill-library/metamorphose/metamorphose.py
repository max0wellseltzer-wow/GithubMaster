"""metamorphose - re-body an artifact across lifecycle stages while keeping its identity (backs metamorphose).

Reproduction here is metamorphosis: a larva, pupa, and imago are ONE organism in different bodies. A research
artifact is the same - a lead, a registered signal, a scored track record, a play are one thing re-bodied at
each stage. This enforces that: the identity (a stable hash) is preserved across stages, and transitions must
advance exactly one stage - no skipping (a pupa cannot appear from an egg) and no regressing. Pure stdlib.

    from metamorphose import new_artifact, metamorphose, STAGES
    python metamorphose.py --selftest    # 6/6; illegal (skip/regress) transitions are proven to fail
"""
from __future__ import annotations

import hashlib
import sys

STAGES = ["lead", "candidate", "registered", "scored", "play"]   # the research lifecycle; override as needed


def _identity(seed: str) -> str:
    return hashlib.sha256(("id:" + seed).encode("utf-8")).hexdigest()[:16]


def new_artifact(seed_id: str, body, stages=STAGES) -> dict:
    return {"id": seed_id, "identity": _identity(seed_id), "stage": stages[0],
            "body": body, "history": [stages[0]]}


def metamorphose(a: dict, new_body, to_stage: str | None = None, stages=STAGES) -> dict:
    """Advance the artifact exactly one stage into a new body, preserving identity. Reject skips and regressions
    (metamorphosis is ordered and irreversible). If `to_stage` is given it must be the very next stage."""
    cur = stages.index(a["stage"])
    if cur + 1 >= len(stages):
        raise ValueError(f"already at final stage {a['stage']!r}; cannot metamorphose further")
    nxt = cur + 1
    if to_stage is not None and stages.index(to_stage) != nxt:
        raise ValueError(f"must advance exactly one stage ({stages[nxt]!r}); no skip or regress")
    out = dict(a)
    out["stage"] = stages[nxt]
    out["body"] = new_body
    out["history"] = a["history"] + [stages[nxt]]
    return out


def _selftest() -> bool:
    ok = {}
    a = new_artifact("rev-2026", {"note": "cheap-tier reversion gross > 0"})
    ident = a["identity"]
    b = metamorphose(a, {"prereg_hash": "deadbeef"})          # lead -> candidate
    c = metamorphose(b, {"registry": "reg.jsonl#1"})          # candidate -> registered
    ok["advances one stage at a time"] = (b["stage"] == "candidate" and c["stage"] == "registered")
    ok["identity preserved across metamorphosis"] = (b["identity"] == ident == c["identity"])
    ok["body changes at each stage"] = (a["body"] != b["body"] != c["body"])
    ok["history records the full life"] = (c["history"] == ["lead", "candidate", "registered"])
    # illegal transitions
    skipped = False
    try:
        metamorphose(a, {}, to_stage="play")                  # egg -> imago skip
    except ValueError:
        skipped = True
    ok["skipping a stage is rejected"] = skipped
    # cannot advance past the final stage
    final = a
    for body in [{}] * 4:
        final = metamorphose(final, body)
    overrun = False
    try:
        metamorphose(final, {})
    except ValueError:
        overrun = True
    ok["cannot advance past the final stage"] = (final["stage"] == "play" and overrun)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("metamorphose is a library: from metamorphose import new_artifact, metamorphose, STAGES")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
