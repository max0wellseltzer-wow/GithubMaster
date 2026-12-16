---
name: remove-the-hero
description: "Extracts the cause and effect sides of the causal statements in a text, deletes the most-cited cause, and tests whether any other statement still explains each outcome. Use when a story credits one hero cause and the user asks 'is that the only explanation', 'what else could explain this', 'did the campaign really cause it', or 'stress-test this causal story'."
---

# Remove the hero

Reads each causal link (because, due to, thanks to, caused, drove, led to, so, therefore, since, if), splits it into cause and effect, picks the most-cited cause (the hero), removes it, and checks each outcome the hero explained: does any other link still explain an effect sharing a word with it? If not, the outcome is ORPHANED and the story rests on the hero alone.

## Run it (pasted text or an uploaded file)

Script in `scripts/remove_the_hero.py`, stdlib only. In the code sandbox:

```
python3 scripts/remove_the_hero.py story.txt
python3 scripts/remove_the_hero.py story.txt --hero campaign
python3 scripts/remove_the_hero.py --selftest
```

Example: `[remove-the-hero] hero 'campaign' drives 2 of 4 causal links; without it 2 outcome(s) are orphaned` then `ORPHANED 'Sales rose' - only 'campaign' ever explained it`.

With no sandbox, do the same by hand: list the causal claims, strike the hero cause, and see which outcomes have no other explanation.

## Limits

- Causal links come from marker words; an implied cause is invisible. The hero is a single word: pass `hero=` for a multi-word cause.
- "Still explained" means a shared word with another link's effect: lexical overlap, not proof the alternative is real.
- For whether the arrow could point the other way, ask separately whether the effect could have caused the "cause".

After the run, for each ORPHANED outcome, ask what else could plausibly explain it and what evidence would tell the candidates apart.
