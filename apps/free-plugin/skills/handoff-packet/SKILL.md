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

## When it pays, and saving as you go

- Fresh chat pays once carrying on costs more than handoff plus re-read. Ski-rental rule: keep going while the extra cost paid since the start is below the price of one fresh start. Example with GHM's numbers: a 3,000-token handoff against a 15,000-token re-read pays back in about 16.7 replies.
- After more than an hour idle, the next message may re-bill the whole history at full price (Claude Code's cache; the claude.ai chat may differ, so treat as a hint). Hand off big chats before a long break. Work out the break-even before you summarise. In GHM's bench, opening a new chat for every message changed cost by under 3%, so do not split small chats.
- Save at rungs: at about 8 turns or 400 lines of output, tell the user to save what exists. Write the durable record as each piece is produced, not at the end: work, then prose, then file puts the record where a cutoff destroys it. List at-risk items (unsaved, only in this chat) first.

## What the packet must contain

- Use the six-part shape too if the user wants a compact brief: L0, Now, Changed, Open, Files, Do not redo. Finished work is worded "closed, never do again". Add a Closed list and what only the user can do.
- Mark each status line: seen live, measured, simulated, read, or not checked.
- End with: (a) the questions you asked that are still unanswered, (b) the "I will" and "I still need to" lines from your last reply, marked "check before assuming done", (c) the exact next step. In GHM's test an exact next step was missed in 5 of 5 summaries that lacked this line.
- Size: set a character cap. A part that would cross it is left out whole and named in one closing line, never cut mid-text. Build it from facts plus the user's newest messages verbatim, not from your recap.
- A fresh chat cannot see earlier output, so every step carries its own inputs. Brief it with: the aim quoted, at most four pages to read first, the output form wanted, the proof of done, and your questions first.
- At the restart, bring back only edited files (at most 10) and the last ask; load at most three short rule files.

## On resume (reading someone's packet)

- A named blocker or "Next" is a hypothesis about the past. Test it against the live files before repeating it.
- Check that cited files and versions still match (size, a version line or a hash); spot-check a few lines of the brief.
- A check that cannot run is not a pass. Confirm the restored rules before answering.
- Tag each open item `[checked <date>]` or `[carried]`.

Adapted from GithubMaster harness revive/starter-pack-for-other-ais.md
