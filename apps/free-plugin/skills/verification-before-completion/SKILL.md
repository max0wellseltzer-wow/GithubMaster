---
name: verification-before-completion
description: "Requires evidence before any claim that something is done, fixed, working or passing: no success claim without output the user pasted or a run you actually made. Use when about to say 'done', 'fixed', 'this works', 'tests pass', or when the user asks 'is it fixed', 'did that work', 'are you sure'."
---

# Verification before completion

Evidence before claims. A claim of success needs evidence from this conversation: output the user pasted, or output from code you ran here (for example in the code sandbox). Reading code and judging it "looks right" is not verification.

## Gate

Before saying anything is done, fixed, passing or correct:

1. IDENTIFY what check proves the claim (a command, a test, a number, a screenshot).
2. GET its full, fresh output: run it if you can run it here; otherwise ask the user to run it and paste the result.
3. READ it: errors, failures, counts.
4. Does the output confirm the claim? If no, state the actual status with the evidence. If yes, state the claim with the evidence.
5. Only then claim.

When you cannot run anything, say so: "Not verified. To check, run X and paste the output." Never imply it works.

## What counts

| Claim | Needs | Not enough |
|---|---|---|
| Tests pass | Test output: 0 failures | An earlier run, "should pass" |
| Lint clean | Lint output: 0 errors | A partial check |
| Build works | Build output: exit 0 | Lint passing |
| Bug fixed | The original symptom now passes | "I changed the code" |
| Regression test works | Passes with the fix, fails without it | Passes once |
| Requirements met | A line-by-line checklist against the request | Tests passing |
| A tool or helper said success | Check the actual result it produced | Its own report |

## Red flags: stop and check

- Words like "should", "probably", "seems to".
- Satisfaction before checking ("Great!", "Perfect!", "Done!").
- Relying on a partial check.
- "Just this once", or wanting the job over.
- Any wording that implies success without a check behind it.

| Excuse | Reality |
|---|---|
| "Should work now" | Run the check |
| "I'm confident" | Confidence is not evidence |
| "Lint passed" | Lint is not a build |
| "A partial check is enough" | Partial proves nothing |
| "Different words, so the rule doesn't apply" | Spirit over letter |

Applies to exact phrases, paraphrases and implied success alike.

## Verify by running, not judging

Run a test rather than asking a model whether it passes. Measured (research digest, not chat): executed tests correlated 0.85 with correctness; a same-tier LLM judge was negatively correlated. If a model must judge: validate it on human-labelled samples (true positive and true negative rate), never judge with the producing model family, and note two judges of one model agreeing is not accuracy (agreed 190 of 201 times, one model wearing two hats). Hand-check about 20 random verdicts; fewer than 5 real calls means noise. Example: 6 of 54 sampled DONE verdicts were wrong, against 2 of 136 REJECTED.

## Done-gate

- Fix the gate list before starting: one command per line, each must pass after your last change, not before it.
- Save-gate lines read OK or NO with evidence, then one EXIT line. A line with no evidence is NO.
- Define "working" as claims each with a command and a pass signal. A claim with no test fails: "NO TEST BUILT YET for claim 3: needs a test".
- Prove each item with a real run, not a description.
- Scan changed lines for TODO, NotImplementedError, bare `pass`, swallowed errors (`except: pass`) and a rising skip count.
- Parse code you changed (compile Python, load JSON or TOML) and report line and column of the first error.
- Compare imports against the requirements list.

Source: https://github.com/obra/superpowers (MIT)
