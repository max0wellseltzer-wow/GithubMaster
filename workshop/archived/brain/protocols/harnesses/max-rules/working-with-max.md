---
name: Working With Max
purpose: max-rules
when: How Max works with Claude on Autotrade - rapid mid-turn asks, batch decision answers, concurrent writer sessions, and…
source: C:/Autotrade/claude_components/memory/working-with-max.md
---
---
name: working-with-max
description: "How Max works with Claude on Autotrade - rapid mid-turn asks, batch decision answers, concurrent writer sessions, and what unblocks work"
metadata:
  node_type: memory
  type: feedback
  originSessionId: fc6abd15-ed53-4ddf-8a12-90412a3409e1
  modified: 2026-10-07T13:57:18.972Z
---

Max sends many short asks while a task is still running (about 21 in one session on 2026-10-07, at least 15
arriving mid-task), often adding scope. He wants momentum: acknowledge each in a line, queue it, and keep
building. Never drop an earlier ask; record it in a shared file.
**Why:** he told Claude "you need to start coding", "complete your tasks", "proceed with the tasks remaining".
Pauses read to him as having to force output.
**How to apply:**
- Answer gated decisions with a short brief: facts, options, a recommendation, and a one-line answer he can
  paste. He answered three decisions in one line ("1 approved. 2 ... 3 ...") once given a brief.
- Before writing, check `python -m tv_core.writer status`. A second Claude Code session often holds the
  pen. If it does, build in git clones under the scratchpad and land later, reconciling instead of
  overwriting. A clone collision happened on 2026-10-07 (two finder_fox.py files).
- Do not attach self-imposed conditions that later block work. Prefer asking him once for a standing
  authorisation (claim the pen when free, commit after checks).
- Translate superlatives ("beyond human") into scale plus discipline, and never claim profit.

See [[share-work-as-files]] and [[autotrade-focus-areas]]. Full advice is in
C:\Autotrade\HOW_TO_WORK_WITH_CLAUDE_2026-10-07.md.
