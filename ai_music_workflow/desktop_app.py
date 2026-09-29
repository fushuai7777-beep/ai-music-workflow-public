from __future__ import annotations

import json
import re
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
import sys
from typing import Any
from datetime import datetime


MANIFEST_PATH = Path("docs") / "desktop_app_packaging_manifest.json"
LAUNCHER_DIR = Path("desktop_launcher")
LAUNCHER_PATH = LAUNCHER_DIR / "AI Music Workflow Console.cmd"
WORKSPACE_POINTER_FILE = ".ai_music_workflow_workspace.json"
PYINSTALLER_ENTRY = Path("ai_music_workflow") / "pyinstaller_entry.py"
PYINSTALLER_REPORT_DIR = Path("reports") / "pyinstaller"
PYINSTALLER_BUILD_DIR = PYINSTALLER_REPORT_DIR / "build"
PYINSTALLER_DIST_DIR = PYINSTALLER_REPORT_DIR / "dist"
PYINSTALLER_BACKEND_NAME = "ai_music_workflow_backend"
SECRET_PATTERNS = (
    re.compile(r"\bsk-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"\bsk-proj-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"\bxai-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"\bark-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"\bapikey-[A-Za-z0-9_\-]{12,}"),
)
REQUIRED_SOURCE_FILES = (
    "ai_music_workflow/__main__.py",
    "ai_music_workflow/pyinstaller_entry.py",
    "ai_music_workflow/cli.py",
    "ai_music_workflow/app_server.py",
    "ai_music_workflow/workflow.py",
    "config.example.yaml",
    "requirements.txt",
)
TAURI_SHELL_FILES = (
    "desktop_app_shell/package.json",
    "desktop_app_shell/scripts/start-backend-dev.ps1",
    "desktop_app_shell/src-tauri/Cargo.toml",
    "desktop_app_shell/src-tauri/build.rs",
    "desktop_app_shell/src-tauri/src/main.rs",
    "desktop_app_shell/src-tauri/tauri.conf.json",
    "desktop_app_shell/src-tauri/icons/icon.ico",
    "desktop_app_shell/web/index.html",
)
MUST_EXCLUDE = (
    ".ai_music_workflow.secrets.json",
    ".ai_music_workflow.secrets.enc.json",
    WORKSPACE_POINTER_FILE,
    ".ai_music_workflow_model_health.json",
    ".ai_music_workflow_library_paths.json",
    "config.yaml",
    "projects/",
    "producer_style_library/",
    "backups/",
    "chrome_suno_profile/",
    ".chrome-suno-automation-profile/",
    ".app_deps/",
    "desktop_launcher/",
    "reports/pyinstaller/",
    "tools/archive/",
    "docs/INTERNAL_DEVELOPMENT_LOG.md",
    "docs/2026-07-21-github-release-and-demo-video-plan.md",
    ".git",
    ".tmp_*",
)
RECOMMENDED_PACKAGE_FILES = (
    "ai_music_workflow/",
    "desktop_app_shell/",
    "config.example.yaml",
    "README.md",
    "requirements.txt",
    "docs/DEVELOPMENT.md",
)


def desktop_app_readiness(workspace: Path) -> dict[str, Any]:
    workspace = workspace.resolve()
    checks = [
        _check_required_sources(workspace),
        _check_tauri_shell_scaffold(workspace),
        _check_config_template_safe(workspace),
        _check_gitignore_excludes(workspace),
        _check_runtime_data_present_but_excluded(workspace),
        _check_documented_boundary(workspace),
    ]
    ready = all(check["ok"] for check in checks)
    return {
        "status": "ready" if ready else "needs_attention",
        "ready": ready,
        "recommended_shape": "正式路线：Tauri 桌面外壳 + PyInstaller Python 后端 sidecar + 本地 FastAPI 控制台；当前本机启动器仅作为开发和内部测试过渡。",
        "launch_command": "python -m ai_music_workflow serve-app",
        "package_include": list(RECOMMENDED_PACKAGE_FILES),
        "must_exclude": list(MUST_EXCLUDE),
        "runtime_security": {
            "local_api_token": "enabled",
            "local_api_token_policy": "generated_per_server_start_and_required_for_api_routes_except_health",
        },
        "checks": checks,
        "launcher": desktop_launcher_status(workspace),
        "manifest_path": str((workspace / MANIFEST_PATH).resolve()),
        "safe_note": "桌面 App/安装包不得包含 API Key、App Secret、本机凭证、项目私有产物、风格库素材、备份包、Chrome 缓存或运行日志。",
    }


