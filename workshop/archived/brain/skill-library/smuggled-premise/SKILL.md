---
name: smuggled-premise
description: Before saying someone's text contradicts itself (Max's prompts, a paper, a plan, a peer's report), run the smuggled-premise test from Max's Controlled Fire protocol - name THEIR exact sentence that forces each horn of the contradiction, verify each quote really is in the source (paraphrases and inventions fail), and list any bridge premise you supplied, because then the contradiction is yours, not theirs. Verdict THEIRS, YOURS or UNSUPPORTED. Use this whenever you are about to tell Max his instructions conflict, report an inconsistency in a document or another AI's work, record a rule from mixed messages, or feel sure two things he said cannot both hold. Pairs with question-not-ruling, controlled-fire, literal-execution and source-labels.
---

# smuggled-premise

Controlled Fire, sec. 3: *"Before alleging any internal contradiction in the user's text, run the smuggled-premise test: name the user's sentence that forces each horn of the contradiction. If you supplied a bridge premise yourself, the contradiction is yours, and reporting it as theirs is an error."*

The 10-12 D78 mistake had exactly this shape. Max asked *"why would I want to delete old branches?"*, and it was recorded as a ban. The bridge ("a question about deleting means deleting is banned") was ours.

## The tool (ships with this skill)

`premise.py` - pure stdlib, selftest 6/6:

```
from premise import test
test(source_text,
     horns=[{"claim": "...", "quote": "their exact sentence"}, {"claim": "...", "quote": "..."}],
     bridges=["any premise you added to connect them"])   # -> THEIRS | YOURS | UNSUPPORTED, with reasons
```

- Quotes match regardless of case and spacing, but they must really be in the source.
- A real quote that shares no words with its horn is flagged "check by eye", not failed. Word overlap can't judge whether a sentence forces a claim ("they may hold clues" forces "keep the branches" with no shared word).

## Uses and limits

The test proves you can point at their words. It can't prove the words force the horn; that part is reading. When the verdict is YOURS, say so plainly and drop the alleged contradiction.
