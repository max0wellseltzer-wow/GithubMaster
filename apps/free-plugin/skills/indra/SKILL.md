---
name: indra
description: "Writes layered memory notes for long projects: a one-line core, live decisions with their reasons, details on demand, in terse sutra form. Use when the user says remember this, wants project notes, a handoff or a summary to carry into a new chat."
---

# indra

Memory is a net: a tiny core that is always loaded, decisions that carry their reasons, and details reached by id only when needed. Written in sutra (terse English; see the sutra skill).

In chat, the memory is a text block or file the user keeps and pastes or uploads at the start of a later chat (or stores in Project knowledge). You cannot save anything between chats yourself. Free has Memory (on by default, not exact) but no chat search, so the pasted or uploaded block stays the reliable copy; Project knowledge also works (up to 5 projects).

## Before writing
Show the user what the memory will say and what changed, and let them approve it. Memory steers every future chat, so it is theirs to approve.

## Layers (each loaded only when needed)
L0 bindu: 1 line = what this is + current state. Always loaded.
L1 sutra: live decisions and rules, 1 per line, each tagged [id]. Always loaded. End with `index:` listing the L2 ids, so a reader knows what exists without loading it.
L2 bhashya: details per [id]; link with @id. Load the section when a question touches it.
L3 archive (optional): raw source too long for text (transcripts, registers, logs): sutra-glyph images (see sutra-glyph for its limits) or separate files, each listed in L2 with what it covers.
Fractal: when an L2 section outgrows ~40 lines, give it its own file with its own L0/L1/L2, and leave a one-line pointer. Keep depth <=3 (no evidence deeper trees help). Summaries point down to originals; never delete the raw source a summary came from (summary-only memory loses accuracy, LongMemEval).

## Line grammar
- decision: `[id] value; was OLD until DATE because WHY`. Keep superseded values inline: they stop old choices from returning, and history stays answerable
- every decision and rule keeps its because. The why is what lets a later chat apply it to new cases
- absolute dates only ("Jan 15", not "next week")
- note when/where a fact came from when it may be questioned: `(src: Nov 5 call w/ Lise)`. Storing how a fact was learned raised update/time questions +20-40 pts in one 2026 study
- coin a term once in L1 with a familiar synonym (`term: drift = scope creep`) and reuse it; prefer names the reader already knows
- names and ids must look unlike each other: no two ids or names one character apart (tested: "Ironmead" vs "Ironmead S" caused a wrong answer)
- never-compress list from sutra applies: negation in words, decisions stated outright, numbers with baseline, code and paths verbatim

## Big memories: codebook form (tested at 9k and 43k tokens, 42/42 recall)
Define once, point many times; keep names far apart.
- L1 holds the CURRENT state of every item as one `|` table (header names columns). Current values must be always-loaded: moving them to L2 cost 5 of 13 current-value answers in tests
- memory built from many documents: L1 also holds one digest line per document (`[dNNN] name: key result + number (status)`). Tested on a real 627k-token corpus: core without digest 8/36 held-out questions, with digest 19/36 strict (~24 hand-checked)
- for a whole corpus of files, use the indra-corpus skill
- L2 holds history as a change log, one row per change: `date|item|field|old>new|reason`. Answers "before", "why" and "as of DATE"
- legends in L1, once: long names -> fixed-width codes (`c001`..`c100`; never c1/c10/c100), people -> distinct initials, recurring reasons -> one-word labels (`workload = workload rebalance`)
- defaults + exceptions (Panini's utsarga/apavada): `default: citation endnotes` then list only what differs
- no commentary, alerts or derived stats unless asked (they bloated written memories by 15-30%); a computed count the user needs goes in L1 with an as-of date
- drop no-decision noise (syncs, chit-chat); note its existence in one L3 line
- large L2: render with sutra-glyph and keep L0/L1 as text. Tested: 3.7k text + 9.2k image tokens answered all 42 Qs that a 42.7k raw log answered

## Decision log
- One dated line per decision, with the owner's ruling in their own words. A changed ruling is a new row that supersedes the old one by id; never edit history.
- Start such lines with "decide:" or "quote:". Keep the user's own decisions apart from ones made on their behalf. Paste the last five decisions into each new chat.
- Standing rules get an ISO date; show the row and ask before saving. Ask before saving any memory or rule.

## Layout and harvest
- Eight kinds of note: working, events, facts, procedures, decisions, failures, glossary, drafts. One canonical source per project, one owner file per fact; a second decisions list beside the first is the duplicate to avoid.
- Cap the budget; shed least-read, oldest first, leaving a one-line epitaph. Append instead of rewriting (one rewrite went from 18,282 tokens to 122 in a Claude Code case). Keep a fact only if it recurs; archive, never delete.
- Write a recipe per solved task. After 3 or more repeats of the same move, offer a script or skill (names stripped). Once only? Do not make one. A correction made twice becomes a checklist or regex scan.

## Update, don't append
Consolidate: edit the line in place, move the old value into `was`. Claude picks arbitrarily between contradicting instructions, so one current value per fact. Hand the user the whole updated block (or a small patch) to replace their stored copy.

## Recall
Answer from L0/L1 first. If the answer lives in L2/L3, read that section; if it is in no layer, say "not in memory" rather than guess.

## Example
L0 bindu: documentary "Tidewater" (was "Brine") for Northlight, 52 min; lock Jan 15, deliver Feb 28
L1 sutra
[runtime] 52 min; was 90 until Sep 3 because Northlight bought it + requires 52 min slot
[voice] no narration, interviews only; Amara Oct 2 because pilot test -> audiences trusted Ned's voice more
[backup] never edit off backup
index: team people acts places money storage
L2 bhashya
[acts] 1 harvest | 2 2023 die-off, cause warm water + Vibrio @wren | 3 Pia's reef at Kettle Point
