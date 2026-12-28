"""Hook installed by graphify.base+repos as .claude/hooks/graph_repos.py. Standard library only.

The worst rebuild is the one across repos: a session in one repo builds what another already has, because
no graph it can ask holds both. config/repos.txt names the other repos, one path per line (Max's line, or a
stack's --repo). This keeps one graph of all of them, outside every repo, in MERGED:

  SessionStart       merges the graphs again when one of them is newer (`graphify merge-graphs`, in the
                     background, no model call) and tells the session how to ask the merged graph.
  PreToolUse Write   a new code file: a name in it that another repo already defines is named, with where
                     it is. A hint, never a refusal: the same name in two repos is often right.

A repo with no graph, or with one over BIG bytes (too slow to merge and to read on every write), is left
out and named, so a missing repo is never mistaken for one that was searched.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
OWNER = os.environ.get("GHM_OWNER") or "the owner"      # what this PC's owner is called: an installer writes it into the settings
LISTED = "config/repos.txt"


def merged_for(root: Path) -> Path:
    """One file per repo PATH, not per folder name: two checkouts both called `app` (client work, a private one) must not
    write, or be served, each other's merged graph."""
    import hashlib
    return Path.home() / ".graphify" / "merged" / f"{root.name}-{hashlib.sha1(str(root).encode()).hexdigest()[:8]}.json"


MERGED = merged_for(ROOT)
BIG = 50_000_000
NAMED = re.compile(r"^\s*(?:async\s+)?(?:def|class|function|func|fn)\s+([A-Za-z_]\w*)", re.M)


def members() -> tuple[list, list]:
    """(the graphs to merge with this repo's, the repos left out and why)."""
    path = ROOT / LISTED
    graphs, left = [], []
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        graph = Path(line.strip()) / "graphify-out" / "graph.json"
        if not line.strip() or line.startswith("#"):
            continue
        if graph.is_file() and graph.stat().st_size <= BIG:
            graphs.append(graph)
        else:
            left.append(f"{Path(line.strip()).name} ({'its graph is too big' if graph.is_file() else 'it has no graph'})")
    return graphs, left


def start() -> str:
    graphs, left = members()
    own = ROOT / "graphify-out" / "graph.json"
    if not graphs or not own.is_file():
        return "Not searched across repos: " + ", ".join(left) + "." if left else ""
    if not MERGED.is_file() or MERGED.stat().st_mtime < max(graph.stat().st_mtime for graph in [own, *graphs]):
        MERGED.parent.mkdir(parents=True, exist_ok=True)
        quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
        # not DETACHED_PROCESS: with no console at all, each git or graphify it runs opens its own window (Windows)
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen(["graphify", "merge-graphs", str(own), *map(str, graphs), "--out", str(MERGED)],
                         creationflags=flags, **quiet)
    return (f"ALSO EXISTS IN OTHER REPOS: {', '.join(graph.parents[1].name for graph in graphs)} are in one graph "
            f"with this repo. Before you build something they may already have: `graphify query \"<words>\" --budget 600 "
            f"--graph {MERGED.as_posix()}`." + (" Not in it: " + ", ".join(left) + "." if left else ""))


def elsewhere(event: dict) -> str:
    """The names a new code file defines that another repo already defines, with where. Only a name of two
    words or more: `load` and `main` are in every repo and say nothing."""
    asked = event.get("tool_input") or {}
    path, text = Path(str(asked.get("file_path") or "")), str(asked.get("content") or "")
    if event.get("tool_name") != "Write" or path.exists() or not MERGED.is_file() or MERGED.stat().st_size > BIG:
        return ""
    mine = {name for name in NAMED.findall(text) if "_" in name.strip("_")}
    found = {}
    for node in json.loads(MERGED.read_text(encoding="utf-8")).get("nodes", []) if mine else []:
        name = str(node.get("label") or "").removesuffix("()")
        if name in mine and node.get("file_type") == "code" and node.get("repo") not in (None, ROOT.name):
            found.setdefault(name, f"{node.get('repo')}/{str(node.get('source_file')).replace(chr(92), '/')}")
    return "; ".join(f"`{name}` is in {where}" for name, where in sorted(found.items())[:6])


