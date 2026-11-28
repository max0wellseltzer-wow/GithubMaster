---
name: agent-roster-unfinished-ledger
description: Measures which agent files in the roster stay deliberately short or open and what filling each gap would cost. Use this whenever you are tempted to complete an agent definition that currently works because it leaves room.
---

# agent-roster-unfinished-ledger

1. Run `wc -l .claude/agents/*.md | sort -n` to rank the five files by length.
2. Run `grep -c -i -E 'todo|unknown|not yet|open question' .claude/agents/*.md` to see which ones admit a gap.
3. For each gap, write what the agent can do now because the line is missing, and what a fix would lock in.
4. Report only. Leave the agent files as they are.

Born from: free-play. Lens: Wabi-sabi. Parents: skill-maestro, blind-spot-sweep.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
