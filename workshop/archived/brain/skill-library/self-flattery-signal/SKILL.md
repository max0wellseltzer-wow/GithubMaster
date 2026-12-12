---
name: self-flattery-signal
description: Treat the feeling of finding something as the cue to gate, and list what was killed before the find. Use this whenever Claude is about to describe a result as interesting, surprising or clean.
---

# self-flattery-signal

1. Write the exciting claim in one sentence.
2. Write three ways it could be an artifact, such as a shared anchor, a leak or a small sample.
3. Run the cheapest check for each and record the result.
4. Run `pk.py kill LOG ID OUTCOME why` for each failure and `pk.py tally LOG` to print kills per find.

Parents: remove-the-hero (delete the favorite cause) x inner-critic (hardest question per claim) x HONESTY

Status: Method using protocol-kit's commands; not yet tested on this project.
