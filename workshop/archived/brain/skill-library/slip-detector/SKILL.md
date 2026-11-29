---
name: slip-detector
description: Finds typos (one edit from a word used elsewhere), doubled words and self-corrections, and ranks the sentences where slips cluster as rushed or loaded points. Use this whenever Max reads a fast-written prompt or note and wants the spots written in a hurry. Pairs with pressure-marker, edit-distance, gut-check and pov-core.
---

# slip-detector

A **subconscious** lens: it reads the trace a hurried hand leaves. The text's own vocabulary is the dictionary. A word used once that is one Damerau edit from a word used 3 or more times, in a finger-slip way (neighbouring key, doubled letter, swapped letters), is a TYPO. Both frequencies count: a slip is a rare form next to a frequent form. Two forms that each occur 2 or more times are both real, and a small list of common English pairs (maker/marker, fred/feed, trial/trail, rest/test...) is never flagged. A deletion-neighbourhood index keeps this fast. It also finds DOUBLE words ("the the") and CORRECTIONS (I mean, sorry, or rather, scratch that, *word, ~~struck~~). Sentences with two or more slips are the RUSHED points.

## The tool (ships with this skill)

`slip_detector.py` - pure stdlib on pov-core, selftest 8/8. Reads `text` and `plan`.

```
python slip_detector.py C:/Autotrade/MAX_PROMPTS_2026-10-11.md --kind text
python slip_detector.py --selftest
```
```
from slip_detector import apply, typos, damerau1   # typos(words) -> {rare word: frequent word}
```
Example (real prompt archive): `[slip-detector] (text) 14 slip(s) in 3974 words (0.35 per 100): 3 typo, 9 doubled, 2 self-correction; 2 rushed sentence(s) (#116, #146)` (typos literlly, reallly, ffully; the real words record and write are no longer flagged)

## Uses and limits

- Use it on a long prompt or note written fast. RUSHED sentences are where to ask "did you mean...?" before acting, and where the writer cared most or had least time.
- With no full dictionary, a rare real word one edit from a word used 3+ times and missing from the common list can still show as a typo. When the misspelling is the more frequent form, the arrow points the wrong way (record ~ recored).
- A typo whose correct form appears only once or twice is not flagged; the frequency rule trades those for fewer false alarms.
- Typos in words used only once with no frequent twin are invisible.
