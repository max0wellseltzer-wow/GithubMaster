"""Big asks are split into 3-7 one-subject blocks in flow/plan.md before any work.

Why: Max, 2026-12-11: "if we have a way to automatically or semi-automatically break down tasks ... Claude will
think and feel about one thing ... in one burst". One task spread across turns scored 39% lower (Breunig, "How Long
Contexts Fail", 2025, cited in goal.line); a big ask cut into one-subject blocks gives each burst a small whole.
Stratagem 1 of the flow protocol; the plan it makes (flow/plan.md) is what the later flow pieces read.
Cost every session: 0 bytes at start; one hook run per prompt and per tool call; ~700 bytes when a big ask
opens a split, one refusal line per write refused until the plan is whole.
Measured: not measured.
The hook itself is flow_split.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies flow_split.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "flow_split.py", {'UserPromptSubmit': '', 'PreToolUse': ''}, "--hook")


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    print("flow.split installed")
