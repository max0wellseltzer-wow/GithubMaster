---
name: tacit-knowledge
description: Finds actions repeated in a log that no written rule mentions and ranks them by repeat count as unwritten habits. Use this whenever Max compares a session log against a rules file and wants the know-how nobody wrote down. Pairs with rule-miner, scar-to-rule, burn-the-map and pov-core.
---

# tacit-knowledge

A SUBCONSCIOUS lens of the point-of-view family (engine: pov-core). Rules describe what people say they do; logs show what they actually keep doing. This lens reduces each log line to a 'verb object' action, counts repeats, and checks each repeated action against the rules text. Repeated actions that no rule sentence names are tacit habits - candidates for a written rule (scar-to-rule) or for a fix that makes them unnecessary.

## The tool (ships with this skill)

```
python tacit_knowledge.py --selftest
python tacit_knowledge.py <log file|text> [--opt rules=<rules file>] [--opt min_count=2] [--json]
```
```python
from tacit_knowledge import apply
apply("session.log", rules="RULES.md")["findings"][0]["what"]
```
Example: `TACIT: 'restart vpn' done 3x (lines [0, 2, 4]) - no rule mentions it`

## Uses and limits

- Actions come from a fixed list of about 80 common work verbs plus the next content word. Unusual verbs are missed, and the object is only the first noun-like word.
- Lemmas are crude suffix stripping plus a small irregular table (ran, wrote, built...).
- A rule "covers" an action when one rule sentence names both its verb and its object. A rule that paraphrases ("bounce the tunnel") will not match.
- Without a rules file every repeated action is reported as unwritten.
