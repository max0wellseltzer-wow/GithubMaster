// The background monitor. One thread keeps the tray and the notifications up to date: it checks every workspace on a
// timer, re-checks a workspace when one of its watched files changes, raises a notification when a healthy workspace
// starts to show faults, raises one when a session goes over the token limit, and runs the scheduled doctor and bench.

use std::collections::{HashMap, HashSet};
use std::path::PathBuf;
use std::sync::mpsc::{channel, Receiver, RecvTimeoutError, Sender};
use std::sync::Mutex;
use std::time::{Duration, Instant};

use chrono::{Local, Timelike};
use notify::{RecommendedWatcher, RecursiveMode, Watcher};
use serde::Serialize;
use serde_json::Value;
use tauri::AppHandle;
use tauri_plugin_notification::NotificationExt;

use crate::cli::{call_ghm_api, run_ghm_action};
use crate::settings::{load_app_settings, AppSettings};
use crate::tray::refresh_tray;

/// The files of a workspace whose change means its health may have changed.
const WATCHED_FILES: [&str; 4] = [
    ".claude/settings.json",
    ".claude/settings.local.json",
    "CLAUDE.md",
    "config/stack.txt",
];

/// A file change waits this long, so a save that writes twice is one check.
const SETTLE: Duration = Duration::from_secs(2);

/// Messages the monitor reacts to. They come from the file watcher, the tray, the commands and the settings page.
pub enum MonitorMsg {
    PathsChanged(Vec<PathBuf>),
    RunDoctorAll,
    Refresh,
    SettingsChanged,
}

/// Managed app state: the way to send messages to the monitor thread.
pub struct MonitorHandle {
    pub tx: Mutex<Sender<MonitorMsg>>,
}

impl MonitorHandle {
    pub fn send(&self, msg: MonitorMsg) {
        if let Ok(tx) = self.tx.lock() {
            let _ = tx.send(msg);
        }
    }
}

/// One workspace as the tray and the monitor see it: its verdict and its fault lines.
#[derive(Clone, Debug, Serialize)]
pub struct WorkspaceView {
    pub path: String,
    pub name: String,
    pub alive: bool,
    pub faults: Vec<String>,
    /// Green when the workspace is alive and has no faults.
    pub healthy: bool,
}

impl WorkspaceView {
    /// Reads one item of the `workspaces` list of `ghm api status`.
    pub fn from_json(item: &Value) -> Option<WorkspaceView> {
        let path = item.get("path")?.as_str()?.to_string();
        let name = item
            .get("name")
            .and_then(Value::as_str)
            .map(String::from)
            .unwrap_or_else(|| path.clone());
        let alive = item.get("alive").and_then(Value::as_bool).unwrap_or(false);
        let faults: Vec<String> = item
            .get("faults")
            .and_then(Value::as_array)
            .map(|lines| lines.iter().filter_map(|f| f.as_str().map(String::from)).collect())
            .unwrap_or_default();
        let healthy = alive && faults.is_empty();
        Some(WorkspaceView {
            path,
            name,
            alive,
            faults,
            healthy,
        })
    }

    /// How many faults the tooltip counts for this workspace. A workspace that is not alive with no lines counts as one.
    pub fn fault_count(&self) -> usize {
        if !self.faults.is_empty() {
            self.faults.len()
        } else if !self.alive {
            1
        } else {
            0
        }
    }
}

/// Shows a desktop notification. A failure to show it is logged, never fatal.
pub fn notify(app: &AppHandle, title: &str, body: &str) {
    if let Err(e) = app.notification().builder().title(title).body(body).show() {
        eprintln!("GithubMaster: notification failed: {e}");
    }
}

/// Flattens text onto one line and cuts it to `max` characters.
pub fn clip(text: &str, max: usize) -> String {
    let flat = text.split_whitespace().collect::<Vec<_>>().join(" ");
    if flat.chars().count() > max {
        format!("{}...", flat.chars().take(max).collect::<String>())
    } else {
        flat
    }
}

/// Reads `ghm api status`, or the one workspace `ghm api status <repo>`.
pub fn read_status(config_dir: &std::path::Path, repo: Option<&str>) -> Result<Vec<WorkspaceView>, String> {
    let args: Vec<String> = repo.map(|r| vec![r.to_string()]).unwrap_or_default();
    let value = call_ghm_api(config_dir, "status", &args)?;
    Ok(value
        .get("workspaces")
        .and_then(Value::as_array)
        .map(|items| items.iter().filter_map(WorkspaceView::from_json).collect())
        .unwrap_or_default())
}

