# Proposed `loadout/kits/find/graphify/graphify.base/README.md`

There is no README in this folder now. Reading `loadout/kits/find/graphify/graphify.base/README.md` returned "File does not exist", so below is a whole new file rather than a diff.

One caveat first. My tools can't list a folder, so I only know about the files I opened: `install.py`, `graph_serve.py` and `graph_fresh.py`. **Whether any other files are in this folder: NOT CHECKED.** Someone should list the folder and add any missing rows before committing this.

Something to settle before adding the file: the root README says "Each file's docstring is its documentation; there is no second page per piece" (`README.md:123`). A README here would go against that rule, so it's worth deciding whether you want one at all.

```markdown
# graphify.base

The code graph for a workspace. Hooks keep it current so nobody has to run graphify by hand, and Claude
sessions get it as MCP tools through `.mcp.json` (any other servers already in that file are kept).
It is a kit in the `find` group: "read less to find things".

## Files

| File | What it is for |
|---|---|
| `install.py` | Installs the piece in a workspace: copies both hooks, adds the `graphify` server to `.mcp.json`, adds `graphify-out/` to the ignore list, leaves archive folders out of the graph (`.graphifyignore`), stops sessions editing `.mcp.json`, then builds the graph and installs graphify's git hooks |
| `graph_fresh.py` | SessionStart hook (`.claude/hooks/graph_fresh.py`): rebuilds the graph in the background when a commit or a changed code file is newer than it. Keeps the old graph if a rebuild loses more than half its nodes, and puts graphify's git hooks back if git stopped running them |
| `graph_serve.py` | The program `.mcp.json` starts: finds the python graphify was installed with (uv's folder on Windows, Linux or macOS, or the `graphify` program on PATH) and runs `graphify.serve` on `graphify-out/graph.json` |

## Run it

    python <GithubMaster>/loadout/kits/find/graphify/graphify.base/install.py <repo> [--no-graph]

- It needs graphify (`uv tool install graphifyy[mcp]`) and a git repo. `--no-graph` writes only the config: it skips `graphify update . --force` and `graphify hook install`.
- To test the two hooks: `python graph_fresh.py --selftest` and `python graph_serve.py --selftest`. The stand-in graphify part of `graph_fresh.py`'s test runs only on POSIX systems.
- If graphify is missing, `graph_fresh.py` says "THE CODE GRAPH IS OFF" and `graph_serve.py` exits with 1. The session still starts, just without the graph tools.

## What depends on it

| Depends on it | How |
|---|---|
| `graphify.base+map` | runs this piece's `install()` first, then adds `graph_map.py`. Listed in the `full` stack, which `knowing` and `max` both pull in |
| `graphify.base+repos` | refuses to install unless `.claude/hooks/graph_fresh.py` is there. Listed in the `max` stack |
| `guards/dupes/dupes.graph` | refuses to install unless `.mcp.json` has a `graphify` server |
| `kits/find/fractal/fractal.base` | builds its cards from `graphify-out/graph.json`; without the graph it prints nothing |
| `loadout/README.md` | the programs uv and graphify are listed as needed by `graphify.*`, so `readyGHM.py` warns when they are missing |
```

## Where each claim comes from

- **What the piece does, `--no-graph`, the install steps:** `install.py:1-16`, `install.py:38-55`
- **`graph_fresh.py`:** what it does is in `graph_fresh.py:3-15`. The kept-old-graph guard is at `graph_fresh.py:138-140`. The "CODE GRAPH IS OFF" message is at `graph_fresh.py:163-164`. Its selftest is at `graph_fresh.py:233` and `graph_fresh.py:256-257`.
- **`graph_serve.py`:** how it finds python is at `graph_serve.py:19-33`. How it serves the graph is at `graph_serve.py:67-71`. Its selftest is at `graph_serve.py:65-66`.
- **What depends on it:**
  - `+map`: `graphify.base+map/install.py:27-36` and `loadout/stacks/full.txt:5`
  - `knowing` pulls in `full`: `loadout/stacks/knowing.txt:5`
  - `max` pulls in `full` and lists `+repos`: `loadout/stacks/max.txt:5,12`
  - `+repos` refusal: `graphify.base+repos/install.py:29-30`
  - `dupes.graph` refusal: `guards/dupes/dupes.graph/install.py:31-33`
  - `fractal.base`: `kits/find/fractal/fractal.base/install.py:7`
  - uv and graphify needed by `graphify.*`: `loadout/README.md:21-22`
- **Kit group "read less to find things":** `README.md:145`

## Not checked

- Whether any stack names plain `graphify.base` directly. Of the stacks, I read only `full`, `max` and `knowing`.
- Whether the presets in `loadout/presets/` or the plugins name it.
- The bench files under `workshop/bench/`.
