// The commands the UI calls through invoke(): the CLI bridge (ghm_api, ghm_run, ghm_cli_info), start at login,
// the update check and install, and the monitor refresh. Each command is a thin wrapper; the work is in cli.rs,
// monitor.rs and the plugins.

use std::path::PathBuf;

use serde::Serialize;
use serde_json::Value;
use tauri::{AppHandle, Manager};
use tauri_plugin_autostart::ManagerExt;
use tauri_plugin_updater::{Update, UpdaterExt};

use crate::cli::{self, GhmPlan, RunResult};
use crate::monitor::{notify, MonitorHandle, MonitorMsg};

/// The folder where the app keeps its settings file. Falls back to a folder under the home folder.
pub fn config_dir_of(app: &AppHandle) -> PathBuf {
    app.path()
        .app_config_dir()
        .unwrap_or_else(|_| cli::home_folder().join(".githubmaster-desktop"))
}

/// The answer of the update check. `available` is false when there is no update or the check could not run.
#[derive(Clone, Debug, Serialize)]
pub struct UpdateStatus {
    pub available: bool,
    pub version: Option<String>,
    pub message: String,
}

/// Runs `ghm api <name> <args>` and returns its JSON to the UI.
#[tauri::command]
pub async fn ghm_api(app: AppHandle, name: String, args: Vec<String>) -> Result<Value, String> {
    let dir = config_dir_of(&app);
    tauri::async_runtime::spawn_blocking(move || cli::call_ghm_api(&dir, &name, &args))
        .await
        .map_err(|e| e.to_string())?
}

/// Runs an action such as `ghm doctor <repo>` and returns its exit code and output.
#[tauri::command]
pub async fn ghm_run(app: AppHandle, args: Vec<String>) -> Result<RunResult, String> {
    let dir = config_dir_of(&app);
    tauri::async_runtime::spawn_blocking(move || cli::run_ghm_action(&dir, &args))
        .await
        .map_err(|e| e.to_string())?
}

/// Says how the CLI is found: the program, its arguments before the GHM ones, and where it came from.
#[tauri::command]
pub async fn ghm_cli_info(app: AppHandle) -> Result<GhmPlan, String> {
    let dir = config_dir_of(&app);
    tauri::async_runtime::spawn_blocking(move || cli::resolve_ghm_plan(&dir))
        .await
        .map_err(|e| e.to_string())?
}

/// Asks the monitor to check every workspace now. The UI calls it after it changes a workspace.
#[tauri::command]
pub fn monitor_refresh(app: AppHandle) {
    if let Some(handle) = app.try_state::<MonitorHandle>() {
        handle.send(MonitorMsg::Refresh);
    }
}

/// Whether the app starts at login.
#[tauri::command]
pub fn autostart_get(app: AppHandle) -> Result<bool, String> {
    app.autolaunch().is_enabled().map_err(|e| e.to_string())
}

/// Turns start at login on or off and returns the new state.
#[tauri::command]
pub fn autostart_set(app: AppHandle, enabled: bool) -> Result<bool, String> {
    let launcher = app.autolaunch();
    let changed = if enabled { launcher.enable() } else { launcher.disable() };
    changed.map_err(|e| e.to_string())?;
    launcher.is_enabled().map_err(|e| e.to_string())
}

/// Looks for a newer signed release. A missing public key or no network is reported as text, never as a crash.
async fn find_update(app: &AppHandle) -> Result<Option<Update>, String> {
    let updater = app.updater().map_err(|e| e.to_string())?;
    updater.check().await.map_err(|e| e.to_string())
}

#[tauri::command]
pub async fn update_check(app: AppHandle) -> Result<UpdateStatus, String> {
    Ok(match find_update(&app).await {
        Ok(Some(update)) => UpdateStatus {
            available: true,
            message: format!("Version {} is available.", update.version),
            version: Some(update.version.clone()),
        },
        Ok(None) => UpdateStatus {
            available: false,
            version: None,
            message: "You have the latest version.".to_string(),
        },
        Err(e) => UpdateStatus {
            available: false,
            version: None,
            message: format!("No update check yet: {e}"),
        },
    })
}

/// Downloads and installs the newest release, then restarts the app.
#[tauri::command]
pub async fn update_install(app: AppHandle) -> Result<String, String> {
    let Some(update) = find_update(&app).await? else {
        return Ok("No update to install.".to_string());
    };
    update
        .download_and_install(|_, _| {}, || {})
        .await
        .map_err(|e| e.to_string())?;
    app.restart()
}

/// At start, looks for an update once and tells the user if one exists. Any failure stays silent.
pub fn quiet_update_probe(app: AppHandle) {
    tauri::async_runtime::spawn(async move {
        if let Ok(Some(update)) = find_update(&app).await {
            notify(
                &app,
                "Update available",
                &format!("GithubMaster {} can be installed from Settings.", update.version),
            );
        }
    });
}
