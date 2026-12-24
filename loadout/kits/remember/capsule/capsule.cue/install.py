"""capsule.cue: "when X comes up, remember Y": a reminder said at the moment its file, command, failure or prompt comes up.

    python <GithubMaster>/loadout/kits/remember/capsule/capsule.cue/install.py <repo>
    python install.py --selftest

`capsule: when file:src/pay/*.py run the slow tests` in a prompt, or `capsule_cue.py add <cue> "<reminder>"`, stores it;
the hook says it beside the matching tool call, once a session, and says nothing at any start. `--share` keeps it in
config/cues.txt for every clone. Copies capsule_cue.py and kits/hookkit.py to .claude/hooks/. Stacks on anything
(capsule.date, its sister, waits for a day instead). Safe to run again.
Why: from Deck's `intentions` brace (workshop/research/2026-12-24_deck-ideas/README.md).
Cost every session: 0 bytes at start; one python -S run per file tool, shell call and prompt; tokens only when a cue
comes up. Measured: that page (tokens carried against the same reminders kept in the start text).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

EVENTS = {"PreToolUse": "Read|Edit|Write|MultiEdit|NotebookEdit|Bash|PowerShell", "PostToolUse": "Bash|PowerShell",
          "PostToolUseFailure": "Bash|PowerShell", "UserPromptSubmit": ""}


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "capsule_cue.py", EVENTS, "--hook")


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo)
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert sorted(cfg["hooks"]) == sorted(EVENTS), cfg["hooks"]
        assert (repo / ".claude" / "hooks" / "capsule_cue.py").read_bytes() == (HERE / "capsule_cue.py").read_bytes()
        snap = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
        install(repo)
        assert {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()} == snap, "a second install changed something"
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("capsule.cue installed")
