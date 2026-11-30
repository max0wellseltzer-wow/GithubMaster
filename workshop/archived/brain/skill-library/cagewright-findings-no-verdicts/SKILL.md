---
name: cagewright-findings-no-verdicts
description: Lists the numbered findings in the corpus letter and counts the decision ids tv-lens cites, with no verdicts. Use this whenever Max asks what is still open in the primordial soup findings.
---

# cagewright-findings-no-verdicts

1. The obvious skill is a resolver that picks answers and marks the send decision done. It is banned here.
2. Cage: output only titles and counts, never a recommendation, edit or send action.
3. Run `grep -o '^[0-9]*\. \*\*[^*]*\*\*' brain/ideas/2026-11-01_primordial-soup/FOR_MAX_corpus_findings.md` to list the finding titles.
4. Run `grep -o 'D[0-9][0-9]*' tv-lens/progress.txt | sort -u | wc -l` and report that count beside the titles.

Born from: cagewright. Lens: Promptbreeder. Parents: cross-cutting-check, findings-name-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
