# Assay

Every file in a repository has kept some things true at every version: a log never lost a line, an id never
repeated, a config always parsed. Git remembers every version. Assay reads them all, learns each file's own laws,
and says in plain words, at the commit, when one breaks. No setup, no model, Python standard library only.

Moved here from the archived Autotrade repo (`brain/assay/`) on 2026-11-13, with its five commits of history.

| folder | what is in it |
|---|---|
| `assay/` | The code, its tests, `PREREG.md`, `EVIDENCE.md` and the full `README.md` (commands, findings, what was thrown out) |
| `results/autotrade/` | Assay's report on the Autotrade repo, mined at Autotrade commit `e3ecd6e3`: `ASSAY.md`, `laws.json`, `breaks.tsv`, ... |
| `plugins/assay/` | The Claude Code plugin, built by `assay/pack.py`; do not edit the copies |
| `skills/assay-laws/` | The skill that tells a session when to ask Assay |
| `docs/handoffs/` | Session handoffs; the newest says what is owed |

Run it from inside the repo you want guarded (results go to that repo's `.assay/`), or name both:

```
python -I -B C:/assay/assay/assay.py run   --repo C:/Autotrade --out C:/assay/results/autotrade
python -I -B C:/assay/assay/assay.py check --repo C:/Autotrade --out C:/assay/results/autotrade --brief
python -I -B assay/test_assay.py           # prints ASSAY TESTS PASS
```

After any change to the code, run `python -I -B assay/pack.py`, or the tests fail on a stale plugin.
`EVIDENCE.md` and `CRUCIBLE_DATA.md` were made with Autotrade as the home repo; to remake them set
`ASSAY_HOME=C:/Autotrade` (see `assay/evidence.py`).

## Tools around the repo
- **Obsidian**: open this folder as a vault (Open folder as vault → `C:\assay`). New notes start from
  `docs/templates/` (Ctrl+P → "Templates: Insert template"). Plugins: Dataview, Obsidian Git.
- **graphify**: `graphify update .` rebuilds the code graph (free, no LLM); a git hook does it after every
  commit. Claude sessions get the graph as MCP tools (`query_graph`, `get_neighbors`, ...) from `.mcp.json`.
  Ask the graph before opening many files. `graphify-out/` is never committed.
- Set up by `repo-kit/setup_repo.py` in the brain repo; re-run it rather than editing these by hand.

- `memory/`: added by memory.base; that piece's docstring in GithubMaster says what it is.
