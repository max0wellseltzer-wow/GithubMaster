"""A whole read of a big file is answered with its outline: every class, function and heading with its line range.

    PreToolUse hook for Read:  python -S -B .claude/hooks/read_outline.py [--mode deny|page|reader]
    python read_outline.py --selftest
    python read_outline.py <file>          print the outline the session would be given

Reads are most of an agent's tokens (arXiv 2601.16746: 76.1%), and a whole file read stays in the context and is
read back from the cache on every later turn. A file is big when it has more than BIG lines or more than FAT bytes.
A whole read (no offset, no limit) of a big file is met in one of three modes:
  deny    (the default) the call is refused and the outline is the refusal, so the next call reads only the lines
          it needs. Costs one turn when it acts.
  page    the call goes ahead cut to its first PAGE lines (updatedInput), and the outline rides along as
          additionalContext: no extra turn.
  reader  a whole read by the main session (its hook input has no agent_id) is refused and names the reader agent
          (subagents.lean's lean-reader, or a `.claude/agents/reader.md`, when installed, else Explore) for wide reading; a subagent's read passes.
A read with an offset or a limit always passes, so the bytes are one call away and nothing is hidden; the answer says
so. The second identical whole read of a file in a session (same path, size and time) passes: a per-session ledger
under the temp folder remembers the first. To edit a file, read the lines you change (Edit works after a ranged read)
or repeat the whole read. When fractal.py is installed in the workspace, the first answer line names its card
command. Python is outlined from its syntax tree (exact ranges); Markdown by its headings; other code by lines that
start a function, class or type. A file with no outline, a binary file, an image, a notebook or a PDF passes
untouched. Standard library only. Env: GHM_OUTLINE_MODE (beats --mode), GHM_OUTLINE_LINES (BIG, default 400),
GHM_OUTLINE_BYTES (FAT, default 16000), GHM_OUTLINE_PAGE (PAGE, default 30).

FAT files (22-mine.md, from Max's skills forward-line-length-first and decision-line-weight-report): a file under
BIG lines can still be heavy when its lines are long (a JSONL log, a TSV, a table-row Markdown file: 23 lines in
14 KB). Over FAT bytes such a file is answered with its byte map instead: the lines cut into blocks of about BLOCK
bytes, each with its line range, its bytes and how it starts. The outline by headings is used when it has 3 marks or
more. A file over BIG lines with no outline still passes, as does a one-line file (it cannot be read by range).
"""

import ast
import json
import os
import re
import sys
import tempfile
from pathlib import Path

BIG = int(os.environ.get("GHM_OUTLINE_LINES") or 400)
FAT = int(os.environ.get("GHM_OUTLINE_BYTES") or 16000)
BLOCK = 2000                                                 # bytes per block of a byte map, at least
PAGE = int(os.environ.get("GHM_OUTLINE_PAGE") or 30)
MODES = ("deny", "page", "reader")
CAP = 120                                                    # outline lines at most
LEDGER = Path(tempfile.gettempdir()) / "ghm-read-outline"     # one file per session: the whole reads answered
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


def chosen_mode(argv: list) -> str:
    """The mode in force: GHM_OUTLINE_MODE, else `--mode X` on the hook command, else deny."""
    named = os.environ.get("GHM_OUTLINE_MODE") or (argv[argv.index("--mode") + 1] if "--mode" in argv[:-1] else "")
    return named if named in MODES else "deny"


def answered_before(told: dict, path: Path) -> bool:
    """Record this whole read in the session's ledger; True when the same read (path, size, time) was answered
    already, so the second one goes through. No session id, no ledger."""
    session = re.sub(r"[^\w-]", "_", str(told.get("session_id") or ""))[:80]
    if not session:
        return False
    stat = path.stat()
    key = f"{path.resolve()}\t{stat.st_size}\t{stat.st_mtime_ns}"
    book = LEDGER / f"{session}.txt"
    try:
        if key in book.read_text(encoding="utf-8").splitlines():
            return True
    except OSError:
        pass
    try:
        LEDGER.mkdir(parents=True, exist_ok=True)
        with book.open("a", encoding="utf-8") as out:
            out.write(key + "\n")
    except OSError:
        pass
    return False