/// Reads `ghm api usage <repo>` as (session id, tokens) pairs.
fn session_tokens(config_dir: &std::path::Path, path: &str) -> Result<Vec<(String, u64)>, String> {
    let value = call_ghm_api(config_dir, "usage", &[path.to_string()])?;
    Ok(value
        .get("sessions")
        .and_then(Value::as_array)
        .map(|items| {
            items
                .iter()
                .filter_map(|s| {
                    let id = s.get("session")?.as_str()?.to_string();
                    let tokens = s.get("tokens").and_then(Value::as_f64)? as u64;
                    Some((id, tokens))
                })
                .collect()
        })
        .unwrap_or_default())
}

/// Starts the monitor thread and returns the sender that reaches it.
pub fn start_monitor(app: AppHandle, config_dir: PathBuf) -> Sender<MonitorMsg> {
    let (tx, rx) = channel::<MonitorMsg>();
    let watch_tx = tx.clone();
    let watcher = notify::recommended_watcher(move |res: notify::Result<notify::Event>| {
        if let Ok(event) = res {
            let _ = watch_tx.send(MonitorMsg::PathsChanged(event.paths));
        }
    })
    .ok();
    let mut state = Monitor {
        app,
        config_dir,
        current: Vec::new(),
        healthy_before: HashMap::new(),
        seen_sessions: HashSet::new(),
        file_owner: HashMap::new(),
        watcher,
        watched_dirs: HashSet::new(),
        last_doctor: Instant::now(),
        bench_day: None,
    };
    std::thread::spawn(move || state.run(rx));
    tx
}

struct Monitor {
    app: AppHandle,
    config_dir: PathBuf,
    /// The last known list of workspaces, as the tray shows it.
    current: Vec<WorkspaceView>,
    /// Path -> was healthy at the last check. A healthy-to-fault change is what raises a notification.
    healthy_before: HashMap<String, bool>,
    /// "path|session" keys already notified for the token limit.
    seen_sessions: HashSet<String>,
    /// Watched file -> the workspace it belongs to.
    file_owner: HashMap<PathBuf, String>,
    watcher: Option<RecommendedWatcher>,
    watched_dirs: HashSet<PathBuf>,
    last_doctor: Instant,
    /// The day (YYYY-MM-DD) the nightly bench last started.
    bench_day: Option<String>,
}

impl Monitor {
    fn run(&mut self, rx: Receiver<MonitorMsg>) {
        let mut next_full = Instant::now();
        let mut doctor_asked = false;
        let mut pending: HashSet<String> = HashSet::new();
        let mut pending_since: Option<Instant> = None;
        loop {
            match rx.recv_timeout(Duration::from_secs(1)) {
                Ok(MonitorMsg::PathsChanged(paths)) => {
                    for p in paths {
                        if let Some(ws) = self.file_owner.get(&p) {
                            pending.insert(ws.clone());
                        }
                    }
                    if !pending.is_empty() && pending_since.is_none() {
                        pending_since = Some(Instant::now());
                    }
                }
                Ok(MonitorMsg::RunDoctorAll) => {
                    doctor_asked = true;
                    next_full = Instant::now();
                }
                Ok(MonitorMsg::Refresh) | Ok(MonitorMsg::SettingsChanged) => next_full = Instant::now(),
                Err(RecvTimeoutError::Timeout) => {}
                Err(RecvTimeoutError::Disconnected) => return,
            }

            if Instant::now() >= next_full {
                let settings = load_app_settings(&self.config_dir);
                let due = settings.doctor_every_hours > 0
                    && self.last_doctor.elapsed() >= Duration::from_secs(settings.doctor_every_hours * 3600);
                let doctor_now = doctor_asked || due;
                doctor_asked = false;
                self.full_cycle(&settings, doctor_now);
                pending.clear();
                pending_since = None;
                next_full = Instant::now() + Duration::from_secs(settings.poll_minutes.max(1) * 60);
            } else if let Some(since) = pending_since {
                if since.elapsed() >= SETTLE {
                    let paths: Vec<String> = pending.drain().collect();
                    for path in paths {
                        self.single_refresh(&path);
                    }
                    pending_since = None;
                }
            }
        }
    }

    fn full_cycle(&mut self, settings: &AppSettings, doctor_now: bool) {
        match read_status(&self.config_dir, None) {
            Ok(list) => self.adopt(list, true),
            Err(e) => {
                eprintln!("GithubMaster: status check failed: {e}");
                return;
            }
        }
        self.scan_usage(settings);
        if doctor_now {
            self.run_doctor_all();
            self.last_doctor = Instant::now();
        }
        self.bench_if_due(settings);
    }

    fn single_refresh(&mut self, path: &str) {
        match read_status(&self.config_dir, Some(path)) {
            Ok(list) => self.adopt(list, false),
            Err(e) => eprintln!("GithubMaster: status of {path} failed: {e}"),
        }
    }

