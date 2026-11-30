---
name: d33-evidence-lookup
description: Use this whenever a proposal says ideas wait for evidence, to look up what evidence the core progress log holds.
---

# d33-evidence-lookup

1. Run `grep -c 'D33' SPEC_PROPOSALS.md` to count how often the rule is invoked.
2. Run `grep -n 'D33' tv-core/progress.txt | cut -c1-160` to print matching progress lines.
3. No output means the silent assumption is unverified. Otherwise quote the lines beside the proposal, as a separate note.

Born from: counterweight. Lens: Brainwriting. Parents: submodule-since-last-look, idea-kill-log.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
