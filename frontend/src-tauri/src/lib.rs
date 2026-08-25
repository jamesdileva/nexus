//! Desktop shell for Nexus.
//!
//! Spawns the local FastAPI backend before the webview loads and shuts it
//! down on app exit. The backend command is resolved as follows:
//!
//! 1. `NEXUS_BACKEND_EXE` (+ optional `NEXUS_BACKEND_ARGS`, `NEXUS_BACKEND_CWD`,
//!    `NEXUS_BACKEND_PORT`) — explicit override for development machines.
//! 2. `nexus-backend.exe` placed next to the desktop executable — reserved for
//!    a future fully-bundled backend binary.
//!
//! If neither is available the window still opens; the frontend degrades
//! gracefully while the API is unreachable (local-first, no cloud fallback).

use std::net::TcpStream;
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::thread;
use std::time::{Duration, Instant};

use tauri::Manager;

const BACKEND_HOST: &str = "127.0.0.1";
const DEFAULT_BACKEND_PORT: u16 = 8000;
const HEALTH_TIMEOUT_SECS: u64 = 20;
const POLL_INTERVAL_MS: u64 = 250;

/// Owns the spawned backend process so it can be killed on app exit.
struct BackendHandle(Mutex<Option<Child>>);

/// Splits an argument string on whitespace (no quoting support).
fn split_args(raw: &str) -> Vec<String> {
    raw.split_whitespace().map(str::to_string).collect()
}

/// Reads an env var, treating unset and blank values identically.
fn env_nonempty(key: &str) -> Option<String> {
    std::env::var(key)
        .ok()
        .map(|value| value.trim().to_string())
        .filter(|value| !value.is_empty())
}

/// Resolves the backend command: explicit override first, then bundled sidecar.
fn resolve_backend_command() -> Option<(String, Vec<String>, Option<PathBuf>)> {
    if let Some(exe) = env_nonempty("NEXUS_BACKEND_EXE") {
        let args = env_nonempty("NEXUS_BACKEND_ARGS")
            .map(|raw| split_args(&raw))
            .unwrap_or_default();
        let cwd = env_nonempty("NEXUS_BACKEND_CWD").map(PathBuf::from);
        return Some((exe, args, cwd));
    }

    let exe_dir = std::env::current_exe().ok()?.parent()?.to_path_buf();
    let sidecar = exe_dir.join("nexus-backend.exe");
    sidecar
        .is_file()
        .then(|| (sidecar.to_string_lossy().into_owned(), Vec::new(), None))
}

/// Blocks until the backend port accepts a connection or the deadline passes.
fn wait_for_port(port: u16, deadline: Instant) -> bool {
    while Instant::now() < deadline {
        if TcpStream::connect((BACKEND_HOST, port)).is_ok() {
            return true;
        }
        thread::sleep(Duration::from_millis(POLL_INTERVAL_MS));
    }
    false
}

/// Spawns the backend if a command can be resolved; never blocks the UI thread.
fn spawn_backend() -> Option<BackendHandle> {
    let (exe, args, cwd) = resolve_backend_command()?;
    let mut cmd = Command::new(&exe);
    cmd.args(&args)
        .stdout(Stdio::null())
        .stderr(Stdio::null());
    if let Some(dir) = cwd {
        cmd.current_dir(dir);
    }

    match cmd.spawn() {
        Ok(child) => {
            let port = env_nonempty("NEXUS_BACKEND_PORT")
                .and_then(|raw| raw.parse::<u16>().ok())
                .unwrap_or(DEFAULT_BACKEND_PORT);
            let pid = child.id();
            thread::spawn(move || {
                let deadline = Instant::now() + Duration::from_secs(HEALTH_TIMEOUT_SECS);
                if wait_for_port(port, deadline) {
                    eprintln!("nexus backend ready (pid {pid}, port {port})");
                } else {
                    eprintln!("nexus backend (pid {pid}) unreachable on port {port}");
                }
            });
            Some(BackendHandle(Mutex::new(Some(child))))
        }
        Err(err) => {
            eprintln!("failed to spawn nexus backend '{exe}': {err}");
            None
        }
    }
}

/// Kills the managed backend process, if one was spawned.
fn shutdown_backend(handle: &tauri::AppHandle) {
    if let Some(state) = handle.try_state::<BackendHandle>() {
        if let Ok(mut guard) = state.0.lock() {
            if let Some(mut child) = guard.take() {
                let _ = child.kill();
                let _ = child.wait();
            }
        }
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let app = tauri::Builder::default()
        .setup(|app| {
            if let Some(backend) = spawn_backend() {
                app.manage(backend);
            }
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building tauri application");
    app.run(|handle, event| {
        if let tauri::RunEvent::Exit = event {
            shutdown_backend(handle);
        }
    });
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn split_args_splits_on_whitespace() {
        assert_eq!(
            split_args("-m uvicorn app.main:app --port 8000"),
            vec!["-m", "uvicorn", "app.main:app", "--port", "8000"]
        );
    }

    #[test]
    fn split_args_collapses_repeated_whitespace() {
        assert_eq!(split_args("a   b\tc"), vec!["a", "b", "c"]);
    }

    #[test]
    fn split_args_empty_yields_no_args() {
        assert!(split_args("").is_empty());
        assert!(split_args("   ").is_empty());
    }

    #[test]
    fn env_nonempty_reads_value_and_trims() {
        let key = "NEXUS_TEST_ENV_NONEMPTY";
        std::env::set_var(key, "  value  ");
        assert_eq!(env_nonempty(key).as_deref(), Some("value"));
        std::env::remove_var(key);
        assert_eq!(env_nonempty(key), None);
    }

    #[test]
    fn env_nonempty_treats_blank_as_unset() {
        let key = "NEXUS_TEST_ENV_BLANK";
        std::env::set_var(key, "   ");
        assert_eq!(env_nonempty(key), None);
        std::env::remove_var(key);
    }
}
