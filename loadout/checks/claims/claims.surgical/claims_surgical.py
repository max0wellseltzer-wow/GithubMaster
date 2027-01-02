"""Stop hook: lines a session rewrote without changing what they do (quotes, spacing, type hints), unasked, are sent back once.

    Stop, SubagentStop and PreToolUse (SubagentHandback) hook:  python -S -B .claude/hooks/claims_surgical.py
    python claims_surgical.py --selftest

"Every changed line traces to the request": asked to add a log line, the session also turns every '' into "". The files
the session edited since the person last spoke are compared with HEAD (git diff -U0), and a removed line and an added
line that hold the same tokens count as rewritten for nothing:
    quotes         'a' for "a" (Python, JavaScript, TypeScript)
    spacing        a=1 for a = 1, a line broken up or joined, a re-indent where indentation means nothing and the
                   hunk holds no other change
    punctuation    a semicolon ending a line, a comma before ] or }
    type hints     a Python def line that only gained or lost annotations
Only a line the session itself wrote counts, so a change the person already had in the tree is theirs. Two such lines or
more are sent back with their places. Silent when any word of the person's names formatting, style, lint or type hints
(ASKED), for a new or committed file, for other languages (shell, Markdown, YAML: space there can mean something), and
when stop_hook_active. Not caught: a formatter run from the shell on lines no edit wrote, churn already committed,
added docstrings and comments, a blank line alone.

Bred from claims.files (a Stop hook that holds a reply to what the transcript shows) and the "surgical changes" rule of
andrej-karpathy-skills (idea only: it has no licence, nothing is copied).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

LOOSE_QUOTES = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
CODE = LOOSE_QUOTES | {".java", ".c", ".h", ".cpp", ".hpp", ".cs", ".go", ".rs", ".php", ".css", ".scss", ".json"}
TOKEN = re.compile(r"\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|\w+|[^\w\s]")
ASKED = re.compile(r"\b(?:re)?format|\blint|\bstyle|\bquot(?:es?|ing)\b|\bwhite ?space|\bindent|\bspacing\b|\bprettier\b|\bruff\b"
                   r"|\bblack\b|\beslint\b|\bgofmt\b|\brustfmt\b|\btype.?hints?\b|\bannotat|\bclean(?:ing)?.?up\b|\btidy|\bpep ?8\b|\bsemicolons?\b", re.I)
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)")
LEAST, MOST_FILES, MOST_BYTES = 2, 30, 500_000


def unhinted(line: str) -> tuple:
    """(a one-line Python def header without its annotations, {slot: annotation}); any other line as it is, with {}."""
    head = line.strip()
    if not (head.startswith(("def ", "async def ")) and head.endswith(":") and (":" in head[:-1] or "->" in head)):
        return line, {}
    import ast
    try:
        node = ast.parse(head + " pass").body[0]
    except (SyntaxError, ValueError):
        return line, {}
    hints = {}
    for part in ast.walk(node):
        if isinstance(part, ast.arg) and part.annotation:
            hints[part.arg], part.annotation = ast.unparse(part.annotation), None
    if node.returns:
        hints["->"], node.returns = ast.unparse(node.returns), None
    return line[:len(line) - len(line.lstrip())] + ast.unparse(node).rsplit("\n", 1)[0], hints


def tokens(text: str, ext: str) -> list:
    out = TOKEN.findall(text)
    if ext in LOOSE_QUOTES:      # only where both quotes mean the same text: no escape, no quote and no ${ inside
        out = [f'"{t[1:-1]}"' if len(t) > 1 and t[0] == "'" and not re.search(r"[\"\\]|\$\{", t) else t for t in out]
    if out[-1:] == [";"]:
        out.pop()
    return [t for i, t in enumerate(out) if not (t == "," and out[i + 1:i + 2] in (["]"], ["}"]))]


def key(line: str, ext: str) -> tuple:
    """What a line says. Python's indentation is part of it."""
    if ext == ".py":
        return (line[:len(line) - len(line.lstrip())], *tokens(unhinted(line)[0], ext))
    return tuple(tokens(line, ext))


