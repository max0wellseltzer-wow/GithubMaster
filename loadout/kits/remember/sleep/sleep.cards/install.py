"""sleep.cards: a night job counts the questions kept transcripts asked and keeps the top three a folder, with the lines that answered.

    python <GithubMaster>/loadout/kits/remember/sleep/sleep.cards/install.py <repo>
    python install.py --selftest

Card 085, bred from the night layer (system 8) and bred child `captime`. Copies sleep_cards.py and hookkit.py to .claude/hooks/, and adds one line to config/night.txt for sleep.runner.
At session end it reads the transcripts beside the session's own, counts questions (user lines ending in `?`) by the folder the session then touched, and writes each folder's top three to ghm-night/cards/<folder>.md with `path:a-b hash` ranges; `sleep_cards.py check` lists a range that is gone or changed. Builds the core only: the hash of the range stands for card 024's change test.
Only adds a line to config/night.txt (sleep.runner runs it at session end) and names that file as allowed.
Why: the same questions are asked of the same folders each session, and an answer's place should be known before it is asked.
Cost every session: no bytes at start; seconds at session end; a few lines a card.
Measured: not measured. Dies if the next sessions ask the same questions anyway. Safe to run again.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

LINE = 'cards | 60 | python -S -B .claude/hooks/sleep_cards.py'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    settings_merge.place(HERE, repo, "sleep_cards.py")
    settings_merge.place(G / "kits", repo, "hookkit.py")
    settings_merge.append_lines(repo / "config" / "night.txt", [LINE], "# name | seconds | command  (sleep.runner)")
    settings_merge.allow_new(repo, ["config/night.txt"], "sleep.cards")


def selftest() -> int:
    bad = []
    done = subprocess.run([sys.executable, "-B", str(HERE / "sleep_cards.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    repo = Path(tempfile.mkdtemp())
    subprocess.run(["git", "-C", str(repo), "init", "-q"], capture_output=True)
    install(repo)
    install(repo)
    bad += ["script not placed"] * (not (repo / ".claude" / "hooks" / "sleep_cards.py").is_file())
    night = (repo / "config" / "night.txt").read_text(encoding="utf-8").splitlines()
    bad += ["night line missing or doubled"] * (night.count(LINE) != 1)
    print("\n".join("  " + b for b in bad) + ("\n" if bad else "") + ("sleep.cards FAILED" if bad else "sleep.cards OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("sleep.cards installed")
