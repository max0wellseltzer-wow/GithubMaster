# herdr-core and graphify: what is there to build on (2026-11-18)

herdr.dev was not reachable from that session; everything on herdr is from its GitHub repo.

## herdr-core (`hc`)
- Repo github.com/herdrdev/herdr-core, Apache-2.0, 0.1.21 (2026-11-12). The older TUI `herdr` (ogulcancelik/herdr) is a different product.
- **Templates**: `%APPDATA%\herdr-core\templates\<name>.md`; header of plain `key: value` lines (`command`, `description`, `ready`, `submit`, `stop`, `paste_gap_ms`); the body is the agent's opening text. docs/templates.md
- **`hc run`**: `--name --cwd --on --label K=V --parent --no-parent --no-notify --outlive-parent --rm --keep --bg --timeout --json`. docs/commands.md
- **Parent and child**: a terminal started inside an hc terminal is its child and ends with it unless `--outlive-parent`.
- **Status**: only what the program reports (idle, working, done, blocked, error). Core never reads the screen for it.
- **Events**: `hc events [--terminal|--children-of|--label|--doc]`, one JSON line each. schema/README.md
- **Config**: `%APPDATA%\herdr-core\config.toml`.
- Not confirmed: `keys.json`, the mod and panel system, the document verbs.

### Unused so far, and cheap
- `hc wait --children all|any` and `hc events --children-of` instead of reading terminals in a loop.
- `hc read --lines N`; `hc file read --offset --limit`.
- `--label` as an index (`hc ls --label`). `--no-notify`. `--rm` for throwaway helpers.

### Windows
- x86_64 only. Templates and quoted commands need `sh` on PATH (Git for Windows).
- Closing a terminal ends everything it started.
- With no status report in 30 s a template's first message may not be sent.

## graphify
- Repo github.com/Graphify-Labs/graphify, Apache-2.0 / MIT. PyPI `graphifyy` 0.9.112.
- **graph.json**: `nodes`, `links`, `directed`, `multigraph`, `graph{schema_version, graphify_version}`, `hyperedges`, `built_at_commit`.
  Node: `id`, `label`, `community`, `community_name`, `norm_label`, `file_type`, `source_file`, `source_location`.
  Link: `source`, `target`, `relation`, `confidence` (EXTRACTED / INFERRED / AMBIGUOUS), `confidence_score`.
- **Communities**: Leiden, or Louvain without the extra. One flat level: no hierarchy, no nested summaries.
- **CLI**: `update .`, `extract`, `label`, `query "<q>" --budget N --depth N` (default 2000 / 2), `path A B`, `explain`, `section`, `merge-graphs`, `watch`, `cluster-only`.
- **MCP tools** (11): `query_graph` (token_budget), `get_node`, `get_section` (max_chars), `get_neighbors` (token_budget), `get_community`, `god_nodes`, `graph_stats`, `shortest_path`, three for pull requests.
- **Token claims**: "80% fewer" is the cloud product's. BENCHMARKS.md says packing a whole repo is "roughly 20x the tokens". No method given.

### Unused so far, and cheap
- `token_budget` on the three query tools. `get_section` for one heading instead of a file.
- `explain` and `path` instead of chains of grep.

### Windows
- Open issue 4563: the hook's `python3` probe starts the Microsoft Store redirector.
- Open issue 5145: C++ reconciliation fails when cache and source are on different drives.

## Seen in this session, not in the report
On the `brain` repo (6,464 files) graphify 0.9.112 took 90 s and wrote a 53 MB graph.json, a 1.1 MB
GRAPH_REPORT.md, and 5,780 communities, most of them unlabelled and named after a hub (`sys`, a file name).
`graphify query "lint_note" --budget 2000` printed 21,136 bytes.
