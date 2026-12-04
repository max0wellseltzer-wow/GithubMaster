"""Runs a command N times and reports the exit codes and the output lines that differ between runs.

    python -S -B .claude/hooks/twice_diff.py [--runs N] -- <command>
    python twice_diff.py --selftest

A test or build that gives different answers on the same code is nondeterministic: order, time, randomness,
leftover state. Each run's stdout and stderr are masked first (timestamps, durations, 0x addresses, long hex ids)
so only real differences remain. Exit 0 when every run agrees, 1 when exit codes or lines differ, 2 on bad usage.
"""

from __future__ import annotations

import argparse
import difflib
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]   # installed, then in GithubMaster
import hookkit as kit  # noqa: E402

SHOWN = 20          # differing lines listed at most
MASKS = [(re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:[.,]\d+)?(?:Z|[+-]\d\d:?\d\d)?"), "<time>"),
         (re.compile(r"\b\d\d:\d\d:\d\d(?:[.,]\d+)?\b"), "<time>"),
         (re.compile(r"\b\d+(?:\.\d+)?\s?(?:ms|us|µs|ns|s|sec|secs|seconds|min)\b"), "<duration>"),
         (re.compile(r"\b0x[0-9a-fA-F]+\b"), "<addr>"),
         (re.compile(r"\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{12,}\b"), "<hex>")]


def mask(text: str) -> list:
    for pattern, word in MASKS:
        text = pattern.sub(word, text)
    return text.splitlines()


def once(command: str, timeout: float | None = None) -> tuple[int, list]:
    """(exit code, masked lines); a run past `timeout` seconds is stopped and reads as exit code -9."""
    try:
        done = subprocess.run(command, shell=True, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return -9, ["(stopped: ran past the time limit)"]
    return done.returncode, mask(done.stdout + done.stderr)


def compare(command: str, runs: int = 2, timeout: float | None = None) -> tuple[list, list]:
    """(exit codes, the lines that differ from run 1 as '+ run k: line' / '- run 1: line')."""
    results = [once(command, timeout) for _ in range(runs)]
    diff = []
    for number, (_, lines) in enumerate(results[1:], 2):
        for row in difflib.unified_diff(results[0][1], lines, lineterm="", n=0):
            if row[:1] in "+-" and row[:3] not in ("+++", "---"):
                diff.append(f"{row[0]} run {1 if row[0] == '-' else number}: {row[1:]}")
    return [code for code, _ in results], diff


def selftest() -> int:
    top = kit.sandbox()
    flaky = top / "flaky.py"
    flaky.write_text("import random, time\nprint('stable', time.strftime('%H:%M:%S'), hex(id(1)))\n"
                     "print('roll', random.random())\n", encoding="utf-8")
    steady = top / "steady.py"
    steady.write_text("import time\nprint('ok', time.strftime('%H:%M:%S'), '0x7f3a1c', 'took 1.2s')\n", encoding="utf-8")
    codes, diff = compare(f'"{sys.executable}" -S -B "{flaky}"', 3)
    bad = ["random line not found"] * (not any("roll" in row for row in diff))
    bad += ["timestamp or address not masked"] * any("stable" in row for row in diff)
    bad += ["exit codes lost"] * (codes != [0, 0, 0])
    codes, diff = compare(f'"{sys.executable}" -S -B "{steady}"')
    bad += ["steady command reported as different"] * bool(diff)
    codes, diff = compare(f'"{sys.executable}" -S -B -c "import random,sys; sys.exit(random.randint(0,1)*0)" && exit 3')
    bad += ["exit code not reported"] * (codes != [3, 3])
    count = top / "count.txt"
    seq = top / "seq.py"
    seq.write_text(f"import pathlib\np = pathlib.Path({str(count)!r})\nn = int(p.read_text()) + 1 if p.exists() else 1\n"
                   "p.write_text(str(n))\nprint('same')\nprint('line' + str(n))\n", encoding="utf-8")
    codes, diff = compare(f'"{sys.executable}" -S -B "{seq}"')
    bad += ["diff rows not exact (a header leaked or a row lost)"] * (diff != ["- run 1: line1", "+ run 2: line2"])
    bad += ["a duration was not masked"] * (mask("took 1.5s and 20 ms in 3 min") != ["took <duration> and <duration> in <duration>"])
    bad += ["a hex id was not masked"] * (mask("id 3f9a1c2b7d4e5a60 end") != ["id <hex> end"])
    bad += ["an address was not masked"] * (mask("at 0x7f3a1c") != ["at <addr>"])
    bad += ["a short word was masked as hex"] * (mask("deadbeef 123456789012") != ["deadbeef 123456789012"])
    code, lines = once(f'"{sys.executable}" -S -B -c "import time; time.sleep(30)"', 0.5)
    bad += ["a timeout was not read as exit -9"] * (code != -9 or "time limit" not in " ".join(lines))
    code, lines = once(f'"{sys.executable}" -S -B -c "import sys; sys.exit(4)"', 30)
    bad += ["a normal exit code lost"] * (code != 4)
    old, out = sys.argv, __import__("io").StringIO()
    try:
        for argv in (["x", "--runs", "1", "--", "echo", "hi"], ["x", "--runs", "3"], ["x", "--runs", "3", "--"], ["x"]):
            sys.argv = argv
            with __import__("contextlib").redirect_stdout(out):
                bad += [f"main did not refuse {argv[1:]}"] * (main() != 2)
        sys.argv = ["x", "--runs", "2", "--", "echo", "hi"]
        with __import__("contextlib").redirect_stdout(out):
            bad += ["main refused a good call"] * (main() != 0)
    finally:
        sys.argv = old
    return kit.report("TWICE DIFF", bad)


def main() -> int:
    cut = sys.argv.index("--") if "--" in sys.argv else len(sys.argv)
    ask = argparse.ArgumentParser(description="run a command N times and show what differs")
    ask.add_argument("--runs", type=int, default=2)
    got = ask.parse_args(sys.argv[1:cut])
    command = " ".join(sys.argv[cut + 1:])
    if not command or got.runs < 2:
        print("usage: twice_diff.py [--runs N>=2] -- <command>")
        return 2
    codes, diff = compare(command, got.runs)
    print(f"{got.runs} runs, exit codes {codes}: " + ("exit codes differ" if len(set(codes)) > 1 else "same exit code"))
    print("\n".join(diff[:SHOWN]) + (f"\n... and {len(diff) - SHOWN} more" if len(diff) > SHOWN else "")
          if diff else "output identical after masking times, durations and addresses")
    return 1 if diff or len(set(codes)) > 1 else 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main())