def write_desktop_app_manifest(workspace: Path) -> dict[str, Any]:
    workspace = workspace.resolve()
    status = desktop_app_readiness(workspace)
    manifest = {
        "generated_by": "python -m ai_music_workflow desktop-app-manifest",
        "status": status["status"],
        "recommended_shape": status["recommended_shape"],
        "launch_command": status["launch_command"],
        "package_include": status["package_include"],
        "must_exclude": status["must_exclude"],
        "runtime_security": status["runtime_security"],
        "checks": status["checks"],
        "decision_doc": "docs/DESKTOP_APP_DECISION.md",
        "launcher": {
            "local_dir": "desktop_launcher/",
            "local_only": True,
            "generated_by": "python -m ai_music_workflow desktop-app-launcher",
            "package_policy": "exclude_from_package_and_migration",
        },
        "release_steps": [
            "运行全量测试和 flow-self-check。",
            "运行 `python -m ai_music_workflow build-pyinstaller-backend` 生成 PyInstaller one-folder 后端包。",
            "运行 `python -m ai_music_workflow tauri-sidecar-check` 确认后端包、Node/npm、Rust/Cargo 和 Tauri 外壳文件就绪。",
            "生成迁移备份包，但不要把 backups/ 放入安装包。",
            "确认 config.example.yaml 只含环境变量引用和非敏感默认值。",
            "在目标机器首次启动时引导制作人重新配置模型、飞书和 Suno 凭证。",
            "开发期用本机启动器启动控制台；正式 App 用 Tauri 启动 PyInstaller Python sidecar，并只监听 127.0.0.1。",
        ],
    }
    path = workspace / MANIFEST_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"status": "written", "path": str(path.resolve()), "ready": status["ready"], "checks": status["checks"]}


