---
name: compaction-loss-diff
description: Compares the pre-compaction summary with the text it replaced and lists what disappeared. Use this whenever a compaction happened and later answers seem to lack earlier facts.
---

# compaction-loss-diff

1. Save the full pre-compaction text and the summary in the scratch folder.
2. Run blink-comparator and squash on the pair.
3. List numbers, names and negations present before and missing after.
4. Add the missing items to the log's goal section.

Parents: blink-comparator (flip two versions, mark every change) x squash (what survives a budget) x DRIFT

Status: Method only: not yet tested on this project.
