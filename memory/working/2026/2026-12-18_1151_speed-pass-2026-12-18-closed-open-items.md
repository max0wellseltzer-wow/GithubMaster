---
type: working
date: 2026-12-18T11:51:46Z
generated: { by: claude-code, at: 2026-12-18T11:51:46Z }
verified:
sources:
stale_after: 
---
# Speed pass 2026-12-18 closed; open items

PR 437 merged: doctor 5.1->3.6s (applyGHM.needed cache), pharmacist 4.6->3.6s (one AST walk). Open: (1) Windows py3.12 CI red on master too: cache.startpack, cache.twins selftests, not reproducible on Linux; (2) clinic physiotherapist ~3s unprofiled; (3) checkupGHM subprocess/ast cost in doctor needs restructuring.
