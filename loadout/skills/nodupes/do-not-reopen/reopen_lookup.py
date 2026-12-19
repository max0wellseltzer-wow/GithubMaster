"""Look up sealed questions: which sections of the do-not-reopen list match your words, and what reopens each. Reads only.

    python -S -B reopen_lookup.py <word> [<word> ...] [--list <file>]
    python -S -B reopen_lookup.py --selftest

A section is a `## ` heading and what follows it, up to the next one. A word matches a section when it appears in
the section's text (not case, words of three letters or more). The lines that say the status, and what a reopening
requires, are printed under each match. Default list: workshop/vaults/rules/harness-do-not-reopen-list.md in GithubMaster.
Standard library only.
"""

from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

DEFAULT = Path(__file__).resolve().parents[4] / "workshop" / "vaults" / "rules" / "harness-do-not-reopen-list.md"
KEY = re.compile(r"status|requires|reopening", re.I)


def sections(text: str) -> list[tuple[str, list[str]]]:
    out, title, body = [], "", []
    for line in text.splitlines():
        if line.startswith("## "):
            if title:
                out.append((title, body))
            title, body = line[3:].strip(), []
        elif title:
            body.append(line)
    return out + ([(title, body)] if title else [])


def matches(text: str, words: list[str]) -> list[tuple[str, list[str]]]:
    keys = [w.lower() for w in words if len(w) >= 3]
    found = []
    for title, body in sections(text):
        blob = (title + " " + " ".join(body)).lower()
        if any(key in blob for key in keys):
            found.append((title, [line.strip() for line in body if KEY.search(line)][:6]))
    return found


def lookup(path: Path, words: list[str]) -> int:
    if not path.is_file():
        print(f"no list at {path}: nothing is sealed there")
        return 0
    found = matches(path.read_text(encoding="utf-8", errors="replace"), words)
    if not found:
        print(f"no sealed section holds any of: {' '.join(words)}. That does not prove the question is open.")
        return 0
    for title, lines in found:
        print(f"## {title}")
        print("\n".join("   " + line[:200] for line in lines) or "   (no status or reopening line in this section)")
    return 0


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "list.md"
        path.write_text("# LIST\n## 1. Old slaving route\n**Status:** Retired.\n**Legal reopening requires:** a new observable.\n"
                        "## 2. Boundary tests\n**Status:** Collapsed.\n", encoding="utf-8")
        text = path.read_text(encoding="utf-8")
        hit = matches(text, ["slaving", "route"])
        checks = [
            ("the matching section is found", len(hit) == 1 and hit[0][0] == "1. Old slaving route"),
            ("its reopening line is printed", any("requires" in line for line in hit[0][1])),
            ("an unrelated word finds nothing", matches(text, ["zebra"]) == []),
            ("the default list exists in GithubMaster", DEFAULT.is_file()),
        ]
        bad = [name for name, ok in checks if not ok]
        print("selftest:", "PASS" if not bad else "FAIL " + ", ".join(bad))
        return 1 if bad else 0


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    args = sys.argv[1:]
    path = DEFAULT
    if "--list" in args:
        i = args.index("--list")
        path, args = Path(args[i + 1]), args[:i] + args[i + 2:]
    if not args:
        print(__doc__)
        return 2
    return lookup(path, args)


if __name__ == "__main__":
    sys.exit(main())
