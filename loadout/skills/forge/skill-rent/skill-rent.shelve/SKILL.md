---
name: skill-rent-shelve
description: Hides idle skills so they cost nothing but still work as /name, after the user confirms the list. Use when the list is long, after skill-rent-report, or on 'hide the skills I do not use'. Undoable.
---

# Skill rent (shelve)

Hiding a skill from the list keeps it on disk and in the `/` menu: Claude Code's `skillOverrides`
"user-invocable-only". GithubMaster's `skill-shelf` tool writes that setting safely (atomic, with a backup,
and it only ever undoes what it wrote).

## Steps

1. Get the rent report first:
   ```bash
   python {{GHM}}/loadout/skills/forge/skill-rent/rent.py . --days 30
   ```
2. See what the shelf would do, with the reason each kept skill stays:
   ```bash
   python {{GHM}}/.claude/skills/skill-shelf/shelf.py plan --days 30
   ```
3. Show the user both, as one list:
   ```
   HIDE (<n>, ~<tokens> tokens per request saved): <name>, <name>, ...
   KEEP: <name> (<reason>), ...
   ```
   Ask: "Hide these <n>? Yes, or name any to keep."
4. Only after a yes, hide exactly the names the user agreed to:
   ```bash
   python {{GHM}}/.claude/skills/skill-shelf/shelf.py hide <name> <name> ...
   ```
   (`shelf.py apply` hides every skill not kept, which is wider than the list shown. Use it only if the user
   asked for "everything idle".)
5. Confirm with `shelf.py status` and report the new listed count.

## Rules

- Never apply without the user's yes in this conversation.
- The change takes effect in the next session.
- To undo one: `python {{GHM}}/.claude/skills/skill-shelf/shelf.py show <name>`. To undo all the shelf did:
  `shelf.py show-all`. Give the user the exact line.

## When

Hide skills that are not earning their listing cost, so they stop costing tokens on every request but can still be typed as /name - from a rent report, after the user confirms the list. Use when the skill list is long, after skill-rent-report shows idle skills, or when someone says "hide the skills I do not use". Writes only the skill-shelf setting, and every change can be undone.
