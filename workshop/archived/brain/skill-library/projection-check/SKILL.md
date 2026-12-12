---
name: projection-check
description: Finds claims about what other people want, think or believe and marks each as evidenced (quote, said, asked, source label) or projected. Use this whenever Max or a session writes what the user, the crowd or another session wants. Pairs with source-labels, skeptic-eye, customer-eye and pov-core.
---

# projection-check

A **persona** lens turned on the writer: every time a text says what someone else wants, thinks or believes, it asks how the writer knows. A claim is an agent (Max, he, they, users, the team, investors, the market, the other session, a capitalised name) followed by a mental verb (wants, thinks, believes, needs, expects, prefers, would like...). It is EVIDENCED when the same or the next sentence has a quote, a reporting verb (said, asked, wrote, posted), a source label ([REAL ...], P12, #41) or a measurement (survey, poll, data). Otherwise it is PROJECTED. A market or crowd "wanting" something is ANTHROPOMORPHIC.

## The tool (ships with this skill)

`projection_check.py` - pure stdlib on pov-core, selftest 7/7. Reads `text` and `plan`.

```
python projection_check.py handoff.md
python projection_check.py --selftest
```
Example: `PROJECTED       #2 Max wants: Max wants it fast.`

## Uses and limits

- Use it on handoffs, mailbox posts, memory files and briefs that tell another session what Max wants. Every PROJECTED line should get a prompt reference or be softened.
- First person ("I want") and "you need" are directives, not projections, and are skipped.
- Evidence is found by markers, not checked. A quote that does not say what the claim says still counts. Mental states written with other verbs ("Max is keen on") are missed.
