---
name: skill-to-plugin
description: Package one skill folder as an installable Claude Code plugin - writes .claude-plugin/marketplace.json, plugin.json, README.md and skills/<name>/..., leaves out state/, ledgers, chains, __pycache__, HISTORY, logs, .env and personal MAX_ files by default and lists every file it left out, refuses an existing output folder, scans everything written for keys and emails (staged-secret-scan's scanner) and runs `claude plugin validate` when the CLI is present. Use this whenever Max asks to share, publish, package or ship a skill as a plugin, someone is about to write a package_plugin.py by hand for one skill, a skill must go to another machine or person, or before a plugin folder is pushed to GitHub. Pairs with skills-land (the repo sync, not a plugin), staged-secret-scan and plugin-authoring (mods, not skill packaging).
---

# skill-to-plugin

From session max-24 (2026-10-22, transcript L3836 and L4151). To share the SKILL Maestro, a one-off
`skill-maestro-workspace/package_plugin.py` was written with a hand KEEP list of 16 files, a comment saying what
not to ship (state/ ledgers, per-library intents, the HISTORY research log), and placeholder owner and license.
The steps that are not about the maestro - layout, exclusions, refusing to overwrite, a secret scan, validate - are
this tool, for any skill.

## The tool

`skill_to_plugin.py`, pure stdlib, `--selftest` 15/15.

```
python skill_to_plugin.py SKILL_DIR OUT_DIR [--name N] [--version 0.1.0] [--owner NAME] [--license MIT]
                          [--exclude GLOB ...] [--include GLOB ...] [--no-validate]
python skill_to_plugin.py --selftest
```

- Name and description come from SKILL.md frontmatter (`--name` overrides).
- Default exclusions (globs on the relative path and on each path part): state, `*ledger*`, `*.chain.jsonl`,
  `__pycache__`, `*.pyc`, tool caches, `HISTORY*`, `*.log`, `.env*`, `*.lock.json`, `MAX_*`, `*personal*`, `.git`,
  `*.bak`, `*.tmp`. Every excluded file is printed with the glob that excluded it. `--include` brings one back.
- Sibling skills: a shipped .py file that loads another skill of the library (`SK / "pov-core"` on sys.path, a
  `for _s in (...)` loop over skill names joined to the library root, or an import of a module only a sibling
  folder holds) is listed under NEEDS SIBLING SKILLS. Installed alone, such a plugin validates and then fails on
  its first import, so the build exits 3. A skill's name used as a plain word in quotes is not a dependency.
- Exit 0 built and clean; 2 REFUSED (OUT_DIR exists, or no SKILL.md); 3 built but the scan found something, a
  sibling skill is needed, or validate failed. A finding leaves the folder in place for you to read; fix the source and build to a new folder.
- Nothing is published or installed. Install route after a push: `claude plugin marketplace add <owner>/<repo>`
  then `claude plugin install <name>@<name>`.

## Real run (2026-10-24)

`declared-count` into scratchpad\plugin_out_declared_count2: shipped 2 files, scan 0 findings, then
`claude plugin validate`:
```
VALIDATE rc=0: ... LICENSE: License missing (LICENSE_MISSING) ... ? Validation passed
```
Validation passes; the plugin directory (the catalog) would also want a license (`--license SPDX`) and an icon.
The second run into the same folder printed `REFUSED: ... exists: pick a new folder (never overwritten)`.

## Uses and limits
- One skill per plugin. A multi-skill bundle needs a different layout (one marketplace, several plugins).
- The exclusion list is a guess at what is personal. Read the "excluded" and "shipped" lists before a push; a
  personal file with an ordinary name ships.
- The scanner masks hits; it does not judge them. Public contact addresses still need a decision.
- No icon is made. `--profile directory` on validate is left to the caller.

## Scars
- 2026-10-22 (L3836, L4151): package_plugin.py for the maestro was a hand KEEP list; a new file in the skill
  would silently not ship, and a new ledger would ship only if listed. This tool ships by default and excludes by
  rule, listing both.
- 2026-10-24: first real run crashed printing validate's check-mark characters on the cp1252 console
  (UnicodeEncodeError); stdout now uses errors="replace".
- 2026-10-24: foundry dry run passed yaml-safe, metaphor, finder (top hit skills-land 0.27 vs 0.6), collision;
  stopped only at source-labels (no claim lines in a pitch).
- 2026-10-29 (cloud session 012R3CnZ, a lead from the bpb-branch mining): the tool never looked at imports, and 293
  of the library's 1,217 skills load a sibling (209 of them pov-core), so a plugin built from any of them installed
  cleanly and broke at its first import. The sibling check names them; the first version also flagged skill names
  used as words ("momentum" as a signal name) and was narrowed to path joins.
