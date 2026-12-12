---
name: negotiation-table
description: Extracts each party's position, interest and fallback from a text and computes the zone of agreement when both sides state numeric limits. Use this whenever Max reads a deal, a dispute or two sessions wanting different things. Pairs with counterparty-view, opponent-lawyer, exchange-places and pov-core.
---

# negotiation-table

A VANTAGE lens of the point-of-view family (engine: pov-core). It lays a text out as a negotiation. Each sentence is credited to its first actor and filed as a POSITION (wants, offers, demands), an INTEREST (because, so that, needs) or a FALLBACK (otherwise, walk away, alternative). One sentence can fill several slots. Floors ("at least 100") and ceilings ("at most 120") give the zone of possible agreement, or the gap when there is none. A party with no known fallback is the one that can be pushed.

## The tool (ships with this skill)

```
python negotiation_table.py --selftest
python negotiation_table.py <file|text> [--json]
```
```python
from negotiation_table import apply
v = apply(deal_text); v["stats"]["zopa"], v["stats"]["no_fallback"]
```

Example: `[negotiation-table] (text) 2 parties at the table; no known fallback for Bolt; zone of agreement 100..120`

## Uses and limits

- A party is the first actor-like word in a sentence (a Capitalised name, we, they). A capitalised word that opens a sentence counts only if the text also capitalises it mid-sentence or a position word follows it (wants, offers, will pay). Pronoun chains across sentences are not resolved.
- Limits are read only from at least / at most phrasing. Prices stated any other way are missed.
- Reads text and plans. It needs two parties.
