"""ledger.run: Append one run and what was decided from it to the repo ledger, one command.

    python .claude/hooks/ledger_run.py add --arm A --task T --model M --verdict RIGHT --usd 0.4 \
        [--row JSON] [--transcript PATH] [--decided "cut" [--because WHY]] [--file config/ledger.md]
    python ledger_run.py --selftest

Why: card 001 (bred from proof rule 7, "every run is recorded", and F5, a helper's cost outside the row). Run and
decision were two calls of ledger.record; here one process writes the run row and, with --decided, the decision
row, both in the change-log form of card 002 (config/ledger.md). It adds nothing of its own to the file format:
ledger.record's write() does the locking, so two processes at once lose no row and repeat none.
Builds the core only: --verdict (RIGHT or WRONG) is required because ledger.record needs it; a duplicate run is not
detected (each call is a run); the 200-add floor is run as 2 x 15 in the selftest.
Cost every session: 0 at start, 0 hook runs. One process a recorded run.
Measured: not measured.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def ledger():
    for path in (HERE / "ledger.py", HERE.parent / "ledger.record" / "ledger.py"):
        if path.is_file():
            spec = importlib.util.spec_from_file_location("ledger_record", path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
    raise SystemExit("REFUSED: ledger.py (ledger.record) is not beside this script; install ledger.run again")


def main(argv: list[str]) -> int:
    if argv[:1] != ["add"]:
        print(__doc__.split("\n\n")[1])
        return 2
    rest, mod = argv[1:], ledger()
    decided = [rest[i + 1] for i, a in enumerate(rest[:-1]) if a == "--decided"]
    because = [rest[i + 1] for i, a in enumerate(rest[:-1]) if a == "--because"]
    base = [a for i, a in enumerate(rest) if a not in ("--decided", "--because") and (i == 0 or rest[i - 1] not in ("--decided", "--because"))]
    code = mod.main(["add", *base])
    if code or not decided:
        return code
    keep = [a for i, a in enumerate(base) if a in ("--file", "--task", "--model", "--arm") or (i and base[i - 1] in ("--file", "--task", "--model", "--arm"))]
    return mod.main(["decide", *keep, "--decided", decided[-1], *(["--because", because[-1]] if because else [])])


def selftest() -> int:
    import subprocess                            # the selftest's alone: each of its 36 runs, and every real add,
    import tempfile                              # skips their import
    bad, tmp = [], Path(tempfile.mkdtemp())
    ledger_file = tmp / "ledger.md"
    me = [sys.executable, "-B", str(Path(__file__).resolve()), "add", "--file", str(ledger_file), "--task", "t", "--model", "m", "--verdict", "RIGHT"]
    first = subprocess.run([*me, "--arm", "a", "--decided", "cut", "--because", "COSTS"], capture_output=True, text=True)
    text = ledger_file.read_text(encoding="utf-8") if ledger_file.is_file() else ""
    bad += [f"one command did not write a run and a decision: {first.stdout}{first.stderr}"[:200]] * (" run " not in text.replace("|", " ") or "cut" not in text)
    bad += ["a bad verdict was accepted"] * (subprocess.run([*me[:-1], "MAYBE", "--arm", "b"], capture_output=True, text=True).returncode == 0)
    procs = [subprocess.Popen([*me, "--arm", f"p{k}-{n}"], stdout=subprocess.DEVNULL) for k in range(2) for n in range(15)]
    for p in procs:
        p.wait()
    rows = [line for line in ledger_file.read_text(encoding="utf-8").splitlines() if "|run|" in line.replace(" ", "") or "| run |" in line]
    bad += [f"30 racing adds gave {len(rows)} run rows, not 31"] * (len(rows) != 31)
    plain = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve())], capture_output=True, text=True)
    bad += [f"no verb: exit {plain.returncode}"] * (plain.returncode != 2 or "ledger_run.py add" not in plain.stdout)
    short = subprocess.run([*me[:4], "--file", str(tmp / "short.md"), "--arm", "a", "--verdict", "RIGHT"], capture_output=True, text=True)
    bad += [f"a run with no task or model was written: exit {short.returncode}"] * (short.returncode == 0 or (tmp / "short.md").is_file())
    far = tmp / "reason.md"
    one = subprocess.run([*me[:4], "--file", str(far), "--task", "t", "--model", "m", "--arm", "a", "--verdict", "WRONG",
                          "--decided", "drop", "--because", "too slow"], capture_output=True, text=True)
    text2 = far.read_text(encoding="utf-8") if far.is_file() else ""
    bad += [f"a decision with its reason: exit {one.returncode} {one.stderr[-100:]}"] * (one.returncode != 0 or "drop" not in text2 or "too slow" not in text2)
    bad += ["the WRONG verdict was not kept"] * ("WRONG" not in text2)
    redo = subprocess.run([*me[:4], "--file", str(far), "--task", "t", "--model", "m", "--arm", "a", "--verdict", "WRONG",
                           "--decided", "keep"], capture_output=True, text=True)
    bad += [f"a changed decision with no reason was accepted: exit {redo.returncode}"] * (redo.returncode == 0)
    print("\n".join("  " + b for b in bad))
    print("LEDGER RUN FAILED" if bad else "LEDGER RUN OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
