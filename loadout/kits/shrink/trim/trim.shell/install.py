"""A whole big file printed through the shell (`cat`, a whole `sed -n`) reaches the session as its outline, and so does
its first part (`head -N`, `cat FILE | head -N`, `sed -n '1,Np'`) when that part is 6,000 bytes or more.

    python <GithubMaster>/loadout/kits/shrink/trim/trim.shell/install.py <repo>
    python install.py --selftest

Copies trim_shell.py and reads.outline's read_outline.py (whose outline it gives) to .claude/hooks/ and adds one
PostToolUse hook on Bash and PowerShell; trim_shell.py's docstring says exactly what it replaces. Why: a whole
file in the context is read back from the cache on every later turn (reads are 76.1% of an agent's tokens, arXiv
2601.16746), and reads.outline only sees the Read tool. nearest: reads.outline (the same outline for Read, as a
refusal before the read); delta: the shell's whole-file prints, replaced after they ran, so no call is refused.
nearest: trim.pointer (head and tail of any output over 6,000 bytes); delta: a printed file gets its structure, not
its two ends. Both on one workspace answer the same big `cat`; which answer Claude Code keeps is not yet seen.
Cost every session: nothing at start; one hook process after every shell call, no tokens unless it acts.
Quality floor (card 61 of ticket 19): the wide task on sonnet right 3 of 3. Kill test: it adds a turn on average.
Neither is measured: no bench row. Seen on real data, 2026-11-24: a `cat` of every text file over 400 lines that git
tracks, given to the hook as the shell would print it: in /home/user/GithubMaster it acted on 7 of 7 (331,112 bytes
became 14,404, 23x smaller); in /home/user/brain at 93e7aa8~1 on 236 of 272 (9,735,884 bytes became 490,669, 19.8x; the 36 left
whole have under 3 marks to outline). In this machine's transcripts (45 shell calls with a kept result; 83 on a re-check later that day) it would
have acted 0 times: no session here printed a whole big file through the shell.
Stacks on anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/trim_shell.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    hooks = repo / ".claude" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "trim_shell.py", hooks / "trim_shell.py")
    shutil.copyfile(settings_merge.find_piece("reads.outline") / "read_outline.py", hooks / "read_outline.py")
    settings_merge.merge(repo, {"PostToolUse": [{"matcher": "Bash|PowerShell", "hooks": [{"type": "command", "command": HOOK}]}]})


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:                      # the hook's own selftest, run where it is installed
        import subprocess
        import tempfile
        repo = Path(tempfile.mkdtemp())
        install(repo)
        install(repo)
        sys.exit(subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "trim_shell.py"), "--selftest"]).returncode)
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.shell installed")
