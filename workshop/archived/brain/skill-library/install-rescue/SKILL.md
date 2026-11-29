---
name: install-rescue
description: Find every install a past session attempted (pip install, npm install, npx, claude plugin install, git clone, winget install) in the transcripts' Bash and PowerShell calls, check what is really installed today (installed_plugins.json, pip show, npm ls -g, the clone folder; winget is UNKNOWN, never guessed), and print one line per target with the sessions that tried it plus numbered fix steps for anything MISSING. Use this whenever Max asks "what did we try to install", "did that install ever finish", "continue the installs from other sessions", after a session died mid-install, or before re-installing something that may already be there. Reports only; installing anything still needs Max's yes.
---

# install-rescue

## The problem
Installs get started in one session and forgotten: a crash, a compaction or a closed terminal leaves nobody knowing
whether `claude plugin install ...` or `pip install fastembed` finished. Tonight's search for "every session that
attempted to install a skill, repo or plugin" was done by hand across 1.6 GB of transcripts.

## Procedure
1. `python install_rescue.py --days 30` (add `--project Autotrade`; `--no-probe` skips pip/npm checks).
2. States: INSTALLED, MISSING, GONE (a clone folder no longer there - scratch clones are meant to go), UNKNOWN
   (winget, or no cwd to look in), UNCHECKED (`--no-probe`).
3. Before calling a MISSING line a failure, open the session that tried it (the 8-char id): a plugin may have been
   UNINSTALLED on purpose later. Example (2026-10-26): typesafe and science-superpowers show MISSING because Max had
   them uninstalled - correct, no fix.
4. Give Max the fix steps that are real; install nothing without his yes.

## Usage
```
python install_rescue.py [--days 30] [--project SUBSTR] [--no-probe]
python install_rescue.py --selftest
```

## Proof
`--selftest` 13/13 PASS (pip version pins and flags, npm -g, plugin install, git clone url/dest/flag values, winget,
folder present/absent, shell-variable dests skipped, tool_use parsing). Live run 2026-10-27 `--days 5 --no-probe`:
37 targets in 110 transcripts; MISSING = the two plugins Max had removed; one winget (Node LTS) UNKNOWN.

## Limits
It sees only commands run through Bash/PowerShell tools. Uninstalls are not tracked, so read the session before
re-installing.
