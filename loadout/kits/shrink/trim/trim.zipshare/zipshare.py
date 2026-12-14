"""zipshare: prints each tool's outputs by how much of them repeats earlier output in the session, worst first.

    python -S -B zipshare.py <transcript.jsonl> [more transcripts]
    python zipshare.py --selftest

Card 229, bred from suite-compression-redundancy x trim.same (heterosis). trim.same acts on exact repeats; this finds
near-repeats too. Each tool result is fed, in order, into one zlib stream per transcript (Z_SYNC_FLUSH after each), so
the bytes it adds are what the result costs beyond what the session already holds. Per tool it prints the calls, the raw
bytes, the bytes the stream adds, and the repeat share (1 minus added over raw), worst first. The table is deterministic:
the same input gives the same bytes. Prints nothing when no tool result is found.
Cost at start: 0; it runs only when called.
Measured: not measured.
"""

from __future__ import annotations

import json
import sys
import zlib
from pathlib import Path


def results(path: Path) -> list:
    """(tool name, output text) for each tool result in one transcript, in order."""
    names, pairs = {}, []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        message = row.get("message") if isinstance(row, dict) else None
        parts = message.get("content") if isinstance(message, dict) else None
        for part in parts if isinstance(parts, list) else []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use":
                names[part.get("id")] = str(part.get("name") or "?")
            elif part.get("type") == "tool_result":
                body = part.get("content")
                if isinstance(body, list):
                    body = "".join(str(item.get("text", "")) for item in body if isinstance(item, dict))
                pairs.append((names.get(part.get("tool_use_id"), "?"), str(body or "")))
    return pairs


def table(paths: list) -> list:
    """Rows (tool, calls, raw bytes, added bytes, repeat share), worst share first."""
    raw, added, calls = {}, {}, {}
    for path in paths:
        stream = zlib.compressobj()
        for tool, text in results(Path(path)):
            data = text.encode("utf-8")
            out = stream.compress(data) + stream.flush(zlib.Z_SYNC_FLUSH)
            raw[tool] = raw.get(tool, 0) + len(data)
            added[tool] = added.get(tool, 0) + len(out)
            calls[tool] = calls.get(tool, 0) + 1
    rows = [(tool, calls[tool], raw[tool], added[tool], 1 - added[tool] / raw[tool]) for tool in raw if raw[tool]]
    return sorted(rows, key=lambda row: (-row[4], row[0]))


def main(paths: list) -> int:
    rows = table(paths)
    if rows:
        print(f"{'tool':<28}{'calls':>7}{'raw bytes':>12}{'added':>12}{'repeat':>9}")
    for tool, count, raw, added, share in rows:
        print(f"{tool[:27]:<28}{count:>7}{raw:>12}{added:>12}{share * 100:>8.1f}%")
    return 0


def selftest() -> int:
    import tempfile
    top = Path(tempfile.mkdtemp())
    same = "src/app.py:1: import os\n" * 200
    bodies = [("Grep", same), ("Grep", same), ("Read", "unique text " * 5)]
    rows = []
    for n, (name, body) in enumerate(bodies):
        rows.append({"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": f"t{n}", "name": name, "input": {}}]}})
        rows.append({"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": f"t{n}", "content": body}]}})
    transcript = top / "s.jsonl"
    transcript.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    empty = top / "empty.jsonl"
    empty.write_text('{"type": "user", "message": {"role": "user", "content": "hi"}}\n', encoding="utf-8")
    got = table([str(transcript)])
    bad = ["the repeated Grep output is not the worst"] * (not got or got[0][0] != "Grep" or got[0][4] < 0.5)
    bad += ["the table is not the same on two runs"] * (table([str(transcript)]) != got)
    bad += ["a transcript with no tool result printed rows"] * (table([str(empty)]) != [])
    for item in bad:
        print("  " + item)
    print("ZIPSHARE FAILED" if bad else "ZIPSHARE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(sys.argv[1:]))
