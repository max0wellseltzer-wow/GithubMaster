---
name: hedge-placement-check
description: Check that hedges sit on the claims that earned them and not on safe or trivial ones. Use this whenever a reply is full of maybe and likely but still states a risky claim flatly.
---

# hedge-placement-check

1. Highlight each hedge and each flat assertion in the draft.
2. Pair each assertion with its evidence line.
3. Move hedges to assertions without evidence and remove them from sentences with a measured output.
4. Run `pk.py overclaim FILE` on the result to catch flat strong words.

Parents: tense-sort (tense and certainty markers) x psychophysicist (response bias in confidence wording) x HONESTY

Status: Method using protocol-kit's commands; not yet tested on this project.
