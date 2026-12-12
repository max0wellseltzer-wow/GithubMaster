// The GithubMaster desktop app. It wraps apps/ui in a Tauri window and adds what a web page cannot do on its own: a tray
// icon, background checks of the workspaces, notifications, the OS keychain for keys, start at login and updates.
// Modules: cli (the bridge to ghmGHM.py), commands (what the UI calls), monitor (background checks), settings, secrets, tray.

mod cli;
mod commands;
mod monitor;
mod secrets;
mod settings;
mod tray;

use tauri::{Manager, WindowEvent};
use tauri_plugin_autostart::MacosLauncher;

use crate::monitor::MonitorHandle;

/// Starts the app. Called from main.rs.
pub fn run() {
    tauri::Builder::default()
        // The single-instance plugin must be the first plugin: a second launch shows the first window and exits.
        .plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
            tray::show_dashboard(app);
        }))
        .plugin(tauri_plugin_notification::init())
        .plugin(tauri_plugin_autostart::init(
            MacosLauncher::LaunchAgent,
            Some(vec!["--background"]),
        ))
        .plugin(tauri_plugin_updater::Builder::new().build())
        .invoke_handler(tauri::generate_handler![
            commands::ghm_api,
            commands::ghm_run,
            commands::ghm_cli_info,
            commands::monitor_refresh,
            commands::autostart_get,
            commands::autostart_set,
            commands::update_check,
            commands::update_install,
            settings::settings_get,
            settings::settings_save,
            secrets::secret_set,
            secrets::secret_get,
            secrets::secret_delete,
        ])
        // Closing the window hides it: the tray keeps the app and its checks running. Quit is in the tray menu.
        .on_window_event(|window, event| {
            if let WindowEvent::CloseRequested { api, .. } = event {
                api.prevent_close();
                let _ = window.hide();
            }
        })
        .setup(|app| {
            let handle = app.handle().clone();
            let config_dir = commands::config_dir_of(&handle);
            let tx = monitor::start_monitor(handle.clone(), config_dir);
            app.manage(MonitorHandle {
                tx: std::sync::Mutex::new(tx),
            });
            tray::build_tray(app)?;
            // Start at login passes --background: the window stays hidden and only the tray shows.
            if std::env::args().any(|a| a == "--background") {
                if let Some(win) = app.get_webview_window("main") {
                    let _ = win.hide();
                }
            }
            commands::quiet_update_probe(handle);
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("GithubMaster could not start");
}
