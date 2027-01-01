"""The repo's own checks, tests and lint print one line when they pass; a failure's evidence reaches the session whole.

    python <GithubMaster>/loadout/kits/shrink/trim/trim.quiet/install.py <repo>
    python install.py --selftest

Copies trim_quiet.py to .claude/hooks/ and adds one PostToolUse hook on Bash and PowerShell; trim_quiet.py's
docstring says exactly which commands it shortens and what it leaves whole. Why: a concise tool output was 6.7 times
smaller than a detailed one at the same accuracy (experiment 17 of ticket 19), and a pass carries one fact.
It is a hook, not a wrapper to remember to call: the session runs the gate's own commands as written.
nearest: trim.pointer (any output over 6,000 bytes: head, tail and a path; a failing pytest cut to its evidence);
delta: a pass of the repo's own commands at any size, cut to one line, and a failure never cut. nearest: rtk.base
(RTK rewrites the commands it knows); delta: the gate's own lines and selftests, which RTK does not know. With
trim.pointer on the same workspace a long passing run is answered by both hooks; which answer Claude Code keeps has
not been seen in a live session, and either is true.
Cost every session: nothing at start; one hook process after every shell call, no tokens unless it acts.
Quality floor (card 62 of ticket 19): a failure's evidence is whole. Kill test: a failure is hidden.
Seen on real data, 2026-11-24, real runs given to the hook as the shell returned them. GithubMaster: its gate and
the 43 selftests of loadout/, 47 runs, all passing; it acted on 3 (4,863 bytes became 627, re-run at 7844cbb): the gate's
`benchGHM.py --selftests` 1,950 bytes became 162; the rest already print one line or nothing, and are left alone.
/home/user/brain, every skill-library script that names --selftest, 826 runs at 63a32f9: of the 661 that exited 0 it
acted on 611 (324,868 bytes became 105,756, 3.1x; one script is flaky, the first run gave 662/612). The 165 that exited non-zero were handed to it as well, though Claude
Code would not: it shortened none of them. In this machine's transcripts (45 shell calls with a kept result) it
would have acted 0 times: none was a lone test, lint or gate command (the runs there are chained, as in
`--selftest; echo "exit $?"`, which it leaves whole).
No bench row: what a session does with the line is not measured.
Stacks on anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/trim_quiet.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "trim_quiet.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "trim_quiet.py", dest)
    settings_merge.merge(repo, {"PostToolUse": [{"matcher": "Bash|PowerShell", "hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    """The hook's own selftest, run where it is installed."""
    import subprocess
    import tempfile
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    return subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "trim_quiet.py"), "--selftest"]).returncode


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.quiet installed")
