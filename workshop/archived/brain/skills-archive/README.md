# skills-archive

Skills moved out of the live library on 2026-10-26 at Max's word ("move them"), so their names stop costing
tokens in every session's skill list. Nothing was deleted.

These 53 were never called with the Skill tool, never typed as /name, and none of their files was named in a
command, across all 660 Claude Code transcripts on the PC. Skills a hook runs, the core listing, skill-maestro,
both pack tiers and any skill named in another skill's scripts were kept. gray-goo-guard came back the same day:
code-types/types.json grafts it into the wardsmith type, and its selftest failed without it (52 remain here).

Each folder is the desktop copy (`~/.claude/skills`, the source of truth). For 11 of them the repo copy differed;
the old repo versions are in git history under `.claude/skills/<name>`.

To bring one back: copy `skills-archive/<name>` into `~/.claude/skills/<name>` (desktop) and
`.claude/skills/<name>` (repo), or run the skills sync after the desktop copy is back.
