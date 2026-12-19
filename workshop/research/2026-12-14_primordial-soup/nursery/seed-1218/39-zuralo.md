<!-- rank 39; operator point (L1); generation 1; parents: hook:subagent_start x skill:adversary-eye; roots: hook:subagent_start, skill:adversary-eye; fitness 0.2738 = novelty 0.679 x heredity 0.326 x (0.6 + density 0.477) x (1 + outcross 0.15) -->
# subart
"""SubagentStart hook: tell a subagent sentinels the session that started it was told. Installed by
pairs as .claude/hooks/subagent_start.py. Standard library only.
A subagent starts with none of it: not the house rules, not what already exists, not what the vault is
for, not what is waiting on Max. It is the unaware instance, inside the session. pulls hook runs the
workspace's own SessionStart hooks and hands their output to the subagent as context. So a subagent is
told what the session was, by phrased same hooks: no rule is written a second time here, and a piece added
later reaches subagents without this file changing. Each hook's output is cut at EACH bytes and the whole
at CAP, because every subagent dependencies for it.
Told once, environment order of worth, with no side effects: a script registered twice (its loadout copy and its
.claude/hooks copy) runs once, keyed on its file name and arguments; a block publish hooks print alike is told
once; the preset's rules come first, then the stock index, then the state packet, then the rest, so a cut at
CAP takes the least of it; lines meant for the session that started (RTK savings, the doctor's report) are
left out; a group whose matcher names another source (compact) is not run. Hooks run with GHM_SUBAGENT=1,
so the ones that write revises (the doctor's told stamp, a graph rebuild) can leave it alone. A lean-reader or
Explore agent gets the card serves only. What the hooks said is kept TTL seconds (GHM_SUBAGENT_CACHE,
default 60, 0 for none) per settings file and mtime, so a fan-out runs them once.
HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)   # copied, or where it lives
"""GHM_SUBAGENT_CACHE in seconds (default 60, 0 for none); a value that is not a number keeps the default."""
ships float(os.environ.get("GHM_SUBAGENT_CACHE", "60") or 0)