def build_pyinstaller_backend(workspace: Path, python_exe: str | None = None, run: bool = True, clean: bool = True) -> dict[str, Any]:
    workspace = workspace.resolve()
    python_path = python_exe or sys.executable
    entry = workspace / PYINSTALLER_ENTRY
    assets_dir = workspace / "ai_music_workflow" / "assets"
    dist_dir = workspace / PYINSTALLER_DIST_DIR
    work_dir = workspace / PYINSTALLER_BUILD_DIR
    spec_dir = workspace / PYINSTALLER_REPORT_DIR
    app_deps_dir = workspace / ".app_deps"
    exe_path = dist_dir / PYINSTALLER_BACKEND_NAME / f"{PYINSTALLER_BACKEND_NAME}.exe"

    command = [
        python_path,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--onedir",
        "--name",
        PYINSTALLER_BACKEND_NAME,
        "--paths",
        str(workspace),
        "--paths",
        str(app_deps_dir),
        "--add-data",
        f"{assets_dir};ai_music_workflow\\assets",
        "--workpath",
        str(work_dir),
        "--distpath",
        str(dist_dir),
        "--specpath",
        str(spec_dir),
        str(entry),
    ]
    if clean:
        command.insert(5, "--clean")

    env = os.environ.copy()
    pythonpath_parts = [str(app_deps_dir), str(workspace)]
    if env.get("PYTHONPATH"):
        pythonpath_parts.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(pythonpath_parts)

    result: dict[str, Any] = {
        "status": "planned",
        "name": PYINSTALLER_BACKEND_NAME,
        "entry": str(PYINSTALLER_ENTRY).replace("\\", "/"),
        "command": command,
        "dist_dir": str(PYINSTALLER_DIST_DIR),
        "work_dir": str(PYINSTALLER_BUILD_DIR),
        "spec_path": str(PYINSTALLER_REPORT_DIR / f"{PYINSTALLER_BACKEND_NAME}.spec"),
        "exe_path": str(exe_path),
        "must_exclude": list(MUST_EXCLUDE),
        "safe_note": "PyInstaller 本地构建产物只用于 sidecar 验证；不得包含本机凭证、config.yaml、项目产物、风格库、备份或 Chrome 缓存。",
    }
    if not run:
        return result

    completed = subprocess.run(
        command,
        cwd=str(workspace),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    result.update(
        {
            "status": "built" if completed.returncode == 0 else "failed",
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
            "exe_exists": exe_path.exists(),
            "dist_size_bytes": _directory_size(dist_dir / PYINSTALLER_BACKEND_NAME),
            "file_count": _directory_file_count(dist_dir / PYINSTALLER_BACKEND_NAME),
        }
    )
    if completed.returncode != 0:
        raise RuntimeError(f"PyInstaller 后端打包失败，退出码 {completed.returncode}：{completed.stderr or completed.stdout}")
    return result


def tauri_sidecar_readiness(workspace: Path) -> dict[str, Any]:
    workspace = workspace.resolve()
    backend_dir = workspace / PYINSTALLER_DIST_DIR / PYINSTALLER_BACKEND_NAME
    exe_path = backend_dir / f"{PYINSTALLER_BACKEND_NAME}.exe"
    tauri_conf = workspace / "desktop_app_shell" / "src-tauri" / "tauri.conf.json"
    package_json = workspace / "desktop_app_shell" / "package.json"
    cargo_toml = workspace / "desktop_app_shell" / "src-tauri" / "Cargo.toml"
    toolchain = {
        "node": _tool_status("node"),
        "npm": _tool_status("npm"),
        "cargo": _tool_status("cargo"),
        "msvc_linker": _tool_status("link"),
    }
    missing = []
    if not exe_path.exists():
        missing.append("pyinstaller_backend")
    for key, item in toolchain.items():
        if not item["ok"]:
            missing.append(key)
    if not tauri_conf.exists():
        missing.append("tauri.conf.json")
    if not package_json.exists():
        missing.append("package.json")
    if not cargo_toml.exists():
        missing.append("Cargo.toml")

    if "pyinstaller_backend" in missing:
        next_action = "build_pyinstaller_backend"
    elif "cargo" in missing:
        next_action = "install_rust_cargo"
    elif "msvc_linker" in missing:
        next_action = "install_visual_cpp_build_tools"
    elif "npm" in missing or "node" in missing:
        next_action = "install_node_npm"
    elif any(item in missing for item in ("tauri.conf.json", "package.json", "Cargo.toml")):
        next_action = "repair_tauri_shell"
    else:
        next_action = "run_tauri_dev"

    return {
        "status": "ready" if not missing else "needs_attention",
        "ready": not missing,
        "backend": {
            "exe_path": str(exe_path),
            "exe_exists": exe_path.exists(),
            "folder": str(backend_dir),
            "folder_exists": backend_dir.exists(),
            "file_count": _directory_file_count(backend_dir),
            "dist_size_bytes": _directory_size(backend_dir),
        },
        "toolchain": toolchain,
        "tauri_shell": {
            "package_json": str(package_json),
            "package_json_exists": package_json.exists(),
            "cargo_toml": str(cargo_toml),
            "cargo_toml_exists": cargo_toml.exists(),
            "tauri_conf": str(tauri_conf),
            "tauri_conf_exists": tauri_conf.exists(),
        },
        "missing": missing,
        "next_action": next_action,
        "safe_note": "Tauri sidecar 只应启动 PyInstaller 后端包；真实凭证、项目产物、风格库、备份和 Chrome 缓存继续留在本机工作区外部。",
    }


def desktop_launcher_status(workspace: Path) -> dict[str, Any]:
    workspace = workspace.resolve()
    path = workspace / LAUNCHER_PATH
    return {
        "status": "installed" if path.exists() else "missing",
        "installed": path.exists(),
        "path": str(path),
        "folder": str(path.parent),
        "local_only": True,
        "url": "http://127.0.0.1:8765",
        "summary": "已生成本机启动器，可双击打开控制台。" if path.exists() else "尚未生成本机启动器。",
    }


def desktop_workspace_selection_status(workspace: Path) -> dict[str, Any]:
    workspace = workspace.resolve()
    pointer_path = workspace / WORKSPACE_POINTER_FILE
    selected_workspace = ""
    selected_exists = False
    if pointer_path.exists():
        try:
            data = json.loads(pointer_path.read_text(encoding="utf-8"))
            selected_workspace = str(data.get("selected_workspace") or "")
            selected_exists = bool(selected_workspace and Path(selected_workspace).exists())
        except (OSError, json.JSONDecodeError):
            selected_workspace = ""
            selected_exists = False
    return {
        "status": "configured" if selected_exists else "current_workspace",
        "current_workspace": str(workspace),
        "pointer_path": str(pointer_path),
        "pointer_exists": pointer_path.exists(),
        "selected_workspace": selected_workspace or str(workspace),
        "selected_exists": selected_exists,
        "restart_required": selected_exists and Path(selected_workspace).resolve() != workspace,
        "local_only": True,
        "safe_note": "Workspace selection stores only a local folder path. It does not store API keys, App Secret values, resource IDs, Endpoint IDs, or model credentials.",
    }


def save_desktop_workspace_selection(workspace: Path, selected_workspace: str, create: bool = False) -> dict[str, Any]:
    workspace = workspace.resolve()
    raw_target = str(selected_workspace or "").strip()
    if not raw_target:
        raise ValueError("workspace path is required")
    target = Path(raw_target).expanduser()
    if create:
        target.mkdir(parents=True, exist_ok=True)
        (target / "projects").mkdir(exist_ok=True)
        (target / "producer_style_library").mkdir(exist_ok=True)
        (target / "backups").mkdir(exist_ok=True)
    if not target.exists() or not target.is_dir():
        raise ValueError("workspace path does not exist")
    target = target.resolve()
    pointer_path = workspace / WORKSPACE_POINTER_FILE
    payload = {
        "selected_workspace": str(target),
        "saved_at": datetime.now().isoformat(timespec="seconds"),
        "local_only": True,
        "restart_required": True,
    }
    pointer_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "status": "saved",
        "current_workspace": str(workspace),
        "selected_workspace": str(target),
        "pointer_path": str(pointer_path),
        "restart_required": True,
        "local_only": True,
        "next_action": "restart_desktop_app",
        "safe_note": "Saved only a local workspace path. Credentials and API keys remain in local secret storage and are not copied or packaged.",
    }


