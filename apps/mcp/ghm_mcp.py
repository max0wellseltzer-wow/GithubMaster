"""ghm_mcp - GithubMaster as an MCP server (stdio, JSON-RPC 2.0, one message per line). Standard library only.

    python -B <GithubMaster>/apps/mcp/ghm_mcp.py              serve on stdin/stdout
    python -B <GithubMaster>/apps/mcp/ghm_mcp.py --selftest   spawn the server, talk to it, check the replies

Register by hand (a workspace's .mcp.json, never GithubMaster's own root: pluginGHM refuses a root .mcp.json):
    {"mcpServers": {"ghm": {"command": "python", "args": ["-B", "<GithubMaster>/apps/mcp/ghm_mcp.py"]}}}

Same shape as Deck's server (deck/interfaces/mcp.py): a few core tools listed, and one door tool (ghm_tool) that
reaches the rest of the read-only `ghm` surface, so tools/list stays small. Every tool runs the `ghm` CLI
(loadout/ghmGHM.py) in a child process, so a tool says exactly what the command says (CONTRACT.md). Only commands
that change nothing are reachable: writes stay with the CLI, where a person sees them.
Output over CAP characters is cut, with the cut said. ghm_find_piece searches workshop/maps/PIECES.md (generated)
by words, so a session finds a piece in one call instead of opening loadout/.
Cost: tools/list bytes printed by --selftest (measured there). Each call: one python start (~0.1-4 s, doctor slowest).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[2]
GHM = HOME / "loadout" / "ghmGHM.py"
PIECES = Path(os.environ.get("GHM_PIECES_MAP") or HOME / "workshop" / "maps" / "PIECES.md")  # generated, not committed
VERSION = "0.1.0"
CAP = 6000
PROTOCOLS = ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25")
S, B, I, O = "string", "boolean", "integer", "object"
WS = {"ws": (S, "workspace folder (default: the session's folder)", False)}

# name: (description, {param: (type, description, required)}, argv builder)
TOOLS = {
    "ghm_here": ("START HERE. How a folder stands, as JSON: is it a GHM workspace, its stacks, each fault with its remedy, "
                 "and `next`, the one command to run now (empty: nothing is wrong).", WS, lambda a: ["api", "here", a["ws"]]),
    "ghm_status": ("GHM version, home, platform and tracked workspaces, as JSON.", {}, lambda a: ["api", "status"]),
    "ghm_doctor": ("Are a workspace's pieces present, current and running? Ends ALIVE or NOT ALIVE with faults.", WS,
                   lambda a: ["doctor", a["ws"]]),
    "ghm_plan": ("The pieces a stack would install in a workspace, as JSON. Installs nothing.",
                 {**WS, "stack": (S, "stack name (ghm_tool name=stacks lists them)", True)},
                 lambda a: ["api", "plan", a["ws"], a["stack"]]),
    "ghm_usage": ("What a workspace's Claude sessions spent, as JSON.", WS, lambda a: ["api", "usage", a["ws"]]),
    "ghm_pulse": ("Where the last session in a workspace leaked usage against the norm.", WS,
                  lambda a: ["pulse", a["ws"]]),
    "ghm_compare": ("Why sessions act differently: every difference in start text, hooks, permissions, settings, skills, "
                    "agents, MCP servers and stack between two workspaces (a: folder or folder@git-rev), or a pull "
                    "request's base against its head (pr).",
                    {"a": (S, "first folder, or folder@rev", False), "b": (S, "second folder, or folder@rev (none: the baseline ghm compare --set-baseline keeps)", False),
                     "pr": (I, "a pull request number of folder a's GitHub repo", False)},
                    lambda a: ["compare", str(a.get("a") or a["ws"])] + (["--pr", str(a["pr"])] if a.get("pr") else
                                                                         [str(a["b"])] if a.get("b") else ["--baseline"])),
    "ghm_find_piece": ("Find GHM pieces by words (searches the pieces map). One line per piece: path | what | stacks.",
                       {"words": (S, "words to look for, e.g. 'cache warm'", True),
                        "limit": (I, "most rows (default 8)", False)}, None),
}
DOOR = {  # read-only commands reached through ghm_tool
    "stacks": ["api", "stacks"], "presets": ["api", "presets"], "pieces": ["api", "pieces"],
    "programs": ["api", "programs"], "chains": ["api", "chains"], "contract": ["contract"], "brief": ["brief"],
    "list": ["list"], "version": ["version"], "where": ["where"], "chain_list": ["chain", "list"],
    "chain_show": ["chain", "show", "{name}"], "clinic": ["clinic", "{ws}"], "preset_list": ["preset", "list"],
    "uninstall_show": ["uninstall", "{ws}"], "sync": ["@ghm_sync.py"], "rhythm": ["rhythm", "{ws}"],
    "surface_check": ["surface", "{ws}", "check"], "fleet_drift": ["fleet", "drift"], "bisect": ["bisect", "{ws}"],
    "commands": ["api", "commands"], "help": ["help"], "fix_plan": ["fix", "{ws}", "--plan"], "go_plan": ["go", "{ws}", "--plan"],
    "fit": ["fit", "{ws}"], "clinic_names": ["clinic", "--names"],
    "tune": ["tune", "{ws}", "--json"], "agents": ["agents", "{ws}"],
}
GATEWAY = ("Every other read-only ghm command. No name: lists them. name=<command>, args={ws?, name?}.",
           {"name": (S, "command, e.g. stacks, contract, clinic, chain_show", False),
            "args": (O, "its arguments: ws (folder), name (a button for chain_show)", False)})


def cut(text: str) -> str:
    return text if len(text) <= CAP else text[:CAP] + f"\n[cut: {len(text) - CAP} more characters; narrow the ask]"


def run(argv: list) -> tuple[str, bool]:
    """`ghm <argv>`; argv "@<file>" runs that file beside this one instead (sync: apps/mcp/ghm_sync.py)."""
    program = [str(Path(__file__).resolve().with_name(argv[0][1:]))] + argv[1:] if argv[0].startswith("@") else [str(GHM), *argv]
    try:
        done = subprocess.run([sys.executable, "-B", *program], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=300, cwd=str(HOME))
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"ghm {' '.join(argv)}: {error}", True
    text = (done.stdout.strip() or done.stderr.strip() or "ok")
    return cut(text), done.returncode not in (0,) and not argv[0] in ("doctor", "clinic", "compare", "fleet", "bisect", "surface")   # exit 1 = found


def search_pieces(words: str, limit: int = 8) -> str:
    try:
        rows = [r for r in PIECES.read_text(encoding="utf-8").splitlines() if r.startswith("| `")]
    except OSError:
        return "no pieces map: run `python -B workshop/bench/benchGHM.py --map` in GithubMaster"
    asked = [w for w in re.findall(r"\w+", words.lower()) if len(w) > 1]
    scored = []
    for row in rows:
        low = row.lower()
        hits = sum(low.count(w) for w in asked)
        if hits:
            cells = [c.strip() for c in row.strip("|").split("|")]
            scored.append((-sum(w in low for w in asked), -hits, f"{cells[0]} | {cells[1][:140]} | {cells[-1] or '-'}"))
    scored.sort()
    return "\n".join(s[2] for s in scored[:max(1, limit)]) or f"no piece matches {words!r}"


def call(name: str, args: dict) -> tuple[str, bool]:
    ws = str(args.get("ws") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    args = {**args, "ws": ws}
    if name == "ghm_tool":
        door, sub = args.get("name"), args.get("args") or {}
        if not door:
            return "\n".join(f"  {k}: ghm {' '.join(v)}" for k, v in DOOR.items()), False
        if door not in DOOR or not isinstance(sub, dict):
            return f"ghm_tool: no command {door!r}; call ghm_tool with no name to list them", True
        sub = {"ws": ws, **sub}
        if "{name}" in DOOR[door] and not sub.get("name"):
            return f"ghm_tool {door}: args.name is needed", True
        return run([part.format(**{k: str(v) for k, v in sub.items()}) for part in DOOR[door]])
    if name not in TOOLS:
        return f"no tool {name}; ghm_tool reaches the rest", True
    desc, params, build = TOOLS[name]
    missing = [k for k, v in params.items() if v[2] and not args.get(k)]
    if missing:
        return f"{name}: missing {', '.join(missing)}", True
    if name == "ghm_find_piece":
        limit = args.get("limit")
        return search_pieces(str(args["words"]), int(limit) if str(limit or "").isdigit() else 8), False
    return run(build(args))


def schema(params: dict) -> dict:
    return {"type": "object", "properties": {k: {"type": t, "description": d} for k, (t, d, _) in params.items()},
            "required": [k for k, v in params.items() if v[2]]}


def listing() -> dict:
    tools = [{"name": k, "description": v[0], "inputSchema": schema(v[1])} for k, v in TOOLS.items()]
    return {"tools": tools + [{"name": "ghm_tool", "description": GATEWAY[0], "inputSchema": schema(GATEWAY[1])}]}


def handle(msg: dict) -> dict | None:
    mid, method, params = msg.get("id"), msg.get("method", ""), msg.get("params") or {}
    if mid is None:
        return None
    if method == "initialize":
        asked = params.get("protocolVersion")
        res = {"protocolVersion": asked if asked in PROTOCOLS else PROTOCOLS[-1], "capabilities": {"tools": {}},
               "serverInfo": {"name": "ghm", "version": VERSION},
               "instructions": "GithubMaster: ghm_find_piece before opening loadout/; ghm_doctor to check a workspace."}
    elif method == "ping":
        res = {}
    elif method == "tools/list":
        res = listing()
    elif method == "tools/call":
        args = params.get("arguments") or {}
        text, err = call(params.get("name", ""), args) if isinstance(args, dict) else ("arguments must be an object", True)
        res = {"content": [{"type": "text", "text": text}], "isError": err}
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"no method {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": res}


def serve() -> int:
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            try:
                reply = handle(msg) if isinstance(msg, dict) else None
            except Exception as error:  # one bad call must not end the server
                reply = {"jsonrpc": "2.0", "id": msg.get("id"), "error": {"code": -32603, "message": str(error)}}
        if reply is not None:
            sys.stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


def selftest() -> int:
    asks = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "ghm_status", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
             "params": {"name": "ghm_find_piece", "arguments": {"words": "statusline spent cap"}}},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "ghm_tool", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 6, "method": "tools/call",
             "params": {"name": "ghm_tool", "arguments": {"name": "version"}}},
            {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "ghm_plan", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 8, "method": "tools/call",
             "params": {"name": "ghm_tool", "arguments": {"name": "apply"}}},
            {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "ghm_tool", "arguments": {"name": "sync"}}},
            "{not json"]
    feed = "\n".join(a if isinstance(a, str) else json.dumps(a) for a in asks) + "\n"
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:  # the real map is generated: a fresh clone has none, so the test brings its own
        own = Path(tmp) / "PIECES.md"
        own.write_text("| piece | what | stacks |\n|---|---|---|\n"
                       '| `kits/watch/meter/meter.glance` | meter.glance: a statusline that says "spent N / cap M, rising". | - |\n'
                       "| `kits/find/route/route.door` | route.door: one MCP door to ghm. | - |\n", encoding="utf-8")
        done = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve())], input=feed, capture_output=True,
                              text=True, encoding="utf-8", timeout=120, env={**os.environ, "GHM_PIECES_MAP": str(own)})
        global PIECES
        real, PIECES = PIECES, Path(tmp) / "none.md"
        no_map = search_pieces("statusline")
        PIECES = real
    got = {}
    for line in done.stdout.splitlines():
        reply = json.loads(line)
        got[reply.get("id")] = reply
    text = lambda n: got.get(n, {}).get("result", {}).get("content", [{}])[0].get("text", "")  # noqa: E731
    error = lambda n: got.get(n, {}).get("result", {}).get("isError")  # noqa: E731
    listed = json.dumps(got.get(2, {}).get("result", {}))
    names = [t["name"] for t in got.get(2, {}).get("result", {}).get("tools", [])]
    checks = {
        "initialize names the server": got.get(1, {}).get("result", {}).get("serverInfo", {}).get("name") == "ghm",
        "a notification gets no reply": len(got) == 10,
        "the door runs ghm_sync": any(w in text(9) for w in ("SYNC:", "clones disagree on version", "no GithubMaster or Deck clone")),
        "eight tools listed, ghm_here first": names == list(TOOLS) + ["ghm_tool"] and names[0] == "ghm_here",
        "the door reaches what fix would do, and writes nothing": "fix_plan" in text(5) and "go_plan" in text(5),
        "ghm_status is ghm api status JSON": '"home"' in text(3) and not error(3),
        "search_pieces finds meter.glance": "meter.glance" in text(4) and "route.door" not in text(4),
        "no map says how to build one": "benchGHM.py --map" in no_map,
        "the door lists its commands": "contract" in text(5) and "chain_show" in text(5),
        "the door runs version": text(6).startswith("githubmaster"),
        "a missing argument is a tool error": error(7) and "missing stack" in text(7),
        "a write is not behind the door": error(8) and "no command" in text(8),
        "bad JSON is a parse error": got.get(None, {}).get("error", {}).get("code") == -32700,
        "cut says it cut": "[cut:" in cut("x" * (CAP + 5)),
    }
    for name, ok in checks.items():
        print(f"  {'ok ' if ok else 'BAD'} {name}")
    print(f"  tools/list: {len(listed.encode('utf-8'))} bytes for {len(names)} tools")
    bad = [k for k, ok in checks.items() if not ok]
    print("GHM_MCP FAILED" if bad else "GHM_MCP OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else serve())
