"""A whole Read of a long file is advised `deck x outline FILE`, once per file per session, only when deck is on PATH.

    python <GithubMaster>/loadout/kits/find/reads/reads.deckx/install.py <repo>
    python install.py --selftest

PreToolUse on Read. Copies reads_deckx.py and kits/hookkit.py to .claude/hooks/ and wires the hook (advice only, never a deny).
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
    settings_merge.kit(HERE, repo, "reads_deckx.py", {"PreToolUse": "Read"}, "--hook")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    wired = [h for g in hooks for h in g["hooks"] if "reads_deckx.py" in h["command"]]
    bad += ["the hook is not wired exactly once"] * (len(wired) != 1)
    bad += ["reads_deckx.py was not placed"] * (not (repo / ".claude" / "hooks" / "reads_deckx.py").is_file())
    done = subprocess.run([sys.executable, "-S", "-B", str(HERE / "reads_deckx.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"reads_deckx.py --selftest failed: {done.stdout.strip()}"] * (done.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("READS DECKX FAILED" if bad else "READS DECKX OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("reads deckx installed")
