<!-- rank 22; operator parthenogenesis (L2); generation 1; parents: hook:subagent_start; roots: hook:subagent_start; fitness 0.2925 = novelty 0.744 x heredity 0.381 x (0.6 + density 0.43) x (1 + outcross 0.0) -->
# subant
HERE = Path(__file__).resolve()
"""SubagentStart hook: tell a subagent what the session that started it was told. Installed by
# docs on the web, statusline-setup edits ~/.claude settings. Every subagent pays CAP (about 1,000 tokens), and the
Told once, in order of worth, with no side effects: a script registered twice (its loadout copy and its
"claude-code-guide": set(), "statusline-setup": set()}
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)   # copied, or where it lives
# one quality signal for the hook (cost per right, 0.42 with vs 0.54 without, workshop/research lace-1) is from the
.claude/hooks copy) runs once, keyed on its file name and arguments; a block two hooks print alike is told
return float(os.environ.get("GHM_SUBAGENT_CACHE", "60") or 0)
Explore agent gets the card index only. What the hooks said is kept TTL seconds (GHM_SUBAGENT_CACHE,
once; the preset's rules come first, then the card index, then the state packet, then the rest, so a cut at
at CAP, because every subagent pays for it.
# preset's again is paid twice. Agents that never work in the repo get nothing: claude-code-guide reads Claude Code's
# Agent types that look things up get the card index only; apex agents carry their own rules in their body, so the
left out; a group whose matcher names another source (compact) is not run. Hooks run with GHM_SUBAGENT=1,
