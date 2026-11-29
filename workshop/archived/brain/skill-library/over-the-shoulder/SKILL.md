---
name: over-the-shoulder
description: Read an output as a stranger with no context and list undefined acronyms, jargon, dangling references (it, that, the above) and unexplained ids. Use this whenever Max is about to hand a reply, report or doc to someone who was not in the session. Pairs with plain-terms, read-as-human and handoff-pack.
---

# over-the-shoulder

A PERSONA lens of the point-of-view family (engine: pov-core). It reads as someone looking over your shoulder who was never in the session. It flags opaque ids (D71, W6, #41, hex shas), acronyms never introduced as 'Long Name (ACR)' or 'ACR = ...', insider names (snake_case, camelCase, file.ext), paragraphs that open on a pronoun with nothing before them, and pointers to unseen context ('as discussed', 'the above', 'like last time'). The stranger cost is trips per 100 words.

## The tool (ships with this skill)

```
python over_the_shoulder.py --selftest
python over_the_shoulder.py <file|text> [--json]
```
```python
from over_the_shoulder import apply
apply(reply_text)["stats"]["flags"]
```
Example: `[over-the-shoulder] (text) a stranger trips 8 times (42.1 per 100 words): 3 opaque id, 1 undefined acronym, 1 jargon, ...`

## Uses and limits

- A small allow-list (OK, USD, CSV, JSON, ...) is treated as common knowledge. Field-specific acronyms the reader would know are still flagged.
- A pronoun inside a paragraph is assumed to have its referent nearby. Only paragraph openers are checked.
