"""tools.concise: run a workspace's checks and print one line each; the detail goes to a file.

    python .claude/hooks/concise.py [checks file]      default config/checks.txt, one command a line, # comments
    python concise.py --selftest

Each command runs from the current folder. A passing check prints `ok   <command>  (1.2s, 340 lines in <file>)`.
A failing check prints `FAIL <command>` and its whole output, so the evidence is never cut. Detail files are
.claude/state/checks/NN.txt. Exit 1 if any check failed or none could be read.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import time
from pathlib import Path


def concise_commands(file: Path) -> list[str]:
    try:
        lines = file.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    return [x.strip() for x in lines if x.strip() and not x.strip().startswith("#")]


def concise_run(commands: list[str], where: Path) -> tuple[list[str], int]:
    out, failed = [], 0
    where.mkdir(parents=True, exist_ok=True)
    for n, command in enumerate(commands, 1):
        began = time.time()
        done = subprocess.run(command, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
        text = (done.stdout or "") + (done.stderr or "")
        file = where / f"{n:02d}.txt"
        file.write_text(text, encoding="utf-8")
        if done.returncode == 0:
            out.append(f"ok   {command}  ({time.time() - began:.1f}s, {len(text.splitlines())} lines in {file.as_posix()})")
        else:
            failed += 1
            out.append(f"FAIL {command}  (exit {done.returncode})\n{text.rstrip()}")
    return out, failed


def selftest() -> int:
    work = Path(tempfile.mkdtemp())
    checks = work / "checks.txt"
    checks.write_text("# a comment\n" + f'"{sys.executable}" -c "print(1);print(2)"\n\n'
                      f'"{sys.executable}" -c "print(\'the evidence\');raise SystemExit(3)"\n', encoding="utf-8")
    out, failed = concise_run(concise_commands(checks), work / "detail")
    bad = ["wrong check count"] * (len(out) != 2)
    bad += ["pass line wrong"] * (not out[0].startswith("ok   ") or "2 lines in" not in out[0] or "\n" in out[0])
    bad += ["failure cut its evidence"] * (not out[1].startswith("FAIL ") or "the evidence" not in out[1])
    bad += ["failed count wrong"] * (failed != 1)
    bad += ["silent on an empty list"] * bool(concise_commands(work / "none.txt"))
    for item in bad:
        print("  " + item)
    print("tools.concise FAILED" if bad else "tools.concise OK")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    commands = concise_commands(Path(argv[0] if argv else "config/checks.txt"))
    if not commands:
        print("concise: no checks to run (config/checks.txt is missing or empty)")
        return 1
    lines, failed = concise_run(commands, Path(".claude/state/checks"))
    print("\n".join(lines))
    print(f"{len(commands) - failed} of {len(commands)} checks ok")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
