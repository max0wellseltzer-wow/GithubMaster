"""Install the repokit Stop sweep (stop_check.py): no stray file, then the repo's checks.

    python C:/GithubMaster/loadout/guards/sweep/sweep.repokit/install.py <repo> [--check "<command>" ...]

Needs layout.repokit installed first: the sweep reads its layout from session_guard.py,
and without it would silently sweep nothing. Safe to run again; it only adds.
"""

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G / "kits" / "settings" / "settings.base"))
import settings_merge  # noqa: E402

MARKER = "CHECKS: list[str] = []  # filled in by setup_repo.py"
HOOK = 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/stop_check.py"'


def install(repo: Path, checks: list) -> None:
    repo = Path(repo).resolve()
    if not (repo / ".claude" / "hooks" / "session_guard.py").is_file():
        raise SystemExit("REFUSED: sweep.repokit needs layout.repokit installed first.")
    src = (HERE / "stop_check.py").read_text(encoding="utf-8")
    if MARKER not in src:
        raise SystemExit("REFUSED: stop_check.py no longer has the CHECKS line to fill in.")
    dest = repo / ".claude" / "hooks" / "stop_check.py"
    have = re.search(r"^CHECKS: list\[str\] = (\[.*\])  # set by", dest.read_text(encoding="utf-8"), re.M) \
        if dest.is_file() else None
    kept = json.loads(have.group(1)) if have else []      # a check another install added is kept, not replaced
    checks = kept + [c for c in checks if c not in kept]
    src = src.replace(MARKER, "CHECKS: list[str] = " + json.dumps(checks) + "  # set by sweep.repokit --check")
    dest.write_text(src, encoding="utf-8")
    settings_merge.merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": HOOK}]}]})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--check", action="append", default=[], help="a command that must pass before a session ends")
    a = ap.parse_args()
    install(a.repo, a.check)
    print("sweep.repokit installed")
