"""lint_pack.py - a lint for your own output shape: make a spec from one example, then check any draft against it.

    python3 -B lint_pack.py from-example <example.txt> <name>     # prints a spec (JSON); saves nothing
    python3 -B lint_pack.py run <spec.json> <draft.txt>          # exit 1 on any FAIL
    python3 -B lint_pack.py --selftest

A spec says: each LABEL (a word in capitals then a colon, at the start of a line) appears once, in the example's order;
no forbidden pattern appears; no line is longer than max_line. The example is the proof of the shape: its labels are the
labels. Standard library only. Advisory: it names each fault, it never rewrites a draft.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

LABEL = re.compile(r"^([A-Z][A-Z /-]{1,20}):")


def from_example(text: str, name: str) -> dict:
    labels = []
    for line in text.splitlines():
        found = LABEL.match(line)
        if found and found.group(1) not in labels:
            labels.append(found.group(1))
    return {"name": name, "labels": labels, "order": True, "forbid": ["TODO", "\\bTBD\\b"], "max_line": 160}


def run(spec: dict, draft: str) -> list[str]:
    lines, report = draft.splitlines(), []
    where = {}
    for number, line in enumerate(lines, 1):
        found = LABEL.match(line)
        if found:
            where.setdefault(found.group(1), []).append(number)
    for label in spec["labels"]:
        count = len(where.get(label, []))
        report.append(f"FAIL: {label} appears {count} times, must be once" if count != 1 else f"PASS: {label}")
    if spec.get("order"):
        spots = [where[label][0] for label in spec["labels"] if label in where]
        if spots != sorted(spots):
            report.append("FAIL: labels are out of order")
    for pattern in spec.get("forbid", []):
        hits = [number for number, line in enumerate(lines, 1) if re.search(pattern, line)]
        if hits:
            report.append(f"FAIL: forbidden {pattern!r} on line {hits[0]}")
    long_lines = [number for number, line in enumerate(lines, 1) if len(line) > spec.get("max_line", 160)]
    if long_lines:
        report.append(f"FAIL: lines too long: {long_lines[:5]}")
    return report


def selftest() -> int:
    example = "RESULT: one line\nFILES:  a.py\nOPEN:   none\n"
    spec = from_example(example, "demo")
    problems = [] if spec["labels"] == ["RESULT", "FILES", "OPEN"] else [f"labels wrong: {spec['labels']}"]
    good = run(spec, "RESULT: done\nFILES: a.py\nOPEN: none\n")
    problems += [] if all(line.startswith("PASS") for line in good) else [f"good draft failed: {good}"]
    bad = run(spec, "FILES: a.py\nRESULT: done\nRESULT: again\nTODO later\n")
    for wanted in ("RESULT appears 2 times", "labels are out of order", "forbidden", "OPEN appears 0"):
        problems += [] if any(wanted in line for line in bad) else [f"missed {wanted}: {bad}"]
    print("\n".join(problems) or "selftest: ok")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) == 3 and argv[0] == "from-example":
        print(json.dumps(from_example(Path(argv[1]).read_text(encoding="utf-8"), argv[2]), indent=1))
        return 0
    if len(argv) == 3 and argv[0] == "run":
        report = run(json.loads(Path(argv[1]).read_text(encoding="utf-8")), Path(argv[2]).read_text(encoding="utf-8"))
        print("\n".join(report))
        return 1 if any(line.startswith("FAIL") for line in report) else 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
