"""Install the acupuncturist at session start: a workspace says for itself where its flow is blocked.

    python <GithubMaster>/loadout/checks/acupuncturist/acupuncturist.base/install.py <repo>
    python install.py --selftest

One SessionStart hook that runs loadout/acupuncturistGHM.py --start on the workspace. The doctor's sibling: the
doctor says whether pieces work; this says whether work and usage flow (git stuck midway, commits on no remote,
a start load that swelled, scratch and untracked bulk), with one needle, a command, for each point. It changes
nothing and prints nothing while the flow is free, so it costs a session no context then; a blocked point is one
line, told to one session and not again for a day. It never blocks a session from starting.
Nothing is copied into the workspace: the hook runs the acupuncturist where GithubMaster keeps it. Stacks on
anything. Cost per session: 0 bytes while the flow is free; not measured beyond that.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402
import startproof  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.start_hook(Path(repo).resolve(), G / "acupuncturistGHM.py")


def selftest() -> int:
    def stuck(repo, _home, _env):               # a merge left midway
        head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout
        (repo / ".git" / "MERGE_HEAD").write_text(head, encoding="utf-8")
    return startproof.proof(G / "acupuncturistGHM.py", "FLOW BLOCKED", stuck)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("acupuncturist.base installed")
