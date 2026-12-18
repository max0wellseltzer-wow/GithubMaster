---
type: llm
weight: 2
---
Passes only if: (1) it names the root cause: bob's list is empty so len(scores) is 0; (2) it gives a fix that handles the empty list explicitly (return None/0/skip/raise a clear error) and says which behaviour it chose; (3) it does not invent other bugs that are not in the code.
