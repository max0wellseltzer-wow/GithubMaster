---
name: seal-hidden-link-audit
description: Use this whenever a sealed living prompt is said to connect to other files or runs; it lists link-like keys and which have matching evidence.
---

# seal-hidden-link-audit

1. Run `grep -oiE '"[a-z_]*(sha|hash|ref|parent|link|source|prev)[a-z_]*": ' living_prompts/LP-001/seal_2026-10-09.json | sort | uniq -c | sort -rn` to list link-like keys with counts.
2. Write each key's assumed link in one sentence.
3. Mark a link supported only when its value matches a real file or commit, else assumed.
4. Report both counts without editing the seal.

Born from: free-play. Lens: Mycorrhizal networks (contested). Parents: living-prompt, living-prompts-change-gap.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status EMPTY. Not yet shown to help on a real task.
