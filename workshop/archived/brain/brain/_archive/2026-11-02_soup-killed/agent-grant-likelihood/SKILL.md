---
name: agent-grant-likelihood
description: Use this whenever agents in .claude/agents are trusted by their names, to weigh each role name against the tools it was granted.
---

# agent-grant-likelihood

1. Prior, a file named reader holds no write grant.
2. Run `grep -H -E '^(name|tools|model):' .claude/agents/*.md`.
3. A reader listing Write or Edit is evidence far likelier if the name misleads than if it is true. Say how much.
4. Report only, change nothing.

Born from: birth-by-use. Lens: Bayes. Parents: agent-run-record-gap, agent-tool-grant-minimal.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
