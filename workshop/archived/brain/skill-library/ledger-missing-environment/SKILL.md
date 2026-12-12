---
name: ledger-missing-environment
description: Finds axis-ledger entries that name a session and date but never record the model or machine behind the run. Use this whenever a ledger verdict needs to be trusted, compared, or rerun later.
---

# ledger-missing-environment

1. Run `grep -E '[0-9a-f]{8}, [0-9]{2}-[0-9]{2}' brain/ideas/2026-10-31_axis-ledger.md | grep -viE 'sonnet|opus|haiku|machine' | cut -c1-90` to list dated session entries with no model or machine.
2. Run `grep -ci invalid brain/ideas/2026-10-31_axis-ledger.md` to count runs already marked invalid for environment reasons.
3. For each listed entry, draft one line giving the missing model, machine, and tv_core presence, for Max to append himself.
4. Report only. Never edit the ledger.

Born from: negative-space. Lens: Pólya. Parents: ledger-provenance-gap, keys-in-process.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
