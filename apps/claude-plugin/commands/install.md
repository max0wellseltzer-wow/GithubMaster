---
description: Install the ghm command on this computer
allowed-tools: Bash(curl:*), Bash(sh:*), Bash(uname:*)
---
Install GithubMaster's `ghm` command.
1. Find the system: Windows if `uname -s` starts with MINGW, MSYS or CYGWIN (or fails), else macOS or Linux.
2. Show the user the one line for their system and what it does (installs git if missing, uv, python 3.12 as
   `python` when there is no good one, then ghm; nothing needs admin rights except git through the system's package
   manager):
   - macOS, Linux, cloud: `curl -fsSL https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.sh | sh`
   - Windows (PowerShell): `irm https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.ps1 | iex`
3. On macOS or Linux, after a yes, run it. On Windows, ask the user to paste it into PowerShell.
4. Tell them to open a new terminal, then run /githubmaster:init.
