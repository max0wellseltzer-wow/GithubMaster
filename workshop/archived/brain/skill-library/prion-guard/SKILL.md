---
name: prion-guard
description: Detect a bad pattern that is self-propagating across a codebase - scan for a misfold signature and flag it as an OUTBREAK only once it has spread to several files, distinguishing a contagious antipattern from a one-off, with a review marker to excuse deliberate uses. Use this whenever Max worries an antipattern/bad idiom/copy-pasted mistake has spread, wants to find where a wrong pattern propagated, audits for a repeated smell before it becomes "standard", or asks "how many places did this bad thing get copied to?". A reproduction-family skill (prions = pathological self-templating); pairs with weak-assert-scan and scar-to-rule.
---

# prion-guard

Not all reproduction is good. A prion is a misfolded protein whose only talent is making more misfolded proteins - copying with no benefit, just spread. Bad code does this: a wrong idiom gets pasted until it is everywhere, and then it looks like the house style and nobody questions it. This finds the spread. It scans for a misfold signature and - crucially - only calls it an OUTBREAK once it has reached several hosts, so a single deliberate use isn't treated like contagion.

## The tool (ships with this skill)

`prion_guard.py` - pure stdlib, deterministic, selftest 6/6:

```
from prion_guard import scan_outbreak
r = scan_outbreak(files, misfold_regex=r"except\s*:\s*pass", min_hosts=2)
# r = {infected: [...], count, outbreak: bool, min_hosts}
python prion_guard.py --selftest
```

- **min_hosts** is the outbreak threshold - one occurrence is a case, several is contagion. Tune it to how aggressively you want to flag.
- A line carrying the `prion-ok` marker is excluded: a reviewed, deliberate use is not a misfold.

## How to use it well

Point it at signatures that are genuinely pathological *because they spread*: swallowed exceptions (`except: pass`), a copied magic constant, a deprecated call, a wrong idiom you just fixed in one place and fear is elsewhere. The outbreak framing matters - it tells you whether you're fixing one line or quarantining a repo-wide infection. When you confirm an outbreak, don't just delete it everywhere; turn the misfold into a rule (scar-to-rule) so it can't re-fold, and use weak-assert-scan for the specific case of tests that have quietly gone toothless.
