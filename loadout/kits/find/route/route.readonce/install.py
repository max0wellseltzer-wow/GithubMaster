"""route.readonce: tells a Task worker which files in its brief the lead already read this session, so it need not read them again.

Card 180, bred from route.reader x subagent-loadout-trim (grafting): the child stops the worker re-reading what the
parent read.

    python -B install.py <repo>          copies readonce.py and hookkit.py, wires PreToolUse matcher Task; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Hook cost: one run per Task spawn, reading the parent transcript; 0 at start. Builds the core only: no digest path is
offered, because no digest is built. Measured: not measured.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, Path(repo), "readonce.py", {"PreToolUse": "Task"}, "--hook")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    install(repo)
    install(repo)
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    wired = [g for g in settings.get("hooks", {}).get("PreToolUse", []) if "readonce.py" in json.dumps(g)]
    bad += ["readonce is not wired exactly once on Task"] * (len(wired) != 1 or wired[0].get("matcher") != "Task")
    bad += ["readonce.py was not copied"] * (not (repo / ".claude" / "hooks" / "readonce.py").is_file())
    print("\n".join("  " + item for item in bad))
    print("ROUTE READONCE INSTALL FAILED" if bad else "ROUTE READONCE INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.readonce installed")
