"""law.edge: the constitution speaks at the moment a session edits the code that holds it, and only then.

    PostToolUse hook:  python -S -B .claude/hooks/law_edge.py --hook
    python law_edge.py --why <file>...     which articles each file holds, and whether it still holds them
    python law_edge.py --selftest

CONSTITUTION.md names, for every article, the file and the name that hold it (`- checked `<file>` `<name>``). The
checkup reads those after the fact: a renamed holder is a fault at the next doctor run, sessions later. This piece
reads them at the edge, the edit itself:
  - an edit that leaves a holder's name gone sends the session back at once, naming the article it repealed;
  - the first edit of a holder file in a session adds one line: which articles that file holds, so the change is
    made knowing the law it carries;
  - every other edit, and any workspace with no CONSTITUTION.md: nothing at all.
It owns the one reading of the page: workshop/bench/checkupGHM.py loads `articles` and `holds` from here.
Cost every session: 0 bytes at start; one cheap hook run per write; a line only on a holder file, once a session.
Measured: not measured (no bench run bought; the selftest proves the behaviour, not a saving).
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STRENGTHS = ("refused", "built", "checked", "told", "promised")   # strongest first: CONSTITUTION.md
SEEN = "law-edge-seen.json"


def articles(text: str) -> list:
    """CONSTITUTION.md's articles: [(heading, [(strength, file, name)])]; a promise has no file or name."""
    out = []
    for line in text.splitlines():
        if re.match(r"### \d+\. ", line):
            out.append((line[4:], []))
        elif out and (held := re.match(rf"- ({'|'.join(STRENGTHS)})\b(?: `([^`]+)` `([^`]+)`)?", line)):
            out[-1][1].append((held[1], held[2] or "", held[3] or ""))
    return out


