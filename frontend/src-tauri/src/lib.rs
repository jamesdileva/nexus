//! Desktop shell for Nexus.
//!
//! Spawns the local FastAPI backend before the webview loads and shuts it
//! down on app exit. On Windows the child is additionally bound to a
//! kill-on-close job object, so a hard-killed or crashed shell still reaps
//! the backend (RunEvent::Exit only fires on orderly exits). The backend
//! command is resolved as follows:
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

#[cfg(windows)]
use std::os::windows::process::CommandExt;

use tauri::Manager;

/// Windows process-creation flag that suppresses the inherited console
/// window: the bundled backend is a console-subsystem PyInstaller exe, so
/// without this flag every launch shows a black terminal beside the app.
#[cfg(windows)]
const CREATE_NO_WINDOW: u32 = 0x0800_0000;

#[cfg(windows)]
mod win_job {
    //! Windows job object wrapper: guarantees the spawned backend is
    //! terminated even when the shell process is hard-killed or crashes,
    //! where `RunEvent::Exit` never fires.

    use std::os::windows::io::AsRawHandle;
    use std::process::Child;

    use windows_sys::Win32::Foundation::CloseHandle;
    #[cfg(test)]
    use windows_sys::Win32::System::JobObjects::QueryInformationJobObject;
    use windows_sys::Win32::System::JobObjects::{
        AssignProcessToJobObject, CreateJobObjectW, SetInformationJobObject,
        JobObjectExtendedLimitInformation, JOBOBJECT_EXTENDED_LIMIT_INFORMATION,
        JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE,
    };

    /// Owns the sole handle to a kill-on-close job object.
    ///
    /// The raw HANDLE is not `Send`, but ownership is unambiguous: exactly
    /// one live handle exists and it is only closed via `Drop`.
    pub struct JobObject(windows_sys::Win32::Foundation::HANDLE);

    // SAFETY: the job HANDLE is owned exclusively by this wrapper and never
    // used from more than one thread at a time (all access is through
    // `Mutex<Option<JobObject>>` or before spawning threads).
    unsafe impl Send for JobObject {}

    impl JobObject {
        /// Creates a job whose members are terminated when the last handle
        /// to it closes (including when this process dies for any reason).
        pub fn new() -> Option<Self> {
            unsafe {
                let handle = CreateJobObjectW(std::ptr::null(), std::ptr::null());
                if handle.is_null() {
                    return None;
                }
                let mut info: JOBOBJECT_EXTENDED_LIMIT_INFORMATION = std::mem::zeroed();
                info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
                let ok = SetInformationJobObject(
                    handle,
                    JobObjectExtendedLimitInformation,
                    &info as *const _ as *const core::ffi::c_void,
                    std::mem::size_of::<JOBOBJECT_EXTENDED_LIMIT_INFORMATION>() as u32,
                );
                if ok == 0 {
                    CloseHandle(handle);
                    return None;
                }
                Some(Self(handle))
            }
        }

        /// Puts `child` under this job's kill-on-close discipline.
        ///
        /// Note: assignment happens right after spawn, so there is a tiny
        /// window in which a fast-exiting child could die outside the job;
        /// harmless here because that means nothing survives anyway.
        pub fn assign(&self, child: &Child) -> bool {
            unsafe { AssignProcessToJobObject(self.0, child.as_raw_handle()) != 0 }
        }

        /// Reads back the configured limit flags (used by tests).
        #[cfg(test)]
        fn limit_flags(&self) -> u32 {
            let mut info: JOBOBJECT_EXTENDED_LIMIT_INFORMATION = unsafe { std::mem::zeroed() };
            let mut returned: u32 = 0;
            let ok = unsafe {
                QueryInformationJobObject(
                    self.0,
                    JobObjectExtendedLimitInformation,
                    &mut info as *mut _ as *mut core::ffi::c_void,
                    std::mem::size_of::<JOBOBJECT_EXTENDED_LIMIT_INFORMATION>() as u32,
                    &mut returned,
                )
            };
            if ok == 0 {
                panic!("QueryInformationJobObject failed");
            }
            info.BasicLimitInformation.LimitFlags
        }
    }

    impl Drop for JobObject {
        fn drop(&mut self) {
            // With JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE, closing the last
            // handle terminates every remaining process in the job.
            unsafe { CloseHandle(self.0) };
        }
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        use std::process::{Command, Stdio};
        use std::time::{Duration, Instant};

