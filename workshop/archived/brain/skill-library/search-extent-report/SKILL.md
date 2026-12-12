---
name: search-extent-report
description: State how far a search went so that absence of a counterexample is read correctly. Use this whenever a search finds nothing.
---

# search-extent-report

1. Count the cases covered and the range of parameters.
2. Estimate the fraction of the space that covers if that space is finite.
3. State what kind of counterexample a search of this extent could miss.
4. Report NULL with the extent, not does not exist.

Parents: generator-funnel (count where candidates die) x hyperloglog (estimate distinct items covered) x HONESTY

Status: Method only: not yet tested on this project.
