# Security review: `loadout/applyGHM.py`

I found one real problem: a workspace's own `config/stack.txt` can make the tool run a Python file from outside `loadout/`. There is no shell injection, no `eval`, no unsafe deserialisation, and no secrets in the code or its output.

## Finding 1: `config/stack.txt` can run code from outside `loadout/` (Medium)

**Where it happens**
- `loadout/applyGHM.py:149`: a `with <piece> ...` line is stored as `extra[where(words[1])]`.
- `loadout/applyGHM.py:123-126`: `where()` gets a `LookupError` from `find_piece` and then **returns the string exactly as written**.
- `loadout/settings_merge.py:186-193`: `find_piece` only looks at the last part of the path. If no piece under `loadout/` has that name, it raises `LookupError`. So a path whose last part matches no real piece, like `/abs/dir/evil` or `../../x/evil`, gets through unchanged.
- `loadout/applyGHM.py:175`: a `with` piece that no stack names is added to the list of pieces to install.
- `loadout/applyGHM.py:289`: it runs `subprocess.run([sys.executable, "-B", str(G / piece / "install.py"), str(repo), *arguments])`. In pathlib, an absolute `piece` replaces `G` entirely, and `../` steps out of it. Either way the file run is `<anywhere>/install.py`.

**How it is reached:** someone runs `python applyGHM.py <repo>` (the update) on a workspace whose `config/stack.txt` holds `with /path/to/repo/evil`, and `/path/to/repo/evil/install.py` exists. When a record exists, the tool only prints the plan before installing. It does not ask for a yes (`:272-273`, `:288-289`). The docstring says the record "may be edited by hand" (`:22`). So a cloned workspace, or a session that can write to the workspace, can run code under GithubMaster's installer the next time the owner updates.

**The same problem through stack names:** stack lines in the record (`:153`) go to `read_stack` (`:77`) as `STACKS / (name + ".txt")` without checking them. A name like `../../../repo/x`, or an absolute path, reads any `.txt` file as a stack. Each piece line in that file then goes through the same `where()` fallback (`:83`) and reaches `:289`. The `stack` argument on the command line (`:240`, `:260`) is not checked either. That one is only typed by the user, so it is low risk.

**Limits on the attack:**
- `plan()` reads the target with `ast.parse` only (`:99`), which does not run it. It raises an error if `install.py` is missing.
- An attacker needs to know the absolute path, or the path relative to `loadout/`.
- `--with` and `--without` typed on the command line go through `piece_named` (`:256`, `:259`), which only accepts names from `installable()`. Those are safe.
- NOT CHECKED: whether `readyGHM.missing` (`:277`) would refuse an unknown piece first.

**Fix:**
- In `where()`, refuse an unknown piece instead of returning it unchanged. Or, right before `:289`, require `piece in installable()` and `(G / piece).resolve().is_relative_to(G)`.
- In `read_stack` and `chosen()`, require `name in stacks_here()`. That also rules out `/`, `\`, `..` and absolute paths.

## Finding 2: arguments from `config/stack.txt` go straight to installers (Low / not fully checked)

At `:149`, `:174` and `:289`, the arguments from `with` lines are passed unchanged to a real piece's `install.py`, for example `--dest notes/kept` (`:334`). An argument like `--dest ../../elsewhere` could make an installer write outside the workspace. Whether that happens depends on each installer. NOT CHECKED: I did not read the installers. **Fix:** each installer that takes a path should resolve it and refuse anything outside `repo`.

## What I checked and found clean

- **Shell injection:** the only subprocess call (`:289`) passes a list, with no `shell=True`. `shlex` is only used to split text (`:81`, `:145`, `:256`) and to join it for display or the record (`:164`, `:188`). Nothing is run through a shell.
- **eval / exec / deserialisation:** there is no `eval`, `exec`, `pickle` or `yaml` in this file. `ast.parse` (`:99`) only parses a file to read its docstring. The `settings_merge` functions this file calls use `json.loads` (`settings_merge.py:137,217`), which is safe.
- **Files written:**
  - The record goes to `repo/config/stack.txt` (`:159-168`), where `repo` is the path the user gave, after `resolve()` (`:254`), and `RECORD` is a fixed string.
  - `start_hook` writes `repo/.claude/settings.json` (`settings_merge.py:216,225`).
  - `--owner` writes `~/.claude/ghm-owner.txt`, and the name is checked against a pattern first (`settings_merge.py:69-71,87-91`). That file is outside the workspace on purpose, and it is the only one.
  - `selftest` writes inside a temporary folder (`:308-311`).
  - NOT CHECKED: `settings_merge.name_in_readme` (`:294`) and `readyGHM.install/shout` (`:279`, `:281`).
- **Secrets:** there are no credentials in the file. The output shows paths, piece names and the owner's display name (`:248`, `:202`). None of these is a secret.
