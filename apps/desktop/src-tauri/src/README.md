# apps/desktop/src-tauri/src

The Rust code of the desktop app. `main.rs` only starts `lib.rs`; the rest is in `lib.rs`'s modules.

| File | What it is |
|---|---|
| `main.rs` | The entry point: calls `run()` and hides the console window on Windows release builds |
| `lib.rs` | Builds the Tauri app: plugins, the commands it exposes, the window's close-to-tray behaviour, and the start-up |
| `cli.rs` | The bridge to the Python CLI (`ghmGHM.py`): finds the command, runs `ghm api` and actions, and returns JSON or text |
| `commands.rs` | The commands the UI calls: `ghm_api`, `ghm_run`, `ghm_cli_info`, start at login, the update check and install, and the monitor refresh |
| `monitor.rs` | The background thread: polls the workspaces, watches their files, raises notifications, runs the scheduled doctor and bench |
| `tray.rs` | The tray icon, its menu, its tooltip and its green, red or grey state; shows the dashboard window |
| `settings.rs` | The app's settings file and the `settings_get` and `settings_save` commands |
| `secrets.rs` | The `secret_set`, `secret_get` and `secret_delete` commands, which use the operating system keychain |
