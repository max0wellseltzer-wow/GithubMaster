# Plugins: pieces as Claude Code plugins

Each folder here is one plugin. Its hooks run the pieces' own files in place, so nothing is copied twice.

| Path | What | Edited by |
|---|---|---|
| `pluginGHM.py` | the builder: `build`, `check`, `export <plugin> <folder>`, `from-stack <stack>`, `smoke [plugin]`, `--selftest` | hand |
| `run.sh` | every hook's launcher: finds a Python 3.9+ on Windows, macOS, Linux; `--check` at start | hand |
| `<plugin>/pieces.txt` | the pieces the plugin carries, one per line, as a stack names them | hand |
| `<plugin>/skills.txt` | optional: `.claude/skills/<name>` per line (each ~50 tokens a session) | hand |
| `<plugin>/mcp.json` | optional: `{"mcpServers": ...}` the plugin registers, named from `${CLAUDE_PLUGIN_ROOT}`; `build` writes them into its marketplace entry (ghm-lean: the `ghm` server, `apps/mcp/ghm_mcp.py`) | hand |
| `<plugin>/hooks.json` | the plugin's hooks | `build` only |
| `<plugin>/public/` | LICENSE and icon.png for the public copy (ghm-lean's are shared by all four). `public/README.md` is written by `pluginGHM.py build` from the pieces: do not edit it by hand | hand, README built |
| `../../.claude-plugin/marketplace.json` | this repo as a marketplace; the ghm-* entries | `build` only |

| Plugin | What |
|---|---|
| `ghm-lean` | savers and the orbit checks |
| `ghm-guard` | guards, limits, the way back |
| `ghm-find` | no search paid twice |
| `ghm-guide` | goal, time box, picked up where left |

Rules:
1. A piece is in one plugin only. `build` stops on a piece listed twice.
2. A piece is kept only when its installer adds hooks and nothing else; `build` prints each one left out, and why.
3. After editing a `pieces.txt` or an installer a plugin uses: `python -B loadout/plugins/pluginGHM.py build`.
   `check` exits 1 until then. The `plugins.drift` hook says so after the edit.
4. A new plugin: make `<name>/pieces.txt`, add its line to `ABOUT` and `KEYWORDS` in `pluginGHM.py`, run `build`.
   Or from a stack: `python -B loadout/plugins/pluginGHM.py from-stack <stack> [--name <plugin>] [--plan]`. It writes
   `ghm-<stack>/pieces.txt` (the pieces kept; each left out as a `# left out:` line with its reason: deny rules, env,
   files written, a hook run by this PC's own path, a piece another plugin carries) and builds that plugin. `--plan`
   prints the same and writes nothing. Its `# About:` line stands in for `ABOUT`.
5. Nothing at the repo root that a plugin loads by itself: a server in `.mcp.json`, `agents/`, `commands/`, `skills/`,
   and the rest of `AUTOLOADED` in `pluginGHM.py`. Every plugin's root is this repo, so Claude Code would load it into
   all of them, whatever their entries say (seen 2026-12-03). `build` and `check` refuse while one is there.
6. Deleting a plugin's folder and running `build` takes its entry out of `marketplace.json`.
7. After a build, `python -B loadout/plugins/pluginGHM.py smoke` runs every hook as Claude Code runs a plugin's
   (from here, for a fresh sandbox repo) and fails on a crash or on a file written in GithubMaster instead of the
   sandbox. A selftest runs where its script lies and cannot see that. About 7 seconds. Each tool event is sent
   once per tool the hook's matcher names, on a real file; stdout that starts like JSON must parse and name its own
   event; a hook over 1 s is named. `--export` runs each fresh public copy instead (a file the export left out shows
   as a crash); `--native` builds the C++ program first, as a session start does, so its hooks run native.
8. Project threads (Claude Code Projects) run no repo hooks, but load the plugins of the owner's claude.ai account.
   `python -B loadout/plugins/pluginGHM.py threads <file.zip>` writes `ghm-threads` (`trim.pointer` only) for
   Add > Upload plugin at claude.ai/customize/plugins. The four plugins above cannot go there: their root is this
   repo, and an account plugin holds at most 5,000 files. Not together with ghm-lean, which carries the same piece.
