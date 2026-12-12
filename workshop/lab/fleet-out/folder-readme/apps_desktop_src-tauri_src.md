The README at `apps/desktop/src-tauri/src/README.md` exists, and its file table is accurate: I checked every row against the source. Nothing in it is stale. It lacks four things: how to run the code, what depends on it, the exact command names for start at login and updates, and the `--background` flag.

```diff
--- a/apps/desktop/src-tauri/src/README.md
+++ b/apps/desktop/src-tauri/src/README.md
@@ -1,6 +1,8 @@
 # apps/desktop/src-tauri/src
 
-The Rust code of the desktop app. `main.rs` only starts `lib.rs`; the rest is in `lib.rs`'s modules.
+The Rust code of the desktop app (crate `githubmaster-desktop`, library `githubmaster_desktop_lib`). It wraps `apps/ui`
+in a Tauri v2 window and adds a tray, background checks, notifications, the OS keychain, start at login and updates.
+`main.rs` only starts `lib.rs`; the rest is in `lib.rs`'s modules.
 
 | File | What it is |
 |---|---|
 | `main.rs` | The entry point: calls `run()` and hides the console window on Windows release builds |
-| `lib.rs` | Builds the Tauri app: plugins, the commands it exposes, the window's close-to-tray behaviour, and the start-up |
+| `lib.rs` | Builds the Tauri app: plugins (single-instance, notification, autostart, updater), the commands it exposes, the window's close-to-tray behaviour, and the start-up (monitor, tray, `--background`, quiet update probe) |
 | `cli.rs` | The bridge to the Python CLI (`ghmGHM.py`): finds the command, runs `ghm api` and actions, and returns JSON or text |
-| `commands.rs` | The commands the UI calls: `ghm_api`, `ghm_run`, `ghm_cli_info`, start at login, the update check and install, and the monitor refresh |
+| `commands.rs` | The commands the UI calls: `ghm_api`, `ghm_run`, `ghm_cli_info`, `autostart_get`/`autostart_set`, `update_check`/`update_install`, and `monitor_refresh` |
 | `monitor.rs` | The background thread: polls the workspaces, watches their files, raises notifications, runs the scheduled doctor and bench |
-| `tray.rs` | The tray icon, its menu, its tooltip and its green, red or grey state; shows the dashboard window |
+| `tray.rs` | The tray icon, its menu (workspaces, Open dashboard, Run doctor on all, Quit), its tooltip and its green, red or grey state; shows the dashboard window |
 | `settings.rs` | The app's settings file and the `settings_get` and `settings_save` commands |
 | `secrets.rs` | The `secret_set`, `secret_get` and `secret_delete` commands, which use the operating system keychain |
+
+## How to run it
+
+Run these in `apps/desktop`, not in this folder:
+
+- `npm run dev` runs the app while you develop it, and `npm run build` builds the installers (`tauri dev` / `tauri build`).
+- To check only the Rust code, run `cargo check` in `apps/desktop/src-tauri`.
+- The app started with `--background` keeps the window hidden and shows only the tray. Start at login passes this flag.
+
+See `apps/desktop/README.md` for what each platform needs and where the installers go.
+
+## What depends on it
+
+- `apps/ui/js/adapter.js` calls these commands through `window.__TAURI__.core.invoke`: `ghm_api`, `ghm_run`,
+  `monitor_refresh`, and the desktop-only ones through `desktopCall`. Renaming a command in `lib.rs` breaks the UI.
+- `cli.rs` in turn needs the Python CLI: an override in Settings, `ghm` on PATH, `$GHM_HOME/loadout/ghmGHM.py`, or
+  `~/.githubmaster/home/loadout/ghmGHM.py`.
+- `../tauri.conf.json` gives the window label `main`, which `tray.rs` and `lib.rs` look up, and the updater endpoint.
```

## Evidence
- **Crate and library names:** `apps/desktop/src-tauri/Cargo.toml:3,10`, and `main.rs:6` calls `githubmaster_desktop_lib::run()`.
- **Plugins and setup:** `lib.rs:21-29` adds the plugins and `lib.rs:30-44` lists the commands. `lib.rs:46-51` hides the window instead of closing it. `lib.rs:52-66` covers start-up: monitor, tray, `--background` and `quiet_update_probe`.
- **Command names:** the six in `commands.rs` are at lines 33, 42, 51, 60, 68, 74, 88 and 110. The settings and secret commands are at `settings.rs:70,75` and `secrets.rs:22,33,43`.
- **Tray menu:** the items are at `tray.rs:42-53`. The colours are at `tray.rs:15-20`. `show_dashboard` is at `tray.rs:104-110`.
- **Order the CLI is searched in:** `cli.rs:97-149`.
- **Monitor:** the polling, file watching, doctor and bench are in `monitor.rs:194-407`.
- **How to run:** the scripts are at `apps/desktop/package.json:7-9`. Running `cargo check` in `src-tauri` comes from `apps/desktop/README.md:28`.
- **What uses this code:** the UI's calls are at `apps/ui/js/adapter.js:88,109,114,131`. The global Tauri object is turned on at `tauri.conf.json:12`. The window label `main` is set at `tauri.conf.json:15` and looked up at `lib.rs:62` and `tray.rs:105`. The updater endpoint is at `tauri.conf.json:43-45`.

## Not checked
- **Other files in this folder:** I couldn't list it. I only know of the 8 `.rs` files that `lib.rs:5-10` and `main.rs` name, plus the README.
- **Desktop-only calls in the UI:** I didn't read which pages call `desktopCall` with `settings_*`, `secret_*`, `autostart_*`, `update_*` or `ghm_cli_info`. `apps/ui/README.md:25-26` says they do.
- **Any build or run:** I didn't run anything.

The parent `apps/desktop/src-tauri/README.md:10` calls the updater key a "key placeholder". But `tauri.conf.json:42` holds what looks like a real minisign public key. That README is outside this folder, and I didn't confirm the key is real.
