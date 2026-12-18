"""route.cheapfirst: classifies a prompt by its verbs and prints one line naming the ladder's setting for that kind.

    python -B kits/find/route/route.cheapfirst/install.py <repo>          copies route_cheapfirst.py and hookkit.py to .claude/hooks/, wires the hook
    python -B kits/find/route/route.cheapfirst/route_cheapfirst.py --selftest   the proof: must print OK and exit 0

Card 169. Bred from route.ladder x openrouter-model-routing (far crossover). Why: a fixed ladder table is used by hand; the prompt's kind is picked by the word, not by a person each time. Copies the script and kits/hookkit.py to .claude/hooks/ and wires
UserPromptSubmit: . State lives in the git folder through hookkit load/save, never tracked. Cost every session: one hook run a prompt; at most 120 bytes when it speaks.
Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

sys.path.insert(0, str(HERE.parents[2]))                # loadout/kits: hookkit
import hookkit  # noqa: E402

# The starting ladder: nothing else writes route/ladder.json, and without it the hook never speaks (blocksGHM, 2026-12-18).
# Cheapest that fits each kind; the owner edits the file in the git folder, and a table already there is kept.
LADDER = {"find": {"model": "haiku", "effort": "low"},
          "debug": {"model": "sonnet", "effort": "medium"},
          "design": {"model": "opus", "effort": "high"}}


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "route_cheapfirst.py", {'UserPromptSubmit': ''}, "--hook")
    if not hookkit.load(repo, "route/ladder.json"):
        hookkit.save(repo, "route/ladder.json", LADDER)


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.cheapfirst installed")
