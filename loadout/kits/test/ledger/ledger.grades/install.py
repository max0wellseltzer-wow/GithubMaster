"""ledger.grades: Each ledger line carries a grade; a derived line takes the weakest; a one-run line is never printed as a result.

Card 070, bred from SPARK rule 2 and ticket 16 item 37. Why: a page can quote a lead as a result and nothing stops it.
Adds grades.py to .claude/hooks/: `grades.py check|results|quote FILE` over lines `id | grade | text | from: ids`;
grades are open, speculation, one run, measured(N runs, RANGE), proved; a derived line takes the weakest grade by code;
a one-run line is only ever LEAD, and `quote` refuses it. A PostToolUse hook on Edit and Write reads the .md or .txt file just
written and speaks only when such a line claims more than its sources. Cost every session: 0 at start; one hook run an edit.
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

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/grades.py" --hook'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "grades.py")
    settings_merge.merge(Path(repo).resolve(), {"PostToolUse": [{"matcher": "Edit|Write", "hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad += ["script not copied"] * (not (repo / ".claude" / "hooks" / "grades.py").is_file())
    bad += ["the hook is not wired once"] * ((repo / ".claude" / "settings.json").read_text(encoding="utf-8").count("grades.py") != 1)
    done = subprocess.run([sys.executable, "-B", str(HERE / "grades.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    for item in bad:
        print("  " + item)
    print("ledger.grades FAILED" if bad else "ledger.grades OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("ledger.grades installed")
