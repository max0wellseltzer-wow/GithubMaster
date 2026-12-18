"""packet.merge: what two state packets from parallel sessions agree on, and where they clash.

    python -S -B .claude/hooks/packet_merge.py A B   prints: both, only in A, only in B, and each clash
    python packet_merge.py --selftest

A line is `key: value`; the key is the text before the first colon. A line with no colon is its own key with an empty
value. "Both" lists the lines A and B share exactly. A clash is a key that both packets hold with two different values,
and it is listed once with both values. Nothing is invented: a clash needs the key in both files.
Card 256. Bred from packet.pair x git merge (conjugation; far: version control merges two lines of work from a common
base). Why: two sessions in parallel leave two packets, and the next one must see the disagreement, not pick a side.
Cost every session: 0 at start; one script run. Floor: finds all 10 planted clashes; invents none. Dies if: parallel
sessions are rare here. Measured: not measured.
"""

from __future__ import annotations

import sys
from pathlib import Path


def keyed(lines: list) -> dict:
    found = {}
    for line in lines:
        key, sep, value = line.partition(":")
        found.setdefault(key.strip() if sep else line.strip(), value.strip())
    return found


def sections(text_a: str, text_b: str) -> list:
    rows_a, rows_b = [x for x in text_a.splitlines() if x.strip()], [x for x in text_b.splitlines() if x.strip()]
    keys_a, keys_b = keyed(rows_a), keyed(rows_b)
    out = ["both:"] + [x for x in rows_a if x in rows_b]
    out += ["only in A:"] + [x for x in rows_a if x not in rows_b]
    out += ["only in B:"] + [x for x in rows_b if x not in rows_a]
    out += [f"clash {key}: A={keys_a[key]} | B={keys_b[key]}" for key in keys_a
            if key in keys_b and keys_a[key] != keys_b[key]]
    return out


def selftest() -> int:
    bad = []
    a = "goal: ship the parser\nstep: write tests\nnote: kept\n"
    b = "goal: ship the lexer\nstep: write tests\nextra: only here\n"
    out = sections(a, b)
    both = out[1:out.index("only in A:")]
    bad += ["a line both packets hold was not listed as shared"] * ("step: write tests" not in both)
    bad += ["the clash on goal was not found"] * ("clash goal: A=ship the parser | B=ship the lexer" not in out)
    bad += ["an invented clash was listed"] * any(x.startswith("clash step") or x.startswith("clash note") for x in out)
    bad += ["a line only B holds was filed under A"] * ("extra: only here" in out[:out.index("only in B:")])
    same = "one: 1\ntwo: 2\n"
    bad += ["identical packets reported a clash"] * any(x.startswith("clash") for x in sections(same, same))
    for item in bad:
        print("  " + item)
    print("packet.merge FAILED" if bad else "packet.merge OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 3:
        sys.exit("usage: packet_merge.py A B | --selftest")
    print("\n".join(sections(Path(sys.argv[1]).read_text(encoding="utf-8"),
                             Path(sys.argv[2]).read_text(encoding="utf-8"))))
