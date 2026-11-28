---
name: agent-ladder-reachability
description: Use this whenever an agent is promoted by its count of confirmed reports, to check how many reports exist and which agents hold a tool that can write one.
---

# agent-ladder-reachability

1. Run `grep -L '^tools:.*Write' .claude/agents/*.md; find agent-reports -type f | wc -l` to list agents with no Write tool and count report files.
2. Compare that count with the 10 confirmed reports the steward needs before a move up.
3. Check whether agent-reports/autonomy exists, since the steward writes only there.
4. Report per agent whether the ladder is reachable and how many test cases its prompt has. Recommend nothing.

Born from: birth-by-use. Parents: ablation-ladder, report-replay.

Status: Read and kept by a living Claude (useful 2, fascinating 2): shows which agents cannot write the reports the autonomy ladder counts, so the ladder is unreachable for them. Commands checked, status PASS. Not yet shown to help on a real task.
