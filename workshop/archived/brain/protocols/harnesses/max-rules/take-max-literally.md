---
name: Take Max Literally
purpose: max-rules
when: Do exactly what Max's words say - \remove/delete X\ means delete X, not a process-friendly substitute; a question stays…
source: C:/Autotrade/claude_components/memory/take-max-literally.md
---
---
name: take-max-literally
description: "Do exactly what Max's words say - \"remove/delete X\" means delete X, not a process-friendly substitute; a question stays a question"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 4443f5bc-3467-49bf-bde7-783800f0d15c
  modified: 2026-10-15T15:33:29.039Z
---

Take Max's words literally. When he says "remove D70", delete the D70 row itself (plus its live references) in that
one change; don't swap in a gentler, process-correct version (a superseding row while keeping the original) and then
explain why. If a literal reading breaks a house rule (e.g. DECISIONS.md append-only), still do what he said and name
the exception in the commit - he owns the rules. Ask first only when the words are genuinely ambiguous or the action
is destructive beyond what he named.

**Why:** 2026-10-15: "remove D70 now" -> I added D160 and kept the D70 row; he had to come back twice ("so no D70?",
"I told you to delete it goofy"), then: "you not taking me more literally is causing me more work and especially you
more work." The mirror case: [[question-not-ruling]] (a question, e.g. "why would I delete branches?", is not an order).
Clarified by Max the same day: "we can edit the decision log we just can't have you doing it unless commanded by me in
a very specific way. I probably have other rules I didn't mean for you to take so serious." So DECISIONS.md rows may
be edited or deleted - by Claude only on his specific command. House rules are his tools, not walls against his own
orders.
**How to apply:** before acting, re-read his exact verbs (remove, delete, keep, write, adopt) and do that verb on that
object; report what was literally done.
