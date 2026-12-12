---
name: empty-chain-genesis-anchor
description: Use this whenever the agent action chain has no lines yet, to record the content name of its empty genesis and the rule that each later line must link to the name before it.
---

# empty-chain-genesis-anchor

1. Run `python -I -c "import hashlib; print(hashlib.sha256(open('shared/agent_actions.chain.jsonl','rb').read()).hexdigest())"` and report the result. For zero bytes it prints e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855, which is the genesis name.
2. Run `wc -l shared/agent_actions.chain.jsonl` to confirm there are no lines yet, so no entry can point back at anything.
3. For each future line, name it by the sha256 of its bytes and check that it names the line before it, stopping at the genesis name above.

Born from: free-play. Lens: Git and Merkle trees. Parents: chain-tail-link-check, handoff-line-action-count.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
