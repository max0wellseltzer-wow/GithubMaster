---
name: already-answered-in-readbacks
description: Searches the instruction text in shared/readbacks.chain.jsonl for a question's key words before asking Max again, and says how little the chain covers. Use this whenever you are about to ask Max a question.
---

# already-answered-in-readbacks

1. Pick two or three key words from the question and run `grep -i -E 'memory|sweep' shared/readbacks.chain.jsonl`, swapping in your own words; each hit line shows body.instruction with its seq, time and project.
2. Read the matching reading beside each printed hit.
3. Run `wc -l shared/readbacks.chain.jsonl` and state coverage: 16 instructions, 2026-10-06 to 10-09, four projects, so no hit does not mean unanswered.
4. With no hit, name DECISIONS.md or the transcript archive as the next place and stop.

Born from: empty-regions. Lens: pilot. Parents: metaphor-questions, screener-ask.

Status: Method judged by a living Claude (Max, 2026-11-05; useful 2, fascinating 1; Max spot-checks a sample). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
