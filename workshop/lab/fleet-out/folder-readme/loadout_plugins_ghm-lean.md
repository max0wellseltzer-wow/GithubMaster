There is no `loadout/plugins/ghm-lean/README.md` yet (reading it failed with "File does not exist"), so below is a full proposed file instead of a diff. I could not list the folder, so the file list only has files I opened by name. It may be missing some.

```markdown
# ghm-lean: savers and the orbit checks, as a Claude Code plugin

GithubMaster's savers and catches as hooks in any repo, with no install step. There is no fixed context cost:
a hook adds text only when it has something to say. The plugin's root is GithubMaster's root, so each hook
runs the piece's own file (`${CLAUDE_PLUGIN_ROOT}/loadout/...`) and nothing is copied twice.

## Files

| File | What it is for | Edited by |
|---|---|---|
| `pieces.txt` | the pieces this plugin carries, one per line, the way a stack names them | hand |
| `skills.txt` | the skills it carries: none on purpose, since each one costs about 50 tokens in every session | hand |
| `hooks.json` | the plugin's hooks, written from `pieces.txt`; each one runs through `../run.sh` | `pluginGHM.py build` only |
| `public/README.md` | the README for the public copy: one row per hook that was kept | `pluginGHM.py build` only |
| `public/LICENSE` | the MIT license; `export` uses this one for all four plugins | hand |
| `public/icon.png` | the plugin icon; `export` uses this one for all four plugins | hand |

## Pieces it carries

- **Savers:** trim.pointer, trim.predict, packet.state, compact.window, compact.base, cache.keep, tests.autotest, tests.syntax, recall.absent
- **Orbit:** watch.swallowed, watch.selfmood, claims.files, claims.tests, rescue.reflog
- **Second ring:** claims.answers, watch.silence, sweep.pycache
- **Other:** tests.flaky, sweep.hookfiles, docs.commands

`build` keeps a piece only if its installer adds hooks and nothing else. It prints each piece it leaves out and why.

## How to run

    /plugin marketplace add max0wellseltzer-wow/GithubMaster
    /plugin install ghm-lean@githubmaster

After editing `pieces.txt` or the installer of a piece listed in it, run these from the repo root:

    python -B loadout/plugins/pluginGHM.py build ghm-lean     # rewrites hooks.json, public/README.md and the marketplace entry
    python -B loadout/plugins/pluginGHM.py check ghm-lean     # writes nothing; exits 1 if build would change a file
    python -B loadout/plugins/pluginGHM.py export ghm-lean <folder outside GithubMaster>   # the standalone public copy

If a repo has a piece installed itself, it runs its own copy and this plugin's hook for that piece does nothing.
A piece can be in only one plugin, so this plugin never shares a piece with ghm-guard, ghm-find or ghm-guide.

## What depends on it

- `.claude-plugin/marketplace.json`: its `ghm-lean` entry is written from this folder by `build`.
- `pluginGHM.py export` for the other three plugins: when a plugin has no LICENSE or icon of its own, it takes them from `ghm-lean/public/`.
- `README.md` (repo root) and `loadout/plugins/README.md` both name this plugin as "savers and the orbit checks".
```

**What each line rests on:**
- The description and the root-path / nothing-copied-twice point: `loadout/plugins/pluginGHM.py:9-10,39-43`, `loadout/plugins/ghm-lean/hooks.json:2`.
- The pieces and their groups: `loadout/plugins/ghm-lean/pieces.txt:6-30`. The "kept only if" rule: `pieces.txt:2-4` and `pluginGHM.py:12-15,101-107`.
- No skills, and why: `loadout/plugins/ghm-lean/skills.txt:1-2`.
- What `build` writes (`hooks.json`, `public/README.md`, the marketplace entry): `pluginGHM.py:173-189`. Which files are edited by hand and which by `build`: `loadout/plugins/README.md:9-13`.
- Hooks run through `run.sh`, and a repo's own copy takes over: `loadout/plugins/ghm-lean/hooks.json:10`, `pluginGHM.py:125-129`.
- `public/LICENSE` exists (`loadout/plugins/ghm-lean/public/LICENSE:1`). `public/icon.png` exists (I opened it as an image).
- The other plugins using this folder's LICENSE and icon: `pluginGHM.py:350-353`.
- The commands: `pluginGHM.py:3-6` and `README.md:191-192`. Rerun after edits: `loadout/plugins/README.md:25-26`. `check` exits 1: `pluginGHM.py:407`.
- Export must go outside GithubMaster: `pluginGHM.py:309-310`.
- One plugin per piece: `pluginGHM.py:143-160`.
- The marketplace entry: `.claude-plugin/marketplace.json:26-30`.
- Where the root READMEs name it: `README.md:86,192` and `loadout/plugins/README.md:17`.

**Not checked:**
- **Other files in the folder.** I could not list it.
- **compact.window.** `public/README.md` has no row for it (`loadout/plugins/ghm-lean/public/README.md:24-42`) even though `pieces.txt:10` lists it. Either `build` left it out, or `public/README.md` is out of date. I only read `hooks.json` lines 1-40 and did not run `check`.
- **Fast mode.** `public/README.md` has no "Fast mode" section, which `pluginGHM.py:237-243` would add if any of this plugin's hooks were in `native/*.cpp`. I did not read `native/`.
