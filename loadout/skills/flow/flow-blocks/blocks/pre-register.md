---
name: pre-register
kind: carry
does: Write the question, arms, benches, metrics, noise threshold and predictions to PREREGISTERED.md before any run.
in: goal
out: PREREGISTERED.md
cost: 1
---
Goal: {goal}. Before one session runs, write {dir}/PREREGISTERED.md with the time:
the question; the arms (presets, `PRESET:layer` start layers, bare as control); each bench and why; the primary metric
(tasks solved by a code grader, never a model's opinion) and the secondary (billed tokens, list $ per task and per solved
task); the noise rule (paired by task; at n=10 a gap of 1-2 solved is noise); one prediction per arm.
Model: {{GHM}}/workshop/research/2026-12-17_start-layers/PREREGISTERED.md. Results that arrive later never edit this file.
