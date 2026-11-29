---
name: attention-tempo
description: Splits a transcript into turns, tags each turn with its topic and measures words, turns, runs and returns per topic plus an attention Gini. Use this whenever Max asks where a session's time actually went or why a conversation drifted. Pairs with transcript-miner, session-ledger and pov-core.
---

# attention-tempo

A **subconscious** lens. It shows where attention actually went, as opposed to where the conversation says it went. A session can feel like it was about X while most of its words went to Y, or keep circling back to one topic. This lens measures that tempo per topic.

## The tool (ships with this skill)

`attention_tempo.py`: pure stdlib on top of pov-core. Selftest 6/6.

```
python attention_tempo.py <transcript file|text> [--opt topics=8] [--json]
python attention_tempo.py --selftest
from attention_tempo import apply; apply("Max: ...\nClaude: ...")
```

Example (planted transcript in the selftest):

```
[attention-tempo] (text) 5 turns, 2 topics, 2 topic switches; most attention on 'lunch' (57%); attention Gini 0.07
  - lunch: 57% of words over 2 turn(s), longest run 2, came back 0 time(s)
  - cache: 43% of words over 3 turn(s), longest run 2, came back 1 time(s)
  - speaker Max: 82% of words
```

Turns are `Speaker:` lines, else paragraphs, else sentences. Topics are the most frequent content words that recur in 2+ turns. Each turn takes the topic word it uses most, and a turn with no recurring word goes to "(other)". Each topic gets its share of words, turn count, longest run and returns. Each speaker gets a word share.

## Uses and limits

- Words stand in for time; real timestamps are not read. A single-word topic tag misses synonyms ("cache" and "rebuild" count as different topics).
- On a short document that is not a conversation, most turns land in "(other)". That result is honest, not a bug.
- For mining decisions out of a transcript, use transcript-miner.
