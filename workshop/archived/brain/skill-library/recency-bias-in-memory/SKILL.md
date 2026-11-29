---
name: recency-bias-in-memory
description: Measures whether recent notes get more weight in the index than older ones. Use this whenever the brain's search returns mostly new notes.
---

# recency-bias-in-memory

1. Count notes by age bin from git log.
2. Run brain/ask.py on twenty queries and note the hit ages.
3. Compare the hit share to the corpus share.
4. Report the bias.

Parents: foreshortening (recency inflates importance) x fisheye (magnify recent, compress old) x DRIFT bias

Status: Method only: not yet tested on this project.
