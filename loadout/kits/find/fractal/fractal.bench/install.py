"""fractal.bench: measures fractal.py find against grep -rn on ten fixed questions: output bytes and recall per question.

Why: the saver note claimed fractal.base saves tokens with no measurement of recall beside the cost. This bench is that
measurement. The questions and answer files are a DRAFT key written by the builder; a human must check it first.
What it adds to a workspace: nothing. It reads the repo it sits in and writes nothing.
Cost every session: 0 at start; it runs only when someone runs it.
Measured: one run on 2026-12-04 in this worktree, on the draft key. find: 11,907 bytes in total, answer path found
2 of 10, file name found 5 of 10. grep (same words, OR-ed): 167,336,086 bytes in total, answer path found 10 of 10.
So find's bytes are about 0.0001 of grep's, and at the default budget it misses most answer paths. Not a finding
until a human checks the key; the grep side is not what a session would be shown.

    python -B install.py <repo>          writes nothing; says whether the fractal cards are there
    python -I -B fractal_bench.py        the measurement: one row per question, then totals
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works
"""

import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402
import fractal_bench  # noqa: E402   the questions, the two methods, the report

CARDS = Path("graphify-out") / "fractal-cards.db"


def install(repo: Path) -> None:
    # adds nothing, so nothing to refuse; the missing cards are refused by the measurement itself, with the fix named
    repo = Path(repo).resolve()
    note = "" if (repo / CARDS).is_file() else " (no fractal cards yet: the bench will say how to build them)"
    print("fractal.bench adds nothing: it measures. Run: python -I -B " + str(HERE / "fractal_bench.py") + note)


def selftest() -> int:
    bad = []
    empty = Path(tempfile.mkdtemp())                     # no cards: it must say so, and write nothing
    ready = Path(tempfile.mkdtemp())                     # cards present: it must write nothing either
    (ready / CARDS.parent).mkdir()
    (ready / CARDS).write_bytes(b"")
    for repo in (empty, ready):
        before = sorted(p.relative_to(repo) for p in repo.rglob("*"))
        try:
            install(repo)
            install(repo)                                # twice: nothing is added, nothing refused
        except SystemExit as stop:
            bad.append(f"install refused: {stop}")
        if sorted(p.relative_to(repo) for p in repo.rglob("*")) != before:
            bad.append("install wrote into a repo")
    if fractal_bench.selftest() != 0:
        bad.append("fractal_bench selftest failed (its lines are printed above)")
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("fractal.bench FAILED" if bad else "fractal.bench OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
