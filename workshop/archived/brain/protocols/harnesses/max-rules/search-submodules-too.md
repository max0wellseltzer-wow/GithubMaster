---
name: Search Submodules Too
purpose: max-rules
when: In C:\\Autotrade, root git grep / git ls-files skip the tv- submodules; search with the Grep tool or…
source: C:/Autotrade/claude_components/memory/search-submodules-too.md
---
---
name: search-submodules-too
description: "In C:\\Autotrade, root `git grep` / `git ls-files` skip the tv-* submodules; search with the Grep tool or --recurse-submodules before saying something does not exist"
metadata:
  node_type: memory
  type: feedback
  originSessionId: beadd1d3-e149-402e-8551-b6ae4c7311b2
  modified: 2026-10-18T04:41:05.607Z
---

Before claiming a file, rule or tool does not exist in Autotrade, search every project: the Grep/Glob tools over
C:\Autotrade, or `git grep --recurse-submodules`. Root `git grep` and `git ls-files` cover only the root repo; tv-ledger,
tv-tests, tv-screener, tv-blend, tv-core etc. are separate repos (submodules).

**Why:** 2026-10-18 I told Max "no Sutra file exists in git" (a root-only `git grep`); Sutra is
C:\Autotrade\tv-ledger\ledger\sutra.py with SUTRA.md and rules/*.sutra. Max: "Where you just unable to search the
Autotrade file in C drive for some reason?"

**How to apply:** any "not found" / NONE_FOUND / "stale" claim about Autotrade content names the search scope used
and covers all projects. Related: [[status-honesty]] skill, [[no-silent-limits-in-goals]].
