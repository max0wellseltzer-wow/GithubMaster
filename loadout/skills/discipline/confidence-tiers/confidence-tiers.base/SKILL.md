---
name: confidence-tiers
description: Labels every claim S0 proved, S1 estimated, S2 speculative or S3 unlikely, and checks each tier's support. Use when a report mixes proven and guessed results, or before sending a finding, forecast or recommendation.
---

# Confidence tiers

A number and a guess look the same on the page. Each claim gets one tier that says how much it is worth. A
script then checks the tags, so an untagged claim cannot get through.

## Steps

1. Read the draft. Take each claim, one per bullet or numbered line.
2. Give each claim one tier, by what it rests on:
   - `[S0]` exact or proved: a command, a test or a source shows it. Add `proof: <command or source>`.
   - `[S1]` estimated from data: a measured value with its spread. Add `n=<count>` or `range <low>-<high>`.
   - `[S2]` speculative but testable: a guess with a test that could show it wrong. Add `test: <how it fails>`.
   - `[S3]` fascinating but unlikely: an idea to explore. It never supports a decision or a premise.
3. Save the draft to a file, or pipe it. Then run:
   `python3 -B {{GHM}}/loadout/skills/discipline/confidence-tiers/tier_check.py <draft.md>`
4. Fix every FAULT line. A FAULT is an untagged claim, or a tier that lacks its proof, spread or test. Fix a
   WARN line too, unless the S3 idea is meant to be read as a side note.
5. Send the draft with its tags. Add the TIERS line from the check as the last line.

## Rules

- A claim with no tier is not sent. Remove it or tag it.
- Never give an S0 tier for something you only believe. Use S2 and name the test.
- An S3 claim cannot be the reason for a conclusion. Say so if it is.
- The tags are for the reader. Do not write them into code comments or saved files unless the user asks.

## When

Label every claim in a reply or draft with one evidence tier - S0 proved, S1 estimated, S2 speculative but testable, S3 fascinating but unlikely - and check that each tier has what it needs. Use when a report mixes proven and guessed results, or before sending a finding, forecast or recommendation. Different from source-labels, which marks where an idea came from.
