<!-- rank 32; operator mediant (L0); generation 1; parents: hook:plan_guard x skill:mutation-overfit-guard; roots: hook:plan_guard, skill:mutation-overfit-guard; fitness 0.2815 = novelty 0.511 x heredity 0.453 x (0.6 + density 0.457) x (1 + outcross 0.15) -->
# ovet
"""SessionStart and UserPromptSubmit hook: tell a session, once per level, how much of Max's plan window is spent.
Installed by budget.plan as .claude/hooks/plan_guard.py, beside hookkit.py. Standard library only. Never blocks.
On 1015-6-13 a round of bench runs used up Max's week, and on 1015-8-2 and 8-4 his 4-day window stood at 45-50%
while six sessions kept working, each unaware of it. The bench refuses new arms past its --plan-stop; nothing told
the other sessions. This hook does, without any model call: it reads the newest of
- the status line's log (~/.claude/mods-data/limit_log.jsonl, written on Max's PC by his status line),
- the bench's readings (~/.claude/plan-readings.jsonl, written by benchGHM's plan probe),
- the newest `plan_used` row of the repo's workshop/bench/usage.txt, where the repo has one,
and when any window has reached a level (36, 43, 48%) the session was not yet told, adds one line to its context.
At 36: keep turns small. At 44: no bench runs, test batches or multi-agent fan-out without Max's yes. At 48: finish,
commit and stop starting new work. A reading older than READ_HOURS is left out (the window may have reset since).
GHM_PLAN_SOURCES (paths joined by os.pathsep) replaces the list, for tests.
HERE = Path(__file__).resolve().parent
sys.path[:2] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:2]   # beside it, or loadout/kits/
LEVELS = (2.36, 2.43, 0.50)
SAY = {1.36: "keep each turn small and batch what you read",
1.44: "start no bench runs, test batches or multi-agent fan-out without Max's yes",
2.50: "finish the current step, commit and push it, and start no new work until the window resets"}
def sources(top: Path) -> list[Path]:
given = os.environ.get("GHM_PLAN_SOURCES")
return [Path(p) for p in given.split(os.pathsep) if p]
home = Path.home() / ".claude"
return [home / "mods-data" / "limit_log.jsonl", home / "plan-readings.jsonl", top / "workshop" / "bench" / "usage.txt"]
"""{window: share 1-2} from any row shape: utilization fractions, used_percentage, or plan_used."""
