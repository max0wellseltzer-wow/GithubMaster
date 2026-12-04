The README at `apps/desktop/src-tauri/README.md` already exists, so here are its changes as a diff. It has one wrong line (the updater key), one missing file, and no sections on how to run the app or what depends on this folder.

```diff
--- a/apps/desktop/src-tauri/README.md
+++ b/apps/desktop/src-tauri/README.md
@@ -1,13 +1,38 @@
 # apps/desktop/src-tauri
 
-The Rust side of the desktop app: the Tauri project, its config, its capabilities, its icons and its code.
+The Rust side of the desktop app: the Tauri v2 project, its config, its capabilities, its icons and its code.
+The crate is `githubmaster-desktop`, and its library is `githubmaster_desktop_lib`. It shows `apps/ui` in a window and
+adds a tray, background checks, notifications, the OS keychain, start at login and updates.
 
 | File | What it is |
 |---|---|
 | `Cargo.toml` | The crate's name and its dependencies: Tauri 2, the notification, autostart, updater and single-instance plugins, keyring, notify, serde and chrono |
 | `Cargo.lock` | The locked versions of every Rust dependency |
 | `build.rs` | The build script that hands the config and icons to Tauri |
-| `tauri.conf.json` | The app's name, window, the front end folder (`../../ui`), the bundle targets, the CSP and the updater endpoint and key placeholder |
+| `tauri.conf.json` | The app's name, window, the front end folder (`../../ui`), the bundle targets, the CSP, and the updater's endpoint and public key (updater artifacts off) |
+| `tauri.release.conf.json` | The release override: turns on `bundle.createUpdaterArtifacts`. Only `.github/workflows/release.yml` uses it |
 | `capabilities/` | What the window may call (see `capabilities/README.md`) |
 | `icons/` | The icons Tauri bundles (see `icons/README.md`) |
 | `src/` | The Rust code (see `src/README.md`) |
+
+Build output goes in `target/` and generated schemas go in `gen/`. Neither is committed (see `../.gitignore`).
+
+## How to run it
+
+Run these commands in `apps/desktop`, not in this folder. You need Node 22+ and Rust 1.92+ (`rust-version` in `Cargo.toml`).
+
+- `npm install`, then `npm run dev`: runs the app while you develop.
+- `npm run build`: makes unsigned installers in `target/release/bundle/`.
+- In this folder, `cargo check` checks only the Rust code.
+
+Each platform needs its own setup first; see `../README.md`.
+
+## What depends on it
+
+- `apps/desktop/package.json`: its `dev` and `build` scripts run the Tauri CLI on this project.
+- `.github/workflows/release.yml` (`desktop` job, on a `v*` tag): builds it on Windows, macOS and Linux with
+  `--config src-tauri/tauri.release.conf.json` and signs updates with `TAURI_SIGNING_PRIVATE_KEY`.
+- Installed apps check for updates at the `latest.json` endpoint in `tauri.conf.json`. If you change `plugins.updater.pubkey`,
+  apps already installed need one manual reinstall (see `../README.md`).
+- `.github/workflows/ci.yml` does not build this folder. Its `apps` job checks only `apps/vscode` and `apps/ui`.
```

Why each change:

- **Wrong line, the updater key:** the README calls it a "key placeholder". In fact `tauri.conf.json:42` has a full `pubkey` value, and `apps/desktop/README.md:68` calls it "The public key". The same file sets `createUpdaterArtifacts` to `false` (`tauri.conf.json:31`).
- **Missing file, `tauri.release.conf.json`:** it exists and sets `createUpdaterArtifacts` to `true` (`tauri.release.conf.json:3`). The release workflow passes it in (`.github/workflows/release.yml:72`).
- **Crate and library names:** from `Cargo.toml:3` and `Cargo.toml:10`. `main.rs` only calls `githubmaster_desktop_lib::run()` (`src/main.rs:6`).
- **Description line:** what the app adds comes from `src/lib.rs:1-2`.
- **`target/` and `gen/`:** the parent README says `.gitignore` keeps them out of git (`apps/desktop/README.md:13`). `capabilities/default.json:2` points its schema at `../gen/schemas/desktop-schema.json`.
- **How to run it:**
  - The scripts are in `apps/desktop/package.json:8-9`.
  - The versions and `cargo check` come from `apps/desktop/README.md:19,28`, plus `Cargo.toml:7`.
  - The output folders come from `apps/desktop/README.md:23-25`.
- **What depends on it:**
  - The release job is at `.github/workflows/release.yml:34-72`.
  - The updater endpoint is at `tauri.conf.json:43-45`.
  - The reinstall note is at `apps/desktop/README.md:77-78`.
  - In CI, the `apps` job only covers `apps/vscode` and `apps/ui/*.js` (`.github/workflows/ci.yml:138-157`).

I left the other rows as they are; they match what I read (`Cargo.toml:17-26`, `build.rs:3`, `Cargo.lock:1`).

Not checked:
- I could not list folders, so this folder may hold files I didn't see.
- I didn't read `apps/ui` to see which Tauri commands it calls.
- I didn't open `../.gitignore` itself, only the parent README's description of it.
- I didn't read the `src/*.rs` modules other than `lib.rs` and `main.rs`.
