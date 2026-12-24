"""sleep.cards: counts the questions kept transcripts asked and prints the top three a folder, with the lines that answered.

    python <GithubMaster>/loadout/kits/remember/sleep/sleep.cards/install.py <repo>
    python install.py --selftest

Card 085, bred from the night layer (system 8) and bred child `captime`. Copies sleep_cards.py and hookkit.py to .claude/hooks/.
`python -S -B .claude/hooks/sleep_cards.py [transcripts]` reads the newest 30 transcripts, counts questions (user lines ending in `?`) by the folder the session then touched, and prints each folder's top three with the `path:a-b` that answered. It saves nothing.
An older install ran it as a night job that kept cards nothing opened: its line is taken out of config/night.txt, and cards already saved are left alone.
Why: the same questions are asked of the same folders each session, and an answer's place should be known before it is asked.
Cost every session: nothing; a few lines a folder when someone asks.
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

OLD = 'cards | 60 | python -S -B .claude/hooks/sleep_cards.py'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    settings_merge.place(HERE, repo, "sleep_cards.py")
    settings_merge.place(G / "kits", repo, "hookkit.py")
    jobs = repo / "config" / "night.txt"
    held = jobs.read_text(encoding="utf-8").splitlines() if jobs.is_file() else []
    if OLD in held:
        jobs.write_text("".join(line + "\n" for line in held if line != OLD), encoding="utf-8")


def selftest() -> int:
    bad = []
    done = subprocess.run([sys.executable, "-B", str(HERE / "sleep_cards.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    repo = Path(tempfile.mkdtemp())
    subprocess.run(["git", "-C", str(repo), "init", "-q"], capture_output=True)
    install(repo)
    bad += ["a night job was added"] * (repo / "config").exists()
    (repo / "config").mkdir()
    (repo / "config" / "night.txt").write_text(f"# jobs\n{OLD}\nmine | 5 | python mine.py\n", encoding="utf-8")
    install(repo)
    bad += ["script not placed"] * (not (repo / ".claude" / "hooks" / "sleep_cards.py").is_file())
    left = (repo / "config" / "night.txt").read_text(encoding="utf-8")
    bad += [f"the old night job was not taken out alone: {left!r}"] * (left != "# jobs\nmine | 5 | python mine.py\n")
    print("\n".join("  " + b for b in bad) + ("\n" if bad else "") + ("sleep.cards FAILED" if bad else "sleep.cards OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("sleep.cards installed")
