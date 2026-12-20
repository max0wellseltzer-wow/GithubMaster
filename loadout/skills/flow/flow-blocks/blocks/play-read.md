---
name: play-read
kind: check
does: Read the play transcripts cold: every fault, friction, delight, surprise use and idea, each with its quote.
in: play/
out: findings.md
cost: 2
---
Goal: {goal}. Round {round}. Last step: {last}.

First the cheap pass: `python -B {{GHM}}/apps/free-plugin/bench_freestyle.py --scan {dir}/play/r{round}` lists, per
person, blocks, reminders, closing offers, lead-ins and lost-work lines with their turns (no usage). Then read
every transcript whole, as the person, not as the builder: the scan finds patterns, only reading finds the rest.
For each thing you notice, one line in {dir}/findings.md: `r{round} | person | kind | quote | what it means`.
Kinds: **fault** (wrong, lost, broke a stated rule), **friction** (extra steps, padding, repeated text, cost),
**delight** (keep it: it worked better than asked), **use** (used it in a way nobody planned: a new feature?),
**idea** (what the person wished for, said or implied).
- A line needs a quote from the transcript. No quote, no line.
- Check each fault against the code before believing it: is it the thing, the harness, or the simulated person?
  Mark harness and person faults `not ours` and fix the harness only if it hid a real result.
- Last, rank: faults by how often and how bad, then friction, then the best idea. Mark the top ONE `next`.
The note you pass to `done`: counts per kind and the `next` line.
