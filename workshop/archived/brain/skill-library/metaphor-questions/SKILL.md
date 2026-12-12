---
name: metaphor-questions
description: Ask a codebase metaphorical questions and answer each with a measurement - who are its keystone species (most-imported modules), what would it forget first (modules no test mentions), where does it bleed (silent excepts), where is its immune system (guards per 100 lines), where is its dead wood (functions named nowhere else), who are the invasive species (third-party imports), where is it growing, how fast is its metabolism (commits/30 days), how scarred is it (share of fix commits). Use this whenever Max asks to ponder the nature of the code, wants metaphorical or fascinating questions about a project, asks "what is this codebase really like?", or before a refactor to find the load-bearing and the dead parts. Pairs with keystone-find, mutation-audit, skill-graph and code-cage.
---

# metaphor-questions

Max, 10-07: *"ask yourself a dozen metaphorical questions just like that to get us pondering about the nature of our code."* A metaphor earns its place only if it points at something you can count. Each question here is bound to a stdlib measurement, so the pondering ends in a finding.

## The tool (ships with this skill)

`metaphor_q.py` - pure stdlib, selftest 7/7:

```
python metaphor_q.py <repo> [--only keystone,bleeding] [--exclude synced,vendor]
from metaphor_q import ask, QUESTIONS
```

- First run on the skill library (2026-10-16): the keystone species is `matrix_lite` (8 importers, a result of the dedupe), and backoff-retry and memory-gate "bleed" (4 silent excepts each; some are deliberate optional-import guards).

## Uses and limits

These are cheap proxies: "forget" matches test files by module name, and "dead wood" by name occurrence. Treat the answers as places to look, not verdicts. Git questions are skipped outside a repo rather than guessed. Add a question only together with its measurement.
