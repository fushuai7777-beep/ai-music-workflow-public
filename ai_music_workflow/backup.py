from __future__ import annotations

import json
import re
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

from .config import ENCRYPTED_LOCAL_SECRETS_FILENAME, LOCAL_SECRETS_FILENAME, parse_config_text
from .producer_profile import library_root


BACKUP_DIRNAME = "backups"
BACKUP_PREFIX = "ai_music_workflow_migration"
SECRET_PATTERNS = (
    re.compile(r"\bsk-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"\bsk-proj-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"\bxai-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"\bark-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"\bapikey-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"(?i)(api[_ -]?key|app[_ -]?secret|token|secret)(\s*[=:：]\s*)([^\s，,；;]{8,})"),
)
TEXT_SUFFIXES = {
    ".txt",
    ".md",
    ".json",
    ".yaml",
    ".yml",
    ".csv",
    ".log",
    ".html",
    ".css",
    ".js",
}
EXCLUDED_NAMES = {
    ".git",
    "__pycache__",
    ".app_deps",
    ".tmp_flow_tests",
    "chrome_suno_profile",
    ".chrome-suno-automation-profile",
    BACKUP_DIRNAME,
}
EXCLUDED_FILES = {
    LOCAL_SECRETS_FILENAME,
    ENCRYPTED_LOCAL_SECRETS_FILENAME,
    ".ai_music_workflow_model_health.json",
    ".ai_music_workflow_library_paths.json",
    "config.yaml",
}


def backup_status(workspace: Path) -> dict[str, Any]:
    backup_dir = workspace / BACKUP_DIRNAME
    backups = []
    if backup_dir.exists():
        for path in sorted(backup_dir.glob(f"{BACKUP_PREFIX}_*.zip"), key=lambda item: item.stat().st_mtime, reverse=True)[:20]:
            stat = path.stat()
            backups.append(
                {
                    "name": path.name,
                    "path": str(path.resolve()),
                    "size_bytes": stat.st_size,
                    "updated_at": datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds"),
                }
            )
    return {
        "path": str(backup_dir.resolve()),
        "exists": backup_dir.exists(),
        "count": len(backups),
        "latest": backups[0] if backups else None,
        "backups": backups,
        "excludes": sorted(EXCLUDED_FILES | EXCLUDED_NAMES),
        "safe_note": "迁移包不会包含 API Key、App Secret、本机凭证文件、模型健康记录、Chrome 缓存或 raw config.yaml。",
    }


def create_migration_backup(workspace: Path, output_dir: str | None = None) -> dict[str, Any]:
    workspace = workspace.resolve()
    backup_dir = Path(output_dir).resolve() if output_dir else workspace / BACKUP_DIRNAME
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    archive_path = backup_dir / f"{BACKUP_PREFIX}_{stamp}.zip"
    included: list[str] = []
    skipped: list[dict[str, str]] = []
    roots = [
        ("projects", workspace / "projects"),
        ("producer_style_library", library_root(workspace)),
    ]
    manifest: dict[str, Any] = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "source_workspace_name": workspace.name,
        "includes": [name for name, path in roots if path.exists()],
        "excluded_sensitive_items": sorted(EXCLUDED_FILES | EXCLUDED_NAMES),
        "skipped_files": skipped,
        "credential_policy": "API Key、App Secret、资源 ID、Endpoint ID 和本机凭证不会写入迁移包；新机器需要重新配置。",
    }
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for root_name, root_path in roots:
            if not root_path.exists():
                continue
            for path in sorted(root_path.rglob("*")):
                if not path.is_file():
                    continue
                rel = Path(root_name) / path.relative_to(root_path)
                reason = _skip_reason(rel)
                if reason:
                    skipped.append({"path": rel.as_posix(), "reason": reason})
                    continue
                if _text_file_has_secret(path):
                    skipped.append({"path": rel.as_posix(), "reason": "疑似包含密钥，已从迁移包排除"})
                    continue
                arcname = rel.as_posix()
                zf.write(path, arcname)
                included.append(arcname)
        config_reference = _sanitized_config_reference(workspace)
        zf.writestr("migration/config_reference.json", json.dumps(config_reference, ensure_ascii=False, indent=2))
        zf.writestr("migration/README_IMPORT.md", _migration_readme())
        manifest["file_count"] = len(included) + 2
        manifest["included_files"] = included[:200]
        zf.writestr("migration/backup_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
    return {
        "status": "created",
        "path": str(archive_path.resolve()),
        "size_bytes": archive_path.stat().st_size,
        "file_count": manifest["file_count"],
        "skipped_count": len(skipped),
        "skipped_files": skipped[:100],
        "message": "迁移备份包已生成；不包含本机凭证和 API Key，新机器需要重新配置模型、飞书和 Suno 凭证。",
    }


def import_migration_backup(workspace: Path, archive_path: str, overwrite: bool = False) -> dict[str, Any]:
    workspace = workspace.resolve()
    source = Path(archive_path).resolve()
    if not source.exists() or not source.is_file():
        raise FileNotFoundError(f"找不到迁移包：{source}")
    imported: list[str] = []
    skipped: list[dict[str, str]] = []
    allowed_roots = ("projects/", "producer_style_library/")
    with zipfile.ZipFile(source) as zf:
        for member in zf.infolist():
            name = member.filename.replace("\\", "/")
            if member.is_dir():
                continue
            if not name.startswith(allowed_roots):
                continue
            target = (workspace / name).resolve()
            try:
                target.relative_to(workspace)
            except ValueError:
                skipped.append({"path": name, "reason": "路径不在工作区内"})
                continue
            if target.exists() and not overwrite:
                skipped.append({"path": name, "reason": "目标已存在，未覆盖"})
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member) as src, target.open("wb") as dst:
                dst.write(src.read())
            imported.append(name)
    return {
        "status": "imported",
        "archive": str(source),
        "imported_count": len(imported),
        "skipped_count": len(skipped),
        "imported_files": imported[:100],
        "skipped_files": skipped[:100],
        "message": "迁移包已导入；模型、飞书、Suno 等凭证需要在本机重新配置。",
    }


