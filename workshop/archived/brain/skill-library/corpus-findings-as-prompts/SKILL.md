---
name: corpus-findings-as-prompts
description: Use this whenever the numbered findings in FOR_MAX_corpus_findings.md need rewriting as one-line prompts for a new session. Lists them in chat and writes nothing to disk.
---

# corpus-findings-as-prompts

1. Run `grep -n '^[0-9]\+\.' brain/ideas/2026-11-01_primordial-soup/FOR_MAX_corpus_findings.md | cut -c1-120` from the repo root to list each numbered finding with its line number.
2. Treat each finding as a fragment of an old transcript and rewrite it as a one-line prompt that asks what the corpus shows about that point.
3. Drop any prompt that a later line of the same file already answers.
4. Print the remaining prompts in chat, keeping the finding numbers from step 1.

Born from: wish. Lens: Leonardo's saper vedere. Parents: safe-bulk-edit, living-prompt.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
