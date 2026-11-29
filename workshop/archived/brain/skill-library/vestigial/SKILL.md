---
name: vestigial
description: Find structure that still exists but hasn't been used within a recency window - the removal candidates (dead code paths, untoggled feature flags, callerless endpoints, unread config keys). Use this whenever Max wants to find dead/unused code, features, flags, routes, or config, identify what's safe to remove, clean up accumulated cruft, or asks "what's still here but nobody uses?". Pairs with stigmergy and prion-guard.
---

# vestigial

Evolution leaves behind organs that once had a function and now just persist - the appendix, wing stubs on flightless birds. Codebases accumulate the same: a feature flag no one toggles, a code path never hit, an endpoint with no callers, a config key read nowhere. They cost maintenance and mislead readers into thinking they matter. Given when each element was last used, this separates the still-active from the vestigial - the honest removal-candidate list.

## The tool (ships with this skill)

`vestigial.py` - pure stdlib, deterministic, selftest 6/6:

```
from vestigial import find_vestigial
find_vestigial(last_used_times, now, max_age)
# -> {vestigial: [removal candidates, oldest first], active: [...], ages: {...}}
python vestigial.py --selftest
```

- An element is vestigial if it hasn't been used within the last `max_age` (`now - last_used > max_age`); the vestigial list is ranked oldest-first (strongest removal candidates first).

## Using it well

Feed it last-use timestamps from real telemetry (access logs, flag-evaluation records, call counts with a last-seen time). Tune `max_age` to how long truly-unused means in your system. Treat the output as CANDIDATES to verify before deleting - "not used in the window observed" isn't "never used" (a quarterly job might legitimately be dormant), so confirm before removing. `vestigial` flags long-unused structure by last-use age; `stigmergy` maintains a continuously-decaying usage score; `prion-guard` finds a BAD pattern that spread - three different "cruft" questions.

## See also: built-not-wired (candidate #65, added 2026-10-16)
- vestigial finds structure nobody uses; built-not-wired (wired.py) finds structure nobody wired: hooks not in settings.json, jobs not scheduled or not run (BUILT / INSTALLED / SCHEDULED / RAN with proof).
