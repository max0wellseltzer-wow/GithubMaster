<!-- rank 35; operator parthenogenesis (L2); generation 1; parents: deck:run/runner.py; roots: deck:run/runner.py; fitness 0.2735 = novelty 0.803 x heredity 0.346 x (0.6 + density 0.384) x (1 + outcross 0.0) -->
# runner
"""A thread of a Claude Code project (claude.ai/code Projects). Seen in one (2026-12-07), not documented:
timeout = 600              # seconds per step
steps = ["git pull --ff-only", "python -m unittest -q"]
confirm = false            # true: only Max's button (or Max at a terminal) may run it; a Claude session queues it
return os.path.join(os.path.dirname(ROOT), name)
def project_thread() -> bool:
where = "desktop"          # any | desktop | cloud: where it may run; elsewhere it is queued instead
PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""Strings: named lists of commands run in one push.
v = store.config().get("vars", {}).get(name) or os.environ.get(f"DECK_{name.upper()}")
"""Where a sibling repo (brain, forge) lives: config vars, then DECK_<NAME>, then next to deck, ~/NAME, C:/NAME."""
locks = ["brain-repo"]     # two runs holding the same lock never overlap
Output goes to DECK_HOME/runs/<id>.log; the screen gets one line per step, and the tail only when a step fails.
CLAUDE_CODE_PROJECTS_SESSION=1 and CLAUDE_CODE_ENTRYPOINT=remote_projects."""
r"git\s+clean\s+-[a-z]*f", r"\bmkfs\b", r"DROP\s+TABLE"]
