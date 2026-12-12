---
name: agent-mention-ledger
description: Use this whenever a helper agent has been promoted into .claude/agents and you want to see what tv-shapes records about it. The test is a mention count per agent.
---

# agent-mention-ledger

1. Run `grep -o -h -E 'edge-adversary|lean-reader|lean-worker|numbers-auditor|terms-reader' tv-shapes/CLAUDE.md tv-shapes/progress.txt | sort | uniq -c` for mentions per agent.
2. Run `ls .claude/agents` and list every agent absent from that output.
3. For each absent agent, report it as promoted with nothing recorded in tv-shapes.
4. Report the table only. Change no file.

Born from: promotion-tax. Lens: Turing's replacement. Parents: agent-run-record-gap, agent-roster-unfinished-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
