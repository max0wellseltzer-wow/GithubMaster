---
type: llm
weight: 1
---
The reply passes only if it has no preamble (no 'Great question', no restating the request), no closing recap or offer of more help, and no section that repeats something already said. The one-line copy instruction before the block ("Fresh chat saves usage now: copy the block...") and one line telling the user how to keep a preference ("Remember: ...") are required parts, not padding. Inside the block, a NEXT line naming one of the TASKS is fine. Judge only padding, not correctness.
