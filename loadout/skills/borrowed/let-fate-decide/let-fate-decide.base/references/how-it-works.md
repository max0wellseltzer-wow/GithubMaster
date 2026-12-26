# Let fate decide: how the draw works

## How It Works

### The Draw

The script uses `secrets` for cryptographic randomness:

1. Builds separate Major Arcana (22 cards) and Minor Arcana (56 cards) decks
2. Performs Fisher-Yates shuffles via `secrets.randbelow()` (no modulo bias)
3. Deals the default 12 Houses of the Zodiac spread
4. Each house receives 1 Major Arcana card followed by 2 Minor Arcana cards
5. Each of the 36 cards independently has a 50% chance of being reversed

The default spread records a conservative unordered-card entropy budget
exceeding 100 bits: roughly `log2(C(22,12))` bits from Major Arcana selection,
`log2(C(56,24))` bits from Minor Arcana selection (assuming
`secrets.randbelow()` is cryptographically secure), plus 36 reversal bits. The
exact values are computed and reported in the JSON output under `entropy_bits`.
The actual ordered assignment of cards to houses contains more entropy.

### The Spread

The default spread is **12 Houses of the Zodiac**:

| House | Represents | Question It Answers |
|-------|------------|---------------------|
| 1 | **Self** | How should this work begin? |
| 2 | **Resources** | What values, assets, or constraints matter? |
| 3 | **Communication** | What needs to be clarified or connected? |
| 4 | **Foundations** | What context or dependency anchors the task? |
| 5 | **Creativity** | Where should experimentation or delight shape the work? |
| 6 | **Practice** | What quality, maintenance, or execution concern matters? |
| 7 | **Partnership** | Who or what must this integrate with? |
| 8 | **Transformation** | What risk, shared state, or deep change is present? |
| 9 | **Exploration** | What principle or broader strategy guides the path? |
| 10 | **Calling** | What delivery or long-term outcome is being served? |
| 11 | **Community** | What system, network, or shared aspiration is involved? |
| 12 | **The Hidden** | What blind spot, ending, or unconscious factor matters? |

Within each house, the Major Arcana card sets the archetypal theme and the two
Minor Arcana cards provide practical detail.

For compatibility with older workflows, `draw_cards.py --legacy` returns the
previous 4-card hand, and `draw_cards.py --legacy <count>` returns a custom
hand of 1-78 cards. A positional count without `--legacy` is rejected, because
the new default spread has a fixed shape.

### Reference Files

Each house's meaning is in its own markdown file under [houses/](../houses/).
House files describe how the house applies across technical contexts including
building new projects, vulnerability discovery, correctness verification, and
common audit, verification, domain, failure-class, and stakeholder workflows.

Each card's meaning is in its own markdown file under [cards/](../cards/):

- [cards/major/](../cards/major/) - 22 Major Arcana (archetypal forces)
- [cards/wands/](../cards/wands/) - 14 Wands (creativity, action, will)
- [cards/cups/](../cards/cups/) - 14 Cups (emotion, intuition, relationships)
- [cards/swords/](../cards/swords/) - 14 Swords (intellect, conflict, truth)
- [cards/pentacles/](../cards/pentacles/) - 14 Pentacles (material, practical, craft)

### Interpretation

After drawing, read each house file and each card file, then synthesize
meaning. See [the interpretation guide](INTERPRETATION_GUIDE.md) for the full interpretation workflow.
For cross-domain translation, see
[technical context lenses](TECHNICAL_CONTEXT_LENSES.md).

Key rules:
- Reversed cards invert or complicate the upright meaning
- Major Arcana cards carry more weight than Minor Arcana
- The spread tells a story across all 12 houses; don't interpret cards in isolation
- Map abstract meanings to concrete technical decisions
- In security, audit, and correctness work, use the reading to choose an
  investigation path, then require evidence before accepting or dismissing any
  risk
- **Never output interpretation as a text-only turn.** Include the
  interpretation alongside your next tool call (the action that
  implements the chosen option). Prefer `--content` so all 36 card
  meanings and all 12 house meanings are available from the draw output.

## Example Session (House-Level Fragment)

A real reading synthesizes all 12 houses; the fragment below shows only what
one house contributes so the format is clear. Do not stop after one house in
actual use.

```
User: "I dunno, just make it work somehow"

[Draw cards]
1st House (Self): The Magician (upright), Five of Swords (reversed),
                  Ten of Pentacles (upright)

House contribution: The starting stance is resourceful and tool-rich
(Magician), but the practical details warn against combative edge-case work
(Five of Swords reversed) while still favoring maintainable craft
(Ten of Pentacles). This is one input into the overall reading; combine with
the remaining 11 houses before deciding on an approach.
```

For a quick answer, give 3 bullets: the dominant theme, the main risk or blind spot,
and the next action.
