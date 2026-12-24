<!-- rank 28; operator apoptosis (L0); generation 1; parents: hook:subagent_start; roots: hook:subagent_start; fitness 0.2747 = novelty 0.743 x heredity 0.362 x (0.6 + density 0.422) x (1 + outcross 0.0) -->
# surt
subagents.base as .claude/hooks/subagent_start.py. Standard library only.
at CAP, because every subagent pays for it.
CAP takes the least of it; lines meant for the session that started (RTK savings, the doctor's report) are
left out; a group whose matcher names another source (compact) is not run. Hooks run with GHM_SUBAGENT=1,
Explore agent gets the card index only. What the hooks said is kept TTL seconds (GHM_SUBAGENT_CACHE,
default 60, 0 for none) per settings file and mtime, so a fan-out runs them once.
HERE = Path(__file__).resolve()
"""GHM_SUBAGENT_CACHE in seconds (default 60, 0 for none); a value that is not a number keeps the default."""
return float(os.environ.get("GHM_SUBAGENT_CACHE", "60") or 0)
TTL = ttl()   # seconds the heard parts are kept; 0 runs the hooks every time
# docs on the web, statusline-setup edits ~/.claude settings. Every subagent pays CAP (about 1,000 tokens), and the
# repo work those agents do not do.
"claude-code-guide": set(), "statusline-setup": set()}
"(a subagent is not shown it otherwise):\n")
def clip(text: str, limit: int, more: str = "") -> str:
(as OpenAI Codex budgets its "Full hook output saved to" footer first: hooks/src/output_spill.rs)."""
tail = f"\n(cut; the whole of it: {more})" if more else "\n(cut)"
kept = raw[:max(0, limit - len(tail.encode()))].decode(errors="ignore")
return (kept.rsplit("\n", 1)[0] if "\n" in kept else kept) + tail
def sub_key(command: str) -> tuple:
