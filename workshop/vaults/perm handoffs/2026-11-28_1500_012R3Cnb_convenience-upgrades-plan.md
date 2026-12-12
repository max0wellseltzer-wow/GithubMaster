# Convenience upgrades: the plan of eleven, and what was built

Saved on Max's word, 2026-11-28: "save the list, do literally 1 2 3 4 5 6 7 8 9 10 11 to full completion".
Goal, in Max's words: installation on a cloud environment or a desktop "sublime and unimpeachable", downloads
"utterly comprehensive and functional across platform".

## The list, and where each one is

| # | Upgrade | Where it is now |
|---|---|---|
| 1 | One-command install on every system | `install/install.sh` (macOS, Linux, cloud), `install/install.ps1` (Windows) |
| 2 | A package with one command, `ghm` | `pyproject.toml`, `loadout/ghmGHM.py` |
| 3 | `readyGHM` installs programs on every system, not only winget | `loadout/readyGHM.py`, the macOS and Linux table in `loadout/README.md` |
| 4 | Cloud setup script and dev container | `install/cloud-setup.sh`, `.devcontainer/devcontainer.json` |
| 5 | CI on Windows, macOS and Linux | `.github/workflows/ci.yml`; the release: `.github/workflows/release.yml` |
| 6 | `ghm init`, the wizard that asks | `loadout/ghmGHM.py` (`init`) |
| 7 | `ghm update` and `ghm uninstall` with backups | `loadout/ghmGHM.py` (`update`, `uninstall`, `backup`) |
| 8 | Claude Code plugin and marketplace | `apps/claude-plugin/`, `.claude-plugin/marketplace.json` |
| 9 | Desktop app: tray, notices, scheduled doctor, keychain, auto-update, right-click "Make GHM workspace" | `apps/desktop/`; right-click: `ghm shell-integration install` |
| 10 | VS Code extension | `apps/vscode/` |
| 11 | Phone dashboard (a web app that installs, not a store app) | `apps/ui/`, served by `ghm serve --lan` |

## Proven here (Linux cloud container)

- `ghm --selftest`, `readyGHM --selftest` pass. The wheel builds; installed in a fake home, `ghm init`, `doctor`,
  `uninstall --yes` work end to end; `install.sh` and `cloud-setup.sh` exit 0.
- Plugin: `claude plugin validate` passes for the marketplace and the plugin.
- VS Code: 33 unit tests pass. Desktop: `cargo clippy` clean, a `.deb` built, notices seen under dbus.
- Dashboard against the real `ghm serve`: 7 pages, no console errors.

## Not proven here

- Windows and macOS: `install.ps1`, the desktop builds, signing, the tray. CI runs the installers on all three.
- The desktop updater end to end (off until the signing key exists).
- Workspace hooks committed with one PC's absolute path to GithubMaster do not run in the cloud.

## Only Max can do

1. Make the repository public, so the one-line installers can download.
2. Pick a LICENSE (none exists; the plugin validator noted it).
3. Desktop updates: run `npx @tauri-apps/cli signer generate`, put the public key in
   `apps/desktop/src-tauri/tauri.conf.json`, save the private key and its password as GitHub secrets
   `TAURI_SIGNING_PRIVATE_KEY` and `TAURI_SIGNING_PRIVATE_KEY_PASSWORD`. Steps: `apps/desktop/README.md`.
4. VS Code Marketplace and Open VSX: make a publisher, if the extension should be listed.