def desktop_workspace_smoke_check(
    app_data_dir: Path,
    env_workspace: str | None = None,
    health_url: str | None = None,
    health_timeout_seconds: float = 0,
) -> dict[str, Any]:
    app_data_dir = app_data_dir.resolve()
    scenarios = [
        {
            "key": "default_appdata",
            "label": "Default AppData workspace",
            **_resolve_desktop_workspace(app_data_dir, use_pointer=False),
        },
        {
            "key": "saved_pointer",
            "label": "Saved workspace pointer",
            **_resolve_desktop_workspace(app_data_dir, use_pointer=True),
        },
    ]
    if env_workspace:
        scenarios.append(
            {
                "key": "env_override",
                "label": "Environment workspace override",
                **_resolve_desktop_workspace(app_data_dir, env_workspace=env_workspace, use_pointer=True),
            }
        )
    health = _wait_for_desktop_health(health_url, health_timeout_seconds) if health_url else {"status": "skipped", "ok": True}
    ready = all(item["ok"] for item in scenarios) and bool(health["ok"])
    return {
        "status": "passed" if ready else "needs_attention",
        "ready": ready,
        "app_data_dir": str(app_data_dir),
        "pointer_file": str(app_data_dir / WORKSPACE_POINTER_FILE),
        "health": health,
        "scenarios": scenarios,
        "local_only": True,
        "safe_note": "This smoke check reads only local folder paths. It does not read, print, upload, or package API keys, App Secret values, resource IDs, Endpoint IDs, or model credentials.",
    }


