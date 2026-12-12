---
name: tip-of-tongue
description: Finds vague placeholders such as that thing, somehow, stuff or etc and lists what each leaves unnamed with candidate fillers from nearby key terms. Use this whenever Max writes a spec or a prompt and wants every unnamed referent pinned down. Pairs with plain-terms, read-as-spec, negative-space and pov-core.
---

# tip-of-tongue

An **epistemic** lens: it finds the words that stand in for something the writer did not name. Each placeholder family says what kind of thing is missing: that thing or stuff (an object), somehow (a method), somewhere (a place), someone (an actor), sometime (a time), etc (the rest of a list, with the items before it shown as the pattern to continue), the usual (a shared assumption), kind of (a precise term), that one (a referent). An "It" that opens a sentence after one naming two or more things is an ambiguous antecedent. Candidate fillers come from the nearby key terms.

## The tool (ships with this skill)

`tip_of_tongue.py` - pure stdlib on pov-core, selftest 7/7. Reads `text` and `plan`.

```
python tip_of_tongue.py prompt.md
python tip_of_tongue.py --selftest
```
Example: `'etc.' leaves REST OF A LIST unnamed in #1: Fix the cache, the screener and the forward record etc.  -> candidates: fix, cache, screener, forward; continue the pattern of: Fix the cache | the screener | the forward record`

## Uses and limits

- Use it on a spec, a prompt to a subagent or a brief before handing it over. Each finding is a question to answer in the text.
- The candidates are guesses from nearby words, not the referent. Only the writer knows what "that thing" was.
- Pattern lists are English and heuristic. "something" in "something like 5 bps" is a false hit, and pronouns other than a sentence-opening It, This or That are not traced.
