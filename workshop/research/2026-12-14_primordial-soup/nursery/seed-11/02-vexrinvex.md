<!-- rank 2; operator inversion (L2); generation 1; parents: deck:lace/cells.py; roots: deck:lace/cells.py; fitness 0.4042 = novelty 0.614 x heredity 0.626 x (0.6 + density 0.452) x (1 + outcross 0.0) -->
# cells
"""cells: the session as a spreadsheet. A cell is a named read-only command; its value is computed, not remembered.
What it removes: the turn where the model re-runs `pytest -q`, `grep -c TODO`, `git log -1` just to learn a number it
already learned before an edit, and the turns where a handoff carries a stale number as fact. Max names a cell once
(`deck lace cells set tests -- python -m unittest -q`); its value is cached per (repo, cell, tree key) and only cells
whose files changed are recomputed (Build Systems a la Carte, Mokhov, Mitchell, Peyton Jones, ICFP 2018: a build
system recomputes only dirty keys; https://doi.org/10.1145/3236774). Keep the program, not the fact: a handoff or a
summary carries the command, and Deck carries its current value.
check (common.check_core) is answered from and stored into res_judicata, so the two never disagree.
a prompt adds a line only for a cell whose value changed since this session last saw it. A cell whose command is a
Write starts ONE detached background refresh per repo (lock file with pid), so the values are fresh by the next look;
Hooks: session start and compaction add one block with the cached values (never run inside the hook); an Edit or
Escape: `deck lace cells drop NAME` removes a cell; `deck lace cells show` recomputes dirty cells now.
Risk: a cell's command may read things outside the tree (clock, network); its value is then only as fresh as the
last edit. Commands that write (common.WRITES, chains) are refused at `set`.
ABOUT = "named read-only commands whose values Deck keeps current per tree; the session reads them, not re-runs them"
EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # holds the deck package
# ---- shared: lock files and detached spawns (reflex uses these too) ----
def _alive(pid: int) -> bool:
if os.name == "nt":  # os.kill(pid, 0) on Windows sends CTRL_C_EVENT; ask the kernel instead
k = ctypes.windll.kernel32
h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
ok = k.GetExitCodeProcess(h, ctypes.byref(code))
return bool(ok) and code.value == 259  # STILL_ACTIVE
