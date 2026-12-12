---
name: tense-sort
description: Sorts every sentence of a text into past fact, present state or future forecast by tense markers and flags tense confusion such as a future certainty justified only by a past result. Use this whenever Max reads a plan, pitch or report and wants to know which claims are evidence and which are predictions. Pairs with smuggled-premise, pov-core and calibration-check.
---

# tense-sort

A **time** lens. It re-reads a text on a time axis: what already happened (evidence), what is true now (state), and what is only predicted (forecast). Text tends to blur the three. "We will launch because the backtest was great" turns a past result into a future certainty, and this lens pulls them apart and flags the sentence.

## The tool (ships with this skill)

`tense_sort.py`: pure stdlib on top of pov-core. Selftest 7/7.

```
python tense_sort.py <file|text> [--json]
python tense_sort.py --selftest
from tense_sort import apply, classify
apply("We will win because we won last year.")   # -> view dict; classify(sentence) -> tense + flags
```

Example (pov-core probe text):

```
[tense-sort] (text) 2 past fact, 4 present state, 1 future forecast; 1 tense-confused sentence(s)
  - [future] We will obviously launch the new screener next week because the backtest Sharpe was 3.4 and it never lost. | forecast rests on a past result; certain forecast
```

Flags: `forecast rests on a past result` (future and past markers joined by because, since or given), `certain forecast` (future plus obviously, never, always or guaranteed), and `mixed past and future`. A plan is read one step per sentence.

## Uses and limits

- Heuristic regex markers, not a parser. Any word of 3+ letters ending in -ed counts as past, minus a short exception list (need, speed and so on) and minus the -ed words that describe: after a determiner, a linking verb or "of" (the revised bars, is measured), or before here or by (used here). Present tense is the default when no marker fires.
- Conditionals ("if X, we stop") read as present. The tense of a quoted speaker is not separated out.
- It marks which claims are forecasts. It does not judge whether a forecast is right; for that, use calibration-check.