def churn(old: list, new: list, ext: str) -> list:
    """Indexes into `new` of the lines of one hunk that say what a removed line said, written another way."""
    was = [line.rstrip() for line in old if line.strip()]
    now = [(i, line.rstrip()) for i, line in enumerate(new) if line.strip()]
    if not was or not now:
        return []
    lead = lambda line: line[:len(line) - len(line.lstrip())]  # noqa: E731
    if len(was) != len(now) and (ext != ".py" or lead(was[0]) == lead(now[0][1])):
        if tokens("\n".join(was), ext) == tokens("\n".join(line for _, line in now), ext):
            return [i for i, _ in now]      # the same words, broken into lines another way
    free: dict = {}
    for line in was:
        free.setdefault(key(line, ext), []).append(line)
    found, shifted, real = [], [], False
    for i, line in now:
        same = free.get(key(line, ext))
        if same and ext == ".py":      # a hint added or dropped is drift; a hint changed for another is a change
            mine = unhinted(line)[1]
            fits = [b for b in same if all(mine.get(k, v) == v for k, v in unhinted(b)[1].items())]
        else:
            fits = same
        if not fits:
            real = True
            continue
        before = line if line in fits else fits[0]
        same.remove(before)
        if before != line:
            (shifted if before.strip() == line.strip() else found).append(i)
    real = real or any(free.values())
    return sorted(found + ([] if real else shifted))      # a re-indent beside a real change is most often its block


def hunks(diff: str):
    """(first new line number, removed lines, added lines) of each hunk of a -U0 diff."""
    at, old, new = 0, [], []
    for line in diff.split("\n") + ["@@ -0 +0 @@"]:
        head = HUNK.match(line)
        if head:
            if at:
                yield at, old, new
            at, old, new = int(head.group(1)), [], []
        elif at and line[:1] == "-":
            old.append(line[1:])
        elif at and line[:1] == "+":
            new.append(line[1:])


def written(rows: list, here: Path) -> dict:
    """{file: every text the edit tools put in it} for the calls since the person last spoke."""
    last = max((n for n, row in enumerate(rows) if kit.person_row(row)), default=-1)
    out: dict = {}
    for _, tool, given in kit.tool_uses(rows[last + 1:]):
        name = str(given.get("file_path") or "")
        if tool not in kit.EDIT_TOOLS or not name:
            continue
        several = given.get("edits") if tool == "MultiEdit" else [given]
        texts = [str(e.get("new_string") or e.get("content") or "") for e in several or [] if isinstance(e, dict)]
        out.setdefault(here / name, []).extend(texts)
    return out


def drift(files: dict, here: Path) -> list:
    """["path:line", ...] of the rewritten lines the session wrote."""
    out = []
    for path, texts in list(files.items())[:MOST_FILES]:
        ext = path.suffix.lower()
        try:
            if ext not in CODE or path.stat().st_size > MOST_BYTES:
                continue
        except OSError:
            continue
        diff = kit.git(path.parent, "diff", "--no-color", "--no-ext-diff", "--no-textconv", "-U0", "HEAD", "--", path.name)
        mine = {line.strip() for text in texts for line in text.splitlines()}
        name = str(path.relative_to(here)) if path.is_relative_to(here) else str(path)
        for at, old, new in hunks(diff):
            out += [f"{name.replace(chr(92), '/')}:{at + i}" for i in churn(old, new, ext) if new[i].strip() in mine]
    return out


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    try:
        lines = kit.stopping(ev)
    except OSError:
        return None
    rows = []
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        rows += [row] if isinstance(row, dict) else []
    here = Path(str(ev.get("cwd") or ".")).resolve()
    files = written(rows, here)
    if not files:
        return None
    # every word of a user row that is no tool result: a helper's brief is a side-chain row, no "person" one
    said = [body for row in rows if row.get("type") == "user" or (row.get("message") or {}).get("role") == "user"
            for body in [(row.get("message") or {}).get("content")] if isinstance(body, str)]
    if ASKED.search(kit.said_by_person(rows) + "\n".join(said if ev.get("agent_id") else [])):
        return None
    found = drift(files, here)
    if len(found) < LEAST:
        return None
    return kit.send_back(ev, "claims.surgical", f"{len(found)} lines were rewritten without changing what they do (quotes, spacing, "
                         f"type hints), and nobody asked for that: {', '.join(found[:6])}{', ...' if len(found) > 6 else ''}. "
                         "Put them back as they were, or say why they had to change.", lines)


