// The desktop app's own settings, kept as a JSON file in the app's config folder: the CLI override, how often to poll
// and run the doctor, the nightly bench switch and the token alert limit. Secrets are never kept here; they go to the keychain.

use std::fs;
use std::path::Path;

use serde::{Deserialize, Serialize};
use tauri::{AppHandle, Manager};

use crate::commands::config_dir_of;
use crate::monitor::{MonitorHandle, MonitorMsg};

const FILE_NAME: &str = "settings.json";

/// The settings the Settings page edits. Missing keys take the defaults, so an old file still loads.
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(default)]
pub struct AppSettings {
    /// Command that starts the CLI, for example "python3 /home/me/GithubMaster/loadout/ghmGHM.py". Empty means find it.
    pub ghm_override: String,
    /// Minutes between background status checks.
    pub poll_minutes: u64,
    /// Hours between doctor runs on every workspace. 0 turns the scheduled doctor off.
    pub doctor_every_hours: u64,
    /// Run `ghm run bench` at 02:00 local time each night.
    pub bench_nightly: bool,
    /// A session whose token count goes over this number raises a notification.
    pub token_alert: u64,
}

impl Default for AppSettings {
    fn default() -> Self {
        AppSettings {
            ghm_override: String::new(),
            poll_minutes: 10,
            doctor_every_hours: 0,
            bench_nightly: false,
            token_alert: 2_000_000,
        }
    }
}

/// Reads the settings file. A missing or broken file gives the defaults, never an error.
pub fn load_app_settings(dir: &Path) -> AppSettings {
    fs::read_to_string(dir.join(FILE_NAME))
        .ok()
        .and_then(|text| serde_json::from_str(&text).ok())
        .unwrap_or_default()
}

/// Writes the settings file through a temporary file, so a crash never leaves half a file.
pub fn save_app_settings(dir: &Path, settings: &AppSettings) -> Result<(), String> {
    fs::create_dir_all(dir).map_err(|e| e.to_string())?;
    let text = serde_json::to_string_pretty(settings).map_err(|e| e.to_string())?;
    let tmp = dir.join(format!("{FILE_NAME}.tmp"));
    fs::write(&tmp, text).map_err(|e| e.to_string())?;
    fs::rename(&tmp, dir.join(FILE_NAME)).map_err(|e| e.to_string())
}

/// Keeps every value inside a range the monitor can use.
fn tidy(mut s: AppSettings) -> AppSettings {
    s.poll_minutes = s.poll_minutes.clamp(1, 1440);
    s.doctor_every_hours = s.doctor_every_hours.min(720);
    s.token_alert = s.token_alert.max(1);
    s.ghm_override = s.ghm_override.trim().to_string();
    s
}

#[tauri::command]
pub fn settings_get(app: AppHandle) -> AppSettings {
    load_app_settings(&config_dir_of(&app))
}

#[tauri::command]
pub fn settings_save(app: AppHandle, settings: AppSettings) -> Result<AppSettings, String> {
    let clean = tidy(settings);
    save_app_settings(&config_dir_of(&app), &clean)?;
    if let Some(handle) = app.try_state::<MonitorHandle>() {
        handle.send(MonitorMsg::SettingsChanged);
    }
    Ok(clean)
}
