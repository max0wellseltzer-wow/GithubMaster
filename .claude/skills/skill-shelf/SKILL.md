---
name: skill-shelf
description: Finds, hides or shows skills kept out of the listing. Use when a skill you need is not listed, a whisper names one you cannot start, or Max asks to "install", "shelve", "hide" or "show" a skill.
---

# skill-shelf

The shelf takes unused skills out of Claude's listing without moving any folder. Paths, the GitHub mirror,
skill-maestro and the whisper hook all keep working, because they read SKILL.md from disk.

## Using a hidden skill (the middle man)

1. `python .claude/skills/skill-shelf/shelf.py find <words>` lists matches. A hidden one prints
   `HIDDEN: Read and follow <path>`.
2. Read that SKILL.md and follow it. That is the same text the Skill tool would have loaded. Its scripts sit next to it.
3. If the skill will be used again soon, run `shelf.py show <name>` so it is listed from the next session on. Max
   allowed this (2026-10-28): skill-picking skills may take a skill off the shelf before using it.

## Hiding and showing

- `shelf.py status`: how many skills are listed and how many are hidden.
- `shelf.py plan`: a dry run of `apply`, with the reason each kept skill stays listed.
- `shelf.py apply`: hides every skill that is not kept. The keep list is keep.txt, listing_core.txt, skills named in
  the rule files and hooks, skills used in the last 14 days, and their companions.
- `shelf.py hide|show <name...>`, `shelf.py show-all` (undo everything the shelf did).
- `shelf.py list --json` feeds Max's ★ Skills button panel: one row per skill with name, hidden, description, dir,
  family (the skills-index section) and uses (Skill-tool starts in the last 14 days, cached per transcript in
  `~/.claude/skill-shelf-state/uses_cache.json`). `--hidden` lists only the shelf.

It writes only the PC's `<project>/.claude/settings.local.json` and `~/.claude/settings.json`. It never writes the
committed project file, so cloud sessions are unchanged. It never touches an "off" entry or a choice it did not make
(unless given `--force`). Every write is atomic, with a backup in `~/.claude/skill-shelf-state/backups`.
A running session may only notice a change at its next start.

## Original description

Find and use a skill that is hidden from Claude's skill listing, or hide and show skills to save tokens. Hidden skills (skillOverrides "user-invocable-only") are still on disk and still in Max's / menu; Claude cannot start them with the Skill tool, so it finds them with `shelf.py find` and reads and follows their SKILL.md. Use this whenever a skill you need is not in your listing, when skill-maestro or the whisper names a skill you cannot start, when Max asks to install, uninstall, shelve, hide or show a skill, or asks what the shelf hides. Pairs with skill-maestro and skill-finder.
