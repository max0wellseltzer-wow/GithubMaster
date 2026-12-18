"""index.alias: which piece do I want for this job? Five names, one line each, by words, from index.finder's ranking.

    python .claude/hooks/alias.py <words>      the best 5 names for the words, one line each; nothing when none match
    python -B alias.py --selftest

Core only: front end over index.finder (index_finder.py's find(): tools, skills, pieces, memory sections, one ranking).
Card 197, bred from index.finder x skills-index (grafting: a one-line reach-for-this note per name, found by word).
Why: a session that knows the job but not the name of the piece or skill that does it searches or guesses; this gives
the name and what it is for, in five lines, and reads nothing else. install.py refuses until index.finder is installed,
since this file imports it from beside it. Cost every session: 0 at start; one process per lookup, run by hand.
Measured: not measured (the floor, the right name in the top 5 as often as index.finder alone, is not run).
"""

import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)
if LOADOUT:                                   # inside the checkout: find index.finder in its piece folder
    sys.path.insert(0, str(LOADOUT))
    import settings_merge  # noqa: E402
    sys.path.insert(0, str(settings_merge.find_piece("index.finder")))
sys.path.insert(0, str(HERE))                 # installed: index_finder.py sits beside this file
import index_finder  # noqa: E402

LIMIT = 5


def names(top: Path, words: str) -> list:
    """The best LIMIT lines for the words, each "<kind> <name> - <what>"."""
    if not words.strip():
        return []
    return index_finder.find(top, words, LIMIT)


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        top = Path(tmp)
        skill = top / ".claude" / "skills" / "deploy-staging"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("---\nname: deploy-staging\ndescription: ship the staging build to the test host\n---\n",
                                        encoding="utf-8")
        got = names(top, "ship staging build")
        bad += [f"no skill for 'ship staging build': {got}"] * (not any("deploy-staging" in line for line in got))
        bad += [f"more than {LIMIT} names: {len(got)}"] * (len(got) > LIMIT)
        bad += ["a word that matches nothing printed a name"] * bool(names(top, "zzqxwv"))
        bad += ["empty words printed names"] * bool(names(top, "  "))
    for item in bad:
        print("  " + item)
    print("index.alias FAILED" if bad else "index.alias OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    for line in names(Path.cwd(), " ".join(sys.argv[1:])):
        print(line)
