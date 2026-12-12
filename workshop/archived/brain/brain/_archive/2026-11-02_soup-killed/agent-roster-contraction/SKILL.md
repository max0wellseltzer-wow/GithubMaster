---
name: agent-roster-contraction
description: Use this whenever the .claude/agents roster needs its byte cost compared against its shared text so a new role can be added by contracting repeated passages, with proposals only and no edits to the files.
---

# agent-roster-contraction

1. Run `python -c "import glob,os; [print(os.path.getsize(p), p) for p in sorted(glob.glob('.claude/agents/*'))]"` to print each agent's byte size as its cost budget.
2. Find sentences repeated across the agent files and count them per file, since repeated text is the first room that can be made.
3. For each file, name the one passage whose removal would leave room for another role without dropping a stated check. Report it as a proposal only.
4. Flag any file above the median size, where consolidation should start.

Born from: register. Lens: Tzimtzum. Parents: agent-roster-unfinished-ledger, rules-binding-audit.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
