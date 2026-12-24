"""sleep.brief: prints a handbrief made from the night ledger and the last commit, held to 600 tokens.

    python <GithubMaster>/loadout/kits/remember/sleep/sleep.brief/install.py <repo>
    python install.py --selftest

Card 084, bred from the night layer (system 8) and packet.handbrief (card 051). Copies sleep_brief.py and hookkit.py to .claude/hooks/. `python -S -B .claude/hooks/sleep_brief.py` prints, in at most
1,470 bytes (600 tokens at 2.45 bytes a token): last commit, closed subjects, newest decisions (sleep.fold), open files,
fresh output (sleep.preanswer) and a code-made check line. It saves nothing. An older install ran it as a night job that
saved a file nothing opened: its line is taken out of config/night.txt, and a handbrief.md already saved is left alone.
Why: a handbrief made by code costs no model turn and has a fixed size.
Cost every session: nothing; up to 1,470 bytes when someone asks for it.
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

OLD = 'brief | 30 | python -S -B .claude/hooks/sleep_brief.py'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    settings_merge.place(HERE, repo, "sleep_brief.py")
    settings_merge.place(G / "kits", repo, "hookkit.py")
    jobs = repo / "config" / "night.txt"
    held = jobs.read_text(encoding="utf-8").splitlines() if jobs.is_file() else []
    if OLD in held:
        jobs.write_text("".join(line + "\n" for line in held if line != OLD), encoding="utf-8")


def selftest() -> int:
    bad = []
    done = subprocess.run([sys.executable, "-B", str(HERE / "sleep_brief.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    repo = Path(tempfile.mkdtemp())
    subprocess.run(["git", "-C", str(repo), "init", "-q"], capture_output=True)
    install(repo)
    bad += ["a night job was added"] * (repo / "config").exists()
    (repo / "config").mkdir()
    (repo / "config" / "night.txt").write_text(f"# jobs\n{OLD}\nmine | 5 | python mine.py\n", encoding="utf-8")
    install(repo)
    bad += ["script not placed"] * (not (repo / ".claude" / "hooks" / "sleep_brief.py").is_file())
    left = (repo / "config" / "night.txt").read_text(encoding="utf-8")
    bad += [f"the old night job was not taken out alone: {left!r}"] * (left != "# jobs\nmine | 5 | python mine.py\n")
    print("\n".join("  " + b for b in bad) + ("\n" if bad else "") + ("sleep.brief FAILED" if bad else "sleep.brief OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("sleep.brief installed")
