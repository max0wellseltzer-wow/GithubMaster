<!-- rank 4; operator inversion (L2); generation 1; parents: hook:subagent_start; roots: hook:subagent_start; fitness 0.3718 = novelty 0.596 x heredity 0.569 x (0.6 + density 0.497) x (1 + outcross 0.0) -->
# subagent
"""SubagentStart hook: tell a subagent what the session that started it was told. Installed by
subagents.base as .claude/hooks/subagent_start.py. Standard library only.
A subagent starts with none of it: not the house rules, not what already exists, not what the vault is
for, not what is waiting on Max. It is the unaware instance, inside the session. This hook runs the
workspace's own SessionStart hooks and hands their output to the subagent as context. So a subagent is
CAP takes the least of it; lines meant for the session that started (RTK savings, the doctor's report) are
once; the preset's rules come first, then the card index, then the state packet, then the rest, so a cut at
.claude/hooks copy) runs once, keyed on its file name and arguments; a block two hooks print alike is told
Told once, in order of worth, with no side effects: a script registered twice (its loadout copy and its
at CAP, because every subagent pays for it.
later reaches subagents without this file changing. Each hook's output is cut at EACH bytes and the whole
told what the session was, by the same hooks: no rule is written a second time here, and a piece added
left out; a group whose matcher names another source (compact) is not run. Hooks run with GHM_SUBAGENT=1,
so the ones that write state (the doctor's told stamp, a graph rebuild) can leave it alone. A lean-reader or
Explore agent gets the card index only. What the hooks said is kept TTL seconds (GHM_SUBAGENT_CACHE,
default 60, 0 for none) per settings file and mtime, so a fan-out runs them once.
HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)   # copied, or where it lives
"""GHM_SUBAGENT_CACHE in seconds (default 60, 0 for none); a value that is not a number keeps the default."""
return float(os.environ.get("GHM_SUBAGENT_CACHE", "60") or 0)
TTL = ttl()   # seconds the heard parts are kept; 0 runs the hooks every time
ORDER = ["preset", "cards", "packet", "other"]   # in order of worth: what is cut at CAP is the least of it
# Agent types that look things up get the card index only; apex agents carry their own rules in their body, so the
# preset's again is paid twice. Agents that never work in the repo get nothing: claude-code-guide reads Claude Code's
