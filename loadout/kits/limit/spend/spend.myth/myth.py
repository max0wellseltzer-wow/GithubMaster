"""Bytes and tokens of what loads at start versus on call, so a cost claim comes with a count.

    python .claude/hooks/myth.py <path-or-skill-dir>
    python myth.py --selftest

A skill (a folder with SKILL.md, or that file): the frontmatter's name and description load at start; the body of
SKILL.md and every other file in the folder load on call. Any other file or folder (CLAUDE.md, a rules folder):
all of it loads at start. Tokens are bytes/4, rounded down. No network, no model: an estimate, not a tokenizer
count, so it is not budget.count's number (that one asks the API); it is for the claim before the count is worth it.
Builds the core only. Why: card 123, bred from brain `cost-myth-test` x budget.count: measure before claiming.
Cost: 0 at start; one script run. Measured: not measured. Dies if budget.count already prints the same split.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


def sizes(target: Path) -> tuple[int, int]:
    """(bytes at start, bytes on call)."""
    folder = target if target.is_dir() else target.parent
    skill = folder / "SKILL.md" if (target.is_dir() or target.name == "SKILL.md") else None
    if not skill or not skill.is_file():
        files = [f for f in (target.rglob("*") if target.is_dir() else [target]) if f.is_file()]
        return sum(f.stat().st_size for f in files), 0
    text = skill.read_bytes()
    head = re.match(rb"---\r?\n(.*?)\r?\n---\r?\n?", text, re.S)
    start = _front(head, text)
    rest = sum(f.stat().st_size for f in folder.rglob("*") if f.is_file()) - start
    return start, rest


def _front(head, text: bytes = b"") -> int:
    """Bytes of the name/description lines as the file holds them, each with its own line end (\\n or \\r\\n)."""
    if not head:
        return 0
    block = text[head.start(1):head.end(1)] + re.match(rb"\r?\n", text[head.end(1):]).group()
    return sum(len(line) for line in block.splitlines(keepends=True)
               if re.match(rb"(name|description):", line) or line.startswith((b" ", b"\t")))


def render(target: Path) -> str:
    start, call = sizes(target)
    return (f"at start: {start} bytes, ~{start // 4} tokens\n"
            f"on call:  {call} bytes, ~{call // 4} tokens")


def selftest() -> int:
    import tempfile
    top, bad = Path(tempfile.mkdtemp()), []
    skill = top / "s"
    (skill / "ref").mkdir(parents=True)
    fm = "---\nname: s\ndescription: does a thing\n---\n"
    (skill / "SKILL.md").write_text(fm + "body " * 100, encoding="utf-8")
    (skill / "ref" / "a.md").write_text("r" * 400, encoding="utf-8")
    start, call = sizes(skill)
    raw = (skill / "SKILL.md").read_bytes()  # the bytes as written (\r\n where the platform writes it)
    fmb = raw[:len(raw) - 500]
    want = sum(len(l) for l in fmb.splitlines(keepends=True) if l.startswith((b"name:", b"description:")))
    total = len(fmb) + 500 + 400
    bad += [f"start {start} != {want}"] * (start != want)
    bad += [f"on call {call} != {total - want}"] * (call != total - want)
    bad += ["loaded bytes not conserved"] * (start + call != total)
    (top / "CLAUDE.md").write_text("c" * 800, encoding="utf-8")
    bad += ["a plain file is not all at start"] * (sizes(top / "CLAUDE.md") != (800, 0))
    bad += ["tokens not bytes/4"] * ("~200 tokens" not in render(top / "CLAUDE.md"))
    bad += ["SKILL.md path differs from its folder"] * (sizes(skill / "SKILL.md") != sizes(skill))
    for item in bad:
        print("  " + item)
    print("spend.myth FAILED" if bad else "spend.myth OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2 or not Path(sys.argv[1]).exists():
        sys.exit("usage: myth.py <path-or-skill-dir>")
    print(render(Path(sys.argv[1])))
