---
name: lessons-sweep
description: "Run GithubMaster's three learning loops (errors that keep coming back, command runs done by hand, lessons repeated on session cards) and put every open proposal before the owner as one decision list; nothing is applied. Typed: /lessons-sweep"
disable-model-invocation: true
---

# lessons-sweep: three learning loops, one list for the owner

Each loop proposes and never applies (map systems, tickets 06, 07, 08: "Learning loops propose; Max approves any
new rule"). They write to three places, so a proposal is easy to miss. This runs them in one go and lists them.

## Steps

Run from the repo's root. Each step reads transcripts or cards on this machine; none changes CLAUDE.md,
settings, memory or `.claude/commands/`.

1. Errors seen in 3+ sessions, as rule proposals (code only; add `--word` for one haiku call a rule):
   ```bash
   python -B {{GHM}}/loadout/allergistGHM.py . --propose --last 60
   ```
   Appends new unticked `- [ ]` lines to `.claude/rule-proposals.md`; exit 1 means new ones were written.
2. Command runs done by hand in 3+ sessions, as a script and a slash command each (code only):
   ```bash
   python -B {{GHM}}/loadout/kits/remember/recipe/recipe.bash/recipe_bash.py propose
   ```
   Writes to the git folder's `recipe-proposals/`. `0 run(s)` is normal where recipe.bash is not installed.
3. Only in GithubMaster, and only when the owner asks for it (one haiku call a group, about 30 s):
   ```bash
   python -B workshop/vaults/sessions/collect.py --lessons
   ```
   Rewrites `workshop/vaults/sessions/LESSONS.md`. Without this step, read the file as it is.
4. Give the report in this shape, newest first in each part, at most 5 lines a part:

```
LESSONS SWEEP
rules (.claude/rule-proposals.md):        <open - [ ] items: the rule, sessions, times>
recipes (<git folder>/recipe-proposals/):  <file name: commands, sessions>
lessons (LESSONS.md):                      <proposal: rule or fix, sessions>
for the owner: tick a rule, move a recipe to .claude/commands/, or say which lesson becomes a rule or ticket
```

## Rules

- Propose only. Applying a rule, a recipe or a lesson is the owner's call, asked for in his own words.
- Quote each proposal as its file has it; do not reword or merge them.
- A part with nothing open says `none open`, not a guess.
