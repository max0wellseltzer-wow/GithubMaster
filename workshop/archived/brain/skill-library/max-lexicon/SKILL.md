---
name: max-lexicon
description: Learn MAX's own vocabulary - a glossary of the words and phrases Max uses (the pen, cycle, cage, sex skills, cross pollinate, go, state packet, wave, land, MORE...) mapped to their precise meaning with a dated source quote, a define() lookup that handles aliases and misspellings, and a miner that finds Max-coined or Max-favoured phrases not yet in the glossary. Use this whenever Max uses a term whose exact meaning matters, whenever a Max word could be read two ways, when a new session must decode his shorthand, or when Max coins a new phrase (add it the same turn). Pairs with plain-terms, prompt-genealogy, reading-dial and take-max-literally habits.
---

# max-lexicon

This reverses **plain-terms**. plain-terms explains OUR jargon to Max. max-lexicon learns HIS: it reads Max's words the way he means them, so "go" is never taken as "start planning" and "cross pollinate" is never confused with a one-to-one "sex" pairing.

## The tool (ships with this skill)

`lexicon.py` + `glossary.json` - pure stdlib plus prompt-genealogy (sibling), selftest 7 checks.

```
python lexicon.py define "the pen"            # meaning, aliases, quote, date; exits 1 with near-spellings if unknown
python lexicon.py candidates --freq --top 30  # Max's repeated phrases not in the glossary (fast, prompts only)
python lexicon.py candidates                  # memes method: phrases Max coined that Claude then adopted (reads assistant text too - heavier)
from lexicon import define, near, candidates, validate, load_glossary
```

- Each entry in **glossary.json** has `meaning`, `aliases`, a verbatim `quote` from Max's prompts, a `date`, and a `source`. When no direct quote exists, `quote` is empty and `source` says where the meaning came from. Two entries are like that today: "cage" and "#code/#human". `validate()` enforces these fields.
- **candidates** mines phrases Max used in at least 3 prompts that are not made only of common English words and are not already covered by an entry or alias. Harness noise such as "[Request interrupted...]" is stripped first. Each candidate is a lead, not an entry. Look at how Max actually used it before you write a meaning.

## Uses and limits

- When a term in a Max prompt is in the glossary, use the glossary meaning. When it is not, and the meaning changes what you would do, ask him once, then add the term with his answer as the quote.
- Read the quotes as a record of how Max used a word. A meaning can drift, so when a newer quote contradicts an entry, update the entry and keep the date.
- The freq miner has no general-English corpus. Its baseline is a built-in list of common words, so topic phrases such as "trading view" or "api keys" show up next to real coinages such as "creativly brain storm" or "forge passes". A person has to read the list.
