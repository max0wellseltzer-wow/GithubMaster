---
name: skill-cost-listing
description: Measures what the skill list costs on every request and which descriptions to shorten first. Use when asked 'how much do my skills cost', when adding skills, or before installing a batch. Reads only.
---

# Skill cost (listing)

Every skill Claude Code lists puts its name and description into every request of every session, whether the
skill is used or not. This measures that fixed cost. For the per-use cost and body checks too, use
`skill-cost-full`.

## Steps

1. Run, from the repo whose sessions you care about:
   ```bash
   python {{GHM}}/loadout/skills/forge/skill-cost/cost.py .
   ```
   For one skill: add `--skill <name>`.
2. Read the first line: how many skills are listed and their total cost in tokens per request.
3. Report:
   ```
   LISTING: <n> skills, ~<tokens> tokens on every request
   biggest: <name> <bytes> B, <name> <bytes> B, <name> <bytes> B
   shorten: <name>: <current description length> -> <target>, by cutting <what>
   hide:    <skills that should not be listed at all, if known unused>
   ```

## What to do with the numbers

- A description should say **what** the skill does and **when** to use it. Anything else (how it works,
  history, examples) belongs in the body, which costs nothing until used. Aim for 200 to 400 bytes.
- A skill that is rarely used but must stay callable by name can be hidden from the list and still typed as
  `/name`: see `skill-rent-shelve`.
- To install fewer skills in the first place: `python {{GHM}}/loadout/skillsGHM.py install <repo> <names>`
  installs only the ones named.

Numbers are estimates (bytes / 4). Say "about".

## When

Measure what the skill list costs on every request - each listed skill's name and description in bytes and tokens, its share of the total, and which descriptions to shorten first. Use when adding or installing skills, when sessions feel expensive, when someone asks "how much do my skills cost", or before installing a batch of new skills. Reads only.
