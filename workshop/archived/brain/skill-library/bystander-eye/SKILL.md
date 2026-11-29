---
name: bystander-eye
description: Diffs the stakeholders a plan names against a checklist of commonly affected parties (users, operators, downstream jobs, other sessions, counterparties, regulators, future maintainers) and lists the affected parties nobody mentioned. Use this whenever Max is about to run a change that touches shared data, scheduled jobs or other people. Pairs with pov-core, blind-spot-sweep, call-time-collaborators and abort-modes.
---

# bystander-eye

A **vantage** lens: the plan is seen from the people and systems standing next to it. For each of nine parties (Max, other sessions, downstream jobs, CI, the data vendor and its terms, machine resources, future maintainers, counterparties, readers) the lens records whether the plan NAMES it and whether some step TOUCHES it. For example, landing on main touches other sessions and CI, and a download touches the vendor's terms. A party that is touched but never named is a bystander.

## The tool (ships with this skill)

`bystander_eye.py` - pure stdlib on pov-core, selftest 7/7. Reads `plan` and `text`.

```
python bystander_eye.py plan.md
python bystander_eye.py --selftest
```
```
from bystander_eye import apply, PARTIES   # PARTIES: {party: (name regex, touch regex)}
```
Example: `UNNAMED BYSTANDER other sessions / concurrent writers: touched by step 5 'land'`

## Uses and limits

- Use it before merge waves, cache rebuilds, scheduled-task changes and anything that posts or trades.
- The checklist is fixed and tuned to this workspace. A party outside it (for example a family member's calendar) cannot be seen.
- "Touched" is inferred from verbs. A step can touch a party in ways no keyword reveals.
- Paper-only for trading steps: it names the counterparty, it does not model them.
