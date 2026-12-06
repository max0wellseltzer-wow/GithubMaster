"""Tokens spent per catch, by task kind, from a tries ledger (JSON lines: kind, tokens, caught).

    python payoff.py LEDGER       prints kind, runs, tokens, catches, tokens per catch; then the kinds that caught nothing
    python payoff.py --selftest
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def tally(text: str) -> dict:
    kinds: dict = {}
    for line in text.splitlines():
        try:
            row = json.loads(line)
            kind, tokens, caught = str(row["kind"]), float(row["tokens"]), float(row.get("caught", 0))
        except (ValueError, KeyError, TypeError, AttributeError):
            continue                                   # a cut or foreign line is not a row
        n = kinds.setdefault(kind, [0, 0.0, 0.0])
        n[0] += 1
        n[1] += tokens
        n[2] += caught
    return kinds


def report(kinds: dict) -> list:
    out = [f"{k}: {n[0]} runs, {n[1]:.0f} tokens, {n[2]:.0f} caught, " +
           (f"{n[1] / n[2]:.0f} tokens per catch" if n[2] else "no catch") for k, n in sorted(kinds.items())]
    dead = sorted(k for k, n in kinds.items() if not n[2])
    return out + ([f"caught nothing: {', '.join(dead)}"] if dead else [])


def selftest() -> int:
    rows = [{"kind": "edit", "tokens": 1000, "caught": 1}, {"kind": "edit", "tokens": 500, "caught": 0},
            {"kind": "edit", "tokens": 500, "caught": 1}, {"kind": "doc", "tokens": 300, "caught": 0}]
    text = "\n".join(json.dumps(r) for r in rows) + '\n{"kind": "cut'
    out = report(tally(text))
    bad = ["edit cost per catch is not 1000"] * ("edit: 3 runs, 2000 tokens, 2 caught, 1000 tokens per catch" not in out)
    bad += ["a catch-less kind was not named"] * ("caught nothing: doc" not in out)
    bad += ["a cut line was counted"] * (tally(text)["edit"][0] != 3)
    bad += ["a clean ledger named a dead kind"] * any(x.startswith("caught nothing") for x in report(tally(json.dumps(rows[0]))))
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "l").write_text(text, encoding="utf-8")
        said = subprocess.run([sys.executable, "-S", "-B", __file__, str(Path(d) / "l")], capture_output=True, text=True).stdout
    bad += ["the command printed nothing useful"] * ("caught nothing: doc" not in said)
    for item in bad:
        print("  " + item)
    print("PAYOFF FAILED" if bad else "PAYOFF OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        sys.exit("usage: payoff.py LEDGER")
    try:
        text = Path(sys.argv[1]).read_text(encoding="utf-8-sig")
    except OSError as e:
        sys.exit(f"payoff: {e}")
    print("\n".join(report(tally(text))))
