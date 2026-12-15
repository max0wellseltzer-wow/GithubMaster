"""sleep.brief: a night job rewrites the handbrief from the night ledger and the last commit, held to 600 tokens.

    python <GithubMaster>/loadout/kits/remember/sleep/sleep.brief/install.py <repo>
    python install.py --selftest

Card 084, bred from the night layer (system 8) and packet.handbrief (card 051). Copies sleep_brief.py and hookkit.py to .claude/hooks/, and adds one line to config/night.txt for sleep.runner.
At session end it writes the git folder's ghm-night/handbrief.md in at most 1,470 bytes (600 tokens at 2.45 bytes a token): last commit, closed subjects, newest decisions, open files and a code-made check line. It does not overwrite packet.state's ghm-packet.md; a session reads it by name.
Only adds a line to config/night.txt (sleep.runner runs it at session end) and names that file as allowed.
Why: a handbrief written by code before the next session asks costs no model turn and has a fixed size.
Cost every session: no bytes at start; seconds at session end, no tokens; up to 1,470 bytes read when someone reads the file.
Measured: not measured. Dies if session 2 costs no less than with a model-written handoff. Safe to run again.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

LINE = 'brief | 30 | python -S -B .claude/hooks/sleep_brief.py'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    settings_merge.place(HERE, repo, "sleep_brief.py")
    settings_merge.place(G / "kits", repo, "hookkit.py")
    settings_merge.append_lines(repo / "config" / "night.txt", [LINE], "# name | seconds | command  (sleep.runner)")
    settings_merge.allow_new(repo, ["config/night.txt"], "sleep.brief")


def selftest() -> int:
    bad = []
    done = subprocess.run([sys.executable, "-B", str(HERE / "sleep_brief.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    repo = Path(tempfile.mkdtemp())
    subprocess.run(["git", "-C", str(repo), "init", "-q"], capture_output=True)
    install(repo)
    install(repo)
    bad += ["script not placed"] * (not (repo / ".claude" / "hooks" / "sleep_brief.py").is_file())
    night = (repo / "config" / "night.txt").read_text(encoding="utf-8").splitlines()
    bad += ["night line missing or doubled"] * (night.count(LINE) != 1)
    print("\n".join("  " + b for b in bad) + ("\n" if bad else "") + ("sleep.brief FAILED" if bad else "sleep.brief OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("sleep.brief installed")
