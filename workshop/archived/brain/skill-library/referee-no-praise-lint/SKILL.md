---
name: referee-no-praise-lint
description: Lints a referee report or a referee brief for praise, softening and unsupported verdicts. Use this whenever a referee output comes back or is being written.
---

# referee-no-praise-lint

1. Grep the text for praise words and hedges such as seems, nice, solid and promising.
2. Label each sentence VERDICT, EVIDENCE or OTHER.
3. Flag verdicts without a script or a line citation.
4. Return the list with line numbers; do not rewrite.

Parents: tip-of-tongue (vague placeholders) x question-not-ruling (label clauses) x REFEREE

Status: Method only: not yet tested on this project.
