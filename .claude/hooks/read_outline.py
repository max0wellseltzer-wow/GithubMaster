"""A whole read of a big file is answered with its outline: every class, function and heading with its line range.

    PreToolUse hook for Read:  python -S -B .claude/hooks/read_outline.py
    python read_outline.py --selftest
    python read_outline.py <file>          print the outline the session would be given

Reads are most of an agent's tokens (arXiv 2601.16746: 76.1%), and a whole file read stays in the context and is
read back from the cache on every later turn. When a session asks for a whole file (no offset, no limit) of more than
BIG lines, this hook refuses that one call and hands back the outline instead, so the next call reads only the lines
it needs. A read with an offset or a limit always passes, so the bytes are one call away and nothing is hidden; the
refusal says so. Python is outlined from its syntax tree (exact ranges); Markdown by its headings; other code by
lines that start a function, class or type. A file with no outline, a binary file, an image, a notebook or a PDF
passes untouched. Standard library only. GHM_OUTLINE_LINES sets BIG (default 400).

FAT files (22-mine.md, from Max's skills forward-line-length-first and decision-line-weight-report): a file under
BIG lines can still be heavy when its lines are long (a JSONL log, a TSV, a table-row Markdown file: 23 lines in
14 KB). Over FAT bytes (GHM_OUTLINE_BYTES, default 16000) such a file is answered with its byte map instead: the
lines cut into blocks of about BLOCK bytes, each with its line range, its bytes and how it starts. The outline by
headings is used when it has 3 marks or more. A file over BIG lines with no outline passes, unless it is HUGE.

HUGE files (merged from Forge's bigread, 2026-12-10): a text file over HUGE bytes (GHM_OUTLINE_HUGE_KB, default 200)
that has no outline and no byte map (one minified line, a JSON blob, a .log, any type, even over 20 MB) is refused
with no map: read a part with offset and limit, or Grep it. A binary file (a NUL in its first 4 KB) passes.
A relative file_path is read from the event's cwd.
"""
from __future__ import annotations

import ast
import json
import os
import re
import sys
from pathlib import Path

BIG = int(os.environ.get("GHM_OUTLINE_LINES") or 400)
CAP = 120                                                    # outline lines at most
FAT = int(os.environ.get("GHM_OUTLINE_BYTES") or 16000)
HUGE = int(os.environ.get("GHM_OUTLINE_HUGE_KB") or 200) * 1024   # past this, a whole read is refused even with no outline
BLOCK = 2000                                                 # bytes per block of a byte map, at least
TEXT = {".json", ".jsonl", ".tsv", ".csv", ".py", ".md", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".kt", ".cs", ".rb", ".php", ".c", ".h",
        ".cpp", ".hpp", ".swift", ".scala", ".sh", ".ps1", ".toml", ".yaml", ".yml", ".txt", ".rst"}
STARTS = re.compile(r"^\s*(export\s+)?(async\s+)?(def|class|function|func|fn|type|interface|struct|enum|impl|trait|"
                    r"public|private|protected|internal|static|module|const\s+\w+\s*=\s*(async\s*)?\()\b")


def python_outline(text: str) -> list[str]:
    out = []
    def walk(nodes, depth):
        for node in nodes:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                doc = (ast.get_docstring(node) or "").strip().splitlines()
                out.append(f"{'  ' * depth}{node.lineno}-{node.end_lineno}  {'class' if isinstance(node, ast.ClassDef) else 'def'} "
                           f"{node.name}{'  - ' + doc[0][:80] if doc else ''}")
                if isinstance(node, ast.ClassDef):
                    walk(node.body, depth + 1)
    walk(ast.parse(text).body, 0)
    return out


def outline(path: Path, text: str) -> list[str]:
    lines = text.splitlines()
    if path.suffix == ".py":
        try:
            return python_outline(text)
        except (SyntaxError, ValueError):
            pass
    marks = [(i, line) for i, line in enumerate(lines, 1)
             if (path.suffix in (".md", ".rst") and re.match(r"^#{1,4} ", line)) or (path.suffix not in (".md", ".rst") and STARTS.match(line))]
    ends = [i - 1 for i, _ in marks[1:]] + [len(lines)]
    return [f"{i}-{end}  {line.strip()[:100]}" for (i, line), end in zip(marks, ends)]


