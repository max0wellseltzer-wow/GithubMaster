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
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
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


def compare(command: str, runs: int = 2, timeout: float | None = None, first: tuple | None = None) -> tuple[list, list]:
    """(exit codes, the lines that differ from run 1 as '+ run k: line' / '- run 1: line'). `first`: run 1's
    (exit code, masked lines), already run by the caller (deep.check's capped run, 2026-12-13); only the rest run here."""
    results = ([first] if first else []) + [once(command, timeout) for _ in range(runs - bool(first))]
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
    me = [sys.executable, "-S", "-B", str(Path(__file__).resolve())]
    cli = lambda *w: subprocess.run([*me, *w], capture_output=True, text=True, timeout=120)  # noqa: E731
    py = f'"{sys.executable}" -S -B'
    same = cli("--", f"{py} -c \"print('x')\"")
    bad += [f"agreeing command: {same.returncode} {same.stdout!r}"] * (same.returncode != 0 or not same.stdout.startswith("2 runs, exit codes [0, 0]: same exit code\n")
                                                                       or "output identical after masking" not in same.stdout)
    rolls = cli("--runs", "3", "--", f"{py} \"{flaky}\"")
    bad += [f"differing command: {rolls.returncode} {rolls.stdout!r}"] * (rolls.returncode != 1 or not rolls.stdout.startswith("3 runs, exit codes [0, 0, 0]: same exit code\n")
                                                                          or "+ run 2: roll" not in rolls.stdout or "+ run 3: roll" not in rolls.stdout or "- run 1: roll" not in rolls.stdout)
    (top / "alt.py").write_text("import pathlib, sys\nm = pathlib.Path('alt.n')\nn = int(m.read_text()) if m.exists() else 0\nm.write_text(str(n + 1))\nsys.exit(n % 2)\n", encoding="utf-8")
    alt = subprocess.run([*me, "--", f"{py} alt.py"], capture_output=True, text=True, cwd=top, timeout=120)
    bad += [f"exit codes that differ: {alt.returncode} {alt.stdout!r}"] * (alt.returncode != 1 or not alt.stdout.startswith("2 runs, exit codes [0, 1]: exit codes differ\n"))
    for words in ((), ("--",), ("--runs", "1", "--", "echo", "x")):
        gave = cli(*words)
        bad += [f"{words}: not exit 2 with a usage line ({gave.returncode})"] * (gave.returncode != 2 or "usage: twice_diff.py" not in gave.stdout)
    (top / "many.py").write_text("import random\nfor n in range(30):\n    print('line', n, random.random())\n", encoding="utf-8")
    many = subprocess.run([*me, "--", f"{py} many.py"], capture_output=True, text=True, cwd=top, timeout=120)
    bad += [f"a long difference was not cut to {SHOWN} lines and counted"] * (
        many.stdout.count("\n") != 1 + SHOWN + 1 or "... and 40 more" not in many.stdout)
    slow = once(f'"{sys.executable}" -c "import time; time.sleep(30)"', 0.5)
    bad += [f"a run past its limit was not stopped as -9: {slow}"] * (slow[0] != -9 or slow[1] != ["(stopped: ran past the time limit)"])
    bad += ["a long hex id or 0x address was not masked"] * (mask("id deadbeef0123abcd and 0xFFAA12") != ["id <hex> and <addr>"])
    bad += ["a duration was not masked"] * (mask("took 12ms, 3.4 s and 5 min") != ["took <duration>, <duration> and <duration>"])
    bad += ["a plain 12-letter word or number was masked"] * (mask("abcdefghijkl 123456789012") != ["abcdefghijkl 123456789012"])
    home = HERE / "install.py"       # in GithubMaster: the installer copies the tool and hookkit
    if home.is_file():
        import tempfile
        repo = Path(tempfile.mkdtemp())
        subprocess.run([sys.executable, "-B", str(home), str(repo)], capture_output=True, timeout=60)
        bad += [f"install did not place {n}" for n in ("twice_diff.py", "hookkit.py") if not (repo / ".claude" / "hooks" / n).is_file()]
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
