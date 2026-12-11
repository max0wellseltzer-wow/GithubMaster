"""Feeds a ledger's verify command 8 malformed rows and prints the ones it accepts.

    python tolerance.py "LEDGER_CMD"     the command is run as: LEDGER_CMD <temp ledger file>; exit 0 = row accepted
    python tolerance.py --selftest

Each bad row goes to a temp file alone (header row plus the bad one); the real ledger is never opened.
Exit 1 when any bad row passes.
"""

import datetime
import json
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

GOOD = {"id": "r1", "t": "2026-01-01T00:00:00", "arm": "a", "verdict": "RIGHT", "usd": 0.1}
FUTURE = (datetime.date.today() + datetime.timedelta(days=3650)).isoformat() + "T00:00:00"
BAD = {
    "missing id": {k: v for k, v in GOOD.items() if k != "id"},
    "missing time": {k: v for k, v in GOOD.items() if k != "t"},
    "future date": {**GOOD, "t": FUTURE},
    "bad date": {**GOOD, "t": "not-a-date"},
    "negative cost": {**GOOD, "usd": -1},
    "text cost": {**GOOD, "usd": "free"},
    "empty arm": {**GOOD, "arm": ""},
    "unknown verdict": {**GOOD, "verdict": "MAYBE"},
}


def accepted(cmd: str, rows: dict = BAD) -> list:
    out = []
    with tempfile.TemporaryDirectory() as d:
        for name, row in rows.items():
            path = Path(d) / "ledger.jsonl"
            path.write_text(json.dumps(GOOD | {"id": "r0"}) + "\n" + json.dumps(row) + "\n", encoding="utf-8")
            try:
                done = subprocess.run([*shlex.split(cmd), str(path)], capture_output=True, timeout=30)
            except (OSError, subprocess.TimeoutExpired):
                continue
            out += [name] * (done.returncode == 0)
    return out


def selftest() -> int:
    d = Path(tempfile.mkdtemp())
    lax = d / "lax.py"      # accepts anything that is JSON
    lax.write_text("import json,sys\n[json.loads(x) for x in open(sys.argv[1])]\n", encoding="utf-8")
    strict = d / "strict.py"
    strict.write_text("import json,sys\nr=[json.loads(x) for x in open(sys.argv[1])][-1]\n"
                      "assert r.get('id') and r.get('arm') and r.get('verdict') in ('RIGHT','WRONG') and r['t'] < '2030'\n"
                      "assert isinstance(r['usd'],(int,float)) and r['usd']>=0\n", encoding="utf-8")
    half = d / "half.py"    # checks only the id
    half.write_text("import json,sys\nr=[json.loads(x) for x in open(sys.argv[1])][-1]\nassert r.get('id')\n", encoding="utf-8")
    py = f"{shlex.quote(sys.executable)} -S -B"
    bad = ["a lax command passed fewer than 8"] * (len(accepted(f"{py} {shlex.quote(str(lax))}")) != 8)
    bad += ["a strict command passed a bad row"] * (accepted(f"{py} {shlex.quote(str(strict))}") != [])
    got = accepted(f"{py} {shlex.quote(str(half))}")
    bad += ["a half-strict command was misjudged"] * (len(got) != 7 or "missing id" in got)
    bad += ["a missing command counted as accepting"] * (accepted("/no/such/cmd") != [])
    for item in bad:
        print("  " + item)
    print("TOLERANCE FAILED" if bad else "TOLERANCE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        sys.exit('usage: tolerance.py "LEDGER_CMD"')
    passed = accepted(sys.argv[1])
    print("\n".join(f"accepted: {n}" for n in passed) or "all 8 bad rows refused")
    sys.exit(1 if passed else 0)
