---
name: confabulation-check
description: Finds because and so explanations in a text and flags each one that has no linked evidence such as a number, a file path, a link or a named test. Use this whenever Max reads an explanation of why a job failed or a result moved and wants the unsupported stories flagged. Pairs with swap-cause-effect, source-labels, prove-the-read and pov-core.
---

# confabulation-check

An EPISTEMIC lens of the point-of-view family (engine: pov-core). Minds, human and model, produce fluent reasons after the fact. This lens finds every explanation marker (because, due to, so, therefore, that's why...), splits the sentence into effect and offered cause, and looks for evidence: a number, a path, a URL, a test name, a commit hash, a line reference, a quote or a witnessing verb (log shows, measured, reproduced). Each explanation is graded SUPPORTED, EFFECT-ONLY (the evidence describes what happened, nothing backs why) or UNSUPPORTED.

## The tool (ships with this skill)

```
python confabulation_check.py --selftest
python confabulation_check.py <file|text> [--json]
```
```python
from confabulation_check import apply
[f["what"] for f in apply("postmortem.md")["findings"] if f["grade"] == "UNSUPPORTED"]
```
Example: `UNSUPPORTED: 'The job failed' <- 'because' <- 'the VPN dropped' (no number, path, test, link or witness anywhere near it)`

## Uses and limits

- Evidence is detected by form, not checked. A made-up number still counts as SUPPORTED; follow with numbers-pass or prove-the-read.
- One marker per sentence (the first found).
- A non-number witness in the next sentence also supports a because. Evidence further away is not linked.
