"""graphify.call: when a search names a function or a class, say once where it is defined and what calls it.

    PostToolUse hook (Grep, Bash) and SessionStart after a clear or a compaction:
                 python -S -B .claude/hooks/graph_call.py
    by hand:     python graph_call.py --find NAME [repo]
    python graph_call.py --selftest

A session that greps for a name gets the matching lines and then opens files to learn which line defines it and who
calls it. graphify's graph already holds both. One short line is added to that search's result, and only when:
- a branch of the pattern is one name (`load_prices`, `def load_prices\\(`, `load_prices|parse`), never free text;
- the graph defines that exact name at most FEW times (a name defined everywhere answers nothing);
- the line it points at still holds the name (a graph behind the files stays silent);
- this session (each subagent on its own) has not been told that name since its last clear or compaction.

The graph is read through a small table of its own (graphify-out/.call.db), rebuilt when graph.json changes: one of
38 MB takes seconds to parse, so a graph over INLINE bytes is tabled in the background and that search gets nothing.

graphify's `hook-guard search` does the same job with a fuzzy match on up to three words and a suggestion to run a
query; the idea of speaking at the search is its (MIT).
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sqlite3
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent), str(HERE.parents[3])]      # installed beside hookkit.py, or where it lives
import hookkit  # noqa: E402

STATE = "graph-call.json"
INLINE = 2_000_000          # bytes of graph.json tabled while the search waits (about 0.05 s)
FEW, CALLERS, SESSIONS = 3, 4, 20
NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
# what a pattern puts around a name: the word that declares it, anchors, an opening bracket, a member's dot
AROUND = re.compile(r"\\[bsSwW][+*?]?|\\[(){}.\[\]]|[\^$()\[\]{}:.*+?]|"
                    r"\b(?:def|class|function|func|fn|const|let|var|async|export|default|self|this|new|struct|type)\b")
SEARCHERS = {"rg", "grep", "egrep", "fgrep", "ag"}
VALUED = {"-A", "-B", "-C", "-m", "-g", "-t", "-f", "--glob", "--type", "--max-count", "--context", "--include",
          "--exclude", "--exclude-dir"}


def names(pattern: str) -> list:
    """The names a search pattern asks for: one per branch that is nothing but a name once its regex dressing is off."""
    found = []
    for branch in re.split(r"\\?\|", pattern):
        bare = AROUND.sub(" ", branch).split()
        if len(bare) == 1 and NAME.fullmatch(bare[0]) and bare[0] not in found:
            found.append(bare[0])
    return found[:3]


def searched(command: str) -> str:
    """The pattern of the first rg, grep or git grep in a shell command that reads files (not one fed by a pipe)."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        words = list(lexer)
    except ValueError:
        return ""
    for at, word in enumerate(words):
        git = word == "grep" and at > 0 and words[at - 1] == "git"
        before = words[at - 2] if git and at > 1 else words[at - 1] if at and not git else ""
        if word.rsplit("/", 1)[-1] not in SEARCHERS or before not in ("", "&&", "||", ";", "(", "\n"):
            continue
        rest = iter(words[at + 1:])
        for arg in rest:
            if arg in ("-e", "--regexp"):
                return next(rest, "")
            if arg in VALUED:
                next(rest, None)
            elif not arg.startswith("-"):
                return arg
    return ""


def graphed(start: Path) -> Path | None:
    """The folder whose graph covers `start`: the nearest one up to the checkout's top."""
    for folder in (start, *start.parents):
        if (folder / "graphify-out" / "graph.json").is_file():
            return folder
        if (folder / ".git").exists():
            return None
    return None


def stamp(graph: Path) -> str:
    at = graph.stat()
    return f"{at.st_mtime_ns}:{at.st_size}"


