from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any, Iterable

from .desktop_app import MUST_EXCLUDE, desktop_app_readiness


REPORT_PATH = Path("docs") / "release_safety_report.json"
SENSITIVE_FILE_NAMES = {
    ".ai_music_workflow.secrets.json",
    ".ai_music_workflow.secrets.enc.json",
    ".ai_music_workflow_model_health.json",
    ".ai_music_workflow_library_paths.json",
    "config.yaml",
}
DISTRIBUTABLE_FILES = (
    "README.md",
    "config.example.yaml",
    "requirements.txt",
    "start_local_console.cmd",
    "docs/DEVELOPMENT.md",
    "docs/DESKTOP_APP_DECISION.md",
    "docs/desktop_app_packaging_manifest.json",
)
DISTRIBUTABLE_DOC_GLOBS = (
    "docs/*.md",
)
LOCAL_ONLY_DOCS = {
    "docs/INTERNAL_DEVELOPMENT_LOG.md",
    "docs/2026-07-21-github-release-and-demo-video-plan.md",
}
DISTRIBUTABLE_DIRS = (
    "ai_music_workflow",
    "desktop_app_shell",
)
EXCLUDED_SCAN_DIRS = {
    ".git",
    ".app_deps",
    ".tmp_flow_tests",
    "__pycache__",
    "backups",
    "chrome_suno_profile",
    ".chrome-suno-automation-profile",
    "desktop_launcher",
    "producer_style_library",
    "projects",
    "node_modules",
    "target",
    "gen",
    "tests",
}
SECRET_PATTERNS = (
    re.compile(r"\bsk-(?!test|example|placeholder)[A-Za-z0-9_\-]{20,}"),
    re.compile(r"\bsk-proj-(?!test|example|placeholder)[A-Za-z0-9_\-]{20,}"),
    re.compile(r"\bxai-(?!test|example|placeholder)[A-Za-z0-9_\-]{20,}"),
    re.compile(r"\bark-(?!test|example|placeholder)[A-Za-z0-9_\-]{20,}"),
    re.compile(r"\bapikey-(?!test|example|placeholder)[A-Za-z0-9_\-]{12,}"),
    re.compile(r"(?i)(app_secret|api[_ -]?key|endpoint[_ -]?id|resource[_ -]?id)\s*[=:]\s*['\"]?[A-Za-z0-9_\-]{16,}"),
)
WINDOWS_ABSOLUTE_PATH = re.compile(r"\b[A-Za-z]:\\[^\"'\r\n<>|]+")


def release_safety_check(
    workspace: Path,
    write_report: bool = False,
    tracked_files: Iterable[str] | None = None,
) -> dict[str, Any]:
    workspace = workspace.resolve()
    manifest_path = workspace / "docs" / "desktop_app_packaging_manifest.json"
    manifest = _read_json(manifest_path)
    desktop_status = desktop_app_readiness(workspace)
    files = _collect_distributable_files(workspace)
    secret_hits = _scan_secret_hits(workspace, files)
    path_hits = _scan_absolute_path_hits(workspace, files)
    tracked_boundary = _check_tracked_release_boundary(workspace, tracked_files)
    checks = [
        _check_desktop_ready(desktop_status),
        _check_manifest_security(manifest),
        _check_must_exclude_boundaries(manifest),
        tracked_boundary,
        _check_sensitive_files_excluded(workspace, manifest),
        _check_secret_hits(secret_hits),
        _check_absolute_path_hits(path_hits),
    ]
    ready = all(item["ok"] for item in checks)
    result = {
        "status": "ready" if ready else "needs_attention",
        "ready": ready,
        "generated_report": write_report,
        "scanned_files": [_relative_text(workspace, path) for path in files],
        "secret_hits": secret_hits,
        "absolute_path_hits": path_hits,
        "tracked_forbidden_files": tracked_boundary["details"]["tracked_forbidden"],
        "checks": checks,
        "safe_note": "发布前安全扫描只检查可分发源码、文档和封装清单；不会扫描或打包项目产物、风格库、本机凭证、备份、Chrome 缓存或运行日志。",
    }
    if write_report:
        report_path = workspace / REPORT_PATH
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result["report_path"] = str(report_path.resolve())
    return result


def _collect_distributable_files(workspace: Path) -> list[Path]:
    files: list[Path] = []
    for item in DISTRIBUTABLE_FILES:
        path = workspace / item
        if path.is_file():
            files.append(path)
    for pattern in DISTRIBUTABLE_DOC_GLOBS:
        for path in workspace.glob(pattern):
            if path.is_file() and not _is_excluded_path(workspace, path) and _relative_text(workspace, path) not in LOCAL_ONLY_DOCS:
                files.append(path)
    for item in DISTRIBUTABLE_DIRS:
        root = workspace / item
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if not path.is_file() or _is_excluded_path(workspace, path):
                continue
            if path.suffix.lower() in {".py", ".yaml", ".yml", ".json", ".md", ".txt", ".rs", ".toml", ".html", ".ps1"}:
                files.append(path)
    return sorted(set(files))


def _is_excluded_path(workspace: Path, path: Path) -> bool:
    try:
        relative = path.relative_to(workspace)
    except ValueError:
        return True
    return any(part in EXCLUDED_SCAN_DIRS for part in relative.parts) or path.name in SENSITIVE_FILE_NAMES


def _scan_secret_hits(workspace: Path, files: list[Path]) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    for path in files:
        text = _read_text(path)
        for index, line in enumerate(text.splitlines(), start=1):
            for pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    hits.append(
                        {
                            "file": _relative_text(workspace, path),
                            "line": index,
                            "kind": "possible_secret",
                            "preview": _redact(line.strip()),
                        }
                    )
    return hits