def byte_map(text: str) -> list[str]:
    """The lines in blocks of about BLOCK bytes (more when needed to stay under CAP): range, bytes, how it starts."""
    lines = text.splitlines()
    size = max(BLOCK, len(text.encode()) // CAP + 1)
    out, start, got = [], 1, 0
    for i, line in enumerate(lines, 1):
        got += len(line.encode()) + 1
        if got >= size or i == len(lines):
            out.append(f"{start}-{i}  {got} bytes  {lines[start - 1].strip()[:60]}")
            start, got = i + 1, 0
    return out


def texty(path: Path) -> bool:
    """A file that reads as text: no NUL byte in its first 4 KB (an image or archive the Read tool shows its own way)."""
    try:
        with open(path, "rb") as f:
            head = f.read(4096)
        return head[:2] in (b"\xff\xfe", b"\xfe\xff") or b"\0" not in head   # UTF-16 text holds NULs
    except OSError:
        return False


def whole(path: Path, size: int, lines: int = 0) -> dict:
    how = ("search it with Grep, or take a slice in the shell (head -c 4000)" if lines == 1
           else "read a part with offset and limit, or search it with Grep")
    why = (f"[read.outline: {path.name} is {size // 1024} KB with no outline to read it by; a whole read stays in the context "
           f"for every later turn. Instead, {how}.]")
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": why}}


def reply(told: dict) -> dict | None:
    ask = told.get("tool_input") or {}
    if told.get("tool_name") != "Read" or ask.get("offset") or ask.get("limit") or ask.get("pages"):
        return None
    path = Path(str(ask.get("file_path") or ""))
    path = path if path.is_absolute() else Path(str(told.get("cwd") or ".")) / path
    if not path.is_file():
        return None
    size = path.stat().st_size
    if path.suffix.lower() not in TEXT or size > 20_000_000:
        return whole(path, size) if size > HUGE and texty(path) else None
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    except UnicodeDecodeError:                           # latin-1 or UTF-16 text: no outline, but HUGE still holds
        return whole(path, size) if size > HUGE and texty(path) else None
    count, size = text.count("\n") + 1, len(text.encode())
    if count <= BIG and size <= FAT:
        return None
    marks = outline(path, text) if path.suffix not in (".json", ".jsonl", ".tsv", ".csv") else []
    if len(marks) < 3 and count <= BIG and count > 1:
        marks = byte_map(text)                               # few lines, many bytes: map the bytes
    if len(marks) < 3:
        return whole(path, size, count) if size > HUGE else None    # one huge line (minified, a JSON blob): nothing to map
    shown = marks[:CAP] + ([f"... {len(marks) - CAP} more"] if len(marks) > CAP else [])
    why = (f"[read.outline: {path.name} has {count} lines, {size} bytes; a whole read stays in the context for every later turn. "
           f"Its outline is below: Read again with offset and limit for the lines you need (offset 1, limit {count} "
           f"reads it all).]\n" + "\n".join(shown))
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": why}}


def selftest() -> int:
    import tempfile
    bad, tmp = [], Path(tempfile.mkdtemp())
    big = tmp / "big.py"
    big.write_text("".join(f"def f{i}():\n    '''Does {i}.'''\n    return {i}\n\n" for i in range(110)) +
                   "class K:\n    def m(self):\n        return 1\n", encoding="utf-8")
    ask = lambda **i: reply({"tool_name": "Read", "tool_input": {"file_path": str(big), **i}})  # noqa: E731
    got = ask()
    why = (got or {}).get("hookSpecificOutput", {}).get("permissionDecisionReason", "")
    bad += ["a whole read of a big file passed"] * (got is None)
    bad += ["the outline lacks a function's range"] * ("1-3  def f0  - Does 0." not in why)
    bad += ["the outline lacks a method inside a class"] * ("  def m" not in why)
    bad += ["the way to read it anyway is not named"] * ("offset 1" not in why)
    bad += ["the outline is not capped"] * (why.count("\n") > CAP + 3)
    bad += ["a read with an offset was refused"] * (ask(offset=10, limit=20) is not None)
    small = tmp / "small.py"
    small.write_text("def a():\n    pass\n", encoding="utf-8")
    bad += ["a small file was refused"] * (reply({"tool_name": "Read", "tool_input": {"file_path": str(small)}}) is not None)
    md = tmp / "notes.md"
    md.write_text("".join(f"## Part {i}\n" + "text\n" * 20 for i in range(30)), encoding="utf-8")
    md_why = (reply({"tool_name": "Read", "tool_input": {"file_path": str(md)}}) or {}).get("hookSpecificOutput", {}).get("permissionDecisionReason", "")
    bad += ["a big Markdown file was not outlined by its headings"] * ("1-21  ## Part 0" not in md_why)
    flat = tmp / "data.txt"
    flat.write_text("row\n" * 1000, encoding="utf-8")
    bad += ["a file with no outline was refused"] * (reply({"tool_name": "Read", "tool_input": {"file_path": str(flat)}}) is not None)
    bad += ["another tool was touched"] * (reply({"tool_name": "Grep", "tool_input": {"file_path": str(big)}}) is not None)
    bad += ["a missing file was refused"] * (reply({"tool_name": "Read", "tool_input": {"file_path": str(tmp / "no.py")}}) is not None)
    fat = tmp / "log.jsonl"
    fat.write_text("".join('{"row": %d, "text": "%s"}\n' % (i, "x" * 900) for i in range(30)), encoding="utf-8")
    fat_why = (reply({"tool_name": "Read", "tool_input": {"file_path": str(fat)}}) or {}).get("hookSpecificOutput", {}).get("permissionDecisionReason", "")
    bad += ["a fat file under BIG lines passed whole"] * (not fat_why)
    bad += ["the byte map lacks its first block"] * ("1-3  " not in fat_why)
    bad += ["the byte map is not smaller than the file"] * (len(fat_why.encode()) * 4 > len(fat.read_text().encode()))
    bad += ["a fat read with a limit was refused"] * (reply({"tool_name": "Read", "tool_input": {"file_path": str(fat), "limit": 3}}) is not None)
    one = tmp / "one.json"
    one.write_text('{"k": "' + "y" * 30000 + '"}', encoding="utf-8")
    bad += ["a one-line file was refused (it cannot be read by range)"] * (reply({"tool_name": "Read", "tool_input": {"file_path": str(one)}}) is not None)
    huge = tmp / "huge.json"
    huge.write_text('{"k": "' + "y" * 300_000 + '"}', encoding="utf-8")
    said = (reply({"tool_name": "Read", "tool_input": {"file_path": str(huge)}}) or {}).get("hookSpecificOutput", {})
    bad += ["a 300 KB one-line file passed whole, or was told to use offset"] * (
        said.get("permissionDecision") != "deny" or "head -c" not in said.get("permissionDecisionReason", ""))
    log = tmp / "app.log"
    log.write_text("same line\n" * 40_000, encoding="utf-8")
    bad += ["a 400 KB .log of no outline passed whole"] * (reply({"tool_name": "Read", "tool_input": {"file_path": "app.log"},
                                                                  "cwd": str(tmp)}) is None)
    blob = tmp / "pic.bin"
    blob.write_bytes(b"\0" * 300_000)
    bad += ["a binary file was refused"] * (reply({"tool_name": "Read", "tool_input": {"file_path": str(blob)}}) is not None)
    bad += ["a huge read with a limit was refused"] * (reply({"tool_name": "Read", "tool_input": {"file_path": str(log), "limit": 5}}) is not None)
    for item in bad:
        print("  " + item)
    print("READ OUTLINE FAILED" if bad else f"READ OUTLINE OK ({len(big.read_text().encode())} bytes -> {len(why.encode())})")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:] and Path(sys.argv[1]).is_file():
        target = Path(sys.argv[1])
        print("\n".join(outline(target, target.read_text(encoding="utf-8", errors="replace"))))
        sys.exit(0)
    try:
        event = json.loads(sys.stdin.read() or "{}")
        answer = reply(event if isinstance(event, dict) else {})
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the read goes ahead
        pass
    sys.exit(0)