def build(top: Path) -> None:
    """Table every definition and every call of the graph, whole file or none."""
    graph, db = top / "graphify-out" / "graph.json", top / "graphify-out" / ".call.db"
    mark, data = stamp(graph), json.loads(graph.read_text(encoding="utf-8"))
    nodes = {n["id"]: n for n in data.get("nodes", []) if n.get("file_type") == "code" and n.get("source_file")}

    def line(at) -> int:
        return int(str(at.get("source_location") or "L0").split("-")[0].lstrip("L") or 0)

    def plain(label: str) -> str:
        return label.lstrip(".").split("(")[0]

    defs = [(plain(n["label"]), n["id"], n["source_file"].replace("\\", "/"), line(n), n["label"].endswith(")"))
            for n in nodes.values() if NAME.fullmatch(plain(n["label"]))]
    calls = [(e["target"], nodes[e["source"]]["label"].lstrip("."), str(e.get("source_file") or "").replace("\\", "/"), line(e))
             for e in data.get("links", []) if e.get("relation") == "calls" and e.get("source") in nodes]
    part = db.with_name(f".call.{os.getpid()}.part")
    part.unlink(missing_ok=True)
    con = sqlite3.connect(part)
    with con:
        con.execute("create table m(stamp text)")
        con.execute("create table d(name text, id text, file text, line int, function int)")
        con.execute("create table c(id text, caller text, file text, line int)")
        con.execute("insert into m values(?)", (mark,))
        con.executemany("insert into d values(?,?,?,?,?)", defs)
        con.executemany("insert into c values(?,?,?,?)", calls)
        con.execute("create index dn on d(name)")
        con.execute("create index ci on c(id)")
    con.close()
    os.replace(part, db)


def table(top: Path):
    """The open table for this graph, or None while one is being made."""
    graph, db = top / "graphify-out" / "graph.json", top / "graphify-out" / ".call.db"
    for again in (True, False):
        if db.is_file():
            con = sqlite3.connect(db)
            if con.execute("select stamp from m").fetchone() == (stamp(graph),):
                return con
            con.close()
        if not again:
            break
        if graph.stat().st_size > INLINE:
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            subprocess.Popen([sys.executable, "-S", "-B", str(HERE), "--index", str(top)], stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags,
                             start_new_session=os.name != "nt")
            break
        build(top)
    return None


def holds(path: Path, line: int, name: str) -> bool:
    """Whether the line the graph points at still holds the name (a decorator may sit on it: three lines)."""
    try:
        with path.open(encoding="utf-8", errors="replace") as text:
            return any(name in row for at, row in enumerate(text, 1) if line <= at < line + 3)
    except OSError:
        return False


def answer(top: Path, con, name: str) -> str:
    """One line for this name, or '' when the graph has nothing sure to say."""
    defs = con.execute("select id, file, line, function from d where name = ? order by file, line", (name,)).fetchall()
    if not 0 < len(defs) <= FEW or not all(holds(top / file, line, name) for _, file, line, _ in defs):
        return ""
    places = ", ".join(f"{file}:{line}" for _, file, line, _ in defs)
    calls = [row for key, *_ in defs
             for row in con.execute("select caller, file, line from c where id = ? order by file, line", (key,))]
    said = f"{name}{'()' if defs[0][3] else ''} is defined at {places}"
    if calls:
        said += "; called by " + ", ".join(f"{who} {file}:{line}" for who, file, line in calls[:CALLERS])
        said += f" and {len(calls) - CALLERS} more" if len(calls) > CALLERS else ""
    return said


def reply(ev: dict) -> dict | None:
    who = f"{ev.get('session_id')}/{ev.get('agent_id') or ''}"
    cwd = Path(ev.get("cwd") or ".").resolve()
    if ev.get("hook_event_name") == "SessionStart":      # a clear or a compaction took what was said out of sight
        seen = hookkit.load(cwd, STATE)
        if ev.get("source") in ("clear", "compact") and seen.pop(who, None) is not None:
            hookkit.save(cwd, STATE, seen)
        return None
    given = ev.get("tool_input") or {}
    asked = names(str(given.get("pattern") or "") if ev.get("tool_name") == "Grep" else searched(str(given.get("command") or "")))
    if not asked:
        return None
    top = graphed(cwd / str(given.get("path") or ""))
    if not top:
        return None
    seen = hookkit.load(cwd, STATE)
    told = seen.get(who, [])
    asked = [name for name in asked if name not in told]
    con = table(top) if asked else None
    if not con:
        return None
    said = {name: line for name in asked if (line := answer(top, con, name))}
    con.close()
    if not said:
        return None
    seen.pop(who, None)
    seen[who] = told + list(said)
    hookkit.save(cwd, STATE, dict(list(seen.items())[-SESSIONS:]))
    return hookkit.context("PostToolUse", f"[graphify.call] from the code graph of {top.name}: " + ". ".join(said.values()) + ".")


