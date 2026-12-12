---
name: plan-section-bins
description: Applies the five-bin triage to one section of plans/PLAN.md found through plans/PLAN_TOC.md. Use this whenever Max asks which build cards in a plan section are checkable as written.
---

# plan-section-bins

1. Grep plans/PLAN_TOC.md for the section and read only that slice of plans/PLAN.md.
2. List each card's claims in the plan's own words; never guess a definition the section omits.
3. Check each against code with grep and bin it, noting which ones are UNVERIFIABLE-AS-STATED.
4. Report all five counts and the cheapest next decider.

Parents: card-truth-check (card against today's code) x depth-in-the-nooks (enumerated items per section) x TRIAGE bins

Status: Method only: not yet tested on this project.
