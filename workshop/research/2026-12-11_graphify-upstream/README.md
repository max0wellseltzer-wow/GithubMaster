# graphify upstream: two patches for graphify (PyPI `graphifyy` 0.9.129)

Found on 2026-12-11 while testing the graph-first map (graph_map.py) on 5 real GithubMaster questions: 4 right,
1 missed. graphify is not GithubMaster's code (github.com/Graphify-Labs/graphify), so these are patches to send
upstream, not changes made here. Nothing in GithubMaster applies them.

## 1. `python-constants.patch`: Python module constants become nodes

- **Problem:** `graphify def BRIEF` found only `.claude/workflows/ramble-forge.js:55`. It missed
  `loadout/ghmGHM.py:799`, where `ghm brief`'s text is set, because the Python extractor makes nodes for functions
  and classes only.
- **Change:** `extract.py` has a new post-pass, `_extract_python_constants`, called from `extract_python` after
  the rationale pass.
  - It makes a `code` node for each module-level UPPER_CASE name: `A = 1`, `A: int = 1`, `A = B = 1`,
    `X, Y = 1, 2`.
  - Each node gets a `contains` edge from its file.
  - Lowercase names and names set inside a function, class, `if` or `try` are left out.
- **Checked:** on a fixture, `def BRIEF`, `TIMEOUT`, `A`, `B`, `X` and `Y` each give their `file:line`.
  `logger` and a function-local `LOCAL` are not found, and `def go` still works.

## 2. `callers-scope.patch`: the rg cross-check stops listing other functions' callers

- **Problem:** `graphify callers obsidian_inbox.py:changed` gave the right caller (`reply()`, line 86). Then it
  listed 26 "graph-miss" lines (3,847 bytes): every other file's own `changed()`, and a docstring.
- **Change:** `terse.py`, `cmd_callers`. When other definitions share the name, a miss counts only in the
  target's own file or a file that imports it (new `_importer_files`, from the graph's import edges). The rest
  are counted on one line, not listed.
- **Checked:**
  - The same question now prints 3 lines (about 220 bytes).
  - On a fixture with two `run()`s, `callers a.py:run` lists `c.py` (which imports a.py). It counts `d.py`
    (which imports b.py) as "1 more".
  - A name defined once (`strip_old`, `user_settings`) prints exactly as before.

## How to try them

Copy the package aside, apply a patch, and run graphify from the copy:

    cp -r <uv tools>/graphifyy/lib/python3.13/site-packages/graphify <dir>/graphify
    patch -d <dir> -p1 < python-constants.patch     # and/or callers-scope.patch
    PYTHONPATH=<dir> <uv tools>/graphifyy/bin/python -m graphify update . --force

Sending them upstream (an issue or a pull request on Graphify-Labs/graphify) is Max's call: it is outside
this repo.
