"""route.twophase: a card is prepared in a file outside the lead's context and shown only if every claim checks.

    python .claude/hooks/twophase.py check <card file> [--repo R]      prints the card if it passes, else a refusal
    python twophase.py --selftest

Phase one is a helper writing the card to a file the lead never reads. Phase two is this script. A claim is a
card line of the form
    - `path` exists
    - `path:LINE` says "quoted text"
    - `path` says "quoted text"
Each is checked against the repo. Lines of other shapes are prose and pass through. If any claim is false the lead
gets one line naming the false claims, never the card. Exit 0 when shown, 1 when refused. Core only: the claim marks
are these three forms, not card 052's.
"""

from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

CLAIM = re.compile(r'^\s*[-*]\s*`([^`]+?)(?::(\d+))?`\s+(exists|says\s+"([^"]+)")\s*$')


def twophase_false(repo: Path, card: str) -> list[str]:
    wrong = []
    for line in card.splitlines():
        got = CLAIM.match(line)
        if not got:
            continue
        path, at, _, quote = got.groups()
        target = repo / path
        if not target.is_file() and not (quote is None and target.exists()):
            wrong.append(f"{path} does not exist")
        elif quote is not None:
            lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
            region = lines[int(at) - 1:int(at)] if at else lines
            if not any(quote in x for x in region):
                wrong.append(f'{path}{":" + at if at else ""} does not say "{quote}"')
    return wrong


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    (repo / "a.py").write_text("one\ndef install():\n    pass\n", encoding="utf-8")
    good = 'Card for a.\n- `a.py` exists\n- `a.py:2` says "def install"\n- `a.py` says "pass"\nprose line, not a claim\n'
    bad = ["a true card was refused"] * bool(twophase_false(repo, good))
    planted = [good + '- `a.py:1` says "def install"', good + "- `ghost.py` exists", good + '- `a.py` says "never written"']
    for card in planted:
        bad += ["a planted false claim passed"] * (not twophase_false(repo, card))
    bad += ["prose was checked"] * bool(twophase_false(repo, "just words about ghost.py"))
    for item in bad:
        print("  " + item)
    print("route.twophase FAILED" if bad else "route.twophase OK")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["check"] and len(args) > 1:
        repo = Path(args[args.index("--repo") + 1]) if "--repo" in args else Path(".")
        try:
            text = Path(args[1]).read_text(encoding="utf-8", errors="replace")
        except OSError as err:
            sys.exit(f"twophase: no card to check: {err}")
        wrong = twophase_false(repo.resolve(), text)
        print(text.rstrip() if not wrong else f"card refused, {len(wrong)} false claim(s): " + "; ".join(wrong[:5]))
        sys.exit(1 if wrong else 0)
    print(__doc__)
    sys.exit(2)
