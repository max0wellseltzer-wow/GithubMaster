---
name: skill-rent-report
description: Shows uses per skill from transcripts and what idle ones cost. Use when asked 'which skills do I never use', after installing a batch, or as monthly upkeep. Reads only; skill-rent-shelve hides them.
---

# Skill rent (report)

A listed skill pays rent (its listing, on every request) whether it is used or not. This report shows which
skills earn it. GithubMaster's rule: a piece with no receipt gets merged or cut.

## Steps

1. Run from the repo whose sessions you care about:
   ```bash
   python {{GHM}}/loadout/skills/forge/skill-rent/rent.py . --days 30
   ```
   Every project on this machine: add `--all-projects`. A longer window: `--days 90`.
2. Read the first line: listed, used, idle, and the idle cost per request.
3. Report:
   ```
   RENT (<days> days): <listed> listed, <used> used, <idle> idle (~<tokens> tokens per request idle)
   most used: <name> (<uses>), <name> (<uses>), <name> (<uses>)
   idle:      <name>, <name>, ...
   suggest:   hide <names> | keep <names> because <reason>
   ```

## Rules

- A use is a Skill tool call or a typed `/name`. A skill Claude followed without calling it does not show.
  Say so if the user thinks a skill was used but it shows 0.
- A cloud session or a new machine may have few transcripts. Under 5 sessions in the window: say "too few
  sessions to judge" and judge nothing.
- New skills (installed inside the window) are never "idle" yet: say "new".
- This report suggests. The owner decides what to hide.

## When

Show which listed skills are actually used - uses per skill from past session transcripts, last use date, and how many tokens per request the idle ones cost. Use when the skill list has grown, after installing a batch of skills, monthly as upkeep, or when someone asks "which skills do I never use". Reads only and changes nothing; to hide idle skills use skill-rent-shelve.
