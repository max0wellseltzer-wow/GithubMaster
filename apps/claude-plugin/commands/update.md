---
description: Update GithubMaster and bring every tracked workspace up to date
allowed-tools: Bash(ghm:*)
---
Tell the user this updates GithubMaster itself and then re-applies each tracked workspace's recorded stacks
(each workspace's settings are saved in a backup first). Run `ghm list` to show which workspaces. Ask for a yes,
then run `ghm update`. Report each workspace's result in one line.
