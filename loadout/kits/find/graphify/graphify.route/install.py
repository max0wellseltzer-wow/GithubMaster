"""A Grep or Glob for a bare symbol is advised graphify def/callers, only while the graph is newer than HEAD; a 1-in-20 grep twin logs graph misses.

    python <GithubMaster>/loadout/kits/find/graphify/graphify.route/install.py <repo>
    python install.py --selftest

PreToolUse on Grep|Glob. Copies graphify_route.py and kits/hookkit.py to .claude/hooks/ and wires the hook (advice only, never a deny).
The hook's docstring says what it does and costs. Stacks on anything. Safe to run again.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "graphify_route.py", {"PreToolUse": "Grep|Glob"}, "--hook")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    wired = [h for g in hooks for h in g["hooks"] if "graphify_route.py" in h["command"]]
    bad += ["the hook is not wired exactly once"] * (len(wired) != 1)
    bad += ["graphify_route.py was not placed"] * (not (repo / ".claude" / "hooks" / "graphify_route.py").is_file())
    done = subprocess.run([sys.executable, "-S", "-B", str(HERE / "graphify_route.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"graphify_route.py --selftest failed: {done.stdout.strip()}"] * (done.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("GRAPHIFY ROUTE FAILED" if bad else "GRAPHIFY ROUTE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("graphify route installed")
