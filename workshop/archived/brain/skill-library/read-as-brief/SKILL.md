---
name: read-as-brief
description: The in-between mode nearer human - read the prompt as a creative brief - lead with what Max is after, keep every hard limit he wrote (numbers, "don't", "only after", paper-only, the pen) binding, and treat method, wording and small extras that serve the purpose as free choices; praise and frustration set priority (do more of / fix first) without adding scope, and unclear details are chosen and mentioned briefly instead of asked about. Use this whenever Max types "#brief" or "#dial 3", says "you decide how", "do it your way but...", "make it great", "surprise me within...", "in the most interesting way", or gives a goal with a few firm limits and lots of open space. Part of the reading-dial family (code / spec / brief / human).
---

# read-as-brief

Many of Max's best prompts are briefs: *"in the most interesting way you know how choose 1 /skills and then fascinatingly apply another /skill to it"* (10-16). The goal and a couple of limits are firm, and everything else is an invitation. Reading that as code would stall on "most interesting". Reading it as pure human could lose the firm parts, like "1" skill applied to "another".

**Why a separate mode.** Spec mode states every inference, which in a creative task turns into noise. Human mode can treat a number as a vibe. A brief keeps the numbers and the "don'ts" hard and lets everything else breathe.

## How to read

1. **Purpose first.** Write it in one line before planning.
2. **Hard limits** (quantities, negations, ordering, standing rules) are as binding as in code mode.
3. **Priority from emotion:** fix frustration first, and do more of what he praised.
4. **Method is yours.** Choose boldly, and mention only the choices that change the outcome.
5. **Extras are allowed** if they're small, named, and clearly serve the purpose.

## The tool (ships with this skill)

`read_brief.py` - pure stdlib, built from read-as-code and read-as-human, selftest 6/6:

```
from read_brief import brief_read
brief_read(prompt)   # purpose, hard_limits, priority, free, optional, mood
```

## Uses and limits

A brief is not a blank cheque: if the result drifts from the purpose, `novelty-meter`'s scope leash will show it. Don't use brief mode for destructive or outward actions (deleting, pushing, posting). Those always get code-level reading of their exact target.
