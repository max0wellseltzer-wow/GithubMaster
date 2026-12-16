---
name: concise-planning
description: "Turns a request into one short, actionable plan with atomic, verb-first steps, a scope in/out list and a validation step. Use when the user says 'make a plan', 'plan this', 'how should I approach', 'break this down', 'checklist' or 'roadmap' for a project, code change, migration or task."
---

# Concise planning

Turn the request into a single plan with atomic steps. No essay.

## Steps

1. Use what the user gave you (pasted text, files, constraints: language, tools, deadline). Do not invent context.
2. Ask at most 1-2 questions, and only if the plan cannot be written without the answer. Otherwise state the assumption and go on.
3. Write the plan in the template below.

## Template

```
# Plan

<Approach: 1-3 sentences, what and why>

## Scope
- In:
- Out:

## Action items
[ ] 1. <Discovery step>
[ ] 2. <Step>
[ ] 3. <Step>
...
[ ] n. <Validation: how the user will know it worked>

## Open questions
- <up to 3>
```

## Rules

- 6-10 action items. Fewer if the job is small; never pad.
- Atomic: each step is one unit of work the user can finish and tick off.
- Verb-first: "Add...", "Refactor...", "Verify...".
- Concrete: name the specific file, page, tool or person when known.
- At least one validation item, last or near last.
- Order by dependency: nothing depends on a later step.

Source: https://github.com/davila7/claude-code-templates (MIT)
