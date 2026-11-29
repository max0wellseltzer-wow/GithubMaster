---
name: cost-to-whom
description: Tabulates the costs and benefits a text assigns to each named party and names the party that pays the most net cost. Use this whenever Max weighs a plan or rule and wants to know who actually carries its price. Pairs with counterparty-view, veil-of-ignorance, raci-view and pov-core.
---

# cost-to-whom

A VALUE lens of the point-of-view family (engine: pov-core). It follows the bill. Every sentence with cost words (cost, pay, lose, fail, wait, bps, fee) or benefit words (gain, save, win, fast, wants) credits them to the parties it names: pronoun groups, role nouns (user, team, session, job) and capitalised names. Costs in sentences that name nobody are booked to "nobody named", a price someone pays without being named. Items with party, cost and benefit numbers are summed directly.

## The tool (ships with this skill)

```
python cost_to_whom.py --selftest
python cost_to_whom.py <file|text|json> [--json]
```
```python
from cost_to_whom import apply
apply("The new rule saves us an hour. Users pay the fee and wait longer.")["stats"]["payer"]   # 'user'
```
Example: `[cost-to-whom] (text) 5 parties; biggest net payer we, biggest net gainer Max`

## Uses and limits

- Word counting, not magnitudes: "lose a day" and "lose a fortune" weigh the same. Use items mode for real numbers.
- Every party in a sentence gets the whole sentence's cost or benefit. A capitalised noun such as a metric name ("Sharpe") can show up as a false party.
