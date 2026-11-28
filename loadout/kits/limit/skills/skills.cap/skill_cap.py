"""Is a skill's body small enough to be read whole, and free of one program's tool names? Installed by skills.cap
as .claude/hooks/skill_cap.py. Standard library only. No model.

    python skill_cap.py [<folder or SKILL.md> ...] [--cap BYTES]      # exit 1 when a body is over the cap

With no path it reads <repo>/.claude/skills. A skill is a SKILL.md, or any .md file handed to it by name or found
directly in a folder handed to it (a vault of skill pages). The body is the file after its `---` header.

Fault: a body over the cap (8,192 bytes unless --cap says otherwise). The rule and the number are from the
authoring rules of a collection of plugins written to run in several coding programs (the harness
`code-rules/020-agent-skill-authoring.md` in Max's brain repo): "Cap skill body at ~8 KB. Push longer reference
material into `skills/<name>/references/` files", because one of those programs cuts a body off there. Claude Code
does not cut a skill at 8 KB; here the cap is a budget: a skill's body enters the context whole when it is used.

Note, not a fault: wording that names a tool of one program ("use the Read tool", "TodoWrite"). The same rules
ask for action verbs ("open the file"), since other programs lack those tools; and a session on a model that
reads through the shell and never calls Read (sonnet-5-5, measured in this repo 2026-11-24) is told to do a
thing it does not do. A name inside a code span or block is not counted: it is quoted, not asked for.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAP = 8192
TOOLS = re.compile(r"\b(?:the |your )?(Read|Edit|Write|MultiEdit|Grep|Glob|Bash|Task|Agent|WebFetch|WebSearch|NotebookEdit) tool\b|\b(TodoWrite)\b")


def body_of(text: str) -> str:
    head = re.match(r"﻿?---\r?\n.*?\r?\n---\r?\n", text, re.S)
    return text[head.end():] if head else text


def skills(paths: list) -> list[Path]:
    found = []
    for path in paths:
        path = Path(path)
        if path.is_file():
            found.append(path)
        elif path.is_dir():
            inside = sorted(path.rglob("SKILL.md"))
            found += inside or sorted(p for p in path.glob("*.md") if p.name not in ("VAULT.md", "README.md"))
    return found


def judge(path: Path, cap: int = CAP) -> tuple[int, list[str]]:
    """(the body's size in bytes, the tool wordings found outside code)."""
    body = body_of(path.read_text(encoding="utf-8-sig"))
    prose = re.sub(r"```.*?```|`[^`\n]*`", "", body, flags=re.S)
    return len(body.encode("utf-8")), sorted({hit.group(0) for hit in TOOLS.finditer(prose)})


def main(argv: list) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="a skill's body under a byte cap, and free of one program's tool names")
    ap.add_argument("path", nargs="*", type=Path)
    ap.add_argument("--cap", type=int, default=CAP)
    a = ap.parse_args(argv)
    root = HERE.parents[1] if HERE.parent.name == ".claude" else Path.cwd()
    paths = a.path or [root / ".claude" / "skills"]
    missing = [str(p) for p in paths if not p.exists()]
    if missing and a.path:
        print("REFUSED: not there: " + ", ".join(missing))
        return 2
    over = 0
    found = skills(paths)
    for path in found:
        size, named = judge(path, a.cap)
        name = path.parent.name if path.name == "SKILL.md" else path.stem
        if size > a.cap:
            over += 1
            print(f"{name}: its body is {size:,} bytes, {size - a.cap:,} over the cap of {a.cap:,}: move reference material to a file beside it")
        if named:
            print(f"note: {name}: names a tool of one program: {', '.join(named)}")
    print(f"skill cap: {len(found)} skills read, {over} over {a.cap:,} bytes")
    return 1 if over else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
