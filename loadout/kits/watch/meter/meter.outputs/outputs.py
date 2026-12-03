"""outputs.py <transcript.jsonl>: the 5 biggest tool outputs of a session, by bytes, with the tool's name.

    python -S -B .claude/hooks/outputs.py <transcript.jsonl>
    python outputs.py --selftest

Card 137 (meter.outputs; bred: budget.count x cost-myth-test, crossover). budget.count counts a text's tokens; this
names where the bytes went: each tool_result in the transcript is matched to its tool_use (by id) and sorted by size
in UTF-8 bytes. Prints up to 5 lines "<bytes> <tool> <first 40 characters of the output>"; exit 1 with none. Reads the
transcript only; no model, no network. Cost every session: 0 at start; one script run when called. Measured: not
measured.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def biggest(path: Path, top: int = 5) -> list[tuple[int, str, str]]:
    names, found = {}, []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            body = (json.loads(line).get("message") or {}).get("content")
        except ValueError:
            continue
        for block in body if isinstance(body, list) else []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use":
                names[block.get("id")] = block.get("name", "?")
            elif block.get("type") == "tool_result":
                raw = block.get("content")
                text = raw if isinstance(raw, str) else "".join(b.get("text", "") for b in raw or [] if isinstance(b, dict))
                found.append((len(text.encode("utf-8")), names.get(block.get("tool_use_id"), "?"), " ".join(text.split())[:40]))
    return sorted(found, reverse=True)[:top]


def main(argv: list[str]) -> int:
    try:
        found = biggest(Path(argv[0])) if argv else []
    except OSError:
        found = []
    print("\n".join(f"{size} {tool} {head}" for size, tool, head in found))
    return 0 if found else 1


def selftest() -> int:
    import tempfile
    here = Path(tempfile.mkdtemp()) / "t.jsonl"
    rows = []
    for n, (tool, size) in enumerate([("Read", 500), ("Bash", 90), ("Grep", 3000), ("Read", 20), ("Bash", 700), ("Glob", 40), ("Read", 1000)]):
        rows.append({"message": {"role": "assistant", "content": [{"type": "tool_use", "id": f"u{n}", "name": tool}]}})
        shape = "e" * size if n == 4 else [{"type": "text", "text": "é" * (size // 2)}]      # one result is a plain string
        rows.append({"message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"u{n}", "content": shape}]}})
    here.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    got = [(s, t) for s, t, _ in biggest(here)]
    want = [(3000, "Grep"), (1000, "Read"), (700, "Bash"), (500, "Read"), (90, "Bash")]
    bad = [f"top 5 by hand: {want}; got {got}"] * (got != want)
    bad += ["missing file exited 0"] * (main([str(here) + "x"]) != 1)
    bad += ["no argument exited 0"] * (main([]) != 1)
    for item in bad:
        print("  " + item)
    print("meter.outputs FAILED" if bad else "meter.outputs OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
