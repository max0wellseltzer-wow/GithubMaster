"""repeats - how much of what tools return a session has already been shown (kill test of card 63, trim.chunk).

    python -B workshop/bench/repeatsGHM.py [--projects DIR] [--min 400]
    python -B workshop/bench/repeatsGHM.py --selftest

Reads every session transcript (*.jsonl) under DIR (default ~/.claude/projects) and, for each tool, counts
(1) results of at least --min bytes that are byte-for-byte the same as an earlier result of the same session, and
(2) the bytes of lines (20 characters or more, a Read's line-number prefix cut) that an earlier result of the same
session already held. (1) is what trim.same does for a shell command and what trim.chunk's pointer would do for any
tool; (2) is the most any chunk pointer could take out. It writes nothing and runs no model.

Why: card 63 asks "is a repeated output just a pointer?". Its kill test is paid (long task, re-reads must not
rise). This is the free test before it: if there is little to point at, the paid one is not worth running.
Cost every session: none. It is a measure, not a piece.
"""

import argparse
import collections
import hashlib
import json
import sys
import tempfile
from pathlib import Path

LINE = 20


def result_text(block: dict) -> str | None:
    body = block.get("content")
    if isinstance(body, list):
        body = "".join(part.get("text", "") for part in body if isinstance(part, dict))
    return body if isinstance(body, str) else None


def session_results(path: Path):
    """(tool name, text) of every tool result in one transcript, in order."""
    names = {}
    for row in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            blocks = (json.loads(row).get("message") or {}).get("content")
        except ValueError:
            continue
        for block in blocks if isinstance(blocks, list) else []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                names[block.get("id")] = block.get("name", "?")
            elif isinstance(block, dict) and block.get("type") == "tool_result":
                text = result_text(block)
                if text is not None:
                    yield names.get(block.get("tool_use_id"), "?"), text


def count(folder: Path, floor: int) -> dict:
    tally = collections.defaultdict(lambda: collections.Counter())
    for path in sorted(folder.rglob("*.jsonl")):
        whole, lines = set(), set()
        for tool, text in session_results(path):
            row = tally[tool]
            if len(text) >= floor:
                row["big"] += 1
                digest = hashlib.sha256(text.encode()).hexdigest()
                row["same"] += digest in whole
                whole.add(digest)
            fresh = set()
            for raw in text.split("\n"):
                head, _, rest = raw.partition("\t")
                line = (rest if head.strip().isdigit() else raw).strip()
                if len(line) >= LINE:
                    row["bytes"] += len(line)
                    row["seen"] += len(line) if line in lines else 0
                    fresh.add(line)
            lines |= fresh
    return tally


def selftest() -> int:
    bad, folder = [], Path(tempfile.mkdtemp())

    def use(i, name):
        return {"message": {"content": [{"type": "tool_use", "id": i, "name": name}]}}

    def result(i, text):
        return {"message": {"content": [{"type": "tool_result", "tool_use_id": i, "content": text}]}}
    big = "".join(f"{n}\tdef function_number_{n}(): return {n}\n" for n in range(1, 40))      # a Read result
    other = "".join(f"{n}\tclass UnrelatedThing{n}: pass  # nothing like it\n" for n in range(1, 40))
    rows = [use("a", "Read"), result("a", big), use("x", "Read"), result("x", other), use("b", "Read"), result("b", big), use("c", "Read"), result("c", big + "9\tprint('a new line here')\n"),
            use("d", "Bash"), result("d", "short"), use("e", "Bash"), result("e", "short")]
    (folder / "one.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
    (folder / "two.jsonl").write_text("\n".join(json.dumps(r) for r in rows[:2]), encoding="utf-8")   # another session: never a repeat of the first
    got = count(folder, 400)
    read, bash = got["Read"], got["Bash"]
    bad += [f"Read: 5 big results, 1 whole repeat in one session was expected, got {dict(read)}"] * ((read["big"], read["same"]) != (5, 1))
    one = sum(len(f"def function_number_{n}(): return {n}") for n in range(1, 40))     # the lines of one read, in bytes
    bad += [f"Read: reads 2 and 3 repeat the lines of read 1, {2 * one} bytes expected, got {read['seen']}"] * (read["seen"] != 2 * one)
    bad += ["a result under the floor counted as big, or a repeat of it counted"] * (bash["big"] != 0 or bash["same"] != 0)
    bad += ["a line under 20 characters counted"] * (bash["bytes"] != 0)
    bad += ["two sessions shared a memory"] * (count(folder, 400)["Read"]["same"] != 1)
    for item in bad:
        print("  " + item)
    print("REPEATS FAILED" if bad else "REPEATS OK (whole repeats and seen lines counted per session; short results ignored)")
    return 1 if bad else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--projects", type=Path, default=Path.home() / ".claude" / "projects")
    ap.add_argument("--min", type=int, default=400)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    done = count(a.projects, a.min)
    print(f"{len(list(a.projects.rglob('*.jsonl')))} transcripts under {a.projects}")
    print("| tool | results >= min | whole repeats | line bytes | line bytes seen before | share |")
    print("|---|---|---|---|---|---|")
    for tool, row in sorted(done.items(), key=lambda kv: -kv[1]["bytes"])[:6]:
        print(f"| {tool} | {row['big']} | {row['same']} | {row['bytes']} | {row['seen']} | {100 * row['seen'] / max(row['bytes'], 1):.1f}% |")
