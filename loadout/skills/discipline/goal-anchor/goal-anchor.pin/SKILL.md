---
name: goal-anchor-pin
description: Pins the session goal as one outcome sentence and tags the turn OBJECT, META or MIXED. Use when a session starts, a task slid into tooling, or asked 'what is our goal'. One-turn; goal-anchor-watch for whole sessions.
---

# Goal anchor (pin)

Work drifts when the method gets all the attention and the outcome gets none. This pins the goal in one
sentence, so every later turn can be checked against the same words. It writes no file.

## Steps

1. Read the user's first request, or the last one if the goal has changed.
2. Write the goal as ONE sentence about the outcome the user wants to hold. Not the method.
   - Bad (method): "build a good protocol for producing results"
   - Good (outcome): "a verified, novelty-checked result publishable in the target journal"
3. If you cannot write one such sentence, say so: "The goal is not clear yet." Ask the user one question,
   with your best guess in it, so they can answer yes.
4. Show the sentence and ask: "Goal: <sentence>. Is that right?" Use it only after the user says yes or changes it.
5. Tag the current turn with one word:
   - OBJECT: this turn moved the outcome itself (made, checked or shipped a piece of it).
   - META: this turn made plans, tools, notes or rules about the work.
   - MIXED: both. Name the half that mattered.
6. If the tag is META, add one line: whether that work is needed for the outcome, and why.
7. Give the report in the shape below.

## Report

```
ANCHOR: <the one sentence, copied exactly>
TURN:   OBJECT | META | MIXED - <what the turn did, in six words or fewer>
CHECK:  serves the anchor | does not serve it yet - <why, one line>
```

## Rules

- The anchor is the user's outcome, never a process step.
- Quote the anchor word for word every time. Do not paraphrase it: paraphrase is how goals drift.
- A META tag is not a failure. It is only a fact to see. Do not stop work for it; goal-anchor-watch does that.
- Do not save the anchor to a file. For that, use goal-anchor-watch, and ask first.

## When

Pin this session's goal as one outcome sentence before work starts, then tag the current turn OBJECT, META or MIXED. Use at session start, when a task has slid into tooling or process, or when someone asks "what is our goal". Light one-turn version; for the whole-session check use goal-anchor-watch.
