"""meter.glance: a statusline that says "spent N / cap M, rising" (card 134).

    python <GithubMaster>/loadout/kits/watch/meter/meter.glance/install.py <repo>
    python <GithubMaster>/loadout/kits/watch/meter/meter.glance/install.py --selftest

Copies glance.py to .claude/hooks/ and sets statusLine to run it, only when the settings have no statusLine (it never
replaces another piece's). What was spent comes from spend.perturn's scratch/spend/turns.csv; without that
piece the line still shows this session's tokens, its leak, Deck's task and the guard trips.
Cost every session: 0 at start; one run a redraw. Measured: not measured. Safe to run again.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

COMMAND = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/glance.py"'


def install(repo: Path) -> bool:
    """True when the settings' statusLine runs glance.py; False when another one is set and was left alone."""
    settings_merge.place(HERE, repo, "glance.py")
    target = Path(repo).resolve() / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    if "statusLine" in settings:
        return "glance.py" in json.dumps(settings["statusLine"])
    settings["statusLine"] = {"type": "command", "command": COMMAND}
    settings_merge.save(target, settings)
    return True


def told(runs: bool) -> str:
    return "meter.glance installed" if runs else (
        "meter.glance NOT RUNNING: another statusLine is set and was left alone. glance.py is in .claude/hooks/; to see it, "
        "have that command run it too")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    said = [told(install(repo)), told(install(repo))]
    target = repo / ".claude" / "settings.json"
    bad = ["glance.py not placed"] * (not (repo / ".claude" / "hooks" / "glance.py").is_file())
    bad += ["statusLine not set"] * (json.loads(target.read_text(encoding="utf-8")).get("statusLine", {}).get("command") != COMMAND)
    other = Path(tempfile.mkdtemp())
    (other / ".claude").mkdir()
    (other / ".claude" / "settings.json").write_text('{"statusLine": {"type": "command", "command": "mine"}}', encoding="utf-8")
    bad += ["an install that runs was not said to be one"] * (said != ["meter.glance installed"] * 2)
    done = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), str(other)], capture_output=True, text=True).stdout
    bad += [f"said installed while another statusLine keeps it from running: {done!r}"] * ("NOT RUNNING" not in done or "glance installed" in done)
    bad += ["replaced another statusLine"] * ("mine" not in (other / ".claude" / "settings.json").read_text(encoding="utf-8"))
    for item in bad:
        print("  " + item)
    print("meter.glance FAILED" if bad else "meter.glance OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    print(told(install(settings_merge.repo_arg(sys.argv[1:], __doc__))))
