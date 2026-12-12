---
name: Max save mode
purpose: save-usage
when: to make a repo (or every session) spend the least Claude tokens, context, effort and bytes, using free local code instead of Claude wherever possible
source: Claude's rewrite of Max's 2026-11-25 cloud message ("use githubmasters best stackables/presets/maps to save us the maximum ...")
blanks: TARGET_REPO, KIT_REPO, SKILL_LIBRARY
---
# Max save mode

Claude rewrote Max's ask into a full brief. Fill each {{BLANK}} before sending.

~~~~text
Goal: every Claude session in {{TARGET_REPO}} spends the fewest tokens, context, thinking and bytes that still gets the job done right. Free local code (hooks, python, PowerShell, git hooks) does every job it can, so Claude does only what needs a model.

Do, in order:
1. MEASURE FIRST. List what a fresh session loads before my first message (CLAUDE.md files, hook output, skill listing, MCP tool lists) with bytes for each. Find the 5 biggest. This number is the baseline; every change below must report before/after against it.
2. USE THE KIT. From {{KIT_REPO}}, pick the stacks/presets/kits with MEASURED savings (cite file:line). Apply them with the kit's own apply tool, not by hand. Say which were left out and why.
3. MOVE WORK OFF CLAUDE. For each repeat job Claude does by reading or thinking (start-up orientation, finding a file, finding a skill, writing handoffs, repacking memory, trimming big outputs), build or wire a hook/script that does it for free, and has Claude read only the result. Candidates: SessionStart prints the memory core; UserPromptSubmit injects a matching reasoning brace; PreToolUse stops whole-file reads of big files; git post-commit repacks memory; Stop writes the handoff stub.
4. LAYER THE MEMORY. Pack notes into layered .fzm packs (core always, details by key, sources never). Index {{SKILL_LIBRARY}} as one-line cards so skills are searched, not browsed.
5. SETTINGS. Set only settings/env vars confirmed in current Claude Code docs (cite URL) that cut output, MCP output, read size, or thinking on easy turns. Do not cut what quality needs.
6. GIVE ME FREE COMMANDS. A short list of commands I run myself (Windows PowerShell + Linux/mac) that cost no Claude usage: status, repack, usage report, cleanup.
7. PROVE IT. Re-measure the start-up load. Report before -> after, est. tokens saved per session, what is unmeasured. Commit, push, draft PR.
Rules: ask before saving new memories/rules/protocols as documents (this prompt already approves the memory packs and the start-up line in CLAUDE.md). Never weaken deny rules or guards. Every claim of savings carries its number and how it was measured.
~~~~

## Blanks
| blank | goes there | first time |
|---|---|---|
| TARGET_REPO | repo to make lean | max0wellseltzer-wow/brain |
| KIT_REPO | workspace kit with stacks | max0wellseltzer-wow/GithubMaster |
| SKILL_LIBRARY | biggest skill folder | brain/skill-library (2,552 skills) |
