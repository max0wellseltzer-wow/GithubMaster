"""Refuse a Read of a file part whose bytes are unchanged since this session last read it (and no compaction since).

    python <GithubMaster>/loadout/kits/find/reads/reads.hash/install.py <repo>
    python install.py --selftest

PreToolUse on Read. Copies reads_hash.py and kits/hookkit.py to .claude/hooks/ and wires the hook. State (a hash per
file part and session) lives in the git folder, never tracked. Origin: Forge (max0wellseltzer-wow/forge), forge/pieces/reread.py;
Forge sources S060 S062 S017 S180 S067 S183 S174. The hook's docstring says what it does and costs. Stacks on anything. Safe to run again.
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
    settings_merge.kit(HERE, repo, "reads_hash.py", {"PreToolUse": "Read"}, "--hook")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    wired = [h for g in hooks for h in g["hooks"] if "reads_hash.py" in h["command"]]
    bad += ["the hook is not wired exactly once"] * (len(wired) != 1)
    bad += ["reads_hash.py was not placed"] * (not (repo / ".claude" / "hooks" / "reads_hash.py").is_file())
    done = subprocess.run([sys.executable, "-S", "-B", str(HERE / "reads_hash.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"reads_hash.py --selftest failed: {done.stdout.strip()}"] * (done.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("READS HASH FAILED" if bad else "READS HASH OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("reads.hash installed")
