The folder already has a README (`install/README.md`), so the stale and missing lines are given as a diff below. I checked it against the three scripts it describes, plus `README.md`, `.devcontainer/devcontainer.json`, `.github/workflows/ci.yml` and `cloud-environment/README.md`.

## What the README gets wrong or leaves out

1. **The macOS git step is wrong.** The README says git is installed with Homebrew (`install/README.md:14`). On macOS, `install.sh` actually runs `xcode-select --install` and then stops, asking you to run it again (`install/install.sh:34-36`). The package managers it really uses are apt-get, dnf, pacman, zypper and apk (`install/install.sh:37-41`).
2. **The Windows python detail is missing.** `install.ps1` ignores the Store's fake `python.exe` in `WindowsApps` (`install/install.ps1:33-35`). If that fake still wins, the error tells you to turn off the App execution aliases (`install/install.ps1:62`).
3. **The README doesn't say which PowerShell it needs.** It says "Windows 10 and 11" (`install/README.md:8`), but the script's own header says "PowerShell 5.1 or 7" (`install/install.ps1:1`). Whether it works on particular Windows versions: NOT CHECKED.
4. **`GHM_TOOLS=1` is undocumented.** It runs `ghm ready --all --install-tools`. In `install.sh` a failure there is ignored (`install/install.sh:70`); in `install.ps1` it is not (`install/install.ps1:77`). `GHM_SOURCE` is also passed to `ghm setup --source` (`install/install.sh:67`).
5. **The cloud script only works on some repositories.** The README says it works on "each repository in the session" (`install/README.md:33`). In fact it only touches folders with a `.git` that have `config/stack.txt` or `.claude/preset.txt`, or every repository when `GHM_PRESET` is given (`install/cloud-setup.sh:36-40`). `GHM_PRESET` replaces `.claude/preset.txt` rather than acting as a fallback (`install/cloud-setup.sh:38-39`).
6. **The cloud paste lines are different.** The script's own instructions show a `PRESET=""` line piped as `GHM_PRESET="$PRESET"` (`install/cloud-setup.sh:7-9`). They also give a different menu path for reaching the setup script (`install/cloud-setup.sh:4-5`). Finally, the setup script can't read the environment's saved variables (`install/cloud-setup.sh:12-13`).
7. **One cloud setting is undocumented.** `GHM_INSTALLER` (a local path or a URL to `install.sh`) is never mentioned (`install/cloud-setup.sh:26,29-30`).
8. **The `.devcontainer/` line is wrong.** It says any folder with `.devcontainer/` "gets the same" (`install/README.md:37`). The only devcontainer I found is this repo's own. It runs `install/install.sh` from the checkout, then `ghm setup --link` and `core.hooksPath` (`.devcontainer/devcontainer.json:8`). It does not track repositories, apply presets or install programs.
9. **There is no "what depends on it" section.** The dependents I found:
   - `README.md:12-14` gives the install lines.
   - `cloud-setup.sh` fetches `install.sh` (`install/cloud-setup.sh:26`).
   - The devcontainer runs `install/install.sh` (`.devcontainer/devcontainer.json:8`).
   - CI runs both installers on Linux, macOS and Windows (`.github/workflows/ci.yml:108-120`).
10. **Two different cloud setup paths.** `README.md:46` says the environment's setup script runs `python3 -B GithubMaster/loadout/cloudGHM.py .`, not `install/cloud-setup.sh`. Which one the live environment (`cloud-environment/versions/...`) uses: NOT CHECKED, because I couldn't list that folder.
11. `ghm uninstall --self [--yes]` (`install/README.md:41-42`): NOT CHECKED. I didn't read `loadout/ghmGHM.py`. CI only runs `ghm uninstall "$ws" --yes` (`.github/workflows/ci.yml:133`).
12. Whether `install/` holds any files besides these four: NOT CHECKED, because I couldn't list the folder.

## Diff

