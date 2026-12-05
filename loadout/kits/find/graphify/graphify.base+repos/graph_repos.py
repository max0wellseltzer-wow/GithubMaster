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
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
OWNER = os.environ.get("GHM_OWNER") or "the owner"      # what this PC's owner is called: an installer writes it into the settings
LISTED = "config/repos.txt"
MERGED = Path.home() / ".graphify" / "merged" / (ROOT.name + ".json")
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
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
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


if __name__ == "__main__":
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
