"""Install run.cpu (run_cpu.py): sessions on one machine take turns on files, git, heavy commands and memory, and can be
told things while they run. Silent until two collide.

    python <GithubMaster>/loadout/kits/limit/run/run.cpu/install.py <repo>
    python install.py --selftest

Copies run_cpu.py and kits/hookkit.py to .claude/hooks/ and wires the events below. Every workspace that has it shares one
state file per machine, so it does its work only where two or more sessions have it. Stacks on anything. Safe to run again.
Not measured with a model: it adds no text until something collides.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

EVENTS = {"PreToolUse": "Bash|PowerShell|Edit|Write|MultiEdit|NotebookEdit|Agent|Task", "PostToolBatch": "",
          "UserPromptSubmit": "", "Notification": "permission_prompt|elicitation_dialog", "SubagentStop": "",
          "Stop": "", "StopFailure": "", "SessionEnd": ""}


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "run_cpu.py", EVENTS)


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        install(Path(tmp))
        settings = Path(tmp) / ".claude" / "settings.json"
        before = settings.read_bytes()
        wired = json.loads(before)["hooks"]
        assert {event: groups[0].get("matcher", "") for event, groups in wired.items()} == EVENTS, wired
        assert "run_cpu.py" in " ".join(g[0]["hooks"][0]["command"] for g in wired.values())
        assert sorted(p.name for p in (Path(tmp) / ".claude" / "hooks").iterdir()) == ["hookkit.py", "run_cpu.py"]
        install(Path(tmp))
        assert settings.read_bytes() == before, "a second run changed the settings"
    print("run.cpu install selftest OK")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("run.cpu installed")