def selftest() -> int:
    import tempfile
    import time
    bad, top = [], hookkit.sandbox()
    (top / "src").mkdir()
    (top / "src" / "a.py").write_text("def load_prices(p):\n    return p\n\ndef main():\n    return load_prices(1)\n", encoding="utf-8")
    (top / "src" / "s.py").write_text("def setup():\n    pass\n", encoding="utf-8")
    (top / "graphify-out").mkdir()
    def node(key, label, file, at):
        return {"id": key, "label": label, "file_type": "code", "source_file": file, "source_location": f"L{at}"}
    nodes = [node("a", "a.py", "src/a.py", 1), node("l", "load_prices()", "src/a.py", 1), node("m", "main()", "src/a.py", 4),
             node("g", "gone_thing()", "src/a.py", 2)]
    nodes += [node(f"s{i}", "setup()", "src/s.py", 1) for i in range(FEW + 1)]
    graph = top / "graphify-out" / "graph.json"
    graph.write_text(json.dumps({"nodes": nodes, "links": [{"relation": "calls", "source": "m", "target": "l",
                     "source_file": "src/a.py", "source_location": "L5"}]}), encoding="utf-8")

    def ask(pattern, session="s1", tool="Grep", **more):
        given = {"pattern": pattern} if tool == "Grep" else {"command": pattern}
        got = reply({"hook_event_name": "PostToolUse", "tool_name": tool, "tool_input": given, "session_id": session,
                     "cwd": str(top), **more})
        return got["hookSpecificOutput"]["additionalContext"] if got else ""

    first = ask(r"def load_prices\(")
    bad += [f"the definition and its caller were not given: {first!r}"] * (
        "load_prices() is defined at src/a.py:1; called by main() src/a.py:5." not in first)
    bad += ["the same name was told twice"] * bool(ask("load_prices"))
    bad += ["a subagent was not told on its own"] * (not ask("load_prices", agent_id="x"))
    reply({"hook_event_name": "SessionStart", "source": "compact", "session_id": "s1", "cwd": str(top)})
    bad += ["after a compaction the name was not told again"] * (not ask("load_prices"))
    bad += ["free text was answered"] * bool(ask("load_prices is slow", "s2"))
    bad += ["an unknown name was answered"] * bool(ask("save_prices", "s2"))
    bad += ["a name defined everywhere was answered"] * bool(ask("setup", "s2"))
    bad += ["a line that no longer holds the name was given"] * bool(ask("gone_thing", "s2"))
    bad += ["a shell search was missed"] * (not ask("cd src && rg -n -g '*.py' 'load_prices|other' .", "s3", "Bash"))
    bad += ["git grep was missed"] * (not ask("git grep -n load_prices", "s4", "Bash"))
    bad += ["a filter on another command's output was answered"] * bool(ask("ps aux | grep load_prices", "s5", "Bash"))
    bad += ["a path with no graph was answered"] * bool(reply({"hook_event_name": "PostToolUse", "tool_name": "Grep",
                                                             "tool_input": {"pattern": "load_prices"}, "session_id": "s6",
                                                             "cwd": tempfile.mkdtemp()}))
    graph.write_text(json.dumps({"nodes": nodes[:2], "links": []}), encoding="utf-8")
    bad += ["a rebuilt graph was not read again"] * ("called by" in ask("load_prices", "s7") or not ask("load_prices", "s8"))
    global INLINE
    small, INLINE = INLINE, 0
    graph.write_text(json.dumps({"nodes": nodes[:3], "links": []}), encoding="utf-8")
    bad += ["a big graph was parsed while the search waited"] * bool(ask("load_prices", "s9"))
    INLINE = small
    db, end = top / "graphify-out" / ".call.db", time.time() + 20
    while time.time() < end:
        con = sqlite3.connect(db)
        current = con.execute("select stamp from m").fetchone() == (stamp(graph),)
        con.close()
        if current:
            break
        time.sleep(0.05)
    bad += ["the background table never came"] * (not ask("load_prices", "s9"))
    return hookkit.report("GRAPH CALL", bad)


def main() -> None:
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--index"]:
        build(Path(sys.argv[2]))
    elif sys.argv[1:2] == ["--find"]:
        top = graphed(Path(sys.argv[3] if sys.argv[3:] else ".").resolve())
        if not top:
            sys.exit("no code graph here: graphify update .")
        build(top)
        print(answer(top, sqlite3.connect(top / "graphify-out" / ".call.db"), sys.argv[2]) or "nothing sure")
    else:
        hookkit.run(reply)


if __name__ == "__main__":
    main()