    /// Takes new status: notifies on a healthy-to-fault change, updates the tray and the watched files.
    fn adopt(&mut self, updated: Vec<WorkspaceView>, full: bool) {
        for ws in &updated {
            if self.healthy_before.get(&ws.path).copied() == Some(true) && !ws.healthy {
                let first = ws.faults.first().cloned().unwrap_or_else(|| "not alive".to_string());
                notify(
                    &self.app,
                    "Workspace has a fault",
                    &format!("{}: {}", ws.name, clip(&first, 160)),
                );
            }
            self.healthy_before.insert(ws.path.clone(), ws.healthy);
        }
        if full {
            self.healthy_before
                .retain(|p, _| updated.iter().any(|w| &w.path == p));
            self.current = updated;
        } else {
            for ws in updated {
                match self.current.iter_mut().find(|c| c.path == ws.path) {
                    Some(slot) => *slot = ws,
                    None => self.current.push(ws),
                }
            }
        }
        self.sync_watches();
        refresh_tray(&self.app, &self.current);
    }

    /// Points the file watcher at the watched files of every current workspace.
    fn sync_watches(&mut self) {
        let mut wanted_dirs: HashSet<PathBuf> = HashSet::new();
        let mut owners: HashMap<PathBuf, String> = HashMap::new();
        for ws in &self.current {
            let root = PathBuf::from(&ws.path);
            for rel in WATCHED_FILES {
                let file = root.join(rel);
                if let Some(dir) = file.parent() {
                    wanted_dirs.insert(dir.to_path_buf());
                }
                owners.insert(file, ws.path.clone());
            }
        }
        self.file_owner = owners;
        let Some(watcher) = self.watcher.as_mut() else {
            return;
        };
        let stale: Vec<PathBuf> = self
            .watched_dirs
            .iter()
            .filter(|d| !wanted_dirs.contains(*d))
            .cloned()
            .collect();
        for dir in stale {
            let _ = watcher.unwatch(&dir);
            self.watched_dirs.remove(&dir);
        }
        let fresh: Vec<PathBuf> = wanted_dirs
            .iter()
            .filter(|d| !self.watched_dirs.contains(*d) && d.is_dir())
            .cloned()
            .collect();
        for dir in fresh {
            if watcher.watch(&dir, RecursiveMode::NonRecursive).is_ok() {
                self.watched_dirs.insert(dir);
            }
        }
    }

    /// Notifies once per session that is over the token limit in the settings.
    fn scan_usage(&mut self, settings: &AppSettings) {
        for ws in self.current.clone() {
            let sessions = match session_tokens(&self.config_dir, &ws.path) {
                Ok(s) => s,
                Err(e) => {
                    eprintln!("GithubMaster: usage of {} failed: {e}", ws.path);
                    continue;
                }
            };
            for (id, tokens) in sessions {
                if tokens <= settings.token_alert {
                    continue;
                }
                if self.seen_sessions.insert(format!("{}|{}", ws.path, id)) {
                    notify(
                        &self.app,
                        "Session over the token limit",
                        &format!(
                            "{}, session {}: {} tokens (limit {}).",
                            ws.name, id, tokens, settings.token_alert
                        ),
                    );
                }
            }
        }
    }

    /// Runs `ghm doctor` on every current workspace and says how many failed.
    fn run_doctor_all(&mut self) {
        let total = self.current.len();
        let mut failing: Vec<String> = Vec::new();
        for ws in &self.current {
            let args = vec!["doctor".to_string(), ws.path.clone()];
            match run_ghm_action(&self.config_dir, &args) {
                Ok(r) if r.code == 0 => {}
                Ok(r) => failing.push(format!("{}: {}", ws.name, clip(&r.output, 160))),
                Err(e) => failing.push(format!("{}: {}", ws.name, clip(&e, 160))),
            }
        }
        let body = if failing.is_empty() {
            format!("All {total} workspace(s) passed the doctor.")
        } else {
            format!("{} of {total} failing. {}", failing.len(), clip(&failing.join("; "), 300))
        };
        notify(&self.app, "Doctor run", &body);
    }

    /// Starts `ghm run bench` once a day, at 02:00 local time, when the setting is on. It runs on its own thread.
    fn bench_if_due(&mut self, settings: &AppSettings) {
        if !settings.bench_nightly {
            return;
        }
        let now = Local::now();
        if now.hour() != 2 {
            return;
        }
        let day = now.format("%Y-%m-%d").to_string();
        if self.bench_day.as_deref() == Some(day.as_str()) {
            return;
        }
        self.bench_day = Some(day);
        let app = self.app.clone();
        let dir = self.config_dir.clone();
        std::thread::spawn(move || {
            let args = vec!["run".to_string(), "bench".to_string()];
            let body = match run_ghm_action(&dir, &args) {
                Ok(r) if r.code == 0 => "Nightly bench finished.".to_string(),
                Ok(r) => format!("Nightly bench failed (exit {}): {}", r.code, clip(&r.output, 300)),
                Err(e) => format!("Nightly bench could not run: {}", clip(&e, 300)),
            };
            notify(&app, "Nightly bench", &body);
        });
    }
}
