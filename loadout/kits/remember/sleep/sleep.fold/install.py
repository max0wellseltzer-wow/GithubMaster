"""sleep.fold: a night job copies decision lines and quoted words from the transcript into a night ledger.

    python <GithubMaster>/loadout/kits/remember/sleep/sleep.fold/install.py <repo>
    python install.py --selftest

Card 083, bred from the night layer (system 8) and card 002's changelog form. Copies sleep_fold.py and hookkit.py to .claude/hooks/, and adds one line to config/night.txt for sleep.runner.
At session end the job keeps each line that starts `decide:` / `decision:` / `decided:` and, from the user, `quote:`, as `DATE COMMIT | kind | text` in the git folder's ghm-night/ledger.txt. No model; every text is word for word in the transcript.
Builds the core only: line marks, not a reader's judgement of what was a decision (the floor 'misses over half of what a reader finds' is not measured), and the ledger is the night ledger, not card 002's file.
Only adds a line to config/night.txt (sleep.runner runs it at session end) and names that file as allowed.
Why: a decision said in a session is lost with it unless something copies it before the transcript is forgotten.
Cost every session: no bytes at start; seconds at session end, no tokens.
Measured: not measured. Dies if it misses more than half the decisions a reader finds. Safe to run again.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

LINE = 'fold | 30 | python -S -B .claude/hooks/sleep_fold.py'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    settings_merge.place(HERE, repo, "sleep_fold.py")
    settings_merge.place(G / "kits", repo, "hookkit.py")
    settings_merge.append_lines(repo / "config" / "night.txt", [LINE], "# name | seconds | command  (sleep.runner)")
    settings_merge.allow_new(repo, ["config/night.txt"], "sleep.fold")


def selftest() -> int:
    bad = []
    done = subprocess.run([sys.executable, "-B", str(HERE / "sleep_fold.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    repo = Path(tempfile.mkdtemp())
    subprocess.run(["git", "-C", str(repo), "init", "-q"], capture_output=True)
    install(repo)
    install(repo)
    bad += ["script not placed"] * (not (repo / ".claude" / "hooks" / "sleep_fold.py").is_file())
    night = (repo / "config" / "night.txt").read_text(encoding="utf-8").splitlines()
    bad += ["night line missing or doubled"] * (night.count(LINE) != 1)
    print("\n".join("  " + b for b in bad) + ("\n" if bad else "") + ("sleep.fold FAILED" if bad else "sleep.fold OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("sleep.fold installed")
