---
name: standing-duty-inheritance
description: Use this whenever readbacks hold open-ended instructions, to count phrases that bind later sessions and ask which have no stated end, applying only trace-or-discard and residual uncertainty from the stack.
---

# standing-duty-inheritance

1. Run `grep -o -i -E "(keep [a-z ]{0,20}|when idle|repeatable|every [a-z]+)" shared/readbacks.chain.jsonl | sort | uniq -c | sort -rn`.
2. Trace each phrase to its seq among the 16 lines. A phrase that cannot be traced is discarded from the count.
3. Ask what a session many handoffs later inherits from it, and whether any line says when it stops.
4. State the residual uncertainty, since grep sees wording only. No output means every instruction is one-shot and nothing is inherited.

Born from: borrowed. Parents: controlled-fire, readback-unanswered-instructions.

Status: Read and kept by a living Claude (useful 2, fascinating 2): finds open-ended orders like keep going and when idle that later sessions inherit with no stop; a real and uncovered question. Commands checked, status PASS. Not yet shown to help on a real task.
