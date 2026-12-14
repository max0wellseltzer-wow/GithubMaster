"""recall.walk: a Personalized PageRank walk over graphify's graph from the nodes a question names.

    python <GithubMaster>/loadout/kits/find/recall/recall.walk/install.py <repo>
    python install.py --selftest

Card 089, bred from recall.sugram (card 027's one-hop lookup) and S14 (a walk over a graph finds what is two links away).
Copies walk.py to <repo>/.claude/hooks/. `python .claude/hooks/walk.py "question words"` reads graphify-out/graph.json
(built by graphify, not shipped here) and prints the files and lines of the nodes a restarting walk ranks highest, a few
lines of code, for the packer to cut chunks from. No hook, nothing wired: a rule or a person names it.
Why: an answer two links from the named node is found by one process, not by a chain of greps.
Cost every session: nothing at start; one process a question, reading the graph file. Builds the core only: the walk and its
printout; the hand-off to the packer is the lines it prints.
Measured: not measured. Floor not measured: no worse than card 027 on one-hop questions; dies if no better on ten
two-hop questions. Safe to run again.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "walk.py")


def selftest() -> int:
    bad = []
    done = subprocess.run([sys.executable, "-B", str(HERE / "walk.py"), "--selftest"], capture_output=True, text=True)
    bad += ["walk selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad += ["script not placed"] * (not (repo / ".claude" / "hooks" / "walk.py").is_file())
    silent = subprocess.run([sys.executable, "-B", str(repo / ".claude" / "hooks" / "walk.py"), "alpha", "--repo", str(repo)], capture_output=True, text=True)
    bad += ["spoke with no graph"] * (silent.stdout != "" or silent.returncode != 1)
    print("\n".join("  " + b for b in bad) + ("\n" if bad else "") + ("recall.walk FAILED" if bad else "recall.walk OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recall.walk installed")
