"""doctor.cloud: lists which of a workspace's hooks, MCP servers and statusline do not run in a cloud session or a project thread, and what carries each there.

Why: a cloud session got `ghm: command not found`, and deck/CLAUDE.md says project threads run no repo hooks and
cloud sessions get none of Deck's hooks or MCP tools: a piece installed and silent there looks the same as one that
works. Run from GithubMaster it names the carrier of each (a ghm-* plugin, a plugin MCP server, a CLAUDE.md step).
What it adds to a workspace: .claude/hooks/doctor_cloud.py only (no hook, no setting); run it by hand:
`python -B .claude/hooks/doctor_cloud.py .` (an installed copy cannot see GithubMaster's plugins: run
`python -B <GithubMaster>/loadout/checks/doctor/doctor.cloud/doctor_cloud.py <repo>` for the carriers).
Cost every session: 0 at start, 0 per turn. Measured: not measured.

    python -B install.py <repo>          adds; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "doctor_cloud.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", Path(repo), "hookkit.py")   # it reads hookkit.wired


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    placed = repo / ".claude" / "hooks" / "doctor_cloud.py"
    bad += ["doctor_cloud.py not placed"] * (not placed.is_file())
    bad += ["install wrote settings"] * (repo / ".claude" / "settings.json").is_file()
    own = subprocess.run([sys.executable, "-B", str(HERE / "doctor_cloud.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"doctor_cloud selftest: {own.stdout.strip()[-300:]}"] * (own.returncode != 0)
    for item in bad:
        print("  " + item)
    print("doctor.cloud FAILED" if bad else "doctor.cloud OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("doctor.cloud installed")
