---
name: predictive-topic-retrieval
description: Use this whenever brain/library/topics.txt needs a check of whether its predictive processing lines match any fetched record. Reports matches only and changes nothing.
---

# predictive-topic-retrieval

1. Run `grep -n -i 'predict' brain/library/topics.txt | cut -c1-120` from the repo root to list each topic line that carries the subject.
2. Run `grep -c -i 'predict' brain/library/fetched.tsv` to count fetched records whose file or url names the subject.
3. For each topic line, state whether any fetched record matches it, and label the subject a mechanism only where a record shows it operating.
4. Note any unmatched topic line that gets the same pickup as matched lines, since that reverses the sense of a topic earning its place. Print the findings in chat.

Born from: fascination. Lens: Vineyard workers (Matthew 20). Parents: fetch-log-dating-check, fetched-host-cage.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
