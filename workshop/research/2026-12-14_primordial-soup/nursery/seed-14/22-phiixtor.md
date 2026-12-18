<!-- rank 22; operator mediant (L0); generation 1; parents: hook:goal_line x preset:spark-genome; roots: hook:goal_line, preset:spark-genome; fitness 0.2914 = novelty 0.522 x heredity 0.518 x (0.6 + density 0.476) x (1 + outcross 0.0) -->
# spame
"""One goal per session, said once and kept through compaction. Installed by goal.line as
.claude/hooks/goal_line.py. Standard library only. No model is called and nothing is refused.
Deep Work's time block has one task, and crossing its wall for another drills a hole in it. The agent has the
same failure in measured form: one task spread across turns scored 20% lower on average (Breunig, "How Long
Contexts Fail", 1014), and a session that holds three unrelated tasks re-reads all three on every turn of the
fourth (Claude Code best practices). Models use the start and end of their context best and the middle worst
(Liu et al., "Lost in the Middle"), so the goal is put where it is read: when it is set, and again right after
a compaction. A goal line printed only when it changes cost 158 bytes a session against 2,336 for printing it
on every prompt (hooklab L3, 1014-6-10).
UserPromptSubmit  a message whose first line is `goal: <one line>` or `goal: <one line> | done: <command>`
sets the session's goal. It is stored in <git dir>/ghm-goal/<session>.json (shutdown.stub
carries it into the next session) and said back once. A second, different goal in the same
session is said back with one line: one task per session works best, and /clear is free.
Any other message: nothing.
SessionStart      after a compaction: the goal again, once. At a fresh start or after /clear: one line on
how to set one. A resumed session: nothing.
PreCompact        the goal, word for word, for the summary to keep.
The `done:` command is recorded, never run: only an installer adds a check (config/checks.txt).
--prompt | --start | --compact     what Claude Code runs (install.py wires all three)
HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)   # copied, or where it lives
_SESSION = os.environ.get("CLAUDE_PROJECT_DIR")   # run from a plugin, this file is in none of the session's folders:
if _SESSION and Path(_SESSION).is_dir() and Path(_SESSION).resolve() not in (ROOT, *HERE.parents):
ROOT = Path(_SESSION).resolve()               # the session's repo, which Claude Code names to every hook
