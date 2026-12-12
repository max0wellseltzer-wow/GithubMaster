---
name: gray-goo-guard
description: A replication cap and kill switch for code that copies itself - scan a skill library or repo (read-only) for SELF-COPY (a copy or write call naming the file's own path), SELF-SPAWN (a process launch of its own file), INSTALL (schtasks, Register-ScheduledTask, crontab, Startup folder, Run key, settings.json hooks, writes into .claude/skills) and OVER-CAP (more than --cap byte-identical copies of one tool in different folders), with a line-level allow marker, verdict KILL (self-copy or over-cap) / REVIEW (install or self-spawn mentions only) / CLEAN. Use this whenever a wave of generated skills lands, before syncing a skills folder, when Max asks "does anything copy or install itself?", after building any reproduce/spawn/hook skill, or on a schedule over the library. Pairs with prion-guard, hook-preflight, running-guard and skill-health.
---

# gray-goo-guard

Catalogue name: `gray-goo-guard` (#107; #104 in the 2026-10-13 cross-pollination doc: "safety for the whole reproduction theme").

## The problem

The 2026-10-16 build spec bans self-copying skills outright (wildfire-lint, retrotransposon-snippet, von-neumann-probe and others were not built) and says nothing may copy itself or install hooks. A ban needs a detector. Real run on 2026-10-16 over C:\Users\Max\.claude\skills, before the verdict ladder existed: **92 findings**.

- **3 SELF-COPY**: land-a-change, numbers-pass and precommit-bundle each write a git hook that calls their own file. That is legitimate when run on request, and now visible.
- **8 SELF-SPAWN**: selftests re-running their own CLI.
- **70 INSTALL**: mostly guards that name scheduler commands to block them (running-guard 21, built-not-wired 11).
- **11 OVER-CAP**: office validators copied byte-identically 3 times inside a synced plugin folder.

Nothing there replicates on its own. Now the claim has a number.

## Procedure

1. Run over the library or repo: `python gray_goo_guard.py C:\Users\Max\.claude\skills`.
2. Act on the verdict:
   - **KILL** (exit 2): read every SELF-COPY and OVER-CAP line. A real self-replicator is quarantined (archive it, then remove it). A deliberate copy gets the `gray-goo: allow` marker on its line, with a reason in the SKILL.md.
   - **REVIEW** (exit 1): skim the INSTALL and SELF-SPAWN lines. Mentions inside guards are fine.
3. Keep `--cap` at 2 for tool files. Shared helpers belong in one place, not three byte-identical copies.

## Tool

```
python gray_goo_guard.py ROOT [--cap 2] [--json]
python gray_goo_guard.py --selftest
```
Output: `SELF-COPY  copier/t.py:2  shutil.copy(__file__, dest)` ... `92 finding(s); VERDICT KILL`.

Selftest: 10 checks (a data copy is clean, SELF-COPY, SELF-SPAWN, INSTALL, PowerShell Copy-Item $PSCommandPath, the allow marker, CRLF-blind OVER-CAP, cap 4 allows, the guard does not flag itself, the verdict ladder). **Planted 1, caught 1.** Loosening the cap by 2 failed the OVER-CAP check.

## Limits

Patterns are line-level regexes. A copy split across lines (path in one variable, copy call on the next) is missed, and documentation lines that name scheduler commands are flagged. It reads every .py, .ps1, .bat, .cmd and .sh file and changes nothing.

Pairs with prion-guard, hook-preflight, running-guard and skill-health.

## Provenance

`skill-foundry dry run 2026-10-16: gray-goo-guard: PASSES ALL GATES`. Finder top hit: prion-guard, norm 0.21.
