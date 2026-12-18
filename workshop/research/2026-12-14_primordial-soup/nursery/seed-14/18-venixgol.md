<!-- rank 18; operator apoptosis (L0); generation 1; parents: deck:base/kernel.py; roots: deck:base/kernel.py; fitness 0.2992 = novelty 0.769 x heredity 0.381 x (0.6 + density 0.421) x (1 + outcross 0.0) -->
# kernel
"""Deck as an operating system: the parts it lacked, and a map of all of them.
result. This module adds those three:
Without --go it prints the pick, why, and the launcher; --go (Max) starts the task and
opens the session in a new window.
A task it loaded is not loaded again within --grace minutes (15): the session needs
evidenced steps, no gate), 3 on paper (no evidence at all). An open task is running.
pipes: TO waits for FROM and starts with FROM's output (its exit status and handoff)
in its boot card. With --and (&&) init loads TO only if FROM exits 0.
child ends with `deck join FID RESULT`; the result goes to the parent's inbox and to
`deck forks FID` (wait()). A session's fork waits as pending: Max (fork run, or
clock --go) opens it. At most fork_limit (3) open forks per parent.
EXIT = {0: "proven", 1: "regressed", 2: "unproven", 3: "on paper"}
def _gate_runs(s: dict, task: dict) -> list:
"""(stamp, ok) of the task's gate runs, oldest first."""
key=lambda r: str(r.get("id")))  # run ids sort in time order, below the second too
return [(insight._run_stamp(r), bool(r.get("ok"))) for r in runs]
def _commits(task: dict, root: str) -> int | None:
if not os.path.isdir(os.path.join(root, ".git")):
"--name-only", "--format=")
def exit_status(s: dict, task: dict, root: str = "") -> dict:
