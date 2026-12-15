"""sleep.handoff: scores variants of the handoff form on held-out questions with a fixed reader; the model reader is not built here.

    python <GithubMaster>/loadout/kits/remember/sleep/sleep.handoff/install.py <repo>
    python install.py --selftest

Card 088, bred from bred child `sleeptif` and the EVO harness (death, sex, mutation under honest fitness). Copies sleep_handoff.py and hookkit.py to .claude/hooks/.
sleep_handoff.py: questions split by hash into the writer's half and a held-out half; a population of forms (section order, line caps) lives, dies, breeds and mutates on the writer's half; the winner is compared with the starting form once on the held-out half. The reader is a plain word-overlap reader, so it costs nothing. Builds the core only: the cheap-model reader that spends tokens stays in the lab's rules until it has a receipt, and it plugs in as `reader(text, question)`. Not wired to the night runner.
Why: a handoff's form was chosen by hand; selection under held-out questions says whether a form is better.
Cost every session: no bytes at start; nothing; it is run by hand.
Measured: not measured. Dies if the winner is no better than the starting form on a second, unseen set. Safe to run again.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    settings_merge.place(HERE, repo, "sleep_handoff.py")
    settings_merge.place(G / "kits", repo, "hookkit.py")


def selftest() -> int:
    bad = []
    done = subprocess.run([sys.executable, "-B", str(HERE / "sleep_handoff.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    repo = Path(tempfile.mkdtemp())
    subprocess.run(["git", "-C", str(repo), "init", "-q"], capture_output=True)
    install(repo)
    install(repo)
    bad += ["script not placed"] * (not (repo / ".claude" / "hooks" / "sleep_handoff.py").is_file())
    print("\n".join("  " + b for b in bad) + ("\n" if bad else "") + ("sleep.handoff FAILED" if bad else "sleep.handoff OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("sleep.handoff installed")
