"""spend.abort: Denies a tool call past its per-tool-name limit in abort.json.

    python <GithubMaster>/loadout/kits/limit/spend/spend.abort/install.py <repo>

Adds a PreToolUse hook (all tools); copies spend_abort.py and kits/hookkit.py to .claude/hooks/; writes
.claude/abort.json with generous defaults when it is absent (Bash 400, WebFetch 80, WebSearch 80, Agent 40), and
registers it as an allowed new file. Why: card 129 (budget.stop x a Bright Data governor skill). Cost every
session: 0 at start; one hook run per tool call. Measured: not measured. Stacks on anything. Safe to run again.

    python <GithubMaster>/loadout/kits/limit/spend/spend.abort/spend_abort.py --selftest   (the script's own selftest; this install.py takes only <repo>)
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

from spend_abort import DEFAULTS  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "spend_abort.py", {"PreToolUse": ""}, "--hook")
    conf = Path(repo) / ".claude" / "abort.json"
    if not conf.exists():
        conf.write_text(json.dumps(DEFAULTS, indent=1) + "\n", encoding="utf-8")
    settings_merge.allow_new(repo, [".claude/abort.json"], "spend.abort")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spend.abort installed")
