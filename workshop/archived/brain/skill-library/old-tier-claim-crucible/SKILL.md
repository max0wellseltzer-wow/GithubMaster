---
name: old-tier-claim-crucible
description: Tests one D191 claim from the core progress log against later lines and the pilot result, with a keep, restrict or discard rule. Use this whenever a tier or pilot claim is cited as settled.
---

# old-tier-claim-crucible

1. Claims. tv-core/progress.txt says "D191: old live tier names load with a hint only (OLD_TIER)". RESULT.md says "sample B passes:".
2. Run `grep -n -E "OLD_TIER|tier" tv-core/progress.txt | cut -c1-160` to see whether a later line changes D191.
3. Run `grep -n "sample" brain/ideas/2026-11-01_primordial-soup/pilot/RESULT.md | cut -c1-160` and check whether any passing name touches a tier decision.
4. Keep if nothing contradicts, restrict if a line narrows it, discard if one reverses it. Grade S0 to S3. A null result is a full success.

Born from: crucible. Lens: Ibn 'Arabi's two eyes. Parents: crucible-note-reads-vs-progress, progress-year-later-glossary.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
