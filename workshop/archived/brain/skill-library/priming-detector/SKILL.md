---
name: priming-detector
description: Takes the concepts a text mentions first and measures how far they carry into later sentences against a same-frequency baseline, naming the primes that shape what follows and the later items left unprimed. Use this whenever Max reads a brief and wants to know which opening idea steered the rest. Pairs with anchoring-detector, framing-detector, fixation-point and pov-core.
---

# priming-detector

A **subconscious** lens: it asks what the opening put in the reader's head and how far that idea reached. The content words of the first 20% of sentences (stemmed to 5 letters) are the primes. Each prime's carry is the share of later sentences that reuse it. The baseline is how far an average later-introduced word reaches. A prime reused at twice the baseline or more, in at least 30% of later units, is STEERING. Later units with no opening concept at all are listed as UNPRIMED.

## The tool (ships with this skill)

`priming_detector.py` - pure stdlib on pov-core, selftest 7/7. Reads `text` and `plan`. `--opt head=N` sets the opening size.

```
python priming_detector.py brief.md
python priming_detector.py --selftest
```
Example: `[priming-detector] (text) opening = first 1 of 7 units; 67% of later units reuse an opening concept; 1 steering prime(s): volatility`

## Uses and limits

- Use it on a brief, a prompt or a research note to see whether the first framing narrowed everything after it. UNPRIMED units are where fresh thinking happened.
- It sees reuse of words, not of ideas. A synonym ("vol" for "volatility") is a different stem.
- A short text (under about 8 sentences) makes the baseline noisy. Topic words of a focused note will steer by design, so read a STEERING tag as "check whether this was chosen", not "bias".
