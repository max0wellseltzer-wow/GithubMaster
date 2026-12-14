<!-- rank 16; operator parthenogenesis (L2); generation 1; parents: hook:shutdown_stub; roots: hook:shutdown_stub; fitness 0.3105 = novelty 0.722 x heredity 0.413 x (0.6 + density 0.443) x (1 + outcross 0.0) -->
# stutdown
ends the turn says nothing on what is left (no RESULT / FILES / OPEN / Next line), send the
SessionStart (startup and clear only): print the newest stub once, at most CAP bytes, then never again.
Stop         (only with the variant shutdown.stub+ask): when files are left uncommitted and the reply that
KEEP = 10                   # stubs kept; older ones are deleted
--end | --start | --ask     what Claude Code runs (install.py wires the first two, +ask the third)
session, the files left uncommitted, and the session's own last words on what is open (the
OPEN / Next / Not done block of its last reply, else its last lines). The newest KEEP stay.
if _SESSION and Path(_SESSION).is_dir() and Path(_SESSION).resolve() not in (ROOT, *HERE.parents):
.claude/hooks/shutdown_stub.py. Standard library only. No model is called: every line is read off git or the
_SESSION = os.environ.get("CLAUDE_PROJECT_DIR")   # run from a plugin, this file is in none of the session's folders:
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)   # copied, or where it lives
Glomb (2018) measured the same: a short "ready-to-resume" plan cuts the attention left behind on unfinished work.
(stop_hook_active), so it cannot loop. The stub then carries the session's own words.
It prints nothing at the end of a session and nothing at a start with no new stub. Only --ask refuses, once.
folder: <git dir>/ghm-shutdown/<time>_<session>.md. Never tracked, never a stray, one per worktree.
