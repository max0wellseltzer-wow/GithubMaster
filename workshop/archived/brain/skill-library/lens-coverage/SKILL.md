---
name: lens-coverage
description: Meters which point-of-view lenses a transcript or note used, groups them by subfamily, and names the subfamilies never tried with one untried lens from each. Use this whenever Max asks whether a review looked from enough angles. Pairs with lens-carousel, council-of-views, random-lens and pov-core.
---

# lens-coverage

A PLURAL lens of the point-of-view family (engine: pov-core). It audits the family's own use. The registry is read live: every skill whose tool imports pov_core is a lens. Each lens is placed in one of 14 subfamilies, by its SKILL.md tag ("An EPISTEMIC lens") when it has one, else by cue words. The subject (a transcript, a review note, a session log) is scanned for lens names in kebab or module form. The view gives uses per lens and per subfamily, the subfamilies never tried, and one lens to try from each.

## The tool (ships with this skill)

```
python lens_coverage.py --selftest
python lens_coverage.py <transcript|notes|text> [--json]
```
```python
from lens_coverage import apply, registry
apply("session_log.md")["stats"]["never"]           # e.g. ['around', 'sense', 'value']
```
Example: `never tried: value (4 lenses) - try base-rate-view`

## Uses and limits

- Untagged lenses are placed by cue-word counts in their description and intro, which is rough. Some land in the wrong subfamily and a few stay unclassified.
- A mention is not a use. A transcript that lists lens names without running them still counts.
- The registry is cached per process, so lenses built during the run are not seen until the next run.
