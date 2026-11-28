---
name: Skills Are Global
purpose: max-rules
when: Max's standing rule (2026-10-15) - every skill ever created must live globally in ~/.claude/skills; repo .claude/skills…
source: C:/Autotrade/claude_components/memory/skills-are-global.md
---
---
name: skills-are-global
description: "Max's standing rule (2026-10-15) - every skill ever created must live globally in ~/.claude/skills; repo .claude/skills copies are secondary and drift"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 085faced-8dfd-45cc-835a-204df9b7a37a
  modified: 2026-10-16T03:46:19.100Z
---

Every skill we create goes in `C:\Users\Max\.claude\skills\<name>\` (global, loads in every project) - never only in a project's `.claude/skills`. Max: "make sure all /skills we ever create or ever created are global".

**Why:** a 2026-10-15 audit found `C:\Autotrade\.claude\skills` holding copies that had drifted from the global ones in BOTH directions: the global `running-guard` still cited the removed D70 (the repo had the D160 fix), and the global `lace-cycle/references/scars.md` was missing 20 scars. Two copies of one skill silently diverge.

**How to apply:**
- Create and edit skills in the global folder. After editing, run `python ~/.claude/skills/skill-health/skill_health.py` (selftests from a neutral cwd, portability) and rebuild `skills-index/build_index.py`.
- The repo copy (`C:\Autotrade\.claude\skills`) still matters: cloud sessions can't see `~/.claude/skills`. When it's synced it's a LANDING (pen + clone, add by name), and global is the source of truth - but first check for repo-only edits so they aren't lost (diff, prefix check), as was done here.
- Latest sync: `bb5bf5f` (2026-10-16, 280 skills, 0 FAIL/0 WARN; includes max-a1's skills from `03f3772` with 7 repeats folded by agreement). Peer sessions (max-a1) also write global skills - before mirroring, verify the peer's last landed files equal global (archive copy) so nothing of theirs is lost.
- Earlier sync: `0e8f26b` (2026-10-15, merged library: 228 -> 206 skills, 0 FAIL / 0 WARN; pre-merge archive at ~/.claude/skills_archive/2026-10-15_pre-merge). Earlier syncs `38611c3`, `91e6743`. Peers do edit repo skills (max-a1 added a lace-cycle scar) - diff with --strip-trailing-cr before syncing and pull their lines into global. Mirror with shutil.copytree ignoring `__pycache__`, `.ruff_cache`, `.pytest_cache`; write commit messages to a file (escape-proof blocks `C:\` in heredocs). Skills added after that need another sync landing; the `synced/` folder (claude.ai-managed) and `__pycache__` are never synced.
- Related: [[skills-index]] / [[skill-health]] / [[skill-finder]] are the organizing tools.
