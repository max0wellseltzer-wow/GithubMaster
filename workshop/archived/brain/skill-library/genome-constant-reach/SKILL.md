---
name: genome-constant-reach
description: Counts how often each module-level constant in genome.py is used, to name the slow settings that govern many comparisons and the ones that govern one. Use this whenever a tuning constant is changed and its reach is unknown.
---

# genome-constant-reach

1. Run `python -c "import re;t=open('tv-forge/forge/genome.py').read();[print(n,len(re.findall(r'\b'+n+r'\b',t))-1) for n in re.findall(r'^([A-Z_]+) *=',t,re.M)]"`.
2. Rank the output. NEAR_EPS reaches six places, NEAR_FALSE_COLLISION and ENTRY_KINDS one.
3. Run `grep -c "(choice)" tv-forge/forge/genome.py` for the constants marked as chosen, not derived (2).
4. Report the widest constant and whether its comment gives a date or review.

Born from: loadout-count. Parents: semantic-fingerprint, module-rent.

Status: Read and kept by a living Claude (useful 2, fascinating 1): counts how far each module constant reaches before it is changed; a real pre-edit check. Commands checked, status PASS. Not yet shown to help on a real task.
