---
description: Check and install the programs this workspace's pieces run (rtk, graphify, uv, python...)
allowed-tools: Bash(ghm:*)
---
Run `ghm api programs .` and list, in plain words, each program the workspace needs that is missing, with
what it is for and its install command. Ask for a yes, then run `ghm ready . --install-tools`. Say what is still
missing after (a program installed by winget needs a new terminal).
