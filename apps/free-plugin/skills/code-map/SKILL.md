---
name: code-map
description: "Maps an uploaded repo, zip or notes folder so questions are answered without reading every file."
---

# code-map

Use when the user uploads a zip, a repo, code files or notes/docs and asks: where is X defined, what calls X, what breaks if X changes, what does this codebase do, map my files, where did I write about X.

## Rule
Size first: if the upload is small (under about 40 files and 300 KB of text), just read the needed files; the map costs more than it saves there (measured: on a mid-size repo plain reading was as correct at half the cost). For bigger uploads, run map.py init first, before reading any file; answer from the graph; open only line ranges (`sed -n 82,120p FILE`) the graph points to. Never cat whole files or the whole repo.

## Setup (once per chat)
1. Limits: 30MB per file, 20 files per chat. Ask the user to zip the folder (no node_modules, .git, venv) and upload one zip.
2. Run: `python3 SKILL_DIR/scripts/map.py init /mnt/user-data/uploads/repo.zip` (SKILL_DIR holds this SKILL.md; a folder also works).
3. It pip-installs graphifyy if missing (about 5 to 13 s, once per chat), then `graphify update` (AST and Markdown headings, no LLM, no API key; 289 py files took 5 to 9 s).

## Later uploads in the same chat
`map.py add FILE_OR_ZIP` copies or unzips into the same work dir and re-runs update (fast on small sets).

## Commands (work dir /tmp/code-map/work; `--work DIR` overrides)
- `overview` : most connected nodes plus report head. Start here.
- `def NAME`, `callers NAME`, `callees NAME`, `affected NAME`.
- `outline FILE` : symbols or headings with line numbers, then read just that range.
- `section "Heading"` : prints the text under a Markdown heading with file:line. Use for notes.
- `query "words" --budget 300` : walks the graph; matches names and headings, not body text. For body text use `grep -rn WORD /tmp/code-map/work`.
- `importers FILE`, `god-nodes`, `cycles`.
- `init PATH --no-graphify` forces the offline fallback.

## Notes and docs
- .md files: each heading is a node. graphify skips .txt, so map.py makes .md copies in work/cm_txt/ (heading-like lines such as underlined, ALL CAPS or "1. Title" become headings and keep line numbers; otherwise ~80-line chunks named `file.txt#partN`). Read the original .txt with the line numbers shown.
- Fallback (no pip) also indexes headings: `section NAME`, `outline`, `query`.

## Reuse across chats (sandbox starts empty)
- `map.py save [OUT.zip]` writes one bundle (graph.json plus sha1 manifest, no source). Default /tmp/code-map/graph-bundle.zip. Measured on networkx (289 files): 290,940 bytes, graph.json 4.2MB.
- Next chat: `map.py init code.zip --graph bundle.zip`. If no file sha1 changed the graph is reused (0.1 s against 5.4 s fresh); if some changed it re-runs update (about 6 s, no gain).
- `map.py init --graph bundle.zip` alone (no source): def, callers, outline answer from graph.json; opening line ranges needs the source uploaded too.
- At the end of a long session with an uploaded project, offer once: download the graph bundle (or put it in a Project) to skip the rebuild next chat.

## Reading order and hygiene
- Rank files by how many others import them (`importers FILE`, `god-nodes`) and read the most-imported first. Keep an index as fixed-size cards (path, what it holds, what it imports) so every file costs the same to scan. Reads were 76.1% of an agent's tokens in arXiv 2601.16746; the map exists to cut them.
- Leave dependency, venv, cache, minified and archive folders out of the zip.
- Twin code (`_v2`, `_new`, same body) may be deliberate: a same-body pair can be two real functions that happen to match. Report it; do not merge it unasked.
- Before writing new code in someone's repo, sample 3 to 5 files and match their style (naming, error handling, imports).

## Caveats
- graphify languages: Python, JS/TS, Go, Rust, Java, C/C++, C#, Ruby, PHP, Kotlin, Scala, Swift, Lua, Zig, Elixir, Bash and more.
- Fallback is stdlib ast (Python only) plus Markdown headings: def, callers, callees, outline, importers, god-nodes, overview, section, query. No affected, cycles.
- Calls through decorators or aliases can be missed; confirm "none" with `grep -rn NAME`.
- Say which mode ran (init ends with `mode: graphify` or `mode: ast`).

Uses graphify (Apache-2.0), https://pypi.org/project/graphifyy/
