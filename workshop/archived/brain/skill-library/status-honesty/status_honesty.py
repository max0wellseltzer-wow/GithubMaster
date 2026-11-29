"""Flag status claims that cite no evidence. A line that says MET, DONE, PASSED, green, verified, fixed, landed or
"all N pass" must carry evidence on the same line: a commit sha (7-40 hex), a receipt path (receipts/...), a run
marker (rc=0, "run on", "printed"), or a named check output ("CHECK PASSED" with a sha). Lines already worded as
FOUND (located, not run), RECORDED (a record says so) or OPEN pass. Each flag suggests the honest word.

    python status_honesty.py REPORT.md
    python status_honesty.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

CLAIM = re.compile(r"\b(MET|DONE|PASSED|green|verified|landed|all \d+ pass(?:ed)?)\b"
                   r"|(?:\b(?:is|was|now|been|got)\s+)(fixed)\b|\b(fixed)(?=\s+(?:in|at|by)\b)")   # "fixed point" is no claim
EVIDENCE = re.compile(r"\b[0-9a-f]{7,40}\b|receipts/|\brc=0\b|\brun on\b|\bprinted\b|#issuecomment-\d+")
REQUIREMENT = re.compile(r"\bdone when\b|\bwhen\b|\bif\b|\bmust\b|\buntil\b|\bonly\b|\bnever\b|\bnothing\b|\bnot\b"
                         r"|\bafter\b|\bbefore\b", re.I)    # a rule, a condition or a negation: not a claim
QUOTED = re.compile(r"`[^`]*`|\"[^\"]*\"")                    # code spans and quoted words are not this file's claims
HONEST = re.compile(r"\b(FOUND|RECORDED|OPEN|NOT_RUN|not run|not yet run|expected)\b")
SUGGEST = {"MET": "FOUND (located, goal not measured) or MET with the run's sha",
           "DONE": "RECORDED (cite the record) or OPEN", "PASSED": "cite the run: sha or receipt",
           "green": "RECORDED green at <sha> (say whether it was re-run)", "verified": "say how: command + output",
           "fixed": "fixed in <sha>", "landed": "landed at <sha>"}


def scan(text: str) -> list[tuple[int, str, str]]:
    out = []
    in_code = False
    for n, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code or line.lstrip().startswith(">"):          # a quoted prompt or instruction block
            continue
        bare = QUOTED.sub(" ", line)
        for m in CLAIM.finditer(bare):
            if EVIDENCE.search(line) or HONEST.search(line) or REQUIREMENT.search(bare):
                break
            word = next(g for g in m.groups() if g)
            out.append((n, word, SUGGEST.get(word, "cite the run or say RECORDED / OPEN")))
            break
    return out


def _selftest() -> int:
    t = ("Wave 3 is green.\nWave 3 recorded green at d989e87.\nM2 MET\nM2 FOUND (tests not run)\n"
         "check PASSED, rc=0\nall 12 passed\n```\nprint('DONE')\n```\nGT37 landed at f652a81\n"
         "- done when: green, pushed, killed\n"
         "the fixed point is stable; 64 fixed probe inputs\n> 3. show it green after the change\n"
         "the summary `baseline green in 3 s` stays\nnothing is landed before it\nthe bug is fixed in the parser\n")
    got = [(n, w) for n, w, _ in scan(t)]
    want = [(1, "green"), (3, "MET"), (6, "all 12 passed"), (16, "fixed")]
    ok = got == want
    print(f"SELFTEST {'PASS 1/1' if ok else 'FAIL'}" + ("" if ok else f" got {got}"))
    return 0 if ok else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(_selftest())
    rows = scan(Path(sys.argv[1]).read_text(encoding="utf-8"))
    for n, w, s in rows[:200]:
        print(f"L{n:<5} {w:<14} -> {s}")
    print(f"unbacked_claims={len(rows)}")
    sys.exit(0 if not rows else 1)
