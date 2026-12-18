"""lift.numbers: at Stop, list the numbers in the last reply that no tool result of this session shows; send it back once.

    python -B install.py <repo>          copies lift_numbers.py and hookkit.py to .claude/hooks/, wires Stop
    python -B install.py --selftest      the hook's own selftest

Card 065 (test/lift; SPARK rule 1, Controlled Fire's "trace or discard", receipt-cage). Nearest neighbour: lift.second
and gate.base read the work; this reads the report's numbers, by code, against this session's tool results. Why: in
the SPARK pilot every error lived in an aside, a number nobody computed. Let through: dates, years, whole numbers
under 10, list markers, any line with a citation. A derived number (a sum, a ratio) is listed until a tool shows it.
Cost every session: 0 at start; one script run at Stop (reads the transcript once). Measured: not measured; the card's
floor (under one false flag in 20 numbers) has not been run on real reports, only on the selftest's planted ones.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "lift_numbers.py", {"Stop": ""}, "--hook")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.call([sys.executable, "-B", str(HERE / "lift_numbers.py"), "--selftest"]))
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.numbers installed")
