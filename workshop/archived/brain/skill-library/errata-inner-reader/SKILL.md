---
name: errata-inner-reader
description: Runs a reflective pass that reads only the errata and reaches every other file through the parent as written requests. Use this whenever errata claims need a second look without the reader touching tests or plants itself.
---

# errata-inner-reader

1. Read only tv-harvest/errata.md. Split at entry boundaries, not fixed line counts, and state the entry count.
2. Write per entry what it says happened and what it assumes.
3. Do not open any file an entry names, such as tests/test_grounding.py or tests/plants/grounding_review_2026-10-29.json. Write each as a numbered request to the parent with the exact check wanted.
4. Return reflections and requests together. Edit nothing.

Born from: wish. Lens: Zhuangzi's skilled butcher. Parents: paper-only, limit-touch-without-trade-through.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 1). Not yet run on real work.
