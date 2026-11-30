---
name: plain-terms
description: Write to Max without unexplained insider jargon - every workspace term (on main, the pen, D-numbers, H4, rebase, sha, submodule, HAC, BH, SPRT, DSR, PBO, look-ahead...) either gets a short plain gloss right next to it or gets dropped. Ships a glossary and a checker that flags unexplained terms in a draft with a ready-made gloss. Use this before every message to Max that mentions git, the pen, decisions, statistics or harness names, and whenever Max asks "what does X mean" (then add X to the glossary). Pairs with token-thrift and receipt-report.
---

# plain-terms

Max: *"I don't know a thing about H4s scoring rules"* (10-11). *"I do not know what on main means"* (10-12).

1. **Gloss or drop.** The first time a term appears in a message, put a few plain words beside it: "landed on main (the shared copy on GitHub)". If it adds nothing, drop it.
2. **Run the checker** on any message with git, pen, decision or statistics words.
3. **Grow the glossary.** When Max asks what something means, add it to `glossary.json` the same turn, so it never needs asking twice.

## The tool (ships with this skill)

`jargon.py` + `glossary.json` - pure stdlib, selftest 7/7:

```
from jargon import scan
scan(draft)        # [{term, at, suggest}] for each unexplained term
python jargon.py draft.md
```

## Analogies (merged from reverse-metaphor)

When a gloss isn't enough, `explain(term)` adds a natural picture from `analogies.json`: a token bucket is *like a neuron's refractory period*, union-find *like water seeping through rock until the wet patches join*. Most of these are the metaphors the 10-15 merge retired as skill *names*. They work better as explanations than as duplicate tools. Add one whenever an analogy lands with Max.

## Uses and limits

It only knows the terms in the glossary. A gloss counts if it sits right beside the term: in parentheses or after a dash or colon.

## See also
Steps Max must follow with his own hands (installs, keys, settings): max-inbox - numbered click-level steps,
each ending in a check, with the key and restart warnings, checked by walkthrough_check.py.

## See also: max-inbox (candidate #60, added 2026-10-16)
- When Max asks "what do I still have to do", run max-inbox first, then write each item in plain terms (and max-inbox for the steps).
