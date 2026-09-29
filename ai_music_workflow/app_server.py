from __future__ import annotations

import json
import base64
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import traceback
import uuid
import webbrowser
from dataclasses import dataclass, field
from datetime import datetime
from html import escape as html_escape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from . import startup, workflow
from .audio import audio_file_diagnostics
from .brief_import import parse_brief_document
from .config import load_config, local_secrets_status, save_local_secrets
from .paths import project_dir, projects_root, slugify_project_name
from .producer_learning import load_learning_memory, learning_memory_path, learning_profile_path
from .producer_library_paths import library_paths_status, save_library_paths_config
from .producer_profile import build_producer_context, ensure_producer_library, library_root
from .state import append_log, load_state, save_state
from .app_pages import _INDEX_HTML, _MODEL_CONFIG_HTML, _SETTINGS_HTML


ActionHandler = Callable[[Path, str, dict[str, Any]], Any]
SUNO_CREATE_URL = "https://suno.com/create"
SUNO_CHROME_DEBUG_PORT = 9222
SUNO_CHROME_PROFILE_DIR = "chrome_suno_profile"

MODEL_BASE_URL_DEFAULTS: dict[str, str] = {
    "gpt": "https://api.openai.com/v1/chat/completions",
    "grok": "https://api.x.ai/v1/chat/completions",
    "deepseek": "https://api.deepseek.com/chat/completions",
    "doubao": "https://ark.cn-beijing.volces.com/api/v3/chat/completions",
    "kimi": "https://api.moonshot.cn/v1/chat/completions",
    "qwen": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
    "gemini": "",
    "claude": "",
}

_FEISHU_POLLERS: dict[str, dict[str, Any]] = {}
_FEISHU_POLLERS_LOCK = threading.Lock()
APP_HEALTH_MARKER = "ai_music_workflow_console"
APP_CONSOLE_VERSION = "local_console_v1"


@dataclass
class Job:
    id: str
    name: str
    status: str = "queued"
    result: Any = None
    error: str = ""
    traceback_text: str = ""


@dataclass
class JobStore:
    jobs: dict[str, Job] = field(default_factory=dict)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def start(self, name: str, func: Callable[[], Any]) -> Job:
        job = Job(id=uuid.uuid4().hex, name=name)
        with self.lock:
            self.jobs[job.id] = job

        def runner() -> None:
            with self.lock:
                job.status = "running"
            try:
                result = func()
            except Exception as exc:
                with self.lock:
                    job.status = "failed"
                    job.error = str(exc)
                    job.traceback_text = traceback.format_exc()
                return
            with self.lock:
                job.status = "completed"
                job.result = _jsonable(result)

        threading.Thread(target=runner, daemon=True).start()
        return job

    def get(self, job_id: str) -> Job | None:
        with self.lock:
            return self.jobs.get(job_id)


def serve_app(workspace: Path, host: str = "127.0.0.1", port: int = 8765, open_browser: bool = True) -> None:
    _add_local_app_deps(workspace)
    try:
        import uvicorn
    except ImportError as exc:
        raise RuntimeError("本地网页控制台需要先安装依赖：python -m pip install -r requirements.txt") from exc

    app = create_app(workspace)
    url = f"http://{host}:{port}"
    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    uvicorn.run(app, host=host, port=port, log_level="info")


