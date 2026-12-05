"""recipe_find.py - the past recipe for a like task: the files and the test that passed, for a new prompt.

    python recipe_find.py <repo> "<the new task, as typed>"
    python recipe_find.py --selftest

Reads only. The recipes are kept by memory.recipes (recipes.py) in <git dir>/ghm-recipes.jsonl; this asks its
offer() for the best one. A prompt with fewer than three real words, or no recipe at MATCH overlap, prints
nothing. A recipe is a lead, never an order. Standard library only.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

GHM = next(p for p in Path(__file__).resolve().parents if (p / "loadout" / "skillsGHM.py").is_file())
sys.path.insert(0, str(GHM / "loadout" / "kits" / "remember" / "memory" / "memory.recipes"))
import recipes  # noqa: E402  (store, words and offer, shared with the hook)


def selftest() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        store = recipes.store(repo)
        recipe = {"t": "2026-01-02", "asked": "fix the parser crash on empty input in the csv reader",
                  "edited": ["csv_reader.py"], "commands": ["python -m pytest tests/test_csv.py"],
                  "test": "python -m pytest tests/test_csv.py"}
        store.write_text(json.dumps(recipe) + "\n", encoding="utf-8")
        found = recipes.offer(repo, "the parser crashes on empty input, csv reader again")
        if not found or "csv_reader.py" not in found:
            problems.append("a like prompt did not get the recipe")
        if recipes.offer(repo, "write a changelog entry for the release"):
            problems.append("an unlike prompt got a recipe")
        if recipes.offer(repo, "fix it") is not None:
            problems.append("a prompt under three words got a recipe")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("RECIPE FIND " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) != 2:
        print(__doc__.split("\n\n")[1])
        return 2
    text = recipes.offer(Path(argv[0]), argv[1])
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(text or "NO RECIPE: no past task here is close enough (or this is not a git repo).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
