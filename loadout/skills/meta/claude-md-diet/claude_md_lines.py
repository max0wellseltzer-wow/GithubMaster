"""claude_md_lines.py - sort a CLAUDE.md line by line: what the code already says, and what only the file can say.

    python3 -B claude_md_lines.py <CLAUDE.md> [<repo>]     # one line per text line: number, bytes, tag, text
    python3 -B claude_md_lines.py --selftest

Tags: CODE-SAYS  the line names a path in backticks that exists in the repo (the code shows it; a candidate to cut);
      STALE-PATH the line names a backticked path that does not exist (a fault: the file is out of date);
      KEEP     anything else (a decision, a rule, a reason, a warning) - only the owner can say these.
The repo is the folder with .git or .claude beside it (default: the CLAUDE.md's own folder). Totals print last.
Standard library only. Reads only.
"""
from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

PATH = re.compile(r"`([\w./-]+/[\w./-]*|[\w-]+\.(?:py|md|json|txt|sh|yml|toml))`")


def repo_of(claude_md: Path) -> Path:
    return next((p for p in claude_md.resolve().parents if (p / ".git").exists() or (p / ".claude").is_dir()),
                claude_md.resolve().parent)


def classify(line: str, root: Path) -> str:
    paths = PATH.findall(line)
    if not paths:
        return "KEEP"
    found = [(root / path).exists() or any(root.rglob(Path(path).name)) for path in paths]
    if all(found):
        return "CODE-SAYS"
    return "STALE-PATH" if not any(found) else "CODE-SAYS?"


def report(text: str, root: Path) -> list[str]:
    rows, totals = [], {}
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        tag = classify(line, root)
        totals[tag] = totals.get(tag, 0) + len(line.encode())
        rows.append(f"{number:>4} {len(line.encode()):>4} B {tag:<11} {line[:90]}")
    rows.append("TOTAL " + "  ".join(f"{tag} {size} B" for tag, size in sorted(totals.items())))
    return rows


def selftest() -> int:
    root = Path(tempfile.mkdtemp())
    (root / ".claude").mkdir()
    (root / "loadout").mkdir()
    (root / "loadout" / "gate.py").write_text("x", encoding="utf-8")
    text = "Use `loadout/gate.py` for checks.\nSee `missing/thing.py` now.\nNever push to main without owner yes.\n"
    tags = [row.split()[3] if row.split()[3] != "CODE-SAYS?" else "CODE-SAYS?" for row in report(text, root)[:3]]
    problems = [] if tags == ["CODE-SAYS", "STALE-PATH", "KEEP"] else [f"tags wrong: {tags}"]
    print("\n".join(problems) or "selftest: ok")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if not argv:
        print(__doc__)
        return 0
    claude_md = Path(argv[0])
    root = Path(argv[1]) if len(argv) > 1 else repo_of(claude_md)
    print("\n".join(report(claude_md.read_text(encoding="utf-8"), root)))
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["-h"], ["--help"]):
        print(__doc__)
        sys.exit(0)
    sys.exit(main(sys.argv[1:]))
