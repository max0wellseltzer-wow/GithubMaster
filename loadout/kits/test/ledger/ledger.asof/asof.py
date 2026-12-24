"""What did the ledger say at a commit or date, and which row said so? Answered by code, no model.

    python asof.py <commit or date> [--file config/ledger.md]
    python asof.py --selftest

Reads the L2 log of ledger.record's file (date|kind|task|model|arm|value|usd|transcript|reason). A commit is turned
into its commit date (local-time digits, the zone dropped); a date `YYYY-MM-DD` means the end of that day. For each
(kind, task, model, arm) the latest row at or before the cut is printed with its line number in the file.
Core only: a row is tied to a commit by its date, not by a commit id of its own. Standard library only.
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

DATE = re.compile(r"\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2})?)?\Z")


def cut(what: str, cwd: Path) -> str:
    """The cut-off as a sortable string, or "" when `what` is neither a date nor a commit of this repo."""
    if DATE.match(what):
        return what + ("T99" if len(what) == 10 else "")
    done = subprocess.run(["git", "log", "-1", "--format=%cI", what + "^{commit}"], cwd=cwd, capture_output=True, text=True)
    return done.stdout.strip()[:19] if done.returncode == 0 and done.stdout.strip() else ""


def asof(text: str, until: str) -> list:
    """Latest row at or before `until` for each key: [(line number, fields)], in file order."""
    best, on = {}, False
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            on = line.startswith("## L2")
            continue
        f = line.split("|", 8)
        if on and len(f) == 9 and f[0] <= until:
            best[tuple(f[1:5])] = (n, f)
    return sorted(best.values())


def selftest() -> int:
    log = ("# Ledger\n## L2 log (x)\n2026-11-01T10:00:00|run|t1|m|a|WRONG|0.5||{}\n2026-11-03T10:00:00|run|t1|m|a|RIGHT|0.4||{}\n"
           "2026-11-02T09:00:00|decide|t1|m|a|cut|||COSTS\n")
    bad = []
    one = asof(log, cut("2026-11-02", Path(".")))
    bad += ["asof 11-02 should give the first run"] * (not any(f[5] == "WRONG" for _, f in one) or any(f[5] == "RIGHT" for _, f in one))
    bad += ["asof 11-02 missed the decision"] * (not any(f[1] == "decide" for _, f in one))
    two = asof(log, cut("2026-11-30", Path(".")))
    bad += ["asof later date should give the changed row"] * (not any(f[5] == "RIGHT" for _, f in two))
    bad += ["row number wrong"] * (dict((f[5], n) for n, f in two).get("RIGHT") != 4)
    bad += ["silent case: a date before every row gave rows"] * bool(asof(log, "2026-01-01T99"))
    bad += ["a name that is no commit was taken"] * (cut("no-such-commit-zz", Path(tempfile.gettempdir())) != "")
    for item in bad:
        print("  " + item)
    print("ledger.asof FAILED" if bad else "ledger.asof OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    path = Path(argv[argv.index("--file") + 1] if "--file" in argv else "config/ledger.md")
    words = [a for a in argv if a != "--file" and a != str(path)]
    if not words or not path.is_file():
        print("usage: asof.py <commit or date> [--file config/ledger.md]" + ("" if path.is_file() else f"   (no file {path})"))
        return 2
    until = cut(words[0], Path.cwd())
    if not until:
        print(f"REFUSED: {words[0]} is neither a date nor a commit of this repo")
        return 1
    for n, f in asof(path.read_text(encoding="utf-8-sig"), until):
        print(f"line {n}: " + " | ".join(f[:6]) + (f" | {f[8]}" if f[8] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
