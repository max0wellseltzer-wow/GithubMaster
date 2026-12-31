"""Install the pharmacist at session start: a Python workspace says for itself where its prescriptions are off.

    python <GithubMaster>/loadout/checks/pharmacist/pharmacist.base/install.py <repo>
    python install.py --selftest

One SessionStart hook that runs loadout/pharmacistGHM.py --start on the workspace. It compares the dependencies a
workspace declares with what is installed (in its own .venv, when it has one) and what the code imports, with one needle, a command, for each finding.
It changes nothing and prints nothing while the prescriptions are right, so it costs a session no context then; a
finding is one line, told to one session and not again for a day. It never blocks a session from starting.
Nothing is copied into the workspace: the hook runs the pharmacist where GithubMaster keeps it. Stacks on
anything. Cost per session: 0 bytes while the prescriptions are right; not measured beyond that.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402
import startproof  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.start_hook(Path(repo).resolve(), G / "pharmacistGHM.py")


def selftest() -> int:
    def missing(repo, _home, _env):             # a requirement this PC does not have
        (repo / "requirements.txt").write_text("zzz-not-installed-pkg==1.0\n", encoding="utf-8")
        (repo / "app.py").write_text("import zzz_not_installed_pkg\n", encoding="utf-8")
    return startproof.proof(G / "pharmacistGHM.py", "zzz-not-installed-pkg", missing)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("pharmacist.base installed")
