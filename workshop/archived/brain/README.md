# brain

Max's session memory and the experiments around it, moved out of the archived `Autotrade` repo on 2026-11-13.
Trading code lives in [autotrade.2](https://github.com/max0wellseltzer-wow/autotrade.2); this repo is the memory that
serves every project.

## Start here
1. `CLAUDE.md` — the limits that bind.
2. `brain/CLAUDE.md` — every brain tool and the command for each.
3. `brain/CONTEXT.md` — now and next.
4. The newest file in `brain/handoffs/`.

## Layout
| folder | holds |
|---|---|
| `brain/` | the main brain: tools (`*.py`), `_me/` (Max), `handoffs/`, `ideas/`, `library/`, `assay/`, `_archive/` |
| `brain_1/` … `brain_9/` | the nine child brains (witness, forgetting, doubting, reflex, parasite, liar, bookmaker, quorum, hollow) |

Where things are: Assay is `brain/assay/`. The primordial soup is `brain/ideas/2026-11-01_primordial-soup/`; its killed
run is `brain/_archive/2026-11-02_soup-killed/`.

Copied byte for byte from `Autotrade` main at `fd2e419e` (tracked files only, as they stood on the PC). The layout is
kept exactly because the tools find each other as `brain/...` and `brain_N/` under the repo root; tidy it later
only together with those paths. One change: a partial GitHub token in
`brain/handoffs/2026-11-05_URGENT_gh_token_clobbered.md` was redacted.

Links in the notes to `../DECISIONS.md`, `../plans/` and other old-repo files point into the archived repo
`max0wellseltzer-wow/Autotrade`, not here.

## Tools around the repo
- **Obsidian**: open this folder as a vault (Open folder as vault → `C:\brain`). New notes start from
  `templates/` (Ctrl+P → "Templates: Insert template"). Plugins: Dataview, Obsidian Git.
- **graphify**: `graphify update .` rebuilds the code graph (free, no LLM); a git hook does it after every
  commit. Claude sessions get the graph as MCP tools (`query_graph`, `get_neighbors`, ...) from `.mcp.json`.
  Ask the graph before opening many files. `graphify-out/` is never committed.
- Set up by `repo-kit` v2 (now `C:/GithubMaster/presets/archived/repo-kit-v2/`); the current preset is
  `C:/GithubMaster/presets/in-use/repo-kit/setup_repo.py`. Re-run it rather than editing these by hand.
