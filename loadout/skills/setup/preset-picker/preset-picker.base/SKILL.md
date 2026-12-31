---
name: preset-picker
description: Picks the workflow preset that fits a session and shows its results. Use on "which preset should I use", "what setup for this work", or a long build or code that must land clean. Read only.
---

# Preset picker

A preset is one whole way of working: pieces, limits, settings and steps, chosen and measured together. This
skill matches the owner's situation to one preset and shows the evidence. It does not apply anything.

## Steps

1. Ask one question: what kind of session is it? Offer the situations in the table below, in the owner's words.
2. Pick the preset from the table. If two fit, name both and say why.
   | Situation | Preset |
   |---|---|
   | one repo, everyday work, the cheapest whole setup | solo-recall |
   | long, context-heavy work where time is cheap | lean-long |
   | work nobody pauses: a bench run, scheduled tasks, a long job | lean-short |
   | long, multi-session or multi-project work on Opus | lean-bone |
   | an automated workflow that is already built and only runs (Deck's run mode) | lean-bone |
   | a long talk with many questions in one session | lean-long (lean-talk lost to it on 2026-11-29 and is archived) |
   | changing code that must land clean, with every guard | ship-guarded |
   | answering questions about a large body of notes, without edits | deep-read |
   | work across several folders, with helpers | lead-helpers |
3. Show the preset's own purpose and its measured result. Read the file:
   ```bash
   python -B -c "import json,sys; d=json.load(open(sys.argv[1])); print(d['for']); print(d.get('measured', 'not measured'))" "{{GHM}}/loadout/presets/use/<preset>.json"
   ```
4. Show what the preset holds, read only:
   ```bash
   python -B {{GHM}}/loadout/presets/presetGHM.py show <preset>
   ```
5. Report:
   ```
   PICK: <preset>
   for: <its purpose, one line>
   measured: <the result line, with its numbers>
   leaves out: <what it does not hold>
   next: to apply, run workspace-setup-wizard-apply after a yes
   ```

## Rules

- Read only. Never apply a preset from this skill.
- Quote the measured line as it is written. Do not turn a measurement into a promise.
- If no row fits, say so and name the nearest, with the gap. Do not force a fit.

## When

Pick the workflow preset that fits a session, from the owner's situation, and show its measured results before anyone applies it. Use when someone asks "which preset should I use", "what setup for this work", or names a situation such as a long build, a talk with many questions, or code that must land clean. Reads only; applying a preset is a separate step that asks first.
