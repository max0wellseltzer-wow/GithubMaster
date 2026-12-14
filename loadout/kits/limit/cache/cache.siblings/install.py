"""cache.siblings: Counts how many of the last 10 subagent briefs share their first 2 KB, and prints that share.

Card 157, bred from trie-search x broadcast-spawn (pollination). Why: a session that spawns five subagents with the same
opening pays for that opening five times unless it is sent first and cached once; this measures whether the briefs
share it at all, before anyone rewrites them. Evidence: none yet; the card's dies-if is the test.
Cost every session: 0 bytes at start; one hook run per Task spawn; nothing is printed.
Measured: not measured.
The hook itself is cache_siblings.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>             copies cache_siblings.py and hookkit.py to .claude/hooks/, wires the hooks
    python -B install.py --selftest         must print OK and exit 0
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "cache_siblings.py", {'PreToolUse': 'Task'}, "--hook")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = [] if (repo / ".claude" / "hooks" / "cache_siblings.py").is_file() else ["script not copied"]
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / "cache_siblings.py"), "--selftest"],
                         capture_output=True, text=True)
    bad += [] if ran.returncode == 0 else ["script selftest failed: " + ran.stdout[-200:]]
    for item in bad:
        print("  " + item)
    print("cache.siblings FAILED" if bad else "cache.siblings OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.siblings installed")
