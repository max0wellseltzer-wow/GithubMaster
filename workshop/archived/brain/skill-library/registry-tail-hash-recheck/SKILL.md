---
name: registry-tail-hash-recheck
description: Re-runs one recorded check command and compares its output tail hash with the stored output_tail_sha256. Use this whenever a registry receipt is the only evidence that a check passed.
---

# registry-tail-hash-recheck

1. Show the newest check row's stored hash and commands with `grep '"kind":"check"' shared/registry.chain.jsonl | tail -n 1 | grep -oE '"(cmd|output_tail_sha256)":"[^"]*"'`.
2. Run only the narrowest listed cmd in its project folder and pipe its tail through sha256sum.
3. Print the new hash beside the stored output_tail_sha256; a mismatch may only mean the tail window differs.
4. Record a debt line if the decider could not be run.

Born from: round-one. Lens: pilot. Parents: card-build-receipt, gate-registry.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
