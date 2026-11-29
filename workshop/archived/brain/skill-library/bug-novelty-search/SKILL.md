---
name: bug-novelty-search
description: Search the errata and git history for a known occurrence before calling a bug new. Use this whenever Claude says it found a new bug.
---

# bug-novelty-search

1. Grep errata files with `grep -rli "keyword" --include=*.md` in the project folder, naming the subfolder.
2. Run `git log -S"symbol" --oneline` for the code span.
3. Run `pk.py queries "STANDARD NAME" "statement"` for outside searches.
4. Label KNOWN, KNOWN-REDERIVED or NEW-TO-SEARCH with the exact queries.

Parents: crispr-errata-immunity (past bug signatures) x endosymbiosis (provenance of copied code) x NOVELTY

Status: Method using protocol-kit's commands; not yet tested on this project.
