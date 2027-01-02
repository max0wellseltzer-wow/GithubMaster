// The bridge from the desktop app to the Python CLI (ghmGHM.py). It finds the command to start the CLI in the order the
// docs give, runs it, and returns either the JSON of `ghm api <name>` or the text of an action. Every action of the
// desktop app goes through this file, so a change in how the CLI is found happens here only.

use std::io::Read;
use std::path::{Path, PathBuf};
use std::process::{Command, Output, Stdio};
use std::sync::mpsc::{channel, Receiver};
use std::time::{Duration, Instant};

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
/// The Settings override as program and arguments. A part in "double" or 'single' quotes keeps its spaces; an
/// unquoted program path with spaces (C:\Program Files\...\python.exe) is found as the shortest run of words
/// that names a file.
fn split_override(custom: &str) -> (String, Vec<String>) {
    let mut parts: Vec<String> = Vec::new();
    let (mut cur, mut quote, mut open) = (String::new(), None::<char>, false);
    for c in custom.chars() {
        match quote {
            Some(q) if c == q => quote = None,
            Some(_) => cur.push(c),
            None if c == '"' || c == '\'' => { quote = Some(c); open = true; }
            None if c.is_whitespace() => {
                if open || !cur.is_empty() { parts.push(std::mem::take(&mut cur)); }
                open = false;
            }
            None => { cur.push(c); open = true; }
        }
    }
    if open || !cur.is_empty() { parts.push(cur); }
    if parts.is_empty() { return (String::new(), vec![]); }
    if !custom.trim_start().starts_with(['"', '\'']) && !Path::new(&parts[0]).is_file() {
        for n in 2..=parts.len() {
            let joined = parts[..n].join(" ");
            if Path::new(&joined).is_file() { return (joined, parts[n..].to_vec()); }
        }
    }
    (parts[0].clone(), parts[1..].to_vec())
}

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
        let (program, prefix) = split_override(&custom);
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

/// How long a call may take before it is stopped: without a limit one hung `ghm` froze the tray and the alerts.
pub const API_LIMIT: Duration = Duration::from_secs(120);
pub const ACTION_LIMIT: Duration = Duration::from_secs(15 * 60); // as the VS Code extension's
pub const LONG_LIMIT: Duration = Duration::from_secs(6 * 3600); // the nightly bench

/// Reads a pipe on its own thread: a program that fills a pipe nobody reads never ends.
fn drain(pipe: Option<impl Read + Send + 'static>) -> Receiver<Vec<u8>> {
    let (tx, rx) = channel();
    std::thread::spawn(move || {
        let mut bytes = Vec::new();
        if let Some(mut pipe) = pipe {
            let _ = pipe.read_to_end(&mut bytes);
        }
        let _ = tx.send(bytes);
    });
    rx
}

/// Runs the resolved command with these arguments and waits for it, no longer than `limit`.
fn execute(plan: &GhmPlan, args: &[String], limit: Duration) -> Result<Output, String> {
    let mut cmd = Command::new(&plan.program);
    cmd.args(&plan.prefix).args(args);
    cmd.stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::piped());
    hide_console(&mut cmd);
    let mut child = cmd
        .spawn()
        .map_err(|e| format!("Could not start {}: {e}", plan.program))?;
    let out = drain(child.stdout.take());
    let err = drain(child.stderr.take());
    let end = Instant::now() + limit;
    let late = || format!("{} did not finish in {} s and was stopped", plan.program, limit.as_secs());
    let status = loop {
        match child.try_wait() {
            Ok(Some(status)) => break status,
            Ok(None) if Instant::now() < end => std::thread::sleep(Duration::from_millis(50)),
            Ok(None) => {
                let _ = child.kill();
                let _ = child.wait();
                return Err(late());
            }
            Err(e) => return Err(format!("Could not wait for {}: {e}", plan.program)),
        }
    };
    // A program it started may still hold the pipe open: the limit covers that too.
    let left = |rx: Receiver<Vec<u8>>| rx.recv_timeout(end.saturating_duration_since(Instant::now())).map_err(|_| late());
    Ok(Output { status, stdout: left(out)?, stderr: left(err)? })
}

