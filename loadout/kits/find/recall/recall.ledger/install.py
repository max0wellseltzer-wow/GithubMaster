"""After a compaction or a /clear, tell the session which files it already read and edited, so it does not pay to learn them again.

    python <GithubMaster>/loadout/kits/find/recall/recall.ledger/install.py <repo>
    python install.py --selftest

Copies read_ledger.py to .claude/hooks/ and adds it as a PostToolUse hook on Read, Bash, PowerShell, Edit, Write and
MultiEdit, and as a SessionStart hook (it speaks only for source compact, clear or resume). The ledger lives in
.claude/ledger/, one file a session, ignored by git. Why: REPAY (ticket 22), what a session pays again after it
forgets; in ticket 20's long task the sessions printed 853 files through the shell and read 212 with Read, and a
compaction keeps only a summary of them. nearest: packet.state (a state packet of git, tests and open lines, written
by code at Stop and PreCompact); delta: the reads, file by file with their ranges, which no packet holds. nearest:
compact.base (what the summary must keep, and the uncommitted files); delta: what was read, not only what changed.
Cost every session: nothing at a fresh start; one hook process after each read or edit; after a compaction at most
40 lines. Stacks on anything. Safe to run again. Measured (ticket 24, a task compacting 5-9 times): COSTS, +35% median on lean-long; what it gives back fills the
context, so the next compaction comes sooner. A stackable, in no preset.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/read_ledger.py"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    dest = repo / ".claude" / "hooks" / "read_ledger.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "read_ledger.py", dest)
    settings_merge.merge(repo, {
        "PostToolUse": [{"matcher": "Read|Bash|PowerShell|Edit|Write|MultiEdit", "hooks": [{"type": "command", "command": HOOK}]}],
        "SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]})
    settings_merge.ignore(repo, [".claude/ledger/"], "recall.ledger")


def selftest() -> int:
    import json
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    bad += ["installed twice, a hook is there twice"] * (len(hooks["PostToolUse"]) != 1 or len(hooks["SessionStart"]) != 1)
    script = repo / ".claude" / "hooks" / "read_ledger.py"
    run = lambda event: subprocess.run([sys.executable, "-S", "-B", str(script)], input=json.dumps(event),  # noqa: E731
                                       capture_output=True, text=True, encoding="utf-8").stdout
    run({"hook_event_name": "PostToolUse", "session_id": "s", "tool_name": "Read", "tool_input": {"file_path": "x.py"}})
    bad += ["a fresh start was told something"] * (run({"hook_event_name": "SessionStart", "source": "startup", "session_id": "s"}) != "")
    said = run({"hook_event_name": "SessionStart", "source": "compact", "session_id": "s"})
    bad += ["after a compaction the read was not given back"] * ("x.py: read whole" not in said)
    bad += ["the ledger is not ignored by git"] * (".claude/ledger/" not in (repo / ".gitignore").read_text(encoding="utf-8"))
    bad += ["the hook script's own test fails"] * subprocess.run(
        [sys.executable, "-S", "-B", str(HERE / "read_ledger.py"), "--selftest"], capture_output=True).returncode
    for item in bad:
        print("  " + item)
    print("RECALL LEDGER FAILED" if bad else "RECALL LEDGER OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(Path(sys.argv[1]))
    print("recall.ledger installed")
