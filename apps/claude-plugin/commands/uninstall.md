---
description: Take GithubMaster's pieces out of this workspace (shows what first)
allowed-tools: Bash(ghm:*)
---
1. Run `ghm uninstall .` (without --yes it changes nothing: it shows what it would delete, edit and keep).
2. Show the user that list in plain words. Files listed as "keep" were changed since GithubMaster wrote them and
   stay. Everything changed is saved in a zip first.
3. Only after a clear yes, run `ghm uninstall . --yes` and say where the backup is.