def _scan_absolute_path_hits(workspace: Path, files: list[Path]) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    workspace_text = str(workspace)
    for path in files:
        text = _read_text(path)
        for index, line in enumerate(text.splitlines(), start=1):
            matches = WINDOWS_ABSOLUTE_PATH.findall(line)
            if workspace_text in line or matches:
                hits.append(
                    {
                        "file": _relative_text(workspace, path),
                        "line": index,
                        "kind": "absolute_path",
                        "preview": _redact_path(line.strip()),
                    }
                )
    return hits


def _check_desktop_ready(status: dict[str, Any]) -> dict[str, Any]:
    return {
        "key": "desktop_app_readiness",
        "label": "桌面 App 封装准备",
        "ok": bool(status.get("ready")),
        "summary": "桌面 App 封装检查通过。" if status.get("ready") else "桌面 App 封装检查仍有问题。",
        "details": {"status": status.get("status"), "checks": status.get("checks", [])},
    }


def _check_manifest_security(manifest: dict[str, Any]) -> dict[str, Any]:
    runtime_security = manifest.get("runtime_security") if isinstance(manifest, dict) else {}
    ok = isinstance(runtime_security, dict) and runtime_security.get("local_api_token") == "enabled"
    return {
        "key": "runtime_security",
        "label": "本地 API 运行态令牌",
        "ok": ok,
        "summary": "封装清单已记录本地 API 运行态 token。" if ok else "封装清单缺少本地 API 运行态 token 状态。",
        "details": {"runtime_security": runtime_security},
    }


def _check_must_exclude_boundaries(manifest: dict[str, Any]) -> dict[str, Any]:
    excluded = set(manifest.get("must_exclude", []) if isinstance(manifest, dict) else [])
    required = set(MUST_EXCLUDE)
    missing = sorted(required - excluded)
    return {
        "key": "must_exclude_boundaries",
        "label": "安装包排除边界",
        "ok": not missing,
        "summary": "安装包排除边界完整。" if not missing else f"安装包排除边界缺少：{', '.join(missing)}",
        "details": {"missing": missing, "required": sorted(required)},
    }


def _check_sensitive_files_excluded(workspace: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    package_include = set(manifest.get("package_include", []) if isinstance(manifest, dict) else [])
    leaked = sorted(item for item in SENSITIVE_FILE_NAMES if item in package_include)
    present_local = sorted(item for item in SENSITIVE_FILE_NAMES if (workspace / item).exists())
    return {
        "key": "sensitive_files_excluded",
        "label": "本机敏感文件不进入包",
        "ok": not leaked,
        "summary": "本机敏感文件未进入 package_include。" if not leaked else f"package_include 包含敏感文件：{', '.join(leaked)}",
        "details": {"leaked": leaked, "present_local_only": present_local},
    }


def _check_tracked_release_boundary(workspace: Path, tracked_files: Iterable[str] | None = None) -> dict[str, Any]:
    if tracked_files is None:
        tracked_files = _git_tracked_files(workspace)
    tracked = sorted({_normalize_tracked_path(item) for item in tracked_files if item})
    forbidden = [item for item in tracked if _is_forbidden_tracked_path(item)]
    return {
        "key": "tracked_release_boundary",
        "label": "Git tracked release boundary",
        "ok": not forbidden,
        "summary": "Git tracked files respect the local-only release boundary."
        if not forbidden
        else f"Git is tracking local-only files: {', '.join(forbidden[:5])}",
        "details": {"tracked_forbidden": forbidden, "tracked_checked": bool(tracked)},
    }


def _git_tracked_files(workspace: Path) -> list[str]:
    try:
        completed = subprocess.run(
            ["git", "-C", str(workspace), "ls-files"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if completed.returncode != 0:
        return []
    return [line.strip() for line in completed.stdout.splitlines() if line.strip()]


def _normalize_tracked_path(path: str) -> str:
    return path.replace("\\", "/").strip("/")


def _is_forbidden_tracked_path(path: str) -> bool:
    if Path(path).name in SENSITIVE_FILE_NAMES or path in SENSITIVE_FILE_NAMES:
        return True
    for excluded in MUST_EXCLUDE:
        normalized = _normalize_tracked_path(excluded)
        if not normalized:
            continue
        if normalized.endswith("/"):
            if path.startswith(normalized):
                return True
            continue
        if path == normalized or path.startswith(f"{normalized}/"):
            return True
    return False


def _check_secret_hits(hits: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "key": "secret_scan",
        "label": "真实 Key 形态扫描",
        "ok": not hits,
        "summary": "可分发文件中未发现真实 Key 形态。" if not hits else f"发现 {len(hits)} 处疑似敏感凭证。",
        "details": {"hits": hits},
    }


def _check_absolute_path_hits(hits: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "key": "absolute_path_scan",
        "label": "本机绝对路径扫描",
        "ok": not hits,
        "summary": "可分发文件中未发现本机绝对路径。" if not hits else f"发现 {len(hits)} 处本机绝对路径。",
        "details": {"hits": hits},
    }


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _relative_text(workspace: Path, path: Path) -> str:
    return path.relative_to(workspace).as_posix()


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _redact(text: str) -> str:
    redacted = text
    for pattern in SECRET_PATTERNS:
        redacted = pattern.sub("[REDACTED]", redacted)
    return redacted[:240]


def _redact_path(text: str) -> str:
    return WINDOWS_ABSOLUTE_PATH.sub("[LOCAL_PATH]", text)[:240]
