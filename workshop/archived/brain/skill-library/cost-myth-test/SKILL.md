---
name: cost-myth-test
description: Test a claim about token or time cost with measured numbers before repeating it - "installed skills cost no tokens", "archiving 52 skills saves tokens", "this hook is cheap", "the new setting cut usage" - and save the TRUE/FALSE answer with its numbers in claims.jsonl so nobody has to ask again. `listing` measures the skill list Claude Code sends at every session start (skill_listing attachments: skill count vs ~tokens), finds the caps where more skills add no tokens, and prices N skills; `record` judges any before/after pair; `list` shows past answers. Use this whenever Max or a session states or asks what something costs in tokens, before claiming a cleanup saved tokens, before archiving or installing many skills, and when an old cost answer may be stale. Hook token costs: use hook-cost-ledger, then `record` its numbers here.
---

# cost-myth-test

## The problem
2026-10-26 a session said installed skills take no tokens. Max asked whether that was true and whether his hooks
cost more than they save. Neither answer had numbers, and the next session would have to ask again.

## Procedure
1. `python -I cost_myth.py list` - already answered? Quote it with its date; re-measure if it is old.
2. Skill-list claims: `python -I cost_myth.py listing --days 14 --delta 52 --save`.
3. Any other claim: measure before and after with a real command, then
   `python -I cost_myth.py record "the claim" --before X --after Y --expect lower --unit tokens --how "the command"`.
4. Tell Max the verdict with the numbers and how they were measured. Don't round a FALSE into "mostly true".

## Proof
`--selftest` 10/10 PASS. Live 2026-10-27, 14 days, 134 session starts: FALSE - the listing averaged ~9,194 tokens
at every session start. Under a cap it grows ~8 tokens per skill (52 skills ~420 tokens). It stops growing at
caps: ~7,490 tokens for 12 skill counts (211..992 skills) and ~22,476 for 7 counts (742..1033). At a cap, more
skills cost no tokens but push descriptions out, so skills get harder to find. Saved in claims.jsonl.

## Limits
Tokens are chars/4, not the tokenizer. A "cap" is 3+ skill counts landing within 0.5% of one size; one with only
3 counts (the ~9,730 one) may be chance. Which cap a session gets is Claude Code's choice (it varies by session
and model), not something this script can see. Only the first listing per session is counted; mid-session
additions are not.

D202 limits this skill: cut only what a measurement shows changes nothing, and never cut a check to save money. Memory counts as a cost.