/// Runs `ghm api <name> <args>` and returns its JSON. On an error the CLI prints {"error": "..."} and exits 1.
pub fn call_ghm_api(config_dir: &Path, name: &str, args: &[String]) -> Result<Value, String> {
    let plan = resolve_ghm_plan(config_dir)?;
    let mut full = vec!["api".to_string(), name.to_string()];
    full.extend(args.iter().cloned());
    let out = execute(&plan, &full, API_LIMIT)?;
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
    run_ghm_within(config_dir, args, ACTION_LIMIT)
}

/// `run_ghm_action` with its own time limit, for the jobs known to be long.
pub fn run_ghm_within(config_dir: &Path, args: &[String], limit: Duration) -> Result<RunResult, String> {
    let plan = resolve_ghm_plan(config_dir)?;
    let out = execute(&plan, args, limit)?;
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

#[cfg(test)]
mod tests {
    #[test]
    fn override_keeps_spaces_in_paths() {
        assert_eq!(super::split_override(r#""C:\Program Files\py.exe" -B "a b.py""#),
                   ("C:\\Program Files\\py.exe".to_string(), vec!["-B".to_string(), "a b.py".to_string()]));
        assert_eq!(super::split_override("ghm  x"), ("ghm".to_string(), vec!["x".to_string()]));
        let dir = std::env::temp_dir().join("ghm split test");
        std::fs::create_dir_all(&dir).unwrap();
        let prog = dir.join("run me");
        std::fs::write(&prog, "x").unwrap();
        let typed = format!("{} --flag", prog.display());
        assert_eq!(super::split_override(&typed), (prog.display().to_string(), vec!["--flag".to_string()]));
        assert_eq!(super::split_override("  "), (String::new(), vec![]));
    }

    use super::*;
    use crate::settings::tests::scratch;
    use crate::settings::{save_app_settings, AppSettings};

    #[test]
    fn python_is_tried_in_the_documented_order() {
        let names: Vec<&str> = python_candidates().iter().map(|(p, _)| *p).collect();
        if cfg!(windows) {
            assert_eq!(names, ["python", "py"]);
            assert_eq!(python_candidates()[1].1, ["-3"]);
        } else {
            assert_eq!(names, ["python3", "python"]);
        }
    }

    #[cfg(unix)]
    #[test]
    fn a_hung_program_is_stopped_at_the_limit_and_a_loud_one_is_read_whole() {
        let sh = GhmPlan { program: "sh".into(), prefix: vec!["-c".into()], source: "test".into() };
        let begun = Instant::now();
        let err = execute(&sh, &["sleep 20".to_string()], Duration::from_millis(300)).unwrap_err();
        assert!(err.contains("was stopped"), "{err}");
        // the shell ends at once; what it left running still holds the pipe
        let err = execute(&sh, &["sleep 20 & echo hi".to_string()], Duration::from_millis(300)).unwrap_err();
        assert!(err.contains("was stopped"), "{err}");
        assert!(begun.elapsed() < Duration::from_secs(10));
        let out = execute(&sh, &["head -c 300000 /dev/zero; exit 3".to_string()], Duration::from_secs(20)).unwrap();
        assert_eq!((out.stdout.len(), out.status.code()), (300000, Some(3)));
    }

    #[test]
    fn a_missing_script_gives_no_plan() {
        let dir = scratch("cli-noscript");
        assert!(plan_from_script(&dir.join("ghmGHM.py"), "test").is_none());
    }

    #[test]
    fn a_missing_override_is_named_in_the_error_and_not_used() {
        let dir = scratch("cli-badoverride");
        let settings = AppSettings {
            ghm_override: "/no/such/ghm-program --flag".to_string(),
            ..AppSettings::default()
        };
        save_app_settings(&dir, &settings).unwrap();
        match resolve_ghm_plan(&dir) {
            Ok(plan) => assert_ne!(plan.source, "override saved in Settings"),
            Err(e) => assert!(e.contains("override \"/no/such/ghm-program --flag\" (program not found)"), "{e}"),
        }
    }

    /// A stand-in `ghm` saved as the Settings override. It answers like the CLI: `api ok` echoes its arguments as
    /// JSON, `api err` prints the CLI's error JSON, `api junk` prints text, `api crash` writes to stderr, and
    /// `doctor` prints its repo argument and a warning and exits 3.
    #[cfg(unix)]
    fn stub_config(name: &str) -> (std::path::PathBuf, std::path::PathBuf) {
        use std::os::unix::fs::PermissionsExt;
        let dir = scratch(name);
        let stub = dir.join("fake-ghm");
        std::fs::write(
            &stub,
            r#"#!/bin/sh
if [ "$1" = "--pre" ]; then shift; fi
case "$1:$2" in
  api:ok) printf '{"args":['; sep=''; for a in "$@"; do printf '%s"%s"' "$sep" "$a"; sep=','; done; printf ']}\n' ;;
  api:err) echo '{"error":"workspace not found"}'; exit 1 ;;
  api:junk) echo 'not json' ;;
  api:crash) echo 'Traceback: boom' >&2; exit 2 ;;
  doctor:*) echo "repo=[$2]"; echo 'warn: one fault' >&2; exit 3 ;;
