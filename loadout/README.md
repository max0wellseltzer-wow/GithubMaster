# Programs the pieces run

GithubMaster ships files and hooks, not programs. This table is the one list of the programs its pieces run and
how each is installed. `readyGHM.py` reads it: before a stack or preset installs a piece, it warns in a banner
about a program that is missing, and `--install-tools` (on `applyGHM.py`, `presets/presetGHM.py apply` and
`readyGHM.py`, and `ghm ready`) runs the install command for this PC's system. Winget is given
`--accept-source-agreements --accept-package-agreements` so it asks nothing.

The first table's install command is Windows'. The second table gives macOS's and Linux's; a cell left empty there
means the first table's command is the same on that system. `pkg <name>` in the Linux column is the system's own
package manager, whichever is there (apt-get, dnf, pacman, zypper, apk), run with sudo when not root.

A new piece that runs a program gets a row here, or its name added to a row's "needed by".
"needed by" names pieces by their last part; `x.*` is every variant of x. A program with no install command
is shown and never guessed. "also found at" is where a program counts as installed when it is not on PATH.

| program | needed by | install command | what it is | also found at |
|---|---|---|---|---|
| git | every piece | `winget install -e --id Git.Git` | every guard, check and hook asks git | |
| python | every piece | `uv python install 3.12 --default` | every hook runs `python`: 3.11 or newer, a real one, not the Windows Store stub | |
| uv | `graphify.*`, `fractal.base` | `winget install -e --id astral-sh.uv` | installs graphify, and runs its MCP server | |
| graphify | `graphify.*`, `fractal.base` | `uv tool install graphifyy[mcp]` | the code graph: dupes, cards, map and the graph MCP tools | |
| rtk | `rtk.base` | `winget install -e --id rtk-ai.rtk` | shortens command output | |
| claude | `rebuild.judge`, `fractal.herdr` | `powershell -NoProfile -Command "irm https://claude.ai/install.ps1 \| iex"` | the Claude Code command line: the judge's model call, herdr helpers | |
| hc | `fractal.herdr` | none: install by hand | herdr-core: starts helper sessions | |
| rustc | `route.nerve` | `winget install -e --id Rustlang.Rustup` | builds the native first layer on this PC; without it the same hook runs in Python, about 50 ms slower per prompt | `~/.cargo/bin/rustc`, `~/.cargo/bin/rustc.exe` |
| deck | `budget.deck` | none: install by hand | Max's Deck program (repo deck, Install-Deck.bat): runs many Claude sessions at once | |
| obsidian | `obsidian.base`, `obsidian.base+canvas`, `obsidian.base+dash`, `fractal.obsidian` (not obsidian.inbox: it reads the notes, never the app) | `winget install -e --id Obsidian.Obsidian` | the app that opens the vault | `~/AppData/Local/Programs/Obsidian/Obsidian.exe`, `~/AppData/Local/Obsidian/Obsidian.exe`, `C:/Program Files/Obsidian/Obsidian.exe`, `/Applications/Obsidian.app`, `/var/lib/flatpak/app/md.obsidian.Obsidian`, `~/.local/share/flatpak/app/md.obsidian.Obsidian`, `/snap/bin/obsidian` |

| program | macos | linux |
|---|---|---|
| git | `xcode-select --install` | `pkg git` |
| python | | |
| uv | `sh -c "curl -LsSf https://astral.sh/uv/install.sh \| sh"` | `sh -c "curl -LsSf https://astral.sh/uv/install.sh \| sh"` |
| graphify | | |
| rtk | `sh -c "curl -fsSL https://raw.githubusercontent.com/rtk-ai/rtk/refs/heads/master/install.sh \| sh"` | `sh -c "curl -fsSL https://raw.githubusercontent.com/rtk-ai/rtk/refs/heads/master/install.sh \| sh \|\| cargo install --git https://github.com/rtk-ai/rtk --locked rtk"` |
| claude | `sh -c "curl -fsSL https://claude.ai/install.sh \| bash"` | `sh -c "curl -fsSL https://claude.ai/install.sh \| bash"` |
| hc | | |
| rustc | `sh -c "curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs \| sh -s -- -y"` | `sh -c "curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs \| sh -s -- -y"` |
| deck | | |
| obsidian | `brew install --cask obsidian` | `flatpak install -y flathub md.obsidian.Obsidian` |
