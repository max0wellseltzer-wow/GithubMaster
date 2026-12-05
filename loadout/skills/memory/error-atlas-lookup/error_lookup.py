"""error_lookup.py - an error's signature, looked up in this repo's error atlas: the fix a past session passed.

    python error_lookup.py <repo> < error.txt             the error text on stdin
    python error_lookup.py <repo> --text "<error line>"   the error text on the command line
    python error_lookup.py --selftest

Reads only. The signature comes from memory.errors (error_atlas.signature), the atlas from its file
<repo>/.claude/error-atlas.jsonl (error_atlas.load). An exact match on the blurred signature comes first; then a
near match (at least 85% alike), which is marked NEAR. A match is a lead, never a cure. Standard library only.
"""

from __future__ import annotations

import difflib
import json
import sys
import tempfile
from pathlib import Path

GHM = next(p for p in Path(__file__).resolve().parents if (p / "loadout" / "skillsGHM.py").is_file())
sys.path.insert(0, str(GHM / "loadout" / "kits" / "remember" / "memory" / "memory.errors"))
import error_atlas  # noqa: E402  (the signature and the atlas file, shared with the hook)

NEAR = 0.85


def lookup(root: Path, error: str) -> tuple[str, list[dict]]:
    """('exact' | 'near' | 'none', the matching atlas entries, newest last)."""
    _, sig = error_atlas.signature(error)
    entries = error_atlas.load(root / ".claude" / "error-atlas.jsonl")
    exact = [entry for entry in entries if entry.get("sig") == sig]
    if exact:
        return "exact", exact[-1:]
    scored = [(difflib.SequenceMatcher(None, sig, entry.get("sig", "")).ratio(), entry) for entry in entries]
    near = sorted((pair for pair in scored if pair[0] >= NEAR), key=lambda pair: -pair[0])
    return ("near", [pair[1] for pair in near[:3]]) if near else ("none", [])


def show(kind: str, entries: list[dict]) -> str:
    if kind == "none":
        return "NO MATCH: this repo's atlas holds no past fix for this error. Hunt it fresh, then the hook keeps the fix."
    out = [f"{kind.upper()} MATCH ({len(entries)}): a lead, not a cure. Check it against this error first."]
    for entry in entries:
        out.append(f"seen {entry.get('date', '?')}: {entry.get('line', '')[:160]}")
        out.append(f"  edited: {', '.join(entry.get('edits') or []) or '-'}")
        out.append(f"  passed: {entry.get('fix', '')[:200]}")
    return "\n".join(out)


def selftest() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / ".claude").mkdir()
        error = "Traceback (most recent call last):\nFileNotFoundError: [Errno 2] No such file or directory: '/home/a/data_1.csv'"
        line, sig = error_atlas.signature(error)
        entry = {"sig": sig, "line": line, "failed": "python run.py", "edits": ["run.py"],
                 "fix": "python run.py --path data", "date": "2026-01-02"}
        (root / ".claude" / "error-atlas.jsonl").write_text(json.dumps(entry) + "\n", encoding="utf-8")
        kind, got = lookup(root, "FileNotFoundError: [Errno 2] No such file or directory: '/tmp/other/data_9.csv'")
        if kind != "exact" or not got:
            problems.append("the same error with another path and number did not match exactly")
        kind, _ = lookup(root, "ValueError: a wholly unrelated problem with the cache")
        if kind != "none":
            problems.append("an unrelated error matched the atlas")
        if "NO MATCH" not in show("none", []) or "EXACT MATCH" not in show("exact", [entry]):
            problems.append("the printed report does not say match or no match")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("ERROR LOOKUP " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if not argv:
        print(__doc__.split("\n\n")[1])
        return 2
    text = argv[2] if argv[1:2] == ["--text"] and len(argv) > 2 else sys.stdin.read()
    if not text.strip():
        print("REFUSED: no error text given (pipe it on stdin or pass --text)")
        return 2
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    kind, entries = lookup(Path(argv[0]), text)
    print(show(kind, entries))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
