use std::{
    env,
    fs,
    io::{Read, Write},
    net::TcpStream,
    path::{Path, PathBuf},
    process::{Child, Command, Stdio},
    sync::Mutex,
    thread,
    time::Duration,
};
use tauri::Manager;

const BACKEND_HOST: &str = "127.0.0.1";
const BACKEND_PORT: &str = "8765";
const BACKEND_EXE_NAME: &str = "ai_music_workflow_backend.exe";
const WORKSPACE_POINTER_FILE: &str = ".ai_music_workflow_workspace.json";

struct BackendProcess(Mutex<Option<Child>>);

impl BackendProcess {
    fn stop(&self) {
        if let Ok(mut child) = self.0.lock() {
            if let Some(mut process) = child.take() {
                let _ = process.kill();
                let _ = process.wait();
            }
        }
    }
}

impl Drop for BackendProcess {
    fn drop(&mut self) {
        self.stop();
    }
}

fn main() {
    tauri::Builder::default()
        .manage(BackendProcess(Mutex::new(None)))
        .setup(|app| {
            if backend_ready() {
                return Ok(());
            }
            let resource_dir = app.path().resource_dir().ok();
            if let Some(backend) = locate_backend_exe(resource_dir.as_deref()) {
                let app_data_dir = app.path().app_data_dir().ok();
                let workspace = locate_workspace(&backend, app_data_dir.as_deref());
                let child = Command::new(backend)
                    .args([
                        "--workspace",
                        workspace.to_string_lossy().as_ref(),
                        "serve-app",
                        "--host",
                        BACKEND_HOST,
                        "--port",
                        BACKEND_PORT,
                        "--no-open",
                    ])
                    .current_dir(workspace)
                    .stdin(Stdio::null())
                    .stdout(Stdio::null())
                    .stderr(Stdio::null())
                    .spawn()?;
                *app.state::<BackendProcess>().0.lock().unwrap() = Some(child);
                wait_for_backend();
            }
            Ok(())
        })
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::CloseRequested { .. } = event {
                window.state::<BackendProcess>().stop();
            }
        })
        .run(tauri::generate_context!())
        .expect("failed to run AI Music Workflow desktop shell");
}

fn backend_ready() -> bool {
    let mut stream = match TcpStream::connect(format!("{}:{}", BACKEND_HOST, BACKEND_PORT)) {
        Ok(stream) => stream,
        Err(_) => return false,
    };
    let request = format!(
        "GET /api/health HTTP/1.1\r\nHost: {}:{}\r\nConnection: close\r\n\r\n",
        BACKEND_HOST, BACKEND_PORT
    );
    if stream.write_all(request.as_bytes()).is_err() {
        return false;
    }
    let mut response = String::new();
    if stream.read_to_string(&mut response).is_err() {
        return false;
    }
    (response.starts_with("HTTP/1.1 200") || response.starts_with("HTTP/1.0 200"))
        && response.contains("\"status\":\"ok\"")
        && response.contains("\"api_auth\":\"runtime_token\"")
        && response.contains("\"app\":\"ai_music_workflow_console\"")
}

fn wait_for_backend() {
    for _ in 0..40 {
        if backend_ready() {
            return;
        }
        thread::sleep(Duration::from_millis(250));
    }
}

fn locate_backend_exe(resource_dir: Option<&Path>) -> Option<PathBuf> {
    if let Ok(path) = env::var("AI_MUSIC_WORKFLOW_BACKEND_EXE") {
        let candidate = PathBuf::from(path);
        if candidate.exists() {
            return Some(candidate);
        }
    }

    if let Some(dir) = resource_dir {
        for candidate in backend_resource_candidates(dir) {
            if candidate.exists() {
                return Some(candidate);
            }
        }
    }

    for root in search_roots() {
        for ancestor in root.ancestors() {
            let candidate = ancestor
                .join("reports")
                .join("pyinstaller")
                .join("dist")
                .join("ai_music_workflow_backend")
                .join(BACKEND_EXE_NAME);
            if candidate.exists() {
                return Some(candidate);
            }
        }
    }
    None
}

fn backend_resource_candidates(resource_dir: &Path) -> Vec<PathBuf> {
    vec![
        resource_dir.join("backend").join(BACKEND_EXE_NAME),
        resource_dir
            .join("backend")
            .join("ai_music_workflow_backend")
            .join(BACKEND_EXE_NAME),
    ]
}

fn locate_workspace(backend: &Path, app_data_dir: Option<&Path>) -> PathBuf {
    if let Ok(path) = env::var("AI_MUSIC_WORKFLOW_WORKSPACE") {
        let candidate = PathBuf::from(path);
        if candidate.exists() {
            return candidate;
        }
    }
    if let Some(candidate) = workspace_from_pointer(app_data_dir) {
        return candidate;
    }
    for root in search_roots() {
        for ancestor in root.ancestors() {
            if ancestor.join("ai_music_workflow").exists() && ancestor.join("desktop_app_shell").exists() {
                return ancestor.to_path_buf();
            }
        }
    }
    if let Some(dir) = app_data_dir {
        let _ = std::fs::create_dir_all(dir);
        return dir.to_path_buf();
    }
    backend
        .ancestors()
        .nth(4)
        .map(Path::to_path_buf)
        .unwrap_or_else(|| env::current_dir().unwrap_or_else(|_| PathBuf::from(".")))
}

fn workspace_from_pointer(app_data_dir: Option<&Path>) -> Option<PathBuf> {
    let dir = app_data_dir?;
    let text = fs::read_to_string(dir.join(WORKSPACE_POINTER_FILE)).ok()?;
    let selected_workspace = json_string_field(&text, "selected_workspace")?;
    let candidate = PathBuf::from(selected_workspace);
    if candidate.exists() && candidate.is_dir() {
        Some(candidate)
    } else {
        None
    }
}

fn json_string_field(text: &str, field: &str) -> Option<String> {
    let key = format!("\"{}\"", field);
    let after_key = text.split(&key).nth(1)?;
    let (_, after_colon) = after_key.split_once(':')?;
    let value = after_colon.trim_start();
    if !value.starts_with('"') {
        return None;
    }
    let mut output = String::new();
    let mut escaped = false;
    for ch in value[1..].chars() {
        if escaped {
            match ch {
                '"' => output.push('"'),
                '\\' => output.push('\\'),
                '/' => output.push('/'),
                'n' => output.push('\n'),
                'r' => output.push('\r'),
                't' => output.push('\t'),
                other => output.push(other),
            }
            escaped = false;
            continue;
        }
        if ch == '\\' {
            escaped = true;
            continue;
        }
        if ch == '"' {
            return Some(output);
        }
        output.push(ch);
    }
    None
}

fn search_roots() -> Vec<PathBuf> {
    let mut roots = Vec::new();
    if let Ok(current) = env::current_dir() {
        roots.push(current);
    }
    if let Ok(exe) = env::current_exe() {
        if let Some(parent) = exe.parent() {
            roots.push(parent.to_path_buf());
        }
    }
    roots
}
