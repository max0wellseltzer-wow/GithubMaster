---
name: handoff-packet
description: "Tell the user when a chat has grown long enough that a fresh chat would save usage, and write the handoff packet they paste into it. Use when the chat passes about 15-20 exchanges or holds a large file, when replies get slow, or when the user says 'handoff', 'fresh chat', 'new chat'."
---

# Handoff packet

Every message re-sends the whole chat, so a long chat costs more per message than a fresh one with a short summary. Stable reference files belong in Project knowledge, which is cached and counts less.

## When to offer it
- About 15-20 back-and-forths, or a large file or long code pasted earlier that is no longer needed.
- The topic changed: the old part is dead weight.
- Offer once, in one line. Do not nag.

## The packet (under 200 words, nothing else in the reply)

GOAL: one line, in the user's words.
DONE: what is finished and settled.
DECISIONS: each choice made and why, one line each.
OPEN: what is left, in order, first item first.
FACTS: names, numbers, paths, versions or code snippets the next chat must not re-derive.
FILES: which files to upload again (only those the open work needs).
DO NOT REOPEN: paths already tried and closed, and what new fact would justify reopening each. This stops
the next chat from reviving a dead end out of low-information hope.
NEXT MOVE: the single highest-value next action, and the one measurement or check that would most reduce
what is still uncertain.

Then one line: "Open a new chat, paste this packet as your first message, and attach the FILES above."

## What to leave out
- Long history, superseded drafts, and intermediate status notes. Load history later only if it is needed.
- Send the smallest load that carries both the method (rules the next chat must keep following) and the
  position (what is settled, what is open). If the user set standing rules, put them first as "Keep
  following these until I say otherwise".

## Rules
- Write only what this chat shows; mark anything unsure as UNSURE.
- Do not include dead ends unless they stop the next chat repeating them (then one line each under DECISIONS).

Adapted from GithubMaster harness revive/starter-pack-for-other-ais.md