def workspace(told: dict) -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or told.get("cwd") or ".")


def card_hint(told: dict, path: Path) -> str:
    """' Its card: python .claude/hooks/fractal.py open "<file>"' when fractal.py is installed, else ''."""
    home = workspace(told)
    if not (home / ".claude" / "hooks" / "fractal.py").is_file():
        return ""
    try:
        rel = path.resolve().relative_to(home.resolve()).as_posix()
    except ValueError:
        return ""
    return f' Its card: python .claude/hooks/fractal.py open "{rel}".'


def reader_agent(told: dict) -> str:
    """The agent a whole read is sent to: subagents.lean's lean-reader (seen live 2026-11-28: it installs lean-reader.md,
    and a check for reader.md alone named Explore beside it), else a reader.md of the workspace's own, else Explore."""
    agents = workspace(told) / ".claude" / "agents"
    return next((name for name in ("lean-reader", "reader") if (agents / (name + ".md")).is_file()), "Explore")


def reply(told: dict, mode: str = "deny") -> dict | None:
    ask = told.get("tool_input") or {}
    if told.get("tool_name") != "Read" or ask.get("offset") or ask.get("limit") or ask.get("pages"):
        return None
    if mode == "reader" and told.get("agent_id"):
        return None                                          # a subagent is the reader: it reads whole
    path = Path(str(ask.get("file_path") or ""))
    if path.suffix.lower() not in TEXT or not path.is_file() or path.stat().st_size > 20_000_000:
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    count, size = text.count("\n") + 1, len(text.encode("utf-8"))
    if count <= BIG and size <= FAT:
        return None
    marks = outline(path, text) if path.suffix not in (".json", ".jsonl", ".tsv", ".csv") else []
    if len(marks) < 3 and count <= BIG and count > 1:
        marks = byte_map(text)                               # few lines, many bytes: map the bytes
    if len(marks) < 3 or answered_before(told, path):
        return None
    shown = marks[:CAP] + ([f"... {len(marks) - CAP} more"] if len(marks) > CAP else [])
    head = f"[read.outline: {path.name} has {count} lines, {size:,} bytes.{card_hint(told, path)}"
    rest = (f" Read again with offset and limit for the lines you need (offset 1, limit {count} reads it all; "
            f"the same whole read again also passes).]\n" + "\n".join(shown))
    if mode == "page":
        why = f"{head} Only lines 1-{PAGE} were read; its outline is below.{rest}"
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": {**ask, "limit": PAGE},
                                       "additionalContext": why}}
    if mode == "reader":
        why = (f"{head} A whole read of a big file in the main session stays in the context for every later turn: "
               f'ask the {reader_agent(told)} agent (Agent tool, subagent_type "{reader_agent(told)}") for what you '
               f"need from it. To edit it, read the lines you change.{rest}")
    else:
        why = f"{head} A whole read stays in the context for every later turn. Its outline is below.{rest}"
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": why}}


