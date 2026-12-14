"""memory.boxes: Moves memory lines between boxes by what transcripts show was used or worked out again.

Card 076, bred from far parent leidout and ticket 16 item 40. Why: start tokens should hold only facts that earn it.
Adds boxes.py: `load FILE BYTES` prints box 1 (refused over the byte budget); `move FILE TRANSCRIPT...` lifts a used
box 2+ line to box 1 and sinks an unused box-1 line, never one flagged `ruling`. Builds the core only: use is a keyword
match on the assistant's text, not a judgement, and nothing loads box 1 at start yet. Cost every session: 0 at start.
Measured: not measured.

    python -B install.py <repo>          adds; safe to run twice
    python -B install.py --selftest      proves it
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "boxes.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad += ["script not copied"] * (not (repo / ".claude" / "hooks" / "boxes.py").is_file())
    done = subprocess.run([sys.executable, "-B", str(HERE / "boxes.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    for item in bad:
        print("  " + item)
    print("memory.boxes FAILED" if bad else "memory.boxes OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("memory.boxes installed")
