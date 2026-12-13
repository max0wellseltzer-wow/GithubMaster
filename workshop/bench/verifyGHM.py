"""verifyGHM: changed GithubMaster? One command for the three proofs a change must pass, run side by side.

    gate     config/checks.txt, as the pre-commit hook runs it (check_gate.py --run)
    checkup  workshop/bench/checkupGHM.py: GithubMaster's own parts and whole, `0 faults`
    surface  workshop/bench/surfaceGHM.py: every `ghm` command still prints what CONTRACT.md promises

    python -B workshop/bench/verifyGHM.py

One line per proof (`ok` or `FAIL`, and its last line), the tail of each that failed, then `VERIFY OK` (exit 0)
or `VERIFY FAILED: <names>` (exit 1). A surface change made on purpose: `surfaceGHM.py update <case>`, then again.
"""

from __future__ import annotations

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROOFS = (
    ("gate", [sys.executable, "-S", "-B", "loadout/checks/gate/gate.base/check_gate.py", "--run"]),
    ("checkup", [sys.executable, "-B", "workshop/bench/checkupGHM.py"]),
    ("surface", [sys.executable, "-B", "workshop/bench/surfaceGHM.py"]),
)
TAIL = 15   # lines of a failed proof's output shown


def run(command: list[str]) -> tuple[int, list[str]]:
    # the gate's checks side by side: GithubMaster's own share nothing (the bench's selftests each use their own temp folders)
    env = {**os.environ, "GHM_GATE_JOBS": os.environ.get("GHM_GATE_JOBS") or "8"}
    done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    return done.returncode, (done.stdout + done.stderr).strip().splitlines() or ["(no output)"]


def main() -> int:
    with ThreadPoolExecutor(len(PROOFS)) as pool:
        results = list(pool.map(lambda proof: run(proof[1]), PROOFS))
    failed = []
    for (name, _), (code, lines) in zip(PROOFS, results):
        print(f"{'ok  ' if code == 0 else 'FAIL'}  {name:8} {lines[-1]}")
        if code:
            failed.append(name)
    for (name, _), (code, lines) in zip(PROOFS, results):
        if code:
            print(f"\n--- {name} (exit {code}), last {min(TAIL, len(lines))} lines:")
            print("\n".join(lines[-TAIL:]))
    print(f"\nVERIFY FAILED: {', '.join(failed)}" if failed else f"VERIFY OK ({len(PROOFS)} proofs)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
