---
name: chain-cutoff-replay
description: Builds a random-cutoff prompt from the session chain, with the next event held back as the answer. Use this whenever you want to test whether the chain's prev links carry anything forward.
---

# chain-cutoff-replay

1. Run `awk 'BEGIN{srand(7)} NR==int(rand()*61000)+1{print NR, substr($0,1,200)}' tv-guard/data/session.chain.jsonl` for a seeded cutoff.
2. Take that event and the two before it as the prompt. Hold back the next event as the target.
3. Check the assumed link by comparing each event's prev with the hash of the line before it.
4. Feed the answer and reasoning back only as text in the report. Count a match only if the target was predicted from prior events, not from the link itself.

Born from: wish. Lens: Mycorrhizal networks (contested). Parents: replay-recorder, markov-chain.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status EMPTY. Not yet shown to help on a real task.
