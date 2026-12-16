# install/

The scripts that put GithubMaster's one command, `ghm`, on a computer. Each is safe to run again.

| File | For | Run it |
|---|---|---|
| `install.sh` | macOS, Linux, WSL, a cloud container | `curl -fsSL https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.sh \| sh` |
| `install.ps1` | Windows 10 and 11 (PowerShell) | `irm https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.ps1 \| iex` |
| `cloud-setup.sh` | a Claude Code cloud environment's setup script | paste the lines in "Cloud" below into the environment's setup script |
| `free/` | a free Claude account (chat app, no Claude Code) | copy `free/all-in-one.txt` into claude.ai Settings, Profile, personal preferences; steps in `free/README.md` |
| `README.md` | this page | |

## What install.sh and install.ps1 do, in order

1. git: there, or installed (Homebrew, apt-get, dnf, pacman, zypper, apk; winget on Windows).
2. uv: there, or installed by its own one-line installer (no admin rights).
3. python 3.11 or newer as `python`: there, or `uv python install 3.12 --default`. Every hook a stack writes runs `python`.
4. `ghm`: `uv tool install` of GithubMaster.
5. `ghm setup`: GithubMaster kept in `~/.githubmaster/home`, where the hooks find it across updates.

Then: open a new terminal, and run `ghm init`.

| Setting | Does |
|---|---|
| `GHM_SOURCE=<path or URL>` | installs from that wheel, folder or git URL instead of GitHub's default branch |
| `GHM_TOOLS=1` | also installs the programs the pieces run (rtk, graphify...) |

## Cloud

In claude.ai, open the environment's settings, then its setup script, and add:

    curl -fsSL https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/cloud-setup.sh | sh

For each repository in the session it: installs `ghm`, tracks the repository, applies its preset
(`.claude/preset.txt`, or `GHM_PRESET`) only into files git never sees, and installs the programs the pieces run.
It always ends with exit 0, so a session always starts.

A folder with `.devcontainer/` (GitHub Codespaces, VS Code Dev Containers) gets the same on its own.

## Taking it off

    ghm uninstall --self          # shows what it would do
    ghm uninstall --self --yes    # each tracked workspace cleaned, then GithubMaster off this computer
