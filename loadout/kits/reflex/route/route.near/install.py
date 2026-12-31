"""route.near: a request for a sleeping tool in words nobody foresaw wakes it; a likely one is told to the owner alone.

    python <GithubMaster>/loadout/kits/reflex/route/route.near/install.py <repo>

Copies route_near.py, its table and hookkit.py to .claude/hooks/ and adds a UserPromptSubmit hook. It answers through
moments.base's rows and rules, so without moments.base it says nothing. moments.base brings it by itself (loadout/core.jsonl).
nearest: chorus.five's hint (asks Haiku, for a piece to install); delta: no model, no usage, and the tool that is there runs.
Cost every session: 0 bytes at start, 0 on ordinary prompts (3 in 1,000 wake a tool that was not meant). README.md has the marks.
A tool becomes reachable by one line in near.txt, then `python route_near.py build`. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "route_near.json")
    settings_merge.kit(HERE, repo, "route_near.py", {"UserPromptSubmit": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.near installed")
