# AI Music Workflow Desktop Shell

This folder is the first Tauri shell scaffold for the local AI Music Workflow console.

## Goal

The desktop shell should only provide the native window and app lifecycle. The existing Python workflow remains the source of truth:

- Python backend: `python -m ai_music_workflow serve-app`
- Local URL: `http://127.0.0.1:8765`
- UI source: FastAPI local console
- Secrets: local encrypted credential files only

## Current v1 Scope

- Keep the web console as-is.
- Open the local console in a native Tauri window.
- Do not package `projects/`, `producer_style_library/`, `backups/`, Chrome profiles, logs, or local credentials.
- Do not write API Key, App Secret, resource ID, or Endpoint ID into this folder.

## Development Flow

Before running Tauri on Windows, install:

- Rust/Cargo through rustup.
- Microsoft Visual Studio Build Tools with the Visual C++ workload. Tauri/Rust on Windows needs `link.exe` and `cl.exe`.

Check readiness from the project root:

```powershell
python -m ai_music_workflow tauri-sidecar-check
```

1. Start the Python console:

   ```powershell
   python -m ai_music_workflow serve-app --no-open
   ```

2. In this folder, install Tauri dependencies when the build machine is ready:

   ```powershell
   npm install
   npm run tauri:dev
   ```

## Next Step

The next implementation step is adding a controlled Python sidecar launcher. That sidecar must start the backend on `127.0.0.1`, pass only a runtime token, and stop the backend process when the App exits.
