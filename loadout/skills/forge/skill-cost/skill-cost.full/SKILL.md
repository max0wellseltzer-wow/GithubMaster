---
name: skill-cost-full
description: "Full cost check of one skill before it ships: listing cost, body size, portability and real token cost; PASS or FIX. Use when finishing a new skill, before installing it widely, or a skill seems slow or expensive."
---

# Skill cost (full)

Three costs, each measured, never guessed. Listing only: `skill-cost-listing`.

## Steps

1. **Listing and body.**
   ```bash
   python {{GHM}}/loadout/skills/forge/skill-cost/cost.py . --skill <name>
   ```
   For a skill not yet installed, point the cap check at its folder directly:
   ```bash
   python {{GHM}}/loadout/kits/limit/skills/skills.cap/skill_cap.py <path to skill folder>
   ```
   A FAULT line means: the body is over 8,192 bytes (move detail into `references/*.md` and point to it), or
   the body names a tool only one program has (write the action in plain words instead).
2. **Use cost.** Find a transcript of a session that used the skill (a skill-creator with-skill run, or a real
   session in `~/.claude/projects/<folder>/`). Bill it:
   ```bash
   python {{GHM}}/loadout/kits/limit/budget/budget.bill/bill.py <transcript.jsonl> --turns
   ```
   Note the total tokens, the dollars, and any turn where the cache broke. If there is a baseline transcript
   (the same task without the skill), bill it too and give the difference.
3. Verdict and report:
   ```
   SKILL-COST: <name>   PASS | FIX
   listing: <bytes> B (~<tokens> tokens per request)    target 200-400 B
   body:    <bytes> B of 8,192 cap                       <ok | over by n>
   portable: <ok | names tools: ...>
   per use: <tokens>, $<dollars> (baseline: <tokens>, $<dollars>) | not measured: <why>
   fix:     <each fault, with the exact change>
   ```

## Rules

- PASS needs: listing under 1,024 bytes, body under the cap, no tool-name fault.
- "per use" is "not measured" when no transcript exists. Never estimate it from the body size.
- A skill that costs more per use than the baseline and does not win (`skill-verdict-sign`) should not ship.

## When

Full cost check of one skill before it ships - listing cost on every request, body size against the 8 KB read-whole cap, names of one program's tools that break it elsewhere, and the real token and dollar cost of a session that used it, from the transcript bill. Use when finishing a new skill with skill-creator, before installing a skill widely, or when a skill seems slow or expensive. Gives PASS or FIX with the exact faults.
