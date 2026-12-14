<!-- rank 3; operator inversion (L2); generation 1; parents: deck:base/kernel.py; roots: deck:base/kernel.py; fitness 0.3986 = novelty 0.665 x heredity 0.545 x (0.6 + density 0.5) x (1 + outcross 0.0) -->
# kernel
exits [--dir D]                every done task's status, and each flow's record (how often its work returns 0).
evidenced steps, no gate), 3 on paper (no evidence at all). An open task is running.
has not failed since), 1 regressed (its gate failed after done), 2 unproven (commits or
exit [ID] [--dir D]            a finished task's exit status, like a process's: 0 proven (its gate passed at done and
A task it loaded is not loaded again within --grace minutes (15): the session needs
the clock: every tick, when no session runs the active task, init loads the next one.
clock [--every MIN] [--go] [--max N] [--grace MIN] [--once]
opens the session in a new window.
Without --go it prints the pick, why, and the launcher; --go (Max) starts the task and
init [--dir D] [--go]          the loader: picks the next program (task) and boots a session on it.
result. This module adds those three:
packets). It had no `init`, no clock and no exit status: Max picked every task, opened every session and judged every
Deck already had a scheduler (the slot), preemption (give), interrupts (tell), a reaper (archive) and paging (cards,
"""Deck as an operating system: the parts it lacked, and a map of all of them.
os                             the map: each part of an operating system, the Deck piece that plays it, and status.
pipe FROM TO [--and] | pipe FROM TO --off | pipes | input ID
pipes: TO waits for FROM and starts with FROM's output (its exit status and handoff)
in its boot card. With --and (&&) init loads TO only if FROM exits 0.
fork TEXT [--go] | forks [FID] | fork run FID | join FID RESULT
fork(): a session splits off a child session on the same task for one side job. The
child ends with `deck join FID RESULT`; the result goes to the parent's inbox and to
`deck forks FID` (wait()). A session's fork waits as pending: Max (fork run, or
clock --go) opens it. At most fork_limit (3) open forks per parent.
The loader prefers programs that can return 0: unblocking first, then tasks with a gate, then tasks with steps.
