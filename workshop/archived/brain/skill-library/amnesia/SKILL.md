---
name: amnesia
description: Strips the reader's prior context from a text by flagging dangling pronouns, back-references, unexplained IDs and first-mention definite phrases and reports a stand-alone score with the amnesiac version. Use this whenever Max writes a handoff, a mailbox post or a memory file that a fresh reader must understand. Pairs with handoff-pack, beginners-eye, plain-terms and pov-core.
---

# amnesia

A **vantage** lens: the reader who remembers nothing and has only this text. It flags what such a reader cannot resolve:
- a sentence-initial pronoun in the opening sentence;
- an unnamed source ("they say");
- a back-reference (again, as discussed, the old, still);
- a code like D161 or #41 that the text never explains;
- "the X" at the first mention of X (weight 0.25).

The stand-alone score is 1 minus the weighted flags per sentence. The amnesiac version shows each strong flag as [?].

## The tool (ships with this skill)

`amnesia.py`: pure stdlib on top of pov-core. Selftest 7/7.

```
python amnesia.py <file|text> [--json]
python amnesia.py --selftest
from amnesia import apply; apply("It broke after D161 as discussed.")   # 3 flags, all shown as [?]
```

Example (pov-core probe text):

```
[amnesia] (text) stand-alone score 0.36: 3 unresolvable references and 6 assumed definites in 7 sentences
  - definite  'the new screener' assumes the reader knows which one
```

## Uses and limits

- An ID counts as explained only when the text follows it with "(", "=", ":", "is" or "means". A glossary elsewhere does not count, by design.
- The definite-phrase rule is noisy ("the data" is often fine), which is why it carries a quarter weight.
- It does not resolve pronouns inside the text beyond the first sentence. Use it for handoffs and posts, not for literary prose.
