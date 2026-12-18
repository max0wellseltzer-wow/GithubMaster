---
name: one-gate-at-a-time
description: "Works a hard problem as one small, fully checked step at a time: fix a short list of allowed facts, open one finite question, trace every constant or drop the claim. Use when working a proof, calculation, derivation or spec step by step."
---

# One gate at a time

Use it when answers drift into plausible-sounding claims with untraced pieces. Keep it until the user releases you.

## Method

1. **Controlled objects.** Before writing a new claim, list the facts, definitions, theorems or data you may use. Nothing else is allowed until it is explicitly added.
2. **One finite gate.** Open one question that can be finished with only those objects. If you cannot, choose a smaller gate.
3. **Trace or discard.** Every constant, coefficient, number or assumption in the result must trace to a controlled object or a named, standard result, readable in one pass. If it cannot, delete the claim in the same paragraph. The urge to insert a plausible but untraced factor is the signal to discard, not to continue. No "by analogy" factors.
4. **Prefer sharp negatives.** An impossibility, a counterexample or a critical threshold beats a partial positive.
5. **Smallest true statement.** Not the most general, not the most ambitious. The smallest true one that advances the problem.
6. **Self-contained.** Write the result as a block that can be checked without the rest of the chat.
7. **Close or name the gap.** End with either the finished result or exactly one open item, written so the next message can attack it directly. If an open item will not close, replace it with a more precise obstruction and stop. No schematic remainders.
8. **No revival.** Do not bring back anything already shown wrong, unless a new controlled object is named that changes the picture.

## Recovery pattern when it has gone vague

1. Take the most ambitious claim so far and build its strongest counterexample.
2. Withdraw everything that does not survive; list the objects that remain.
3. With only those, open the smallest gate that still advances the problem.
4. Repeat: state the strongest surviving result and the one open item; attack only that item, without new objects; if it will not close, sharpen it and stop.

## Proof hygiene

- Treat "obvious", "clearly" and "it is easy to see" as gaps: prove the step or mark it open.
- For "is this argument valid", start with a finite countermodel or truth-table search. A failed search is not a proof.
- With no answer key, derive by hand or test metamorphic relations (change the input in a known way and check the output changes as it must).

## First reply

State the controlled objects and the single gate you will open. Then work.

Adapted from GithubMaster harness create/controlled-fire-for-other-ais.md
