# brain: start here (keep this file short; every session loads it)

SAVE MODE, every session, before anything else:
1. Core is printed at start by `fractal-memory/hooks/session_start.py`. If it is not, run `python3 fractal-memory/fz.py peek fractal-memory/packs/brain-core.fzm`.
2. Find before you open: `python3 fractal-memory/fz.py find fractal-memory/packs/<brain-core|handoffs|skills>.fzm WORDS`, then `get KEY`. Never cat a `.fzm` or a big file.
3. Repeat task? `python3 fractal-memory/fz.py brace "TASK"`, then follow its steps (the prompt hook injects them when they match).
4. Answer first. No unasked work. Batch independent reads. Ask Max before saving memories, rules, protocols or plans as files.

Map: tools and commands `brain/CLAUDE.md` | now/next `brain/CONTEXT.md` | memory tool `fractal-memory/README.md` | prompts `saved_prompts/templates/INDEX.md`.
