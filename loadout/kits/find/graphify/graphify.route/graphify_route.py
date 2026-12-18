"""graphify.route: a Grep or Glob for a bare symbol is told the one graphify command that answers it in a line.

    PreToolUse hook (Grep|Glob):  python -S -B .claude/hooks/graphify_route.py --hook
    python graphify_route.py --selftest
    python graphify_route.py --ledger [<repo>]      the twin's tally: samples, disagreements, staleness rate

A Grep for `compactions` pays for every line that holds the word; `graphify def compactions` answers with one
file:line (about 100 bytes, 0.45 s measured 2026-12-18) and `graphify callers` lists the call sites. When the pattern
is a symbol (an identifier; `def X`, `class X`, `function X` or `X(`), this adds one line of advice naming
`graphify def X` and/or `graphify callers X`. It never blocks: the Grep runs as asked (a word can be wanted as text).
Once per symbol per session (state in the git folder, last 20 sessions); a Glob counts when its core (wildcards and
extension taken off) is an identifier of 4 characters or more.
Silent when graphify is not on PATH, when graphify-out/graph.json is missing, or when it is OLDER than the HEAD
commit (Crucible restriction, IDEAS.md #8: a stale graph misroutes).
Twin (IDEAS.md C8): every SAMPLE-th advice (20) also runs `graphify def X` and a definition grep
(`git grep -nwE "(def|class|function|func|fn|struct|interface|type) X"`) and appends both file sets to
graphify-route-twin.jsonl in the git folder. --ledger turns that into the graph's miss rate; the C8 null test: zero
disagreements across 100 samples means the twin can be retired. The twin costs about 1 s on that one call, no tokens.
Cost every session: one hook run per Grep/Glob (a stat of graph.json and one `git log -1`); ~200 bytes per advice.
Measured: not measured (tokens saved depend on the session taking the advice; --ledger measures the twin).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE, LEDGER, KEEP, SAMPLE = "graphify-route.json", "graphify-route-twin.jsonl", 20, 20
IDENT = r"[A-Za-z_][A-Za-z0-9_]{2,}"
DEF_WORDS = r"def|class|function|func|fn|struct|interface|type"
SHAPES = ((re.compile(rf"^(?:{DEF_WORDS})(?:\\s[+*]?|\s+)\s*({IDENT})(?:\\b)?$"), "def"),
          (re.compile(rf"^({IDENT})\\?\($"), "callers"),
          (re.compile(rf"^(?:\\b)?({IDENT})(?:\\b)?$"), "both"))
STOP = ("def", "class", "todo", "fixme", "import", "return", "self", "true", "false", "none", "null")
SKIP = ("graphify-out/", "workshop/archived/")


def symbol(tool: str, ask: dict) -> tuple | None:
    """(name, which) for a pattern that names a symbol, else None."""
    pat = str(ask.get("pattern") or "").strip()
    if tool == "Glob":
        core = re.sub(r"\.[A-Za-z0-9]+$", "", pat.replace("**/", "").replace("*", ""))
        return (core, "def") if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{3,}", core) else None
    for shape, which in SHAPES:
        hit = shape.match(pat)
        if hit:
            return None if hit.group(1).lower() in STOP else (hit.group(1), which)
    return None


def run(top: Path, *args: str) -> str:
    try:
        return subprocess.run(list(args), cwd=str(top), capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=8).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def fresh(top: Path) -> bool:
    """The graph is there and newer than the HEAD commit."""
    graph = top / "graphify-out" / "graph.json"
    head = kit.git(top, "log", "-1", "--format=%ct").strip()
    return graph.is_file() and head.isdigit() and graph.stat().st_mtime >= int(head)


def files(text: str) -> list:
    return sorted({m.group(1) for m in re.finditer(r"^\s*([^\s:][^:\n]*):\d+", text, re.M)
                   if not m.group(1).startswith(SKIP)})


def twin(top: Path, name: str) -> dict:
    graph = set(files(run(top, "graphify", "def", name)))
    grep = set(files(kit.git(top, "grep", "-nwE", f"({DEF_WORDS})[[:space:]]+{name}")))
    return {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "symbol": name, "agree": graph == grep,
            "graph_only": sorted(graph - grep), "grep_only": sorted(grep - graph)}


def reply(ev: dict) -> dict | None:
    tool = ev.get("tool_name")
    if ev.get("hook_event_name") != "PreToolUse" or tool not in ("Grep", "Glob"):
        return None
    found = symbol(tool, ev.get("tool_input") or {})
    if not found or not shutil.which("graphify"):
        return None
    top = kit.root(ev)
    if not fresh(top):
        return None
    name, which = found
    state = kit.load(top, STATE)
    who = f"{ev.get('session_id') or ''}|{ev.get('agent_id') or ''}"
    mine = state[who] = state.pop(who, {"told": [], "n": 0})
    for old in list(state)[:-KEEP]:
        del state[old]
    if name in mine["told"]:
        return None
    mine["told"].append(name)
    mine["n"] = mine.get("n", 0) + 1
    total = sum(v.get("n", 0) for v in state.values())
    kit.save(top, STATE, state)
    if total % SAMPLE == 0:
        with (kit.home(top) / LEDGER).open("a", encoding="utf-8") as f:
            f.write(json.dumps(twin(top, name)) + "\n")
    cmds = {"def": [f"graphify def {name}"], "callers": [f"graphify callers {name}"],
            "both": [f"graphify def {name}", f"graphify callers {name}"]}[which]
    return kit.context("PreToolUse", f"[graphify.route] '{name}' looks like a symbol and the graph is newer than HEAD: "
                       f"`{'` / `'.join(cmds)}` answers in file:line lines, cheaper than grep. This search still runs.")


def ledger(top: Path) -> str:
    path = kit.home(top) / LEDGER
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.is_file() else []
    miss = [r for r in rows if not r.get("agree")]
    rate = f"{100 * len(miss) / len(rows):.0f}%" if rows else "n/a"
    verdict = ("retire the twin (C8 null holds)" if len(rows) >= 100 and not miss else
               f"keep sampling ({len(rows)}/100)" if not miss else "graph misses: rebuild more often")
    lines = [f"graphify.route twin: {len(rows)} samples, {len(miss)} disagreements, staleness rate {rate}; {verdict}"]
    lines += [f"  {r['symbol']}: graph-only {r['graph_only']} grep-only {r['grep_only']}" for r in miss[-5:]]
    return "\n".join(lines)


def selftest() -> int:
    global run, SAMPLE
    top, bad = kit.sandbox(), []
    real_run, real_which = run, shutil.which
    run = lambda where, *a: "a.py:1  def compactions(ev):\n" if a[:2] == ("graphify", "def") else ""  # noqa: E731
    shutil.which = lambda n: "/bin/graphify" if n == "graphify" else real_which(n)
    try:
        (top / "a.py").write_text("def compactions(ev):\n    return 1\n", encoding="utf-8")
        kit.git(top, "add", "a.py")
        kit.git(top, "commit", "-q", "--no-verify", "-m", "a")
        (top / "graphify-out").mkdir()
        graph = top / "graphify-out" / "graph.json"
        graph.write_text("{}", encoding="utf-8")
        head = int(kit.git(top, "log", "-1", "--format=%ct").strip())

        def say(pattern, tool="Grep", session="s"):
            got = reply({"hook_event_name": "PreToolUse", "tool_name": tool, "session_id": session, "cwd": str(top),
                         "tool_input": {"pattern": pattern}})
            return (got or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
        os.utime(graph, (head - 100, head - 100))
        bad += ["advised while the graph is older than HEAD"] * bool(say("compactions"))
        os.utime(graph, (head + 100, head + 100))
        told = say("compactions")
        bad += ["no advice on a bare symbol with a fresh graph"] * ("graphify def compactions" not in told)
        bad += ["bare symbol did not name callers too"] * ("graphify callers compactions" not in told)
        bad += ["advised twice for one symbol in one session"] * bool(say("compactions"))
        bad += ["another session not advised"] * (not say("compactions", session="t"))
        bad += ["a 'def X' grep was not routed to def only"] * (say(r"def\s+reply").count("graphify ") != 1)
        bad += ["an 'X(' grep was not routed to callers"] * ("graphify callers load" not in say(r"load\("))
        bad += ["advised on a regex, not a symbol"] * bool(say(r"foo.*bar|baz"))
        bad += ["advised on a phrase"] * bool(say("hello world"))
        bad += ["advised on a 2-letter word"] * bool(say("ab"))
        bad += ["advised on a stop word"] * bool(say("TODO"))
        bad += ["a symbol Glob not routed"] * ("graphify def Router" not in say("**/Router.py", tool="Glob"))
        bad += ["a wildcard Glob routed"] * bool(say("**/*.py", tool="Glob"))
        bad += ["spoke on Read"] * (reply({"hook_event_name": "PreToolUse", "tool_name": "Read", "cwd": str(top),
                                           "tool_input": {"file_path": "a.py"}}) is not None)
        shutil.which = lambda n: None if n == "graphify" else real_which(n)
        bad += ["advised without graphify on PATH"] * bool(say("unseenname"))
        shutil.which = lambda n: "/bin/graphify" if n == "graphify" else real_which(n)
        graph.unlink()
        bad += ["advised with no graph"] * bool(say("otherName"))
        graph.write_text("{}", encoding="utf-8")
        os.utime(graph, (head + 100, head + 100))
        SAMPLE = 1
        say("compactions", session="twin")
        path = kit.home(top) / LEDGER
        rows = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
        bad += ["the twin wrote no ledger row"] * (not rows)
        bad += [f"the twin disagreed on a symbol both find: {rows[-1:]}"] * bool(rows and not json.loads(rows[-1])["agree"])
        (top / "b.py").write_text("class Ghost:\n    pass\n", encoding="utf-8")
        kit.git(top, "add", "b.py")
        say("Ghost", session="twin")                  # the fake graph only knows a.py: a miss the ledger must show
        bad += [f"a graph miss was not logged: {ledger(top)}"] * ("1 disagreements" not in ledger(top))
    finally:
        run, shutil.which, SAMPLE = real_run, real_which, 20
    return kit.report("graphify.route", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--ledger"]:
        print(ledger(kit.root({"cwd": sys.argv[2] if sys.argv[2:] else "."})))
        sys.exit(0)
    kit.run(reply)
