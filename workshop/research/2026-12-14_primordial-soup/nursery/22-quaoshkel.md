<!-- rank 22; operator parthenogenesis (L2); generation 1; parents: deck:sessions/pool.py; roots: deck:sessions/pool.py; fitness 0.3056 = novelty 0.722 x heredity 0.417 x (0.6 + density 0.416) x (1 + outcross 0.0) -->
# pool
Self-cycling (no one has to watch it): a worker stays on its task across turns (`deck pool say WID TEXT`). Deck reads
"log": log, "since": time.time(), "task": "", "result": "", "ctxs": [], "seen": [], "lives": 1}
log = os.path.join(d, f"{time.strftime('%Y%m%d-%H%M%S')}-{wid}.jsonl")
self.docks = {}  # crossdock (deck/sessions/paid.py): worker id -> tasks that start from its result
each turn's context size from the worker's own stream. When the ski-rental rule (live.bloated) says the context now
cmd += (["--model", model] if model else []) + (["--effort", effort] if effort else [])
A worker is `claude -p --input-format stream-json --output-format stream-json` with its tools, MCP servers, hooks
os.makedirs(d, exist_ok=True)
worker does that one task with a fresh context, then exits, and a new standby takes its place.
"""Warm standby: claude workers started ahead of time, idle and costing nothing, each waiting for one task.
The worker's id stays the same, so whoever drives it never notices; deck journal records the rebirth.
exe = shutil.which("claude") or "claude"
and CLAUDE.md loaded. An idle worker sends no model request (checked 2026-12-06 against a fake API: no request
proc = subprocess.Popen(  # raises OSError when claude is missing; up/run turn that into a message
the card (task, where it stopped, Deck's task card): one request, no start-up wait, a context sized to the task again.
