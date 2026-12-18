"""index.finder: One finder over tools, skills, pieces and memory sections, one ranking, with one line at start.

    SessionStart hook (startup, clear):  python -S -B .claude/hooks/index_finder.py --hook     one line saying the finder exists
    python .claude/hooks/index_finder.py <words>                                                the best 5 matches, one line each
    python .claude/hooks/index_finder.py -n <N> <words>                                         the best N matches (default 5), one line each
    python index_finder.py --selftest

Why: card 030, rests on S9 (150,000 tokens of tool and skill lists at start down to 2,000, the source's own number)
and system 9: a preset built on this lists the finder and almost nothing else, and a session asks for the one tool,
skill, piece or memory section it needs. Four sources, one ranking (recall.pack's idf-weighted shared words):
tools (Claude Code's built-in names, listed below), skills (.claude/skills/*/SKILL.md: name and description), pieces
(loadout/kits/*/*/<piece>/install.py: its name and first docstring line; where the checkout has no loadout/, the
scripts in .claude/hooks/ by their first docstring line) and memory sections (index.sections' index of headings).
Prints "<kind> <name> - <what>" lines, nothing when no word matches. Cost every session: one line at start, one
process a lookup. Measured: not measured (the floor, the right one found for 18 of 20 tasks, is not run; it dies
too if sessions stop looking and guess). Standard library; index.sections' index_sections.py, recall.pack's pack.py
and hookkit.py sit beside it.
Carries the "best N names for these words, one line each, nothing for blank words" front end from index.alias
(folded 2026-12-18) as -n. Cost the same.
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
    [str(settings_merge.find_piece(n)) for n in ("index.sections", "recall.pack")] if LOADOUT else [])
import hookkit as kit  # noqa: E402
import index_sections  # noqa: E402
import pack  # noqa: E402

TOOLS = {"Read": "read a file, with offset and limit", "Edit": "replace an exact string in a file",
         "Write": "create or overwrite a file", "Bash": "run a shell command", "Grep": "search file contents by regex",
         "Glob": "find files by name pattern", "WebFetch": "fetch a web page", "WebSearch": "search the web",
         "Task": "start a subagent for a side task", "TodoWrite": "keep a task list", "NotebookEdit": "edit a notebook cell"}


def first_doc_line(path: Path) -> str:
    try:
        head = path.read_text(encoding="utf-8", errors="replace")[:600]
    except OSError:
        return ""
    got = re.search(r'"""(.+)', head)
    return got.group(1).strip().rstrip('"') if got else ""


def entries(top: Path) -> list:
    """[(kind, name, what)] from the four sources."""
    out = [("tool", n, d) for n, d in TOOLS.items()]
    for md in sorted((top / ".claude" / "skills").glob("*/SKILL.md"))[:300]:
        text = md.read_text(encoding="utf-8", errors="replace")[:2000]
        name = re.search(r"^name:\s*(.+)$", text, re.M)
        what = re.search(r"^description:\s*(.+)$", text, re.M)
        out.append(("skill", name.group(1).strip() if name else md.parent.name, what.group(1).strip() if what else ""))
    if (top / "loadout" / "kits").is_dir():
        out += [("piece", p.parent.name, first_doc_line(p)) for p in sorted((top / "loadout" / "kits").glob("*/*/*/install.py"))[:400]]
    else:
        out += [("piece", p.stem, first_doc_line(p)) for p in sorted((top / ".claude" / "hooks").glob("*.py"))[:100]]
    for ident, text in index_sections.sections(top).items():
        out.append(("memory", ident, text.splitlines()[0]))
    return out


def find(top: Path, words: str, limit: int = 5) -> list:
    rows = entries(top)
    texts = [f"{k} {n} {w}".replace("-", " ").replace(".", " ") for k, n, w in rows]
    return [f"{rows[texts.index(t)][0]} {rows[texts.index(t)][1]} - {rows[texts.index(t)][2][:110]}" for t in pack.rank(words, texts)[:limit]]


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SessionStart" or ev.get("source") not in (None, "startup", "clear"):
        return None
    return kit.context("SessionStart", "[finder] to find a tool, skill, piece or memory section: python -S -B .claude/hooks/index_finder.py <words>")


def lines_for(top: Path, arg: list) -> list:
    """The CLI answer: optional -n N, then the words; blank words give nothing."""
    limit = 5
    if arg[:1] == ["-n"] and len(arg) > 1 and arg[1].isdigit():
        limit, arg = int(arg[1]), arg[2:]
    words = " ".join(arg)
    return find(top, words, limit) if words.strip() else []


def selftest() -> int:
    top = kit.sandbox()
    skill = top / ".claude" / "skills" / "pdf-maker"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\nname: pdf-maker\ndescription: Make a PDF report from markdown notes\n---\nbody\n", encoding="utf-8")
    (top / "CLAUDE.md").write_text("# Deploys\nDeploys go to staging first, then production.\n", encoding="utf-8")
    hooks = top / ".claude" / "hooks"
    hooks.mkdir()
    (hooks / "guard_push.py").write_text('"""Refuses a force push to main."""\n', encoding="utf-8")
    bad = []
    for words, want in (("make a pdf report", "skill pdf-maker"), ("search file contents regex", "tool Grep"),
                        ("force push main refuse", "piece guard_push"), ("deploys staging production", "memory CLAUDE.md#Deploys")):
        got = find(top, words)
        bad += [f"'{words}' did not find {want}: {got[:1]}"] * (not got or not got[0].startswith(want))
    bad += ["-n 1 did not give one line"] * (len(lines_for(top, ["-n", "1", "a", "file"])) != 1)
    bad += ["blank words gave lines"] * bool(lines_for(top, ["-n", "3", " "]))
    bad += ["found something for nonsense"] * (find(top, "zebra xylophone") != [])
    ev = {"hook_event_name": "SessionStart", "source": "startup", "cwd": str(top)}
    bad += ["no line at start"] * (reply(ev) is None)
    bad += ["spoke on compact"] * (reply({**ev, "source": "compact"}) is not None)
    return kit.report("INDEX FINDER", bad)


if __name__ == "__main__":
    arg = sys.argv[1:]
    if arg[:1] == ["--selftest"]:
        sys.exit(selftest())
    if arg[:1] == ["--hook"] or not arg:
        kit.run(reply)
    print("\n".join(lines_for(kit.root({}), arg)))
