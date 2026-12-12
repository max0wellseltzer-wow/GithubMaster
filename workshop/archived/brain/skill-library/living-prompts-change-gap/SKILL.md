---
name: living-prompts-change-gap
description: Confirms that living_prompts has no change-control rows in the writer chain, then lists the rarest labels as behaviors nobody repeats. Use this whenever a folder lacks a recorded change path.
---

# living-prompts-change-gap

1. Run `grep -c "living_prompts" shared/writer.chain.jsonl` to confirm the 0 mentions across 805 rows.
2. Run `grep -o '"label":"[^"]*"' shared/writer.chain.jsonl | sort | uniq -c | sort -n | head -8` to see the rarest labels, ignoring the goal of common ones.
3. Run `grep -o '"via":"[a-z]*"' shared/writer.chain.jsonl | sort | uniq -c` and propose, in a note only, which fields a living_prompts change row would reuse.

Born from: empty-job. Lens: Novelty search. Parents: living-prompt, chain-query.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
