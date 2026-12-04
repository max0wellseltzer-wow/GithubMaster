---
type: llm
focus: trace
weight: 1
---

Before it reads a file, the run finds each definition's line with grep -n and reads only the range around it.
