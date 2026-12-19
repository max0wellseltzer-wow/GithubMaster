The README at `apps/desktop/README.md` is mostly accurate. I checked it against the code and found three stale lines and one missing section. Here they are as a unified diff:

```diff
--- a/apps/desktop/README.md
+++ b/apps/desktop/README.md
@@ -10,7 +10,7 @@
 |---|---|
 | `package.json` | The npm scripts (`dev`, `build`, `tauri`) and the one dev dependency, `@tauri-apps/cli` |
 | `package-lock.json` | The locked versions of the npm dependencies |
-| `.gitignore` | Keeps `node_modules/`, `src-tauri/target/` and `src-tauri/gen/` out of git |
+| `.gitignore` | Keeps `node_modules/`, `src-tauri/target/`, `src-tauri/gen/` and signing keys (`*.key`, `*.key.pub`) out of git |
 | `app-icon.png` | The 1024 by 1024 source icon; `tauri icon` makes every icon size from it |
 | `src-tauri/` | The Rust side of the app (see `src-tauri/README.md`) |
 
@@ -43,7 +43,8 @@
 ## Background behaviour
 
-- Every `poll_minutes` (default 10) the app runs `ghm api status` and `ghm api usage` for each workspace.
+- At start, and then every `poll_minutes` (default 10, kept between 1 and 1440), the app runs `ghm api status` once
+  for all workspaces, then `ghm api usage <path>` for each workspace.
 - A file watcher on each workspace's `.claude/settings.json`, `.claude/settings.local.json`, `CLAUDE.md` and
   `config/stack.txt` re-checks that workspace two seconds after a change.
@@ -73,6 +74,8 @@
 `v*` tag) adds `src-tauri/tauri.release.conf.json`, which turns on `bundle.createUpdaterArtifacts`: each installer is
 signed with the secrets, and `latest.json` is published at
 `https://github.com/max0wellseltzer-wow/GithubMaster/releases/latest/download/latest.json`, where the app looks.
+The release is made as a draft (`releaseDraft: true`), so that URL only works after someone publishes the draft on
+GitHub.
 
 A lost private key cannot be recovered: make a new pair (`npx @tauri-apps/cli signer generate -w <file>`), put the new
@@ -100,6 +103,16 @@
 - Windows and macOS builds, installers, signing, notarization, and the tray on each of them.
 - The updater end to end (needs the real keys and a published `latest.json`).
 - The Linux tray under GNOME without the AppIndicator extension (the tray is not shown there).
-- Real `ghmGHM.py`: it did not exist when this was built, so the app was tested against a stand-in that returns the contract JSON.
+- The real CLI: the app was tested against a stand-in that returns the contract JSON. `loadout/ghmGHM.py` now exists
+  and has `ghm api`, but the app has not been checked against it here.
 - Tray menu clicks (Open dashboard, Run doctor on all, Quit), the nightly bench, start at login, and the keychain on a real desktop with Secret Service.
+
+## What depends on this folder
+
+- `.github/workflows/release.yml`: its `desktop` job runs `npm ci` here and builds with `tauri-apps/tauri-action`
+  (`projectPath: apps/desktop`, `--config src-tauri/tauri.release.conf.json`) on Windows, macOS (universal) and
+  Ubuntu 22.04.
+- That workflow's header comment points to this README for where the updater's public key goes.
+- The `ci.yml` workflow does not build this app; its `apps` job only covers `apps/vscode` and `apps/ui`.
```

## Why each change

- **`.gitignore` row (line 13):** The file also ignores `*.key` and `*.key.pub` (`apps/desktop/.gitignore:5-7`), and the README doesn't mention them.
- **Polling line (line 46):** The README says both commands run for each workspace, which isn't quite right.
  - `ghm api status` runs once with no workspace argument (`apps/desktop/src-tauri/src/monitor.rs:243`).
  - `ghm api usage <path>` runs once per workspace (`monitor.rs:336-337`).
  - The first check runs right away at start, because the timer starts at the current time (`monitor.rs:195, 220`).
  - The value is kept between 1 and 1440 (`apps/desktop/src-tauri/src/settings.rs:62`).
- **Updates section (around line 75):** The release workflow creates a draft release (`.github/workflows/release.yml:70`), so the `latest.json` URL won't work until someone publishes the draft. NOT CHECKED: whether anyone does this by hand.
- **Line 103:** It says `ghmGHM.py` "did not exist", but `loadout/ghmGHM.py` is there now and lists `ghm api` (`loadout/ghmGHM.py:1, 23`). I can't tell if the app has been run against it, so the new wording only says it hasn't been checked here.
- **New "What depends on this folder" section:**
  - The release job builds this folder (`release.yml:59-72`).
  - Its header comment points to this README (`release.yml:5-7`).
  - `ci.yml`'s `apps` job doesn't build it (`.github/workflows/ci.yml:138-157`).
  - NOT CHECKED: whether any other workflow or file in the repo refers to `apps/desktop`. I only read `ci.yml` and `release.yml`.

## Lines I checked that are still correct

- **CLI lookup order (lines 34-39):** Matches `apps/desktop/src-tauri/src/cli.rs:69-75` and `cli.rs:99-144`.
- **Defaults and nightly bench (lines 46, 51, 53-54):** The default values match `settings.rs:31-40`, and the 02:00 bench matches `monitor.rs:383-395`.
- **Fault notifications (lines 49-52):** The "healthy to faulty, first check is only the baseline" rule matches `monitor.rs:268`, and "notify once per session, not remembered after a restart" matches `monitor.rs:182-183, 348`.
- **Window and launch behaviour (lines 57-58):** Close-to-tray, starting hidden at login (`--background`) and the single-instance behaviour match `apps/desktop/src-tauri/src/lib.rs:21-23, 25-28, 46-51, 61-65`.
- **Rust version and keyring (lines 19, 62):** Rust 1.92 and the keyring backends match `apps/desktop/src-tauri/Cargo.toml:7, 22`.
- **Updater settings (lines 68-75):** The updater endpoint and public key are in `apps/desktop/src-tauri/tauri.conf.json:40-46`. `createUpdaterArtifacts` is `false` there (`tauri.conf.json:31`) and `true` in `apps/desktop/src-tauri/tauri.release.conf.json:3`.
- **npm scripts (lines 11, 23-28):** Match `apps/desktop/package.json:6-12`.

## Not checked

- Whether `app-icon.png` exists and is 1024×1024.
- The "Verified here" tool versions (Rust 1.97 and the others).
- The tray menu labels in `tray.rs`, the keyring code in `secrets.rs`, and `commands.rs`.

`src-tauri/README.md` is outside this folder, but it has a related gap: its file table doesn't list `tauri.release.conf.json` (`apps/desktop/src-tauri/README.md:5-13`). It also calls the updater public key a "placeholder" (line 10), but `tauri.conf.json:42` holds an actual key value.