```diff
--- a/install/README.md
+++ b/install/README.md
@@ -5,23 +5,33 @@
 | File | For | Run it |
 |---|---|---|
 | `install.sh` | macOS, Linux, WSL, a cloud container | `curl -fsSL https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.sh \| sh` |
-| `install.ps1` | Windows 10 and 11 (PowerShell) | `irm https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.ps1 \| iex` |
-| `cloud-setup.sh` | a Claude Code cloud environment's setup script | paste the lines in "Cloud" below into the environment's setup script |
+| `install.ps1` | Windows, PowerShell 5.1 or 7; no administrator rights | `irm https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.ps1 \| iex` |
+| `cloud-setup.sh` | a Claude Code cloud environment's setup script: `install.sh`, then each set-up repository tracked, its preset and programs | paste the lines in "Cloud" below into the environment's setup script |
 | `README.md` | this page | |
 
 ## What install.sh and install.ps1 do, in order
 
-1. git: there, or installed (Homebrew, apt-get, dnf, pacman, zypper, apk; winget on Windows).
+1. git: there, or installed with apt-get, dnf, pacman, zypper or apk (as root, or with sudo); winget on Windows.
+   On macOS it starts `xcode-select --install` and stops: run it again once that finishes.
 2. uv: there, or installed by its own one-line installer (no admin rights).
 3. python 3.11 or newer as `python`: there, or `uv python install 3.12 --default`. Every hook a stack writes runs `python`.
+   On Windows the Store's `python.exe` stub does not count; if it still wins, switch off python.exe and python3.exe
+   under Settings, Apps, Advanced app settings, App execution aliases.
 4. `ghm`: `uv tool install` of GithubMaster.
 5. `ghm setup`: GithubMaster kept in `~/.githubmaster/home`, where the hooks find it across updates.
 
-Then: open a new terminal, and run `ghm init`.
+Then: open a new terminal, and run `ghm init` (`ghm help` lists every command). Running it again repairs an install.
 
 | Setting | Does |
 |---|---|
-| `GHM_SOURCE=<path or URL>` | installs from that wheel, folder or git URL instead of GitHub's default branch |
-| `GHM_TOOLS=1` | also installs the programs the pieces run (rtk, graphify...) |
+| `GHM_SOURCE=<path or URL>` | installs from that wheel, folder or git URL instead of `git+https://github.com/max0wellseltzer-wow/GithubMaster`; also given to `ghm setup --source` |
+| `GHM_TOOLS=1` | also runs `ghm ready --all --install-tools` (rtk, graphify...). A failure there is ignored by `install.sh`, not by `install.ps1` |
+
+On Windows set them first: `$env:GHM_TOOLS = "1"`.
 
 ## Cloud
 
-In claude.ai, open the environment's settings, then its setup script, and add:
+In claude.ai/code, open the environment menu in the session's title bar, then Edit, then Setup script, and add
+(set `PRESET` to a preset's name, or leave it empty):
 
-    curl -fsSL https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/cloud-setup.sh | sh
+    PRESET=""
+    curl -fsSL https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/cloud-setup.sh \
+      | GHM_PRESET="$PRESET" sh
 
-For each repository in the session it: installs `ghm`, tracks the repository, applies its preset
-(`.claude/preset.txt`, or `GHM_PRESET`) only into files git never sees, and installs the programs the pieces run.
+The setup script cannot read the environment's saved variables or secrets: settings go on the line itself.
+It installs `ghm` with `install.sh`. Then, for each repository with `config/stack.txt` or `.claude/preset.txt`
+(every repository when `GHM_PRESET` is given), it tracks it, applies the preset with `--local` (`GHM_PRESET`
+replaces `.claude/preset.txt`) only into files git never sees, and installs the programs its pieces run.
+`GHM_SOURCE` works as above; `GHM_INSTALLER=<path or URL>` runs a different `install.sh`.
 It always ends with exit 0, so a session always starts.
 
-A folder with `.devcontainer/` (GitHub Codespaces, VS Code Dev Containers) gets the same on its own.
+GithubMaster's own `.devcontainer/devcontainer.json` (Codespaces, VS Code Dev Containers) runs `install.sh` from its
+checkout (`GHM_SOURCE="$PWD"`), then `ghm setup --link`, so `ghm` runs this clone.
+
+## What depends on it
+
+| Who | Uses |
+|---|---|
+| `README.md` (top: "Install on any computer") | the `install.sh` and `install.ps1` lines; points here for the cloud line |
+| `cloud-setup.sh` | `install.sh`, fetched from `master` unless `GHM_INSTALLER` says otherwise |
+| `.devcontainer/devcontainer.json` | `sh install/install.sh` after every container is made |
+| `.github/workflows/ci.yml` (`install` job) | both installers, on Linux, macOS and Windows, installing the wheel CI just built |
+
+A change to a URL or a setting here must change those too. These scripts fetch from the `master` branch.
 
 ## Taking it off
```
