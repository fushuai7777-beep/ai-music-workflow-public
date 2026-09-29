from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


LIBRARY_PATHS_FILENAME = ".ai_music_workflow_library_paths.json"
DEFAULT_LIBRARY_DIRNAME = "producer_style_library"


def library_paths_config_path(workspace: Path) -> Path:
    return workspace.resolve() / LIBRARY_PATHS_FILENAME


def default_library_root(workspace: Path) -> Path:
    return (workspace.resolve() / DEFAULT_LIBRARY_DIRNAME).resolve()


def configured_primary_library_root(workspace: Path) -> Path:
    config = load_library_paths_config(workspace)
    return Path(str(config["primary_path"])).resolve()


def load_library_paths_config(workspace: Path) -> dict[str, Any]:
    workspace = workspace.resolve()
    path = library_paths_config_path(workspace)
    raw: dict[str, Any] = {}
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                raw = loaded
        except (OSError, json.JSONDecodeError):
            raw = {}
    return _normalize_config(workspace, raw)


def save_library_paths_config(
    workspace: Path,
    primary_path: str | Path | None = None,
    external_paths: list[dict[str, Any] | str] | None = None,
) -> dict[str, Any]:
    workspace = workspace.resolve()
    payload: dict[str, Any] = {
        "primary_path": str(primary_path or ""),
        "external_paths": external_paths or [],
        "updated_at": datetime.now().isoformat(timespec="seconds"),
    }
    normalized = _normalize_config(workspace, payload)
    file_payload = {
        "primary_path": normalized["primary_path"],
        "external_paths": [
            {
                "path": item["path"],
                "label": item["label"],
                "enabled": item["enabled"],
                "read_only": True,
            }
            for item in normalized["external_paths"]
        ],
        "updated_at": payload["updated_at"],
    }
    path = library_paths_config_path(workspace)
    path.write_text(json.dumps(file_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return _normalize_config(workspace, file_payload)


def library_paths_status(workspace: Path) -> dict[str, Any]:
    config = load_library_paths_config(workspace)
    sources = iter_library_sources(workspace, include_missing=True)
    return {
        **config,
        "sources": [_source_to_dict(item) for item in sources],
        "source_count": len([item for item in sources if item["enabled"] and item["exists"]]),
    }


def iter_library_sources(workspace: Path, include_missing: bool = False) -> list[dict[str, Any]]:
    config = load_library_paths_config(workspace)
    sources: list[dict[str, Any]] = []
    primary = Path(str(config["primary_path"])).resolve()
    primary_source = {
        "role": "primary",
        "label": "主素材库",
        "path": primary,
        "enabled": True,
        "read_only": False,
        "exists": primary.exists(),
    }
    if include_missing or primary_source["exists"]:
        sources.append(primary_source)
    for item in config["external_paths"]:
        source = {
            "role": "external",
            "label": str(item.get("label") or Path(str(item.get("path"))).name or "外部素材库"),
            "path": Path(str(item.get("path"))).resolve(),
            "enabled": bool(item.get("enabled", True)),
            "read_only": True,
            "exists": Path(str(item.get("path"))).resolve().exists(),
        }
        if source["enabled"] and (include_missing or source["exists"]):
            sources.append(source)
    return sources


def _normalize_config(workspace: Path, raw: dict[str, Any]) -> dict[str, Any]:
    workspace = workspace.resolve()
    default_root = default_library_root(workspace)
    primary = _resolve_user_path(workspace, raw.get("primary_path")) if raw.get("primary_path") else default_root
    external_paths: list[dict[str, Any]] = []
    seen = {_dedupe_key(primary)}
    raw_external = raw.get("external_paths", [])
    if not isinstance(raw_external, list):
        raw_external = []
    for item in raw_external:
        entry = _normalize_external_path(workspace, item)
        if not entry:
            continue
        key = _dedupe_key(Path(entry["path"]))
        if key in seen:
            continue
        seen.add(key)
        external_paths.append(entry)
    return {
        "config_path": str(library_paths_config_path(workspace)),
        "default_path": str(default_root),
        "primary_path": str(primary),
        "primary_is_default": _dedupe_key(primary) == _dedupe_key(default_root),
        "external_paths": external_paths,
    }


def _normalize_external_path(workspace: Path, item: dict[str, Any] | str) -> dict[str, Any] | None:
    if isinstance(item, str):
        raw_path = item
        label = ""
        enabled = True
    elif isinstance(item, dict):
        raw_path = str(item.get("path") or "")
        label = str(item.get("label") or "")
        enabled = bool(item.get("enabled", True))
    else:
        return None
    if not raw_path.strip():
        return None
    path = _resolve_user_path(workspace, raw_path)
    return {
        "path": str(path),
        "label": label.strip() or path.name or "外部素材库",
        "enabled": enabled,
        "read_only": True,
        "exists": path.exists(),
    }


def _resolve_user_path(workspace: Path, raw_path: Any) -> Path:
    path = Path(str(raw_path)).expanduser()
    if not path.is_absolute():
        path = workspace / path
    return path.resolve()


def _dedupe_key(path: Path) -> str:
    text = str(path.resolve())
    return text.casefold()


def _source_to_dict(source: dict[str, Any]) -> dict[str, Any]:
    return {
        "role": source["role"],
        "label": source["label"],
        "path": str(source["path"]),
        "enabled": bool(source["enabled"]),
        "read_only": bool(source["read_only"]),
        "exists": bool(source["exists"]),
    }
