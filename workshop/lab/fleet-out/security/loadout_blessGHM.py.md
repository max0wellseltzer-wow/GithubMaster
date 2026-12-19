# Security review: loadout/blessGHM.py

**Summary:** I found no shell injection, `eval`/`exec`, unsafe deserialisation or hard-coded secrets. There is one real issue: in report mode, without `--apply`, the script runs a Python file taken from the target repo (Finding 1). Three smaller issues relate to following symlinks when writing and to a crash on bad input.

## Findings

### 1. Running the script on a repo runs code from that repo, even in report mode. Severity: Medium (High if pointed at an untrusted checkout)
- **Where:** loadout/blessGHM.py:80-81. `bill_right` builds `repo / "loadout/kits/limit/budget/budget.bill/install.py"` and runs it with `subprocess.run([sys.executable, "-B", str(bill), "--selftest"], ...)`.
- **How it is reached:** `report()` (line 128) calls every `held` check. The `meter.right` blessing at line 123 uses `bill_right` as its check. `report()` runs on every call (line 176) and also inside `apply()` (line 133). `repo` is the first non-flag command-line argument (line 173). So `python loadout/blessGHM.py /some/clone` runs `/some/clone/loadout/.../install.py` with the user's own permissions. The `--apply` flag is not needed.
- **Shell injection:** none. The arguments are passed as a list and `shell=` is not set.
- **Fix:** check against the bill script next to this file, `G / "kits/limit/budget/budget.bill/install.py"`, not the one inside `repo`. If checking the target repo's copy is the point, add a timeout and require an explicit opt-in such as `--run-target-selftests`. Then the read-only report does not run foreign code.

### 2. `--apply` overwrites hook files that run, and can write through symlinks. Severity: Low–Medium
- **Where:** loadout/blessGHM.py:62-71, wired in at line 118 (`fresh_copies`).
- **How it is reached:** `--apply` → `apply()` → `fresh_copies(repo)` → `shutil.copyfile(src, copy)` (line 71).
  - `copy` comes from `(repo / ".claude/hooks").glob("*.py")` (line 62). If that entry is a symlink, `copyfile` follows it and writes `src`'s contents to the symlink's target. That target can be outside the workspace.
  - `src` comes from `(repo / "loadout").rglob(copy.name)` (line 63). A symlinked `src` means content from outside the repo gets copied into `.claude/hooks/`, which Claude Code runs as hooks.
- **Fix:** skip any `copy` or `src` where `is_symlink()` is true. Also check that `copy.resolve()` and `src.resolve()` stay inside `repo.resolve()` before copying. Use `shutil.copyfile(..., follow_symlinks=False)` as well; it only covers `src`, so the explicit checks are still needed.
- **NOT CHECKED:** whether `Path.rglob` follows symlinked directories in the Python version this runs on.

### 3. `rule.lean` apply writes through a possible symlink. Severity: Low
- **Where:** loadout/blessGHM.py:99. It runs `mkdir(parents=True)` on `repo/.claude/rules` and then `write_text(LEAN + "\n")` to `lean.md`.
- **How it is reached:** `--apply` when `.claude/rules/lean.md` is not a regular file (the check at line 98 uses `is_file()`). If `.claude/rules` is a symlinked directory, the write lands wherever it points. The content is fixed (`LEAN`), so the risk is clobbering a file, not injecting code.
- **Fix:** refuse to write if any part of the path is a symlink or resolves outside `repo`.

### 4. Bad env values crash the report. Severity: Low (robustness)
- **Where:** loadout/blessGHM.py:111-112. `int(envs(r).get("BASH_MAX_OUTPUT_LENGTH", "12000"))` and the same for `CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS`.
- **How it is reached:** a target repo whose `.claude/settings.json` sets either value to a non-integer string raises `ValueError` during `report()`. That kills both report and apply.
- **Fix:** wrap the conversion in `try`/`except (TypeError, ValueError)` and count a bad value as not held.

## What I checked and found clean
- **`eval`/`exec`/`pickle`/`yaml`:** none are used. Settings are parsed only with `json.loads` (line 39), which is safe.
- **Shell:** the only subprocess call is line 81. It passes a list, not a shell string.
- **Import path:** `sys.path` additions (lines 26, 29-30) come from `G`, the script's own folder, not from `repo`. The target repo cannot plant modules for these imports.
- **Secrets:** none in the code. The output (lines 175-180) prints only blessing names, descriptions and receipt strings, never env values. `"GHM_OWNER": "Max"` (line 148) is selftest data written to a `TemporaryDirectory`.
- **Selftest:** writes go only under `tempfile.TemporaryDirectory()` (lines 143-151).
- **Repo argument:** user-supplied (line 173) and not limited to any root. Since it comes from the person running the tool, it is not a traversal from untrusted input. Findings 1 and 2 are what make an untrusted target dangerous.
- **Other writes from this file:** `drop_env` (lines 52-56) writes only `repo/.claude/settings.json` through `settings_merge.save`.

## NOT CHECKED
- `settings_merge.save` / `merge` / `env` (lines 56, 88, 91, 95). I did not read how they write; they may have the same symlink or atomic-write issues.
- `dupes_hooks.twins` / `dupes_hooks.fix` (line 115). This is the code that touches `settings.local.json`, according to the docstring at line 14.
- `lean_p.LEAN` content (line 31).
- The contents of `budget.bill/install.py` (Finding 1).
