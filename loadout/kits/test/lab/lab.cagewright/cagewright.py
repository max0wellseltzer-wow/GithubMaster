"""Holds a piece's BINDING block to its form, the Cagewright design step.

    python cagewright.py check <file>      exit 0 if every BINDING block in the file is well formed, else 1 with the faults
    python cagewright.py --selftest

A block starts at a line `BINDING` and runs to the next blank line:
    KILL: <name of what is banned>           exactly one, named
    RESTRICT: <a banned design>              at most three
    ANCHOR: <selftest|floor|kill test>: <what proves the piece>      exactly one
The anchor is the piece's proof, so no restriction may target it: a restriction that names the anchor's kind or one
of its words of 6+ letters is a fault (word overlap, a blunt test).
"""

import re
import sys

KINDS = ("selftest", "floor", "kill test")


def faults(block: list) -> list:
    got = {"KILL": [], "RESTRICT": [], "ANCHOR": []}
    for line in block:
        key, _, rest = line.partition(":")
        if key.strip() in got:
            got[key.strip()].append(rest.strip())
    bad = []
    bad += ["needs exactly one named KILL"] * (len(got["KILL"]) != 1 or len(got["KILL"][0]) < 3)
    bad += [f"{len(got['RESTRICT'])} restrictions, at most 3"] * (len(got["RESTRICT"]) > 3)
    if len(got["ANCHOR"]) != 1:
        return bad + ["needs exactly one ANCHOR"]
    kind, _, what = got["ANCHOR"][0].partition(":")
    if kind.strip().lower() not in KINDS or len(what.strip()) < 3:
        return bad + [f"ANCHOR must read '<{'|'.join(KINDS)}>: <what proves it>'"]
    keys = {kind.strip().lower()} | set(re.findall(r"[a-z]{6,}", what.lower()))
    for r in got["RESTRICT"]:
        hit = sorted(k for k in keys if k in r.lower())
        bad += [f"restriction '{r}' targets the anchor ({', '.join(hit)})"] * bool(hit)
    return bad


def check(text: str) -> list:
    blocks, cur = [], None
    for line in text.splitlines():
        if line.strip() == "BINDING":
            cur = []
            blocks.append(cur)
        elif cur is not None and not line.strip():
            cur = None
        elif cur is not None:
            cur.append(line)
    return ["no BINDING block"] if not blocks else [f for b in blocks for f in faults(b)]


def selftest() -> int:
    ok = "BINDING\nKILL: the shared cache\nRESTRICT: no hooks\nRESTRICT: no files over 50 lines\nANCHOR: selftest: refusal of a dirty tree\n"
    bad = []
    bad += ["a good block was refused"] * bool(check(ok))
    bad += ["no block passed"] * (check("nothing here") == [])
    bad += ["4 restrictions passed"] * (not check(ok.replace("ANCHOR", "RESTRICT: a\nRESTRICT: b\nANCHOR")))
    bad += ["missing KILL passed"] * (not check(ok.replace("KILL: the shared cache\n", "")))
    bad += ["anchor targeted by kind passed"] * (not check(ok.replace("no hooks", "no selftest at all")))
    bad += ["anchor targeted by word passed"] * (not check(ok.replace("no hooks", "never refusal of anything")))
    bad += ["bad anchor kind passed"] * (not check(ok.replace("ANCHOR: selftest", "ANCHOR: vibes")))
    for item in bad:
        print("  " + item)
    print("LAB CAGEWRIGHT FAILED" if bad else "LAB CAGEWRIGHT OK")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    if a[:1] != ["check"] or len(a) < 2:
        sys.exit("usage: cagewright.py check <file>")
    try:
        found = check(open(a[1], encoding="utf-8").read())
    except OSError:
        sys.exit("REFUSED: give a readable file")
    print("\n".join(found) or "cagewright: BINDING ok")
    sys.exit(1 if found else 0)
