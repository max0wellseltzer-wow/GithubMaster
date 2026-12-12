---
name: past-self
description: Compares a current statement with an older one on the same subject and measures stance drift - shared topics whose polarity, certainty or numbers changed, dropped topics and new topics - as one drift score. Use this whenever Max asks whether he or a session has changed its mind, or two versions of a rule or plan disagree. Pairs with pov-core, diff-patch, rule-conflict and historian-eye.
---

# past-self

A **time** lens that looks backwards. It sets "then" next to "now" and compares them topic by topic, not line by line. For every content word the two versions share, it compares the sentences that carry it on three axes: polarity (did a negation appear or vanish), certainty (absolutes minus hedges) and the numbers. Topics said only then are DROPPED and topics said only now are NEW. The drift score counts shifted topics plus half the dropped and new topics, over all topics.

## The tool (ships with this skill)

`past_self.py` - pure stdlib on pov-core, selftest 7/7. Reads `text` and `plan`.

```
python past_self.py now.md --opt old=then.md       # two files
python past_self.py both.md                         # one file split at a line of --- or ===
python past_self.py note.md                         # no separator: first half vs second half of the text
python past_self.py --selftest
```
Example: `SHIFTED 'crypto': polarity flipped to negative` and `SHIFTED 'sharpe': numbers [1.1] -> [0.4]`

## Uses and limits

- Use it on two versions of a memory file, a decision row before and after, or an old and new state packet.
- Topics are single keywords from the top-25 of each side. A synonym swap ("dead" for "refuted") shows as a dropped topic plus a new one, not as a shift.
- It cannot tell a changed mind from a changed subject. The score is a pointer for a human read, not a verdict.
