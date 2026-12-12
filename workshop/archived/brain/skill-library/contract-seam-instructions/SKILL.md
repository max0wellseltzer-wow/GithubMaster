---
name: contract-seam-instructions
description: Reads each join between records in the contracts file as an instruction, naming who must do what and when. Use this whenever a field crosses from one record to another and its constraint looks vague.
---

# contract-seam-instructions

1. In CONTRACTS.md, list every field name that appears in two or more tables. Those are the joins.
2. For each join, write one sentence saying who sets it, at what moment, and in what form, using the type and required columns.
3. Flag rows where required is no and the description is one word, like the reason row ending in "why".
4. Report joins with no stated moment. Edit nothing, since the file is generated.

Born from: register. Lens: Mimamsa. Parents: cross-repo-reuse, time-semantics-contract.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.
