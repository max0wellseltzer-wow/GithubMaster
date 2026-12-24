"""Cap what a subagent hands back: a long reply goes to a file, the parent gets the path and the findings.

    python <GithubMaster>/loadout/kits/limit/subagents/subagents.card/install.py <repo>
    python install.py --selftest

Installs the SubagentStop hook subagent_card.py as .claude/hooks/subagent_card.py. A subagent's reply sits in
the parent's context and is read again by every later request of the parent; a reply over GHM_CARD_BYTES
(default 6,000; 0 turns it off) is held once, so the long text goes to scratch/agents/<agent_id>.md and the
parent is handed the path and the findings, at most 1,500 bytes. Each reply's size is one line in the ledger
<git dir>/ghm-subagent-cards.jsonl, which `subagent_card.py report` counts. The helper types themselves (lean-reader, lean-worker) are subagents.lean;
the allowance a helper is told at its start is route.allowance: this one holds the reply that came back anyway.
Safe to run again. In no preset.
"""

import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/subagent_card.py"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    hook = repo / ".claude" / "hooks" / "subagent_card.py"
    hook.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "subagent_card.py", hook)
    settings_merge.merge(repo, {"SubagentStop": [{"hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp)
        install(repo)
        install(repo)
        bad += ["the card hook was not copied"] * (not (repo / ".claude/hooks/subagent_card.py").is_file())
        settings = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))
        groups = settings.get("hooks", {}).get("SubagentStop", [])
        bad += [f"SubagentStop holds {len(groups)} groups after two installs, wanted 1"] * (len(groups) != 1)
    for line in bad:
        print("  " + line)
    print("SUBAGENTS CARD FAILED" if bad else "SUBAGENTS CARD OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("subagents.card installed")
