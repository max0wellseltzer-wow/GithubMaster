# apps/desktop/src-tauri

The Rust side of the desktop app: the Tauri project, its config, its capabilities, its icons and its code.

| File | What it is |
|---|---|
| `Cargo.toml` | The crate's name and its dependencies: Tauri 2, the notification, autostart, updater and single-instance plugins, keyring, notify, serde and chrono |
| `Cargo.lock` | The locked versions of every Rust dependency |
| `build.rs` | The build script that hands the config and icons to Tauri |
| `tauri.conf.json` | The app's name, window, the front end folder (`../../ui`), the bundle targets, the CSP and the updater endpoint and key placeholder |
| `capabilities/` | What the window may call (see `capabilities/README.md`) |
| `icons/` | The icons Tauri bundles (see `icons/README.md`) |
| `src/` | The Rust code (see `src/README.md`) |
