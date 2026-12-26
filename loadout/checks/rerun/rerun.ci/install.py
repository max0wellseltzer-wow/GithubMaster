"""rerun.ci: reads a CI failure log, reruns each failed test once here, and labels it REAL or PASSES here before anyone fixes it.

Why: idea #49 (2026-12-18): a red CI run on a PR was met with a fix before anyone asked whether the failure repeats.
tests.flaky answers that for a local test run when it fails; this answers it for a CI log (`gh run view <id>
--log-failed > ci.log`), offline, for pytest and unittest failures. What it adds: .claude/hooks/rerun_ci.py, run by
hand: `python -B .claude/hooks/rerun_ci.py ci.log`. No hook, no setting.
Cost every session: 0 at start, 0 per turn; one test run per failed test when it is run. Measured: not measured.

    python -B install.py <repo>          adds; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "rerun_ci.py")


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad += ["rerun_ci.py not placed"] * (not (repo / ".claude" / "hooks" / "rerun_ci.py").is_file())
    bad += ["install wrote settings"] * (repo / ".claude" / "settings.json").is_file()
    own = subprocess.run([sys.executable, "-B", str(HERE / "rerun_ci.py"), "--selftest"], capture_output=True,
                         text=True, timeout=600)
    bad += [f"rerun_ci selftest: {own.stdout.strip()[-300:]}"] * (own.returncode != 0)
    for item in bad:
        print("  " + item)
    print("rerun.ci FAILED" if bad else "rerun.ci OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("rerun.ci installed")