def selftest() -> int:
    global LEDGER, FAT
    bad, tmp = [], Path(tempfile.mkdtemp())
    LEDGER = tmp / "ledger"
    for name in ("CLAUDE_PROJECT_DIR", "GHM_OUTLINE_MODE"):       # the test's workspace is its temp folder
        os.environ.pop(name, None)
    os.chdir(tmp)                     # with no cwd in the input the workspace is '.': not the caller's, which may have reader.md
    big = tmp / "big.py"
    big.write_text("".join(f"def f{i}():\n    '''Does {i}.'''\n    return {i}\n\n" for i in range(110)) +
                   "class K:\n    def m(self):\n        return 1\n", encoding="utf-8")
    ask = lambda mode="deny", told=None, **i: reply({"tool_name": "Read", "tool_input": {"file_path": str(big), **i}, **(told or {})}, mode)  # noqa: E731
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
    # threshold: a short file of long lines is big by its bytes
    wide = tmp / "wide.py"
    wide.write_text("".join(f"def g{i}():\n    return '{'x' * 400}'\n\n" for i in range(60)), encoding="utf-8")
    bad += ["a 180-line file over FAT passed"] * (reply({"tool_name": "Read", "tool_input": {"file_path": str(wide)}}) is None)
    FAT, keep = 10_000_000, FAT
    bad += ["a raised byte threshold still refused"] * (reply({"tool_name": "Read", "tool_input": {"file_path": str(wide)}}) is not None)
    FAT = keep
    # fat: a short file of long lines is answered with its byte map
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
    # page: no deny, the read is cut to PAGE lines and the outline rides as context
    paged = (ask("page") or {}).get("hookSpecificOutput", {})
    bad += ["page mode denied"] * ("permissionDecision" in paged)
    bad += ["page mode did not cut the read"] * (paged.get("updatedInput") != {"file_path": str(big), "limit": PAGE})
    bad += ["page mode lost the outline"] * ("1-3  def f0" not in paged.get("additionalContext", ""))
    # reader: the main session is refused and told the agent; a subagent passes
    main = (ask("reader") or {}).get("hookSpecificOutput", {})
    bad += ["reader mode let the main session read whole"] * (main.get("permissionDecision") != "deny")
    bad += ["reader mode named no agent"] * ('subagent_type "Explore"' not in main.get("permissionDecisionReason", ""))
    bad += ["reader mode refused a subagent"] * (ask("reader", {"agent_id": "a1"}) is not None)
    bad += ["deny mode let a subagent read whole"] * (ask("deny", {"agent_id": "a1"}) is None)
    (tmp / ".claude" / "agents").mkdir(parents=True)
    (tmp / ".claude" / "agents" / "reader.md").write_text("---\nname: reader\n---\n", encoding="utf-8")
    named = (ask("reader", {"cwd": str(tmp)}) or {}).get("hookSpecificOutput", {}).get("permissionDecisionReason", "")
    bad += ["reader mode did not name the installed reader"] * ('subagent_type "reader"' not in named)
    (tmp / ".claude" / "agents" / "lean-reader.md").write_text("---\nname: lean-reader\n---\n", encoding="utf-8")
    named = (ask("reader", {"cwd": str(tmp)}) or {}).get("hookSpecificOutput", {}).get("permissionDecisionReason", "")
    bad += ["reader mode did not name subagents.lean's lean-reader"] * ('subagent_type "lean-reader"' not in named)
    (tmp / ".claude" / "agents" / "lean-reader.md").unlink()
    # ledger: the second identical whole read in a session passes; another session is refused again
    first, again = ask(told={"session_id": "s-1"}), ask(told={"session_id": "s-1"})
    bad += ["the ledger let the first read through"] * (first is None)
    bad += ["the second identical whole read was refused"] * (again is not None)
    bad += ["the ledger leaked into another session"] * (ask(told={"session_id": "s-2"}) is None)
    big.write_text(big.read_text() + "\ndef late():\n    return 0\n", encoding="utf-8")
    bad += ["a changed file passed on an old ledger line"] * (ask(told={"session_id": "s-1"}) is None)
    # card: the first line names fractal's card when fractal.py is installed
    (tmp / ".claude" / "hooks").mkdir(parents=True)
    bad += ["no card named with no fractal.py"] * ("Its card" in why)
    (tmp / ".claude" / "hooks" / "fractal.py").write_text("", encoding="utf-8")
    carded = (ask(told={"cwd": str(tmp)}) or {}).get("hookSpecificOutput", {}).get("permissionDecisionReason", "")
    bad += ["the card command is not on the first line"] * ('fractal.py open "big.py"' not in carded.splitlines()[0])
    bad += ["the mode switch is wrong"] * ([chosen_mode(["--mode", "page"]), chosen_mode(["--mode", "x"]), chosen_mode([])] != ["page", "deny", "deny"])
    for item in bad:
        print("  " + item)
    print("READ OUTLINE FAILED" if bad else f"READ OUTLINE OK ({len(big.read_text().encode())} bytes -> {len(why.encode())}; deny, page, reader, ledger, card, byte map)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:] and Path(sys.argv[1]).is_file():
        target = Path(sys.argv[1])
        print("\n".join(outline(target, target.read_text(encoding="utf-8", errors="replace"))))
        sys.exit(0)
    try:
        answer = reply(json.loads(sys.stdin.read() or "{}"), chosen_mode(sys.argv[1:]))
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the read goes ahead
        pass
    sys.exit(0)
