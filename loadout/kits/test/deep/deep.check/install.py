"""The deep check: at a stop, the tests of the changed Python files are run twice (twice.diff) and against flipped
operators (mutate.flip); what they miss sends the session back once. Quality 40, Q4 and Q9.

    python <GithubMaster>/loadout/kits/test/deep/deep.check/install.py <repo>
    python install.py --selftest

Copies deep_check.py, the three tools it runs (tests.near's tests_near.py, twice.diff's twice_diff.py, mutate.flip's
mutate_flip.py), kits/hookkit.py and loadout/warmrun.py to .claude/hooks/, and adds deep_check.py as a Stop hook.
warmrun.py: the ~20 pytest runs of a check fork from one interpreter that has imported pytest (as plain where it can
not be sure of the same result; deep.check's selftest 5.6 s -> 3.7 s, 2026-12-13). No tokens unless it
finds something; time: two test runs and up to 20 flipped runs per changed file (at most 3 files, 420 s in all),
once per set of changes. Silent without pytest. Stacks on anything. Safe to run again.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

TOOLS = {"tests.near": "tests_near.py", "twice.diff": "twice_diff.py", "mutate.flip": "mutate_flip.py"}


def install(repo: Path) -> None:
    for piece, script in TOOLS.items():
        settings_merge.place(settings_merge.find_piece(piece), repo, script)
    settings_merge.place(settings_merge.LOADOUT, repo, "warmrun.py")
    settings_merge.kit(HERE, repo, "deep_check.py", {"Stop": ""})


def selftest() -> int:
    """deep_check.py's own selftest, then an install: warmrun.py lands beside mutate_flip.py, which finds it there."""
    import os
    import tempfile
    code = subprocess.run([sys.executable, "-B", str(HERE / "deep_check.py"), "--selftest"]).returncode
    repo, bad = Path(tempfile.mkdtemp()), []
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    install(repo)
    hooks = repo / ".claude" / "hooks"
    bad += ["warmrun.py was not installed beside the tools"] * (not (hooks / "warmrun.py").is_file())
    found = subprocess.run([sys.executable, "-S", "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import mutate_flip; "
                            "import os; w = mutate_flip.warmrun(); print(w and os.path.realpath(w.__file__))", str(hooks)],
                           capture_output=True, text=True)
    bad += [f"the installed mutate_flip.py does not load the warmrun.py beside it: {found.stdout!r} {found.stderr[-300:]!r}"] * (
        found.stdout.strip() != os.path.realpath(hooks / "warmrun.py"))     # a temp folder may be reached by a link
    import shutil
    shutil.rmtree(repo, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("DEEP.CHECK INSTALL FAILED" if bad else "DEEP.CHECK INSTALL OK (the tools and warmrun.py beside them)")
    return 1 if bad or code else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("deep.check installed")
