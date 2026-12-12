---
name: fixation-point
description: Find the term a text keeps returning to (most recurring content word across sentences) and compare it with the stated topic in its title or first line. Use this whenever Max suspects a doc or reply drifted off its stated subject onto a pet concept. Pairs with tunnel-vision-check, rack-focus and depth-of-field.
---

# fixation-point

A SUBCONSCIOUS lens of the point-of-view family (engine: pov-core). What a text says it is about (its heading or first line) and what it keeps looking at can differ. The fixation is the content word present in the most sentences, with a count of how often the text returns to it after leaving it. The verdict is ON TOPIC when the fixation is a topic word. It is DRIFTED when the fixation is not a topic word and sits in at least twice as many sentences as the best topic word. Otherwise it is near topic. Topic words that never appear in the body are listed.

## The tool (ships with this skill)

```
python fixation_point.py --selftest
python fixation_point.py <file|text> [--opt "topic=cache rebuild"] [--json]
```
```python
from fixation_point import apply
apply("C:/Users/Max/.claude/skills/hurst/SKILL.md")["summary"]
```
Example: `[fixation-point] (text) DRIFTED: the text fixates on 'Sharpe' while the stated topic is 'Cache rebuild plan'`

## Uses and limits

- Words are matched on 5-letter stems, so 'cache' and 'cached' merge, and so can unrelated words that share a prefix.
- On a file with YAML frontmatter, the first line is `---` unless there is a markdown heading. Pass topic= in that case.
