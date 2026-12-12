"""stack_check - checks a stack draft before it is saved: every piece exists, every stack it includes exists, and
the programs its pieces need are on this PC.

    python -B <GithubMaster>/loadout/skills/setup/stack-composer/stack_check.py <draft.txt>
    python -B <GithubMaster>/loadout/skills/setup/stack-composer/stack_check.py --selftest

A stack file is one piece per line, `<kind>/<thing>/<variant> [arguments]`; `#` starts a comment; `stack <name>`
includes another stack's pieces first (loadout/applyGHM.py read_stack). Pieces are found with
settings_merge.find_piece; the programs come from readyGHM.needs and readyGHM.missing. Writes nothing.
Exit 0 when every piece and include is found (a missing program is reported, not an error), 1 when one is not,
2 on a refusal. Standard library only.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

LOADOUT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(LOADOUT))
import readyGHM  # noqa: E402
import settings_merge  # noqa: E402

STACKS = LOADOUT / "stacks"


def parse(text: str) -> tuple[list[str], list[str]]:
    """The piece names and the included stack names of a draft, comments and blank lines dropped."""
    pieces, includes = [], []
    for raw in text.splitlines():
        words = raw.split("#", 1)[0].split()
        if not words:
            continue
        if words[0] == "stack" and len(words) == 2:
            includes.append(words[1])
        else:
            pieces.append(words[0])
    return pieces, includes


def faults(pieces: list[str], includes: list[str]) -> list[str]:
    bad = [f"stack {name}: no stacks/{name}.txt" for name in includes if not (STACKS / f"{name}.txt").is_file()]
    for piece in pieces:
        try:
            settings_merge.find_piece(piece)
        except LookupError as error:
            bad.append(str(error))
    return bad


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if not argv or not Path(argv[0]).is_file():
        print(__doc__)
        return 2
    pieces, includes = parse(Path(argv[0]).read_text(encoding="utf-8"))
    bad = faults(pieces, includes)
    for program, users in readyGHM.missing(pieces).items():
        print(f"NEEDS {program} (used by {', '.join(users)}): not on this PC")
    print("\n".join(bad) or f"OK: {len(pieces)} pieces and {len(includes)} includes, every one found")
    return 1 if bad else 0


def selftest() -> int:
    bad = []
    pieces, includes = parse("# a test\nstack lean\nkits/limit/deny/deny.base  # comment\n\nno/such/piece.base\n")
    if pieces != ["kits/limit/deny/deny.base", "no/such/piece.base"] or includes != ["lean"]:
        bad.append("the draft was not parsed into pieces and includes")
    found = faults(["kits/limit/deny/deny.base"], ["lean"])
    if found:
        bad.append("a real piece or stack was called missing: " + "; ".join(found))
    if len(faults(["no/such/piece.base"], ["nope"])) != 2:
        bad.append("a missing piece or stack was not reported")
    with tempfile.TemporaryDirectory() as tmp:
        draft = Path(tmp) / "draft.txt"
        draft.write_text("kits/limit/deny/deny.base\n", encoding="utf-8")
        if main([str(draft)]) != 0:
            bad.append("a good draft did not exit 0")
    print("\n".join(bad) or "selftest: ok (draft parsed, real pieces found, missing ones reported)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