        #[test]
        fn job_object_is_created_with_kill_on_close() {
            let job = JobObject::new().expect("CreateJobObjectW should succeed");
            assert_eq!(job.limit_flags(), JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE);
        }

        #[test]
        fn dropping_job_terminates_assigned_process() {
            let job = JobObject::new().expect("CreateJobObjectW should succeed");
            let mut child = Command::new("cmd")
                .args(["/c", "ping", "-n", "30", "127.0.0.1"])
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .spawn()
                .expect("cmd spawn should succeed");
            assert!(job.assign(&child), "AssignProcessToJobObject failed");
            drop(job);
            let started = Instant::now();
            child.wait().expect("child.wait should succeed");
            assert!(
                started.elapsed() < Duration::from_secs(10),
                "child outlived its job close — kill-on-close did not fire"
            );
        }
    }
}

const BACKEND_HOST: &str = "127.0.0.1";
const DEFAULT_BACKEND_PORT: u16 = 8000;
const HEALTH_TIMEOUT_SECS: u64 = 20;
const POLL_INTERVAL_MS: u64 = 250;

/// Owns the spawned backend process so it can be killed on app exit, plus
/// (on Windows) a kill-on-close job object that reaps the backend even when
/// the shell itself is hard-killed or crashes and `RunEvent::Exit` never fires.
struct BackendHandle {
    child: Mutex<Option<Child>>,
    #[cfg(windows)]
    _job: Mutex<Option<win_job::JobObject>>,
}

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

/// Process-creation flags applied when spawning the sidecar on Windows.
/// Exposed as a function so the unit test can pin the flag without a getter.
#[cfg(windows)]
fn sidecar_creation_flags() -> u32 {
    CREATE_NO_WINDOW
}

/// Configures the backend `Command` (silent IO, optional cwd, and on Windows
/// no console window for the console-subsystem sidecar).
fn build_backend_command(exe: &str, args: &[String], cwd: Option<PathBuf>) -> Command {
    let mut cmd = Command::new(exe);
    cmd.args(args)
        .stdout(Stdio::null())
        .stderr(Stdio::null());
    if let Some(dir) = cwd {
        cmd.current_dir(dir);
    }
    #[cfg(windows)]
    cmd.creation_flags(sidecar_creation_flags());
    cmd
}

/// Spawns the backend if a command can be resolved; never blocks the UI thread.
fn spawn_backend() -> Option<BackendHandle> {
    let (exe, args, cwd) = resolve_backend_command()?;
    let mut cmd = build_backend_command(&exe, &args, cwd);

    match cmd.spawn() {
        Ok(child) => {
            let port = env_nonempty("NEXUS_BACKEND_PORT")
                .and_then(|raw| raw.parse::<u16>().ok())
                .unwrap_or(DEFAULT_BACKEND_PORT);
            let pid = child.id();

            #[cfg(windows)]
            let job = {
                let job = win_job::JobObject::new();
                if let Some(j) = job.as_ref() {
                    if !j.assign(&child) {
                        eprintln!("nexus backend (pid {pid}) could not join kill-on-close job");
                    }
                } else {
                    eprintln!("nexus backend (pid {pid}) runs without a kill-on-close job");
                }
                job
            };

            thread::spawn(move || {
                let deadline = Instant::now() + Duration::from_secs(HEALTH_TIMEOUT_SECS);
                if wait_for_port(port, deadline) {
                    eprintln!("nexus backend ready (pid {pid}, port {port})");
                } else {
                    eprintln!("nexus backend (pid {pid}) unreachable on port {port}");
                }
            });
            Some(BackendHandle {
                child: Mutex::new(Some(child)),
                #[cfg(windows)]
                _job: Mutex::new(job),
            })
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
        if let Ok(mut guard) = state.child.lock() {
            if let Some(mut child) = guard.take() {
                let _ = child.kill();
                let _ = child.wait();
            }
        }
        #[cfg(windows)]
        {
            // Dropping the last job handle terminates any surviving member
            // processes — belt-and-braces behind the explicit kill above.
            if let Ok(mut job) = state._job.lock() {
                *job = None;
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

    #[cfg(windows)]
    #[test]
    fn backend_command_hides_console_window() {
        assert_eq!(
            sidecar_creation_flags() & CREATE_NO_WINDOW,
            CREATE_NO_WINDOW,
            "sidecar must spawn with CREATE_NO_WINDOW"
        );
    }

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