def selftest() -> int:
    """members() with and without graphs, start()'s two lines, and elsewhere()'s hint, on a fake root and a fake merged graph."""
    import tempfile
    global ROOT, MERGED
    bad, tmp = [], Path(tempfile.mkdtemp())
    ROOT, MERGED = tmp / "me", tmp / "merged.json"
    (ROOT / "config").mkdir(parents=True)
    (tmp / "has" / "graphify-out").mkdir(parents=True)
    (tmp / "has" / "graphify-out" / "graph.json").write_text("{}", encoding="utf-8")
    (tmp / "none").mkdir()
    (ROOT / LISTED).write_text(f"# a comment\n\n{tmp / 'has'}\n{tmp / 'none'}\n", encoding="utf-8")
    graphs, left = members()
    bad += [f"members: {graphs} {left}"] * (graphs != [tmp / "has" / "graphify-out" / "graph.json"] or left != ["none (it has no graph)"])
    bad += ["start spoke with no graph of its own"] * ("Not searched across repos: none" not in start() + ".")
    (ROOT / "graphify-out").mkdir()
    (ROOT / "graphify-out" / "graph.json").write_text("{}", encoding="utf-8")
    MERGED.write_text(json.dumps({"nodes": [
        {"label": "make_widget()", "file_type": "code", "repo": "has", "source_file": "src\\w.py"},
        {"label": "main", "file_type": "code", "repo": "has", "source_file": "m.py"},
        {"label": "mine_here", "file_type": "code", "repo": "me", "source_file": "m.py"},
        {"label": "note_text", "file_type": "doc", "repo": "has", "source_file": "n.md"}]}), encoding="utf-8")
    os.utime(MERGED, (time.time() + 100,) * 2)             # newer than every graph: start() starts no merge
    said = start()
    bad += [f"start did not name the repo in the one graph and the one left out: {said}"] * (
        "ALSO EXISTS IN OTHER REPOS: has are in one graph" not in said or "Not in it: none (it has no graph)." not in said)


    def event(text: str, name: str = "Write", path: str = "new.py") -> dict:
        return {"tool_name": name, "tool_input": {"file_path": str(tmp / path), "content": text}}
    got = elsewhere(event("def make_widget(x):\n    pass\n"))
    bad += [f"a name another repo defines was not named with where: {got!r}"] * (got != "`make_widget` is in has/src/w.py")
    bad += ["a one-word name was named"] * bool(elsewhere(event("def main():\n    pass\n")))
    bad += ["a name only this repo defines was named"] * bool(elsewhere(event("def mine_here():\n    pass\n")))
    bad += ["a doc node was named"] * bool(elsewhere(event("def note_text():\n    pass\n")))
    bad += ["an Edit was answered"] * bool(elsewhere(event("def make_widget():\n", name="Edit")))
    (tmp / "old.py").write_text("x", encoding="utf-8")
    bad += ["a file that already exists was answered"] * bool(elsewhere(event("def make_widget():\n", path="old.py")))
    bad += ["two repos with the same folder name share one merged graph"] * (merged_for(tmp / "a" / "app") == merged_for(tmp / "b" / "app"))
    bad += ["the merged graph of one repo is not stable"] * (merged_for(tmp / "a" / "app") != merged_for(tmp / "a" / "app"))
    for item in bad:
        print("  " + item)
    print("GRAPH REPOS FAILED" if bad else "GRAPH REPOS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        if "--start" in sys.argv:
            print(start())
        else:
            event = json.load(sys.stdin)
            there = elsewhere(event if isinstance(event, dict) else {})
            if there:
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext":
                      f"graph.repos: another repo already defines what this new file defines: {there}. Read it first. "
                      f"If it does the same job, use it or tell {OWNER} why a second one is needed."}}))
    except Exception as error:          # a hint that cannot be given must never stop a session or a write
        print(f"(other repos were not searched: {type(error).__name__}: {error})", file=sys.stderr)
