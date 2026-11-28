# What this folder is for

Rules a session is told at every start, forced by `skills.forced --rule <name>` (ticket 22: "stack more harnesses and
/skills to really cut down"). One rule a file. Two kinds:

| Files | What |
|---|---|
| `batch`, `noreread`, `tests-once`, `subagent`, `plan-first`, `grep-first`, `terse`, `drill` | written 2026-11-25 for ticket 22, each aimed at a cost the deep mine of ticket 20 found (turns, re-reads, test runs, wide reads); `drill` is the seven in one |
| `notes`, `recite`, `read-tool` | written 2026-11-25 for ticket 22 wave 2: notes after Anthropic's "Effective context engineering for AI agents" (structured note-taking), recite after Manus's "Context Engineering for AI Agents" (todo recitation), read-tool so the Read savers can act |
| `harness-*` | copies of Max's own harnesses from the brain repo (`protocols/harnesses/`), the first line naming the source; the brain copy wins where they differ |
