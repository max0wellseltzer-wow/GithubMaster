# Start load: the skills from #342 (2026-12-13)

Measure only. Nothing was removed or shortened. Removing a skill is Max's decision; a description is a byte copy
of the brain repo's `skill-library`, so shortening one means changing it there.

## What came in

`git log --stat -5 -- CLAUDE.md .claude/rules .claude/skills`: commit `20dc4253` "skills: install 15 recommended
library skills (#342)" added 15 `SKILL.md` files. Nothing else in the five commits touched CLAUDE.md or rules.

The acupuncturist's own count (`acupuncturistGHM.load`), at `20dc4253^` and now:

| part | before #342 | now |
|---|---|---|
| CLAUDE.md | 2,993 | 2,993 |
| rules | 0 | 0 |
| skills | 10,570 | 16,268 |
| total | 13,563 (13.6 KB) | 19,261 (19.3 KB) |

So the whole growth, +5,698 B, is the 15 skills.

## Per skill (the 15 new ones)

"start bytes" = name + full description as listed to the model (folded `>-` descriptions joined). No other
skill-cueing hook exists here: `skill_cue.py` is the only one.

| skill | start bytes | cue covers it? | proposed action |
|---|---|---|---|
| brittle-test-audit | 776 | no | shorten the description |
| staged-secret-scan | 766 | no | shorten the description |
| hook-preflight | 754 | no | shorten the description |
| semgrep | 714 | no | cue-only |
| token-usage-guide | 707 | no | shorten the description |
| agentic-actions-auditor | 594 | no | cue-only |
| commit-work | 278 | no | keep |
| python-performance-optimization | 228 | no (profile-first's SLOW words would fit) | cue-only |
| python-testing-patterns | 221 | no | cue-only |
| block-no-verify-hook | 220 | no | keep |
| changelog-automation | 218 | no | cue-only |
| agent-md-refactor | 197 | no | cue-only |
| crafting-effective-readmes | 177 | no | cue-only |
| flaky-test-verdict | 162 | no | keep |
| powershell-windows | 98 | no | keep (cheap; Max works on a Windows PC) |
| **total** | **6,110** | | |

If all of it were done: cue-only saves about 2,350 B; cutting the four long descriptions to about 250 B each saves
about 2,000 B more. That would bring the skills part back close to where it was before #342.

## Can skill_cue cue them on demand?

Not today. `.claude/hooks/skill_cue.py` cues three project skills on fixed words (profile-first and steward on
prompt/bash words; already-done on the first edit of a file the base branch has moved on), plus **plugin** skills
under `~/.claude/plugins` (fixed `PLUGINS` lines, or `auto_words` read from the skill's own SKILL.md). It never
looks at `.claude/skills/`, so none of the 15 is covered.

Making a skill cue-only would take two steps:
1. Hide it from the listing: `skillOverrides: {"<name>": "user-invocable-only"}` in `.claude/settings.json`, as
   already done for 17 others (skill-shelf's way). It stays on disk and in Max's `/` menu.
2. Extend `skill_cue.py` (update it, do not add a new hook) to cue hidden `.claude/skills/*` too, telling the
   session to read and follow the SKILL.md, because the Skill tool cannot start a hidden skill.

For step 2, `auto_words` alone is weak here: 14 of the 15 descriptions quote no phrase, so it would only fire on
the skill's own name (`/semgrep`, `python-testing-patterns`). Useful cues need fixed word lines like profile-first's,
e.g. "semgrep|static analysis|SAST", "changelog|release notes", "README", "GitHub Actions workflow audit".

## Found on the way

- **The acupuncturist overcounts.** `acupuncturistGHM.load` counts every `SKILL.md`, including the 7 project skills
  hidden by `skillOverrides` or `disable-model-invocation` (bet-first, grill-me, handoff,
  improve-codebase-architecture, retro, triangulate, wait-what). `benchGHM.model_skills` already leaves those out.
- **Both counters undercount folded descriptions.** They sum lines starting `name:` / `description:`, so semgrep's
  `description: >-` counts 28 B while it lists 714 B.
- Listed now, all skills: 15,436 B by the full count (acupuncturist says 16,268 B; bench says 15,454 B).
- brittle-test-audit, flaky-test-verdict, hook-preflight, staged-secret-scan and token-usage-guide have no
  `SOURCE.txt`, unlike the other ten. Before shortening one in the brain repo, check that the brain copy really
  is where it comes from.

## Decisions for Max

1. Which skills to make cue-only (needs the skill_cue extension above) or remove.
2. Whether to shorten the four long descriptions in the brain repo's `skill-library`.
3. Whether the acupuncturist should count only listed skills, and count folded descriptions in full.

## Done on 2026-12-14 (Max's answers)

1. **Cue-only, yes.** `.claude/hooks/skill_cue.py` has a `HIDDEN` table: each skill gets match words and a short
   summary that points to its SKILL.md. The cue costs 0 bytes at start and adds one line when a prompt fits. The 4
   long ones (brittle-test-audit, staged-secret-scan, hook-preflight, token-usage-guide) and the 7 cue-only ones
   are in it. Each has a prompt case in the selftest, and `--audit` counts its cues.
2. **No shortening in the brain repo.** The short summaries live in `skill_cue.py`; the brain copies stay byte for
   byte.
3. **Byte counts fixed.**
   - `acupuncturistGHM.listed_skills` is now the one counter. It leaves hidden skills out (skillOverrides in
     settings.json or settings.local.json, or `disable-model-invocation`) and counts multi-line descriptions whole.
   - `benchGHM.model_skills` and `start_bytes` read it.
   - `benchGHM.run_hooks` no longer counts a SessionStart group whose matcher names another source (compact_keep's
     `compact` group) at a startup.
4. **Start data cleaned.**
   - `rtk_guard --start` is silent while RTK is on, and still loud when it is off. It used to print "RTK is on: N
     tokens saved" to every session.
   - `shutdown_stub` no longer shows a "Ready to resume" card for a session that left nothing: 0 commits,
     nothing uncommitted, no goal, no words on what is open.

Hiding the 11 skills (`skillOverrides` "user-invocable-only" in `.claude/settings.json`) takes off 5,374 B more:
skills drop from 15,508 B to about 10,134 B by the new count.
