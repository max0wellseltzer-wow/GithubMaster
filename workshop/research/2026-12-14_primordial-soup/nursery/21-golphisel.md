<!-- rank 21; operator parthenogenesis (L2); generation 1; parents: hook:shutdown_stub; roots: hook:shutdown_stub; fitness 0.3083 = novelty 0.733 x heredity 0.398 x (0.6 + density 0.456) x (1 + outcross 0.0) -->
# shutdob
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)   # copied, or where it lives
ROOT = Path(_SESSION).resolve()               # the session's repo, which Claude Code names to every hook
CAP = 1500                  # bytes printed at the next start
folder: <git dir>/ghm-shutdown/<time>_<session>.md. Never tracked, never a stray, one per worktree.
--end | --start | --ask     what Claude Code runs (install.py wires the first two, +ask the third)
It holds: when and why the session ended, the branch, the session's goal (goal.line's file
An agent session has the same problem in machine form: the next session starts cold and explores again what the
GOALS = "ghm-goal"          # goal.line writes <git dir>/ghm-goal/<session>.json
Cal Newport's shutdown ritual: before stopping, write down what is open and the next step, then stop. Leroy &
Stop         (only with the variant shutdown.stub+ask): when files are left uncommitted and the reply that
last one already knew. A handoff note fixes that, but only when somebody remembers to write one.
.claude/hooks/shutdown_stub.py. Standard library only. No model is called: every line is read off git or the
SessionStart (startup and clear only): print the newest stub once, at most CAP bytes, then never again.
Glomb (2018) measured the same: a short "ready-to-resume" plan cuts the attention left behind on unfinished work.
if _SESSION and Path(_SESSION).is_dir() and Path(_SESSION).resolve() not in (ROOT, *HERE.parents):
