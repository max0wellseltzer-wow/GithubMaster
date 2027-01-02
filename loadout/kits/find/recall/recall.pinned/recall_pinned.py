"""PreCompact hook: the pinned note lines go into the compaction summary, so the facts that matter survive it.

    PreCompact hook:  python -S -B .claude/hooks/recall_pinned.py --hook     prints up to 5 pinned lines, else nothing
    python recall_pinned.py --selftest

Card 211 (recall.pinned), bred from memory.tiers (what matters most) x sleep.handoff (what a stop must carry on):
the top notes are named in the summary instruction, so a compaction keeps them. Core only: the top tier is read as
the lines that start with `pin:` in any note; memory.tiers' own tier file is not read. The text is plain stdout,
which is how the card wires the custom summary instruction; that was not checked against a live compaction here.
Cost every session: about 600 bytes at each compaction, nothing else. Measured: not measured.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

TOP, CAP = 5, 600
PIN = re.compile(r"^\s*pin:\s*(.+?)\s*$", re.M)
HEAD = re.compile(r"\A\ufeff?---\r?\n(.*?)\n---\r?\n", re.S)
REPLACES = re.compile(r"^replaces:[ \t]*(\S.*?)[ \t\r]*$", re.M)
SKIP = {".git", ".claude", "node_modules", "archive", ".venv"}


def pinned_text(root: Path) -> str:
    notes = {note.relative_to(root).as_posix(): note.read_text(encoding="utf-8", errors="replace")
             for note in sorted(root.rglob("*.md")) if not SKIP & set(note.relative_to(root).parts) and note.is_file()}     # a link to a note that is gone
    heads = (HEAD.match(text) for text in notes.values())
    gone = {name for head in heads if head for name in REPLACES.findall(head[1])}    # a replaced note's pin is not kept
    lines = [f"{Path(name).name}: {hit.group(1)}" for name, text in notes.items() if name not in gone
             for hit in PIN.finditer(text)]
    if not lines:
        return ""
    text = "Keep these pinned facts in the summary:\n" + "\n".join(lines[:TOP])
    return text.encode("utf-8")[:CAP].decode("utf-8", errors="ignore")


def selftest() -> int:
    top = kit.sandbox()
    (top / "a.md").write_text("pin: the deploy key is in vault A\npin: run tests with -S\nplain line\n", encoding="utf-8")
    (top / "b.md").write_text("pin: budget is 500\npin: sixth fact\npin: seventh fact\n", encoding="utf-8")
    text = pinned_text(top).splitlines()
    bad = ["more than 5 pinned lines were kept"] * (len(text) != TOP + 1)
    bad += ["the first pinned line is missing"] * (not text or "a.md: the deploy key is in vault A" not in text)
    bad += ["a plain line was kept as pinned"] * any("plain line" in line for line in text)
    (top / "c.md").write_text("---\nreplaces: a.md\n---\nplain\n", encoding="utf-8")
    bad += ["a replaced note's pin was kept"] * ("vault A" in pinned_text(top))
    for name in ("a.md", "b.md", "c.md"):
        (top / name).unlink()
    bad += ["a folder with no pins said something"] * bool(pinned_text(top))
    return kit.report("RECALL.PINNED", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        text = pinned_text(kit.root(kit.event()))
        if text:
            sys.stdout.write(text + "\n")
    except Exception as err:
        kit.swallowed({}, err)
    sys.exit(0)
