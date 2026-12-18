"""route.cwdpin: rewrites the relative paths in a Task brief to absolute ones under the session's folder, when they exist.

Card 179, bred from subagent-preamble x route.pool (pollination): the child hands each helper the exact working folder
and absolute paths, so none works in the wrong folder.

    python -B install.py <repo>          copies cwdpin.py and hookkit.py, wires PreToolUse matcher Task; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Hook cost: one run per Task spawn; 0 at start. The rewrites are logged in the git folder (cwdpin.log), never tracked.
Measured: not measured.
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
    settings_merge.kit(HERE, Path(repo), "cwdpin.py", {"PreToolUse": "Task"}, "--hook")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    install(repo)
    install(repo)
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    groups = settings.get("hooks", {}).get("PreToolUse", [])
    wired = [g for g in groups if "cwdpin.py" in json.dumps(g)]
    bad += ["cwdpin is not wired exactly once on Task"] * (len(wired) != 1 or wired[0].get("matcher") != "Task")
    bad += ["cwdpin.py was not copied"] * (not (repo / ".claude" / "hooks" / "cwdpin.py").is_file())
    print("\n".join("  " + item for item in bad))
    print("ROUTE CWDPIN INSTALL FAILED" if bad else "ROUTE CWDPIN INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.cwdpin installed")