esac
"#,
        )
        .unwrap();
        std::fs::set_permissions(&stub, std::fs::Permissions::from_mode(0o755)).unwrap();
        let settings = AppSettings {
            // Run through /bin/sh, never exec'd itself: a test thread that forks while another still holds its
            // freshly written stub open makes exec fail with ETXTBSY ("Text file busy", seen on CI 2026-12-13).
            ghm_override: format!("  /bin/sh {} --pre  ", stub.display()),
            ..AppSettings::default()
        };
        save_app_settings(&dir, &settings).unwrap();
        (dir, stub)
    }

    #[cfg(unix)]
    #[test]
    fn the_override_is_split_into_program_and_prefix() {
        let (dir, stub) = stub_config("cli-plan");
        let plan = resolve_ghm_plan(&dir).unwrap();
        assert_eq!(plan.program, "/bin/sh");
        assert_eq!(plan.prefix, [stub.display().to_string(), "--pre".to_string()]);
        assert_eq!(plan.source, "override saved in Settings");
    }

    #[cfg(unix)]
    #[test]
    fn api_calls_pass_api_name_and_args_and_return_json() {
        let (dir, _) = stub_config("cli-api-ok");
        let args = vec!["/repo with space".to_string(), "--json".to_string()];
        let value = call_ghm_api(&dir, "ok", &args).unwrap();
        assert_eq!(value["args"], serde_json::json!(["api", "ok", "/repo with space", "--json"]));
    }

    #[cfg(unix)]
    #[test]
    fn api_errors_come_back_as_the_cli_message() {
        let (dir, _) = stub_config("cli-api-err");
        assert_eq!(call_ghm_api(&dir, "err", &[]).unwrap_err(), "workspace not found");
        let junk = call_ghm_api(&dir, "junk", &[]).unwrap_err();
        assert!(junk.starts_with("ghm api junk did not print JSON"), "{junk}");
        assert_eq!(call_ghm_api(&dir, "crash", &[]).unwrap_err(), "Traceback: boom");
    }

    #[cfg(unix)]
    #[test]
    fn actions_keep_args_whole_and_return_code_and_both_streams() {
        let (dir, _) = stub_config("cli-action");
        let args = vec!["doctor".to_string(), "/a path/with spaces; echo injected".to_string()];
        let r = run_ghm_action(&dir, &args).unwrap();
        assert_eq!(r.code, 3);
        assert!(r.output.contains("repo=[/a path/with spaces; echo injected]"), "{}", r.output);
        assert!(!r.output.contains("\ninjected"));
        assert!(r.output.contains("warn: one fault"));
    }
}
