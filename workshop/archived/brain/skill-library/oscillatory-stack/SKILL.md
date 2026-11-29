---
name: oscillatory-stack
description: Run and audit Max's Oscillatory Fire stack (Controlled Fire + Fascination Drive + Oscillatory Fire with its 19 hardenings) - keep a JSONL log per cycle and check it - fascination lock timestamped before the audit and unedited (sha), a locked rejection set whose rivals are hotter and name the constraint they break, the graded self-limitation tax on near-wall claims, a declared fate for every unclaimed surplus (fate changes pay a consistency cost), pivots that pay rate x distance (word-set Jaccard by default, a measurable answer to the stack's open residue) and every softening turned into the next Object of Interest. Use this whenever Max asks for Oscillatory Fire, open-ended research or design under the stack, says pivot, fascination, rejection set or self-limitation tax, or wants a past oscillation audited.
---
# oscillatory-stack

## The problem
Max's upload FULL_OSCILLATORY_HISTORY_AND_CURRENT_STACK.md (frozen 2026-10-13) lists 19 hardenings: Rule omega,
costly audit, pre-declaration lock, recursive lock, rejection set, intensity anchor, intensity as
constraint-breaking, Sacred Four, self-limitation tax (graded), purpose-locked surplus, priced and graded pivots.
controlled-fire covers the single-gate discipline and fascination-forge the detector harness; nothing checks that an
oscillation actually obeyed the hardenings - each is easy to skip silently ("I locked it" with the lock written after
the audit). The stack's own open residue is how to measure the distance between Objects of Interest.

## Procedure
1. Alpha: name the Object of Interest and its intensity; write the lock sentence and its "near" list (objects a
   cheap pivot may go to), hash both, commit the sha and push BEFORE the audit (a commit date proves nothing; a
   pushed commit's ancestry does). Lock the rejection set: rivals hotter than the object, each breaking one of the
   cycle's "obeys" (constraints the object still keeps).
2. Beta: attack under Controlled Fire (controlled-fire skill). For each near-wall claim record strength, the current
   standard and what you state; the stated value must give up tax x the excess; give every surplus a fate.
3. Gamma: record softenings found by the Rule-omega audit; the next cycle's object must be one of them (name it in
   "from_softening"). A pivot pays rate x distance: 0.25 to a declared near object, 1.0 to anything else.
4. Append the cycle with "prev_sha" (`sha LOG`) and run the audit; a finding is the next Object of Interest.

## Tool
```
python oscillatory_audit.py LOG.jsonl [--tax 0.5] [--rate 1.0] [--git REPO]
python oscillatory_audit.py distance "object A" "object B"     # Jaccard, used only when no near list
python oscillatory_audit.py sha LOG.jsonl                       # prev_sha for the next cycle
python oscillatory_audit.py --selftest                          # 25 PASS lines
```
First real log: `brain/ideas/2026-11-24_oscillation-who-decides-distance.jsonl` (2 cycles). With `--git .`: cycle 1
LOCK_NOT_IN_GIT (its lock was never committed before its audit), cycle 2 clean. Exit 0 clean, 1 findings, 2 bad args.

## Proof
Selftest 25/25 (every check fires on a planted bad log and stays quiet on a good one). 2026-11-24 amendment, from
that log's cycle-1 attack on this tool: a self-written distance 0.0 let any leap pass; Jaccard priced 12 of the 18
steps of the hardening history at 1.0 and a paraphrase at 1.0; a rival's "breaks" could be any string; a commit
date can be set by hand (GIT_COMMITTER_DATE). Each now fails its check. Still open: the agent writes its own
intensities and strengths (cycle 2's softening).

## Provenance
skill-foundry dry run 2026-10-16: `oscillatory-stack: PASSES ALL GATES (dry run - nothing created)` (top finder hit
fascination-forge norm 0.21). Source [REAL: C:\Autotrade\plans\tv_blend_v3_raw\FULL_OSCILLATORY_HISTORY_AND_CURRENT_STACK.md
and skills\oscillatory-stack\SKILL.md]. The near-list rule (amended 2026-11-24) is one proposal for the open residue, not Max's ruling.

Pairs with controlled-fire (the beta attack), fascination-forge (alpha's detectors), restriction-matrix and
smuggled-premise.