def create_app(workspace: Path):
    _add_local_app_deps(workspace)
    try:
        from fastapi import FastAPI, HTTPException
        from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
    except ImportError as exc:
        raise RuntimeError("本地网页控制台需要先安装依赖：python -m pip install -r requirements.txt") from exc

    workspace = workspace.resolve()
    jobs = JobStore()
    api_token = _new_runtime_api_token()
    app = FastAPI(title="AI Music Workflow Console", version="0.1")
    app.state.api_token = api_token

    @app.middleware("http")
    async def no_cache_local_console(request, call_next):
        if _is_legacy_unauthenticated_client_path(request.url.path) and not _has_valid_api_token(request, api_token):
            if request.url.path == "/api/debug/client-log":
                return Response(status_code=204, headers={"Cache-Control": "no-store"})
            return JSONResponse(
                {
                    "status": "stale_client",
                    "detail": "检测到旧版控制台页面正在请求已废弃接口；请刷新或重新打开本地控制台。",
                    "reload_url": "/?v=stale-client-refresh",
                    "app": APP_HEALTH_MARKER,
                },
                status_code=200,
                headers={"Cache-Control": "no-store"},
            )
        if _requires_api_token(request.url.path) and not _has_valid_api_token(request, api_token):
            return JSONResponse(
                {"detail": "本地控制台访问令牌无效或缺失，请从 App 页面重新打开控制台。"},
                status_code=401,
                headers={"Cache-Control": "no-store"},
            )
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

    @app.get("/", response_class=HTMLResponse)
    def index() -> HTMLResponse:
        return HTMLResponse(
            _inject_runtime_api_token(_INDEX_HTML, api_token),
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                "Pragma": "no-cache",
                "Expires": "0",
            },
        )

    @app.get("/models", response_class=HTMLResponse)
    def model_config_center() -> HTMLResponse:
        return HTMLResponse(
            _inject_runtime_api_token(_MODEL_CONFIG_HTML, api_token),
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                "Pragma": "no-cache",
                "Expires": "0",
            },
        )

    @app.get("/settings", response_class=HTMLResponse)
    def settings_center() -> HTMLResponse:
        return HTMLResponse(
            _inject_runtime_api_token(_SETTINGS_HTML, api_token),
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                "Pragma": "no-cache",
                "Expires": "0",
            },
        )

    @app.get("/settings/{section}", response_class=HTMLResponse)
    def settings_section(section: str) -> HTMLResponse:
        allowed = {"appearance", "models", "feishu", "suno", "audio", "library", "backup", "desktop", "maintenance"}
        if section not in allowed:
            raise HTTPException(status_code=404, detail="设置页面不存在")
        return HTMLResponse(
            _inject_runtime_api_token(_SETTINGS_HTML, api_token),
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                "Pragma": "no-cache",
                "Expires": "0",
            },
        )

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> FileResponse:
        return FileResponse(_brand_asset_path("favicon.ico"), media_type="image/x-icon")

    @app.get("/assets/brand/{filename}", include_in_schema=False)
    def brand_asset(filename: str) -> FileResponse:
        try:
            path = _brand_asset_path(filename)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail="品牌资产不存在") from exc
        media_type = {
            ".svg": "image/svg+xml",
            ".png": "image/png",
            ".ico": "image/x-icon",
        }.get(path.suffix.lower(), "application/octet-stream")
        return FileResponse(path, media_type=media_type)

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "workspace": str(workspace),
            "api_auth": "runtime_token",
            "app": APP_HEALTH_MARKER,
            "console_version": APP_CONSOLE_VERSION,
        }

    @app.on_event("startup")
    def auto_start_feishu_listener_on_startup() -> None:
        start_feishu_listener_background(workspace, "")

    @app.get("/api/projects")
    def projects() -> list[dict[str, Any]]:
        return list_projects(workspace)

    @app.get("/api/projects/{name}")
    def project_detail(name: str) -> dict[str, Any]:
        detail = get_project_detail(workspace, name)
        if not detail:
            raise HTTPException(status_code=404, detail="项目不存在")
        return detail

    @app.post("/api/projects")
    def create_project(payload: dict[str, Any]) -> dict[str, Any]:
        name = str(payload.get("name") or "").strip()
        brief = str(payload.get("brief") or "").strip()
        if not name or not brief:
            raise HTTPException(status_code=400, detail="项目名和需求文本不能为空")
        job = jobs.start("create_project", lambda: {"project_path": str(workflow.create_project(workspace, name, brief))})
        return _job_response(job)

    @app.post("/api/projects/brief/import")
    def import_project_brief_document(payload: dict[str, Any]) -> dict[str, Any]:
        filename = str(payload.get("filename") or "").strip()
        encoded = str(payload.get("content_base64") or "")
        if not filename or not encoded:
            raise HTTPException(status_code=400, detail="请选择 Word 或 PDF 需求文档")
        try:
            content = base64.b64decode(encoded, validate=True)
            return parse_brief_document(filename, content)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/projects/{name}/rename")
    def rename_project_route(name: str, payload: dict[str, Any]) -> dict[str, Any]:
        new_name = str(payload.get("name") or "").strip()
        if not new_name:
            raise HTTPException(status_code=400, detail="项目名不能为空")
        job = jobs.start("rename_project", lambda: rename_project(workspace, name, new_name))
        return _job_response(job)

    @app.post("/api/projects/{name}/actions/{action}")
    def run_project_action(name: str, action: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        if action not in ACTIONS:
            raise HTTPException(status_code=404, detail=f"未知动作：{action}")

        def run_action_job() -> Any:
            try:
                return ACTIONS[action](workspace, name, payload)
            except Exception as exc:
                project = _project_path_by_name(workspace, name)
                if project and project.exists():
                    append_log(
                        project,
                        "app_action_failed",
                        {
                            "action": action,
                            "error": str(exc),
                            "recovery": recovery_hint_for_error(str(exc), action),
                        },
                    )
                raise

        job = jobs.start(action, run_action_job)
        return _job_response(job)

    @app.get("/api/jobs/{job_id}")
    def job_status(job_id: str) -> dict[str, Any]:
        job = jobs.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="任务不存在")
        return _job_response(job)

    @app.get("/api/config/models")
    def models() -> list[dict[str, Any]]:
        return workflow.check_models(workspace)

    @app.get("/api/config/model-guides")
    def model_guides() -> dict[str, Any]:
        return get_model_config_guides(workspace)

    @app.get("/api/config/model-state")
    def model_state() -> dict[str, Any]:
        return get_model_state(workspace)

    @app.post("/api/config/models/test")
    def test_models(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        providers = payload.get("providers")
        if isinstance(providers, str):
            provider_names = [item.strip() for item in providers.split(",") if item.strip()]
        elif isinstance(providers, list):
            provider_names = [str(item).strip() for item in providers if str(item).strip()]
        else:
            provider_names = None
        job = jobs.start("test_models", lambda: workflow.test_models(workspace, provider_names=provider_names))
        return _job_response(job)

    @app.post("/api/config/models/{provider_name}")
    def update_model_config(provider_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return save_model_config(workspace, provider_name, payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/setup-status")
    def setup_status() -> dict[str, Any]:
        return get_setup_status(workspace)

    @app.get("/api/settings/maintenance")
    def settings_maintenance_status() -> dict[str, Any]:
        return get_maintenance_status(workspace)

    @app.get("/api/feishu/status")
    def feishu_status(project: str = "") -> dict[str, Any]:
        return get_feishu_connection_status(workspace, project)

    @app.post("/api/feishu/listener/start")
    def start_feishu_listener(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        return start_feishu_listener_background(workspace, str(payload.get("project") or ""))

    @app.post("/api/suno/open-browser")
    def open_suno_browser_route() -> dict[str, Any]:
        try:
            return open_suno_dedicated_browser(workspace)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/config/model-routing")
    def model_routing() -> dict[str, Any]:
        return get_model_routing(workspace)

    @app.post("/api/config/model-routing")
    def update_model_routing(payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return set_model_routing(workspace, payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/config/audio-tools")
    def audio_tools() -> dict[str, Any]:
        return workflow.check_audio_tools()

    @app.post("/api/config/audio-tools/install")
    def install_audio_tools(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        group = str(payload.get("group") or "recommended").strip() or "recommended"
        job = jobs.start("install_audio_tools", lambda: workflow.install_audio_tools(workspace, group=group))
        return _job_response(job)

    @app.get("/api/producer-library")
    def producer_library() -> dict[str, Any]:
        return get_producer_library_status(workspace)

    @app.get("/api/producer-library/paths")
    def producer_library_paths() -> dict[str, Any]:
        return library_paths_status(workspace)

    @app.post("/api/producer-library/paths")
    def update_producer_library_paths(payload: dict[str, Any]) -> dict[str, Any]:
        primary_path = str(payload.get("primary_path") or "").strip() or None
        external_paths = payload.get("external_paths", [])
        if not isinstance(external_paths, list):
            raise HTTPException(status_code=400, detail="external_paths 必须是数组")
        return save_library_paths_config(workspace, primary_path=primary_path, external_paths=external_paths)

    @app.get("/api/producer-learning-center")
    def producer_learning_center() -> dict[str, Any]:
        return get_producer_learning_center(workspace)

    @app.post("/api/producer-library/analyze-audio")
    def analyze_audio(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        deep = bool(payload.get("deep"))
        job = jobs.start("analyze_producer_audio", lambda: workflow.analyze_producer_audio(workspace, deep=deep))
        return _job_response(job)

    @app.post("/api/producer-library/refresh-profile")
    def refresh_profile() -> dict[str, Any]:
        job = jobs.start("refresh_producer_profile", lambda: workflow.refresh_producer_profile(workspace))
        return _job_response(job)

    @app.post("/api/flow-self-check")
    def flow_self_check(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        keep_workspace = bool(payload.get("keep_workspace"))
        job = jobs.start(
            "flow_self_check",
            lambda: workflow.run_flow_self_check(workspace, keep_workspace=keep_workspace),
        )
        return _job_response(job)

    @app.post("/api/console/screenshot-check")
    def console_screenshot_check_route(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        base_url = str(payload.get("base_url") or "http://127.0.0.1:8765")
        timeout_ms = int(payload.get("timeout_ms") or 12000)
        job = jobs.start(
            "console_screenshot_check",
            lambda: console_screenshot_check(workspace, base_url=base_url, timeout_ms=timeout_ms),
        )
        return _job_response(job)

    @app.post("/api/console/selected-project-check")
    def console_selected_project_check_route(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        project_name = str(payload.get("project") or payload.get("name") or "").strip()
        base_url = str(payload.get("base_url") or "http://127.0.0.1:8765")
        timeout_ms = int(payload.get("timeout_ms") or 12000)
        job = jobs.start(
            "console_selected_project_check",
            lambda: console_selected_project_check(workspace, project_name, base_url=base_url, timeout_ms=timeout_ms),
        )
        return _job_response(job)

    @app.get("/api/backups")
    def backups() -> dict[str, Any]:
        return workflow.backup_status(workspace)

    @app.get("/api/desktop-app/readiness")
    def desktop_app_readiness_route() -> dict[str, Any]:
        return workflow.desktop_app_readiness(workspace)

    @app.post("/api/desktop-app/manifest")
    def desktop_app_manifest_route() -> dict[str, Any]:
        return workflow.write_desktop_app_manifest(workspace)

    @app.get("/api/desktop-app/launcher")
    def desktop_launcher_status_route() -> dict[str, Any]:
        return workflow.desktop_launcher_status(workspace)

    @app.get("/api/desktop-app/workspace")
    def desktop_workspace_status_route() -> dict[str, Any]:
        return workflow.desktop_workspace_selection_status(workspace)

    @app.post("/api/desktop-app/workspace")
    def desktop_workspace_select_route(payload: dict[str, Any]) -> dict[str, Any]:
        selected_workspace = str(payload.get("selected_workspace") or "").strip()
        create = bool(payload.get("create"))
        try:
            return workflow.save_desktop_workspace_selection(workspace, selected_workspace, create=create)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/desktop-app/workspace-smoke")
    def desktop_workspace_smoke_route(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        health_url = str(payload.get("health_url") or "").strip() or None
        env_workspace = str(payload.get("env_workspace") or "").strip() or None
        health_timeout_seconds = float(payload.get("health_timeout_seconds") or 5)
        return workflow.desktop_workspace_smoke_check(
            workspace,
            env_workspace=env_workspace,
            health_url=health_url,
            health_timeout_seconds=health_timeout_seconds,
        )

    @app.get("/api/release-safety")
    def release_safety_route() -> dict[str, Any]:
        return workflow.release_safety_check(workspace, write_report=False)

    @app.post("/api/release-safety")
    def write_release_safety_route(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        return workflow.release_safety_check(workspace, write_report=bool(payload.get("write_report", True)))

    @app.get("/api/maintenance/reports")
    def maintenance_reports_route() -> dict[str, Any]:
        return workflow.report_maintenance_status(workspace)

    @app.post("/api/maintenance/reports/archive")
    def maintenance_reports_archive_route(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        keep_latest_console = int(payload.get("keep_latest_console") or 3)
        job = jobs.start(
            "maintenance_reports_archive",
            lambda: workflow.archive_maintenance_reports(workspace, keep_latest_console=keep_latest_console),
        )
        return _job_response(job)

    @app.post("/api/desktop-app/launcher")
    def desktop_launcher_install_route(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        host = str(payload.get("host") or "127.0.0.1")
        port = int(payload.get("port") or 8765)
        python_exe = str(payload.get("python_exe") or "").strip() or None
        return workflow.install_desktop_launcher(workspace, python_exe=python_exe, host=host, port=port)

    @app.post("/api/backups/export")
    def export_backup(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        output_dir = str(payload.get("output_dir") or "").strip() or None
        job = jobs.start("backup_export", lambda: workflow.create_migration_backup(workspace, output_dir=output_dir))
        return _job_response(job)

    @app.post("/api/backups/import")
    def import_backup(payload: dict[str, Any]) -> dict[str, Any]:
        archive = str(payload.get("archive") or "").strip()
        if not archive:
            raise HTTPException(status_code=400, detail="archive 不能为空")
        overwrite = bool(payload.get("overwrite"))
        job = jobs.start("backup_import", lambda: workflow.import_migration_backup(workspace, archive, overwrite=overwrite))
        return _job_response(job)

    @app.post("/api/open-path")
    def open_path(payload: dict[str, Any]) -> dict[str, Any]:
        raw_path = str(payload.get("path") or "")
        if not raw_path:
            raise HTTPException(status_code=400, detail="path 不能为空")
        try:
            opened = open_local_path(workspace, raw_path)
        except ValueError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        return {"opened": True, "path": str(opened)}

    @app.get("/api/file")
    def file(path: str, token: str = ""):
        if not _has_valid_api_file_token(token, api_token):
            raise HTTPException(status_code=401, detail="本地文件访问令牌无效或缺失")
        try:
            target = resolve_workspace_path(workspace, path)
        except ValueError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        if not target.is_file():
            raise HTTPException(status_code=404, detail="文件不存在")
        return FileResponse(target)

    return app


def _new_runtime_api_token() -> str:
    return secrets.token_urlsafe(32)


def _requires_api_token(path: str) -> bool:
    return path.startswith("/api/") and path not in {"/api/health", "/api/file"}


def _is_legacy_unauthenticated_client_path(path: str) -> bool:
    return path in {
        "/api/overview",
        "/api/strategies",
        "/api/training/status",
        "/api/ai/providers",
        "/api/realtime/status",
        "/api/debug/client-log",
        "/api/debug/logs",
    }


def _has_valid_api_token(request: Any, api_token: str) -> bool:
    supplied = request.headers.get("x-ai-music-token") or ""
    return bool(supplied) and secrets.compare_digest(supplied, api_token)


def _has_valid_api_file_token(supplied: str, api_token: str) -> bool:
    return bool(supplied) and secrets.compare_digest(str(supplied), api_token)


def _inject_runtime_api_token(html: str, api_token: str) -> str:
    script = f"<script>window.AI_MUSIC_API_TOKEN = {json.dumps(api_token)};</script>"
    return html.replace("<head>", f"<head>\n  {script}", 1)


def _brand_asset_path(filename: str) -> Path:
    asset_dir = (Path(__file__).resolve().parent / "assets" / "brand").resolve()
    path = (asset_dir / filename).resolve()
    if path.parent != asset_dir or path.suffix.lower() not in {".svg", ".png", ".ico"} or not path.exists():
        raise FileNotFoundError(filename)
    return path


def _favicon_svg() -> str:
    return _brand_asset_path("favicon.svg").read_text(encoding="utf-8")


def _add_local_app_deps(workspace: Path) -> None:
    deps = workspace / ".app_deps"
    if deps.exists():
        deps_text = str(deps.resolve())
        if deps_text not in sys.path:
            sys.path.insert(0, deps_text)


def list_projects(workspace: Path) -> list[dict[str, Any]]:
    root = projects_root(workspace)
    if not root.exists():
        return []
    rows = []
    for project in sorted(_iter_project_roots(root), key=lambda item: item.stat().st_mtime, reverse=True):
        state_path = project / "project_state.json"
        if not state_path.exists():
            continue
        try:
            state = load_state(project)
        except Exception as exc:
            invalid_next_summary = project_next_action_summary("needs_attention", "invalid_state")
            invalid_card = project_card_summary(
                title=_strip_project_date_prefix(project.name),
                stage="invalid_state",
                bucket="needs_attention",
                folder_name=project.name,
                last_activity={"label": "项目状态读取失败"},
                pending_review_count=0,
                archived=False,
                next_action_summary=invalid_next_summary,
            )
            rows.append(
                {
                    "name": project.name,
                    "display_name": _strip_project_date_prefix(project.name),
                    "path": str(project),
                    "stage": "invalid_state",
                    "stage_label": stage_label("invalid_state"),
                    "progress_label": progress_label("invalid_state"),
                    "project_kind": "正式项目",
                    "pending_review_count": 0,
                    "archived": False,
                    "work_priority": 10,
                    "priority_label": "需处理",
                    "project_bucket": "needs_attention",
                    "bucket_label": "需处理",
                    "bucket_hint": "项目状态文件读取失败，请打开项目查看错误。",
                    "next_action_summary": invalid_next_summary,
                    "task_focus": producer_task_focus("needs_attention", "invalid_state", 0, invalid_next_summary),
                    "project_card": invalid_card,
                    "last_activity": {"event": "invalid_state", "label": "项目状态读取失败", "time": ""},
                    "search_text": f"{project.name} invalid_state 项目状态读取失败 {invalid_card['next_step']}".lower(),
                    "updated_at": "",
                    "created_at": "",
                    "status_tone": "blocked",
                    "error": str(exc),
                }
            )
            continue
        recent_logs = read_recent_logs(project, limit=6)
        pending_review_count = len(build_review_workspace(state).get("pending_reviews", []))
        archived = bool(state.get("archive", {}).get("producer_library"))
        priority = project_work_priority(state, pending_review_count, archived)
        last_activity = project_last_activity(recent_logs, state)
        display_name = project_display_name(project, state)
        stage = str(state.get("stage", ""))
        kind = project_kind(project, state)
        bucket = project_bucket(state, pending_review_count, archived, kind)
        next_summary = project_next_action_summary(bucket, stage, pending_review_count, archived)
        learning_status = project_learning_home_status(state, archived)
        card = project_card_summary(
            title=display_name,
            stage=stage,
            bucket=bucket,
            folder_name=project.name,
            last_activity=last_activity,
            pending_review_count=pending_review_count,
            archived=archived,
            next_action_summary=next_summary,
            learning_status=learning_status,
        )
        rows.append(
            {
                "name": project.name,
                "display_name": display_name,
                "project_name": state.get("project_name") or project.name,
                "path": str(project),
                "stage": stage,
                "stage_label": stage_label(stage),
                "progress_label": progress_label(stage),
                "project_kind": kind,
                "pending_review_count": pending_review_count,
                "archived": archived,
                "work_priority": priority,
                "priority_label": project_priority_label(priority),
                "project_bucket": bucket,
                "bucket_label": project_bucket_label(bucket),
                "bucket_hint": project_bucket_hint(bucket),
                "learning_status": learning_status,
                "next_action_summary": next_summary,
                "task_focus": producer_task_focus(bucket, stage, pending_review_count, next_summary),
                "project_card": card,
                "last_activity": last_activity,
                "search_text": " ".join(
                    [
                        project.name,
                        display_name,
                        str(state.get("project_name") or ""),
                        stage,
                        stage_label(stage),
                        progress_label(stage),
                        kind,
                        project_bucket_label(bucket),
                        last_activity.get("label", ""),
                        card.get("stage_summary", ""),
                        card.get("recent_summary", ""),
                        card.get("next_step", ""),
                        card.get("learning_label", ""),
                        card.get("learning_summary", ""),
                    ]
                ).lower(),
                "updated_at": state.get("updated_at", ""),
                "created_at": state.get("created_at", ""),
                "status_tone": stage_tone(stage),
            }
        )
    return sorted(rows, key=project_sort_key)


def project_sort_key(item: dict[str, Any]) -> tuple[int, float]:
    updated = str(item.get("updated_at") or "")
    timestamp = 0.0
    try:
        from datetime import datetime

        timestamp = datetime.fromisoformat(updated).timestamp()
    except Exception:
        timestamp = 0.0
    return (int(item.get("work_priority", 99)), -timestamp)


def project_work_priority(state: dict[str, Any], pending_review_count: int, archived: bool) -> int:
    stage = str(state.get("stage") or "")
    if archived:
        return 80
    if stage_tone(stage) == "blocked":
        return 10
    if pending_review_count > 0:
        return 20
    if stage in {"suno_browser_task_ready", "suno_generation_submitted", "suno_results_ready", "suno_waiting_for_audio"}:
        return 30
    if stage == "suno_final_approved":
        return 40
    if project_kind(Path(str(state.get("project_folder") or state.get("project_name") or "")), state) == "测试项目":
        return 70
    return 50


def project_priority_label(priority: int) -> str:
    if priority <= 10:
        return "需处理"
    if priority <= 20:
        return "待审核"
    if priority <= 30:
        return "生成中"
    if priority <= 40:
        return "待归档"
    if priority <= 50:
        return "进行中"
    if priority <= 70:
        return "测试"
    return "已归档"


def project_bucket(state: dict[str, Any], pending_review_count: int, archived: bool, kind: str) -> str:
    stage = str(state.get("stage") or "")
    if archived:
        return "archived"
    if kind == "测试项目":
        return "test"
    if stage_tone(stage) == "blocked":
        return "needs_attention"
    if pending_review_count > 0:
        return "review"
    if stage in {"suno_browser_task_ready", "suno_generation_submitted", "suno_results_ready", "suno_waiting_for_audio"}:
        return "running"
    if stage == "suno_final_approved":
        return "final"
    return "active"


def project_bucket_label(bucket: str) -> str:
    return {
        "needs_attention": "需处理",
        "review": "待我审核",
        "running": "出歌中",
        "final": "待归档",
        "archived": "已归档",
        "test": "测试项目",
        "active": "进行中",
    }.get(bucket, "进行中")


def project_bucket_hint(bucket: str) -> str:
    return {
        "needs_attention": "流程遇到卡点，先打开项目查看停止原因。",
        "review": "有内容需要制作人审核或确认。",
        "running": "Suno 或音频流程正在推进，适合检查生成状态。",
        "final": "项目已定稿，需要在复盘、提交学习样本审核、仅归档项目之间选择。",
        "archived": "已归档到制作人风格库；只有通过学习审核的项目才作为学习参考。",
        "test": "测试或验证项目，默认不混入正式工作台。",
        "active": "正常推进中的正式项目。",
    }.get(bucket, "正常推进中的项目。")


def project_next_step_text(bucket: str, stage: str) -> str:
    stage_steps = {
        "created": "生成创作方案。",
        "strategy_ready": "生成歌词候选。",
        "lyrics_candidates_ready": "整理歌词候选并进入审核。",
        "lyrics_review_ready": "审核候选歌词。",
        "lyrics_final_ready": "生成 Suno 制作包。",
        "suno_prompt_ready": "审核 Suno 制作包并确认出歌。",
        "suno_browser_task_ready": "打开专用 Chrome 后执行 Suno 网页自动化。",
        "suno_ranked": "试听全部候选音频并定稿。",
    }
    if bucket == "needs_attention":
        return "打开项目查看停止原因，并按恢复建议处理。"
    if bucket == "review":
        return "进入右侧审核工作台，提交通过或修改意见。"
    if bucket == "running":
        return "检查 Suno 稳定性与恢复面板，确认网页、生成和下载状态。"
    if bucket == "final":
        return "在定稿区选择：先整理项目复盘、提交学习样本审核，或仅归档项目。"
    if bucket == "archived":
        return "作为历史项目和风格库资料查看。"
    if bucket == "test":
        return stage_steps.get(stage or "", "查看测试项目当前阶段和验证结果。")
    return stage_steps.get(stage or "", "继续下一步流程。")


def project_next_action_summary(
    bucket: str,
    stage: str,
    pending_review_count: int = 0,
    archived: bool = False,
) -> dict[str, str]:
    if bucket == "needs_attention":
        action = "open_project"
        label = "查看停止原因"
        instruction = "打开项目查看停止原因，并按恢复建议处理。"
        target = "project"
    elif bucket == "review":
        action = "review_feedback"
        label = "进入审核工作台"
        instruction = "进入右侧审核工作台，提交通过或修改意见。"
        target = "review"
    elif bucket == "running":
        action = "continue_suno"
        label = "查看出歌状态"
        instruction = "检查 Suno 稳定性与恢复面板，确认网页、生成和下载状态。"
        target = "suno"
    elif bucket == "final":
        action = "final_decision"
        label = "处理定稿"
        instruction = "在定稿区选择：先整理项目复盘、提交学习样本审核，或仅归档项目。"
        target = "final"
    elif bucket == "archived" or archived:
        action = "open_project"
        label = "查看项目"
        instruction = "作为历史项目和风格库资料查看。"
        target = "project"
    elif bucket == "test":
        if pending_review_count > 0:
            action = "review_feedback"
            label = "进入审核工作台"
            instruction = "进入审核工作台，完成当前测试阶段的审核或听审。"
            target = "review"
        else:
            actions = [item for item in recommended_actions(stage) if item not in {"review_feedback", "apply_review"}]
            action = actions[0] if actions else "open_project"
            label = server_action_label(action) if action != "open_project" else "查看测试项目"
            instruction = project_next_step_text(bucket, stage)
            target = _review_empty_state_target(action, stage) if action != "open_project" else "project"
    else:
        actions = [item for item in recommended_actions(stage) if item not in {"review_feedback", "apply_review"}]
        action = actions[0] if actions else "open_project"
        label = server_action_label(action) if action != "open_project" else "进入项目"
        instruction = project_next_step_text(bucket, stage)
        target = _review_empty_state_target(action, stage) if action != "open_project" else "project"
    stage_text = stage_label(stage)
    pending_text = f"有 {pending_review_count} 项待审核。" if pending_review_count else ""
    task_hint = f"当前阶段：{stage_text}。下一步：{instruction}"
    if pending_text:
        task_hint = f"{pending_text}{task_hint}"
    if target == "suno":
        review_hint = f"到下方“Suno 出歌驾驶舱”或“下一步操作”里点击“{label}”。"
    elif target == "final":
        review_hint = "到下方“成品定稿与学习”区域选择：保存本项目复盘、提交学习样本审核或仅归档项目。"
    elif target == "review":
        review_hint = "在审核工作台里填写通过、修改意见或听审选择。"
    elif target == "actions":
        review_hint = f"到下方“下一步操作”里点击“{label}”。"
    else:
        review_hint = instruction
    return {
        "action": action,
        "action_label": label,
        "instruction": _short_card_text(instruction, 120),
        "task_hint": _short_card_text(task_hint, 140),
        "review_hint": _short_card_text(review_hint, 140),
        "target": target,
    }


def project_learning_home_status(state: dict[str, Any], archived: bool = False) -> dict[str, str]:
    learning_review = state.get("learning_review", {}) if isinstance(state.get("learning_review"), dict) else {}
    archive = state.get("archive", {}) if isinstance(state.get("archive"), dict) else {}
    producer_archive = archive.get("producer_library", {}) if isinstance(archive.get("producer_library"), dict) else {}
    archive_learning = producer_archive.get("learning", {}) if isinstance(producer_archive.get("learning"), dict) else {}
    review_status = str(learning_review.get("status") or "")
    archive_learning_status = str(archive_learning.get("status") or "")

    if archive_learning_status == "learning_memory_updated" or (archived and review_status == "approved"):
        return {
            "key": "learned",
            "label": "已归档并学习",
            "summary": "已写入制作人学习画像，后续创作会参考。",
            "tone": "ready",
        }
    if review_status == "rejected":
        return {
            "key": "learning_rejected",
            "label": "学习样本被拒绝",
            "summary": "项目保留定稿资料，不影响后续偏好。",
            "tone": "idle",
        }
    if archived and archive_learning_status == "skipped_requires_explicit_learning_approval":
        return {
            "key": "archived_without_learning",
            "label": "已归档未学习",
            "summary": "只保存项目资料，不影响后续偏好。",
            "tone": "idle",
        }
    if review_status in {"waiting_for_producer", "pending"}:
        return {
            "key": "learning_waiting_review",
            "label": "学习样本待审核",
            "summary": "通过后才会写入制作人学习画像。",
            "tone": "waiting",
        }
    if review_status == "feedback_received":
        return {
            "key": "learning_feedback_received",
            "label": "学习样本需调整",
            "summary": "已收到反馈，暂不写入学习记忆。",
            "tone": "waiting",
        }
    return {
        "key": "not_submitted",
        "label": "",
        "summary": "",
        "tone": "idle",
    }


def project_stage_brief(
    stage: str,
    next_action_summary: dict[str, str],
    pending_review_count: int = 0,
    archived: bool = False,
) -> dict[str, Any]:
    decision_required = pending_review_count > 0
    target = next_action_summary.get("target") or "project"
    why = project_stage_why_here(stage, pending_review_count, archived)
    if decision_required:
        decision_label = f"需要你决策：{pending_review_count} 项待审核"
        decision_hint = "请先在审核工作台通过、反馈或选择版本。"
    else:
        decision_label = "不需要你审核"
        decision_hint = "当前可以按下一步入口继续推进。"
    return {
        "stage": stage,
        "stage_label": stage_label(stage),
        "why_here": why,
        "next_action": next_action_summary.get("action", ""),
        "next_action_label": next_action_summary.get("action_label", "下一步"),
        "next_action_hint": next_action_summary.get("instruction", "继续下一步流程。"),
        "target": target,
        "decision_required": decision_required,
        "decision_label": decision_label,
        "decision_hint": decision_hint,
    }


def project_stage_why_here(stage: str, pending_review_count: int = 0, archived: bool = False) -> str:
    if archived:
        return "项目已归档，当前适合查看历史资料、补充复盘，或在确认有代表性时重新提交学习样本审核。"
    if pending_review_count > 0:
        return {
            "lyrics_review_ready": "歌词候选已准备好，需要先确认文本方向，后续制作包和出歌才会稳定。",
            "suno_prompt_ready": "Suno 制作包已生成，需要先确认曲风、人声、结构和标签，再进入出歌。",
            "suno_ranked": "音频候选已整理好，需要听完后选择最终版本或提出重生成方向。",
            "learning_review_ready": "学习样本会影响后续制作人风格画像，需要确认是否值得写入长期记忆。",
        }.get(stage, "当前有内容等待制作人确认，先处理审核事项再继续。")
    return {
        "created": "项目刚创建，还没有生成创作方案、歌词、制作包或音频。",
        "strategy_ready": "创作方案已生成，当前等待生成歌词候选。",
        "lyrics_candidates_ready": "歌词候选已生成，当前等待整理成可审核版本。",
        "lyrics_final_ready": "最终歌词已准备好，当前可以进入 Suno 制作包生成。",
        "suno_browser_task_ready": "Suno 出歌任务已准备好，当前等待浏览器自动化执行。",
        "suno_generation_submitted": "Suno 出歌已提交，当前等待生成结果或继续检查。",
        "suno_waiting_for_audio": "Suno 音频还未全部就绪，当前需要继续检查或恢复下载。",
        "suno_results_ready": "Suno 结果已拿到，当前等待整理候选并进入听审。",
        "suno_final_approved": "成品已定稿，当前等待复盘、学习样本审核或归档。",
        "archived": "项目已经归档，当前只作为历史资料或学习参考查看。",
    }.get(stage, "当前项目处于正常流程节点，可以按推荐下一步继续。")


def _short_card_text(text: str, limit: int = 80) -> str:
    clean = " ".join(str(text or "").split())
    if len(clean) <= limit:
        return clean
    return clean[: max(0, limit - 1)] + "…"


def project_card_summary(
    *,
    title: str,
    stage: str,
    bucket: str,
    folder_name: str,
    last_activity: dict[str, Any],
    pending_review_count: int,
    archived: bool,
    next_action_summary: dict[str, str] | None = None,
    learning_status: dict[str, str] | None = None,
) -> dict[str, str]:
    stage_text = stage_label(stage)
    next_summary = next_action_summary or project_next_action_summary(bucket, stage, pending_review_count, archived)
    recent = str(last_activity.get("label") or "").strip() if isinstance(last_activity, dict) else ""
    if not recent:
        recent = "暂无流程动作"
    if pending_review_count > 0:
        stage_summary = f"{stage_text}，有 {pending_review_count} 项待审核"
    elif archived:
        stage_summary = f"{stage_text}，已归档"
    else:
        stage_summary = stage_text or project_bucket_label(bucket)
    learning = learning_status or {}
    return {
        "title": _short_card_text(title or folder_name, 48),
        "stage_label": "当前阶段",
        "stage_summary": _short_card_text(stage_summary, 80),
        "recent_label": "最近动作",
        "recent_summary": _short_card_text(recent, 80),
        "next_label": "下一步",
        "next_step": _short_card_text(next_summary.get("instruction") or project_next_step_text(bucket, stage), 96),
        "learning_label": _short_card_text(learning.get("label", ""), 32),
        "learning_summary": _short_card_text(learning.get("summary", ""), 96),
        "folder_label": "项目总文件夹",
        "folder_hint": _short_card_text(folder_name, 80),
    }


def producer_task_focus(
    bucket: str,
    stage: str,
    pending_review_count: int,
    next_action_summary: dict[str, str] | None = None,
) -> dict[str, str]:
    stage_text = stage_label(stage)
    next_summary = next_action_summary or project_next_action_summary(bucket, stage, pending_review_count)
    task_hint = next_summary.get("task_hint") or f"当前阶段：{stage_text}。"
    if bucket == "needs_attention":
        return {
            "priority": "blocked",
            "headline": "先处理流程卡点",
            "priority_reason": "项目流程停住了，需要先打开项目查看停止原因。",
            "reason": task_hint,
            "action_label": "查看问题",
            "action_target": "project",
        }
    if bucket == "review":
        return {
            "priority": "waiting_decision",
            "headline": "等待你审核",
            "priority_reason": f"有 {pending_review_count or 1} 个待审任务会影响后续流程。",
            "reason": task_hint,
            "action_label": "进入审核工作台",
            "action_target": "review",
        }
    if bucket == "running":
        return {
            "priority": "running",
            "headline": "关注出歌进度",
            "priority_reason": "Suno 或音频流程正在推进，适合检查浏览器、生成或下载状态。",
            "reason": task_hint,
            "action_label": "查看出歌",
            "action_target": "suno",
        }
    if bucket == "final":
        return {
            "priority": "finalize",
            "headline": "选择定稿处理",
            "priority_reason": "项目已经定稿，需要在复盘、学习样本审核、仅归档项目之间做选择。",
            "reason": task_hint,
            "action_label": "处理定稿",
            "action_target": "final",
        }
    if bucket == "archived":
        return {
            "priority": "done",
            "headline": "已归档",
            "priority_reason": "项目已归档，可查看历史资料、补充复盘，或在确认有代表性时重新提交学习样本审核。",
            "reason": task_hint,
            "action_label": "查看项目",
            "action_target": "project",
        }
    if bucket == "test":
        return {
            "priority": "test",
            "headline": "测试项目",
            "priority_reason": "这是测试或验证项目，默认不进入正式工作台焦点。",
            "reason": task_hint,
            "action_label": "查看测试",
            "action_target": "project",
        }
    return {
        "priority": "active",
        "headline": "继续推进",
        "priority_reason": "项目正在正常推进，可以按推荐下一步继续。",
        "reason": task_hint,
        "action": next_summary.get("action", ""),
        "action_label": next_summary.get("action_label", "进入项目"),
        "action_target": "project_action" if next_summary.get("target") == "actions" and next_summary.get("action") else next_summary.get("target", "project"),
    }


EVENT_LABELS = {
    "create_project": "刚创建项目",
    "make_strategy": "刚生成创作方案",
    "write_lyrics": "刚生成歌词候选",
    "polish_lyrics": "刚整理歌词候选",
    "send_lyrics_review": "刚推送歌词审核",
    "apply_review": "刚确认歌词定稿",
    "make_suno_prompt": "刚生成 Suno 制作包",
    "send_suno_review": "刚推送制作包审核",
    "generate_suno": "刚创建 Suno 出歌任务",
    "run_suno_browser": "刚执行 Suno 网页流程",
    "run_suno_browser_error": "Suno 网页流程刚停住",
    "poll_suno_results": "刚检查 Suno 音频结果",
    "import_suno_results": "刚导入 Suno 结果",
    "rank_suno": "刚下载音频并进入听审",
    "suno_audio_review_approved": "刚确认最终音频",
    "suno_final_selection_saved": "刚保存最终选择",
    "write_project_review": "刚保存项目复盘",
    "submit_project_learning_review": "刚提交学习样本审核",
    "archive_project_to_producer_library": "刚归档到风格库",
    "learning_review_rejected": "刚拒绝学习样本",
    "learning_review_feedback": "刚收到学习样本反馈",
    "app_action_failed": "刚有一步执行失败",
    "feishu_event_review": "刚收到审核反馈",
    "project_chat_action": "刚处理制作人消息",
    "learning_review_approved": "刚通过学习样本",
}


def project_last_activity(logs: list[dict[str, Any]], state: dict[str, Any]) -> dict[str, str]:
    if logs:
        item = logs[-1]
        event = str(item.get("event") or "")
        return {
            "event": event,
            "label": EVENT_LABELS.get(event, event or "最近有更新"),
            "time": str(item.get("time") or state.get("updated_at") or ""),
        }
    return {"event": "", "label": "暂无流程动作", "time": str(state.get("updated_at") or state.get("created_at") or "")}


def build_feishu_mobile_status(project: Path, state: dict[str, Any]) -> dict[str, Any]:
    mobile = state.get("feishu_mobile", {}) if isinstance(state.get("feishu_mobile"), dict) else {}
    enabled = bool(mobile.get("enabled"))
    messages_path = project / "07_communication" / "feishu_mobile_messages.jsonl"
    communication_path = project / "07_communication" / "feishu_mobile.md"
    recent_messages: list[dict[str, Any]] = []
    if messages_path.exists():
        lines = messages_path.read_text(encoding="utf-8", errors="ignore").splitlines()
        for line in lines[-8:]:
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(item, dict):
                recent_messages.append(
                    _sanitize_timeline_value(
                        {
                            "time": item.get("time", ""),
                            "create_time": item.get("create_time", ""),
                            "stage": item.get("stage", ""),
                            "type": item.get("type", ""),
                            "text": item.get("text", ""),
                            "reply": item.get("reply", ""),
                            "provider": item.get("provider", ""),
                        }
                    )
                )
    candidate_count = mobile.get("candidate_count", 0)
    try:
        candidate_count = int(candidate_count)
    except (TypeError, ValueError):
        candidate_count = 0
    return _sanitize_timeline_value(
        {
            "enabled": enabled,
            "entry": "feishu",
            "label": "飞书移动入口",
            "summary": mobile.get("summary")
            or (
                "手机端可通过飞书处理审核、听审、反馈和项目沟通。"
                if enabled
                else "当前项目还未进入飞书移动审核阶段；进入人工审核时会自动开启。"
            ),
            "stage": mobile.get("stage") or state.get("stage", ""),
            "review_type": mobile.get("review_type", ""),
            "decision": mobile.get("decision", ""),
            "candidate_count": candidate_count,
            "updated_at": mobile.get("updated_at", ""),
            "reply_examples": [
                "项目助手：现在需要我做什么",
                "通过 / 修改意见：...",
                "选择 01 定稿",
                "重新生成音频",
            ],
            "communication_path": str(communication_path) if communication_path.exists() else "",
            "recent_messages": recent_messages[-5:],
        }
    )


def get_project_detail(workspace: Path, name: str) -> dict[str, Any] | None:
    project = _project_path_by_name(workspace, name)
    if not project or not project.exists():
        return None
    state = load_state(project)
    config = load_config(workspace)
    logs = read_recent_logs(project, limit=80)
    review_workspace = build_review_workspace(state, logs=logs)
    feishu_mobile = build_feishu_mobile_status(project, state)
    review_workspace["feishu_mobile"] = feishu_mobile
    artifacts = collect_artifacts(project)
    artifact_groups = build_artifact_groups(artifacts)
    actions = recommended_actions(str(state.get("stage", "")))
    stage = str(state.get("stage", ""))
    pending_review_count = len(review_workspace.get("pending_reviews", []))
    archived = bool(state.get("archive", {}).get("producer_library"))
    kind = project_kind(project, state)
    bucket = project_bucket(state, pending_review_count, archived, kind)
    next_summary = project_next_action_summary(bucket, stage, pending_review_count, archived)
    return {
        "name": project.name,
        "display_name": project_display_name(project, state),
        "path": str(project),
        "stage": state.get("stage", ""),
        "stage_label": stage_label(str(state.get("stage", ""))),
        "progress_label": progress_label(str(state.get("stage", ""))),
        "project_kind": project_kind(project, state),
        "archived": archived,
        "status_tone": stage_tone(str(state.get("stage", ""))),
        "next_action_summary": next_summary,
        "project_stage_brief": project_stage_brief(stage, next_summary, pending_review_count, archived),
        "workflow_steps": workflow_steps_for_state(state),
        "branch_options": branch_options(state),
        "current_task": current_task(str(state.get("stage", ""))),
        "recovery": recovery_hint_for_state(state),
        "state": state,
        "recommended_actions": actions,
        "action_groups": build_action_groups(actions, str(state.get("stage", ""))),
        "artifacts": artifacts,
        "artifact_groups": artifact_groups,
        "artifact_layers": build_artifact_layers(artifact_groups, stage),
        "folder_tree": build_project_tree(project),
        "review_workspace": review_workspace,
        "feishu_mobile": feishu_mobile,
        "suno_recovery": build_suno_recovery_status(workspace, project, state),
        "timeline": build_project_timeline(state, logs),
        "recent_logs": [_sanitize_timeline_value(item) for item in logs[-12:]],
        "feishu_listener": startup.feishu_listener_status(config, workspace=workspace),
    }


def rename_project(workspace: Path, name: str, new_name: str) -> dict[str, Any]:
    project = _project_path_by_name(workspace, name)
    if not project or not project.exists():
        raise ValueError("项目不存在")
    state = load_state(project)
    new_slug = slugify_project_name(new_name)
    target_name = _renamed_project_folder_name(project.name, new_slug)
    target = projects_root(workspace) / target_name
    if target.exists() and target.resolve() != project.resolve():
        raise ValueError(f"目标项目文件夹已存在：{target.name}")

    if target.resolve() != project.resolve():
        project.rename(target)
    else:
        target = project
    state["project_name"] = new_slug
    state["project_display_name"] = new_name
    state["project_folder"] = target.name
    (target / "logs").mkdir(parents=True, exist_ok=True)
    save_state(target, state)
    append_log(target, "rename_project", {"from": project.name, "to": target.name, "display_name": new_name})
    return {
        "status": "renamed",
        "name": target.name,
        "display_name": new_name,
        "path": str(target),
    }


def project_display_name(project: Path, state: dict[str, Any]) -> str:
    value = str(state.get("project_display_name") or state.get("project_title") or "").strip()
    if value:
        return value
    project_name = str(state.get("project_name") or "").strip()
    if project_name:
        return project_name
    return _strip_project_date_prefix(project.name)


def _iter_project_roots(root: Path) -> list[Path]:
    return [path.parent for path in root.rglob("project_state.json")]


STAGE_LABELS = {
    "created": "刚创建",
    "strategy_ready": "创作方案已生成",
    "lyrics_candidates_ready": "歌词候选已生成",
    "lyrics_review_ready": "等待歌词审核",
    "lyrics_final_ready": "歌词已定稿",
    "suno_prompt_ready": "等待 Suno 制作包审核",
    "suno_browser_task_ready": "等待 Suno 网页生成",
    "suno_browser_needs_attention": "Suno 网页需处理",
    "suno_generation_submitted": "Suno 生成中",
    "suno_results_ready": "Suno 音频已返回",
    "suno_ranked": "等待成品听审",
    "suno_waiting_for_audio": "等待音频文件",
    "suno_final_approved": "成品已定稿",
    "invalid_state": "项目状态异常",
}


STAGE_PROGRESS = {
    "created": "1/7 需求",
    "strategy_ready": "2/7 方案",
    "lyrics_candidates_ready": "3/7 歌词",
    "lyrics_review_ready": "3/7 审歌词",
    "lyrics_final_ready": "4/7 定稿歌词",
    "suno_prompt_ready": "5/7 审制作包",
    "suno_browser_task_ready": "6/7 出歌",
    "suno_browser_needs_attention": "6/7 出歌",
    "suno_generation_submitted": "6/7 出歌中",
    "suno_results_ready": "6/7 音频返回",
    "suno_ranked": "7/7 听审",
    "suno_waiting_for_audio": "6/7 等音频",
    "suno_final_approved": "完成",
}


WORKFLOW_STEP_DEFS = [
    {"key": "brief", "label": "需求", "stages": {"created"}},
    {"key": "strategy", "label": "方案", "stages": {"strategy_ready"}},
    {"key": "lyrics", "label": "歌词", "stages": {"lyrics_candidates_ready", "lyrics_review_ready", "lyrics_final_ready"}},
    {"key": "suno_prompt", "label": "制作包", "stages": {"suno_prompt_ready"}},
    {
        "key": "suno_generate",
        "label": "出歌",
        "stages": {
            "suno_browser_task_ready",
            "suno_browser_needs_attention",
            "suno_generation_submitted",
            "suno_results_ready",
            "suno_waiting_for_audio",
        },
    },
    {"key": "audio_review", "label": "听审", "stages": {"suno_ranked"}},
    {"key": "final", "label": "定稿", "stages": {"suno_final_approved"}},
]


CURRENT_TASKS = {
    "created": "先生成创作方案，明确主题、结构和编曲方向。",
    "strategy_ready": "进入歌词创作，生成多个候选版本。",
    "lyrics_candidates_ready": "整理候选歌词，形成制作人可审核的版本。",
    "lyrics_review_ready": "请在审核工作台选择歌词版本，或填写修改意见。",
    "lyrics_final_ready": "歌词已定稿，可以生成 Suno 制作包。",
    "suno_prompt_ready": "请审核 Suno 制作包，确认提示词、标签和歌词排版。",
    "suno_browser_task_ready": "请确认 Suno 网页已打开、已登录、已完成验证，然后执行网页自动化。",
    "suno_browser_needs_attention": "Suno 网页自动化需要处理，通常是登录、验证或页面状态问题。",
    "suno_generation_submitted": "Suno 已提交生成，等待音频返回。",
    "suno_results_ready": "音频已返回，请下载全部候选并生成听审材料。",
    "suno_waiting_for_audio": "还没有可用音频，请继续等待、重新抓取或修复音频状态。",
    "suno_ranked": "请在审核工作台逐首试听，选择最终版本或提交重生成意见。",
    "suno_final_approved": "项目已完成定稿，可以归档或继续复盘制作习惯。",
}


def stage_label(stage: str) -> str:
    return STAGE_LABELS.get(stage or "", stage or "未开始")


def progress_label(stage: str) -> str:
    return STAGE_PROGRESS.get(stage or "", "未开始")


def workflow_steps(stage: str) -> list[dict[str, Any]]:
    current_index = _workflow_step_index(stage)
    rows = []
    for index, item in enumerate(WORKFLOW_STEP_DEFS):
        if current_index < 0:
            status = "upcoming"
        elif index < current_index:
            status = "done"
        elif index == current_index:
            status = "current"
        else:
            status = "upcoming"
        rows.append({"key": item["key"], "label": item["label"], "status": status})
    return rows


def current_task(stage: str) -> str:
    return CURRENT_TASKS.get(stage or "", "选择项目后，系统会提示当前最适合执行的下一步。")


def _workflow_step_index(stage: str) -> int:
    for index, item in enumerate(WORKFLOW_STEP_DEFS):
        if stage in item["stages"]:
            return index
    return -1


def project_kind(project: Path, state: dict[str, Any]) -> str:
    if isinstance(state.get("branch"), dict) and state["branch"].get("is_branch"):
        return "分支项目"
    text = " ".join(
        [
            project.name,
            str(state.get("project_name") or ""),
            str(state.get("project_display_name") or ""),
            str(state.get("project_title") or ""),
        ]
    ).lower()
    markers = ("console", "encoding", "probe", "regression", "flow_test", "test_", "demo")
    return "测试项目" if any(marker in text for marker in markers) else "正式项目"


def workflow_steps_for_state(state: dict[str, Any]) -> list[dict[str, Any]]:
    options = {item["branch_point"] for item in branch_options(state)}
    rows = workflow_steps(str(state.get("stage", "")))
    step_to_branch = {
        "brief": "brief",
        "strategy": "strategy",
        "lyrics": "lyrics",
        "suno_prompt": "suno_prompt",
        "suno_generate": "suno_generate",
        "audio_review": "audio_review",
        "final": "final",
    }
    for row in rows:
        point = step_to_branch.get(str(row.get("key") or ""))
        row["branch_point"] = point or ""
        row["can_branch"] = bool(point and point in options)
    return rows


def branch_options(state: dict[str, Any]) -> list[dict[str, Any]]:
    suno = state.get("suno", {}) if isinstance(state.get("suno"), dict) else {}
    lyrics = state.get("lyrics", {}) if isinstance(state.get("lyrics"), dict) else {}
    strategy = state.get("strategy", {}) if isinstance(state.get("strategy"), dict) else {}
    options = [{"branch_point": "brief", "label": "需求"}]
    if strategy.get("text"):
        options.append({"branch_point": "strategy", "label": "方案"})
    if lyrics.get("final"):
        options.append({"branch_point": "lyrics", "label": "歌词定稿"})
    if suno.get("prompt_package"):
        options.append({"branch_point": "suno_prompt", "label": "Suno 制作包"})
        options.append({"branch_point": "suno_generate", "label": "出歌"})
    if suno.get("candidates") or suno.get("downloads") or suno.get("latest_report"):
        options.append({"branch_point": "audio_review", "label": "成品听审"})
    if suno.get("final_selection"):
        options.append({"branch_point": "final", "label": "最终定稿"})
    return options


def build_project_tree(project: Path, max_depth: int = 3, max_items: int = 140) -> dict[str, Any]:
    counter = {"count": 0}

    def walk(path: Path, depth: int) -> list[dict[str, Any]]:
        if depth > max_depth or counter["count"] >= max_items:
            return []
        try:
            children = sorted(path.iterdir(), key=lambda item: (item.is_file(), item.name.lower()))
        except OSError:
            return []
        rows: list[dict[str, Any]] = []
        for child in children:
            if child.name in {"__pycache__"} or child.name.endswith(".tmp"):
                continue
            counter["count"] += 1
            if counter["count"] > max_items:
                break
            item = {
                "name": child.name,
                "path": str(child),
                "type": "folder" if child.is_dir() else "file",
                "size": child.stat().st_size if child.is_file() else 0,
                "children": [],
            }
            if child.is_dir():
                item["children"] = walk(child, depth + 1)
            rows.append(item)
        return rows

    return {"name": project.name, "path": str(project), "type": "folder", "children": walk(project, 1)}


def _renamed_project_folder_name(current_name: str, new_slug: str) -> str:
    if len(current_name) >= 9 and current_name[:8].isdigit() and current_name[8] == "_":
        return f"{current_name[:8]}_{new_slug}"
    return new_slug


def _strip_project_date_prefix(name: str) -> str:
    if len(name) >= 9 and name[:8].isdigit() and name[8] == "_":
        return name[9:]
    return name


def get_producer_library_status(workspace: Path) -> dict[str, Any]:
    root = ensure_producer_library(workspace)
    context = build_producer_context(workspace)
    path_config = library_paths_status(workspace)
    audio_profile = root / "audio_style_profile.md"
    profile = root / "producer_style_profile.md"
    learning_profile = root / "learning_profile.md"
    learning_memory = root / "learning" / "producer_learning_memory.json"
    learning_record_count = 0
    if learning_memory.exists():
        try:
            data = json.loads(learning_memory.read_text(encoding="utf-8"))
            records = data.get("records", []) if isinstance(data, dict) else []
            learning_record_count = len(records) if isinstance(records, list) else 0
        except Exception:
            learning_record_count = 0
    return {
        "path": str(root),
        "primary_path": str(root),
        "default_path": path_config.get("default_path", ""),
        "path_config": path_config,
        "sources": context.get("sources", []),
        "source_count": len([item for item in context.get("sources", []) if item.get("enabled") and item.get("exists")]),
        "missing_sources": [
            item for item in path_config.get("sources", []) if item.get("enabled") and not item.get("exists")
        ],
        "file_count": context["file_count"],
        "audio_profile_exists": audio_profile.exists(),
        "profile_exists": profile.exists(),
        "learning_profile_exists": learning_profile.exists(),
        "learning_record_count": learning_record_count,
        "audio_profile": str(audio_profile),
        "profile": str(profile),
        "learning_profile": str(learning_profile),
        "learning_memory": str(learning_memory),
        "summary_preview": context["summary"][:1200],
    }


def get_producer_learning_center(workspace: Path) -> dict[str, Any]:
    root = ensure_producer_library(workspace)
    memory = load_learning_memory(workspace)
    records = [item for item in memory.get("records", []) if isinstance(item, dict)]
    summary = memory.get("summary", {}) if isinstance(memory.get("summary"), dict) else {}
    profile_path = learning_profile_path(workspace)
    memory_path = learning_memory_path(workspace)
    profile_preview = _read_text_preview(profile_path, 1600)
    latest_records = list(reversed(records[-8:]))
    sources = []
    for record in latest_records:
        positives = record.get("positive_feedback", []) if isinstance(record.get("positive_feedback"), list) else []
        revisions = record.get("revision_feedback", []) if isinstance(record.get("revision_feedback"), list) else []
        sources.append(
            {
                "project": str(record.get("project") or ""),
                "title": str(record.get("title") or ""),
                "archive_path": str(record.get("archive_path") or ""),
                "selected_titles": [str(item) for item in record.get("selected_titles", []) if str(item).strip()]
                if isinstance(record.get("selected_titles"), list)
                else [],
                "positive_feedback": [str(item) for item in positives[:4]],
                "revision_feedback": [str(item) for item in revisions[:4]],
                "ratings": record.get("ratings", {}) if isinstance(record.get("ratings"), dict) else {},
                "suno_tags": [str(item) for item in record.get("suno_tags", [])[:8]]
                if isinstance(record.get("suno_tags"), list)
                else [],
            }
        )
    return {
        "status": "ready" if records else "empty",
        "library_path": str(root),
        "memory_path": str(memory_path),
        "profile_path": str(profile_path),
        "memory_exists": memory_path.exists(),
        "profile_exists": profile_path.exists(),
        "record_count": len(records),
        "updated_at": str(memory.get("updated_at") or summary.get("updated_at") or ""),
        "positive_preferences": _learning_counter_items(summary.get("positive_preference_terms", [])),
        "revision_preferences": _learning_counter_items(summary.get("revision_preference_terms", [])),
        "suno_tags": _learning_counter_items(summary.get("frequent_suno_tags", [])),
        "style_terms": _learning_counter_items(summary.get("frequent_style_terms", [])),
        "average_ratings": summary.get("average_ratings", {}) if isinstance(summary.get("average_ratings"), dict) else {},
        "recent_projects": summary.get("recent_projects", []) if isinstance(summary.get("recent_projects"), list) else [],
        "sources": sources,
        "profile_preview": profile_preview,
        "explanation": "只学习已定稿并通过学习样本审核的项目；不学习未归档候选，不保存 API Key 或本机凭证。",
    }


def _learning_counter_items(items: Any, limit: int = 12) -> list[dict[str, Any]]:
    if not isinstance(items, list):
        return []
    rows: list[dict[str, Any]] = []
    for item in items[:limit]:
        if isinstance(item, (list, tuple)) and item:
            count = 1
            if len(item) > 1:
                count = int(item[1]) if str(item[1]).isdigit() else item[1]
            rows.append({"label": str(item[0]), "count": count})
        elif isinstance(item, dict):
            rows.append({"label": str(item.get("label") or item.get("term") or ""), "count": item.get("count", 1)})
        elif str(item).strip():
            rows.append({"label": str(item), "count": 1})
    return [item for item in rows if item["label"]]


def _read_text_preview(path: Path, limit: int) -> str:
    if not path.exists() or not path.is_file():
        return ""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return text[:limit].strip()


def get_feishu_connection_status(workspace: Path, project_name: str = "") -> dict[str, Any]:
    config = load_config(workspace)
    listener = startup.feishu_listener_status(config, workspace=workspace)
    runtime = _feishu_listener_runtime_status(workspace)
    health = _feishu_listener_health(listener, runtime)
    project = _project_path_by_name(workspace, project_name) if project_name else None
    recent_event = _recent_feishu_listener_event(project) if project else {}
    return _sanitize_timeline_value(
        {
            "listener": listener,
            "runtime": runtime,
            "health": health,
            "project": {
                "selected": bool(project),
                "name": project.name if project else "",
                "message": "已选择项目，可启动监听。" if project else "先选择一个项目，再启动飞书监听。",
            },
            "can_start": bool(listener.get("ready") and project),
            "recent_event": recent_event,
            "recent_message_label": recent_event.get("label") or "最近收到消息：暂无",
            "next_action": health.get("next_action") or listener.get("next_action") or "",
        }
    )


def start_feishu_listener_background(workspace: Path, project_name: str) -> dict[str, Any]:
    status = startup.feishu_listener_status(load_config(workspace), workspace=workspace)
    if not status.get("ready"):
        return {
            "status": "not_ready",
            "message": status.get("next_action") or "飞书监听尚未就绪。",
            "missing_count": len(status.get("missing", []) or []),
            "project": "__workspace__",
        }
    project = _project_path_by_name(workspace, project_name) if project_name else None
    scope_project_name = "__workspace__"
    key = f"{workspace.resolve()}::{scope_project_name}"
    with _FEISHU_POLLERS_LOCK:
        existing = _FEISHU_POLLERS.get(key)
        if existing and existing.get("thread") and existing["thread"].is_alive():
            return {
                "status": "already_running",
                "message": "飞书监听已在 App 后端运行。",
                "project": scope_project_name,
                "runtime": _sanitize_timeline_value(existing.get("runtime") or {}),
            }
        stop_event = threading.Event()
        runtime = {
            "status": "running",
            "mode": "app_polling",
            "scope": "workspace",
            "project": scope_project_name,
            "started_from_project": project.name if project else "",
            "started_at": datetime.now().isoformat(timespec="seconds"),
            "poll_interval_seconds": 5,
            "processed_count": 0,
            "last_poll_at": "",
            "last_result": {},
        }

        def poller() -> None:
            _append_workspace_listener_log(workspace, "feishu_listener_started", {"mode": "app_polling", "scope": "workspace", "poll_interval_seconds": 5})
            while not stop_event.is_set():
                try:
                    result = workflow.sync_feishu_workspace(workspace, limit=20)
                    runtime["last_poll_at"] = datetime.now().isoformat(timespec="seconds")
                    runtime["last_success_at"] = runtime["last_poll_at"]
                    runtime["last_result"] = _sanitize_timeline_value(result)
                    runtime["processed_count"] = int(runtime.get("processed_count") or 0) + len(result.get("processed", []) or [])
                    runtime["status"] = "running"
                    _feishu_listener_runtime_path(workspace).write_text(
                        json.dumps(runtime, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8",
                    )
                except Exception as exc:
                    runtime["status"] = "error"
                    runtime["last_error_at"] = datetime.now().isoformat(timespec="seconds")
                    runtime["last_error_count"] = int(runtime.get("last_error_count") or 0) + 1
                    runtime["last_error"] = {"type": type(exc).__name__, "message": str(exc)}
                    _append_workspace_listener_log(workspace, "feishu_polling_listener_error", runtime["last_error"])
                    _feishu_listener_runtime_path(workspace).write_text(
                        json.dumps(runtime, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8",
                    )
                stop_event.wait(float(runtime["poll_interval_seconds"]))

        thread = threading.Thread(target=poller, name="feishu-poller-workspace", daemon=True)
        _FEISHU_POLLERS[key] = {"thread": thread, "stop_event": stop_event, "runtime": runtime}
        thread.start()
    runtime = {
        "status": "running",
        "mode": "app_polling",
        "scope": "workspace",
        "project": scope_project_name,
        "started_from_project": project.name if project else "",
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "poll_interval_seconds": 5,
        "last_success_at": "",
        "last_error_at": "",
    }
    _feishu_listener_runtime_path(workspace).write_text(json.dumps(runtime, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "status": "started",
        "message": "飞书监听已在 App 后端启动，会自动轮询飞书回复，并按推送内容自动识别项目。",
        "project": scope_project_name,
        "runtime": runtime,
    }


def _append_workspace_listener_log(workspace: Path, event: str, payload: dict[str, Any]) -> None:
    path = workspace / "logs"
    path.mkdir(parents=True, exist_ok=True)
    with (path / "feishu_listener.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"time": datetime.now().isoformat(timespec="seconds"), "event": event, "payload": payload}, ensure_ascii=False) + "\n")


def _feishu_listener_command(workspace: Path, project_name: str) -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, "--workspace", str(workspace), "listen-feishu", project_name]
    return [sys.executable, "-m", "ai_music_workflow", "--workspace", str(workspace), "listen-feishu", project_name]


def _feishu_listener_runtime_path(workspace: Path) -> Path:
    return workspace / ".ai_music_workflow_feishu_listener_status.json"


def _feishu_listener_runtime_status(workspace: Path) -> dict[str, Any]:
    path = _feishu_listener_runtime_path(workspace)
    if not path.exists():
        return {"status": "not_started", "label": "未启动", "path": str(path)}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"status": "unknown", "label": "状态文件不可读", "path": str(path)}
    if data.get("mode") == "app_polling":
        status = str(data.get("status") or "")
        running = status == "running"
        return {
            "status": "running" if running else (status or "unknown"),
            "label": "运行中" if running else "已停止/需重启",
            "mode": data.get("mode", ""),
            "scope": data.get("scope", ""),
            "project": data.get("project", ""),
            "started_at": data.get("started_at", ""),
            "last_poll_at": data.get("last_poll_at", ""),
            "last_success_at": data.get("last_success_at", ""),
            "last_error_at": data.get("last_error_at", ""),
            "last_error": data.get("last_error", {}),
            "last_error_count": data.get("last_error_count", 0),
            "last_result": data.get("last_result", {}),
            "processed_count": data.get("processed_count", 0),
            "path": str(path),
        }
    pid = data.get("pid")
    running = _pid_is_running(pid)
    return {
        "status": "running" if running else "stopped",
        "label": "运行中" if running else "已停止/需重启",
        "pid": pid,
        "project": data.get("project", ""),
        "started_at": data.get("started_at", ""),
        "path": str(path),
    }


def _feishu_listener_health(listener: dict[str, Any], runtime: dict[str, Any]) -> dict[str, Any]:
    if not listener.get("enabled"):
        return {
            "state": "disabled",
            "tone": "idle",
            "label": "未启用",
            "summary": "飞书移动审核未启用；App 内审核仍可正常使用。",
            "next_action": "如需手机端审核，请在飞书设置里启用并完成配置。",
            "last_poll_at": runtime.get("last_poll_at", ""),
            "last_success_at": runtime.get("last_success_at", ""),
            "last_error_at": runtime.get("last_error_at", ""),
        }
    if not listener.get("ready"):
        missing = "、".join(listener.get("missing_labels") or listener.get("missing") or [])
        return {
            "state": "needs_setup",
            "tone": "blocked",
            "label": "缺少配置",
            "summary": f"飞书监听还不能启动，缺少：{missing or '必要配置'}。",
            "next_action": listener.get("next_action") or "补齐飞书配置后重新检查。",
            "last_poll_at": runtime.get("last_poll_at", ""),
            "last_success_at": runtime.get("last_success_at", ""),
            "last_error_at": runtime.get("last_error_at", ""),
        }
    runtime_status = str(runtime.get("status") or "")
    last_poll_at = str(runtime.get("last_poll_at") or "")
    last_success_at = str(runtime.get("last_success_at") or last_poll_at)
    last_error_at = str(runtime.get("last_error_at") or "")
    last_error = runtime.get("last_error") if isinstance(runtime.get("last_error"), dict) else {}
    base = {
        "last_poll_at": last_poll_at,
        "last_success_at": last_success_at,
        "last_error_at": last_error_at,
        "last_error_type": str(last_error.get("type") or ""),
        "last_error_message": _human_feishu_error_message(str(last_error.get("message") or "")),
        "processed_count": runtime.get("processed_count", 0),
        "poll_interval_seconds": runtime.get("poll_interval_seconds", ""),
    }
    if runtime_status in {"not_started", "stopped", "unknown"}:
        return {
            **base,
            "state": "stopped",
            "tone": "blocked" if runtime_status == "unknown" else "waiting",
            "label": "监听已停止",
            "summary": "当前没有可确认正在运行的飞书监听。",
            "next_action": "点击“启动飞书监听”；如果仍失败，再检查飞书配置和网络。",
        }
    if runtime_status == "error":
        return {
            **base,
            "state": "network_fluctuation",
            "tone": "waiting",
            "label": "临时网络波动",
            "summary": base["last_error_message"] or "飞书接口刚刚返回异常，监听器会在下一轮自动重试。",
            "next_action": "先继续观察下一轮轮询；如果持续超过一分钟，再点击“启动飞书监听”。",
        }
    if last_error_at:
        recovered = bool(last_success_at and _iso_sort_key(last_success_at) >= _iso_sort_key(last_error_at))
        return {
            **base,
            "state": "network_fluctuation",
            "tone": "waiting",
            "label": "临时网络波动",
            "summary": "飞书接口最近有过临时网络波动，监听已恢复轮询。" if recovered else "飞书接口最近有过临时网络波动，正在等待下一轮重试。",
            "next_action": "继续观察即可；如果后续不再收到回复，再点击“刷新状态”或“启动飞书监听”。",
        }
    if last_poll_at:
        return {
            **base,
            "state": "healthy",
            "tone": "ready",
            "label": "正常轮询中",
            "summary": "飞书监听正在后台轮询，可实时接收移动端审核和项目沟通回复。",
            "next_action": "无需操作；进入审核阶段后，制作人可直接在飞书回复。",
        }
    return {
        **base,
        "state": "starting",
        "tone": "waiting",
        "label": "监听启动中",
        "summary": "飞书监听已启动，正在等待第一次轮询结果。",
        "next_action": "稍等几秒后刷新状态。",
    }


def _human_feishu_error_message(message: str) -> str:
    if not message:
        return ""
    lowered = message.lower()
    if "502" in lowered or "bad gateway" in lowered:
        return "飞书接口刚才返回 502 网关错误，通常是临时服务波动。"
    if "10054" in lowered or "connection reset" in lowered or "远程" in message:
        return "飞书连接刚才被远端关闭，通常会在下一轮自动重试。"
    if "timeout" in lowered or "timed out" in lowered or "超时" in message:
        return "飞书接口刚才连接超时，通常和网络或临时服务波动有关。"
    return message[:220]


def _iso_sort_key(value: str) -> str:
    try:
        return datetime.fromisoformat(value).isoformat()
    except ValueError:
        return value


def _pid_is_running(pid: Any) -> bool:
    try:
        pid_int = int(pid)
    except (TypeError, ValueError):
        return False
    if pid_int <= 0:
        return False
    try:
        os.kill(pid_int, 0)
        return True
    except OSError:
        return False


def _recent_feishu_listener_event(project: Path | None) -> dict[str, Any]:
    if not project:
        return {}
    for item in reversed(read_recent_logs(project, limit=80)):
        event = str(item.get("event") or "")
        if event.startswith("feishu_") or event in {"sync_feishu_review", "sync_feishu_review_skipped"}:
            return {
                "event": event,
                "label": EVENT_LABELS.get(event, event),
                "time": str(item.get("time") or ""),
                "payload": _sanitize_timeline_value(item.get("payload", {})),
            }
    return {}


def get_setup_status(workspace: Path) -> dict[str, Any]:
    config = load_config(workspace)
    models = workflow.check_models(workspace)
    model_health = workflow.model_health_summary(workspace)
    real_active_models = [item for item in models if item.get("active") and item.get("name") != "mock"]
    active_models = [item for item in models if item.get("active")]
    feishu = startup.feishu_listener_status(config, workspace=workspace)
    audio_status = workflow.check_audio_tools()
    library = get_producer_library_status(workspace)
    learning_center = get_producer_learning_center(workspace)
    backup = workflow.backup_status(workspace)
    desktop_app = workflow.desktop_app_readiness(workspace)
    desktop_workspace = workflow.desktop_workspace_selection_status(workspace)
    suno_status = suno_browser_status(workspace)
    local_qa = _playwright_dependency_status(workspace)
    report_status = workflow.report_maintenance_status(workspace)
    maintenance = get_maintenance_status(
        workspace,
        local_qa=local_qa,
        desktop_app=desktop_app,
        desktop_workspace=desktop_workspace,
        report_status=report_status,
    )
    chrome_ready = bool(suno_status["chrome_ready"])
    audio_tools = audio_status.get("tools", {}) if isinstance(audio_status.get("tools"), dict) else {}
    deep_audio_ready = bool(audio_tools.get("demucs", {}).get("available") or audio_status.get("ready_for_deep_separation"))
    feishu_runtime = _feishu_listener_runtime_status(workspace)
    feishu_health = _feishu_listener_health(feishu, feishu_runtime)
    feishu = {**feishu, "runtime": feishu_runtime, "health": feishu_health}

    sections = [
        {
            "key": "models",
            "title": "模型",
            "status": "ready" if real_active_models else ("waiting" if active_models else "blocked"),
            "label": f"{len(real_active_models)} 个真实模型可用" if real_active_models else ("仅演示模型可用" if active_models else "未配置"),
            "summary": "用于生成方案、歌词、Suno 制作包和制作人对话。",
            "action": "loadModels",
        },
        {
            "key": "feishu",
            "title": "飞书",
            "status": str(feishu_health.get("tone") or ("ready" if feishu.get("ready") else ("waiting" if feishu.get("enabled") else "idle"))),
            "label": str(feishu_health.get("label") or feishu.get("status_text") or ("已配置" if feishu.get("ready") else "未启用")),
            "summary": str(feishu_health.get("summary") or feishu.get("next_action") or "用于飞书移动审核、听审反馈和项目沟通；App 内审核仍可独立使用。"),
            "action": "showFeishuGuide",
            "extra": "缺少：" + "、".join(feishu.get("missing_labels", [])) if feishu.get("missing_labels") else "",
        },
        {
            "key": "suno",
            "title": "Suno",
            "status": "ready" if chrome_ready else "waiting",
            "label": "Suno 页面已打开" if suno_status.get("suno_tab_open") else ("Chrome 已准备，按需打开 Suno" if chrome_ready else "需要出歌时再打开"),
            "summary": "只有进入 Suno 出歌前才需要打开专用 Chrome；请完成 Suno 登录和首次验证后再执行网页自动化。",
            "action": "openSunoBrowser",
        },
        {
            "key": "audio",
            "title": "音频工具",
            "status": "ready" if audio_status.get("ready_for_wav") else "blocked",
            "label": "基础分析可用" if audio_status.get("ready_for_wav") else "未就绪",
            "summary": "用于读取音频、分析制作人风格；深度分轨是可选能力。",
            "action": "loadAudioTools",
            "extra": "深度分轨可用" if deep_audio_ready else "深度分轨未启用",
        },
        {
            "key": "library",
            "title": "风格库",
            "status": "ready" if library.get("profile_exists") else ("waiting" if library.get("file_count") else "idle"),
            "label": "已有制作人画像" if library.get("profile_exists") else (f"{library.get('file_count', 0)} 个素材" if library.get("file_count") else "暂无素材"),
            "summary": "用于学习制作人历史作品、复盘和音频风格。",
            "action": "loadLibrary",
            "path": library.get("path", ""),
        },
        {
            "key": "backup",
            "title": "备份",
            "status": "ready" if backup.get("latest") else "waiting",
            "label": "已有迁移包" if backup.get("latest") else "建议生成",
            "summary": "用于换电脑、版本升级或回溯；迁移包不会包含 API Key、本机凭证或 Chrome 缓存。",
            "action": "exportBackup",
            "path": backup.get("path", ""),
        },
        {
            "key": "desktop_app",
            "title": "桌面 App",
            "status": "ready" if desktop_app.get("ready") else "waiting",
            "label": "可准备封装" if desktop_app.get("ready") else "需检查",
            "summary": "封装前检查源码入口、依赖、配置模板、工作区选择和敏感文件排除边界。",
            "action": "checkDesktopApp",
            "path": desktop_app.get("manifest_path", ""),
        },
        {
            "key": "maintenance",
            "title": "维护与诊断",
            "status": "ready" if local_qa.get("screenshot_check_ready") and desktop_app.get("ready") else "waiting",
            "label": "诊断工具可用" if local_qa.get("screenshot_check_ready") else "截图巡检需安装",
            "summary": "高级维护入口，用于界面截图巡检、封装检查和发布前安全检查；日常创作不需要频繁使用。",
            "action": "showMaintenanceGuide",
            "extra": local_qa.get("install_hint", "") or "截图巡检、封装检查和安全扫描可用",
        },
    ]
    checklist = [
        {"label": "配置至少一个真实模型", "done": bool(real_active_models), "action": "loadModels"},
        {"label": "确认飞书配置，或决定只使用 App 内审核", "done": bool(feishu.get("ready") or not feishu.get("enabled")), "action": "showFeishuGuide"},
        {"label": "需要出歌时打开 Suno 专用 Chrome 并完成登录验证", "done": chrome_ready, "action": "openSunoBrowser"},
        {"label": "建立制作人风格库，放入历史作品或复盘", "done": bool(library.get("file_count") or library.get("profile_exists")), "action": "loadLibrary"},
        {"label": "创建第一个项目", "done": bool(list_projects(workspace)), "action": "focusCreateProject"},
    ]
    onboarding_steps = [
        {
            "key": "models",
            "label": "接入创作模型",
            "detail": "用于生成方案、歌词、Suno 制作包和制作人对话；凭证只保存在本机。",
            "done": bool(real_active_models),
            "action": "loadModels",
        },
        {
            "key": "feishu",
            "label": "选择审核方式",
            "detail": "可配置飞书提醒，也可以只使用 App 内审核工作台。",
            "done": bool(feishu.get("ready") or not feishu.get("enabled")),
            "action": "showFeishuGuide",
        },
        {
            "key": "suno",
            "label": "准备 Suno 浏览器",
            "detail": "需要出歌前打开专用 Chrome，登录 Suno 并完成首次验证。",
            "done": chrome_ready,
            "action": "openSunoBrowser",
        },
        {
            "key": "library",
            "label": "建立风格库",
            "detail": "放入已完成作品和复盘，让后续输出逐步贴近制作人偏好。",
            "done": bool(library.get("file_count") or library.get("profile_exists")),
            "action": "loadLibrary",
        },
        {
            "key": "backup",
            "label": "生成安全备份",
            "detail": "迁移包只包含项目和风格库，不包含本机凭证、原始配置或浏览器缓存。",
            "done": bool(backup.get("latest")),
            "action": "exportBackup",
        },
        {
            "key": "project",
            "label": "创建第一个项目",
            "detail": "从左侧新建项目开始，后续流程会按阶段推荐下一步。",
            "done": bool(list_projects(workspace)),
            "action": "focusCreateProject",
        },
    ]
    return {
        "overall": "ready" if all(item["done"] for item in checklist[:3]) else "setup_needed",
        "sections": sections,
        "checklist": checklist,
        "onboarding": {
            "title": "开工向导",
            "summary": "第一次使用时按这里走一遍；完成后可收起，后续只看制作人任务台。",
            "steps": onboarding_steps,
            "complete_count": sum(1 for item in onboarding_steps if item["done"]),
            "total_count": len(onboarding_steps),
            "complete": all(item["done"] for item in onboarding_steps),
        },
        "models": {
            "active_count": len(active_models),
            "real_active_count": len(real_active_models),
            "health": model_health,
            "config_guides": get_model_config_guides(workspace),
            "model_state": get_model_state(workspace),
            "rows": models,
        },
        "feishu": feishu,
        "audio": audio_status,
        "library": library,
        "learning_center": learning_center,
        "backup": backup,
        "desktop_app": {**desktop_app, "workspace_selection": desktop_workspace},
        "local_qa": local_qa,
        "maintenance": maintenance,
        "suno": suno_status,
    }


def get_maintenance_status(
    workspace: Path,
    *,
    local_qa: dict[str, Any] | None = None,
    desktop_app: dict[str, Any] | None = None,
    desktop_workspace: dict[str, Any] | None = None,
    report_status: dict[str, Any] | None = None,
) -> dict[str, Any]:
    local_qa = local_qa if local_qa is not None else _playwright_dependency_status(workspace)
    desktop_app = desktop_app if desktop_app is not None else workflow.desktop_app_readiness(workspace)
    desktop_workspace = desktop_workspace if desktop_workspace is not None else workflow.desktop_workspace_selection_status(workspace)
    report_status = report_status if report_status is not None else workflow.report_maintenance_status(workspace)
    return {
        "status": "ready" if local_qa.get("screenshot_check_ready") and desktop_app.get("ready") else "waiting",
        "label": "诊断工具可用" if local_qa.get("screenshot_check_ready") else "截图巡检需安装",
        "local_qa": local_qa,
        "desktop_app": {**desktop_app, "workspace_selection": desktop_workspace},
        "reports": report_status,
        "release_safety": {"available": True, "action": "releaseSafetyCheck"},
    }


def _is_port_open(host: str, port: int, timeout: float = 0.2) -> bool:
    try:
        import socket

        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def suno_browser_status(workspace: Path) -> dict[str, Any]:
    chrome_ready = _is_port_open("127.0.0.1", SUNO_CHROME_DEBUG_PORT, timeout=0.2)
    tabs = _chrome_debug_tabs() if chrome_ready else []
    suno_tabs = [tab for tab in tabs if "suno.com" in str(tab.get("url", "")).lower()]
    create_tabs = [
        tab
        for tab in suno_tabs
        if "/create" in str(tab.get("url", "")).lower() or "/song" in str(tab.get("url", "")).lower()
    ]
    return {
        "chrome_debug_port": SUNO_CHROME_DEBUG_PORT,
        "chrome_ready": chrome_ready,
        "suno_tab_open": bool(suno_tabs),
        "suno_create_ready": bool(create_tabs),
        "tab_count": len(tabs),
        "suno_tabs": [{"title": tab.get("title", ""), "url": tab.get("url", "")} for tab in suno_tabs[:5]],
        "profile_dir": str((workspace / SUNO_CHROME_PROFILE_DIR).resolve()),
        "create_url": SUNO_CREATE_URL,
    }


def open_suno_dedicated_browser(workspace: Path) -> dict[str, Any]:
    profile_dir = (workspace / SUNO_CHROME_PROFILE_DIR).resolve()
    workspace = workspace.resolve()
    try:
        profile_dir.relative_to(workspace)
    except ValueError as exc:
        raise ValueError("Suno Chrome 资料目录必须位于工作区内") from exc
    profile_dir.mkdir(parents=True, exist_ok=True)
    if _is_port_open("127.0.0.1", SUNO_CHROME_DEBUG_PORT, timeout=0.2):
        opened = _open_chrome_debug_url(SUNO_CREATE_URL)
        return {
            "status": "opened_existing_debug_chrome" if opened else "debug_chrome_already_running",
            "url": SUNO_CREATE_URL,
            "profile_dir": str(profile_dir),
            "chrome_debug_port": SUNO_CHROME_DEBUG_PORT,
            "next_steps": ["请在打开的 Suno 页面登录账号。", "如果出现首次验证，请手动完成。", "完成后回到工作台刷新准备状态。"],
        }
    chrome = find_chrome_executable()
    if not chrome:
        raise ValueError("找不到 Chrome。请安装 Google Chrome，或设置 CHROME_PATH 指向 chrome.exe。")
    args = [
        str(chrome),
        f"--remote-debugging-port={SUNO_CHROME_DEBUG_PORT}",
        f"--user-data-dir={profile_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        SUNO_CREATE_URL,
    ]
    subprocess.Popen(args, cwd=str(workspace))
    return {
        "status": "started",
        "chrome": str(chrome),
        "url": SUNO_CREATE_URL,
        "profile_dir": str(profile_dir),
        "chrome_debug_port": SUNO_CHROME_DEBUG_PORT,
        "next_steps": ["请在打开的 Suno 页面登录账号。", "如果出现首次验证，请手动完成。", "完成后回到工作台刷新准备状态。"],
    }


def find_chrome_executable() -> Path | None:
    env_path = os.environ.get("CHROME_PATH")
    candidates: list[Path] = []
    if env_path:
        candidates.append(Path(env_path))
    if os.name == "nt":
        for key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(key)
            if base:
                candidates.append(Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe")
        candidates.extend(
            [
                Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
                Path("C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"),
            ]
        )
    elif sys.platform == "darwin":
        candidates.append(Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"))
    else:
        for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
            found = shutil.which(name)
            if found:
                candidates.append(Path(found))
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def _chrome_debug_tabs() -> list[dict[str, Any]]:
    try:
        import urllib.request

        with urllib.request.urlopen(f"http://127.0.0.1:{SUNO_CHROME_DEBUG_PORT}/json/list", timeout=0.5) as response:
            data = json.loads(response.read().decode("utf-8", errors="replace"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _open_chrome_debug_url(url: str) -> bool:
    try:
        import urllib.parse
        import urllib.request

        endpoint = f"http://127.0.0.1:{SUNO_CHROME_DEBUG_PORT}/json/new?{urllib.parse.quote(url, safe='')}"
        request = urllib.request.Request(endpoint, method="PUT")
        with urllib.request.urlopen(request, timeout=0.8):
            return True
    except Exception:
        return False


def _playwright_dependency_status(workspace: Path) -> dict[str, Any]:
    _add_local_app_deps(workspace)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {
            "playwright_installed": False,
            "chromium_ready": False,
            "screenshot_check_ready": False,
            "install_hint": "需要安装：python -m pip install playwright；然后运行 python -m playwright install chromium。",
        }

    try:
        with sync_playwright() as playwright:
            chromium_path = Path(playwright.chromium.executable_path)
    except Exception as exc:
        message = str(exc)
        return {
            "playwright_installed": True,
            "chromium_ready": False,
            "screenshot_check_ready": False,
            "summary": f"Playwright 可导入，但 Chromium 路径检查失败：{message[:160]}",
            "install_hint": "需要运行：python -m playwright install chromium。",
        }
    if not chromium_path.exists():
        return {
            "playwright_installed": True,
            "chromium_ready": False,
            "screenshot_check_ready": False,
            "summary": "Playwright 已安装，但 Chromium 内核未安装。",
            "install_hint": "需要运行：python -m playwright install chromium。",
        }

    return {
        "playwright_installed": True,
        "chromium_ready": True,
        "screenshot_check_ready": True,
        "summary": "Playwright 和 Chromium 已就绪。",
        "install_hint": "",
    }


def get_model_routing(workspace: Path) -> dict[str, Any]:
    status = workflow.model_routing_status(workspace)
    status["config_path"] = str((workspace / "config.yaml").resolve())
    return status


def get_model_state(workspace: Path) -> dict[str, Any]:
    config = load_config(workspace)
    secrets = local_secrets_status(workspace)
    configured = config.get("models", {})
    if not isinstance(configured, dict):
        configured = {}
    rows = {item["name"]: item for item in workflow.check_models(workspace)}
    providers: list[dict[str, Any]] = []
    names = list(dict.fromkeys([*workflow.MODEL_SETUP_GUIDES.keys(), *configured.keys()]))
    for name in names:
        if name == "mock":
            continue
        guide = workflow.MODEL_SETUP_GUIDES.get(name, {})
        model_config = configured.get(name, {}) if isinstance(configured.get(name, {}), dict) else {}
        env_name = str(guide.get("env") or _default_model_key_env(name))
        row = rows.get(name, {})
        enabled = bool(model_config.get("enabled"))
        active = bool(row.get("active"))
        has_key = bool(row.get("has_key"))
        has_model = bool(str(row.get("model") or workflow.env_or_value(str(model_config.get("model") or ""))).strip())
        healthy = bool(row.get("healthy"))
        health_item = row.get("health", {}) if isinstance(row.get("health"), dict) else {}
        tested_at = str(row.get("last_tested_at") or health_item.get("tested_at") or "")
        connection_status, connection_class, connection_label = _model_connection_status(enabled, has_key, has_model, active)
        health_status, health_class, health_label = _model_health_status(active, healthy, tested_at)
        health_source, health_source_label = _model_health_source(active, tested_at)
        health_age_label = _model_health_age_label(tested_at)
        health_next = _model_health_next(active, health_status, health_age_label)
        status_class = connection_class
        status_text = connection_label
        detected_model = str(row.get("model") or workflow.env_or_value(str(model_config.get("model") or guide.get("model_default") or "")))
        detection_bits = [connection_label]
        if active:
            detection_bits.append("可用于生成")
        else:
            detection_bits.append("暂不可用于生成")
        detection_bits.append(health_label)
        if detected_model:
            detection_bits.append(detected_model)
        providers.append(
            {
                "name": name,
                "label": str(guide.get("label") or name),
                "known": name in workflow.MODEL_SETUP_GUIDES,
                "enabled": enabled,
                "has_key": has_key,
                "has_model": has_model,
                "active": active,
                "generation_ready": active,
                "healthy": healthy,
                "status_class": status_class,
                "status_text": status_text,
                "connection_status": connection_status,
                "connection_class": connection_class,
                "connection_label": connection_label,
                "health_status": health_status,
                "health_class": health_class,
                "health_label": health_label,
                "health_source": health_source,
                "health_source_label": health_source_label,
                "health_age_label": health_age_label,
                "health_action": "testSingleModel",
                "health_next": health_next,
                "detection_text": " · ".join(detection_bits),
                "model": detected_model,
                "base_url": str(row.get("base_url") or workflow.env_or_value(str(model_config.get("base_url") or MODEL_BASE_URL_DEFAULTS.get(name, "")))),
                "api_key_env": env_name,
                "model_default": str(guide.get("model_default") or model_config.get("model") or ""),
                "key_url": str(guide.get("key_url") or ""),
                "note": str(guide.get("note") or "自定义 OpenAI 兼容模型，适合接入第三方网关或私有模型服务。"),
                "last_tested_at": tested_at,
                "health_error": str(health_item.get("error") or ""),
                "health_error_type": str(health_item.get("error_type") or ""),
            }
        )
    panel_html = render_model_config_panel_html(providers)
    return {
        "providers": providers,
        "html": panel_html,
        "custom_template": {
            "name_hint": "例如 siliconflow / openrouter / my_studio_model",
            "api_key_env_hint": "系统会自动生成，例如 CUSTOM_SILICONFLOW_API_KEY",
            "base_url_hint": "填写兼容 OpenAI 的 chat/completions 地址",
            "model_hint": "填写服务商控制台里的模型 ID",
        },
        "health": workflow.model_health_summary(workspace),
        "config_path": str((workspace / "config.yaml").resolve()),
        "secrets_path": secrets["path"],
        "secrets_status": secrets,
    }


def get_model_config_guides(workspace: Path) -> dict[str, Any]:
    return get_model_state(workspace)


def _model_connection_status(enabled: bool, has_key: bool, has_model: bool, active: bool) -> tuple[str, str, str]:
    if active:
        return "connected", "ready", "已接入"
    if not enabled and (has_key or has_model):
        return "disabled", "idle", "未启用"
    if has_key and not has_model:
        return "missing_model", "waiting", "缺模型 ID"
    if has_model and not has_key:
        return "missing_key", "waiting", "缺 API Key"
    return "not_connected", "idle", "未接入"


def _model_health_status(active: bool, healthy: bool, tested_at: str) -> tuple[str, str, str]:
    if not active:
        return "not_ready", "idle", "待配置"
    if healthy:
        return "passed", "ready", "测试通过"
    if tested_at:
        return "failed", "blocked", "测试失败"
    return "untested", "waiting", "未测试"


def _model_health_source(active: bool, tested_at: str) -> tuple[str, str]:
    if tested_at:
        return "cached", "缓存结果"
    if active:
        return "untested", "尚未测试"
    return "not_ready", "配置未就绪"


def _model_health_age_label(tested_at: str) -> str:
    if not tested_at:
        return "还没有真实测试记录"
    return f"上次测试：{tested_at}"


def _model_health_next(active: bool, health_status: str, health_age_label: str) -> str:
    if not active:
        return "先补齐 API Key、模型 ID 和启用状态，再进行真实测试。"
    if health_status == "passed":
        return f"{health_age_label}；如需确认当前仍可用，可以一键重新检测。"
    if health_status == "failed":
        return f"{health_age_label}；测试失败不等于未接入，这是缓存失败记录，建议一键重新检测后再判断是否可用。"
    return "尚未真实测试，建议一键重新检测确认 Key、额度、Base URL 和模型 ID。"


def render_model_config_panel_html(providers: list[dict[str, Any]]) -> str:
    ready_cards = "\n".join(_render_model_config_card_html(item, "ready") for item in providers if item.get("active"))
    needs_config_cards = "\n".join(_render_model_config_card_html(item, "needs_config") for item in providers if not item.get("active"))
    custom = """
      <details class="model-card" data-model-group="custom" data-model-name="custom" data-search-text="自定义模型 openai compatible custom model 手动添加">
        <summary>
          <div class="model-card-head">
            <span>自定义模型 <span class="muted">(OpenAI 兼容)</span></span>
            <span class="status idle">手动添加</span>
          </div>
        </summary>
        <div class="model-form">
          <div class="muted">适合接入 OpenRouter、硅基流动、公司私有网关或任何兼容 OpenAI chat/completions 的服务。</div>
          <ol class="model-steps">
            <li>在服务商控制台创建 API Key。</li>
            <li>复制兼容 OpenAI 的 Chat Completions Base URL。</li>
            <li>填写模型 ID，例如服务商控制台显示的 model name。</li>
            <li>保存后点击“测试该模型”，成功后即可在创作流程中使用。</li>
          </ol>
          <div class="model-form-row">
            <div class="field"><label>模型名称</label><input id="custom_model_name" placeholder="例如 siliconflow / openrouter" /></div>
            <div class="field"><label>模型 ID</label><input id="custom_model_model" placeholder="例如 deepseek-ai/DeepSeek-V3" /></div>
          </div>
          <div class="field"><label>Base URL</label><input id="custom_model_base_url" placeholder="https://.../chat/completions" /></div>
          <div class="model-form-row">
            <div class="field"><label>API Key</label><input id="custom_model_api_key" type="password" placeholder="粘贴 API Key" /></div>
            <div class="field"><label>本机凭证名称（可选）</label><input id="custom_model_api_key_env" placeholder="留空自动生成" /></div>
          </div>
          <div class="actions">
            <span class="help-wrap"><button class="btn primary" onclick="saveCustomModelConfig()">添加自定义模型</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">新增一个 OpenAI 兼容模型配置，并保存 API Key 到加密本机凭证文件。</span></span>
          </div>
        </div>
      </details>
    """
    return f"""
      <h3>模型接入配置</h3>
      <div class="muted">API Key 只会保存到加密本机凭证文件，不会在页面回显。保存后可点击“测试该模型”确认是否真的接通。</div>
      <div class="muted">安全边界：API Key、App Secret、资源 ID 等详细凭证不会上传网络，不写入生成文档，不进入风格库，也不会随未来 App/安装包一起打包。</div>
      <div class="model-config-toolbar">
        <input id="modelConfigSearch" class="model-search-input" placeholder="搜索模型、服务商、状态或模型 ID" oninput="applyModelConfigFilter()" />
        <div class="model-filter-segment" role="group" aria-label="模型筛选">
          <button class="btn primary" type="button" data-model-filter="all" onclick="setModelFilter('all', this)">全部</button>
          <button class="btn" type="button" data-model-filter="ready" onclick="setModelFilter('ready', this)">可生成</button>
          <button class="btn" type="button" data-model-filter="needs_config" onclick="setModelFilter('needs_config', this)">待配置</button>
          <button class="btn" type="button" data-model-filter="custom" onclick="setModelFilter('custom', this)">自定义</button>
        </div>
        <div class="model-bulk-actions">
          <button class="btn" type="button" onclick="collapseAllModelCards()">全部折叠</button>
          <button class="btn" type="button" onclick="expandReadyModelCards()">展开可用模型</button>
        </div>
      </div>
      <div id="modelConfigNoResults" class="muted" hidden>没有匹配的模型配置项。</div>
      {_render_model_group_section("ready", "可生成模型", "已接入，可用于创作流程。", ready_cards)}
      {_render_model_group_section("needs_config", "待配置模型", "缺少 API Key、模型 ID 或处于未启用状态。", needs_config_cards)}
      {_render_model_group_section("custom", "自定义模型", "接入 OpenRouter、硅基流动、私有网关等 OpenAI 兼容服务。", custom)}
    """


def _render_model_group_section(group: str, title: str, summary: str, cards: str) -> str:
    return f"""
      <section class="model-group-section" data-model-group-section="{html_escape(group)}">
        <button class="model-group-head" type="button" onclick="toggleModelGroup('{html_escape(group)}')">
          <span><strong>{html_escape(title)}</strong><span class="muted">{html_escape(summary)}</span></span>
          <span class="status idle" data-model-group-count="{html_escape(group)}">0</span>
        </button>
        <div class="model-group-body">
          <div class="model-config-grid">
            {cards or '<div class="muted model-group-empty">暂无模型。</div>'}
          </div>
        </div>
      </section>
    """


def _model_setup_guide_html(item: dict[str, Any]) -> str:
    name = str(item.get("name") or "")
    key_url = str(item.get("key_url") or "")
    model_default = str(item.get("model_default") or item.get("model") or "服务商控制台显示的模型 ID")
    base_url = str(item.get("base_url") or MODEL_BASE_URL_DEFAULTS.get(name, "服务商提供的 OpenAI 兼容接口地址"))
    api_key_env = str(item.get("api_key_env") or _default_model_key_env(name))
    key_label = "服务商 API Key 页面"
    model_hint = f"模型 ID 示例：{model_default}"
    base_url_hint = f"Base URL：{base_url}"
    common_errors = [
        "API Key 粘贴错误、过期或没有额度。",
        "模型 ID 与服务商控制台显示不一致。",
        "Base URL 填成网页地址，而不是 chat/completions 接口地址。",
    ]

    if name == "doubao":
        key_label = "火山方舟 API Key / 访问密钥页面"
        model_hint = "在火山方舟推理接入点页面复制火山方舟推理接入点 ID，通常是 ep- 开头。"
        base_url_hint = "Base URL 已默认使用火山方舟北京接口；如业务地域不同，再按控制台文档调整。"
        common_errors = [
            "资源 ID 不是模型 ID；这里要填推理接入点 ID 或 Endpoint ID。",
            "API Key 和推理接入点不属于同一个火山账号或项目。",
            "Base URL 地域和推理接入点地域不一致。",
        ]
    elif name == "gpt":
        key_label = "OpenAI API Keys"
        model_hint = f"模型 ID 示例：{model_default}；请确认账号已开通 API 计费额度。"
        base_url_hint = "Base URL 通常保持 https://api.openai.com/v1/chat/completions。"
        common_errors = [
            "ChatGPT 网页会员不等于 API 额度，需要在 OpenAI 平台单独开通 API 计费。",
            "模型 ID 写成页面昵称，未使用 API 文档里的 model 名称。",
            "网络或代理无法连接 OpenAI API。",
        ]
    elif name == "deepseek":
        key_label = "DeepSeek API Keys"
        model_hint = f"模型 ID 示例：{model_default}。"
        base_url_hint = "Base URL 通常保持 https://api.deepseek.com/chat/completions。"
        common_errors = [
            "API Key 未开通余额或额度不足。",
            "模型 ID 拼写错误，例如 deepseek-chat 写错。",
            "Base URL 多填或少填了 /chat/completions。",
        ]
    elif name == "grok":
        key_label = "xAI Console API Keys"
        model_hint = f"模型 ID 示例：{model_default}；以 xAI Console 当前可用模型为准。"
        base_url_hint = "Base URL 通常保持 https://api.x.ai/v1/chat/completions。"
        common_errors = [
            "xAI 控制台 Key 未启用 API 权限或额度不足。",
            "模型 ID 与当前 xAI Console 公布的名称不一致。",
            "网络无法连接 xAI API。",
        ]

    key_link = (
        f'<a href="{html_escape(key_url)}" target="_blank" rel="noreferrer">{html_escape(key_label)}</a>'
        if key_url
        else html_escape(key_label)
    )
    errors = "".join(f"<li>{html_escape(error)}</li>" for error in common_errors)
    return f"""
      <div class="model-setup-guide">
        <div class="model-guide-head">
          <strong>配置向导</strong>
          <span class="muted">按三项填好后保存，再点击“测试该模型”。</span>
        </div>
        <div class="model-guide-grid">
          <div class="model-guide-item">
            <span class="muted">必填 1：API Key</span>
            <p>从 {key_link} 创建或复制。API Key 只保存到本机凭证：{html_escape(api_key_env)}，页面不会回显明文。</p>
          </div>
          <div class="model-guide-item">
            <span class="muted">必填 2：模型 ID / Endpoint ID</span>
            <p>{html_escape(model_hint)}</p>
          </div>
          <div class="model-guide-item">
            <span class="muted">必填 3：Base URL</span>
            <p>{html_escape(base_url_hint)}</p>
          </div>
        </div>
        <details class="model-guide-errors">
          <summary>常见错误</summary>
          <ul>{errors}</ul>
        </details>
      </div>
    """


def _render_model_config_card_html(item: dict[str, Any], group: str = "needs_config") -> str:
    name = str(item.get("name") or "")
    safe = re.sub(r"[^a-zA-Z0-9_]", "_", name)
    status_class = html_escape(str(item.get("status_class") or "idle"))
    status_text = html_escape(str(item.get("status_text") or "检测中 / 需配置"))
    health_class = html_escape(str(item.get("health_class") or "idle"))
    health_label = html_escape(str(item.get("health_label") or "待配置"))
    label = html_escape(str(item.get("label") or name))
    model = html_escape(str(item.get("model") or item.get("model_default") or ""))
    base_url = html_escape(str(item.get("base_url") or ""))
    model_default = html_escape(str(item.get("model_default") or "例如 gpt-4.1 / deepseek-chat / ep-xxxx"))
    api_key_env = html_escape(str(item.get("api_key_env") or ""))
    note = html_escape(str(item.get("note") or ""))
    detection = html_escape(str(item.get("detection_text") or ""))
    health_source_label = html_escape(str(item.get("health_source_label") or ""))
    health_age_label = html_escape(str(item.get("health_age_label") or ""))
    health_next = html_escape(str(item.get("health_next") or ""))
    generation_ready = bool(item.get("generation_ready", item.get("active")))
    generation_class = "ready" if generation_ready else "waiting"
    generation_label = "可用于生成" if generation_ready else "暂不可生成"
    generation_hint = "已可用于生成方案、歌词和制作包" if generation_ready else "请先补齐 API Key、模型 ID 和启用状态"
    connection_hint = "配置完整，已进入创作可选模型" if item.get("active") else "还不能进入创作模型池，请按下方字段补齐配置"
    health_status = str(item.get("health_status") or "")
    if health_status == "passed":
        health_hint = "真实 API 测试已通过"
    elif health_status == "failed" or str(item.get("health_label") or "") == "测试失败":
        health_hint = "测试失败不等于未接入；请检查额度、Base URL、模型 ID 或网络后重试"
    elif health_status == "untested":
        health_hint = "尚未发起真实 API 测试；点击测试后会产生少量调用"
    else:
        health_hint = "补齐配置后再进行真实 API 测试"
    setup_guide = _model_setup_guide_html(item)
    search_text = html_escape(
        " ".join(
            [
                name,
                str(item.get("label") or ""),
                str(item.get("status_text") or ""),
                str(item.get("health_label") or ""),
                str(item.get("model") or ""),
                str(item.get("model_default") or ""),
                str(item.get("base_url") or ""),
                str(item.get("note") or ""),
                str(item.get("detection_text") or ""),
            ]
        ).lower()
    )
    placeholder = "已保存；不修改可留空" if item.get("has_key") else "粘贴 API Key"
    missing_key = not bool(item.get("has_key"))
    missing_model = not bool(str(item.get("model") or "").strip())
    priority_setup_names = {"deepseek", "doubao", "gpt", "grok", "openai"}
    default_open = group == "needs_config" and name in priority_setup_names and (missing_key or missing_model)
    open_attr = ' open data-default-open="true"' if default_open else ""
    if missing_key:
        setup_cue = "填写 API Key"
    elif missing_model:
        setup_cue = "填写模型 ID / Endpoint ID"
    else:
        setup_cue = "展开配置"
    return f"""
      <details class="model-card" data-model-name="{html_escape(name)}" data-model-group="{html_escape(group)}" data-search-text="{search_text}"{open_attr}>
        <summary>
          <div class="model-card-head">
            <span>{label} <span class="muted">({html_escape(name)})</span></span>
            <span class="help-wrap">
              <span class="status {status_class}" data-model-status="{html_escape(name)}">{status_text}</span>
              <span class="status {health_class}" data-model-health-status="{html_escape(name)}">{health_label}</span>
              <span class="status waiting model-config-cue">{html_escape(setup_cue)}</span>
            </span>
          </div>
        </summary>
        <div class="model-form">
          <div class="muted">{note}</div>
          <div class="model-state-grid" data-model-readiness="{'generation-ready' if generation_ready else 'generation-blocked'}">
            <div class="model-state-item">
              <span class="muted">接入状态</span>
              <strong><span class="status {status_class}" data-model-status="{html_escape(name)}">{status_text}</span></strong>
              <small>{html_escape(connection_hint)}</small>
            </div>
            <div class="model-state-item">
              <span class="muted">生成能力</span>
              <strong><span class="status {generation_class}">{html_escape(generation_label)}</span></strong>
              <small>{html_escape(generation_hint)}</small>
            </div>
            <div class="model-state-item">
              <span class="muted">真实测试</span>
              <strong><span class="status {health_class}" data-model-health-status="{html_escape(name)}">{health_label}</span></strong>
              <small>{health_source_label} · {health_age_label}</small>
              <small>{health_next or html_escape(health_hint)}</small>
              <button class="btn" type="button" onclick='testSingleModel({json.dumps(name, ensure_ascii=False)})'>一键重新检测</button>
            </div>
          </div>
          {setup_guide}
          <div class="muted">当前检测：{detection}</div>
          <ol class="model-steps">
            <li>在模型服务商控制台创建或复制 API Key。</li>
            <li>填写服务商文档或控制台给出的模型 ID；豆包请填写火山方舟推理接入点 ID 或 Endpoint ID。</li>
            <li>API Key 保存后不会在页面回显，也不会写入 config.yaml 明文。</li>
            <li>点击“测试该模型”确认 Key、额度、Base URL 和模型 ID 都可用。</li>
          </ol>
          <div class="model-form-row">
            <div class="field"><label>模型 ID / Endpoint ID</label><input id="model_{safe}_model" value="{model}" placeholder="{model_default}" /></div>
            <div class="field"><label>Base URL</label><input id="model_{safe}_base_url" value="{base_url}" placeholder="https://.../chat/completions" /></div>
          </div>
          <div class="model-form-row">
            <div class="field"><label>API Key</label><input id="model_{safe}_api_key" type="password" placeholder="{html_escape(placeholder)}" /></div>
            <div class="field"><label>本机凭证名称</label><input id="model_{safe}_api_key_env" value="{api_key_env}" /></div>
          </div>
          <div class="actions">
            <span class="help-wrap"><button class="btn primary" onclick='saveModelConfig({json.dumps(name, ensure_ascii=False)})'>保存配置</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">保存该模型的 API Key、接口地址和模型 ID。API Key 会进入加密本机凭证文件，不会写入 config.yaml 明文。</span></span>
            <span class="help-wrap"><button class="btn danger" onclick='testSingleModel({json.dumps(name, ensure_ascii=False)})'>测试该模型</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">对这个模型发起一次极短真实请求，会产生少量 API 调用。</span></span>
          </div>
        </div>
      </details>
    """


def console_ui_check() -> dict[str, Any]:
    pages = {
        "home": _INDEX_HTML,
        "models": _MODEL_CONFIG_HTML,
        "settings": _SETTINGS_HTML,
    }
    combined = "\n".join(pages.values())
    model_card_sample = render_model_config_panel_html(
        [
            {
                "name": "sample",
                "label": "Sample",
                "status_class": "ready",
                "status_text": "已接入",
                "health_status": "failed",
                "health_class": "blocked",
                "health_label": "测试失败",
                "active": True,
                "generation_ready": True,
                "has_key": True,
                "model": "sample-model",
                "base_url": "https://example.test/chat/completions",
                "api_key_env": "SAMPLE_API_KEY",
                "note": "UI check sample",
                "detection_text": "已接入 · 可用于生成 · 测试失败",
            }
        ]
    )
    checks = [
        _ui_check("home_scroll", "首页滚动能力", pages["home"], ["overflow-y: scroll", "min-height: 100vh"]),
        _ui_check("home_studio_summary", "首页项目总览条", pages["home"], ["studioSummary", "compact-studio-summary", "studio-summary-metrics", "studioMetricReview", "studioMetricRunning", "studioMetricFinal", "studioMetricModels", "renderStudioSummary", "minmax(360px, auto)", "0 12px 28px", ".studio-summary.compact-studio-summary #studioSummaryPath { display: none; }", ".studio-summary.compact-studio-summary .studio-summary-actions { display: none; }"]),
        _ui_check("home_producer_task_deck", "制作人任务台", pages["home"], ["producerTaskDeck", "制作人任务台", "renderProducerTaskDeck", "task-command-center", "task-command-head", "task-focus-head", "task-project-meta", "task-next-panel"]),
        _ui_check("home_project_detail_header", "选中项目档案头", pages["home"], ["project-workspace-stage", "project-dossier-card", "project-detail-head", "project-detail-kicker", "当前项目档案", "project-detail-title-line", "project-detail-dot", "projectHeaderKind", "projectHeaderProgress", "project-detail-path", "project-detail-status", "stageBadge"]),
        _ui_check("home_workbench_slim", "工作台首屏瘦身", pages["home"], ["body[data-console-view=\"home\"] .work-surface > :not(#producerTaskDeck):not(#actionFeedbackPanel)", "rail-header", "rail-title", "rail-subtitle", ".workspace-rail .panel", "项目工作区", "新建与选择项目", "刷新项目", "producerTaskDeck"]),
        _ui_check("home_create_project_form", "新建项目表单", pages["home"], ["control-panel", "create-project-drawer", "createProjectDrawer", "create-project-summary", "create-project-summary-line", "Word/PDF 或手动录入", "brief-import-card", "brief-import-head", "导入需求文档", "本机解析", "briefDocumentInput", "wizard-steps", "1 项目信息", "2 创作需求", "3 确认创建", "newName", "newBrief"]),
        _ui_check("home_onboarding_guide", "开工向导", pages["home"], ["onboardingGuide", "compact-onboarding", "开工向导", "onboardingChecklist", "renderOnboardingGuide", "renderOnboardingCollapsed", "dismissOnboardingGuide"]),
        _ui_check("home_project_list", "项目列表和筛选", pages["home"], ["projectSearch", "compact-home-shell", "compact-project-rail", "project-list-heading", "project-list-shell", "project-list-item", "project-list-action", "project-card-details", "project-card-detail-body", "project-list-recent", "project-title-block", "project-title-line", "project-stage-dot", "project-stage-meta", "project-filter-panel compact", "project-filter-toolbar", "项目阶段", "更多筛选", "学习状态", "project-filter-title-row", "project-filter-step", "project-progress-tabs", "projectFilterSummary", "查看：进行中", "projectFilterSummaryText", "projectFilterCountText", "project-list-group-hint compact", "data-filter-tier=\"primary\"", "data-filter-tier=\"advanced\"", "activeAdvancedProjectFilterCount", "projectAdvancedFilterStateText", "clearProjectAdvancedFilters", "高级筛选未启用", "filter-main", "filter-review", "filter-test", "learningFilterDetails", "project-current-marker", "aria-current", "projectCardKeydown", "project-open-action", "projectCardActionLabel", "projectEmptyState", "renderProjectEmptyState", "clearProjectSearch", "project-empty-state", "project-action-label", "renderModuleEmptyLine", "module-empty-line", "@media (max-width: 1280px) and (min-width: 1001px)", ".compact-project-rail .project-filter-hint", ".compact-project-rail .project-card-grid"]),
        _ui_check("home_task_decision_layout", "首页当前处理布局", pages["home"], ["task-decision-layout", "task-side-stack", "task-card compact", "task-command-center .task-card.compact", "task-mini-grid two-col", "task-focus-card", "task-focus-head", "task-next-panel", "padding: 14px 14px 14px 18px", "0 14px 34px", "renderProducerTaskDeck"]),
        _ui_check("home_low_priority_modules", "首页低优先模块收束", pages["home"], ["low-priority-home-panel", "homeSupportOverviewDrawer", "home-support-overview-drawer", "home-support-overview-body", "备用总览", "日常优先看任务台", "compact-dashboard-panel", "compact-workflow-panel", "compact-records-panel", "首页只显示状态总览；配置、检测、备份和诊断进入设置页处理。", "辅助工具箱", "projectOperationsGrid", "scrollToProjectOperations", "辅助工具箱按钮", "project-operations-empty-hint", "project-operations-mini-grid", "低频工具", "关键产物入口", "关键时间线优先；产物历史和调试日志默认作为只读归档。"]),
        _ui_check(
            "formal_visual_system",
            "正式 UI 视觉系统",
            combined,
            ["formal-ui-polish", "ui-density-refined", "--shadow-panel", "--shadow-card", "--shadow-button", "--focus-ring", "transform: translateY(-1px)", "Microsoft YaHei UI"],
        ),
        _ui_check(
            "core_workspace_polish",
            "核心工作区视觉收尾",
            pages["home"],
            ["core-workspace-polish", "project-stage-table", "review-command", "review-decision-guide", "suno-primary-card main", "suno-current-downloads", "box-shadow: var(--shadow-card)"],
        ),
        _ui_check("home_common_path_clicks", "首页常用路径点击巡检", pages["home"], ["setConsoleView", "selectProjectWithFeedback", "openTaskFocus", "focusHomeTarget", "scrollToReviewWorkspace", "scrollToSunoRecovery", "scrollToActionsPanel", "scrollToFinalReviewBox", "focusReviewTarget", "focusReviewDecisionComposer", "openSunoDiagnostics", "showInstantFeedback", "instant_navigation", "actionFeedbackPanel", "project-open-action", "settingsHomeOverview"]),
        _ui_check("records_center_slim", "项目记录瘦身", pages["home"], ["项目记录", "关键时间线", "文件与产物", "原始调试日志", "project-records-slim-shell", "recordsTimelinePanel", "recordsArtifactsDrawer", "recordsRawLogDrawer", "project-records-primary", "recordsArtifacts", "logs", "默认收起", "排查时再展开"]),
        _ui_check("home_assistant_stage_prompts", "制作人对话阶段推荐", pages["home"], ["assistantStagePrompts", "renderAssistantStagePrompts", "assistantPromptChip", "assistant-stage-prompt-card", "assistantPromptPrimary", "当前阶段助手建议", "fillAssistantPromptFromChip", "assistantStagePromptCache", "fillAssistantPromptFromChipIndex", "assistantReviewContextSummary", "candidateCodesFromWorkspace", "reviewContextText", "assistantProcessingMeta", "assistantProcessingPreview", "classifyAssistantDraft", "renderAssistantProcessingPreview", "发送前判断", "处理方式", "是否调用模型", "是否产生费用", "是否修改项目状态", "instant_assistant_prefill", "已填入制作人对话"]),
        _ui_check("home_review_workspace", "审核工作台", pages["home"], ["主审核中心", "App 内审核主入口", "mainReviewCenter", "reviewWorkspace", "reviewWorkbenchText", "submitWorkbenchReview", "renderReviewDecisionComposer", "quickReviewText", "submitQuickReview", "submitAudioReviewCommand", "selectCandidateForFinal", "sendReviewTextToAssistant", "review_to_assistant", "已转交助手整理", "feishuMobileStatus", "renderFeishuMobileStatus", "飞书移动入口", "手机端可回复", "review-material-table", "review-material-row", "review-material-actions", "project-stage-table"]),
        _ui_check("action_feedback_receipt_states", "操作反馈状态", pages["home"], ["renderActionJobState", "action-feedback-job-state", "updateReviewSubmitStatusFromJob", "reviewSubmitActionLabel", "请求已接收", "后台任务已创建", "正在创建后台任务，请不要重复点击", "处理完成", "处理失败", "pending_submission:true", "request_submitting", "job_started", "showInstantFeedback", "instant_feedback", "操作已响应", "轻量操作"]),
        _ui_check("home_setup_center", "设置中心关键模块", pages["home"], ["设置中心", "renderSetupStatus", "settingsHomeOverview", "settings-home-grid", "进入设置页", "renderSettingsHomeCard", "checkFeishuConnection", "startFeishuListener", "检查飞书连接", "启动飞书监听", "最近收到消息"]),
        _ui_check("home_suno_recovery", "出歌中心", pages["home"], ["出歌中心", "当前批次", "suno-center-workbench", "sunoPrimaryTask", "当前出歌任务", "sunoDiagnostics", "高级诊断与恢复", "sunoDriverSteps", "renderSunoDriverSteps", "Suno 稳定性与恢复", "renderSunoRecovery", "renderSunoBlockingBanner", "sunoBlockingIssue", "sunoBlockingBanner", "查看高级诊断", "打开 Suno 专用浏览器", "sunoGeneratePanel", "sunoAudioCount${suffix}", "context === \"center\" ? \"Center\" : \"\"", "sunoCurrentDownloads", "当前下载音乐", "suno-current-table", "audio-asset-row"]),
        _ui_check("home_final_audio_library", "定稿中心压缩布局", pages["home"], ["定稿中心", "finalSelectionSummary", "renderFinalSelectionSummary", "finalAudioLibraryDetails", "finalAudioLibrary", "renderFinalAudioLibrary", "本项目全部生成音频", "renderAudioAssetCard", "renderAudioAssetRow", "final-selected-table", "final-audio-table", "audio-asset-table"]),
        _ui_check("brand_icon_assets", "原版 06 品牌图标", combined, ["/assets/brand/favicon-32.png", "/assets/brand/icon-256.png", "/assets/brand/app-mark-original-06.png", "app-mark-img"]),
        _ui_check("models_status_badges", "模型状态徽标", pages["models"], ["data-model-status", "data-model-health-status", "applyModelStatusBadges"]),
        _ui_check("models_state_hierarchy", "模型状态层级", model_card_sample, ["model-state-grid", "接入状态", "生成能力", "真实测试", "data-model-readiness"]),
        _ui_check("models_setup_guide", "模型配置向导", model_card_sample, ["model-setup-guide", "配置向导", "必填 1：API Key", "必填 2：模型 ID / Endpoint ID", "必填 3：Base URL", "常见错误"]),
        _ui_check("models_result_explainer", "模型失败原因解释", combined, ["explainModelOperationResult", "applyModelJobFeedback", "Key 问题", "模型 ID / Endpoint ID 问题", "Base URL 问题", "网络问题", "额度或限流问题"]),
        _ui_check("models_security_text", "模型配置安全说明", pages["models"], ["不会上传", "不会随未来 App/安装包一起打包", "X-AI-Music-Token"]),
        _ui_check(
            "settings_split_pages",
            "设置中心独立页面",
            pages["settings"],
            ["settingsSections", "renderSettingsSection", "renderSettingsFrame", "renderSettingsShortcuts", "renderSettingsModuleSummary", "runSettingsAction", "settings-app-shell", "settings-section-hero", "settings-status-summary", "settings-shortcut-rail", "settings-mobile-collapsible-nav", "selectedProjectQaCard", "selectedProjectScreenshotCheck", "copySelectedProjectQaCommand", "openLatestSelectedProjectReport", "loadMaintenanceReportsStatus", "/api/console/selected-project-check", "/api/settings/maintenance", "/api/maintenance/reports", "/settings/models", "/settings/appearance", "/settings/feishu", "/settings/suno", "/settings/audio", "/settings/library", "/settings/backup", "/settings/desktop", "/settings/maintenance"],
        ),
        _ui_check("settings_security_text", "设置中心安全说明", pages["settings"], ["不会显示 API Key", "不会上传", "不会进入项目产物", "X-AI-Music-Token"]),
        _ui_check("help_popover_structure", "按钮说明浮层结构", combined, ["help-icon", "help-pop"]),
        _ui_check("home_button_help_consistency", "首页关键按钮说明一致性", pages["home"], ["data-help-scope=\"project-rename\"", "data-help-scope=\"settings-entry\"", "data-help-scope=\"review-collapse\"", "data-help-scope=\"assistant-model-route\"", "data-help-scope=\"assistant-collapse\"", "data-help-scope=\"assistant-send\"", "data-help-scope=\"assistant-clear\"", "发送前会先判断本地处理还是调用模型", "只清空当前输入框", "只修改当前项目显示名"]),
    ]
    checks.append(
        {
            "key": "no_nested_help_wrap",
            "label": "按钮说明不嵌套",
            "ok": '<span class="help-wrap"><button class="btn primary" onclick="saveCustomModelConfig()">添加自定义模型</button><span class="help-wrap">' not in combined,
            "summary": "按钮后的问号说明应作为同级浮层，不应再套一层 help-wrap。",
            "details": {},
        }
    )
    ok = all(item["ok"] for item in checks)
    return {
        "status": "passed" if ok else "failed",
        "ready": ok,
        "checks": checks,
        "summary": "控制台关键 UI 结构检查通过。" if ok else "控制台关键 UI 结构存在缺失，请查看 failed 检查项。",
    }


def console_layout_check() -> dict[str, Any]:
    pages = {
        "home": _INDEX_HTML,
        "models": _MODEL_CONFIG_HTML,
        "settings": _SETTINGS_HTML,
    }
    viewports = [
        {"key": "desktop", "label": "桌面", "width": 1366, "height": 900},
        {"key": "tablet", "label": "窄屏", "width": 900, "height": 900},
        {"key": "mobile", "label": "移动", "width": 390, "height": 844},
    ]
    surfaces = [
        {
            "key": "home",
            "label": "首页控制台",
            "route": "/",
            "critical_regions": ["studioSummary", "producerTaskDeck", "actionFeedbackPanel", "viewReviewButton"],
        },
        {
            "key": "home_review",
            "label": "首页审核中心",
            "route": "/?view=review",
            "critical_regions": ["reviewPanel", "reviewWorkspace", "actionFeedbackPanel"],
        },
        {
            "key": "home_suno",
            "label": "首页出歌中心",
            "route": "/?view=suno",
            "critical_regions": ["sunoRecoverySection", "sunoRecoveryPanel", "actionFeedbackPanel"],
        },
        {
            "key": "home_final",
            "label": "首页定稿中心",
            "route": "/?view=final",
            "critical_regions": ["finalizationPanel", "actionFeedbackPanel"],
        },
        {
            "key": "home_assistant",
            "label": "首页沟通中心",
            "route": "/?view=assistant",
            "critical_regions": ["assistantPanel", "assistantChatLog", "assistantChatInput", "actionFeedbackPanel"],
        },
        {
            "key": "home_records",
            "label": "首页项目记录",
            "route": "/?view=records",
            "critical_regions": ["projectRecordsPanel", "timeline", "actionFeedbackPanel"],
        },
        {
            "key": "home_settings",
            "label": "首页设置中心",
            "route": "/?view=settings",
            "critical_regions": ["settingsHomeOverview", "actionFeedbackPanel"],
        },
        {
            "key": "models",
            "label": "模型配置中心",
            "route": "/models",
            "critical_regions": ["modelCards", "modelHealth", "configOutput", "model-config-toolbar", "model-group-section"],
        },
        {
            "key": "settings",
            "label": "设置中心独立页",
            "route": "/settings/models",
            "critical_regions": ["settings-sidebar", "settingsShortcutRail", "settingsMain", "settingsOutput", "modelConfigPanel", "modelCards", "modelHealth", "settings-section-hero"],
        },
        {
            "key": "settings_feishu",
            "label": "设置中心飞书页",
            "route": "/settings/feishu",
            "critical_regions": ["settings-sidebar", "settingsShortcutRail", "settingsMain", "settingsOutput", "settings-section-hero", "settings-status-summary"],
        },
        {
            "key": "settings_suno",
            "label": "设置中心 Suno 页",
            "route": "/settings/suno",
            "critical_regions": ["settings-sidebar", "settingsShortcutRail", "settingsMain", "settingsOutput", "settings-section-hero", "settings-status-summary"],
        },
        {
            "key": "settings_library",
            "label": "设置中心风格库页",
            "route": "/settings/library",
            "critical_regions": ["settings-sidebar", "settingsShortcutRail", "settingsMain", "settingsOutput", "settings-section-hero", "settings-status-summary"],
        },
        {
            "key": "settings_maintenance",
            "label": "设置中心维护诊断页",
            "route": "/settings/maintenance",
            "critical_regions": ["settings-sidebar", "settingsShortcutRail", "settingsMain", "settingsOutput", "settings-section-hero", "settings-status-summary"],
        },
    ]
    checks = [
        _ui_check(
            "home_overflow_protection",
            "首页文本和滚动保护",
            pages["home"],
            ["overflow-y: scroll", "overflow-wrap: anywhere", "word-break: break-word", "min-width: 0", "white-space: normal"],
        ),
        _ui_check(
            "home_responsive_grids",
            "首页响应式网格",
            pages["home"],
            ["repeat(auto-fit, minmax(min(100%, 260px), 1fr))", "@media (max-width: 1000px)", ".onboarding-steps", ".suno-driver-steps"],
        ),
        _ui_check(
            "home_critical_panels",
            "首页关键面板",
            pages["home"],
            ["producerTaskDeck", "onboardingGuide", "assistantPanel", "reviewWorkspace", "sunoRecoveryPanel", "setupCenter", "setupDebugInfo"],
        ),
        _ui_check(
            "models_overflow_protection",
            "模型页文本和滚动保护",
            pages["models"],
            ["width: min(1180px, calc(100vw - 32px))", "overflow-wrap: anywhere", "word-break: break-word", "white-space: normal", "@media (max-width: 900px)"],
        ),
        _ui_check(
            "models_critical_panels",
            "模型页关键面板",
            pages["models"],
            ["模型配置中心", "modelCards", "modelHealth", "configOutput", "configOutputSummary", "model-output-summary", "model-output-details", "setModelOperationOutput", "model-config-toolbar", "model-group-section", "help-pop"],
        ),
        _ui_check(
            "settings_overflow_protection",
            "设置页文本和滚动保护",
            pages["settings"],
            ["overflow-y: scroll", "overflow-wrap: anywhere", "word-break: break-word", "white-space: normal", "@media (max-width: 900px)"],
        ),
        _ui_check(
            "settings_critical_panels",
            "设置页关键面板",
            pages["settings"],
            ["设置中心", "settingsNav", "settingsShortcutRail", "settingsMain", "settingsOutput", "settingsSections", "renderSettingsSection", "renderSettingsFrame", "renderSettingsModuleSummary", "settings-status-summary", "modelConfigPanel", "loadSettingsModelCenter", "settingsSyncPill", "settings-loading-card", "updateSettingsSyncState", "setSettingsJobResultFeedback"],
        ),
    ]
    screenshot_plan = [
        {
            "surface": surface["key"],
            "label": surface["label"],
            "route": surface["route"],
            "viewport": viewport["key"],
            "width": viewport["width"],
            "height": viewport["height"],
            "critical_regions": surface["critical_regions"],
        }
        for surface in surfaces
        for viewport in viewports
    ]
    ok = all(item["ok"] for item in checks)
    return {
        "status": "passed" if ok else "failed",
        "ready": ok,
        "viewports": viewports,
        "surfaces": surfaces,
        "checks": checks,
        "screenshot_plan": screenshot_plan,
        "summary": "控制台布局巡检通过；可按 screenshot_plan 做浏览器截图复核。" if ok else "控制台布局巡检发现风险，请查看 failed 检查项。",
    }


def console_screenshot_check(
    workspace: Path,
    base_url: str = "http://127.0.0.1:8765",
    output_dir: str | Path | None = None,
    timeout_ms: int = 12000,
    runner: Callable[[list[dict[str, Any]], str, Path, int], list[dict[str, Any]]] | None = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    workspace = workspace.resolve()
    _add_local_app_deps(workspace)
    base_url = _validate_local_console_base_url(base_url)
    stamp = timestamp or datetime.now().strftime("%Y%m%d_%H%M%S")
    report_dir = _resolve_report_dir(workspace, output_dir, stamp)
    layout = console_layout_check()
    plan = list(layout.get("screenshot_plan", []))
    result: dict[str, Any] = {
        "status": "queued",
        "ready": False,
        "base_url": base_url,
        "report_dir": str(report_dir),
        "layout_status": layout.get("status"),
        "captures": [],
        "errors": [],
        "summary": "",
    }
    if not layout.get("ready"):
        result.update(
            {
                "status": "failed",
                "summary": "静态布局巡检未通过，已停止截图巡检。",
                "errors": ["console-layout-check failed"],
            }
        )
        return _write_console_screenshot_report(report_dir, result)

    capture_runner = runner or _playwright_console_screenshot_runner
    try:
        captures = capture_runner(plan, base_url, report_dir, timeout_ms)
    except ConsoleScreenshotDependencyError as exc:
        result.update(
            {
                "status": "blocked",
                "summary": str(exc),
                "errors": [str(exc)],
                "install_hint": "安装方式：python -m pip install playwright，然后运行 python -m playwright install chromium。",
            }
        )
        return _write_console_screenshot_report(report_dir, result)
    except Exception as exc:
        result.update(
            {
                "status": "failed",
                "summary": f"截图巡检执行失败：{exc}",
                "errors": [str(exc)],
            }
        )
        return _write_console_screenshot_report(report_dir, result)

    ready = all(bool(item.get("ok")) for item in captures)
    result.update(
        {
            "status": "passed" if ready else "failed",
            "ready": ready,
            "captures": captures,
            "summary": "控制台截图巡检通过。" if ready else "控制台截图巡检发现页面风险，请查看 failed 截图项。",
        }
    )
    return _write_console_screenshot_report(report_dir, result)


def console_selected_project_check(
    workspace: Path,
    project_name: str,
    base_url: str = "http://127.0.0.1:8765",
    output_dir: str | Path | None = None,
    timeout_ms: int = 12000,
    runner: Callable[[list[dict[str, Any]], str, Path, int, str], list[dict[str, Any]]] | None = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    workspace = workspace.resolve()
    _add_local_app_deps(workspace)
    base_url = _validate_local_console_base_url(base_url)
    clean_project_name = str(project_name or "").strip()
    if not clean_project_name:
        raise ValueError("请提供要巡检的项目名。")
    detail = get_project_detail(workspace, clean_project_name)
    if not detail:
        raise ValueError(f"项目不存在：{clean_project_name}")
    stamp = timestamp or datetime.now().strftime("%Y%m%d_%H%M%S")
    report_dir = _resolve_selected_project_report_dir(workspace, output_dir, stamp)
    plan = selected_project_screenshot_plan()
    result: dict[str, Any] = {
        "kind": "selected_project_screenshot_check",
        "title": "选中项目截图巡检报告",
        "status": "queued",
        "ready": False,
        "base_url": base_url,
        "project": {
            "name": detail.get("name") or clean_project_name,
            "display_name": detail.get("display_name") or clean_project_name,
            "stage": detail.get("stage") or "",
            "stage_label": detail.get("stage_label") or "",
            "path": detail.get("path") or "",
        },
        "report_dir": str(report_dir),
        "screenshot_plan": plan,
        "captures": [],
        "errors": [],
        "summary": "",
    }

    capture_runner = runner or _playwright_selected_project_screenshot_runner
    try:
        captures = capture_runner(plan, base_url, report_dir, timeout_ms, clean_project_name)
    except ConsoleScreenshotDependencyError as exc:
        result.update(
            {
                "status": "blocked",
                "summary": str(exc),
                "errors": [str(exc)],
                "install_hint": "安装方式：python -m pip install playwright，然后运行 python -m playwright install chromium。",
            }
        )
        return _write_console_screenshot_report(report_dir, result)
    except Exception as exc:
        result.update(
            {
                "status": "failed",
                "summary": f"选中项目截图巡检执行失败：{exc}",
                "errors": [str(exc)],
            }
        )
        return _write_console_screenshot_report(report_dir, result)

    ready = all(bool(item.get("ok")) for item in captures)
    result.update(
        {
            "status": "passed" if ready else "failed",
            "ready": ready,
            "captures": captures,
            "summary": "选中项目截图巡检通过。" if ready else "选中项目截图巡检发现页面风险，请查看 failed 截图项。",
        }
    )
    return _write_console_screenshot_report(report_dir, result)


def selected_project_screenshot_plan() -> list[dict[str, Any]]:
    viewports = [
        {"key": "desktop", "width": 1440, "height": 1100},
        {"key": "mobile", "width": 390, "height": 900},
    ]
    surfaces = [
        {
            "key": "selected_home",
            "label": "选中项目工作台",
            "route": "/?view=home",
            "console_view": "home",
            "critical_regions": ["studioSummary", "producerTaskDeck"],
        },
        {
            "key": "selected_review",
            "label": "选中项目审核中心",
            "route": "/?view=review",
            "console_view": "review",
            "critical_regions": ["reviewWorkspace", "mainReviewCenter"],
        },
        {
            "key": "selected_suno",
            "label": "选中项目出歌中心",
            "route": "/?view=suno",
            "console_view": "suno",
            "critical_regions": ["sunoRecoveryPanel", "sunoPrimaryTask"],
        },
        {
            "key": "selected_final",
            "label": "选中项目定稿中心",
            "route": "/?view=final",
            "console_view": "final",
            "critical_regions": ["finalizationPanel", "finalAudioLibrary"],
        },
        {
            "key": "selected_assistant",
            "label": "选中项目沟通中心",
            "route": "/?view=assistant",
            "console_view": "assistant",
            "critical_regions": ["assistantPanel", "assistantChatLog"],
        },
        {
            "key": "selected_records",
            "label": "选中项目记录中心",
            "route": "/?view=records",
            "console_view": "records",
            "critical_regions": ["projectRecordsPanel", "timeline", "recordsArtifacts"],
        },
    ]
    return [
        {
            "surface": surface["key"],
            "label": surface["label"],
            "route": surface["route"],
            "console_view": surface["console_view"],
            "viewport": viewport["key"],
            "width": viewport["width"],
            "height": viewport["height"],
            "critical_regions": surface["critical_regions"],
        }
        for surface in surfaces
        for viewport in viewports
    ]


class ConsoleScreenshotDependencyError(RuntimeError):
    pass


def _validate_local_console_base_url(raw_url: str) -> str:
    parsed = urlparse(raw_url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("base_url 必须是本机 http/https 地址。")
    host = (parsed.hostname or "").lower()
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("截图巡检只允许访问本机控制台地址。")
    return raw_url.rstrip("/")


def _resolve_report_dir(workspace: Path, output_dir: str | Path | None, timestamp: str) -> Path:
    if output_dir:
        target = Path(output_dir)
        if not target.is_absolute():
            target = workspace / target
        target = target.resolve()
        try:
            target.relative_to(workspace)
        except ValueError as exc:
            raise ValueError("截图报告只能写入工作区内。") from exc
        return target
    return (workspace / "reports" / "console_layout" / timestamp).resolve()


def _resolve_selected_project_report_dir(workspace: Path, output_dir: str | Path | None, timestamp: str) -> Path:
    if output_dir:
        target = Path(output_dir)
        if not target.is_absolute():
            target = workspace / target
        target = target.resolve()
        try:
            target.relative_to(workspace)
        except ValueError as exc:
            raise ValueError("截图报告只能写入工作区内。") from exc
        return target
    return (workspace / "reports" / "selected_project_layout" / timestamp).resolve()


def _playwright_console_screenshot_runner(
    plan: list[dict[str, Any]],
    base_url: str,
    report_dir: Path,
    timeout_ms: int,
) -> list[dict[str, Any]]:
    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise ConsoleScreenshotDependencyError("缺少 Playwright，暂时无法执行真实截图巡检。") from exc

    report_dir.mkdir(parents=True, exist_ok=True)
    captures: list[dict[str, Any]] = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                for item in plan:
                    captures.append(_capture_console_surface(browser, item, base_url, report_dir, timeout_ms))
            finally:
                browser.close()
    except PlaywrightError as exc:
        message = str(exc)
        if "Executable doesn't exist" in message or "playwright install" in message.lower():
            raise ConsoleScreenshotDependencyError("Playwright 已安装但 Chromium 浏览器内核未安装。") from exc
        raise
    return captures


def _playwright_selected_project_screenshot_runner(
    plan: list[dict[str, Any]],
    base_url: str,
    report_dir: Path,
    timeout_ms: int,
    project_name: str,
) -> list[dict[str, Any]]:
    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise ConsoleScreenshotDependencyError("缺少 Playwright，暂时无法执行真实截图巡检。") from exc

    report_dir.mkdir(parents=True, exist_ok=True)
    captures: list[dict[str, Any]] = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                for item in plan:
                    captures.append(_capture_selected_project_surface(browser, item, base_url, report_dir, timeout_ms, project_name))
            finally:
                browser.close()
    except PlaywrightError as exc:
        message = str(exc)
        if "Executable doesn't exist" in message or "playwright install" in message.lower():
            raise ConsoleScreenshotDependencyError("Playwright 已安装但 Chromium 浏览器内核未安装。") from exc
        raise
    return captures


def _capture_console_surface(browser: Any, item: dict[str, Any], base_url: str, report_dir: Path, timeout_ms: int) -> dict[str, Any]:
    viewport = {"width": int(item["width"]), "height": int(item["height"])}
    page = browser.new_page(viewport=viewport)
    console_messages: list[dict[str, str]] = []
    page.on(
        "console",
        lambda msg: console_messages.append({"type": msg.type, "text": msg.text})
        if msg.type in {"error", "warning"}
        else None,
    )
    try:
        target_url = urljoin(base_url + "/", str(item.get("route", "/")).lstrip("/"))
        page.goto(target_url, wait_until="domcontentloaded", timeout=timeout_ms)
        page.wait_for_timeout(700)
        filename = f"{item['surface']}_{item['viewport']}.png"
        screenshot_path = report_dir / filename
        page.screenshot(path=str(screenshot_path), full_page=True)
        metrics = page.evaluate(
            """critical => {
              const doc = document.documentElement;
              const body = document.body;
              const findNodes = name => {
                const nodes = [];
                const byId = document.getElementById(name);
                if (byId) nodes.push(byId);
                nodes.push(...Array.from(document.querySelectorAll(`.${CSS.escape(name)}`)));
                try {
                  nodes.push(...Array.from(document.querySelectorAll(name)));
                } catch (err) {}
                return Array.from(new Set(nodes));
              };
              const visible = name => {
                return findNodes(name).some(node => {
                  const rect = node.getBoundingClientRect();
                  return rect.width > 0 && rect.height > 0;
                });
              };
              const scrollWidth = Math.max(doc.scrollWidth || 0, body ? body.scrollWidth || 0 : 0);
              const clientWidth = doc.clientWidth || window.innerWidth || 0;
              const overflowNodes = Array.from(document.querySelectorAll("body *"))
                .map(node => {
                  const rect = node.getBoundingClientRect();
                  return {
                    tag: node.tagName,
                    id: node.id || "",
                    class_name: typeof node.className === "string" ? node.className.slice(0, 80) : "",
                    text: ((node.innerText || node.textContent || "").trim()).slice(0, 80),
                    left: rect.left,
                    right: rect.right,
                    width: rect.width
                  };
                })
                .filter(item => item.width > 0 && (item.right > window.innerWidth + 2 || item.left < -2))
                .slice(0, 20);
              return {
                title: document.title || "",
                text_length: ((body && body.innerText) || "").trim().length,
                scroll_width: scrollWidth,
                client_width: clientWidth,
                overflow_nodes: overflowNodes,
                critical_missing: critical.filter(id => !findNodes(id).length),
                critical_not_visible: critical.filter(id => findNodes(id).length && !visible(id)),
                framework_overlay: Boolean(document.querySelector("[data-nextjs-dialog-overlay], vite-error-overlay, .webpack-dev-server-client-overlay"))
              };
            }""",
            item.get("critical_regions", []),
        )
    finally:
        page.close()

    error_messages = [msg for msg in console_messages if msg.get("type") == "error"]
    overflow_nodes = metrics.get("overflow_nodes") or []
    checks = {
        "not_blank": int(metrics.get("text_length") or 0) > 20,
        "no_horizontal_overflow": not overflow_nodes,
        "critical_regions_present": not metrics.get("critical_missing") and not metrics.get("critical_not_visible"),
        "no_framework_overlay": not bool(metrics.get("framework_overlay")),
        "console_errors": error_messages,
    }
    ok = bool(checks["not_blank"] and checks["no_horizontal_overflow"] and checks["critical_regions_present"] and checks["no_framework_overlay"] and not error_messages)
    return {
        "surface": item.get("surface"),
        "viewport": item.get("viewport"),
        "route": item.get("route"),
        "url": target_url,
        "path": str(screenshot_path.resolve()),
        "ok": ok,
        "metrics": metrics,
        "checks": checks,
    }


def _capture_selected_project_surface(
    browser: Any,
    item: dict[str, Any],
    base_url: str,
    report_dir: Path,
    timeout_ms: int,
    project_name: str,
) -> dict[str, Any]:
    viewport = {"width": int(item["width"]), "height": int(item["height"])}
    page = browser.new_page(viewport=viewport)
    console_messages: list[dict[str, str]] = []
    page.on(
        "console",
        lambda msg: console_messages.append({"type": msg.type, "text": msg.text})
        if msg.type in {"error", "warning"}
        else None,
    )
    try:
        target_url = urljoin(base_url + "/", str(item.get("route", "/")).lstrip("/"))
        page.goto(target_url, wait_until="domcontentloaded", timeout=timeout_ms)
        page.wait_for_function(
            "window.AI_MUSIC_API_TOKEN && typeof api === 'function' && typeof selectProject === 'function'",
            timeout=timeout_ms,
        )
        page.evaluate("([name]) => selectProject(name, false)", [project_name])
        page.wait_for_timeout(700)
        console_view = str(item.get("console_view") or "")
        if console_view:
            page.evaluate("([view]) => { if (typeof setConsoleView === 'function') setConsoleView(view); }", [console_view])
            page.wait_for_timeout(500)
        filename = f"{item['surface']}_{item['viewport']}.png"
        screenshot_path = report_dir / filename
        page.screenshot(path=str(screenshot_path), full_page=True)
        metrics = page.evaluate(
            """critical => {
              const doc = document.documentElement;
              const body = document.body;
              const findNodes = name => {
                const nodes = [];
                const byId = document.getElementById(name);
                if (byId) nodes.push(byId);
                nodes.push(...Array.from(document.querySelectorAll(`.${CSS.escape(name)}`)));
                try {
                  nodes.push(...Array.from(document.querySelectorAll(name)));
                } catch (err) {}
                return Array.from(new Set(nodes));
              };
              const visible = name => {
                return findNodes(name).some(node => {
                  const rect = node.getBoundingClientRect();
                  return rect.width > 0 && rect.height > 0;
                });
              };
              const scrollWidth = Math.max(doc.scrollWidth || 0, body ? body.scrollWidth || 0 : 0);
              const clientWidth = doc.clientWidth || window.innerWidth || 0;
              const selectedProject = (typeof currentProject !== "undefined" ? currentProject : "") || "";
              const topProject = (document.getElementById("topCurrentProject") || {}).innerText || "";
              const overflowNodes = Array.from(document.querySelectorAll("body *"))
                .map(node => {
                  const rect = node.getBoundingClientRect();
                  return {
                    tag: node.tagName,
                    id: node.id || "",
                    class_name: typeof node.className === "string" ? node.className.slice(0, 80) : "",
                    text: ((node.innerText || node.textContent || "").trim()).slice(0, 80),
                    left: rect.left,
                    right: rect.right,
                    width: rect.width
                  };
                })
                .filter(item => item.width > 0 && (item.right > window.innerWidth + 2 || item.left < -2))
                .slice(0, 20);
              return {
                title: document.title || "",
                selected_project: selectedProject,
                top_project: topProject,
                body_view: body ? body.dataset.consoleView || "" : "",
                text_length: ((body && body.innerText) || "").trim().length,
                scroll_width: scrollWidth,
                client_width: clientWidth,
                overflow_nodes: overflowNodes,
                critical_missing: critical.filter(id => !findNodes(id).length),
                critical_not_visible: critical.filter(id => findNodes(id).length && !visible(id)),
                framework_overlay: Boolean(document.querySelector("[data-nextjs-dialog-overlay], vite-error-overlay, .webpack-dev-server-client-overlay"))
              };
            }""",
            item.get("critical_regions", []),
        )
    finally:
        page.close()

    error_messages = [msg for msg in console_messages if msg.get("type") == "error"]
    overflow_nodes = metrics.get("overflow_nodes") or []
    top_project = str(metrics.get("top_project") or "").strip()
    selected = bool(metrics.get("selected_project")) or (bool(top_project) and top_project != "未选择项目")
    checks = {
        "project_selected": selected,
        "not_blank": int(metrics.get("text_length") or 0) > 20,
        "no_horizontal_overflow": not overflow_nodes,
        "critical_regions_present": not metrics.get("critical_missing") and not metrics.get("critical_not_visible"),
        "no_framework_overlay": not bool(metrics.get("framework_overlay")),
        "console_errors": error_messages,
    }
    ok = bool(
        checks["project_selected"]
        and checks["not_blank"]
        and checks["no_horizontal_overflow"]
        and checks["critical_regions_present"]
        and checks["no_framework_overlay"]
        and not error_messages
    )
    return {
        "surface": item.get("surface"),
        "viewport": item.get("viewport"),
        "route": item.get("route"),
        "console_view": item.get("console_view"),
        "url": target_url,
        "path": str(screenshot_path.resolve()),
        "ok": ok,
        "metrics": metrics,
        "checks": checks,
    }


def _write_console_screenshot_report(report_dir: Path, report: dict[str, Any]) -> dict[str, Any]:
    report_dir.mkdir(parents=True, exist_ok=True)
    report = _jsonable(report)
    report_json = report_dir / "layout_report.json"
    report_md = report_dir / "layout_report.md"
    report["report_json"] = str(report_json.resolve())
    report["report_md"] = str(report_md.resolve())
    report_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        f"# {report.get('title') or '控制台截图巡检报告'}",
        "",
        f"- 状态：{report.get('status')}",
        f"- 结果：{report.get('summary')}",
        f"- 地址：{report.get('base_url')}",
        f"- 报告目录：{report.get('report_dir')}",
        "",
        "## 截图结果",
    ]
    captures = report.get("captures") or []
    if captures:
        for item in captures:
            lines.append(f"- {item.get('surface')} / {item.get('viewport')}：{'通过' if item.get('ok') else '需检查'}")
            lines.append(f"  - 文件：{item.get('path')}")
            checks = item.get("checks") or {}
            if checks.get("console_errors"):
                lines.append(f"  - 控制台错误：{len(checks.get('console_errors') or [])}")
    else:
        lines.append("- 未生成截图。")
    if report.get("errors"):
        lines.extend(["", "## 错误", *[f"- {item}" for item in report.get("errors", [])]])
    report_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def _ui_check(key: str, label: str, html: str, markers: list[str]) -> dict[str, Any]:
    missing = [marker for marker in markers if marker not in html]
    return {
        "key": key,
        "label": label,
        "ok": not missing,
        "summary": "关键结构存在。" if not missing else f"缺少：{', '.join(missing)}",
        "details": {"missing": missing, "markers": markers},
    }


def save_model_config(workspace: Path, provider_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    name = _normalize_model_provider_name(str(provider_name or payload.get("name") or ""))
    guide = workflow.MODEL_SETUP_GUIDES.get(name, {})
    env_name = _normalize_env_name(str(payload.get("api_key_env") or guide.get("env") or _default_model_key_env(name)))
    api_key = str(payload.get("api_key") or "").strip()
    model = str(payload.get("model") or guide.get("model_default") or "").strip()
    base_url = str(payload.get("base_url") or MODEL_BASE_URL_DEFAULTS.get(name, "")).strip()
    enabled = bool(payload.get("enabled", True))

    if not model:
        raise ValueError("请填写模型 ID。")
    if name not in {"gemini", "claude"} and not base_url:
        raise ValueError("请填写 Base URL。")

    config_path = workspace / "config.yaml"
    if config_path.exists():
        config = json.loads(config_path.read_text(encoding="utf-8"))
    else:
        config = {}
    if not isinstance(config, dict):
        raise ValueError("config.yaml 格式不正确")
    models = config.setdefault("models", {})
    if not isinstance(models, dict):
        models = {}
        config["models"] = models

    model_config: dict[str, Any] = {
        "enabled": enabled,
        "api_key_env": env_name,
        "api_key": f"${{{env_name}}}",
        "model": model,
    }
    if base_url:
        model_config["base_url"] = base_url
    models[name] = model_config
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    secrets_path = None
    if api_key:
        secrets_path = save_local_secrets(workspace, {env_name: api_key})
    return {
        "status": "saved",
        "provider": name,
        "api_key_saved": bool(api_key),
        "api_key_env": env_name,
        "config_path": str(config_path.resolve()),
        "secrets_path": str(secrets_path.resolve()) if secrets_path else "",
        "models": workflow.check_models(workspace),
    }


def _normalize_model_provider_name(name: str) -> str:
    normalized = re.sub(r"[^a-z0-9_]+", "_", name.strip().lower()).strip("_")
    if not normalized:
        raise ValueError("请填写模型名称。")
    if normalized == "mock" or normalized.startswith("mock_"):
        raise ValueError("mock 是系统保留名称，请换一个模型名称。")
    return normalized


def _normalize_env_name(name: str) -> str:
    normalized = re.sub(r"[^A-Z0-9_]+", "_", name.strip().upper()).strip("_")
    if not normalized or not re.match(r"^[A-Z_][A-Z0-9_]*$", normalized):
        raise ValueError("API Key 环境变量名不合法。")
    return normalized


def _default_model_key_env(provider_name: str) -> str:
    safe = re.sub(r"[^A-Z0-9_]+", "_", provider_name.strip().upper()).strip("_") or "MODEL"
    return f"CUSTOM_{safe}_API_KEY"


def set_model_routing(workspace: Path, payload: dict[str, Any]) -> dict[str, Any]:
    current = workflow.model_routing_status(workspace)
    available = {item["name"] for item in current.get("active_providers", [])}
    allowed = set(workflow.MODEL_ROUTING_PURPOSES.keys())
    updates: dict[str, str] = {}
    for purpose in allowed:
        if purpose not in payload:
            continue
        provider_name = str(payload.get(purpose) or "").strip()
        if provider_name and provider_name not in available:
            label = workflow.MODEL_ROUTING_PURPOSES[purpose]["label"]
            raise ValueError(f"{label} 当前不可用的模型：{provider_name}")
        updates[purpose] = provider_name

    path = workspace / "config.yaml"
    if path.exists():
        config = json.loads(path.read_text(encoding="utf-8"))
    else:
        config = {}
    if not isinstance(config, dict):
        raise ValueError("config.yaml 格式不正确")
    routing = config.setdefault("model_routing", {})
    if not isinstance(routing, dict):
        routing = {}
        config["model_routing"] = routing
    for purpose, provider_name in updates.items():
        if provider_name:
            routing[purpose] = provider_name
        else:
            routing.pop(purpose, None)
    path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return get_model_routing(workspace)


def collect_artifacts(project: Path) -> list[dict[str, Any]]:
    patterns = [
        ("文档", "04_docs", "*.docx"),
        ("Suno", "05_suno", "*.json"),
        ("音频", "05_suno", "*.mp3"),
        ("成品", "06_final", "*"),
        ("歌词", "03_lyrics", "*.md"),
        ("方案", "02_strategy", "*.md"),
    ]
    artifacts = []
    for label, folder, pattern in patterns:
        base = project / folder
        if not base.exists():
            continue
        for path in sorted(base.rglob(pattern), key=lambda item: item.stat().st_mtime, reverse=True)[:20]:
            meta = artifact_meta(label, path)
            artifacts.append(
                {
                    "type": label,
                    "group": meta["group"],
                    "purpose": meta["purpose"],
                    "priority": meta["priority"],
                    "name": path.name,
                    "path": str(path),
                    "size": path.stat().st_size,
                    "updated_at": path.stat().st_mtime,
                }
            )
    return sorted(artifacts, key=lambda item: (item["priority"], -float(item["updated_at"])))[:60]


ARTIFACT_CABINET_DEFS = [
    {
        "key": "creative_text",
        "label": "创作文本",
        "purpose": "方案、歌词候选和最终歌词，适合审核文字方向。",
        "primary_action": "查看方案/歌词",
        "empty_text": "还没有方案或歌词文档。",
        "groups": {"创作方案", "歌词文件"},
    },
    {
        "key": "suno_package",
        "label": "Suno 制作",
        "purpose": "Suno 描述、标签、歌词排版和自动化任务数据。",
        "primary_action": "打开制作包",
        "empty_text": "还没有生成 Suno 制作包。",
        "groups": {"Suno 制作包"},
    },
    {
        "key": "audio_review",
        "label": "音频听审",
        "purpose": "候选音频、听审报告和下载结果，用于试听与定稿判断。",
        "primary_action": "试听音频",
        "empty_text": "还没有可试听的候选音频。",
        "groups": {"音频候选", "听审报告"},
    },
    {
        "key": "final_archive",
        "label": "定稿归档",
        "purpose": "最终成品和归档材料，用于交付与后续查找。",
        "primary_action": "查看定稿",
        "empty_text": "还没有最终定稿文件。",
        "groups": {"最终归档"},
    },
    {
        "key": "review_learning",
        "label": "复盘学习",
        "purpose": "项目复盘、评分和可学习反馈；只有通过学习审核后才影响未来风格。",
        "primary_action": "查看复盘",
        "empty_text": "还没有复盘或学习样本材料。",
        "groups": {"项目复盘"},
    },
    {
        "key": "debug_data",
        "label": "调试数据",
        "purpose": "浏览器自动化、下载状态和过程 JSON；排查问题时再看。",
        "primary_action": "查看调试数据",
        "empty_text": "暂无调试数据。",
        "groups": {"Suno 数据"},
    },
]


def build_artifact_groups(artifacts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: list[dict[str, Any]] = []
    used: set[int] = set()
    for definition in ARTIFACT_CABINET_DEFS:
        wanted = set(definition["groups"])
        indexed_items = [
            (index, item)
            for index, item in enumerate(artifacts)
            if index not in used and str(item.get("group") or item.get("type") or "") in wanted
        ]
        used.update(index for index, _item in indexed_items)
        items = [item for _index, item in indexed_items]
        groups.append(
            {
                "key": definition["key"],
                "label": definition["label"],
                "purpose": definition["purpose"],
                "primary_action": definition["primary_action"],
                "empty_text": definition["empty_text"],
                "count": len(items),
                "items": items[:8],
            }
        )
    other_items = [item for index, item in enumerate(artifacts) if index not in used]
    if other_items:
        groups.append(
            {
                "key": "other",
                "label": "其它文件",
                "purpose": "其它过程文件和辅助材料。",
                "primary_action": "打开文件",
                "empty_text": "暂无其它文件。",
                "count": len(other_items),
                "items": other_items[:8],
            }
        )
    return groups


def artifact_current_group_keys(stage: str) -> set[str]:
    if stage in {"created", "strategy_ready", "lyrics_candidates_ready", "lyrics_review_ready", "lyrics_final_ready"}:
        return {"creative_text"}
    if stage == "suno_prompt_ready":
        return {"suno_package", "creative_text"}
    if stage in {"suno_browser_task_ready", "suno_generation_submitted", "suno_results_ready", "suno_waiting_for_audio", "suno_browser_needs_attention"}:
        return {"suno_package", "audio_review"}
    if stage == "suno_ranked":
        return {"audio_review"}
    if stage == "suno_final_approved":
        return {"final_archive", "review_learning", "audio_review"}
    if stage in {"learning_review_ready", "archived"}:
        return {"review_learning", "final_archive"}
    return {"creative_text", "suno_package", "audio_review"}


def artifact_group_count(group: dict[str, Any]) -> int:
    try:
        return int(group.get("count") or len(group.get("items") or []))
    except (TypeError, ValueError):
        return len(group.get("items") or [])


def build_artifact_layers(groups: list[dict[str, Any]], stage: str) -> list[dict[str, Any]]:
    debug_keys = {"debug_data", "other"}
    non_empty = [group for group in groups if artifact_group_count(group) > 0 or group.get("items")]
    current_keys = artifact_current_group_keys(stage)
    current_groups = [group for group in non_empty if str(group.get("key") or "") in current_keys and str(group.get("key") or "") not in debug_keys]
    history_groups = [group for group in non_empty if str(group.get("key") or "") not in debug_keys]
    debug_groups = [group for group in non_empty if str(group.get("key") or "") in debug_keys]
    if not current_groups:
        current_groups = history_groups[:2]
    return [
        {
            "key": "current",
            "label": "当前阶段相关",
            "hint": "优先看这里：只显示当前流程最可能要用的文件。",
            "groups": current_groups,
        },
        {
            "key": "history",
            "label": "全部历史产物",
            "hint": "方案、歌词、制作包、音频、定稿和复盘材料的完整索引。",
            "groups": history_groups,
        },
        {
            "key": "debug",
            "label": "调试与自动化数据",
            "hint": "浏览器任务、结果 JSON 和其它过程文件，排查问题时再展开。",
            "groups": debug_groups,
        },
    ]


def artifact_meta(label: str, path: Path) -> dict[str, Any]:
    name = path.name.lower()
    suffix = path.suffix.lower()
    if suffix in {".mp3", ".wav", ".m4a", ".flac"}:
        return {"group": "音频候选", "purpose": "用于试听、听审和最终定稿", "priority": 10}
    if "project_review" in name:
        return {"group": "项目复盘", "purpose": "定稿后的制作判断、评分和可学习反馈", "priority": 15}
    if "suno_selection_report" in name or "selection" in name:
        return {"group": "听审报告", "purpose": "汇总候选音频与听审信息", "priority": 20}
    if "suno_prompt" in name or "prompt_package" in name:
        return {"group": "Suno 制作包", "purpose": "复制到 Suno 的描述、标签和歌词排版", "priority": 30}
    if "lyrics" in name or label == "歌词":
        return {"group": "歌词文件", "purpose": "查看候选歌词、定稿歌词和模型来源", "priority": 40}
    if "strategy" in name or label == "方案":
        return {"group": "创作方案", "purpose": "查看歌曲方向、结构和编曲策略", "priority": 50}
    if label == "成品":
        return {"group": "最终归档", "purpose": "保存最终版本、复盘和归档材料", "priority": 60}
    if label == "Suno":
        return {"group": "Suno 数据", "purpose": "记录自动化生成和下载状态", "priority": 70}
    return {"group": label or "其它文件", "purpose": "项目过程产物", "priority": 90}


def read_recent_logs(project: Path, limit: int = 12) -> list[dict[str, Any]]:
    log_path = project / "logs" / "workflow.log"
    if not log_path.exists():
        return []
    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-limit:]
    logs = []
    for line in lines:
        try:
            logs.append(json.loads(line))
        except json.JSONDecodeError:
            logs.append({"event": "raw", "payload": line})
    return logs


TIMELINE_EVENT_META = {
    "create_project": ("需求入库", "记录项目需求和制作人风格库上下文", "created"),
    "make_strategy": ("创作方案生成", "生成歌曲方向、结构和编曲策略", "model"),
    "write_lyrics": ("歌词初稿生成", "生成多版本歌词候选", "model"),
    "polish_lyrics": ("歌词候选整理", "整理候选歌词和审核文档", "model"),
    "apply_review": ("歌词定稿", "根据审核意见确认最终歌词", "decision"),
    "make_suno_prompt": ("Suno 制作包生成", "生成 Suno 描述、标签和歌词排版", "model"),
    "revise_suno_prompt": ("Suno 制作包调整", "根据反馈修订提示词", "decision"),
    "generate_suno": ("Suno 出歌任务", "创建出歌任务或网页自动化任务", "suno"),
    "run_suno_browser": ("Suno 网页执行", "执行或预演网页自动化流程", "suno"),
    "run_suno_browser_error": ("Suno 网页执行停住", "网页自动化需要处理", "blocked"),
    "poll_suno_results": ("Suno 结果检查", "检查是否已有可下载音频", "suno"),
    "import_suno_results": ("Suno 结果导入", "导入音频结果和批次信息", "suno"),
    "rank_suno": ("成品听审材料", "下载全部音频并生成听审材料", "review"),
    "feishu_event_review": ("审核反馈处理", "处理制作人审核意见", "decision"),
    "project_chat_action": ("制作人对话处理", "处理 App 或飞书中的制作人消息", "decision"),
    "suno_audio_review_approved": ("音频听审通过", "制作人确认音频方向", "decision"),
    "suno_final_selection_saved": ("最终定稿选择", "保存最终候选歌曲和文件", "decision"),
    "write_project_review": ("项目复盘保存", "保存定稿复盘和结构化反馈", "decision"),
    "submit_project_learning_review": ("学习样本审核", "推送拟学习资料给制作人审核", "review"),
    "archive_project_to_producer_library": ("归档到风格库", "归档项目；学习记忆只在学习审核通过后更新", "archive"),
    "learning_review_rejected": ("学习样本拒绝", "制作人确认本项目不进入学习记忆", "decision"),
    "learning_review_feedback": ("学习样本反馈", "制作人反馈拟学习资料需要调整", "decision"),
    "learning_review_approved": ("学习样本通过", "制作人确认本项目进入学习记忆", "decision"),
    "create_project_branch": ("创建分支项目", "从流程节点开启独立分支", "decision"),
    "branch_created": ("分支项目建立", "分支项目已创建", "created"),
}


def build_project_timeline(state: dict[str, Any], logs: list[dict[str, Any]]) -> dict[str, Any]:
    items = []
    model_sources: list[str] = []
    existing_events = {str(log.get("event") or "") for log in logs if isinstance(log, dict)}
    timeline_logs = _state_backfilled_timeline_logs(state, existing_events) + logs
    for log in timeline_logs:
        item = timeline_item_from_log(log, state)
        if not item:
            continue
        items.append(item)
        if item.get("model") and item["model"] not in model_sources:
            model_sources.append(item["model"])
    if not items:
        items.append(
            {
                "time": str(state.get("created_at") or ""),
                "event": "created",
                "title": "项目已创建",
                "summary": "等待开始生成创作方案。",
                "tone": "idle",
                "stage": str(state.get("stage") or "created"),
                "decisions": [],
                "files": [],
            }
        )
    decision_items = [item for item in items if item.get("is_decision")]
    return {
        "items": items[-40:],
        "decision_count": len(decision_items),
        "model_sources": model_sources,
        "audit_summary": _timeline_audit_summary(items),
        "filters": _timeline_filters(items),
        "final_decision": decision_items[-1] if decision_items else {},
        "decision_highlights": [_timeline_decision_highlight(item) for item in decision_items[-6:]],
    }


def _state_backfilled_timeline_logs(state: dict[str, Any], existing_events: set[str]) -> list[dict[str, Any]]:
    """Backfill durable timeline milestones for legacy projects with sparse logs."""
    created_at = str(state.get("created_at") or state.get("updated_at") or "")
    updated_at = str(state.get("updated_at") or created_at)
    stage = str(state.get("stage") or "created")
    rows: list[dict[str, Any]] = []

    def add(event: str, payload: dict[str, Any], time_value: str | None = None) -> None:
        if event in existing_events:
            return
        rows.append(
            {
                "time": time_value or updated_at or created_at,
                "event": event,
                "payload": {**payload, "stage": payload.get("stage") or stage},
            }
        )

    if not existing_events:
        add(
            "create_project",
            {
                "stage": "created",
                "producer_context_files": (state.get("producer_style_library") or {}).get("file_count", 0),
            },
            created_at,
        )

    strategy = state.get("strategy", {}) if isinstance(state.get("strategy"), dict) else {}
    if strategy.get("text") or strategy.get("docx") or strategy.get("batch_dir"):
        add(
            "make_strategy",
            {
                "stage": "strategy_ready",
                "provider": strategy.get("provider") or strategy.get("model") or "",
                "docx": strategy.get("docx") or "",
                "batch_dir": strategy.get("batch_dir") or "",
                "summary": "已生成创作方案。",
            },
        )

    lyrics = state.get("lyrics", {}) if isinstance(state.get("lyrics"), dict) else {}
    if lyrics.get("candidates") or lyrics.get("top3") or lyrics.get("candidates_batch_dir"):
        add(
            "write_lyrics",
            {
                "stage": "lyrics_candidates_ready",
                "count": len(lyrics.get("candidates") or []),
                "batch_dir": lyrics.get("candidates_batch_dir") or "",
                "summary": "已生成歌词候选。",
            },
        )
    if lyrics.get("review_docx") or lyrics.get("review_batch_dir"):
        add(
            "polish_lyrics",
            {
                "stage": "lyrics_review_ready",
                "docx": lyrics.get("review_docx") or "",
                "batch_dir": lyrics.get("review_batch_dir") or "",
                "summary": "已整理歌词审核材料。",
            },
        )
    if lyrics.get("final") or lyrics.get("final_docx"):
        add(
            "apply_review",
            {
                "stage": "lyrics_final_ready",
                "model": lyrics.get("final_model") or "",
                "docx": lyrics.get("final_docx") or "",
                "review_notes": lyrics.get("review_notes") or "由历史项目状态补齐。",
            },
        )

    suno = state.get("suno", {}) if isinstance(state.get("suno"), dict) else {}
    prompt_package = suno.get("prompt_package", {}) if isinstance(suno.get("prompt_package"), dict) else {}
    if prompt_package or suno.get("prompt_docx") or suno.get("prompt_batch_dir"):
        add(
            "make_suno_prompt",
            {
                "stage": "suno_prompt_ready",
                "prompt_model": prompt_package.get("prompt_model") or suno.get("prompt_model") or "",
                "docx": suno.get("prompt_docx") or "",
                "batch_dir": suno.get("prompt_batch_dir") or "",
                "summary": "已生成 Suno 制作包。",
            },
        )

    batches = suno.get("batches", []) if isinstance(suno.get("batches"), list) else []
    latest_batch = batches[-1] if batches and isinstance(batches[-1], dict) else {}
    if batches or suno.get("current_batch_dir"):
        add(
            "generate_suno",
            {
                "stage": "suno_browser_task_ready" if latest_batch.get("task_file") else "suno_generation_submitted",
                "status": latest_batch.get("status") or "",
                "task_file": latest_batch.get("task_file") or "",
                "batch_dir": latest_batch.get("batch_dir") or suno.get("current_batch_dir") or "",
                "summary": "已创建 Suno 出歌任务。",
            },
        )
    if suno.get("browser_automation_plan"):
        add(
            "run_suno_browser",
            {
                "stage": "suno_browser_task_ready",
                "plan": suno.get("browser_automation_plan") or "",
                "task_file": latest_batch.get("task_file") or "",
                "summary": "已生成 Suno 网页执行计划。",
            },
        )
    if suno.get("downloads") or suno.get("latest_report") or suno.get("candidates"):
        add(
            "rank_suno",
            {
                "stage": "suno_ranked",
                "docx": suno.get("latest_report") or "",
                "downloads": suno.get("downloads") or [],
                "summary": "已整理成品听审材料。",
            },
        )

    final_selection = suno.get("final_selection", {}) if isinstance(suno.get("final_selection"), dict) else {}
    if final_selection.get("selections"):
        add(
            "suno_final_selection_saved",
            {
                "stage": "suno_final_approved",
                "selections": final_selection.get("selections") or [],
                "notes": final_selection.get("notes") or final_selection.get("reason") or "",
                "final_dir": final_selection.get("final_dir") or "",
            },
        )

    final_review = state.get("final_review", {}) if isinstance(state.get("final_review"), dict) else {}
    if final_review.get("path") or final_review.get("structured_path"):
        add(
            "write_project_review",
            {
                "stage": "suno_final_approved",
                "review_path": final_review.get("path") or "",
                "structured_path": final_review.get("structured_path") or "",
            },
        )

    archive = state.get("archive", {}) if isinstance(state.get("archive"), dict) else {}
    producer_library = archive.get("producer_library", {}) if isinstance(archive.get("producer_library"), dict) else {}
    if producer_library.get("path"):
        add(
            "archive_project_to_producer_library",
            {
                "stage": "suno_final_approved",
                "archive_path": producer_library.get("path") or "",
                "learning": state.get("learning_review") or {},
            },
        )

    return rows


def timeline_item_from_log(log: dict[str, Any], state: dict[str, Any] | None = None) -> dict[str, Any] | None:
    if not isinstance(log, dict):
        return None
    event = str(log.get("event") or "raw")
    payload = log.get("payload", {}) if isinstance(log.get("payload"), dict) else {}
    if event == "apply_review":
        payload = _timeline_apply_review_payload(payload, state or {})
    title, default_summary, category = TIMELINE_EVENT_META.get(event, (EVENT_LABELS.get(event, event), "记录了一次流程动作", "event"))
    model = _timeline_model(payload)
    decisions = _timeline_decisions(event, payload)
    files = _timeline_files(payload)
    summary = _timeline_summary(event, payload, default_summary)
    decision_summary = _timeline_decision_summary(event, payload, decisions)
    channel_label = _timeline_channel_label(event, payload)
    decision_kind = _timeline_decision_kind(event, payload)
    learning_effect = _timeline_learning_effect(event, payload)
    filter_tags = _timeline_filter_tags(event, category, channel_label, decision_kind, learning_effect)
    review_target = _timeline_review_target(event, payload, decision_kind)
    return {
        "time": str(log.get("time") or payload.get("time") or ""),
        "event": event,
        "title": title,
        "summary": _clip_text(_safe_timeline_text(summary), 180),
        "category": category,
        "tone": _timeline_tone(category, event),
        "stage": _safe_timeline_text(payload.get("stage") or ""),
        "model": model,
        "decisions": decisions,
        "files": files,
        "is_decision": category == "decision" or bool(decisions),
        "decision_summary": decision_summary,
        "channel_label": channel_label,
        "decision_kind": decision_kind,
        "learning_effect": learning_effect,
        "filter_tags": filter_tags,
        "review_target": review_target,
        "review_target_label": _timeline_review_target_label(review_target),
    }


def _timeline_filters(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    specs = [
        ("all", "全部", "查看全部流程记录"),
        ("review", "审核决策", "只看审核、听审、定稿和制作人决策"),
        ("feishu", "飞书消息", "只看飞书移动端处理记录"),
        ("learning", "学习相关", "只看学习样本审核和学习记忆影响"),
        ("model", "模型生成", "只看模型生成文本或制作包"),
        ("suno", "Suno/音频", "只看 Suno 出歌、音频导入和听审"),
        ("archive", "归档复盘", "只看复盘、归档和分支记录"),
    ]
    rows = []
    for key, label, hint in specs:
        count = len(items) if key == "all" else sum(1 for item in items if key in item.get("filter_tags", []))
        rows.append({"key": key, "label": label, "hint": hint, "count": count})
    return rows


def _timeline_filter_tags(event: str, category: str, channel_label: str, decision_kind: str, learning_effect: str) -> list[str]:
    tags = {"all"}
    if category == "model" or event in {"make_strategy", "write_lyrics", "make_suno_prompt"}:
        tags.add("model")
    if category == "review" or category == "decision" or decision_kind:
        tags.add("review")
    if channel_label == "App 内审核":
        tags.add("app")
        tags.add("review")
    if "飞书" in channel_label:
        tags.add("feishu")
    if decision_kind == "学习样本" or learning_effect:
        tags.add("learning")
    if category == "suno" or decision_kind in {"听审反馈", "听审定稿", "Suno 制作包"} or event.startswith("suno_") or "suno" in event:
        tags.add("suno")
    if category == "archive" or event in {"write_project_review", "archive_project_to_producer_library", "create_project_branch", "branch_created"}:
        tags.add("archive")
    return sorted(tags)


def _timeline_review_target(event: str, payload: dict[str, Any], decision_kind: str) -> str:
    action = payload.get("action", {}) if isinstance(payload.get("action"), dict) else payload.get("action")
    action_text = str(action.get("type") if isinstance(action, dict) else action or "")
    stage = str(payload.get("stage") or "")
    source = " ".join([event, action_text, stage, decision_kind])
    if "learning_review" in source or event in {"submit_project_learning_review", "learning_review_rejected", "learning_review_feedback", "learning_review_approved"}:
        return "learning"
    if "suno_final_selection" in source or decision_kind == "听审定稿" or event in {"write_project_review", "archive_project_to_producer_library"}:
        return "final"
    if "suno_audio" in source or "suno_ranked" in source or decision_kind == "听审反馈":
        return "audio"
    if "lyrics" in source or stage == "lyrics_review_ready" or decision_kind == "歌词审核":
        return "lyrics"
    if "suno_prompt" in source or decision_kind == "Suno 制作包":
        return "suno_prompt"
    return ""


def _timeline_review_target_label(target: str) -> str:
    return {
        "lyrics": "歌词审核",
        "suno_prompt": "Suno 制作包审核",
        "audio": "听审工作台",
        "learning": "学习样本审核",
        "final": "定稿复盘区",
    }.get(target, "")


def _timeline_audit_summary(items: list[dict[str, Any]]) -> dict[str, Any]:
    channels: list[str] = []
    app_review_count = 0
    feishu_review_count = 0
    learning_decision_count = 0
    for item in items:
        channel = str(item.get("channel_label") or "").strip()
        if channel and channel not in channels:
            channels.append(channel)
        if channel == "App 内审核":
            app_review_count += 1
        if channel == "飞书移动端":
            feishu_review_count += 1
        if str(item.get("decision_kind") or "") == "学习样本":
            learning_decision_count += 1
    return {
        "channels": channels,
        "app_review_count": app_review_count,
        "feishu_review_count": feishu_review_count,
        "learning_decision_count": learning_decision_count,
        "summary": _timeline_audit_summary_text(app_review_count, feishu_review_count, learning_decision_count, channels),
    }


def _timeline_audit_summary_text(app_count: int, feishu_count: int, learning_count: int, channels: list[str]) -> str:
    if not channels:
        return "暂无审核或学习决策记录。"
    parts = []
    if app_count:
        parts.append(f"App 内 {app_count} 次")
    if feishu_count:
        parts.append(f"飞书 {feishu_count} 次")
    if learning_count:
        parts.append(f"学习样本 {learning_count} 个决策点")
    return "；".join(parts) + "。"


def _timeline_channel_label(event: str, payload: dict[str, Any]) -> str:
    message_id = str(payload.get("message_id") or "")
    if event == "feishu_event_review":
        return "App 内审核" if message_id.startswith("app_review_") else "飞书移动端"
    if event == "project_chat_action":
        return "App 内对话" if message_id.startswith("app_chat_") else "飞书移动端"
    if event == "sync_feishu_workspace":
        return "飞书移动端"
    if event in {"submit_project_learning_review", "learning_review_rejected", "learning_review_feedback", "learning_review_approved"}:
        return "学习样本审核"
    if event in {"send_lyrics_review", "send_suno_review", "rank_suno"}:
        return "双链路审核"
    return "本地流程"


def _timeline_decision_kind(event: str, payload: dict[str, Any]) -> str:
    if event in {"submit_project_learning_review", "learning_review_rejected", "learning_review_feedback", "learning_review_approved"}:
        return "学习样本"
    if event in {"suno_audio_review_approved", "suno_final_selection_saved"}:
        return "听审定稿"
    if event in {"feishu_event_review", "project_chat_action", "sync_feishu_workspace"}:
        action = payload.get("action", {}) if isinstance(payload.get("action"), dict) else payload.get("action")
        action_text = str(action.get("type") if isinstance(action, dict) else action or "")
        if "learning_review" in action_text:
            return "学习样本"
        if "suno_audio" in action_text or "final" in action_text:
            return "听审反馈"
        if "lyrics" in action_text:
            return "歌词审核"
        if "suno" in action_text:
            return "Suno 制作包"
        return "项目沟通"
    if event in {"apply_review", "send_lyrics_review"}:
        return "歌词审核"
    if event in {"send_suno_review", "revise_suno_prompt"}:
        return "Suno 制作包"
    return ""


def _timeline_learning_effect(event: str, payload: dict[str, Any]) -> str:
    if event == "learning_review_approved":
        return "会影响后续创作偏好。"
    if event == "learning_review_rejected":
        return "不会进入学习记忆，不影响后续创作偏好。"
    if event == "learning_review_feedback":
        return "仅记录反馈，暂不进入学习记忆。"
    if event == "submit_project_learning_review":
        return "等待制作人确认，通过前不会进入学习记忆。"
    if event == "archive_project_to_producer_library":
        learning = payload.get("learning", {}) if isinstance(payload.get("learning"), dict) else {}
        if learning.get("status") == "learning_memory_updated":
            return "已写入学习记忆，会影响后续创作偏好。"
        return "仅归档项目资料，不写入学习记忆。"
    return ""


def _timeline_decision_summary(event: str, payload: dict[str, Any], decisions: list[str]) -> dict[str, str]:
    if event == "suno_final_selection_saved":
        selection_text = _timeline_selection_text(payload)
        return _safe_timeline_summary(
            {
                "label": "最终选择",
                "decision": selection_text or "已保存最终候选",
                "impact": "已保存最终成品文件，项目进入定稿和复盘阶段。",
                "next_action": "保存复盘，或提交学习样本审核。",
                "tone": "ready",
            }
        )
    if event == "archive_project_to_producer_library":
        learning = payload.get("learning", {}) if isinstance(payload.get("learning"), dict) else {}
        learned = learning.get("status") == "learning_memory_updated"
        return _safe_timeline_summary(
            {
                "label": "归档决定",
                "decision": "已归档项目",
                "impact": "项目资料已归档；已写入学习记忆。" if learned else "项目资料已归档；不写入学习记忆。",
                "next_action": "后续创作会参考学习画像。" if learned else "如需用于后续学习，请单独提交学习样本审核。",
                "tone": "ready",
            }
        )
    if event == "submit_project_learning_review":
        return _safe_timeline_summary(
            {
                "label": "学习样本审核",
                "decision": "等待制作人确认是否纳入学习",
                "impact": "通过前不会写入制作人学习记忆。",
                "next_action": "在 App 或飞书里通过、反馈或拒绝学习样本。",
                "tone": "waiting",
            }
        )
    if event == "learning_review_rejected":
        return _safe_timeline_summary(
            {
                "label": "学习样本决定",
                "decision": "不加入学习记忆",
                "impact": "本项目只保留归档，不影响后续创作偏好。",
                "next_action": "可继续归档项目文件，或重新提交学习样本审核。",
                "tone": "ready",
            }
        )
    if event == "learning_review_approved":
        return _safe_timeline_summary(
            {
                "label": "学习样本决定",
                "decision": "加入学习记忆",
                "impact": "本项目会进入制作人学习画像，影响后续创作偏好。",
                "next_action": "后续新项目会优先参考这次定稿和复盘。",
                "tone": "ready",
            }
        )
    if event == "write_project_review":
        return _safe_timeline_summary(
            {
                "label": "复盘记录",
                "decision": "已保存项目复盘",
                "impact": "复盘可用于归档；是否进入学习记忆仍需单独审核。",
                "next_action": "提交学习样本审核，或仅归档项目。",
                "tone": "ready",
            }
        )
    if decisions:
        return _safe_timeline_summary(
            {
                "label": "流程决定",
                "decision": decisions[0],
                "impact": "该决定会影响后续生成、审核或归档走向。",
                "next_action": "查看当前阶段推荐操作。",
                "tone": "ready",
            }
        )
    return {}


def _timeline_decision_highlight(item: dict[str, Any]) -> dict[str, str]:
    summary = item.get("decision_summary", {}) if isinstance(item.get("decision_summary"), dict) else {}
    if not summary:
        return {}
    highlight = dict(summary)
    highlight["event"] = _safe_timeline_text(item.get("event") or "")
    highlight["time"] = _safe_timeline_text(item.get("time") or "")
    if item.get("event") == "archive_project_to_producer_library":
        highlight["label"] = "已归档项目"
    return highlight


def _timeline_selection_text(payload: dict[str, Any]) -> str:
    rows: list[str] = []
    for item in payload.get("selections", []) if isinstance(payload.get("selections"), list) else []:
        if not isinstance(item, dict):
            continue
        number = int(item.get("candidate_number") or 0)
        title = _safe_timeline_text(item.get("title") or item.get("id") or "")
        rows.append(f"候选 {number:02d}" + (f"：{title}" if title else ""))
    return "；".join(rows)


def _safe_timeline_summary(summary: dict[str, str]) -> dict[str, str]:
    return {key: _clip_text(_safe_timeline_text(value), 180) for key, value in summary.items() if value}


def _timeline_summary(event: str, payload: dict[str, Any], default: str) -> str:
    if event == "create_project":
        return _clip_text(f"需求已进入项目；参考素材 {payload.get('producer_context_files', 0)} 个。", 180)
    if event == "make_strategy":
        return f"使用 {payload.get('provider') or '模型'} 生成创作方案。"
    if event == "apply_review":
        return f"根据 {_timeline_review_basis(payload)} 完成歌词定稿。"
    if event == "make_suno_prompt":
        return f"使用 {payload.get('prompt_model') or '模型'} 生成 Suno 制作包。"
    if event == "revise_suno_prompt":
        return _clip_text(f"根据反馈调整 Suno 提示词：{payload.get('notes') or ''}", 180)
    if event == "generate_suno":
        return _clip_text(str(payload.get("summary") or payload.get("status") or default), 180)
    if event == "poll_suno_results":
        return "已检查到可用音频。" if payload.get("has_audio") else "已检查结果，暂未确认可用音频。"
    if event == "import_suno_results":
        return f"导入 {payload.get('count', 0)} 个音频结果。"
    if event == "rank_suno":
        result = payload.get("result", {}) if isinstance(payload.get("result"), dict) else {}
        return _clip_text(str(payload.get("summary") or result.get("summary") or default), 180)
    if event in {"feishu_event_review", "project_chat_action"}:
        action = payload.get("action", {}) if isinstance(payload.get("action"), dict) else {}
        return _clip_text(str(action.get("reply_text") or action.get("type") or default), 180)
    if event == "suno_final_selection_saved":
        selections = payload.get("selections", []) if isinstance(payload.get("selections"), list) else []
        return f"保存 {len(selections)} 个最终候选；{_safe_timeline_text(payload.get('notes') or '')}".strip("；")
    if event == "write_project_review":
        return "已保存项目复盘，并生成结构化反馈文件。" if payload.get("structured_path") else default
    if event == "submit_project_learning_review":
        return "已提交拟学习样本审核，等待制作人通过或反馈。"
    if event == "learning_review_approved":
        return "制作人已确认加入学习样本，并更新制作人学习记忆。"
    if event == "archive_project_to_producer_library":
        learning = payload.get("learning", {}) if isinstance(payload.get("learning"), dict) else {}
        if learning.get("status") == "learning_memory_updated":
            return "项目已归档到制作人风格库，并在审核通过后更新学习记忆。"
        return "项目已归档到制作人风格库；未写入学习记忆。"
    return _clip_text(_safe_timeline_text(payload.get("summary") or default), 180)


def _timeline_decisions(event: str, payload: dict[str, Any]) -> list[str]:
    rows: list[str] = []
    if event in {"feishu_event_review", "project_chat_action"}:
        action = payload.get("action", {}) if isinstance(payload.get("action"), dict) else {}
        action_text = _timeline_action_decision_text(action)
        if action_text:
            rows.append(action_text)
    if event == "apply_review":
        rows.append(f"歌词定稿依据：{_timeline_review_basis(payload)}")
    if event == "revise_suno_prompt" and payload.get("notes"):
        rows.append("调整提示词：" + _safe_timeline_text(payload.get("notes")))
    if event == "suno_final_selection_saved":
        for item in payload.get("selections", []) if isinstance(payload.get("selections"), list) else []:
            if isinstance(item, dict):
                rows.append(f"最终选择 {int(item.get('candidate_number') or 0):02d}：{_safe_timeline_text(item.get('title') or item.get('id') or '')}")
        if payload.get("notes"):
            rows.append("定稿说明：" + _safe_timeline_text(payload.get("notes")))
    if event == "write_project_review":
        rows.append("复盘已结构化，可提交学习样本审核。")
    if event == "submit_project_learning_review":
        rows.append("制作人通过后才会写入学习记忆。")
    if event == "learning_review_approved":
        rows.append("已通过学习样本审核，后续创作会参考本项目定稿和复盘。")
    if event == "learning_review_rejected":
        rows.append("已拒绝学习样本，本项目不会影响后续创作偏好。")
    if event == "archive_project_to_producer_library":
        rows.append("归档后会作为后续创作参考。")
    return [_clip_text(item, 180) for item in rows if item]


def _timeline_action_decision_text(action: dict[str, Any]) -> str:
    for key in ("notes", "reply_text", "type"):
        value = _safe_timeline_text(action.get(key) or "")
        if value and not _looks_unreadable_timeline_text(value):
            return value
    return ""


def _timeline_files(payload: dict[str, Any]) -> list[dict[str, str]]:
    file_keys = ("docx", "path", "review_path", "structured_path", "task_file", "plan", "poll_file", "archive_path", "final_dir", "file", "batch_dir", "profile_path")
    rows: list[dict[str, str]] = []
    for key in file_keys:
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            rows.append({"label": _timeline_file_label(key), "path": value})
    return rows[:5]


def _timeline_file_label(key: str) -> str:
    return {
        "docx": "审核文档",
        "path": "相关文件",
        "review_path": "项目复盘",
        "structured_path": "结构化复盘",
        "task_file": "Suno任务文件",
        "plan": "网页执行计划",
        "poll_file": "音频结果检查",
        "archive_path": "归档目录",
        "final_dir": "成品目录",
        "batch_dir": "批次目录",
        "profile_path": "学习画像",
    }.get(key, "相关文件")


def _timeline_model(payload: dict[str, Any]) -> str:
    for key in ("provider", "model", "prompt_model"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return _safe_timeline_text(value)
    return ""


def _timeline_tone(category: str, event: str) -> str:
    if category == "blocked" or "error" in event or "failed" in event:
        return "blocked"
    if category in {"decision", "archive"}:
        return "ready"
    if category in {"suno", "review"}:
        return "waiting"
    if category == "model":
        return "ready"
    return "idle"


def _timeline_apply_review_payload(payload: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
    notes_source = _safe_timeline_text(payload.get("notes_source") or "")
    if not _looks_unreadable_timeline_text(notes_source):
        return payload
    lyrics = state.get("lyrics", {}) if isinstance(state.get("lyrics"), dict) else {}
    review_notes = _safe_timeline_text(lyrics.get("review_notes") or "")
    if not review_notes:
        return payload
    clean_payload = dict(payload)
    clean_payload["review_notes"] = review_notes
    return clean_payload


def _timeline_review_basis(payload: dict[str, Any]) -> str:
    notes_source = _safe_timeline_text(payload.get("notes_source") or "")
    if notes_source and not _looks_unreadable_timeline_text(notes_source):
        return notes_source
    review_notes = _safe_timeline_text(payload.get("review_notes") or "")
    if review_notes:
        return review_notes
    return "审核意见"


def _looks_unreadable_timeline_text(text: str) -> bool:
    clean = str(text or "").strip()
    if len(clean) < 4:
        return False
    visible = [ch for ch in clean if not ch.isspace()]
    if not visible:
        return False
    question_ratio = sum(1 for ch in visible if ch == "?") / len(visible)
    return question_ratio >= 0.45


def _safe_timeline_text(value: Any) -> str:
    text = str(value or "").strip()
    patterns = (
        r"\bsk-[A-Za-z0-9_\-]{12,}",
        r"\bsk-proj-[A-Za-z0-9_\-]{12,}",
        r"\bxai-[A-Za-z0-9_\-]{12,}",
        r"\bark-[A-Za-z0-9_\-]{12,}",
        r"\bapikey-[A-Za-z0-9_\-]{12,}",
    )
    for pattern in patterns:
        text = re.sub(pattern, "[已隐藏密钥]", text)
    return text


def _sanitize_timeline_value(value: Any) -> Any:
    if isinstance(value, str):
        return _safe_timeline_text(value)
    if isinstance(value, list):
        return [_sanitize_timeline_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _sanitize_timeline_value(item) for key, item in value.items()}
    return value


def _clip_text(text: str, limit: int) -> str:
    text = str(text or "").strip()
    return text if len(text) <= limit else text[:limit].rstrip() + "..."


def stage_tone(stage: str) -> str:
    if not stage or stage == "created":
        return "idle"
    if "error" in stage or "needs_attention" in stage or "invalid" in stage:
        return "blocked"
    if "ready" in stage or stage in {"strategy_ready", "lyrics_final_ready", "suno_results_ready"}:
        return "ready"
    if "review" in stage or "browser" in stage or "waiting" in stage:
        return "waiting"
    if "ranked" in stage:
        return "ready"
    return "idle"


def recommended_actions(stage: str) -> list[str]:
    mapping = {
        "created": ["make_strategy"],
        "strategy_ready": ["write_lyrics"],
        "lyrics_candidates_ready": ["polish_lyrics"],
        "lyrics_review_ready": ["review_feedback", "apply_review"],
        "lyrics_final_ready": ["make_suno_prompt"],
        "suno_prompt_ready": ["review_feedback", "generate_suno"],
        "suno_browser_task_ready": ["run_suno_browser_plan", "run_suno_browser_execute"],
        "suno_generation_submitted": ["continue_suno"],
        "suno_results_ready": ["rank_suno"],
        "suno_ranked": ["review_feedback", "reconcile_suno_state", "continue_suno"],
        "suno_final_approved": ["write_project_review", "submit_learning_review", "archive_project"],
        "learning_review_ready": ["review_feedback"],
        "suno_waiting_for_audio": ["run_suno_browser_plan", "reconcile_suno_state"],
        "suno_browser_needs_attention": ["run_suno_browser_execute", "run_suno_browser_plan"],
    }
    return mapping.get(stage, ["continue_suno"])


SERVER_ACTION_LABELS = {
    "make_strategy": "生成创作方案",
    "write_lyrics": "生成歌词",
    "polish_lyrics": "整理候选歌词",
    "send_lyrics_review": "推送歌词审核",
    "review_feedback": "提交审核意见",
    "apply_review": "应用审核意见",
    "make_suno_prompt": "生成 Suno 制作包",
    "send_suno_review": "推送 Suno 审核",
    "generate_suno": "生成音频任务",
    "run_suno_browser_plan": "检查 Suno 浏览器计划",
    "run_suno_browser_execute": "执行 Suno 出歌",
    "continue_suno": "继续 Suno 流程",
    "rank_suno": "整理音频候选",
    "reconcile_suno_state": "修复 Suno 状态",
    "write_project_review": "填写项目复盘",
    "submit_learning_review": "提交学习样本审核",
    "archive_project": "归档项目",
}


def server_action_label(action: str) -> str:
    return SERVER_ACTION_LABELS.get(action, action or "下一步")


ACTION_GROUP_DEFS = [
    {
        "key": "review",
        "label": "人工处理入口",
        "tone": "waiting",
        "hint": "跳到审核中心或定稿中心处理，需要制作人确认。",
        "empty_text": "当前阶段暂无需要审核的操作。",
    },
    {
        "key": "recovery",
        "label": "恢复与排障",
        "tone": "waiting",
        "hint": "用于恢复中断、重新检查状态或修复本地音频。",
        "empty_text": "当前阶段暂无恢复操作。",
    },
    {
        "key": "recommended",
        "label": "手动生成整理",
        "tone": "ready",
        "hint": "低频手动生成或整理动作，主流程异常时再使用。",
        "empty_text": "当前阶段没有新的手动生成按钮。",
    },
    {
        "key": "danger",
        "label": "外部执行归档",
        "tone": "blocked",
        "hint": "会打开外部网页、发起生成或归档，执行前确认。",
        "empty_text": "当前阶段暂无高风险操作。",
    },
]


def action_group_key(action: str) -> str:
    if action in {"review_feedback", "apply_review", "write_project_review", "submit_learning_review"}:
        return "review"
    if action in {"run_suno_browser_plan", "continue_suno", "reconcile_suno_state"}:
        return "recovery"
    if action in {"run_suno_browser_execute", "archive_project"}:
        return "danger"
    return "recommended"


def build_action_groups(actions: list[str], stage: str) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, str]]] = {item["key"]: [] for item in ACTION_GROUP_DEFS}
    for action in actions:
        key = action_group_key(action)
        grouped.setdefault(key, []).append(
            {
                "action": action,
                "stage": stage,
                "requires_review_workspace": key == "review" or action in {"archive_project"},
            }
        )
    return [
        {
            "key": item["key"],
            "label": item["label"],
            "tone": item["tone"],
            "hint": item["hint"],
            "empty_text": item["empty_text"],
            "actions": grouped.get(item["key"], []),
        }
        for item in ACTION_GROUP_DEFS
    ]


def open_local_path(workspace: Path, raw_path: str) -> Path:
    target = resolve_workspace_path(workspace, raw_path)
    if not target.exists():
        raise ValueError(f"路径不存在：{target}")
    if os.name == "nt":
        os.startfile(str(target))  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["open" if os.uname().sysname == "Darwin" else "xdg-open", str(target)])
    return target


def resolve_workspace_path(workspace: Path, raw_path: str) -> Path:
    target = Path(raw_path)
    if not target.is_absolute():
        target = workspace / target
    target = target.resolve()
    workspace = workspace.resolve()
    allowed_library_roots = [
        Path(str(item.get("path"))).resolve()
        for item in library_paths_status(workspace).get("sources", [])
        if item.get("enabled") and item.get("exists")
    ]
    for allowed_root in allowed_library_roots:
        try:
            target.relative_to(allowed_root)
            return target
        except ValueError:
            continue
    try:
        target.relative_to(workspace)
    except ValueError as exc:
        raise ValueError("只能访问工作区内的文件或文件夹") from exc
    return target


def _project_path_by_name(workspace: Path, name: str) -> Path | None:
    root = projects_root(workspace)
    if not root.exists():
        return None
    candidate = project_dir(workspace, name)
    if candidate.exists():
        return candidate
    return None


def _job_response(job: Job) -> dict[str, Any]:
    return {
        "job_id": job.id,
        "name": job.name,
        "status": job.status,
        "result": job.result,
        "error": job.error,
        "traceback": job.traceback_text,
        "recovery": recovery_hint_for_error(job.error, job.name) if job.status == "failed" else None,
    }


def recovery_hint_for_state(state: dict[str, Any]) -> dict[str, Any] | None:
    stage = str(state.get("stage") or "")
    suno = state.get("suno", {}) if isinstance(state.get("suno"), dict) else {}
    if stage == "suno_browser_needs_attention":
        details = suno.get("browser_automation_error", {})
        reason = ""
        if isinstance(details, dict):
            raw_details = details.get("details", {})
            if isinstance(raw_details, dict):
                reason = str(raw_details.get("reason") or "")
            reason = reason or str(details.get("error") or "")
        return {
            "category": "suno_browser",
            "title": "Suno 网页需要处理",
            "summary": "网页自动化停住了，通常是 Chrome 未按要求打开、Suno 未登录、首次验证未完成，或页面元素发生变化。",
            "detail": reason,
            "next_steps": [
                "确认 Chrome 是带远程调试端口打开的浏览器窗口。",
                "确认 Suno Create 页面已打开、已登录，并已完成首次验证。",
                "回到工作台点击“执行 Suno 网页自动化”继续。",
            ],
            "actions": [
                {"label": "打开 Suno 专用浏览器", "type": "js", "action": "openSunoBrowser"},
                {"label": "重新检查网页计划", "type": "project_action", "action": "run_suno_browser_plan"},
                {"label": "继续执行 Suno", "type": "project_action", "action": "run_suno_browser_execute"},
            ],
            "severity": "blocked",
        }
    if stage == "suno_waiting_for_audio":
        return {
            "category": "suno_audio",
            "title": "还没有拿到可用音频",
            "summary": "Suno 可能仍在生成，或当前批次还没有返回真实音频文件。",
            "detail": "",
            "next_steps": [
                "稍等后点击“自动继续下一步”。",
                "如果页面已经有歌曲，点击“检查/修复音频状态”。",
                "如果候选都不满意，可以在听审阶段提交重新生成意见。",
            ],
            "actions": [
                {"label": "自动继续下一步", "type": "project_action", "action": "continue_suno"},
                {"label": "检查/修复音频状态", "type": "project_action", "action": "reconcile_suno_state"},
            ],
            "severity": "waiting",
        }
    if stage == "invalid_state":
        return {
            "category": "project_state",
            "title": "项目状态文件异常",
            "summary": "项目状态无法正常读取，需要先修复本地状态文件，再继续流程。",
            "detail": "",
            "next_steps": ["打开项目文件夹，检查 project_state.json 是否损坏。", "必要时从同项目最近文档或日志恢复状态。"],
            "actions": [{"label": "打开项目文件夹", "type": "js", "action": "openCurrentProject"}],
            "severity": "blocked",
        }
    return None


def recovery_hint_for_error(error: str, job_name: str = "") -> dict[str, Any]:
    text = f"{job_name}\n{error}".lower()
    if not error:
        return {}
    if any(token in text for token in ["api key", "apikey", "401", "403", "quota", "额度", "模型", "model", "deepseek", "doubao", "ark", "openai", "gpt", "grok"]):
        return {
            "category": "model_config",
            "title": "模型配置或额度需要检查",
            "summary": "这一步需要调用文本模型，但当前模型配置、密钥、接入点或额度可能不可用。",
            "detail": error,
            "next_steps": [
                "先点击“检查模型配置”，确认至少有一个模型处于可用状态。",
                "如需真实试呼，再点击“真实测试模型”。这会产生一次很小的 API 调用。",
                "如果是额度或权限问题，请到对应平台检查余额、模型权限和接入点 ID。",
            ],
            "actions": [
                {"label": "检查模型配置", "type": "js", "action": "loadModels"},
                {"label": "真实测试模型", "type": "js", "action": "testModels"},
            ],
            "severity": "blocked",
        }
    if any(token in text for token in ["feishu", "飞书", "app_id", "app_secret", "chat_id", "lark"]):
        return {
            "category": "feishu_config",
            "title": "飞书配置需要检查",
            "summary": "这一步需要飞书应用或群聊权限，但配置或权限可能还没有准备好。",
            "detail": error,
            "next_steps": [
                "确认 App ID、App Secret、群 Chat ID 已保存。",
                "确认机器人已经进群，并开通发送消息、读取消息或长连接事件权限。",
                "配置好后重新执行当前审核或推送动作。",
            ],
            "actions": [{"label": "查看配置状态", "type": "js", "action": "loadModels"}],
            "severity": "blocked",
        }
    if any(token in text for token in ["mp3", "audio", "音频", "download", "下载", "wav"]):
        return {
            "category": "audio_download",
            "title": "音频下载或识别需要检查",
            "summary": "当前步骤没有拿到可用音频，可能是 Suno 还在生成、链接未返回，或下载被中断。",
            "detail": error,
            "next_steps": [
                "先点击“检查/修复音频状态”。",
                "如果 Suno 仍在生成，稍后再点击“自动继续下一步”。",
                "如果页面歌曲已经生成但仍识别不到，打开项目日志查看最近一次抓取结果。",
            ],
            "actions": [
                {"label": "检查/修复音频状态", "type": "project_action", "action": "reconcile_suno_state"},
                {"label": "自动继续下一步", "type": "project_action", "action": "continue_suno"},
            ],
            "severity": "waiting",
        }
    if any(token in text for token in ["suno", "chrome", "browser", "hcaptcha", "captcha", "login", "登录", "验证", "远程调试"]):
        return {
            "category": "suno_browser",
            "title": "Suno 网页自动化需要处理",
            "summary": "Suno 出歌依赖已打开、已登录、已完成验证的 Chrome 页面。",
            "detail": error,
            "next_steps": [
                "打开带远程调试端口的 Chrome。",
                "进入 Suno Create 页面，登录账号并完成首次验证。",
                "回到工作台重新执行 Suno 网页自动化。",
            ],
            "actions": [
                {"label": "打开 Suno 专用浏览器", "type": "js", "action": "openSunoBrowser"},
                {"label": "重新生成网页计划", "type": "project_action", "action": "run_suno_browser_plan"},
                {"label": "重新执行 Suno", "type": "project_action", "action": "run_suno_browser_execute"},
            ],
            "severity": "blocked",
        }
    if any(token in text for token in ["docx", "word", "document", "文档", "permission", "权限", "file", "path"]):
        return {
            "category": "file_document",
            "title": "文件或文档生成需要检查",
            "summary": "项目文件可能被 Word 占用、路径不可写，或文档生成过程被系统拦截。",
            "detail": error,
            "next_steps": [
                "先关闭正在打开的同名 Word 文档。",
                "确认项目文件夹仍在工作区内，且没有被移动或重命名。",
                "重新执行刚才失败的步骤。",
            ],
            "actions": [{"label": "打开项目文件夹", "type": "js", "action": "openCurrentProject"}],
            "severity": "blocked",
        }
    if any(token in text for token in ["review", "审核", "意见", "无法识别", "选择"]):
        return {
            "category": "review_feedback",
            "title": "审核意见需要重新填写",
            "summary": "系统没有理解这条审核意见，建议用更明确的格式提交。",
            "detail": error,
            "next_steps": [
                "歌词审核可写：通过、选择V1、修改意见：……、重新生成歌词。",
                "听审可写：选取01作为最终结果保存、重新生成音频、调整提示词：……并重新生成音频。",
                "也可以点击审核工作台里的模板按钮。",
            ],
            "actions": [{"label": "回到审核工作台", "type": "js", "action": "scrollReview"}],
            "severity": "waiting",
        }
    return {
        "category": "unknown",
        "title": "流程已停止，需要查看原因",
        "summary": "系统已经停止在当前步骤，没有继续自动往下跑，避免产生错误结果。",
        "detail": error,
        "next_steps": ["查看下方错误详情。", "根据当前阶段重新执行对应动作，或把错误内容发给助手窗口分析。"],
        "actions": [{"label": "回到下一步操作", "type": "js", "action": "scrollActions"}],
        "severity": "blocked",
    }


def _jsonable(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    if isinstance(value, tuple):
        return [_jsonable(item) for item in value]
    return value


def _write_lyrics_action(workspace: Path, name: str, payload: dict[str, Any]) -> Any:
    versions = int(payload.get("versions_per_model") or 1)
    providers_value = payload.get("providers")
    providers = None
    if isinstance(providers_value, str) and providers_value.strip():
        providers = [item.strip() for item in providers_value.split(",") if item.strip()]
    elif isinstance(providers_value, list):
        providers = [str(item).strip() for item in providers_value if str(item).strip()]
    return workflow.write_lyrics(workspace, name, versions_per_provider=versions, provider_names=providers)


def _apply_review_action(workspace: Path, name: str, payload: dict[str, Any]) -> Any:
    notes = str(payload.get("notes") or "").strip() or None
    return workflow.apply_review(workspace, name, notes_input=notes)


def _review_feedback_action(workspace: Path, name: str, payload: dict[str, Any]) -> Any:
    text = str(payload.get("text") or "").strip()
    if not text:
        raise RuntimeError("审核意见不能为空")
    message_id = f"app_review_{uuid.uuid4().hex}"
    return workflow.handle_feishu_review_text(workspace, name, text, message_id=message_id)


def _generate_suno_action(workspace: Path, name: str, payload: dict[str, Any]) -> Any:
    target_count = payload.get("audio_count") or payload.get("target_count") or 2
    return workflow.generate_suno(workspace, name, target_count=target_count)


def _assistant_chat_action(workspace: Path, name: str, payload: dict[str, Any]) -> Any:
    text = str(payload.get("text") or "").strip()
    if not text:
        raise RuntimeError("消息不能为空")
    message_id = f"app_chat_{uuid.uuid4().hex}"
    return workflow.handle_project_chat_text(workspace, name, text, message_id=message_id)


def _create_branch_action(workspace: Path, name: str, payload: dict[str, Any]) -> Any:
    branch_point = str(payload.get("branch_point") or "").strip()
    if not branch_point:
        raise RuntimeError("请选择要从哪个流程节点开分支。")
    reason = str(payload.get("reason") or "").strip()
    branch_name = str(payload.get("branch_name") or "").strip() or None
    return workflow.create_project_branch(workspace, name, branch_point, reason=reason, branch_name=branch_name)


def _write_project_review_action(workspace: Path, name: str, payload: dict[str, Any]) -> Any:
    notes = str(payload.get("notes") or "").strip()
    structured_review = payload.get("structured_review") if isinstance(payload.get("structured_review"), dict) else {}
    return workflow.write_project_review(workspace, name, notes=notes, structured_review=structured_review)


def _archive_project_action(workspace: Path, name: str, payload: dict[str, Any]) -> Any:
    notes = str(payload.get("notes") or "").strip()
    structured_review = payload.get("structured_review") if isinstance(payload.get("structured_review"), dict) else {}
    include_learning = bool(payload.get("include_learning") or payload.get("include_in_learning") or payload.get("learning_approved"))
    return workflow.archive_project_to_producer_library(
        workspace,
        name,
        notes=notes,
        structured_review=structured_review,
        include_learning=include_learning,
    )


def _submit_learning_review_action(workspace: Path, name: str, payload: dict[str, Any]) -> Any:
    notes = str(payload.get("notes") or "").strip()
    structured_review = payload.get("structured_review") if isinstance(payload.get("structured_review"), dict) else {}
    return workflow.submit_project_learning_review(
        workspace,
        name,
        notes=notes,
        structured_review=structured_review,
        dry_run=bool(payload.get("dry_run", False)),
        notify_feishu=bool(payload.get("notify_feishu", True)),
    )


def _resync_feishu_review_action(workspace: Path, name: str, payload: dict[str, Any]) -> Any:
    return workflow.resync_review_to_feishu(
        workspace,
        name,
        dry_run=bool(payload.get("dry_run", False)),
    )


def build_review_workspace(state: dict[str, Any], logs: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    lyrics = state.get("lyrics", {}) if isinstance(state.get("lyrics"), dict) else {}
    suno = state.get("suno", {}) if isinstance(state.get("suno"), dict) else {}
    stage = str(state.get("stage") or "")
    meta = review_workspace_meta(stage)
    pending_reviews: list[dict[str, Any]] = []
    if stage == "lyrics_review_ready":
        pending_reviews.append(
            _pending_review_task(
                "lyrics",
                "歌词候选审核",
                len(lyrics.get("top3") or lyrics.get("candidates") or []),
                lyrics.get("review_docx", ""),
                "在 App 内选择歌词版本或填写修改意见",
            )
        )
    if stage == "suno_prompt_ready":
        pending_reviews.append(
            _pending_review_task(
                "suno_prompt",
                "Suno 制作包审核",
                1 if suno.get("prompt_package") else 0,
                suno.get("prompt_docx", ""),
                "在 App 内确认出歌或调整提示词",
            )
        )
    if stage == "suno_ranked":
        pending_reviews.append(
            _pending_review_task(
                "suno_audio",
                "成品音频听审",
                len(suno.get("downloads") or suno.get("candidates") or []),
                suno.get("latest_report", ""),
                "在 App 内试听候选并选择最终版本",
            )
        )
    if stage == "learning_review_ready":
        learning = state.get("learning_review", {}) if isinstance(state.get("learning_review"), dict) else {}
        pending_reviews.append(
            _pending_review_task(
                "learning_sample",
                "制作人学习样本审核",
                1,
                learning.get("docx", ""),
                "在 App 内确认是否加入制作人学习记忆",
            )
        )
    review_center = build_review_center(stage, lyrics, suno, pending_reviews)
    decision_guide = build_review_decision_guide(stage, state, pending_reviews)
    return {
        "stage": stage,
        "app_primary": True,
        "headline": meta["headline"],
        "summary": meta["summary"],
        "status_label": meta["status_label"],
        "focus_type": meta["focus_type"],
        "external_review": {
            "label": "飞书移动审核与沟通入口",
            "summary": "手机端通过飞书完成审核、听审、反馈和项目沟通；桌面 App 内审核工作台仍可完整使用。",
        },
        "review_links": build_review_links(stage, state, pending_reviews),
        "learning_decision": build_learning_decision_status(stage, state),
        "decision_guide": decision_guide,
        "review_priority": build_review_priority(pending_reviews, stage, decision_guide),
        "review_empty_state": build_review_empty_state(stage, state, pending_reviews, decision_guide),
        "review_history": build_review_history_comparison(logs or [], stage),
        "pending_reviews": pending_reviews,
        "review_center": review_center,
        "lyrics": {
            "top3": lyrics.get("top3", []),
            "candidates": lyrics.get("candidates", []),
            "final": lyrics.get("final", ""),
            "final_model": lyrics.get("final_model", ""),
            "review_docx": lyrics.get("review_docx", ""),
            "final_docx": lyrics.get("final_docx", ""),
        },
        "suno_prompt": suno.get("prompt_package", {}),
        "suno_candidates": suno.get("candidates", []),
        "suno_downloads": suno.get("downloads", []),
        "final_selection": suno.get("final_selection", {}),
        "assistant_messages": assistant_messages_with_processing(state.get("assistant", {}).get("messages", [])[-20:], state),
    }


def build_review_empty_state(
    stage: str,
    state: dict[str, Any],
    pending_reviews: list[dict[str, Any]],
    decision_guide: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if pending_reviews:
        return {
            "visible": False,
            "state": "has_review",
            "headline": "当前有待审核内容",
            "why": "请先处理审核队列中的事项。",
            "next_action": "",
            "next_label": "",
            "next_hint": "",
            "target": "review",
        }
    archived = bool(state.get("archive", {}).get("producer_library"))
    if archived:
        bucket = "archived"
    elif stage in {"suno_browser_task_ready", "suno_generation_submitted", "suno_results_ready", "suno_waiting_for_audio"}:
        bucket = "running"
    elif stage == "suno_final_approved":
        bucket = "final"
    else:
        bucket = "active"
    next_summary = project_next_action_summary(bucket, stage, 0, archived)
    next_action = next_summary.get("action", "")
    next_label = next_summary.get("action_label", "")
    why = _review_empty_state_reason(stage, state, decision_guide or {}, archived)
    ready_stages = {
        "strategy_ready",
        "lyrics_candidates_ready",
        "lyrics_final_ready",
        "suno_browser_task_ready",
        "suno_generation_submitted",
        "suno_waiting_for_audio",
        "suno_results_ready",
        "suno_final_approved",
    }
    return {
        "visible": True,
        "state": "ready_for_next_step" if stage in ready_stages else "no_review_needed",
        "headline": "当前不用审核",
        "stage": stage,
        "stage_label": stage_label(stage),
        "why": why,
        "next_action": next_action,
        "next_label": next_label,
        "next_hint": next_summary.get("review_hint") or _review_empty_state_next_hint(next_action, next_label, stage),
        "target": next_summary.get("target") or _review_empty_state_target(next_action, stage),
    }


def _review_empty_state_reason(stage: str, state: dict[str, Any], decision_guide: dict[str, Any], archived: bool = False) -> str:
    if archived:
        return "项目已归档，当前不用审核；可查看历史资料、补充复盘，或重新提交学习样本审核。"
    reasons = {
        "created": "项目刚创建，还没有生成需要审核的歌词、制作包或音频。",
        "strategy_ready": "创作方案已准备好，下一步先生成歌词，生成后再进入歌词审核。",
        "lyrics_candidates_ready": "歌词候选已生成，下一步先整理成可审核版本。",
        "lyrics_final_ready": "最终歌词已准备好，当前不用再审歌词，下一步生成 Suno 制作包。",
        "suno_browser_task_ready": "Suno 出歌任务已准备好，当前重点是执行浏览器出歌。",
        "suno_generation_submitted": "已提交出歌任务，当前等待或继续检查音频结果。",
        "suno_waiting_for_audio": "Suno 音频还在等待或需要恢复检查，当前不用提交审核意见。",
        "suno_results_ready": "音频结果已就绪，下一步整理为听审候选。",
        "suno_final_approved": "成品已定稿，当前重点是复盘、归档或提交学习样本审核。",
        "learning_review_complete": "制作人学习样本已处理完成，当前没有新的审核事项。",
        "archived": "项目已归档，当前不用审核。",
    }
    if stage in reasons:
        return reasons[stage]
    if decision_guide.get("next_hint"):
        return _safe_timeline_text(decision_guide.get("next_hint"))
    return "当前阶段没有等待制作人审核的内容。"


def _review_empty_state_next_hint(next_action: str, next_label: str, stage: str) -> str:
    if not next_action:
        return "当前没有推荐按钮，可以查看项目状态或制作人对话。"
    if next_action in {"run_suno_browser_plan", "run_suno_browser_execute", "continue_suno", "reconcile_suno_state"}:
        return f"到下方“Suno 出歌驾驶舱”或“下一步操作”里点击“{next_label}”。"
    if next_action in {"write_project_review", "submit_learning_review", "archive_project"} or stage == "suno_final_approved":
        return f"到下方“成品定稿与学习”区域或“下一步操作”里点击“{next_label}”。"
    return f"到下方“下一步操作”里点击“{next_label}”。"


def _review_empty_state_target(next_action: str, stage: str) -> str:
    if next_action in {"run_suno_browser_plan", "run_suno_browser_execute", "continue_suno", "reconcile_suno_state"}:
        return "suno"
    if next_action in {"write_project_review", "submit_learning_review", "archive_project"} or stage == "suno_final_approved":
        return "final"
    return "actions"


def build_review_priority(
    pending_reviews: list[dict[str, Any]],
    stage: str,
    decision_guide: dict[str, Any] | None = None,
) -> dict[str, Any]:
    order = {"lyrics": 10, "suno_prompt": 20, "suno_audio": 30, "learning_sample": 40, "final_review": 50}
    clean_tasks = [
        {
            "type": _safe_timeline_text(item.get("type") or ""),
            "title": _safe_timeline_text(item.get("title") or "待处理事项"),
            "primary_action": _safe_timeline_text(item.get("primary_action") or ""),
        }
        for item in pending_reviews
        if isinstance(item, dict)
    ]
    ordered = sorted(clean_tasks, key=lambda item: order.get(item.get("type") or "", 99))
    guide = decision_guide or {}
    if not ordered:
        return {
            "state": "idle",
            "count": 0,
            "primary_type": "",
            "primary_title": "暂无必须处理的审核事项",
            "why": _safe_timeline_text(guide.get("next_hint") or "当前阶段没有等待制作人确认的内容。"),
            "after": "按项目推荐下一步继续。",
            "ordered_tasks": [],
            "navigation_only": False,
        }
    primary = ordered[0]
    primary_type = primary.get("type") or ""
    why, after = _review_priority_reason(primary_type, stage, guide)
    return {
        "state": "active",
        "count": len(ordered),
        "primary_type": primary_type,
        "primary_title": primary.get("title") or "待处理事项",
        "primary_action": primary.get("primary_action") or _safe_timeline_text(guide.get("primary_action") or ""),
        "why": why,
        "after": after,
        "ordered_tasks": ordered,
        "navigation_only": False,
    }


def _review_priority_reason(review_type: str, stage: str, decision_guide: dict[str, Any]) -> tuple[str, str]:
    reasons = {
        "lyrics": (
            "歌词决定会影响后续 Suno 制作包、曲风描述和音频生成，先把文本方向定准可以减少后面返工。",
            "通过或修订后会进入最终歌词与 Suno 制作包生成。",
        ),
        "suno_prompt": (
            "Suno 制作包会直接决定出歌风格、段落、人声和编曲，先确认它再生成音频更稳。",
            "确认后会进入 Suno 出歌；提交意见后会生成新版制作包。",
        ),
        "suno_audio": (
            "先听完全部候选，确认是否有满意版本；不满意时应先反馈问题，再重新生成或调整提示词。",
            "选择最终版本后会保存成品，并进入复盘、归档和学习样本审核。",
        ),
        "learning_sample": (
            "学习样本会影响后续制作人风格画像，只有能代表长期偏好的定稿经验才适合写入。",
            "通过后会更新学习记忆；不加入学习则只保留项目归档。",
        ),
    }
    default = (
        _safe_timeline_text(decision_guide.get("risk_note") or "先处理当前等待制作人确认的事项。"),
        _safe_timeline_text(decision_guide.get("next_hint") or "处理后按项目推荐下一步继续。"),
    )
    return reasons.get(review_type, default)


def build_review_history_comparison(logs: list[dict[str, Any]], stage: str = "") -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    for log in logs:
        item = timeline_item_from_log(log)
        if not item:
            continue
        target = str(item.get("review_target") or "")
        source = str(item.get("channel_label") or "")
        decision_kind = str(item.get("decision_kind") or "")
        if not target and not decision_kind and "审核" not in source and "飞书" not in source:
            continue
        payload = log.get("payload", {}) if isinstance(log.get("payload"), dict) else {}
        row = _review_history_item_from_log(log, payload, item)
        if row:
            items.append(row)
    current_target = _stage_review_target(stage)
    return {
        "stage": _safe_timeline_text(stage),
        "current_target": current_target,
        "count": len(items),
        "current_count": sum(1 for item in items if item.get("target") == current_target) if current_target else 0,
        "items": items[-8:],
    }


def _review_history_item_from_log(
    log: dict[str, Any],
    payload: dict[str, Any],
    item: dict[str, Any],
) -> dict[str, Any]:
    action = payload.get("action", {}) if isinstance(payload.get("action"), dict) else {}
    action_text = "" if isinstance(action, dict) else str(action or "")
    feedback = _first_review_history_text(
        action.get("notes") if isinstance(action, dict) else "",
        payload.get("notes"),
        payload.get("text"),
        action_text,
        item.get("decisions", [""])[0] if item.get("decisions") else "",
    )
    result = _first_review_history_text(
        action.get("reply_text") if isinstance(action, dict) else "",
        payload.get("summary"),
        item.get("summary"),
    )
    if not feedback and not result:
        return {}
    files = item.get("files", []) if isinstance(item.get("files"), list) else []
    return {
        "time": _safe_timeline_text(log.get("time") or item.get("time") or ""),
        "target": _safe_timeline_text(item.get("review_target") or ""),
        "target_label": _safe_timeline_text(item.get("review_target_label") or "审核记录"),
        "source": _safe_timeline_text(item.get("channel_label") or "本地流程"),
        "kind": _safe_timeline_text(item.get("decision_kind") or "审核反馈"),
        "model": _safe_timeline_text(item.get("model") or payload.get("provider") or payload.get("model") or ""),
        "feedback": _clip_text(_safe_timeline_text(feedback), 160),
        "result": _clip_text(_safe_timeline_text(result), 180),
        "file": files[0] if files else {},
    }


def _first_review_history_text(*values: Any) -> str:
    for value in values:
        if isinstance(value, list):
            value = "；".join(str(item) for item in value if item)
        text = str(value or "").strip()
        if text:
            return text
    return ""


def _stage_review_target(stage: str) -> str:
    return {
        "lyrics_review_ready": "lyrics",
        "suno_prompt_ready": "suno_prompt",
        "suno_browser_task_ready": "suno_prompt",
        "suno_ranked": "audio",
        "learning_review_ready": "learning",
        "suno_final_approved": "final",
    }.get(stage, "")


def build_review_decision_guide(
    stage: str,
    state: dict[str, Any],
    pending_reviews: list[dict[str, Any]],
) -> dict[str, Any]:
    archived = bool(state.get("archive", {}).get("producer_library"))
    guides = {
        "lyrics_review_ready": {
            "focus_type": "lyrics",
            "label": "歌词审核",
            "focus": "查看三版候选歌词、标题说明、段落完整度和模型来源。",
            "decision": "决定是否选择某一版进入最终歌词，或提交修改意见/重新生成。",
            "primary_action": "选择版本或提交修改意见",
            "risk_note": "歌词方向确定后会影响后续 Suno 制作包和出歌结果；不满意时先改歌词比后面返工更稳。",
            "next_hint": "如果只是小修，用提交意见；如果核心方向不对，用重新生成歌词。",
            "outcomes": [
                {"action": "approve", "label": "通过/选择版本", "result": "保存最终歌词，进入 Suno 制作包。"},
                {"action": "revise", "label": "提交修改意见", "result": "按意见修订候选歌词，重新进入歌词审核。"},
                {"action": "regenerate", "label": "重新生成歌词", "result": "保留旧稿，生成新一轮歌词候选。"},
            ],
        },
        "suno_prompt_ready": {
            "focus_type": "suno_prompt",
            "label": "Suno 制作包审核",
            "focus": "查看 Description、Tags、Lyrics 三个 Suno 输入框内容是否清晰可识别。",
            "decision": "决定是否直接出歌，或先调整曲风、编曲、结构、音色、人声等提示词。",
            "primary_action": "确认出歌或调整提示词",
            "risk_note": "制作包不清晰会直接影响生成音频；正式出歌前建议先确认标签、结构和禁用方向。",
            "next_hint": "如果只想优化质感，用调整提示词；如果方向完全不对，回到歌词或方案阶段重做。",
            "outcomes": [
                {"action": "approve", "label": "确认出歌", "result": "生成浏览器出歌任务，进入 Suno 自动化。"},
                {"action": "revise", "label": "提交修改意见", "result": "按意见修订 Suno 制作包后再审核。"},
                {"action": "regenerate", "label": "按意见重生成", "result": "创建新制作包版本，保留旧版本可追溯。"},
            ],
        },
        "suno_ranked": {
            "focus_type": "suno_audio",
            "label": "音频听审与定稿",
            "focus": "逐首试听全部候选音频，检查歌名编号、本地文件、演唱气质、编曲完成度和副歌爆点。",
            "decision": "决定选择哪一首定稿，或要求重新出歌/调整提示词后再生成。",
            "primary_action": "选择最终编号或提交听审意见",
            "risk_note": "不要只听前几秒就定稿；如果没有满意版本，应先反馈问题，不把不满意结果写入学习样本。",
            "next_hint": "满意就选择编号；整体方向对但质感不足就调整提示词再出歌；方向不对就回制作包。",
            "outcomes": [
                {"action": "approve", "label": "选择最终版本", "result": "保存最终音频，进入复盘归档。"},
                {"action": "revise", "label": "提交听审意见", "result": "把意见转成可执行的提示词或出歌调整。"},
                {"action": "regenerate", "label": "重新生成音频", "result": "新建一轮出歌批次，旧音频仍保留。"},
            ],
        },
        "learning_review_ready": {
            "focus_type": "learning_sample",
            "label": "学习样本审核",
            "focus": "查看拟加入制作人学习库的复盘、偏好总结、保留方向和避坑信息。",
            "decision": "决定是否允许这次定稿经验进入制作人学习记忆，或反馈修改/拒绝学习。",
            "primary_action": "通过学习样本或不加入学习",
            "risk_note": "只有通过后才会写入长期学习记忆；测试项目、重生成候选或不满意版本不应误加入。",
            "next_hint": "能代表长期偏好才通过；只是项目归档就选择不加入学习。",
            "outcomes": [
                {"action": "approve", "label": "通过并加入学习", "result": "更新制作人学习画像，影响后续创作参考。"},
                {"action": "revise", "label": "反馈修改摘要", "result": "先修正学习内容，再重新审核。"},
                {"action": "reject", "label": "不加入学习", "result": "只保留项目记录，不影响后续偏好。"},
            ],
        },
        "suno_final_approved": {
            "focus_type": "final_review",
            "label": "复盘归档",
            "focus": "查看最终音频选择、复盘记录、项目文件和学习样本状态。",
            "decision": "决定只归档项目，还是提交学习样本审核后再写入制作人风格库。",
            "primary_action": "归档或提交学习审核",
            "risk_note": "归档不等于学习；学习必须经过制作人确认，避免把临时尝试写入长期偏好。",
            "next_hint": "如果这次结果满意且有代表性，提交学习样本审核；否则只归档。",
            "outcomes": [
                {"action": "archive", "label": "只归档项目", "result": "保存项目资料，不写入学习记忆。"},
                {"action": "learn", "label": "提交学习样本审核", "result": "进入学习样本审核，等待制作人确认。"},
                {"action": "revise", "label": "补充复盘", "result": "先完善评价、修改原因和制作经验。"},
            ],
        },
    }
    if archived and stage == "suno_final_approved":
        guides["suno_final_approved"] = {
            "focus_type": "final_review",
            "label": "已归档项目",
            "focus": "查看最终音频、复盘记录、项目文件和学习样本状态。",
            "decision": "项目资料已经归档；现在只需要决定是否补充复盘，或重新提交学习样本审核。",
            "primary_action": "查看历史或补交学习审核",
            "risk_note": "已归档不等于已学习；只有学习样本审核通过后，才会写入制作人学习记忆。",
            "next_hint": "如果这次结果能代表长期偏好，可以重新提交学习样本审核；否则保持归档即可。",
            "outcomes": [
                {"action": "review", "label": "查看历史资料", "result": "只查看项目产物和复盘，不改变项目状态。"},
                {"action": "learn", "label": "重新提交学习样本审核", "result": "进入学习样本审核，等待制作人确认。"},
                {"action": "revise", "label": "补充复盘", "result": "完善评价、修改原因和制作经验。"},
            ],
        }
    guide = dict(guides.get(stage) or {
        "focus_type": "",
        "label": "项目状态",
        "focus": "查看当前项目阶段、待处理任务和推荐下一步。",
        "decision": "当前没有必须审核的内容，按推荐下一步继续即可。",
        "primary_action": "继续项目流程",
        "risk_note": "进入歌词、制作包、听审或学习样本阶段后，这里会显示具体审核决策。",
        "next_hint": "先选择项目，再根据下一步操作继续。",
        "outcomes": [
            {"action": "continue", "label": "继续", "result": "按当前阶段推进项目。"},
        ],
    })
    guide["stage"] = stage
    guide["pending_count"] = len(pending_reviews)
    guide["project_stage"] = str(state.get("stage") or stage)
    return guide


def _pending_review_task(
    review_type: str,
    title: str,
    count: int,
    docx: str,
    primary_action: str,
) -> dict[str, Any]:
    guide = {
        "lyrics": {
            "decision_prompt": "选择最终歌词方向，或提交具体修改意见。",
            "available_actions": ["通过/选择版本", "提交修改意见", "重新生成歌词"],
            "risk_note": "通过后会进入歌词定稿和 Suno 制作包；如果方向不满意，请先反馈或重生成。",
            "file_label": "歌词审核文档",
        },
        "suno_prompt": {
            "decision_prompt": "确认 Suno Description、Tags 和 Lyrics 是否可直接用于出歌。",
            "available_actions": ["确认出歌", "提交修改意见", "按意见重生成"],
            "risk_note": "通过后会进入 Suno 出歌自动化；提示词不清晰会影响音频候选质量。",
            "file_label": "Suno 制作包文档",
        },
        "suno_audio": {
            "decision_prompt": "试听全部音频候选，选择最终版本或提出重新出歌方向。",
            "available_actions": ["选择最终版本", "提交听审意见", "全部不满意重生成"],
            "risk_note": "选择最终版本后会进入定稿保存；不满意时应先重生成或调整提示词。",
            "file_label": "听审报告",
        },
        "learning_sample": {
            "decision_prompt": "确认本项目是否写入制作人学习记忆。",
            "available_actions": ["通过并加入学习", "反馈修改学习摘要", "不加入学习"],
            "risk_note": "通过后才会写入学习记忆；拒绝或反馈都不会自动学习。",
            "file_label": "学习样本审核文档",
        },
    }.get(review_type, {})
    return {
        "type": review_type,
        "title": title,
        "status": "waiting",
        "count": count,
        "docx": docx,
        "primary_action": primary_action,
        "decision_prompt": guide.get("decision_prompt", primary_action),
        "available_actions": guide.get("available_actions", ["提交审核意见"]),
        "risk_note": guide.get("risk_note", "提交前请确认内容和项目阶段。"),
        "file_label": guide.get("file_label", "审核文件"),
    }


def build_learning_decision_status(stage: str, state: dict[str, Any]) -> dict[str, str]:
    learning = state.get("learning_review", {}) if isinstance(state.get("learning_review"), dict) else {}
    archive = state.get("archive", {}) if isinstance(state.get("archive"), dict) else {}
    producer_archive = archive.get("producer_library", {}) if isinstance(archive.get("producer_library"), dict) else {}
    archive_learning = producer_archive.get("learning", {}) if isinstance(producer_archive.get("learning"), dict) else {}
    learning_status = str(learning.get("status") or "")
    archive_learning_status = str(archive_learning.get("status") or "")

    if archive_learning_status == "learning_memory_updated" or learning_status == "approved":
        return {
            "state": "learned",
            "tone": "ready",
            "label": "已加入学习记忆",
            "summary": "本项目已通过学习样本审核，可作为后续制作人风格参考。",
            "impact": "后续创作方案、Suno 提示词和复盘建议会参考这次定稿经验。",
            "next_action": "可查看制作人学习画像，或开始下一个项目。",
        }
    if archive_learning_status == "skipped_requires_explicit_learning_approval":
        return {
            "state": "archived_without_learning",
            "tone": "idle",
            "label": "只归档不学习",
            "summary": "项目资料已归档，但没有写入制作人学习记忆。",
            "impact": "它会作为历史项目保留，不会直接影响后续生成偏好。",
            "next_action": "如果后来确认可学习，请重新提交学习样本审核。",
        }
    if learning_status in {"waiting_for_producer", "pending"} or stage == "learning_review_ready":
        return {
            "state": "waiting_review",
            "tone": "waiting",
            "label": "等待学习样本审核",
            "summary": "这次定稿和复盘已准备作为拟学习内容，正在等待制作人确认。",
            "impact": "通过后才会写入学习记忆；拒绝或反馈时不会自动学习。",
            "next_action": "在 App 或飞书里选择通过、反馈，或不加入学习。",
        }
    if learning_status == "rejected":
        return {
            "state": "rejected",
            "tone": "idle",
            "label": "已确认不加入学习",
            "summary": "制作人已拒绝本项目进入学习样本。",
            "impact": "本项目不会影响后续创作偏好，只保留项目记录。",
            "next_action": "可仅归档项目资料，或修改复盘后重新提交审核。",
        }
    if stage == "suno_final_approved":
        return {
            "state": "not_submitted",
            "tone": "waiting",
            "label": "尚未加入学习记忆",
            "summary": "最终版本已确认，但还没有决定是否把这次经验纳入制作人学习库。",
            "impact": "保存复盘只记录在本项目；通过学习样本审核后才会影响后续输出风格。",
            "next_action": "提交学习样本审核，或选择只归档项目。",
        }
    return {
        "state": "not_applicable",
        "tone": "idle",
        "label": "暂未进入学习环节",
        "summary": "项目还没有到定稿复盘阶段。",
        "impact": "当前不会写入制作人学习记忆。",
        "next_action": "继续当前创作流程。",
    }


def build_review_links(stage: str, state: dict[str, Any], pending_reviews: list[dict[str, Any]]) -> dict[str, Any]:
    app_status = "waiting" if pending_reviews else "idle"
    app_detail = "App 内审核工作台正在等待制作人确认。" if pending_reviews else "当前没有 App 内待审核内容。"
    feishu_result = _latest_feishu_review_result(stage, state)
    feishu_status = _feishu_link_status(stage, state, feishu_result, pending_reviews)
    feishu_detail = _feishu_link_detail(feishu_status, feishu_result)
    can_resync = bool(pending_reviews) and stage in {"lyrics_review_ready", "suno_prompt_ready", "learning_review_ready"}
    sync_summary = _review_link_sync_summary(app_status, feishu_status, can_resync)
    return {
        "sync_summary": sync_summary,
        "app": {
            "label": "App 内审核",
            "status": app_status,
            "detail": app_detail,
        },
        "feishu": {
            "label": "飞书移动同步",
            "status": feishu_status,
            "sent": bool(feishu_result.get("sent")),
            "detail": feishu_detail,
            "updated_at": feishu_result.get("updated_at", ""),
            "can_resync": can_resync,
        },
    }


def _review_link_sync_summary(app_status: str, feishu_status: str, can_resync: bool) -> dict[str, str]:
    if app_status == "waiting" and feishu_status == "sent":
        return {
            "state": "dual_waiting",
            "tone": "ready",
            "label": "App 与飞书都在等待审核",
            "detail": "桌面 App 可完整审核，手机飞书也已收到同一份待审内容。",
            "primary_channel": "both",
            "next_action": "任选 App 或飞书回复；系统会按最新处理结果推进项目。",
        }
    if app_status == "waiting" and feishu_status == "failed":
        return {
            "state": "app_waiting_feishu_failed",
            "tone": "waiting",
            "label": "App 等待审核，飞书同步失败",
            "detail": "桌面 App 内审核不受影响；移动端暂时可能看不到这条待审内容。",
            "primary_channel": "app",
            "next_action": "可继续在 App 审核；如需要手机端同步，请点击重新同步飞书。",
        }
    if app_status == "waiting" and feishu_status == "not_synced":
        return {
            "state": "app_waiting_feishu_not_synced",
            "tone": "waiting",
            "label": "App 等待审核，飞书尚未同步",
            "detail": "当前待审内容已在 App 内准备好，但还没有发送到飞书移动端。",
            "primary_channel": "app",
            "next_action": "可先在 App 审核；如要手机端也能查看，请点击重新同步飞书。",
        }
    if app_status == "waiting" and feishu_status == "dry_run":
        return {
            "state": "app_waiting_feishu_dry_run",
            "tone": "waiting",
            "label": "App 等待审核，飞书为测试记录",
            "detail": "这条记录没有真实发送到飞书，适合本地测试或演示。",
            "primary_channel": "app",
            "next_action": "正式项目需要手机端审核时，请重新同步飞书。",
        }
    if app_status == "waiting":
        return {
            "state": "app_waiting",
            "tone": "waiting",
            "label": "App 正在等待审核",
            "detail": "当前主要待处理入口在桌面 App。",
            "primary_channel": "app",
            "next_action": "在 App 审核区提交决定，或先发给制作人对话区整理意见。",
        }
    if feishu_status == "sent":
        return {
            "state": "feishu_synced",
            "tone": "ready",
            "label": "飞书已同步",
            "detail": "移动端已收到最近一次审核消息。",
            "primary_channel": "feishu",
            "next_action": "等待飞书回复或回到 App 查看项目状态。",
        }
    if can_resync:
        return {
            "state": "can_resync",
            "tone": "waiting",
            "label": "可重新同步飞书",
            "detail": "当前内容可以重新发送到飞书移动端。",
            "primary_channel": "app",
            "next_action": "点击重新同步飞书。",
        }
    return {
        "state": "idle",
        "tone": "idle",
        "label": "暂无双链路待处理",
        "detail": "当前没有 App 或飞书待审核内容。",
        "primary_channel": "none",
        "next_action": "继续项目流程或选择新的待审项目。",
    }


def _latest_feishu_review_result(stage: str, state: dict[str, Any]) -> dict[str, Any]:
    if stage == "learning_review_ready":
        learning = state.get("learning_review", {}) if isinstance(state.get("learning_review"), dict) else {}
        for key in ("mobile_review", "review", "result"):
            value = learning.get(key)
            if isinstance(value, dict) and value:
                return value
    wanted = {
        "lyrics_review_ready": {"lyrics"},
        "suno_prompt_ready": {"suno_prompt"},
        "suno_ranked": {"suno_results"},
    }.get(stage, set())
    reviews = state.get("reviews", []) if isinstance(state.get("reviews"), list) else []
    for item in reversed(reviews):
        if not isinstance(item, dict) or str(item.get("stage") or "") not in wanted:
            continue
        result = item.get("result")
        if isinstance(result, dict):
            return result
    return {}


def _feishu_link_status(
    stage: str,
    state: dict[str, Any],
    result: dict[str, Any],
    pending_reviews: list[dict[str, Any]],
) -> str:
    if result.get("error") or str(result.get("status") or "") == "feishu_failed":
        return "failed"
    if result.get("sent"):
        return "sent"
    if result.get("dry_run"):
        return "dry_run"
    if result:
        return "waiting"
    mobile = state.get("feishu_mobile", {}) if isinstance(state.get("feishu_mobile"), dict) else {}
    if mobile.get("enabled"):
        return "waiting"
    if pending_reviews and stage in {"lyrics_review_ready", "suno_prompt_ready", "learning_review_ready", "suno_ranked"}:
        return "not_synced"
    return "idle"


def _feishu_link_detail(status: str, result: dict[str, Any]) -> str:
    if status == "failed":
        return str(result.get("error") or result.get("message") or "飞书同步失败，可重新同步。")
    if status == "sent":
        return "已同步到飞书，移动端可查看项目进度并回复。"
    if status == "dry_run":
        return "当前是测试发送记录，未真正发送到飞书。"
    if status == "waiting":
        return "等待飞书同步或移动端回复。"
    if status == "not_synced":
        return "还没有同步到飞书，可点击重新同步。"
    return "当前没有飞书待同步内容。"


def assistant_messages_with_processing(messages: list[dict[str, Any]], state: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    enriched: list[dict[str, Any]] = []
    for item in messages:
        if not isinstance(item, dict):
            continue
        row = dict(item)
        message_type = str(row.get("message_type") or row.get("type") or "question")
        text = str(row.get("text") or "")
        if state and message_type == "question" and workflow._is_local_status_question(text):
            row["reply"] = _legacy_local_status_reply(state)
            row["provider"] = "local_status"
            row["processing"] = workflow._assistant_processing_for_local_status()
        if not isinstance(row.get("processing"), dict) or not row.get("processing", {}).get("mode"):
            provider = str(row.get("provider") or "")
            row["processing"] = workflow._assistant_processing_for_message_type(message_type, provider=provider)
        enriched.append(row)
    return enriched


def _legacy_local_status_reply(state: dict[str, Any]) -> str:
    return workflow._redact_sensitive_text(
        f"{workflow._project_status_reply(state).rstrip()}\n\n回答来源：local_status"
    )


def build_review_center(
    stage: str,
    lyrics: dict[str, Any],
    suno: dict[str, Any],
    pending_reviews: list[dict[str, Any]],
) -> dict[str, Any]:
    sections_by_stage = {
        "lyrics_review_ready": ["歌词审核", "制作人对话", "飞书移动备用"],
        "suno_prompt_ready": ["制作包审核", "制作人对话", "飞书移动备用"],
        "suno_ranked": ["听审工作台", "制作人对话", "定稿决策"],
        "suno_final_approved": ["复盘归档", "学习样本审核", "制作人对话"],
        "learning_review_ready": ["学习样本审核", "制作人对话", "飞书移动同步"],
    }
    mode_by_stage = {
        "lyrics_review_ready": "lyrics",
        "suno_prompt_ready": "suno_prompt",
        "suno_ranked": "suno_audio",
        "suno_final_approved": "final_review",
        "learning_review_ready": "learning_sample",
    }
    quick_commands: list[dict[str, str]] = []
    if stage == "lyrics_review_ready":
        versions = lyrics.get("top3") or lyrics.get("candidates") or []
        first_version = "V1"
        if versions and isinstance(versions[0], dict):
            first_version = str(versions[0].get("version") or versions[0].get("review_version") or "V1")
        quick_commands = [
            {"label": "总结歌词差异", "text": "请总结三版歌词差异，并指出各自适合的演唱和编曲方向"},
            {"label": f"选择 {first_version}", "text": f"选择{first_version}作为最终歌词"},
            {"label": "重新生成歌词", "text": "重新生成歌词，方向："},
        ]
    elif stage == "suno_prompt_ready":
        quick_commands = [
            {"label": "检查制作包", "text": "检查当前 Suno 制作包是否清晰、可识别，并指出可能影响出歌的问题"},
            {"label": "确认出歌", "text": "通过"},
            {"label": "调整提示词", "text": "调整提示词："},
        ]
    elif stage == "suno_ranked":
        candidates = suno.get("candidates") or suno.get("downloads") or []
        first_number = 1
        if candidates and isinstance(candidates[0], dict):
            first_number = int(candidates[0].get("candidate_number") or 1)
        first_code = f"{first_number:02d}"
        quick_commands = [
            {"label": "总结候选差异", "text": "总结所有音频候选差异，不要排序，只说明各自特点和适用场景"},
            {"label": f"选择 {first_code} 定稿", "text": f"选取{first_code}作为最终结果保存"},
            {"label": "重新生成音频", "text": "重新生成音频"},
            {"label": "调提示词再出歌", "text": "调整提示词：，并重新生成音频"},
        ]
    elif stage == "suno_final_approved":
        quick_commands = [
            {"label": "保存结构化复盘", "text": "根据本项目过程生成复盘记录"},
            {"label": "提交学习样本审核", "text": "提交学习样本审核"},
            {"label": "仅归档项目", "text": "仅归档项目"},
        ]
    return {
        "title": "主审核中心",
        "mode": mode_by_stage.get(stage, ""),
        "status": "waiting" if pending_reviews else ("ready" if stage == "suno_final_approved" else "idle"),
        "sections": sections_by_stage.get(stage, ["制作人对话", "项目状态"]),
        "quick_commands": quick_commands,
        "communication_hint": "制作人可以在这里边听边聊、边改边定稿；飞书只作为手机端备用入口。",
    }


def review_workspace_meta(stage: str) -> dict[str, str]:
    if stage == "lyrics_review_ready":
        return {
            "headline": "审核工作台 | App 内歌词审核",
            "summary": "直接在这里比较候选歌词、选择版本、提交修改意见或重新生成。",
            "status_label": "等待歌词审核",
            "focus_type": "lyrics",
        }
    if stage == "suno_prompt_ready":
        return {
            "headline": "审核工作台 | App 内 Suno 制作包审核",
            "summary": "确认 Description、Tags 和 Lyrics 后即可进入出歌；也可以写修改意见让系统重做提示词。",
            "status_label": "等待制作包审核",
            "focus_type": "suno_prompt",
        }
    if stage == "suno_ranked":
        return {
            "headline": "审核工作台 | App 内音频听审与定稿",
            "summary": "逐首试听所有候选，选择最终版本，或提交重新生成/调整提示词意见。",
            "status_label": "等待音频听审",
            "focus_type": "suno_audio",
        }
    if stage == "suno_final_approved":
        return {
            "headline": "审核工作台 | App 内复盘与归档",
            "summary": "最终版本已确认，可在上方复盘表单补充评分和原因，再归档加入制作人风格库。",
            "status_label": "等待复盘归档",
            "focus_type": "final_review",
        }
    if stage == "learning_review_ready":
        return {
            "headline": "审核工作台 | 学习样本双链路审核",
            "summary": "App 内确认这次定稿和复盘是否能代表长期制作习惯；飞书同步用于移动端查看和回复，通过后才会写入制作人学习记忆。",
            "status_label": "等待学习样本审核",
            "focus_type": "learning_sample",
        }
    return {
        "headline": "App 内审核主入口",
        "summary": "当前阶段暂无需要制作人审核的内容；进入歌词、制作包或音频听审阶段后会自动在这里出现。",
        "status_label": "暂无待审核",
        "focus_type": "",
    }


def build_suno_recovery_status(workspace: Path, project: Path, state: dict[str, Any]) -> dict[str, Any]:
    suno = state.get("suno", {}) if isinstance(state.get("suno"), dict) else {}
    stage = str(state.get("stage") or "")
    visible = bool("suno" in stage or suno.get("prompt_package") or suno.get("batches") or suno.get("downloads"))
    browser = suno_browser_status(workspace)
    batches = [item for item in suno.get("batches", []) if isinstance(item, dict)]
    latest_batch = batches[-1] if batches else {}
    current_batch_dir = Path(str(suno.get("current_batch_dir") or latest_batch.get("batch_dir") or project / "05_suno"))
    task_file = str(latest_batch.get("task_file") or "")
    task_exists = Path(task_file).exists() if task_file else False
    plan_file = str(suno.get("browser_automation_plan") or "")
    downloads = [item for item in suno.get("downloads", []) if isinstance(item, dict)]
    audio_rows = []
    for item in downloads:
        path = str(item.get("path") or "")
        check = item.get("audio_check") if isinstance(item.get("audio_check"), dict) else {}
        if path and (not check or "exists" not in check):
            check = audio_file_diagnostics(path)
        audio_rows.append(
            {
                "candidate_number": item.get("candidate_number"),
                "title": item.get("title") or item.get("id") or "",
                "path": path,
                "downloaded": bool(item.get("downloaded")),
                "audio_check": check,
            }
        )
    valid_audio_count = sum(1 for item in audio_rows if item.get("audio_check", {}).get("ok"))
    invalid_audio_count = sum(1 for item in audio_rows if item.get("downloaded") and not item.get("audio_check", {}).get("ok"))
    checks = [
        {
            "key": "chrome",
            "label": "专用 Chrome",
            "ok": bool(browser.get("chrome_ready")),
            "status": "已连接" if browser.get("chrome_ready") else "未打开",
            "hint": "需要网页自动化时，使用“打开 Suno 专用浏览器”。",
        },
        {
            "key": "suno_page",
            "label": "Suno 页面",
            "ok": bool(browser.get("suno_create_ready")),
            "status": "Create 页面已打开" if browser.get("suno_create_ready") else ("Suno 已打开但不在 Create 页" if browser.get("suno_tab_open") else "未检测到 Suno 页面"),
            "hint": "请登录 Suno，并完成首次 hCaptcha/验证。",
        },
        {
            "key": "task_file",
            "label": "网页任务文件",
            "ok": task_exists,
            "status": "已生成" if task_exists else "未生成",
            "hint": "生成 Suno 制作包后运行“开始 Suno 出歌”。",
        },
        {
            "key": "batch",
            "label": "当前批次",
            "ok": bool(batches or current_batch_dir.exists()),
            "status": f"{len(batches)} 个批次记录",
            "hint": "批次目录用于恢复自动化、导入结果和下载音频。",
        },
        {
            "key": "audio",
            "label": "音频文件",
            "ok": bool(audio_rows) and invalid_audio_count == 0 and valid_audio_count > 0,
            "status": f"{valid_audio_count} 个有效 / {invalid_audio_count} 个异常 / {len(audio_rows)} 个记录",
            "hint": "异常音频通常是下载中断、文件过小或格式不完整。",
        },
    ]
    if not audio_rows:
        checks[-1]["status"] = "暂无下载记录"
    overall = "ready" if checks[-1]["ok"] else ("blocked" if stage == "suno_browser_needs_attention" or invalid_audio_count else ("waiting" if visible else "idle"))
    actions = []
    if not browser.get("chrome_ready"):
        actions.append({"label": "打开 Suno 专用浏览器", "type": "js", "action": "openSunoBrowser"})
    if stage in {"suno_browser_task_ready", "suno_browser_needs_attention", "suno_waiting_for_audio"}:
        actions.append({"label": "检查网页执行计划", "type": "project_action", "action": "run_suno_browser_plan"})
    if stage in {"suno_browser_task_ready", "suno_browser_needs_attention"}:
        actions.append({"label": "执行 Suno 网页自动化", "type": "project_action", "action": "run_suno_browser_execute"})
    if stage in {"suno_waiting_for_audio", "suno_ranked", "suno_results_ready"} or audio_rows:
        actions.append({"label": "检查/修复音频状态", "type": "project_action", "action": "reconcile_suno_state"})
    if stage in {"suno_generation_submitted", "suno_results_ready", "suno_waiting_for_audio"}:
        actions.append({"label": "自动继续下一步", "type": "project_action", "action": "continue_suno"})
    driver_steps = _suno_driver_steps(stage, browser, task_exists, plan_file, valid_audio_count, invalid_audio_count)
    driver_actions = _suno_driver_actions(stage, browser, task_exists, valid_audio_count, invalid_audio_count)
    return {
        "visible": visible,
        "stage": stage,
        "overall": overall,
        "summary": _suno_recovery_summary(stage, overall, valid_audio_count, invalid_audio_count),
        "checks": checks,
        "actions": actions,
        "driver_steps": driver_steps,
        "driver_actions": driver_actions,
        "browser": browser,
        "current_batch_dir": str(current_batch_dir),
        "task_file": task_file,
        "plan_file": plan_file,
        "latest_report": str(suno.get("latest_report") or ""),
        "audio": {
            "rows": audio_rows,
            "total": len(audio_rows),
            "valid": valid_audio_count,
            "invalid": invalid_audio_count,
        },
        "error": suno.get("browser_automation_error", {}) if isinstance(suno.get("browser_automation_error"), dict) else {},
    }


def _suno_recovery_summary(stage: str, overall: str, valid_audio_count: int, invalid_audio_count: int) -> str:
    if overall == "blocked":
        return "Suno 自动化需要处理。请先检查 Chrome、登录验证或异常音频，再继续。"
    if valid_audio_count:
        return f"已检测到 {valid_audio_count} 个有效音频，可进入听审或继续修复状态。"
    if stage == "suno_waiting_for_audio":
        return "当前还没有拿到可用音频，可能仍在生成或结果未导入。"
    if stage == "suno_browser_task_ready":
        return "网页任务已准备好，请确认 Chrome/Suno 登录验证后执行自动化。"
    if invalid_audio_count:
        return "检测到异常音频文件，建议运行“检查/修复音频状态”。"
    return "需要进入 Suno 出歌阶段时，这里会显示浏览器、批次和音频恢复状态。"


def _suno_driver_steps(
    stage: str,
    browser: dict[str, Any],
    task_exists: bool,
    plan_file: str,
    valid_audio_count: int,
    invalid_audio_count: int,
) -> list[dict[str, Any]]:
    browser_done = bool(browser.get("chrome_ready") and browser.get("suno_create_ready"))
    plan_done = bool(task_exists or plan_file or stage in {"suno_generation_submitted", "suno_results_ready", "suno_waiting_for_audio", "suno_ranked", "suno_final_approved"})
    execute_done = stage in {"suno_generation_submitted", "suno_results_ready", "suno_waiting_for_audio", "suno_ranked", "suno_final_approved"} or valid_audio_count > 0
    download_done = stage in {"suno_ranked", "suno_final_approved"} or valid_audio_count > 0
    review_done = stage == "suno_final_approved"
    blocked = stage == "suno_browser_needs_attention" or invalid_audio_count > 0

    raw = [
        ("browser", "准备浏览器", browser_done, "确认专用 Chrome、Suno Create 页面、登录和首次验证。"),
        ("plan", "生成执行计划", plan_done, "检查将要填入 Suno 的 Description、Tags 和 Lyrics。"),
        ("execute", "执行生成", execute_done, "把制作包填入 Suno 并提交生成。"),
        ("download", "下载候选", download_done, "导入或下载全部候选音频，校验文件是否可播放。"),
        ("review", "听审定稿", review_done, "进入审核工作台逐首试听，选择最终版本或重生成。"),
    ]
    first_pending = next((key for key, _label, done, _hint in raw if not done), "")
    steps = []
    for key, label, done, hint in raw:
        status = "done" if done else ("current" if key == first_pending else "waiting")
        if blocked and key in {"execute", "download"} and status == "current":
            status = "blocked"
        steps.append({"key": key, "label": label, "status": status, "hint": hint})
    return steps


def _suno_driver_actions(
    stage: str,
    browser: dict[str, Any],
    task_exists: bool,
    valid_audio_count: int,
    invalid_audio_count: int,
) -> list[dict[str, Any]]:
    if not browser.get("chrome_ready") or not browser.get("suno_create_ready"):
        return [{"label": "打开 Suno 专用浏览器", "type": "js", "action": "openSunoBrowser"}]
    if stage in {"suno_browser_task_ready", "suno_browser_needs_attention"} and task_exists:
        return [{"label": "执行 Suno 网页自动化", "type": "project_action", "action": "run_suno_browser_execute"}]
    if stage in {"suno_browser_task_ready", "suno_browser_needs_attention", "suno_waiting_for_audio"}:
        return [{"label": "检查网页执行计划", "type": "project_action", "action": "run_suno_browser_plan"}]
    if stage in {"suno_generation_submitted", "suno_waiting_for_audio"}:
        return [{"label": "自动继续下一步", "type": "project_action", "action": "continue_suno"}]
    if stage == "suno_results_ready":
        return [{"label": "下载全部音频并进入听审", "type": "project_action", "action": "rank_suno"}]
    if stage == "suno_ranked" and valid_audio_count > 0 and invalid_audio_count == 0:
        return [{"label": "进入审核工作台听审", "type": "js", "action": "scrollReview"}]
    if invalid_audio_count > 0:
        return [{"label": "检查/修复音频状态", "type": "project_action", "action": "reconcile_suno_state"}]
    return []


ACTIONS: dict[str, ActionHandler] = {
    "make_strategy": lambda workspace, name, payload: workflow.make_strategy(workspace, name),
    "write_lyrics": _write_lyrics_action,
    "polish_lyrics": lambda workspace, name, payload: workflow.polish_lyrics(workspace, name),
    "send_lyrics_review": lambda workspace, name, payload: workflow.send_lyrics_review(workspace, name, dry_run=bool(payload.get("dry_run", False))),
    "apply_review": _apply_review_action,
    "review_feedback": _review_feedback_action,
    "assistant_chat": _assistant_chat_action,
    "create_branch": _create_branch_action,
    "write_project_review": _write_project_review_action,
    "submit_learning_review": _submit_learning_review_action,
    "resync_feishu_review": _resync_feishu_review_action,
    "archive_project": _archive_project_action,
    "make_suno_prompt": lambda workspace, name, payload: workflow.make_suno_prompt(workspace, name),
    "send_suno_review": lambda workspace, name, payload: workflow.send_suno_review(workspace, name, dry_run=bool(payload.get("dry_run", False))),
    "generate_suno": _generate_suno_action,
    "run_suno_browser_plan": lambda workspace, name, payload: workflow.run_suno_browser(workspace, name, dry_run=True),
    "run_suno_browser_execute": lambda workspace, name, payload: workflow.run_suno_browser(workspace, name, execute=True, wait_seconds=int(payload.get("wait_seconds") or 900)),
    "continue_suno": lambda workspace, name, payload: workflow.continue_suno(workspace, name),
    "rank_suno": lambda workspace, name, payload: workflow.rank_suno(workspace, name),
    "reconcile_suno_state": lambda workspace, name, payload: workflow.reconcile_suno_state(workspace, name),
}
