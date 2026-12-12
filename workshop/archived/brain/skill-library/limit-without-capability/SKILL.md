---
name: limit-without-capability
description: Follows the pull between signed limits and the empty capability chain to one count and stops there. Use this whenever a limit is assumed to be backed by a recorded capability.
---

# limit-without-capability

1. Claim: every signed limit has a capability record. Falsified by any limit with none.
2. Run `grep -c -E "^[a-z_]+ *=" tv-exec/limits.toml; wc -l shared/capability.chain.jsonl` to print limit keys, then capability lines.
3. If the second count is 0, the claim is refuted. Stop at that count and follow nothing further.
4. Report only.

Born from: bounded-fascination. Lens: Popper. Parents: limit-headroom, uncommitted-record-sentinel.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
