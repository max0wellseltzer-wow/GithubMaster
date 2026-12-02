"""Name the cost to the cache before an edit to a file that loads at every start (CLAUDE.md, a rule with no `paths:`).

    python <GithubMaster>/loadout/kits/limit/cache/cache.edit/install.py <repo>
    python install.py --selftest

Copies cache_edit.py to .claude/hooks/ and adds one PreToolUse hook for Edit, Write and MultiEdit (its docstring says
what it names and what it leaves out). It never blocks. Cost every session: none at start; one small file read per edit
of a file in the repo. Stacks on anything. Safe to run again: a hook is replaced where it stands, never doubled.

Quality floor, written before any test (ticket 24, card 24): never blocks; names only files that load at start (a warning
on any other file: 0 in the planted cases). Kill test: it warns on a file that does not load at start.
Measured on real data (2026-11-28): this repo and brain have no CLAUDE.md and no rule file, so no edit in either can
be named; this session's 15 Edit and Write calls, replayed through the hook: 0 named. Not measured: whether a session
given the line batches its edits, and the cache cost it saves (no workspace here has a start-loaded file to edit).
Decider (OPEN): the first workspace with a CLAUDE.md or an always-on rule that is edited during a session.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cache_edit.py"'
MATCH = "Edit|Write|MultiEdit"


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    dest = repo / ".claude" / "hooks" / "cache_edit.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "cache_edit.py", dest)
    settings_merge.merge(repo, {"PreToolUse": [{"matcher": MATCH, "hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    import json
    import subprocess
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        install(repo)
        install(repo)
        settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        if len(settings["hooks"]["PreToolUse"]) != 1:
            bad.append("a second run doubled the PreToolUse hook")
        if settings["hooks"]["PreToolUse"][0].get("matcher") != MATCH:
            bad.append("the hook has no Edit, Write, MultiEdit matcher")
        copied = repo / ".claude" / "hooks" / "cache_edit.py"
        done = subprocess.run([sys.executable, "-S", "-B", str(copied), "--selftest"], capture_output=True, text=True)
        if done.returncode != 0:
            bad.append("the copied hook's own selftest failed: " + done.stderr.strip()[:200])
        try:
            install(repo / "absent")
            bad.append("a missing folder was accepted")
        except SystemExit:
            pass
    print("  " + "\n  ".join(bad) if bad else "CACHE.EDIT installer OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    install(Path(sys.argv[1]))
    print("cache.edit installed")
