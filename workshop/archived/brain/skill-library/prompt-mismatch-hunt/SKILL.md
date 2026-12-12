---
name: prompt-mismatch-hunt
description: Looks for places where two descriptions of one thing disagree, ignoring matches that share the same anchor. Use this whenever a prompt is built from two sources.
---

# prompt-mismatch-hunt

1. List the claims each source makes about the object.
2. Remove claims that share a common source, as agreement there is trivial.
3. Condition the rest on one extra attribute and list reversals.
4. Check the biggest mismatch first.

Parents: rack-focus (which claims stay when focus shifts) x add-a-dimension (condition on another attribute) x STEERING

Status: Method only: not yet tested on this project.
