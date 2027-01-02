"""deck fire: hold a derivation to Controlled Fire by code (FILE [--evidence FILE]); done CHANGES_FILE: fixed point or not; gate OBSTRUCTION --objects A,B: the next-gate prompt"""
import pathlib

from deck.commands._kit import _flag, _json, p

USAGE = "deck fire FILE [--evidence FILE] | deck fire done CHANGES_FILE | deck fire gate OBSTRUCTION --objects A,B"
JOB = "work"
TOOL = None
EXAMPLES = [(["gate", "bound the lag-12 variance", "--objects", "r_t,HAC"], "Single gate: bound the lag-12 variance")]
COVERED_BY = ("tests/test_fire_exp.py",)


def _read(f: str) -> str:
    return pathlib.Path(f).read_text(encoding="utf-8", errors="replace")


def run(a: list, as_json: bool) -> int:
    from deck.work import fire
    if not a:
        p("usage: " + USAGE)
        return 2
    if a[0] == "gate":
        objs = [x for x in _flag(a, "--objects", "").split(",") if x]
        words = [x for x in a[1:] if not x.startswith("--") and x != _flag(a, "--objects", "")]
        p(fire.next_gate(" ".join(words), objs))
        return 0
    if a[0] == "done":
        got = fire.termination(fire.parse_changes(_read(a[1])))
        if as_json:
            _json(got)
        else:
            p(got["verdict"] + "  " + ", ".join(f"{k.lower()} {v}" for k, v in got["counts"].items()))
            for lab, why in got["remaining"]:
                p(f"  open {lab}: {why}")
        return 0 if not got["remaining"] else 1
    ev = _flag(a, "--evidence", "")
    got = fire.check(_read(a[0]), _read(ev) if ev else "")
    if as_json:
        _json(got)
    else:
        p("Controlled Fire: " + ("clean" if got["ok"] else f"{len(got['issues'])} issue(s)") + f"  grades {got['grades']}")
        for i in got["issues"]:
            p("  - " + i)
    return 0 if got["ok"] else 1
