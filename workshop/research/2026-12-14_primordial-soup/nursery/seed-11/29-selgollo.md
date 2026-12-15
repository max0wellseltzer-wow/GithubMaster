<!-- rank 29; operator inversion (L2); generation 1; parents: hook:plan_guard; roots: hook:plan_guard; fitness 0.2802 = novelty 0.47 x heredity 0.563 x (0.6 + density 0.458) x (1 + outcross 0.0) -->
# plan
"""SessionStart and UserPromptSubmit hook: tell a session, once per level, how much of Max's plan window is spent.
Installed by budget.plan as .claude/hooks/plan_guard.py, beside hookkit.py. Standard library only. Never blocks.
On 2026-11-25 a round of bench runs used up Max's week, and on 2026-12-02 and 12-03 his 7-day window stood at 86-99%
while six sessions kept working, each unaware of it. The bench refuses new arms past its --plan-stop; nothing told
the other sessions. This hook does, without any model call: it reads the newest of
return [Path(p) for p in given.split(os.pathsep) if p]
given = os.environ.get("GHM_PLAN_SOURCES")
def sources(top: Path) -> list[Path]:
0.95: "finish the current step, commit and push it, and start no new work until the window resets"}
0.85: "start no bench runs, test batches or multi-agent fan-out without Max's yes",
SAY = {0.70: "keep each turn small and batch what you read",
LEVELS = (0.70, 0.85, 0.95)
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]   # beside it, or loadout/kits/
HERE = Path(__file__).resolve().parent
GHM_PLAN_SOURCES (paths joined by os.pathsep) replaces the list, for tests.
commit and stop starting new work. A reading older than READ_HOURS is left out (the window may have reset since).
At 70: keep turns small. At 85: no bench runs, test batches or multi-agent fan-out without Max's yes. At 95: finish,
and when any window has reached a level (70, 85, 95%) the session was not yet told, adds one line to its context.
- the newest `plan_used` row of the repo's workshop/bench/usage.txt, where the repo has one,
- the bench's readings (~/.claude/plan-readings.jsonl, written by benchGHM's plan probe),
- the status line's log (~/.claude/mods-data/limit_log.jsonl, written on Max's PC by his status line),
home = Path.home() / ".claude"
return [home / "mods-data" / "limit_log.jsonl", home / "plan-readings.jsonl", top / "workshop" / "bench" / "usage.txt"]
"""{window: share 0-1} from any row shape: utilization fractions, used_percentage, or plan_used."""
