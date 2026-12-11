# native: the plugin hooks in C++

One program, `ghm`, holds C++ ports of the plugins' hook scripts. A hook it holds runs in about 6 ms; as Python it
takes about 45 ms (the cost is mostly starting Python). The Python script stays the rule: a port must give the
same answer and leave the same state, and `parity.py` proves it. Standard library only, C++17, no binaries in git.

## Files

| File | What |
|---|---|
| `hookkit.hpp` | what every port uses: a JSON reader and writer, `deny`/`context`, `git`, `root`/`home`/`load`/`save` (as `kits/hookkit.py`), shlex-style split, SHA-1 and SHA-256, the registry; `py::` is Python's `\w`, `\s` and case folding (tables in `guide.cpp`) |
| `ghm.cpp` | `main`: `ghm <name> [args] < event.json` runs one hook; `ghm --list` prints the names it holds |
| `guard.cpp` | ghm-guard's 13 hooks (all of them) |
| `find.cpp` | ghm-find's hooks but read_outline (it reads .py files with Python's `ast`) |
| `guide.cpp` | ghm-guide's hooks but goal_line and shutdown_stub (they find their repo from the script's place), usage_window and price_tag (they read every transcript) |
| `parity.py` | runs each port and its Python script on the same events in twin repos; compares answers and state, then times both. `--only a,b` runs some; `--exe` picks the program |
| `cases_<plugin>.py` | the parity events for that plugin's ports; a case whose script is absent is skipped |

## How it runs (nothing to set up)

1. At session start the plugins run `run.sh --check`. When this system has a C++ compiler (`c++`, `g++` or
   `clang++`; `CXX` picks another) and no build of these sources exists, it builds `ghm` in the background into
   `${CLAUDE_PLUGIN_DATA:-~/.cache/ghm}/native/<hash of the sources>/` and writes the file `current` there.
2. Each hook goes through `run.sh`. When `current` names the hook's script, `run.sh` runs `ghm <name>`;
   otherwise Python. Until a build is done, or with no compiler (most Windows machines), everything is Python.
3. A plugin update changes the sources, so the hash: Python runs until the new build is done.

Check it: `sh loadout/plugins/run.sh --native` prints the program and its hooks, or nothing.
Turn it off: `GHM_NATIVE=0` in the environment.

## Adding a port

1. Write `GHM_HOOK(<stem>) { ... }` in the plugin's `.cpp` (`<stem>` is the script's name without `.py`).
   Copy the Python logic line by line: same state file names and keys, same message text.
2. Add a case to `CASES` in `cases_<plugin>.py`: events that reach every branch, with a setup when state or a repo is
   needed. A port with no case fails parity.
3. Build and prove: `python -B loadout/plugins/native/parity.py`. It must end `PARITY OK`.
4. Build with warnings on for each compiler you have:
   `g++ -O2 -std=c++17 -Wall -Wextra -o ghm loadout/plugins/native/*.cpp` (also `clang++`, and
   `x86_64-w64-mingw32-g++ ... -static` for Windows).

## Known differences from Python (none reached by parity's events)

- Text is bytes: a lowercase or `\d` outside ASCII (the error fingerprints of breaker.trip and error_atlas, find's
  word matching) is not folded as Python does.
- On Windows, file times have whole seconds only (recent_files).
- A file with bytes that are not UTF-8 is hashed as is; Python first replaces them (loop.cycle).
- A state file whose JSON has the wrong shape: Python's hook fails silently, the port uses what it can read.
- `save_point list|diff|restore` and `undo_edit list|restore` stay in Python: only the hook is ported.
