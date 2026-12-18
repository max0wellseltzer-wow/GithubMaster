<!-- ghm room instructions-diet: SKILL_DIR below means this folder, rooms/instructions-diet/ inside the ghm skill -->

# Instructions diet

Text loaded in every chat is paid for in every chat. Long rule files and always-on rules often cost more than they save. In one measured Claude Code run, adding a loadout card cost +15% tokens, notes +13%, a compact response-budget rule +11% (measured in Claude Code, not chat).

## Steps

1. Ask the user to paste the text (instructions, memory entries, Project instructions). Count lines and estimate tokens (about 4 characters each).
2. Judge each line with the two-yes rule. Keep it only if:
   - most chats need it, AND
   - missing it causes redo or a wrong result.
3. Tag every line:
   - KEEP: two yeses.
   - CODE-SAYS: it restates something the files, tool or code already enforce or show; point to the owner.
   - STALE-PATH: names a file, tool, folder or number that no longer exists or the user says moved.
   - CUT: fails the rule (a rule that never caught anything, vague style wishes, duplicates).
   - MOVE: needed only sometimes; put it in a Project file or a skill, not always-loaded text.
4. One owner per fact: if two lines say the same thing, keep the one in the most specific place.
5. Target: main text under 50 lines; with a map of pointers, 150-200 lines at most.
6. Report:

```
BEFORE: <n> lines, ~<n> tokens
KEEP <n> | CODE-SAYS <n> | STALE-PATH <n> | MOVE <n> | CUT <n>
AFTER (proposed): <n> lines, ~<n> tokens
```

Then list each non-KEEP line with its tag and one-line reason.

## Rules

- Propose only. Apply cuts after the user approves, and give the trimmed text to paste back.
- Never cut a safety or limit rule the user wrote in their own words without asking.

## Script

Save the instructions to a file and run `python3 -I scripts/instr_lines.py instructions.md [uploaded_repo_folder]`.
It tags each line STALE / CODE / REPEAT / DEFAULT / KEEP and prints the bytes and tokens the cuts would save on
every message. Propose cutting STALE, REPEAT and DEFAULT lines; ask before cutting CODE lines.
