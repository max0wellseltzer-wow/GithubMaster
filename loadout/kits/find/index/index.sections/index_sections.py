"""index.sections: Pages the best-matching section of memory into a prompt, from an index of headings built by code.

    UserPromptSubmit hook:  python -S -B .claude/hooks/index_sections.py --hook     one section, or silence
    python index_sections.py --selftest

Why: card 025, bred from child indram (no triggers written by hand): which memory a prompt needs is decided by the
words in it, not by a list somebody keeps. The index is built by code on every prompt from the memory a checkout
carries (CLAUDE.md, MEMORY.md, memory/, .claude/memory/, docs/: at most 80 files of 200 KB): a section is a heading
and what follows it, its id is "<file>#<heading>", its rare words are what recall.pack's ranking weighs. The best
section is added to the prompt as "[sections] <id>" and its text, cut to 1,500 tokens (recall.pack's select). Silent
when the best section shares fewer than two words with the prompt (an off-topic prompt pages nothing), and when the
same section was paged on the previous prompt. State: .git/ghm-sections.json (last id). Card 015 (cache.tail) is the
planned place such text is handed to; until it is built the hook adds it itself. Cost every session: one hook run a
prompt, at most one section, at most 1,500 tokens. Measured: not measured (the floor, the right section for 16 of
20 frozen prompts, is not run). Standard library and recall.pack's pack.py (copied beside it).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)
if LOADOUT:
    sys.path.append(str(LOADOUT))
    import settings_merge
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1] + (
    [str(settings_merge.find_piece("recall.pack"))] if LOADOUT else [])
import hookkit as kit  # noqa: E402
import pack  # noqa: E402

FILES = ["CLAUDE.md", ".claude/CLAUDE.md", "MEMORY.md"]
TREES = ["memory", ".claude/memory", "docs"]
STATE = "ghm-sections.json"


def sources(top: Path) -> list:
    found = [top / f for f in FILES if (top / f).is_file()]
    for tree in TREES:
        found += sorted((top / tree).rglob("*.md"))[:60] if (top / tree).is_dir() else []
    return found[:80]


def sections(top: Path) -> dict:
    """{id: text} for every heading's section in the memory files."""
    out = {}
    for path in sources(top):
        try:
            body = path.read_text(encoding="utf-8", errors="replace")[:200_000]
        except OSError:
            continue
        rel, head, lines = path.relative_to(top).as_posix(), "(top)", []
        for line in body.splitlines() + ["# "]:
            if re.match(r"#{1,4} \S|# $", line):
                if "".join(lines).strip():
                    out[f"{rel}#{head}"] = f"{head}\n" + "\n".join(lines).strip()
                head, lines = line.lstrip("#").strip(), []
            else:
                lines.append(line)
    return out


def reply(ev: dict) -> dict | None:
    want = kit.prompt(ev)
    if ev.get("hook_event_name") != "UserPromptSubmit" or len(want.split()) < 3:
        return None
    top, found = kit.root(ev), None
    index = sections(top)
    texts = list(index.values())
    for text in pack.rank(want, texts)[:1]:
        found = next(k for k, v in index.items() if v == text)
    if not found or len(pack.words(want) & pack.words(index[found])) < 2:
        return None
    if kit.load(top, STATE).get("last") == found:
        return None
    kit.save(top, STATE, {"last": found})
    return kit.context("UserPromptSubmit", f"[sections] {found}\n" + pack.select([index[found]], 1500)[0])


def selftest() -> int:
    top = kit.sandbox()
    (top / "docs").mkdir()
    (top / "CLAUDE.md").write_text("# Rules\nAlways run the linter before committing code.\n\n## Deploys\n"
                                   "Deploys go through the staging cluster, then production, by the release script.\n", encoding="utf-8")
    (top / "docs" / "notes.md").write_text("# Database\nThe database migration tool is alembic; run migrations "
                                           "with alembic upgrade head.\n", encoding="utf-8")
    ev = lambda text, name="UserPromptSubmit": {"hook_event_name": name, "cwd": str(top), "prompt": text}  # noqa: E731
    got = reply(ev("how do I run the database migration with alembic please"))
    said = got["hookSpecificOutput"]["additionalContext"] if got else ""
    bad = ["wrong section paged"] * (not said.startswith("[sections] docs/notes.md#Database"))
    bad += ["paged the same section twice running"] * (reply(ev("how do I run the database migration with alembic please")) is not None)
    bad += ["paged for an off-topic prompt"] * (reply(ev("what is the weather like in Lisbon today")) is not None)
    bad += ["paged for a short prompt"] * (reply(ev("deploys")) is not None)
    deploy = reply(ev("tell me how deploys reach production through staging"))
    bad += ["deploys section not found"] * (not deploy or "#Deploys" not in deploy["hookSpecificOutput"]["additionalContext"])
    bad += ["spoke on another event"] * (reply(ev("how do deploys reach production", "SessionStart")) is not None)
    return kit.report("INDEX SECTIONS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
