The README already exists, so below is a diff against it. Most of it still matches the code. I found three stale lines and two missing facts:

- **Guard's parity cases are not in a `cases_*.py` file.** The README says each plugin's cases live in `cases_<plugin>.py` (`README.md:17`, `README.md:35`). ghm-guard's cases are in `parity.py` itself (`parity.py:7`, `parity.py:118-175`, `parity.py:279`). `loadout/plugins/native/cases_guard.py` does not exist; only `cases_find.py` and `cases_guide.py` do.
- **`current` is in the wrong folder in the README.** `README.md:23` says the build writes `current` inside `native/<hash>/`. `run.sh` actually writes it one level up, at `$STORE/current`, where `STORE=${CLAUDE_PLUGIN_DATA:-~/.cache/ghm}/native` (`run.sh:27`, `run.sh:65`).
- **`parity.py` picks its compiler differently from `run.sh`.** It tries `CXX`, then `g++`, then `clang++` (it does not try `c++`), and exits if it finds none (`parity.py:212-214`). `run.sh` also tries `c++` (`run.sh:45`). The README doesn't say this.
- **Missing: the background build is checked by running `mainpush_refuse`** (`run.sh:61`). If that hook is ever removed from `guard.cpp`, the build is thrown away and every hook falls back to Python.
- **Missing: what depends on this folder.** `run.sh` uses the whole folder (`run.sh:11-16`, `42-67`, `94-108`). `parity.py --exe` is described as "CI builds it first" (`parity.py:4`); I did not find or read the CI workflow (NOT CHECKED).

```diff
--- a/loadout/plugins/native/README.md
+++ b/loadout/plugins/native/README.md
@@ -14,15 +14,16 @@
 | `find.cpp` | ghm-find's hooks but read_outline (it reads .py files with Python's `ast`) |
 | `guide.cpp` | ghm-guide's hooks but goal_line and shutdown_stub (they find their repo from the script's place), usage_window and price_tag (they read every transcript) |
-| `parity.py` | runs each port and its Python script on the same events in twin repos; compares answers and state, then times both. `--only a,b` runs some; `--exe` picks the program |
-| `cases_<plugin>.py` | the parity events for that plugin's ports; a case whose script is absent is skipped |
+| `parity.py` | runs each port and its Python script on the same events in twin repos; compares answers and state, then times both. `--only a,b` runs some; `--exe` picks the program. Holds ghm-guard's cases itself |
+| `cases_find.py`, `cases_guide.py` | the parity events for ghm-find's and ghm-guide's ports (`parity.py` loads every `cases_*.py`); a case whose script is absent is skipped |
 
 ## How it runs (nothing to set up)
 
 1. At session start the plugins run `run.sh --check`. When this system has a C++ compiler (`c++`, `g++` or
    `clang++`; `CXX` picks another) and no build of these sources exists, it builds `ghm` in the background into
-   `${CLAUDE_PLUGIN_DATA:-~/.cache/ghm}/native/<hash of the sources>/` and writes the file `current` there.
+   `${CLAUDE_PLUGIN_DATA:-~/.cache/ghm}/native/<hash of the sources>/`, tries it once on `mainpush_refuse`, and
+   writes the file `${CLAUDE_PLUGIN_DATA:-~/.cache/ghm}/native/current` (the hash, the program, its hook names).
 2. Each hook goes through `run.sh`. When `current` names the hook's script, `run.sh` runs `ghm <name>`;
    otherwise Python. Until a build is done, or with no compiler (most Windows machines), everything is Python.
 3. A plugin update changes the sources, so the hash: Python runs until the new build is done.
 
 Check it: `sh loadout/plugins/run.sh --native` prints the program and its hooks, or nothing.
 Turn it off: `GHM_NATIVE=0` in the environment.
 
+## What depends on it
+
+- `loadout/plugins/run.sh`: builds `native/*.cpp` (`--check`), reports it (`--native`), and sends every hook whose
+  script stem is in `current` to `ghm`. It tries the new program on `mainpush_refuse` before using it, so that
+  port must stay in `guard.cpp`.
+- CI runs `parity.py --exe <ghm>` against a program it builds first (the workflow is not described here).
+
 ## Adding a port
 
 1. Write `GHM_HOOK(<stem>) { ... }` in the plugin's `.cpp` (`<stem>` is the script's name without `.py`).
    Copy the Python logic line by line: same state file names and keys, same message text.
-2. Add a case to `CASES` in `cases_<plugin>.py`: events that reach every branch, with a setup when state or a repo is
-   needed. A port with no case fails parity.
-3. Build and prove: `python -B loadout/plugins/native/parity.py`. It must end `PARITY OK`.
+2. Add a case to `CASES` (in `parity.py` for ghm-guard, in `cases_<plugin>.py` for the others): events that
+   reach every branch, with a setup when state or a repo is needed. A port with no case fails parity.
+3. Build and prove: `python -B loadout/plugins/native/parity.py` (it builds with `CXX`, `g++` or `clang++`).
+   It must end `PARITY OK`.
 4. Build with warnings on for each compiler you have:
```

**Checked and still correct:**
- The `ghm` usage and `--list` (`ghm.cpp:1-3`).
- The 13 guard cases (`parity.py:119-174`).
- The hooks left out of `find.cpp` (`find.cpp:3`) and `guide.cpp` (`guide.cpp:5-7`).
- `GHM_NATIVE=0` (`run.sh:43`, `run.sh:95`).
- Skipping a case whose script is absent (`parity.py:298`).
- A port with no case failing parity (`parity.py:325`).

**Not checked (NOT CHECKED):**
- **"Known differences" section (`README.md:42-49`).** Partial support only: `find.cpp:118` does lowercase ASCII only, which fits the claim about find's word matching. But `guide.cpp:9-10` says guide's ports use Python-style Unicode tables. I did not check the details for breaker.trip, error_atlas, loop.cycle hashing, recent_files, or the `save_point`/`undo_edit` subcommands.
- The "13 hooks (all of them)" count beyond the cases list.
- The 6 ms / 45 ms timings, which match `run.sh:14` but which I did not measure.
- The mingw build line.
