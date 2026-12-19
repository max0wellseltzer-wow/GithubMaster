"""A file read again after it changed re-enters the session as its diff, not whole.

    python <GithubMaster>/loadout/kits/shrink/trim/trim.diff/install.py <repo>
    python install.py --selftest

Copies trim_diff.py and reads.once's read_once.py (its ledger and loader) to .claude/hooks/ and adds trim_diff.py as
a PostToolUse hook on Read and as a SessionStart (compact, clear) and PreCompact hook; trim_diff.py's docstring says
exactly what it replaces. Why: every byte that enters the context is written to the prompt cache and read back on
every later turn, and the lines of a changed file that did not change are already there. nearest: reads.once (an
unchanged re-read is one line); delta: a changed re-read is its diff. They never answer the same read: one acts only
when the text is the same, the other only when it differs. Stacks on anything, reads.once included.
Cost every session: nothing at start; one hook process after every Read, no tokens unless it acts, then fewer. Its
state holds the text of every file the session read, one file per read, in the system temp folder.
Quality floor (card 64 of ticket 19): edits after a diff-read still apply first time. Kill test: an edit fails for
a stale anchor. Not measured in a live session: no bench row. What code can show, seen on real data 2026-11-24:
every file a commit modified, read before and again after it. GithubMaster, its 170 commits at 6df6e94: 510 re-reads, it acted
on 397 (the rest: a diff over half the file, or over 1 MB), 7,322,088 bytes became 879,252 (8.3x smaller);
`patch` rebuilt the new file from the kept copy and the diff exactly in 397 of 397, so an anchor taken from it is
the file's own. /home/user/brain at 63a32f9, its 19 commits, only files ending .py .md .txt .toml .json .yaml .yml .sh .canvas:
27 re-reads, 22 acted, 418,950 bytes became 51,886 (8.1x), 22 of 22 rebuilt; every modified file (its .jsonl too):
39 re-reads, 31 acted, 2,893,000 bytes became 382,336 (7.6x), 31 of 31 rebuilt. In this machine's transcripts (9 Reads with a kept result) it would have acted 0 times: no read there
followed a change to the same file.
Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/trim_diff.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    hooks = repo / ".claude" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "trim_diff.py", hooks / "trim_diff.py")
    shutil.copyfile(settings_merge.find_piece("reads.once") / "read_once.py", hooks / "read_once.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {"PostToolUse": [{"matcher": "Read", "hooks": hook}],
                                "SessionStart": [{"matcher": "compact|clear", "hooks": hook}],
                                "PreCompact": [{"hooks": hook}]})


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:                      # the hook's own selftest, run where it is installed
        import json
        import subprocess
        import tempfile
        repo = Path(tempfile.mkdtemp())
        install(repo)
        install(repo)
        made = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        said = [(event, group.get("matcher"), h["command"].count("trim_diff.py")) for event, groups in made.items() for group in groups for h in group["hooks"]]
        want = [("PostToolUse", "Read", 1), ("SessionStart", "compact|clear", 1), ("PreCompact", None, 1)]
        if sorted(said, key=str) != sorted(want, key=str) or not all((repo / ".claude" / "hooks" / f).is_file() for f in ("trim_diff.py", "read_once.py")):
            print(f"TRIM DIFF INSTALL FAILED: hooks {said}, files {sorted(x.name for x in (repo / '.claude' / 'hooks').iterdir())}")
            sys.exit(1)
        sys.exit(subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "trim_diff.py"), "--selftest"]).returncode)
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.diff installed")
