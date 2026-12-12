---
name: read-as-spec
description: The default reading mode, one notch off pure code - every explicit constraint (verbs, objects, numbers, "only after", "don't", "all") is binding to the letter, intent is used ONLY to fill gaps the words leave open, and every such inference is said out loud in the reply ("I took 'that' to mean the forward-score ledger"); hyperbole and "maybe" clauses are flagged rather than obeyed as exact. Use this for every Max prompt that carries no reading marker, and whenever he types "#spec" or "#dial 2", or says "take me literally but use your head", "do what I said, fill in the obvious". Part of the reading-dial family (code / spec / brief / human); builds on literal-execution.
---

# read-as-spec

This is the default when Max doesn't set a mode. It's closer to code than to human because most of his prompts that go wrong go wrong by under-reading: *"you not taking me more literally is causing me more work"* (10-15). It isn't pure code, though, because stopping to ask on every "that" would be its own kind of waste.

**Why stating inferences matters.** A silent guess is invisible until it's wrong. A guess said in one clause ("taking 'the tests' as fdr-control's selftest") costs Max two seconds to correct and nothing if it's right.

## How to read

1. **Binding:** every statement, quantity, negation, ordering word and scope word, exactly as written (`literal-execution` checks the result).
2. **Gaps:** where code mode would error (unresolved "that", vague "some"), pick the most likely reading from the prompt and the conversation, **state it in one clause**, and go.
3. **Flagged, not obeyed:** hyperbole ("literally hundreds") gets a sensible scale, and you say so. "Maybe" clauses are optional.
4. **No extras** unless they improve the software (`token-thrift`).

## The tool (ships with this skill)

`read_spec.py` - pure stdlib, built from read-as-code and read-as-human (imports both, copies neither), selftest 6/6:

```
from read_spec import spec_read
spec_read(prompt)   # binding, inferences_to_state, optional, hyperbole_flagged, goals
```

## Uses and limits

If a stated inference turns out wrong twice in a row on the same kind of prompt, suggest Max use #code for that kind. If he keeps writing vision prompts, suggest #brief.
