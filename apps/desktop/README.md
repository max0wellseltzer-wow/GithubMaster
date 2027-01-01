# apps/desktop

The GithubMaster desktop app (Windows, macOS, Linux). It is a Tauri v2 window that shows `apps/ui`, plus what a web page
cannot do on its own: a tray icon, background checks that run all the time (Claude Code hooks only run while a session
runs), notifications, the system keychain for API keys, start at login, and updates.

## Files

| File | What it is |
|---|---|
| `package.json` | The npm scripts (`dev`, `build`, `tauri`) and the one dev dependency, `@tauri-apps/cli` |
| `package-lock.json` | The locked versions of the npm dependencies |
| `.gitignore` | Keeps `node_modules/`, `src-tauri/target/` and `src-tauri/gen/` out of git |
| `app-icon.png` | The 1024 by 1024 source icon; `tauri icon` makes every icon size from it |
| `src-tauri/` | The Rust side of the app (see `src-tauri/README.md`) |

## Build the installers

Node 22 or later and Rust (stable, 1.92 or later) are needed everywhere. Run every command in `apps/desktop`.

| Platform | Extra setup | Command | Output |
|---|---|---|---|
| Windows 10 or 11 | WebView2 (already on Windows 11); Visual Studio Build Tools with "Desktop development with C++" | `npm install` then `npm run build` | `src-tauri\target\release\bundle\msi\` and `nsis\` |
| macOS 13 or later | Xcode Command Line Tools (`xcode-select --install`) | `npm install` then `npm run build` | `src-tauri/target/release/bundle/dmg/` and `macos/` |
| Linux (Ubuntu 22.04 or 24.04) | `sudo apt-get install -y libwebkit2gtk-4.1-dev libayatana-appindicator3-dev librsvg2-dev libsoup-3.0-dev libjavascriptcoregtk-4.1-dev build-essential libssl-dev libxdo-dev libdbus-1-dev pkg-config` | `npm install` then `npm run build` | `src-tauri/target/release/bundle/deb/`, `appimage/`, `rpm/` |

To build one format only, add `-- --bundles <name>`, for example `npm run build -- --bundles deb`.
To run it while developing, use `npm run dev`. To check the Rust code alone, run `cargo check` in `src-tauri`.
To run the Rust unit tests, run `cargo test` in `src-tauri` (Linux needs the same libraries as the build). They test
the settings file, secret names, the CLI bridge (against a stand-in `ghm` script, macOS and Linux only), the status and
usage JSON, and the tray's tooltip and colour; nothing that needs a window, the tray or the keychain.

Building on Windows and macOS is not tested from this repository yet; the Linux build was tested (see Verified below).

## The CLI the app runs

The app runs the Python CLI for everything it does. It looks in this order:

1. The command typed in Settings (saved in the app's config folder).
2. `ghm` on PATH.
3. `<GHM_HOME>/loadout/ghmGHM.py` with `python3` or `python` (on Windows `python`, then `py -3`).
4. `~/.githubmaster/home/loadout/ghmGHM.py` with the same Python choice.

Settings shows which one was used, or why none was found. The CLI's `api` commands print JSON; its actions print text
and an exit code.

## Background behaviour

- Every `poll_minutes` (default 10) the app runs `ghm api status` and `ghm api usage` for each workspace.
- A file watcher on each workspace's `.claude/settings.json`, `.claude/settings.local.json`, `CLAUDE.md` and
  `config/stack.txt` re-checks that workspace two seconds after a change.
- A workspace that goes from healthy to faulty sends a notification. The first check after start sets the baseline and
  sends nothing.
- A session over `token_alert` (default 2,000,000) sends one notification. The app does not remember this across a
  restart, so a long-running big session notifies again after a restart.
- Scheduled doctor: every `doctor_every_hours` hours (0 is off) runs `ghm doctor` on every workspace and notifies a summary.
- Nightly bench: when turned on, runs `ghm run bench` at 02:00 local time, once per day.
- The tray icon is green when every workspace is healthy, red when any has faults, grey when none is tracked. Its
  tooltip counts the faults. "Healthy" means alive with no fault lines.
- Closing the window hides it; Quit is in the tray menu. Start at login starts it hidden in the tray.
- A second launch shows the running app's window.

## Keys

Keys go to the operating system keychain through the `keyring` crate: Keychain on macOS, Credential Manager on Windows,
Secret Service on Linux. Nothing writes a key to a file. On Linux a Secret Service provider must be running (GNOME
Keyring or KWallet); without one, Keys shows the keychain's error.

## Updates: one-time setup before the first release

The public key is in `src-tauri/tauri.conf.json` (`plugins.updater.pubkey`). Its private key is not in this
repository: it stays on the machine that builds a release, in two environment variables for the build,
`TAURI_SIGNING_PRIVATE_KEY` (the key file's text, or its path) and `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` (its password).
Never commit the private key.

## Release builds (on each system; no GitHub Actions)

GitHub Actions starts no job on this account (2026-12-31), so the release workflow that built this app on Windows, macOS
and Linux runners is gone. Tauri cannot build for another system, so each installer is built on its own system, in
this folder, with Node 22 and Rust stable (Linux also needs the libraries: `sudo apt-get install -y
libwebkit2gtk-4.1-dev libayatana-appindicator3-dev librsvg2-dev libsoup-3.0-dev libjavascriptcoregtk-4.1-dev libxdo-dev`):

    npm ci
    npx tauri build --config src-tauri/tauri.release.conf.json                                   # Windows (Max's PC), Linux
    npx tauri build --target universal-apple-darwin --config src-tauri/tauri.release.conf.json  # macOS (rustup target add aarch64-apple-darwin x86_64-apple-darwin)

The installers land in `src-tauri/target/<target/>release/bundle/` (Windows: `msi/*.msi` and `nsis/*-setup.exe`;
Linux: `appimage/*.AppImage`, `deb/*.deb`; macOS: `macos/*.app.tar.gz`, `dmg/*.dmg`). With the signing key set, each
updater artifact gets a `.sig` beside it. Then, from the repository root:

    python -B workshop/build/releaseGHM.py make vX.Y.Z --add apps/desktop/src-tauri/target/release/bundle/msi/<file>.msi ...

uploads them to the draft release and writes `latest.json` for each signed one (merged with the systems already there,
so a second machine's build adds to it). On the second machine, once the first has tagged: `git checkout vX.Y.Z` (master
may have moved on since), then the same command: with the tag already on GitHub it proves, builds and tags nothing
again and uploads only those files and the merged `latest.json`. The app looks for it at
`https://github.com/max0wellseltzer-wow/GithubMaster/releases/latest/download/latest.json`, which answers once Max
publishes the draft. A system with no build in a release gets no update from it.
`npm run build` makes unsigned installers and needs no key.

A lost private key cannot be recovered: make a new pair (`npx @tauri-apps/cli signer generate -w <file>`), put the new
public key in `tauri.conf.json` and keep the new private key on the release machine. Apps already installed then need
one manual reinstall.

## Icons

`app-icon.png` is the source. To rebuild the set: `npx tauri icon app-icon.png -o src-tauri/icons`, then delete the
`android` and `ios` folders it makes (this app is desktop only).

## Verified here

Ubuntu 24.04, Node 22, Rust 1.97:

- `npm install`, then `npx tauri icon app-icon.png -o src-tauri/icons`.
- `cargo check` and `cargo clippy` in `src-tauri`: no errors, no warnings.
- `cargo test` in `src-tauri`: 30 unit tests pass; `cargo clippy --all-targets`: no warnings (2026-12-12).
- `npx tauri build --bundles deb`: builds `GithubMaster_0.1.0_amd64.deb`.
- The debug app started under a virtual display: the window showed the Workspaces page from a stand-in `ghm` on PATH,
  and the stand-in's answers appeared in the cards.
- Under a D-Bus session: an over-limit session raised a notification; a workspace that went from healthy to faulty
  after its `CLAUDE.md` changed raised "Workspace has a fault" once.
- The UI in a browser at 1280 and 390 pixels, and the desktop mode with a mocked Tauri bridge (see `apps/ui/README.md`).

## Not verified

- Windows and macOS builds, installers, signing, notarization, and the tray on each of them.
- The updater end to end (needs the real keys and a published `latest.json`).
- The Linux tray under GNOME without the AppIndicator extension (the tray is not shown there).
- Real `loadout/ghmGHM.py`: it exists now, but the app was built and tested against a stand-in that returns the contract JSON.
- Tray menu clicks (Open dashboard, Run doctor on all, Quit), the nightly bench, start at login, and the keychain on a real desktop with Secret Service.
