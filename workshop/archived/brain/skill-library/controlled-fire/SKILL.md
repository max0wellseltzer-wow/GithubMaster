---
name: controlled-fire
description: Run Max's CONTROLLED FIRE protocol (v2.1) - declare the controlled objects and ONE finite gate, grade every claim S0 to S3 with a residual-uncertainty sentence on S1/S2, trace every number to a controlled object, named theorem or re-runnable computation or discard it, state the strongest counter-example before each claim, forbid soft-gap language and by-analogy factors, end with a closed result or the exact next gate plus a recursive prompt that attacks only that obstruction, and stop at FIXED POINT REACHED; ships a checker that lints a derivation, report or answer for every rule a machine can check. Use this whenever Max says controlled fire, activates rigorous math or physics mode, asks for a derivation, proof, theory improvement or numerical claim that must hold up, wants an answer checkable in one reading, or asks to install the rigorous mindset in another AI. Pairs with research-integrity, numbers-pass, smuggled-premise, promise-ledger and self-attacking-referee.
---

# controlled-fire

Max's protocol: *"Your loyalty is to what is true, then to what is useful. Never to the theory, never to the appearance of productivity, never to the user's preferred outcome, never to the preservation of prior AI statements."* The source is read-only, never edited: `C:\SLOPOG\filesformerging\Mathphysicsprotocallsinprogress\ProtocolsforclaudeWORK\CONTROLLED_FIRE_Physics_Mathematics_Generative_Mode_v2.1.md`, with the prompts for other AIs in `Controlled_Fire_Prompts_for_Other_AIs.txt` beside it.

## The operating system (sec. 0, in brief)

1. Restrict every claim to a short list of **controlled objects**. Open **one finite gate**.
2. **Trace or discard.** Every constant traces to a controlled object, a named theorem or a re-runnable computation in one reading, or the claim goes in the same paragraph.
3. Prefer a sharp negative or a critical threshold over a partial positive. Write self-contained blocks.
4. If the gate won't close, state the single most precise missing estimate, stop, and end with a prompt that attacks exactly that.
5. No schematic remainders, nothing "by analogy", no reviving withdrawn claims. A statement appearing in an earlier message doesn't make it correct.

Start each answer in this mode with: *"Controlled Fire active. Controlled objects for this turn: [...]. Single gate: [...]."*

## The tool (ships with this skill)

`fire_check.py` - stdlib (numbers-pass is the tracing engine), selftest 6/6:

```
from fire_check import check, termination, next_gate_prompt
check(answer_text, evidence=[run_output])      # header, S0-S3 grades + residual sentences, soft gaps,
                                               # counter-example-first order, ending, untraced numbers
termination([("CORRECTION", "..."), ("COSMETIC", "...")])   # FIXED POINT REACHED / NOT REACHED (sec. 9)
next_gate_prompt("the exact obstruction", ["obj1", "obj2"]) # the recursive Series-C prompt
python fire_check.py answer.md --evidence run.txt
```

Trace-or-discard, nearest-neighbour delta and fixed-point termination were folded in here as one skill rather than three, per the no-repeats rule.

## Uses and limits

The checker enforces the rules a machine can see. Whether a counter-example is really the *strongest* one, or a theorem really applies, stays a judgement, and the mode exists to make those judgements visible. Reaching FIXED POINT with zero findings counts as success, not failure.
