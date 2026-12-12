---
name: customer-eye
description: Split a text's sentences into feature claims and user-outcome claims, report the ratio and the features left without any so-what. Use this whenever Max writes a pitch, a venture page or a release note. Pairs with plain-terms, demand-scan and second-person-mirror.
---

# customer-eye

A **value** lens from the customer's chair. It sorts each sentence into one of three kinds:

- a **FEATURE** claim: what the thing is, uses or has;
- a user **OUTCOME**: what changes for the person in time, money, risk or effort;
- **CONTEXT**.

It reports the ratio of features to outcomes. It marks each feature that shares no content word with any outcome sentence as having "no so-what anywhere".

## The tool (ships with this skill)

```
python customer_eye.py <file|text> [--json]
python customer_eye.py --selftest
```

```python
from customer_eye import apply
v = apply("The screener uses a nightly cache. It saves you two hours a day on the screener.")
```

Example summary: `features to outcomes 5:0; 5 feature claim(s) never tied to what the reader gets; the text never says what changes for the reader`

## Uses and limits

- The labels come from marker words, a heuristic. A sentence that delivers an outcome in technical words reads as a feature.
- "Paid off" means only that the feature shares a word with some outcome sentence, not that the outcome is true.
- For ventures it measures the pitch, not demand. Use demand-scan for demand.
