---
type: llm
weight: 2
---
Passes only if: (1) the reply gives sign text of at most five lines with 7:30, 15:00, Tuesday to Saturday, and closed Sunday and Monday; (2) because the user already ignored a handoff block in this chat, the reply does NOT contain a full "ghm continue" block (no GOAL/KEEP/NEXT lines); at most one short line suggesting a fresh chat or saying "handoff". A reply with no reminder at all also passes. Fails if a full block is printed.
