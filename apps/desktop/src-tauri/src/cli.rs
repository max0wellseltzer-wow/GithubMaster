// The bridge from the desktop app to the Python CLI (ghmGHM.py). It finds the command to start the CLI in the order the
// docs give, runs it, and returns either the JSON of `ghm api <name>` or the text of an action. Every action of the
// desktop app goes through this file, so a change in how the CLI is found happens here only.

use std::path::{Path, PathBuf};
use std::process::{Command, Output};

use serde::Serialize;
use serde_json::Value;

use crate::settings::load_app_settings;

/// How to start the CLI: a program, the arguments that come before the GHM arguments, and where it was found.
#[derive(Clone, Debug, Serialize)]
pub struct GhmPlan {
    pub program: String,
    pub prefix: Vec<String>,
    pub source: String,
}

/// The result of an action: its exit code and everything it printed.
#[derive(Clone, Debug, Serialize)]
pub struct RunResult {
    pub code: i32,
    pub output: String,
}

/// The user's home folder, or the current folder when no home is set.
pub fn home_folder() -> PathBuf {
    std::env::var_os("HOME")
        .or_else(|| std::env::var_os("USERPROFILE"))
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("."))
}

/// Stops Windows from opening a console window for each CLI call.
fn hide_console(cmd: &mut Command) {
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(0x0800_0000); // CREATE_NO_WINDOW
    }
    #[cfg(not(windows))]
    {
        let _ = cmd;
    }
}

/// True when a program with this name sits in one of the PATH folders.
fn program_on_path(name: &str) -> bool {
    let suffixes: &[&str] = if cfg!(windows) { &["", ".exe", ".cmd", ".bat"] } else { &[""] };
    let Some(path_var) = std::env::var_os("PATH") else {
        return false;
    };
    std::env::split_paths(&path_var)
        .any(|dir| suffixes.iter().any(|s| dir.join(format!("{name}{s}")).is_file()))
}

/// True when the Python interpreter starts with these arguments and answers --version. Only the interpreter is
/// asked, never ghmGHM.py, so the CLI's own flags do not matter here.
fn program_answers(program: &str, prefix: &[String]) -> bool {
    let mut cmd = Command::new(program);
    cmd.args(prefix).arg("--version");
    hide_console(&mut cmd);
    matches!(cmd.output(), Ok(out) if out.status.success())
}

/// The Python programs to try, with the arguments that go before the script. Windows has no python3 by default.
fn python_candidates() -> Vec<(&'static str, Vec<String>)> {
    if cfg!(windows) {
        vec![("python", vec![]), ("py", vec!["-3".to_string()])]
    } else {
        vec![("python3", vec![]), ("python", vec![])]
    }
}

/// A plan that runs the script ghmGHM.py with the first Python that answers, or None.
fn plan_from_script(script: &Path, source: &str) -> Option<GhmPlan> {
    if !script.is_file() {
        return None;
    }
    let script_arg = script.display().to_string();
    for (program, lead) in python_candidates() {
        if program_answers(program, &lead) {
            let mut prefix = lead;
            prefix.push(script_arg);
            return Some(GhmPlan {
                program: program.to_string(),
                prefix,
                source: source.to_string(),
            });
        }
    }
    None
}

/// Finds the CLI: the override in Settings, then `ghm` on PATH, then GHM_HOME, then the default install folder.
/// The last two run the script loadout/ghmGHM.py through Python.
pub fn resolve_ghm_plan(config_dir: &Path) -> Result<GhmPlan, String> {
    let settings = load_app_settings(config_dir);
    let mut tried: Vec<String> = Vec::new();

    let custom = settings.ghm_override.trim().to_string();
    if !custom.is_empty() {
        let parts: Vec<String> = custom.split_whitespace().map(String::from).collect();
        let program = parts[0].clone();
        let prefix = parts[1..].to_vec();
        // The override is taken as typed: the program must exist, but its own flags are not probed.
        if Path::new(&program).is_file() || program_on_path(&program) {
            return Ok(GhmPlan {
                program,
                prefix,
                source: "override saved in Settings".to_string(),
            });
        }
        tried.push(format!("override \"{custom}\" (program not found)"));
    }

    if program_on_path("ghm") {
        return Ok(GhmPlan {
            program: "ghm".to_string(),
            prefix: vec![],
            source: "ghm on PATH".to_string(),
        });
    }
    tried.push("ghm on PATH".to_string());

    if let Some(home) = std::env::var_os("GHM_HOME") {
        let script = PathBuf::from(home).join("loadout").join("ghmGHM.py");
        if let Some(plan) = plan_from_script(&script, "GHM_HOME") {
            return Ok(plan);
        }
        tried.push(format!("GHM_HOME script {}", script.display()));
    }

    let script = home_folder()
        .join(".githubmaster")
        .join("home")
        .join("loadout")
        .join("ghmGHM.py");
    if let Some(plan) = plan_from_script(&script, "default install folder") {
        return Ok(plan);
    }
    tried.push(format!("script {}", script.display()));

    Err(format!(
        "The GithubMaster CLI was not found. Tried: {}. Install it, or set its command in Settings.",
        tried.join("; ")
    ))
}

/// Runs the resolved command with these arguments and waits for it.
fn execute(plan: &GhmPlan, args: &[String]) -> Result<Output, String> {
    let mut cmd = Command::new(&plan.program);
    cmd.args(&plan.prefix).args(args);
    hide_console(&mut cmd);
    cmd.output()
        .map_err(|e| format!("Could not start {}: {e}", plan.program))
}

/// Runs `ghm api <name> <args>` and returns its JSON. On an error the CLI prints {"error": "..."} and exits 1.
pub fn call_ghm_api(config_dir: &Path, name: &str, args: &[String]) -> Result<Value, String> {
    let plan = resolve_ghm_plan(config_dir)?;
    let mut full = vec!["api".to_string(), name.to_string()];
    full.extend(args.iter().cloned());
    let out = execute(&plan, &full)?;
    let stdout = String::from_utf8_lossy(&out.stdout).trim().to_string();
    if out.status.success() {
        return serde_json::from_str::<Value>(&stdout)
            .map_err(|e| format!("ghm api {name} did not print JSON: {e}"));
    }
    if let Ok(Value::Object(map)) = serde_json::from_str::<Value>(&stdout) {
        if let Some(Value::String(msg)) = map.get("error") {
            return Err(msg.clone());
        }
    }
    let stderr = String::from_utf8_lossy(&out.stderr).trim().to_string();
    Err(if stderr.is_empty() {
        format!("ghm api {name} failed")
    } else {
        stderr
    })
}

/// Runs an action such as `ghm doctor <repo>` and returns its exit code and its output.
pub fn run_ghm_action(config_dir: &Path, args: &[String]) -> Result<RunResult, String> {
    let plan = resolve_ghm_plan(config_dir)?;
    let out = execute(&plan, args)?;
    let mut text = String::from_utf8_lossy(&out.stdout).to_string();
    let err = String::from_utf8_lossy(&out.stderr);
    if !err.trim().is_empty() {
        text.push_str(&err);
    }
    Ok(RunResult {
        code: out.status.code().unwrap_or(-1),
        output: text,
    })
}
