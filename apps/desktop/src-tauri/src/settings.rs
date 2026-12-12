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

#[cfg(test)]
pub(crate) mod tests {
    use super::*;
    use std::path::PathBuf;

    /// A fresh, empty folder under the system temp folder for one test (no tempfile crate here).
    pub(crate) fn scratch(name: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("ghm-desktop-test-{}-{name}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        dir
    }

    #[test]
    fn a_missing_file_gives_the_defaults() {
        let dir = scratch("settings-missing");
        let s = load_app_settings(&dir.join("not-there"));
        assert_eq!(s.poll_minutes, 10);
        assert_eq!(s.doctor_every_hours, 0);
        assert!(!s.bench_nightly);
        assert_eq!(s.token_alert, 2_000_000);
        assert!(s.ghm_override.is_empty());
    }

    #[test]
    fn a_broken_file_gives_the_defaults() {
        let dir = scratch("settings-broken");
        fs::write(dir.join(FILE_NAME), "{ not json").unwrap();
        assert_eq!(load_app_settings(&dir).poll_minutes, 10);
    }

    #[test]
    fn an_old_file_keeps_its_values_and_fills_the_rest() {
        let dir = scratch("settings-partial");
        fs::write(dir.join(FILE_NAME), r#"{"poll_minutes": 3, "unknown_key": true}"#).unwrap();
        let s = load_app_settings(&dir);
        assert_eq!(s.poll_minutes, 3);
        assert_eq!(s.token_alert, 2_000_000);
    }

    #[test]
    fn save_then_load_round_trips_and_leaves_no_temp_file() {
        let dir = scratch("settings-roundtrip");
        let nested = dir.join("a").join("b");
        let saved = AppSettings {
            ghm_override: "python3 \"/path with space/ghmGHM.py\"".to_string(),
            poll_minutes: 7,
            doctor_every_hours: 24,
            bench_nightly: true,
            token_alert: 12345,
        };
        save_app_settings(&nested, &saved).unwrap();
        let back = load_app_settings(&nested);
        assert_eq!(back.ghm_override, saved.ghm_override);
        assert_eq!(back.poll_minutes, 7);
        assert_eq!(back.doctor_every_hours, 24);
        assert!(back.bench_nightly);
        assert_eq!(back.token_alert, 12345);
        assert!(!nested.join(format!("{FILE_NAME}.tmp")).exists());
        // A second save replaces the first.
        save_app_settings(&nested, &AppSettings::default()).unwrap();
        assert_eq!(load_app_settings(&nested).poll_minutes, 10);
    }

    #[test]
    fn the_settings_file_has_no_secret_fields() {
        // Keys go to the keychain only: the file's keys are exactly these five.
        let value = serde_json::to_value(AppSettings::default()).unwrap();
        let mut keys: Vec<&String> = value.as_object().unwrap().keys().collect();
        keys.sort();
        assert_eq!(
            keys,
            ["bench_nightly", "doctor_every_hours", "ghm_override", "poll_minutes", "token_alert"]
        );
    }

    #[test]
    fn tidy_keeps_values_in_range() {
        let wild = AppSettings {
            ghm_override: "  ghm --flag \n".to_string(),
            poll_minutes: 0,
            doctor_every_hours: 100_000,
            bench_nightly: false,
            token_alert: 0,
        };
        let t = tidy(wild);
        assert_eq!(t.poll_minutes, 1);
        assert_eq!(t.doctor_every_hours, 720);
        assert_eq!(t.token_alert, 1);
        assert_eq!(t.ghm_override, "ghm --flag");
        assert_eq!(tidy(AppSettings { poll_minutes: 99_999, ..AppSettings::default() }).poll_minutes, 1440);
        // In-range values pass through unchanged.
        let ok = tidy(AppSettings::default());
        assert_eq!((ok.poll_minutes, ok.doctor_every_hours, ok.token_alert), (10, 0, 2_000_000));
    }
}
