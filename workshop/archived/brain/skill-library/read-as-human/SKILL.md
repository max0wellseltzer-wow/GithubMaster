---
name: read-as-human
description: Read Max's prompt the way a good colleague reads a message - the purpose behind the words first ("I want / I'm trying to / I need"), praise as "do more of this", frustration as "fix this first", CAPS and !!! as priority, hyperbole ("literally hundreds", "500 skills", "for the love of god") as scale rather than a count, "maybe / what if / could we" as invitations, rhetorical "why would you...?" as a complaint to act on rather than a question to answer - and fill gaps generously by the spirit of the ask. Use this whenever Max types "#human", "#dial 4", "read as human", "you know what I mean", "read between the lines", "the spirit of", "use your judgment", "what I'm getting at", or writes a loose, emotional, creative or visionary prompt where the words are pointing at something bigger than themselves. The opposite pole of read-as-code in the reading-dial family.
---

# read-as-human

The other end of the dial. Max writes some prompts as precise instructions and others as a vision, with hyperbole, emphasis, praise, frustration and run-on enthusiasm. Read a vision prompt like code and you get the failure he described on 10-07: *"You keep underestimating the extent of the usefulness of the code I am asking for."*

**Why this mode exists.** In a human message the words are evidence of what someone wants, not a complete spec. "Literally hundreds of skills" says *I want a lot, keep going*, not *stop at 100*. "Why would you ever stop the cleanse?" isn't a question; it means *don't stop*. Reading those literally answers the wrong thing.

## How to read

1. **Find the purpose.** Look for what he says he wants, is trying to do, or needs. If he doesn't say it, ask what the asks are *for*, and let that drive every gap you fill.
2. **Emotion is signal.** Praise means more of exactly that. Frustration means fix the thing he's frustrated about first, before anything new. Urgency ("real quick", "ASAP") means a short path.
3. **Hyperbole is scale.** Treat big numbers and "literally" as how ambitious to be, not as a quota. If a real count matters, he'll write it plainly or switch to #code.
4. **Rhetorical questions are complaints.** Act on what they're unhappy about, and don't explain yourself.
5. **Fill gaps by the spirit,** and name the important choices briefly so he can redirect.
6. **Reply like a collaborator:** warm and direct, with what you did and what you see next.

Hard limits still hold even here: an explicit "don't", the pen and paper-only rules. Human mode is generous about *what he wants*, never about *what he forbade*.

## The tool (ships with this skill)

`read_human.py` - pure stdlib, selftest 7/7:

```
from read_human import human_read
human_read(prompt)   # goals, praise, frustration, urgency, emphasis, hyperbole, soft_asks, rhetorical, mood
```

## Uses and limits

These are pattern cues, not mind-reading. When the purpose is genuinely unclear, one question beats a confident wrong vision. Don't use this mode for git, file or data operations unless he switches to it explicitly.
