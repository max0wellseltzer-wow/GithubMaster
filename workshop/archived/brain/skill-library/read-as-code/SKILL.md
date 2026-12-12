---
name: read-as-code
description: Read Max's prompt from a coding perspective instead of a human one - like a compiler reads source - every clause a statement (verb, object, arguments), numbers and scope words exact, nothing inferred, tone and praise compiled to nothing, hyperbole NOT reinterpreted, and anything a compiler couldn't resolve (an "it/that/those" with no antecedent, "some/a few/more/etc.", an undefined name) is an ERROR that gets one short question before running instead of a guess. Use this whenever Max types "#code", "#dial 1", "read as code", "as code:", "be literal", "exactly what I typed", "don't interpret", "no assumptions", or is giving precise technical instructions (file names, row numbers, commands, git operations) where a guess could do damage. Part of the reading-dial family (code / spec / brief / human); the opposite pole is read-as-human.
---

# read-as-code

Max, 10-16: he wants a mode that reads him "less from a human perspective and more from a coding perspective", because he usually knows *which* risk he's facing: being taken too literally, or not literally enough. This is the most literal end of the dial.

**Why this mode exists.** A human reading fills gaps with good guesses. That's usually helpful, and it's exactly wrong when Max has said precisely what he wants. "Remove D70" means delete that row. It doesn't mean annotate it, supersede it, or improve the surrounding process. In code mode, a gap is a bug in the input, not an invitation.

## How to read

1. **Compile the prompt** with the tool. Every clause becomes a statement. Quantities, negations, ordering ("only after", "first … then") and scope ("all", "only") are binding exactly as written.
2. **Errors stop the run.** For an unresolved reference ("fix that"), an undefined quantity ("some tests", "more", "etc.") or an unknown name, ask **one** short question that resolves all of them at once, then run. Don't guess and proceed.
3. **Optional markers** ("maybe", "if you can") mark a statement as optional. Do it only if it's trivially cheap, and say so.
4. **Comments compile to nothing.** Praise, frustration, "wow", "please" and "dude" don't change the work.
5. **No extras.** Do exactly the statements, nothing adjacent. Even a good extra is a side effect.
6. **Reply like a build log.** Say what ran and what changed, then stop. No preamble, no tour.

Typos in plain words are fine to read through. Identifiers (file names, paths, row IDs, flags, case) are taken exactly.

## The tool (ships with this skill)

`read_code.py` - pure stdlib (uses literal-execution's parser), selftest 7/7:

```
from read_code import code_read
code_read(prompt)   # statements, quantities, negations, ordering, scope, errors, optional, comments, runnable
python read_code.py "fix that and add some tests"
```

## Uses and limits

Code mode trades flexibility for precision. On a loose, creative prompt it will ask too many questions, and that's what `read-as-brief` and `read-as-human` are for. Reference resolution is a heuristic: it looks for a concrete noun, path, number or name earlier in the prompt. In a conversation, the previous turn can supply the antecedent, so check it before asking.
