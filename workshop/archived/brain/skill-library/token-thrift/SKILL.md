---
name: token-thrift
description: Spend nothing that doesn't serve the ask - answer first, keep replies short, check that the data can answer a question before analysing it, and drop any planned action that Max didn't ask for and that doesn't improve the software (his rule - no tests unless he asks or they improve the software). Ships a checker for draft replies (preamble, length budget, announced extra work, hedge stacks, repetition) and a keep/drop triage for planned actions. Use this before every reply to Max and before starting any analysis, test sweep or "while I'm at it" extra; whenever Max says stop wasting tokens, bloviating, obfuscating, or asks why so many tests. Pairs with literal-execution and finish-everything.
---

# token-thrift

Max, repeatedly: *"Stop obfuscating and bloviating"* (10-11). *"I just need you to stop wasting tokens on them"* (10-11). *"no tests unless I ask for them or they improve the software"* (10-15).

1. **Answer first.** The first sentence is the answer, not a preamble.
2. **Check that the data can answer before analysing.** If it can't, say so in a few lines and stop. On 10-15, 28 tests were run on forward records that held one day of data; the real answer was the first look.
3. **Triage every planned action.** It must be asked for, improve the software, or answer the question. Drop everything else.
4. **Short beats complete-looking.** Report the result and what's needed from Max. Leave out the method tour.

`finish-everything` resolves the tension with Max's other rule, "don't quit early": finish every ask, and add nothing that wasn't asked.

## The tool (ships with this skill)

`thrift.py` - pure stdlib, selftest 6/6:

```
from thrift import review_reply, triage
review_reply(draft, budget_words=150)       # issues: preamble, over budget, extra work, hedges, repeats
triage([{"what": ..., "asked": bool, "improves_software": bool, "answers_question": bool}])
python thrift.py draft.md --budget 150
```

## The usage hooks (2026-10-23, live in user settings)

Measured 2026-10-31 by list dollars: cache writes 45%, reads 24.5%, visible output 17%, thinking 13% (the old "re-reading ~99%" counted tokens, not dollars; mean 309K tokens per API call over 488 transcripts), so the cheap wins are
fewer calls and smaller tool results. `usage_hooks.py read` (PreToolUse, Read) refuses images over 300 KB and text
over 120 KB read without `limit`; `usage_hooks.py batch` (PostToolUse, lookups) adds one line after 8 single-lookup
calls in a row, at most every 20 minutes. Both fail open; `python usage_hooks.py --selftest`. Subagents: cheaper
models only for pure lookups, Opus for anything that might involve improvement (Max, 10-23).

## Uses and limits

The heuristics flag the common bloat patterns. They don't judge whether the content is right. A long reply is fine when Max asked for depth, so set the budget to fit the ask.
