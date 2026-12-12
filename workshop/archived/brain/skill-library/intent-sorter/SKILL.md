---
name: intent-sorter
description: Split Max's message into sentences (and numbered answers like "1-yes 2-no 3-yes if ...") and tag each QUESTION, ORDER, CONDITIONAL (an order or yes behind if/when/once/unless/after), APPROVAL-LIMIT (a yes with only/but/except/not), APPROVAL or STATEMENT, so a question gets an answer instead of an action and a conditional yes gets its condition checked first. Use this whenever a message mixes questions and orders, when Max answers a numbered list, when a "can you ...?" could be read as an order, when he says "a question is a question, not an order", or before acting on any yes that carries a condition. Tags are hints for reading his words, never a replacement for reading them.
---

# intent-sorter

## The problem
Max's rule: "A question is a question, not an order." On 2026-10-26 he answered "1-yes 2-Yes 3-yes if you understand
what the Kraken forward test is for and we have no more reasonable purpose for it" - item 3 is a yes only after a
check, and acting on it like a plain yes would have skipped the check. Mixed messages are where words get misread.

## Procedure
1. `python intent.py "<Max's message>"` or `python intent.py --last 3` (newest transcript).
2. QUESTION: answer it. Do not do the thing unless another sentence orders it.
3. CONDITIONAL: check the condition first and say what you found; act only if it holds. If you cannot check it, ask.
4. APPROVAL-LIMIT: write the limit down next to the plan (consent-scope compares it with what you are about to do).
5. A sentence that could mean two different actions, where the choice matters: ask Max which one (his rule).

## Proof
`--selftest` 10/10 PASS. Live on Max's own words: "you will build every skill you suggested ..." -> ORDER;
"1-yes 2-Yes 3-yes if you understand ..." -> APPROVAL, APPROVAL, CONDITIONAL.

## Limits
Word patterns, not meaning: "never do X" is tagged ORDER (it is a standing rule - send it through rule-edit-gate if
it is going into a file). Sarcasm and tone are not read. Sentences split on . ? ! and on numbered items only.
