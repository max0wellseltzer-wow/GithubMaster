---
name: front-matter-rule-census
description: Checks which idea files declare their own update rule, writers, monitor and sanction in front matter, given an empty action chain. Use this whenever a new kind of file is about to share the memory budget.
---

# front-matter-rule-census

1. Run `wc -c shared/agent_actions.chain.jsonl; grep -c '^update_rule:' brain/ideas/*.md` to confirm the chain is empty and list each idea file with its rule count.
2. For every file showing 0, record who may write it, who would monitor it, and what the first and second sanctions would be.
3. State that with zero bytes in the chain, no monitoring is happening yet.
4. Report only. Add no front matter yourself.

Born from: outside. Lens: Ostrom. Parents: chain-query, own-writes-guard.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
