---
name: agent-run-record-gap
description: Use this whenever you wonder what .claude/agents leaves unrecorded. It reads each agent file at four levels and reports the missing run record, meaning who invoked it, what it returned and whether the finding survived.
---

# agent-run-record-gap

1. Run `wc -l .claude/agents/*.md | sort -n` to see the size of each of the five agent files.
2. Read each file four ways. The plain sense is its stated role, the hint is its tools or model, the applied reading is where its output goes, and the hidden one is what it assumes the caller passes.
3. Report the hole. No file records invocations, returns or whether a finding was kept or killed.
4. Propose one record line format in the reply. Do not write it into any agent file.

Born from: negative-space. Lens: PaRDeS. Parents: skill-maestro, plant-the-bug.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
