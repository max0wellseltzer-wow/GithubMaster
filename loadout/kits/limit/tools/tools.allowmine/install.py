"""tools.allowmine: derives a read-only permission allowlist (Bash prefixes, MCP read tools) from the Claude Code transcripts on this machine, ranked by how often each was asked.

Why: idea #46 (2026-12-18): every permission prompt for a read-only call costs a turn of the owner's attention;
the built-in /fewer-permission-prompts reads transcripts one session at a time and needs a person at the prompt.
This reads all of them, offline, and prints the rules (--json: the settings shape) for a preset to carry.
What it adds: .claude/hooks/allowmine.py, run by hand. No hook, no setting: it never writes an allow rule itself.
Cost every session: 0 at start, 0 per turn. Measured: not measured.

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
    settings_merge.place(HERE, repo, "allowmine.py")


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad += ["allowmine.py not placed"] * (not (repo / ".claude" / "hooks" / "allowmine.py").is_file())
    bad += ["install wrote settings"] * (repo / ".claude" / "settings.json").is_file()
    own = subprocess.run([sys.executable, "-B", str(HERE / "allowmine.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"allowmine selftest: {own.stdout.strip()[-300:]}"] * (own.returncode != 0)
    for item in bad:
        print("  " + item)
    print("tools.allowmine FAILED" if bad else "tools.allowmine OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("tools.allowmine installed")
