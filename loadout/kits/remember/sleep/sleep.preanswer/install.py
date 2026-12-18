"""sleep.preanswer: a night job finds the commands most sessions run in their first three turns and keeps their fresh output for the handbrief.

    python <GithubMaster>/loadout/kits/remember/sleep/sleep.preanswer/install.py <repo>
    python install.py --selftest

Card 087, bred from S12 (about 5 times less test-time compute, the source's number) and the night layer. Copies sleep_preanswer.py and hookkit.py to .claude/hooks/, and adds one line to config/night.txt for sleep.runner.
At session end it reads the transcripts beside the session's own, keeps read-only commands (git status, git log, git diff, git branch, git rev-parse, ls, pwd; no shell metacharacter) that start in at least half of them, runs each under 10 seconds, and saves up to 300 bytes of output stamped with HEAD in ghm-night/preanswer.json. sleep.brief shows it only while HEAD still equals the stamp; when sleep_brief.py sits beside, it is run once more. Counted inside the brief's 600 tokens.
Only adds a line to config/night.txt (sleep.runner runs it at session end) and names that file as allowed.
Why: the first commands of a session repeat, and their answer can be waiting.
Cost every session: no bytes at start; seconds at session end; the output is inside the handbrief's 600 tokens.
Measured: not measured. Dies if the first-three-turn commands do not get fewer. Safe to run again.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

LINE = 'preanswer | 60 | python -S -B .claude/hooks/sleep_preanswer.py'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    settings_merge.place(HERE, repo, "sleep_preanswer.py")
    settings_merge.place(G / "kits", repo, "hookkit.py")
    settings_merge.append_lines(repo / "config" / "night.txt", [LINE], "# name | seconds | command  (sleep.runner)")
    settings_merge.allow_new(repo, ["config/night.txt"], "sleep.preanswer")


def selftest() -> int:
    bad = []
    done = subprocess.run([sys.executable, "-B", str(HERE / "sleep_preanswer.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    repo = Path(tempfile.mkdtemp())
    subprocess.run(["git", "-C", str(repo), "init", "-q"], capture_output=True)
    install(repo)
    install(repo)
    bad += ["script not placed"] * (not (repo / ".claude" / "hooks" / "sleep_preanswer.py").is_file())
    night = (repo / "config" / "night.txt").read_text(encoding="utf-8").splitlines()
    bad += ["night line missing or doubled"] * (night.count(LINE) != 1)
    print("\n".join("  " + b for b in bad) + ("\n" if bad else "") + ("sleep.preanswer FAILED" if bad else "sleep.preanswer OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("sleep.preanswer installed")
