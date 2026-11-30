# Plugins: pieces as Claude Code plugins

Each folder here is one plugin. Its hooks run the pieces' own files in place, so nothing is copied twice.

| Path | What | Edited by |
|---|---|---|
| `pluginGHM.py` | the builder: `build`, `check`, `export <plugin> <folder>`, `--selftest` | hand |
| `run.sh` | every hook's launcher: finds a Python 3.9+ on Windows, macOS, Linux; `--check` at start | hand |
| `<plugin>/pieces.txt` | the pieces the plugin carries, one per line, as a stack names them | hand |
| `<plugin>/skills.txt` | optional: `.claude/skills/<name>` per line (each ~50 tokens a session) | hand |
| `<plugin>/hooks.json` | the plugin's hooks | `build` only |
| `<plugin>/public/` | LICENSE and icon.png for the public copy (ghm-lean's are shared by all four). `public/README.md` is written by `pluginGHM.py build` from the pieces: do not edit it by hand | hand, README built |
| `../../.claude-plugin/marketplace.json` | this repo as a marketplace; the ghm-* entries | `build` only |

| Plugin | What |
|---|---|
| `ghm-lean` | savers and the orbit checks |
| `ghm-guard` | guards, limits, the way back |
| `ghm-find` | no reread or search paid twice |
| `ghm-guide` | goal, time box, picked up where left |

Rules:
1. A piece is in one plugin only. `build` stops on a piece listed twice.
2. A piece is kept only when its installer adds hooks and nothing else; `build` prints each one left out, and why.
3. After editing a `pieces.txt` or an installer a plugin uses: `python -B loadout/plugins/pluginGHM.py build`.
   `check` exits 1 until then. The `plugins.drift` hook says so after the edit.
4. A new plugin: make `<name>/pieces.txt`, add its line to `ABOUT` and `KEYWORDS` in `pluginGHM.py`, run `build`.