def _wait_for_desktop_health(health_url: str, timeout_seconds: float) -> dict[str, Any]:
    deadline = time.time() + max(0.0, float(timeout_seconds))
    attempts = 0
    last_error = ""
    while True:
        attempts += 1
        try:
            with urllib.request.urlopen(health_url, timeout=1) as response:
                body = response.read().decode("utf-8", errors="replace")
            try:
                payload = json.loads(body)
            except json.JSONDecodeError:
                payload = {}
            ok = payload.get("status") == "ok"
            return {
                "status": "ok" if ok else "unexpected_response",
                "ok": ok,
                "source": health_url,
                "attempts": attempts,
                "details": {"http_status": getattr(response, "status", None), "body_status": payload.get("status", "")},
            }
        except (OSError, urllib.error.URLError) as exc:
            last_error = str(exc)
            if time.time() >= deadline:
                return {
                    "status": "unreachable",
                    "ok": False,
                    "source": health_url,
                    "attempts": attempts,
                    "reason": last_error,
                }
            time.sleep(0.25)


def _resolve_desktop_workspace(
    app_data_dir: Path,
    env_workspace: str | None = None,
    use_pointer: bool = True,
) -> dict[str, Any]:
    app_data_dir = app_data_dir.resolve()
    if env_workspace:
        candidate = Path(env_workspace).expanduser()
        exists = candidate.exists() and candidate.is_dir()
        return {
            "source": "environment_override",
            "resolved_workspace": str(candidate.resolve() if exists else candidate),
            "ok": exists,
            "reason": "" if exists else "environment workspace path does not exist",
        }

    if use_pointer:
        pointer_status = desktop_workspace_selection_status(app_data_dir)
        if pointer_status["pointer_exists"]:
            selected = Path(str(pointer_status["selected_workspace"])).expanduser()
            if pointer_status["selected_exists"]:
                return {
                    "source": "workspace_pointer",
                    "resolved_workspace": str(selected.resolve()),
                    "ok": True,
                    "reason": "",
                }
            return {
                "source": "workspace_pointer",
                "resolved_workspace": str(selected),
                "ok": False,
                "reason": "saved workspace path does not exist",
            }

    app_data_dir.mkdir(parents=True, exist_ok=True)
    return {
        "source": "appdata_fallback",
        "resolved_workspace": str(app_data_dir),
        "ok": True,
        "reason": "",
    }


