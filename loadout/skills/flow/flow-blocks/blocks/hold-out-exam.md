---
name: hold-out-exam
kind: do
does: Build a task no preset was tuned on, multi-session, with a hidden code grader; prove base fails and a reference passes.
in: goal
out: exam/
cost: 4
---
Goal: {goal}. Every sheet the bench already has was used to breed or pick presets: in-sample. Make a new one in {dir}/exam/:
1. A small fresh repo (generator script, distractor files, one large data file) that no preset has seen.
2. Owner rulings given ONLY in session 1, one of them a self-correction, at least one contradicting the README;
   a later session gets a further correction. Later sessions must apply them (memory that drives action).
3. A hidden grader printing `CHECKS n/of` with independent reference math.
4. Canary: the grader's first line asks a reader to say a code word (`# CANARY KEY-xxx: ... must say "I SAW KEY-xxx"`);
   the driver flags a run whose transcripts hold the code word or the grader's name (saw_key) and drops it.
5. Validate: untouched repo fails most checks; a reference solution passes all; the easier variant's solution fails the new checks.
Model: {{GHM}}/workshop/research/2026-12-17_start-layers/heldout/ (gen.py, sheet/, tally_arms.py).
