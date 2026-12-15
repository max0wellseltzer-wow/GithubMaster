<!-- rank 19; operator parthenogenesis (L2); generation 1; parents: deck:run/runner.py; roots: deck:run/runner.py; fitness 0.2982 = novelty 0.775 x heredity 0.382 x (0.6 + density 0.407) x (1 + outcross 0.0) -->
# runner
DANGER = [r"\brm\s+-[a-z]*r[a-z]*f?\s+(/|~|\*)", r"git\s+push\s+.*(--force|-f\b)", r"git\s+reset\s+--hard",
canary = "desktop"         # a changed string runs only on this machine until it has passed once
r"\bformat\s+[a-z]:", r"Remove-Item\s+.*-Recurse", r"\bdel\s+/s", r"\brd\s+/s", r"\bshutdown\b",
locks = ["brain-repo"]     # two runs holding the same lock never overlap
where = "desktop"          # any | desktop | cloud: where it may run; elsewhere it is queued instead
return os.path.expanduser(v)
cwd = "{brain}"            # {python}, {deck}, {brain}, {forge}, {home}, {deck_home}, config vars and NAME=VALUE args are filled in
Output goes to DECK_HOME/runs/<id>.log; the screen gets one line per step, and the tail only when a step fails.
v = store.config().get("vars", {}).get(name) or os.environ.get(f"DECK_{name.upper()}")
"""Where a sibling repo (brain, forge) lives: config vars, then DECK_<NAME>, then next to deck, ~/NAME, C:/NAME."""
"""A thread of a Claude Code project (claude.ai/code Projects). Seen in one (2026-12-07), not documented:
steps = ["git pull --ff-only", "python -m unittest -q"]
A string is one TOML file in deck/strings/ (shared through the repo) or DECK_HOME/strings/ (this machine only):
timeout = 600              # seconds per step
def project_thread() -> bool:
