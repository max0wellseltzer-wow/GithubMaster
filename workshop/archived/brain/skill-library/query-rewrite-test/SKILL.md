---
name: query-rewrite-test
description: Test whether rewriting a long request into a few search words finds the right thing more often. Use when a search does badly on people's real words.
---

# query-rewrite-test

1. Have Haiku turn each real prompt into 5 task words.
2. Score the finder on both, using `finder-exam`.
3. If it helps, the fix belongs in how sessions call the finder, not its ranking.

Parents: Finder's 18 of 45 on Max's full prompts x HyDE-style rewriting

Status: Method only: not yet tested on this project.