def selftest() -> int:
    bad = []
    # (what, extension, removed, added, how many added lines are rewrites)
    table = (("quotes", ".py", ["a = 'x'", "b = 'y'"], ['a = "x"', 'b = "y"'], 2),
             ("spacing", ".js", ["let a=1;", "f( a,b )"], ["let a = 1", "f(a, b)"], 2),
             ("hints and a return type", ".py", ["def f(a, b=1):"], ["def f(a: str, b: int = 1) -> None:"], 1),
             ("a re-indent alone", ".js", ["    a()", "    b()"], ["  a()", "  b()"], 2),
             ("a block wrapped in an if", ".js", ["a()", "b()"], ["if (x) {", "  a()", "  b()", "}"], 0),
             ("one line broken into three", ".js", ["f(aaaa, bbbb)"], ["f(aaaa,", "  bbbb", ")"], 3),
             ("a trailing comma", ".py", ["x = [1, 2]"], ["x = [1, 2,]"], 1),
             ("one hint changed for another", ".py", ["def f(a) -> list:"], ["def f(a) -> tuple:"], 0),
             ("another value", ".py", ["a = 'x'"], ["a = 'z'"], 0),
             ("another default", ".py", ["def f(a=1):"], ["def f(a: int = 2):"], 0),
             ("python indentation means something", ".py", ["    go()"], ["go()"], 0),
             ("a quote inside the text", ".py", ["a = 'say \"x\"'"], ['a = "say \'x\'"'], 0),
             ("a template string", ".js", ["a = '${x}'"], ['a = "${x}"'], 0),
             ("a Go rune is no string", ".go", ["a := 'x'"], ['a := "x"'], 0),
             ("python lines joined at another depth", ".py", ["a(1,", "  2)"], ["    a(1, 2)"], 0),
             ("a tuple's comma", ".py", ["x = (1,)"], ["x = (1)"], 0),
             ("a moved line", ".py", ["a()"], ["a()"], 0),
             ("only added", ".py", [], ["a = 1"], 0))
    for what, ext, old, new, want in table:
        got = len(churn(old, new, ext))
        bad += [f"{what}: {got} rewritten, want {want}"] * (got != want)

    top = kit.sandbox()
    first = "import os\n\n\ndef load(path):\n    name = 'a'\n    mode = 'r'\n    return name, mode\n"
    # the asked change (a print) with the drift of the repo's own example: quotes and a hint
    after = first.replace("def load(path):", "def load(path: str):\n    print(path)").replace("'a'", '"a"').replace("'r'", '"r"')
    (top / "a.py").write_text(first, encoding="utf-8")
    (top / "n.sh").write_text("a='1'\nb='2'\n", encoding="utf-8")
    kit.git(top, "add", "a.py", "n.sh")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "a")
    (top / "a.py").write_text(after, encoding="utf-8")
    (top / "n.sh").write_text('a="1"\nb="2"\n', encoding="utf-8")
    (top / "new.py").write_text("a = 1\nb = 2\n", encoding="utf-8")
    ask = lambda t: json.dumps({"type": "user", "message": {"role": "user", "content": t}})  # noqa: E731
    did = lambda tool, **i: json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "name": tool, "input": i}]}})  # noqa: E731
    whole = did("Write", file_path=str(top / "a.py"), content=after)
    log = did("Edit", file_path="a.py", old_string="x", new_string="    print(path)")
    path = top / "t.jsonl"

    def said(*rows, **more) -> str:
        path.write_text("\n".join(rows), encoding="utf-8")
        return str((reply({"transcript_path": str(path), "cwd": str(top), **more}) or {}).get("reason", ""))

    got = said(ask("log the path in load"), whole)
    bad += [f"drift not sent back with its places: {got!r}"] * ("3 lines" not in got or "a.py:4" not in got)
    bad += ["blocked twice"] * bool(said(ask("log the path"), whole, stop_hook_active=True))
    bad += ["asked for the quotes, still sent back"] * bool(said(ask("log the path, and use double quotes"), whole))
    bad += ["asked earlier for a format pass, still sent back"] * bool(said(ask("run the formatter"), ask("go on"), whole))
    bad += ["lines the session never wrote were blamed on it"] * bool(said(ask("log the path"), log))
    bad += ["an edit before the person's last words counted"] * bool(said(ask("one"), whole, ask("thanks")))
    bad += ["a shell file was judged"] * bool(said(ask("go"), did("Write", file_path="n.sh", content='a="1"\nb="2"\n')))
    bad += ["a new file was judged"] * bool(said(ask("go"), did("Write", file_path="new.py", content="a = 1\nb = 2\n")))
    bad += ["a reply with no edit was judged"] * bool(said(ask("what is this?")))
    (top / "main.jsonl").write_text(ask("hello"), encoding="utf-8")
    path.write_text(whole, encoding="utf-8")
    at = {"hook_event_name": "SubagentStop", "transcript_path": str(top / "main.jsonl"), "agent_transcript_path": str(path), "cwd": str(top)}
    bad += ["a helper's drift passed"] * (reply(at) is None)
    bad += ["no transcript spoke"] * (reply({}) is not None)
    return kit.report("CLAIMS.SURGICAL", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
