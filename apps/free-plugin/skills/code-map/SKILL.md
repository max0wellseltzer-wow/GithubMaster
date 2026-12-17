---
name: code-map
description: "Maps an uploaded repo, zip or codebase into a code graph so Claude answers where something is defined, what calls it, the impact of a change, and gives an overview without reading every file."
---

# code-map

Use when the user uploads a zip or several code files and asks: where is X defined, what calls X, what breaks if X changes, what does this codebase do.

## Rule
Ask the graph before opening files. Open only line ranges (`sed -n 82,120p FILE`) the graph points to. Never cat whole files or the whole repo.

## Setup (once per chat)
1. Upload limits: 30MB per file, 20 files per chat. Tell the user to zip the repo (without node_modules, .git, venv) and upload one zip.
2. Find the upload (usually /mnt/user-data/uploads) and run:
   `python3 SKILL_DIR/scripts/map.py init /mnt/user-data/uploads/repo.zip`
   (a folder or single files copied into one folder also work). SKILL_DIR is the folder holding this SKILL.md.
3. It pip-installs graphifyy if missing (measured: about 5 to 13 s of sandbox time, 175MB venv, once per chat), then runs `graphify update` (AST only, no LLM, no API key; 289 files / 4.1MB of Python took 9 s).

## Commands (run from anywhere; the wrapper uses the work dir /tmp/code-map/work)
- `python3 SKILL_DIR/scripts/map.py overview` : most connected nodes plus report head. Start here for "what is this".
- `map.py def NAME` : file:line of the definition.
- `map.py callers NAME` / `callees NAME` : who calls it, what it calls.
- `map.py affected NAME` : what breaks if NAME changes.
- `map.py outline FILE` : symbols with line numbers, then read just the range needed.
- `map.py importers FILE`, `god-nodes`, `cycles`, `query "words" --budget 600`.
- `map.py init PATH --no-graphify` forces the offline fallback.

## Limits and caveats
- Languages with graphify: Python, JS/TS, Go, Rust, Java, C/C++, C#, Ruby, PHP, Kotlin, Scala, Swift, Lua, Zig, Elixir, Bash and more.
- Offline fallback (pip or network fails): stdlib ast, Python only; supports def, callers, callees, outline, importers, god-nodes, overview. No query, affected, cycles.
- Calls through decorators or `nx.name(...)` aliases can be missed ("graph-miss" lines list text matches). `affected` can say none for dynamic code: confirm with `grep -rn NAME`.
- Say which mode ran (the init output ends with `mode: graphify` or `mode: ast`).

## Measured cost (networkx source, 289 .py files, 4,152,923 bytes, about 1M tokens raw)
- graphify benchmark: 189.8x fewer tokens per query (about 1,622 tokens per query against 307,800 naive).
- My count: 4 answers (def, callers, outline, god-nodes) 3,949 bytes plus a query 2,273 bytes plus one 534-byte line range: about 6.8KB, roughly 600x smaller than the source.
- Each graph command runs in 0.2 to 1.3 s.

Uses graphify (Apache-2.0), https://pypi.org/project/graphifyy/
