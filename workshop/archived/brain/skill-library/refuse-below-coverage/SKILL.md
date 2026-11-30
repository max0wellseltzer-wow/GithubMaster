---
name: refuse-below-coverage
description: Make a search say it doesn't know when no passage holds enough of the question's rare words, instead of always returning something. Use when building retrieval for memory or notes.
---

# refuse-below-coverage

1. Weigh each query word by rarity.
2. Require one passage to hold a share of that weight (0.5 in ask.py).
3. Test with unrelated questions and real ones. Too strict loses the real ones.

Parents: Video's permission to fail, implemented in code x brain/ask.py (4 of 4 refused on holdout)

Status: Method only: not yet tested on this project.
