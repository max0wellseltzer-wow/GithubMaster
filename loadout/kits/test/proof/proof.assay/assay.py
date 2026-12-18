"""proof.assay: Re-checks three random cited path:line marks of an answer and prints how many quoted texts are really there.

    python -S -B .claude/hooks/assay.py ANSWER      ANSWER is a file, or the text itself; prints held/N; exit 0 when all held
    python assay.py --selftest

A cite is a backticked `path:line` followed on the same line by the quoted text in double quotes, for example
`src/app.py:12` "def main():". Paths are read from the current folder. A fixed seed (1) picks up to three cites, so a
run is the same on the same answer; a file or a line that does not exist, or a quote not on that line, is MISSING.
Only the picked files are opened: three file reads a run, never the whole answer's sources.
Why: card 106 (bred from `assayer` x `ledger.grades`, graft): the assayer takes a sample and tests it; grades sets a grade
by evidence; this child re-checks three cited lines and sets the grade from how many hold. Its own error bar, measured on
30 answers: not measured; the card asks for at least 27 of 30 agreeing with a full check.
Cost every session: 0 at start; three file reads a run. Stdlib only. Measured: not measured.
"""

import random
import re
import sys
import tempfile
from pathlib import Path

CITE = re.compile(r'`([^`\s]+):(\d+)`\s*"([^"]+)"')
SAMPLE = 3


def cites(text: str) -> list:
    return [(path, int(line), quote) for path, line, quote in CITE.findall(text)]


def held(path: str, line: int, quote: str) -> bool:
    """True when the file exists, has that line, and the quote is on it (spaces folded)."""
    target = Path(path)
    if not target.is_file():
        return False
    lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    if not 1 <= line <= len(lines):
        return False
    return " ".join(quote.split()) in " ".join(lines[line - 1].split())


def assay(text: str) -> tuple:
    """(held, checked, report lines) for a sample of up to SAMPLE cites, picked by the fixed seed."""
    found = cites(text)
    picked = random.Random(1).sample(found, min(SAMPLE, len(found)))
    rows = [f"{'held' if held(p, n, q) else 'MISSING'} {p}:{n}" for p, n, q in picked]
    return sum(held(p, n, q) for p, n, q in picked), len(picked), rows


def main(arg: str) -> int:
    source = Path(arg)
    text = source.read_text(encoding="utf-8", errors="replace") if source.is_file() else arg
    count, total, rows = assay(text)
    for row in rows:
        print(row)
    print(f"held {count}/{total}" if total else "held 0/0: no cites in the answer")
    return 0 if total and count == total else 1


def selftest() -> int:
    import os
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        here = os.getcwd()
        os.chdir(tmp)
        try:
            Path("app.py").write_text("import os\ndef main():\n    return 1\n", encoding="utf-8")
            good = 'Entry is `app.py:2` "def main():" and returns `app.py:3` "return 1".'
            bad += [f"a true answer scored {assay(good)[0]}/{assay(good)[1]}"] * (assay(good)[:2] != (2, 2))
            wrong = 'Entry is `app.py:2` "def other():" here.'
            bad += ["a quote not on its line was held"] * (assay(wrong)[0] != 0)
            far = 'Line `app.py:99` "def main():" does not exist.'
            bad += ["a line past the end was held"] * (assay(far)[0] != 0)
            bad += ["an answer with no cites was not refused"] * (main("no cites here") != 1)
            bad += ["a true answer exited nonzero"] * (main(good) != 0)
        finally:
            os.chdir(here)
    for item in bad:
        print("  " + item)
    print("proof.assay FAILED" if bad else "proof.assay OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        sys.exit("usage: assay.py ANSWER")
    sys.exit(main(sys.argv[1]))
