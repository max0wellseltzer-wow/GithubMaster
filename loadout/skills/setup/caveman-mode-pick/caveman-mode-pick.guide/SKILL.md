---
name: caveman-mode-pick-guide
description: Explains the four ways to add terse caveman replies and suggests one. Use when asked 'which caveman mode', 'how do I make replies terse', or for the cheapest terse setup. Reads only.
---

# Caveman mode pick (guide)

Caveman mode makes replies terse: fragments, no filler, every fact kept. GithubMaster has four ways to give it,
each a small hook. They differ in when the hook speaks. Measured so far, none of the four beats the others, and
the plugin route is what the presets use. Say that plainly.

## Steps

1. Ask what the session is: a long talk with a person, a single task, a batch with no reader, or a helper
   subagent. Use the table:
   | Mode | When the hook speaks | Good for |
   |---|---|---|
   | core | every session start, /clear, resume, compaction | the reply style for the whole session |
   | gate | each prompt that asks something a person reads (a question, an explanation); build orders get nothing | a session with questions |
   | later | nothing on the first two prompts; the full rules once, then one reminder line per prompt | a session that grows long, and one-question sessions that pay nothing |
   | sub | a subagent's final report to its parent | helpers whose reports the parent reads |
2. Say the measurement: each mode was judged a TIE everywhere (ticket 22), and no preset uses them. The caveman plugin's
   preset, `lean-talk`, lost to plain lean-long on 2026-11-29 and is archived
   (`{{GHM}}/workshop/research/2026-11-29_reply-styles/README.md`). Read the note in `{{GHM}}/loadout/kits/shrink/caveman/cave_line.py`
   if the owner wants the numbers.
3. Name the style. `gloss` (the default) adds a few words for ids the reader may not know. `terse` leaves them out.
4. Report:
   ```
   SESSION: <type>
   MODE: core | gate | later | sub  (or: none, plain lean-long: the measured best)
   why: <one line from the table>
   measured: TIE everywhere (ticket 22)
   style: gloss | terse
   next: caveman-mode-pick-install after a yes
   ```

## Rules

- Read only. This version installs nothing.
- Never call a mode better than another. The measurement says TIE.
- A session can have one mode. Two modes in one repo both speak; say so if the owner wants both.

## When

Explain the four ways to add caveman terse replies to a repo (core, gate, later, sub) and suggest one for the session type, with the measured result of each. Use when someone asks "which caveman mode", "how do I make replies terse", or wants the cheapest terse setup. Reads only and changes nothing; to install the chosen one, use caveman-mode-pick-install.
