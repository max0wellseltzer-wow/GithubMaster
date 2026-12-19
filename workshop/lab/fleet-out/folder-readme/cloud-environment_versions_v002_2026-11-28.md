There is no README in this folder yet (`cloud-environment/versions/v002_2026-11-28/README.md` does not exist), so below is a full draft rather than a diff.

Before using it, note that the repo's own pages describe a different setup script from the one saved here. The root `README.md:46` and `loadout/cloudGHM.py:7-9` say the environment's setup script is now one line that runs `loadout/cloudGHM.py`. v002 is still the 23-line script. I looked only for `v003_2026-11-29` and it does not exist; any other newer folder is **NOT CHECKED**. The README below says this so nobody pastes v002 thinking it is current.

---

```markdown
# v002 (2026-11-28): Claude cloud environment "GithubMaster research"

A frozen copy of the cloud environment as it was set on 2026-11-28. It is the second version.
Never edit this folder (cloud-environment/README.md:21). To change the environment, copy the newest
version folder, edit the copy and number it one higher.

What changed from v001 (cloud-environment/CHANGELOG.md:8):
- The setup script's graphify.cloud path was fixed: `kits/graphify/` → `kits/find/graphify/`.
- The hooksPath, chmod and exclude lines were made unable to fail, and the script now ends with `exit 0`.
- Seven Hugging Face hosts were found in the network list. This session did not add them.

The reason for the change: the old path made the script's last line fail. So every session's setup
failed, and graphify's MCP server was not wired.

## Files

| File | For |
|---|---|
| `setup-script.sh` | the environment's setup script, copied exactly. It runs as root in a fresh container before Claude starts |
| `network.md` | network access is limited; package registries and MCP hosts are allowed; no network secrets; 34 allowed hosts |
| `variables.md` | the names of the 9 environment variables. Values were not recorded (the tool returns names only) |
| `README.md` | this page |

## What setup-script.sh does, in order

Each step ends in `|| true`, and the script ends with `exit 0`, so a failing step never stops a session from starting.

1. Puts `/root/.local/bin` and `/root/.cargo/bin` on PATH.
2. Installs graphify with its MCP extra (`uv tool install --force 'graphifyy[mcp]'`). Installs rtk with cargo, only if it is missing.
3. Installs the third-party `caveman@caveman` plugin, then switches it off at user level.
4. In the `GithubMaster` clone:
   - sets `core.hooksPath .githooks`
   - makes the hooks runnable and sets `core.fileMode false`
   - adds `graphify-out/`, `__pycache__/` and `.claude/worktrees/` to `.git/info/exclude`
5. Picks a preset: `lean-talk` if `loadout/presets/use/lean-talk.json` exists, otherwise `lean-long`.
6. Applies that preset with `--local` to the GithubMaster clone and to the folder that holds the repos.
   Marks `.claude/preset.md` skip-worktree.
7. Runs `loadout/kits/find/graphify/graphify.cloud/install.py . --build`. This registers graphify's MCP
   server for each repo and builds any graph that is missing.

## How to run it / put it back

You do not run this folder from a terminal. To make the live environment match v002:

1. Go to claude.ai → Code → environment "GithubMaster research" → settings.
2. Paste in `setup-script.sh`, the hosts in `network.md` and the variable names in `variables.md`.
   Re-enter the variable values by hand; they are not stored here.
3. Save.
4. Record the undo as a new version folder and add a line to `CHANGELOG.md`.

These steps come from cloud-environment/README.md:27-32.

## What it depends on (in the GithubMaster checkout)

- `loadout/presets/presetGHM.py`: `apply <preset> <repo> --local`
- `loadout/presets/use/lean-long.json` (the fallback preset). `use/lean-talk.json` is no longer there; see below
- `loadout/kits/find/graphify/graphify.cloud/install.py`
- `.githooks/` (whether the folder exists: NOT CHECKED)
- From the network: `uv`, `cargo`, the `claude` CLI, `github.com/rtk-ai/rtk` and the `JuliusBrussee/caveman` marketplace

## What depends on it

- `cloud-environment/CHANGELOG.md` row v002
- Whatever version comes after this one, which starts as a copy of this folder (rule 2)
- Undoing a bad environment change back to this version

## Known stale points (do not fix here: make a new version)

- The repo no longer describes this script as the live one. `loadout/cloudGHM.py:7-9` and the root
  `README.md:46` say the setup script is one line that runs `loadout/cloudGHM.py`. No version folder
  records that one-line script yet. (Only `v003_2026-11-29` was checked.)
- `loadout/presets/use/lean-talk.json` does not exist; the root README.md:177 says lean-talk was archived on 2026-11-29.
  So step 5 always picks `lean-long`, and the comments in setup-script.sh:15 and :18 that name lean-talk are out of date.
- The exclude line (setup-script.sh:14) appends the same lines again on every run (loadout/cloudGHM.py:22).
- `install/cloud-setup.sh` is a different, generic setup path (install/README.md:27-35). This script does not use it.
```

---

**Sources I read:**
- `setup-script.sh:1-25`, `network.md:1-43` and `variables.md:1-15` in this folder
- `cloud-environment/README.md:1-32` and `cloud-environment/CHANGELOG.md:7-8`
- `v001_2026-11-28/setup-script.sh:10-23`, which has the same steps without `|| true` on the git lines and uses the old path on line 23
- `loadout/cloudGHM.py:1-25`
- `install/README.md`
- Root `README.md`, lines 1-222 of 382

**Missing files I confirmed:** `loadout/presets/use/lean-talk.json` and `loadout/presets/archive/lean-talk.json`.

**Present files I confirmed:** `loadout/presets/use/lean-long.json`, `graphify.cloud/install.py` and `presetGHM.py`.

**NOT CHECKED:**
- the rest of the root README (lines 223-382)
- whether a version folder newer than v002 exists under a name other than `v003_2026-11-29`
- whether `.githooks/` exists
- where `lean-talk.json` now lives