def holds(path: Path, name: str) -> bool:
    """A Python file defines the name (a function, class or assignment at any depth); any other file holds the
    words. A Python file that does not parse defines nothing."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix != ".py":
        return name in text
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return False
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == name:
            return True
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return True
    return False


def laws_of(top: Path, rel: str) -> list:
    """[(article heading, strength, name, still held)] for each holder line of top/CONSTITUTION.md naming `rel`."""
    page = top / "CONSTITUTION.md"
    if not page.is_file():
        return []
    path, out = top / rel, []
    for heading, holders in articles(page.read_text(encoding="utf-8", errors="replace")):
        for strength, file, name in holders:
            if file == rel:
                out.append((heading, strength, name, path.is_file() and holds(path, name)))
    return out


def inside(top: Path, raw: str) -> str | None:
    """`raw` as a path relative to the checkout, or None when it lies outside it."""
    path = Path(raw)
    path = path if path.is_absolute() else top / path
    try:
        return path.resolve().relative_to(top.resolve()).as_posix()
    except ValueError:
        return None


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PostToolUse":
        return None
    top = kit.root(ev)
    if not (top / "CONSTITUTION.md").is_file():
        return None
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    seen, sid = kit.load(top, SEEN, {}), str(ev.get("session_id") or "")
    mine = set(seen.get(sid, [])) if isinstance(seen, dict) else set()
    broken, told = [], []
    for raw in kit.writes(str(ev.get("tool_name") or ""), ask):
        rel = inside(top, raw)
        rows = laws_of(top, rel) if rel else []
        broken += [f"{rel} no longer {'defines' if rel.endswith('.py') else 'holds'} `{name}`, which holds article "
                   f"{head!r} ({strength})" for head, strength, name, ok in rows if not ok]
        if rows and rel not in mine:
            mine.add(rel)
            told.append(f"{rel} holds " + "; ".join(f"article {head!r} ({strength} `{name}`)" for head, strength, name, _ in rows))
    if told:
        kit.save(top, SEEN, {sid: sorted(mine)})         # one session's list kept: the file never grows
    if broken:
        return kit.block("law.edge: this edit repealed a law. " + "; ".join(broken) + ". Put the name back, or "
                         "re-hold the article in CONSTITUTION.md (a holder moved is a holder renamed there).")
    if told:
        return kit.context("PostToolUse", "law.edge: " + " | ".join(told) + ". Keep those names, or re-hold the article.")
    return None


def laws_report(top: Path, files: list) -> int:
    """--why: one line per article a file holds; exit 1 when one is no longer held."""
    lost = 0
    for raw in files:
        rel = inside(top, raw) or raw
        rows = laws_of(top, rel)
        if not rows:
            print(f"{rel}: holds no article")
        for head, strength, name, ok in rows:
            lost += not ok
            print(f"{rel}: {'holds' if ok else 'NO LONGER HOLDS'} article {head!r} ({strength} `{name}`)")
    return 1 if lost else 0


def selftest() -> int:
    bad = []
    top = kit.sandbox()
    (top / "CONSTITUTION.md").write_text(
        "### 1. Claim only what you checked.\n\n- checked `g.py` `gate`: it gates.\n- told `R.md` `the words`: it says.\n"
        "### 2. A promise.\n\n- promised: nothing yet.\n", encoding="utf-8")
    (top / "g.py").write_text("def gate():\n    pass\n", encoding="utf-8")
    (top / "R.md").write_text("the words\n", encoding="utf-8")
    (top / "other.py").write_text("x = 1\n", encoding="utf-8")

    def ev(path, sid="s1"):
        return {"hook_event_name": "PostToolUse", "cwd": str(top), "session_id": sid, "tool_name": "Edit",
                "tool_input": {"file_path": str(top / path)}}

    if [h for h, _ in articles((top / "CONSTITUTION.md").read_text())] != ["1. Claim only what you checked.", "2. A promise."]:
        bad.append("the page's two articles were not read")
    first = reply(ev("g.py")) or {}
    if "Claim only" not in str(first.get("hookSpecificOutput", {}).get("additionalContext", "")):
        bad.append(f"the first edit of a holder did not name its article: {first}")
    if reply(ev("g.py")) is not None:
        bad.append("the same holder was told twice in one session")
    if reply(ev("g.py", sid="s2")) is None:
        bad.append("a new session was not told")
    if reply(ev("other.py")) is not None:
        bad.append("a file that holds nothing got a line")
    (top / "g.py").write_text("def gate_renamed():\n    pass\n", encoding="utf-8")
    gone = reply(ev("g.py")) or {}
    if gone.get("decision") != "block" or "Claim only" not in gone.get("reason", ""):
        bad.append(f"a holder whose name went was not sent back: {gone}")
    (top / "g.py").write_text("gate = None\n", encoding="utf-8")
    if (reply(ev("g.py")) or {}).get("decision") == "block":
        bad.append("a holder kept as an assignment was sent back")
    (top / "g.py").write_text("gate_old = None\n", encoding="utf-8")
    if (reply(ev("g.py")) or {}).get("decision") != "block":
        bad.append("a holder whose assignment went to another name was not sent back")
    (top / "g.py").write_text("def gate(:\n", encoding="utf-8")
    if (reply(ev("g.py")) or {}).get("decision") != "block":
        bad.append("a holder left unparseable was not sent back")
    (top / "R.md").write_text("other words\n", encoding="utf-8")
    shell = {"hook_event_name": "PostToolUse", "cwd": str(top), "session_id": "s3", "tool_name": "Bash",
             "tool_input": {"command": "sed -i 's/the/other/' R.md"}}
    if (reply(shell) or {}).get("decision") != "block":
        bad.append("a shell write that took a holder's words out was not sent back")
    (top / "CONSTITUTION.md").unlink()
    if reply(ev("g.py", sid="s4")) is not None:
        bad.append("a workspace with no CONSTITUTION.md got a line")
    return kit.report("LAW.EDGE", bad)


if __name__ == "__main__":
    if "--hook" in sys.argv:
        kit.run(reply)
    elif "--why" in sys.argv:
        sys.exit(laws_report(Path.cwd(), [a for a in sys.argv[1:] if a != "--why"]))
    else:
        sys.exit(selftest())
