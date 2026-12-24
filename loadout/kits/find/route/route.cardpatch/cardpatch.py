"""route.cardpatch: a helper returns a patch to the card index, not prose; this applies it after checking paths.

    python .claude/hooks/cardpatch.py apply <patch.json> [--repo R]     exit 1, nothing written, if a path is missing
    python .claude/hooks/cardpatch.py show <path> [--repo R]            the stored card, or "no card"
    python cardpatch.py --selftest

The index is .claude/state/card-index.json: path (relative to the repo) -> card text. A patch is JSON:
{"set": {"<path>": "<card>"}, "drop": ["<path>"]}. Every path in "set" must exist under the repo; every path in
"drop" must be in the index. One bad path refuses the whole patch. Core only: the index is this piece's own file,
not the fractal card database.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

INDEX = ".claude/state/card-index.json"


def cardpatch_index(repo: Path) -> dict:
    try:
        return json.loads((repo / INDEX).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def cardpatch_apply(repo: Path, patch: dict) -> list[str]:
    """The refusals; when there are none the patch is written."""
    index, put, drop = cardpatch_index(repo), patch.get("set") or {}, patch.get("drop") or []
    if not isinstance(put, dict) or not isinstance(drop, list):
        return ["patch must be {\"set\": {path: card}, \"drop\": [path]}"]
    refused = [f"refused: {p} does not exist" for p in put if not (repo / p).exists()]
    refused += [f"refused: {p} has no card to drop" for p in drop if p not in index]
    if refused:
        return refused
    index.update({p: str(card) for p, card in put.items()})
    for p in drop:
        index.pop(p)
    (repo / INDEX).parent.mkdir(parents=True, exist_ok=True)
    (repo / INDEX).write_text(json.dumps(index, indent=1), encoding="utf-8")
    return []


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    (repo / "src").mkdir()
    (repo / "src" / "a.py").write_text("x", encoding="utf-8")
    bad = []
    bad += ["good patch refused"] * bool(cardpatch_apply(repo, {"set": {"src": "the src card", "src/a.py": "a card"}}))
    bad += ["card not stored"] * (cardpatch_index(repo).get("src") != "the src card")
    before = cardpatch_index(repo)
    said = cardpatch_apply(repo, {"set": {"src/ghost.py": "x", "src/a.py": "changed"}})
    bad += ["patch naming a missing file was not refused"] * (not said or "ghost.py" not in said[0])
    bad += ["refused patch still wrote"] * (cardpatch_index(repo) != before)
    bad += ["drop of an unknown card allowed"] * (not cardpatch_apply(repo, {"drop": ["nope"]}))
    bad += ["drop failed"] * bool(cardpatch_apply(repo, {"drop": ["src"]}) or "src" in cardpatch_index(repo))
    bad += ["a malformed patch was not refused"] * (not cardpatch_apply(repo, {"set": ["src"]}))
    for item in bad:
        print("  " + item)
    print("route.cardpatch FAILED" if bad else "route.cardpatch OK")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    repo = Path(args[args.index("--repo") + 1]) if "--repo" in args else Path(".")
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["apply"] and len(args) > 1:
        try:
            patch = json.loads(Path(args[1]).read_text(encoding="utf-8"))
        except (OSError, ValueError) as err:
            sys.exit(f"refused: patch unreadable: {err}")
        problems = cardpatch_apply(repo.resolve(), patch if isinstance(patch, dict) else {})
        print("\n".join(problems) or "patch applied")
        sys.exit(1 if problems else 0)
    if args[:1] == ["show"] and len(args) > 1:
        print(cardpatch_index(repo.resolve()).get(args[1], "no card"))
        sys.exit(0)
    print(__doc__)
    sys.exit(2)
