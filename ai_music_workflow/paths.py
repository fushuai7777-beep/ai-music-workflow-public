from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
import json


PROJECT_SUBDIRS = [
    "01_brief",
    "01_brief/references",
    "02_strategy",
    "03_lyrics",
    "04_docs",
    "05_suno",
    "06_final",
    "07_communication",
    "07_branches",
    "logs",
]


def slugify_project_name(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\s]+', "_", name.strip())
    cleaned = cleaned.strip("._")
    if not cleaned:
        raise ValueError("项目名不能为空。")
    return cleaned


def projects_root(workspace: Path) -> Path:
    return workspace / "projects"


def project_dir(workspace: Path, project_name: str) -> Path:
    root = projects_root(workspace)
    slug = slugify_project_name(project_name)
    exact = root / slug
    if exact.exists():
        return exact
    matches = _find_project_dirs(root, slug)
    if matches:
        return matches[0]
    return exact


def new_project_dir(workspace: Path, project_name: str) -> Path:
    root = projects_root(workspace)
    slug = slugify_project_name(project_name)
    date_prefix = datetime.now().strftime("%Y%m%d")
    base = root / f"{date_prefix}_{slug}"
    if not base.exists():
        return base
    index = 2
    while True:
        candidate = root / f"{date_prefix}_{slug}_{index:02d}"
        if not candidate.exists():
            return candidate
        index += 1


def ensure_project_dirs(root: Path) -> None:
    for subdir in PROJECT_SUBDIRS:
        (root / subdir).mkdir(parents=True, exist_ok=True)


def _find_project_dirs(root: Path, slug: str) -> list[Path]:
    if not root.exists():
        return []
    matches: list[Path] = []
    candidates = [path.parent for path in root.rglob("project_state.json")]
    for candidate in candidates:
        if not candidate.is_dir():
            continue
        if candidate.name == slug or candidate.name.endswith(f"_{slug}") or re.search(rf"^\d{{8}}_{re.escape(slug)}(?:_\d{{2}})?$", candidate.name):
            matches.append(candidate)
            continue
        state_path = candidate / "project_state.json"
        if state_path.exists():
            try:
                state = json.loads(state_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if str(state.get("project_name") or "") == slug:
                matches.append(candidate)
    return sorted(matches, key=lambda item: item.stat().st_mtime, reverse=True)
