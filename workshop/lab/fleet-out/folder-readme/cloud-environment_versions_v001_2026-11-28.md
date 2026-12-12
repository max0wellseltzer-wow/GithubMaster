No README exists here: reading `cloud-environment/versions/v001_2026-11-28/README.md` returned "File does not exist". So below is a full README, not a diff.

I can't list directories, so the file list only covers the three files that `cloud-environment/README.md:13-15` says every version folder holds. I opened all three. Whether the folder holds any other files is **NOT CHECKED**.

---

```markdown
# v001_2026-11-28: the cloud environment as first found

The first saved copy of the Claude cloud environment "GithubMaster research", copied exactly as it was
on 2026-11-28 with nothing changed (`../../CHANGELOG.md`, row v001). This is not the current environment:
v002 (same date) replaced it. Keep this folder as it is. It is how you undo back to the first state.
Never edit it (`../../README.md`, rule 1).

## Files

| File | What it is for |
|---|---|
| `setup-script.sh` | the environment's setup script as it was: installs graphify and rtk, installs caveman and switches it off, sets up GithubMaster's git hooks and excludes, applies a preset, registers graphify's MCP server |
| `network.md` | network access: limited, package registries and MCP hosts allowed, no network secrets, 27 allowed hosts |
| `variables.md` | names of the 9 environment variables (no values: the tool that reads the environment does not return them) |

## How to run it

You don't run it from here. To put this version back:
claude.ai → Code → environment "GithubMaster research" → settings. Paste in `setup-script.sh`, the hosts
in `network.md` and the variable names in `variables.md`, then save. Then make a new version folder that
records the undo (`../../README.md`, "Undo a bad change").

Known faults in this version (do not restore it without fixing them):
- Line 23 looks for `loadout/kits/graphify/graphify.cloud/install.py`. The kit is now at
  `loadout/kits/find/graphify/graphify.cloud/install.py`, so graphify's MCP server is never set up
  (v002 fixed this).
- Lines 10, 12 and 14 have no `|| true`, and the script has no `exit 0` at the end, so setup can fail
  (v002 fixed this).
- Line 16 chooses `lean-talk` only if `loadout/presets/use/lean-talk.json` exists. lean-talk was archived on
  2026-11-29, so this script now always applies `lean-long`.
- The setup script is no longer the whole script. It is now one line that runs `loadout/cloudGHM.py`.

## What depends on it

- `../../CHANGELOG.md`, row v001, records this folder.
- `../v002_2026-11-28/` was copied from this folder and changed (rule 2).
- At run time the script calls `loadout/presets/presetGHM.py`, `loadout/presets/use/lean-talk.json`
  or `lean-long.json`, `.githooks/`, and the old graphify.cloud path.
```

---

**Evidence for each claim:**
- **No README; directory exists:** reading the README failed with "does not exist", and reading the folder path failed with EISDIR, so the folder is there.
- **What a version folder holds, rules, how to undo:** `cloud-environment/README.md:13-15`, `:21-24`, `:29-32`.
- **v001 copied unchanged; v002 fixes:** `cloud-environment/CHANGELOG.md:7`, `:8`.
- **Script contents:**
  - tools installed: `setup-script.sh:5-6`
  - caveman installed then switched off: `:9`
  - git hooks set without `|| true`: `:10`, `:12`, `:14`
  - preset choice: `:16-21`
  - old graphify path: `:23`
  - no `exit 0`: file ends at `:23`
- **v002's fixes:** `v002_2026-11-28/setup-script.sh:10-14`, `:23-25`.
- **graphify path:** `loadout/kits/graphify/graphify.cloud/install.py` does not exist. `loadout/kits/find/graphify/graphify.cloud/install.py:3` does.
- **Network:** `network.md:3-8`. I counted 27 host lines (`:10-36`).
- **Variables:** `variables.md:3`, `:7-15` (9 names).
- **lean-talk archived:** `README.md:177`. `loadout/presets/use/lean-talk.json` does not exist.
- **lean-long present:** `loadout/presets/use/lean-long.json:2`.
- **The script is now one line running cloudGHM:** `loadout/cloudGHM.py:7-9`. Also `README.md:46`, `:102`.
- **NOT CHECKED:** whether any code or doc other than CHANGELOG and v002 refers to this folder. I could not search the repo.
- **NOT CHECKED:** whether `cloud-environment/versions/archive/lean-talk.json` exists. I only checked `loadout/presets/archive/lean-talk.json`, which does not exist.