def _skip_reason(rel: Path) -> str:
    parts = set(rel.parts)
    if parts & EXCLUDED_NAMES:
        return "本地缓存、备份或运行时目录不进入迁移包"
    if rel.name in EXCLUDED_FILES:
        return "本机凭证、健康记录或 raw config 不进入迁移包"
    if rel.suffix.lower() == ".pyc":
        return "Python 缓存不进入迁移包"
    if len(rel.parts) >= 3 and rel.parts[0] == "projects" and rel.parts[-2] == "logs" and rel.suffix.lower() == ".log":
        return "运行日志不进入迁移包"
    return ""


def _text_file_has_secret(path: Path) -> bool:
    if path.suffix.lower() not in TEXT_SUFFIXES:
        return False
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return True
    return any(pattern.search(text) for pattern in SECRET_PATTERNS)


def _sanitized_config_reference(workspace: Path) -> dict[str, Any]:
    path = workspace / "config.yaml"
    if not path.exists():
        return {"config_exists": False, "note": "当前工作区没有 config.yaml；新机器可从 config.example.yaml 初始化。"}
    try:
        config = parse_config_text(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"config_exists": True, "readable": False, "error": str(exc)}
    return {
        "config_exists": True,
        "readable": True,
        "sanitized": _sanitize_config(config),
        "note": "这里仅用于迁移参考；所有 API Key、App Secret、资源 ID、Endpoint ID 和接收 ID 均已隐藏。",
    }


def _sanitize_config(value: Any, key: str = "") -> Any:
    lowered = key.lower()
    sensitive_key = any(token in lowered for token in ("secret", "token", "api_key", "apikey", "resource", "endpoint", "app_id", "receive_id"))
    if sensitive_key:
        return "[需在新机器重新配置]"
    if isinstance(value, dict):
        return {name: _sanitize_config(item, name) for name, item in value.items()}
    if isinstance(value, list):
        return [_sanitize_config(item, key) for item in value]
    if isinstance(value, str):
        if any(pattern.search(value) for pattern in SECRET_PATTERNS):
            return "[已隐藏密钥]"
        if lowered == "model" and not value.startswith("${") and value.startswith(("ep-", "ark-", "apikey-")):
            return "[需在新机器重新配置]"
    return value


def _migration_readme() -> str:
    return """# AI 音乐创作助手迁移说明

本迁移包用于换电脑或版本升级时保留项目资产和制作人风格库。

已包含：

- projects/ 下的项目文件和产物。
- producer_style_library/ 下的制作人风格库、学习记忆和已归档素材。
- migration/config_reference.json 脱敏配置参考。
- migration/backup_manifest.json 备份清单。

不会包含：

- API Key、App Secret、资源 ID、Endpoint ID。
- .ai_music_workflow.secrets.json 本机凭证文件。
- config.yaml 原始配置文件。
- 模型健康记录、Chrome/Suno 缓存、运行日志、Git 目录。

导入后请在新机器重新配置模型、飞书、Suno 等凭证，再运行准备状态检查。
"""
