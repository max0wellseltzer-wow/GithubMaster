# Proposal (not applied): rules-ledger brace @when

Max owns braces; this is bench only. Note: the brace was already cut on 2026-12-18 (commit 19a5431a). This measures
it as it was (19a5431a^) and a trigger to use if it is ever brought back.

## Change
```
now:      @when house rules hold every change later session conventions constraints
proposed: @when rules conventions constraints constitution contract guidelines invariants
```
Drop the everyday words (house, hold, every, change, later, session); keep only words that name a rule set. NEED=2
is unchanged, so a prompt must name rules twice ("the rules and conventions") to be handed the ritual.

## Measured (`python -B rules_ledger_bench.py` on ~/.claude/projects/-home-user-GithubMaster, main + subagent transcripts)
11 typed prompts (7 Max, 4 coordinator task prompts); other braces present, scored by guide_brace.reply.

| trigger | fires | bytes | false |
|---|---|---|---|
| now | 3 | 1,203 | 3/3 (100%) |
| proposed | 0 | 0 | - |

Judging rule: a fire fits only when the person's own ask is to carry a named set of rules/constraints across many
parts or sessions. All 3 fires were bench/research task asks that matched on every/session/change/hold; none asked
to hold rules. Sanity: "follow the house rules and conventions on every part" still fires under the proposal.

Limit: small corpus (11 prompts, this cloud only). Re-run on Max's desktop transcripts before deciding.