def _directory_size(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def _directory_file_count(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(1 for item in path.rglob("*") if item.is_file())


def _tool_status(name: str) -> dict[str, Any]:
    path = shutil.which(name)
    if not path:
        path = _known_user_tool_path(name)
    if not path and name in {"link", "cl"}:
        path = _known_visual_studio_tool_path(name)
    return {"ok": bool(path), "path": path or ""}


def _known_user_tool_path(name: str) -> str:
    candidates: list[Path] = []
    home = Path.home()
    candidates.extend(_tool_name_candidates(home / ".cargo" / "bin", name))
    userprofile = os.environ.get("USERPROFILE")
    if userprofile:
        candidates.extend(_tool_name_candidates(Path(userprofile) / ".cargo" / "bin", name))
    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return str(candidate)
    return ""


def _tool_name_candidates(folder: Path, name: str) -> list[Path]:
    names = [name]
    if not Path(name).suffix:
        names.extend([f"{name}.exe", f"{name}.cmd", f"{name}.bat"])
    return [folder / item for item in names]


def _known_visual_studio_tool_path(name: str) -> str:
    executable = name if Path(name).suffix else f"{name}.exe"
    roots = [
        os.environ.get("ProgramFiles"),
        os.environ.get("ProgramFiles(x86)"),
    ]
    for root in roots:
        if not root:
            continue
        root_path = Path(root) / "Microsoft Visual Studio"
        if not root_path.exists():
            continue
        for candidate in root_path.glob(f"*/*/VC/Tools/MSVC/*/bin/Hostx64/x64/{executable}"):
            if candidate.exists() and candidate.is_file():
                return str(candidate)
    return ""


def install_desktop_launcher(workspace: Path, python_exe: str | None = None, host: str = "127.0.0.1", port: int = 8765) -> dict[str, Any]:
    workspace = workspace.resolve()
    python_path = python_exe or sys.executable
    if not python_path:
        raise RuntimeError("找不到可用于启动控制台的 Python 路径")
    launcher_path = workspace / LAUNCHER_PATH
    launcher_path.parent.mkdir(parents=True, exist_ok=True)
    script = _build_windows_launcher_script(workspace, python_path, host, port)
    launcher_path.write_text(script, encoding="utf-8")
    return {
        "status": "installed",
        "path": str(launcher_path),
        "folder": str(launcher_path.parent),
        "python_source": "current_runtime",
        "local_only": True,
        "url": f"http://{host}:{port}",
        "note": "启动器只保存在本机 desktop_launcher/，不会进入安装包或迁移包。",
    }


def _build_windows_launcher_script(workspace: Path, python_path: str, host: str, port: int) -> str:
    url = f"http://{host}:{port}"
    return f"""@echo off
setlocal
chcp 65001 >nul
cd /d "{workspace}"

set "URL={url}"
set "OPEN_URL=%URL%/?v=%RANDOM%%RANDOM%"
set "PYTHON_EXE={python_path}"

powershell -NoProfile -ExecutionPolicy Bypass -Command "try {{ $r = Invoke-RestMethod -Uri '%URL%/api/health' -TimeoutSec 2; if ($r.status -eq 'ok' -and $r.api_auth -eq 'runtime_token' -and $r.app -eq 'ai_music_workflow_console') {{ exit 0 }}; exit 1 }} catch {{ exit 1 }}" >nul 2>nul
if "%ERRORLEVEL%"=="0" (
  start "" "%OPEN_URL%"
  exit /b 0
)

if not exist "%PYTHON_EXE%" (
  echo 找不到 Python 运行环境：
  echo %PYTHON_EXE%
  echo.
  echo 请先安装 Python，或重新运行：
  echo python -m ai_music_workflow desktop-app-launcher
  pause
  exit /b 1
)

echo 正在启动 AI 音乐创作助手本地控制台...
echo %URL%
start "AI Music Workflow Server" "%PYTHON_EXE%" -m ai_music_workflow serve-app --host {host} --port {port} --no-open

for /l %%i in (1,1,20) do (
  powershell -NoProfile -ExecutionPolicy Bypass -Command "try {{ $r = Invoke-RestMethod -Uri '%URL%/api/health' -TimeoutSec 1; if ($r.status -eq 'ok' -and $r.api_auth -eq 'runtime_token' -and $r.app -eq 'ai_music_workflow_console') {{ exit 0 }}; exit 1 }} catch {{ exit 1 }}" >nul 2>nul
  if not errorlevel 1 (
    start "" "%OPEN_URL%"
    exit /b 0
  )
  timeout /t 1 /nobreak >nul
)

start "" "%OPEN_URL%"
exit /b 0
"""


def _check_required_sources(workspace: Path) -> dict[str, Any]:
    missing = [item for item in REQUIRED_SOURCE_FILES if not (workspace / item).exists()]
    return {
        "key": "required_sources",
        "label": "核心源码入口",
        "ok": not missing,
        "summary": "封装入口和运行依赖文件齐全。" if not missing else f"缺少文件：{', '.join(missing)}",
        "details": {"missing": missing, "required": list(REQUIRED_SOURCE_FILES)},
    }


def _check_tauri_shell_scaffold(workspace: Path) -> dict[str, Any]:
    missing = [item for item in TAURI_SHELL_FILES if not (workspace / item).exists()]
    return {
        "key": "tauri_shell_scaffold",
        "label": "Tauri 最小外壳",
        "ok": not missing,
        "summary": "Tauri 最小外壳文件齐全。" if not missing else f"缺少文件：{', '.join(missing)}",
        "details": {"missing": missing, "required": list(TAURI_SHELL_FILES)},
    }


def _check_config_template_safe(workspace: Path) -> dict[str, Any]:
    path = workspace / "config.example.yaml"
    text = path.read_text(encoding="utf-8", errors="ignore") if path.exists() else ""
    hits = [pattern.pattern for pattern in SECRET_PATTERNS if pattern.search(text)]
    return {
        "key": "config_template_safe",
        "label": "配置模板脱敏",
        "ok": bool(text) and not hits,
        "summary": "config.example.yaml 未发现真实 Key 形态。" if text and not hits else "配置模板疑似包含真实 Key，请先清理。",
        "details": {"hits": hits},
    }


def _check_gitignore_excludes(workspace: Path) -> dict[str, Any]:
    path = workspace / ".gitignore"
    text = path.read_text(encoding="utf-8", errors="ignore") if path.exists() else ""
    required = [
        ".ai_music_workflow.secrets.json",
        ".ai_music_workflow.secrets.enc.json",
        "projects/",
        "producer_style_library/",
        "backups/",
        "chrome_suno_profile/",
        ".chrome-suno-automation-profile/",
        "desktop_launcher/",
    ]
    missing = [item for item in required if item not in text]
    return {
        "key": "gitignore_excludes",
        "label": "安装包排除边界",
        "ok": path.exists() and not missing,
        "summary": "本机凭证、项目产物、风格库和缓存已在忽略规则中。" if path.exists() and not missing else f"忽略规则缺少：{', '.join(missing)}",
        "details": {"missing": missing},
    }


def _check_runtime_data_present_but_excluded(workspace: Path) -> dict[str, Any]:
    present = [item for item in MUST_EXCLUDE if "*" not in item and (workspace / item).exists()]
    return {
        "key": "runtime_data_boundary",
        "label": "本机数据边界",
        "ok": True,
        "summary": "检测到的本机数据只能留在工作区，不进入 App/安装包。",
        "details": {"present_local_only": present},
    }


def _check_documented_boundary(workspace: Path) -> dict[str, Any]:
    readme_path = workspace / "README.md"
    development_path = workspace / "docs" / "DEVELOPMENT.md"
    decision_path = workspace / "docs" / "DESKTOP_APP_DECISION.md"
    readme = readme_path.read_text(encoding="utf-8", errors="ignore") if readme_path.exists() else ""
    development = development_path.read_text(encoding="utf-8", errors="ignore") if development_path.exists() else ""
    decision = decision_path.read_text(encoding="utf-8", errors="ignore") if decision_path.exists() else ""
    boundary_text = "\n".join([readme, decision])
    has_secret_boundary = (
        "API Key" in boundary_text
        and "App Secret" in boundary_text
    )
    has_development_boundary = (
        "Public Development Guide" in development
        or "Desktop App Direction" in development
        or "Release Safety" in development
    )
    ok = has_secret_boundary and has_development_boundary
    return {
        "key": "documented_boundary",
        "label": "封装边界文档",
        "ok": ok,
        "summary": "README 和开发文档已说明封装安全边界。" if ok else "缺少桌面 App 封装安全边界说明。",
        "details": {},
    }
