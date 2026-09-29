from __future__ import annotations

import json
import threading
from datetime import datetime
from contextlib import contextmanager
from pathlib import Path
from typing import Any

_LOCKS: dict[str, threading.RLock] = {}
_LOCKS_GUARD = threading.Lock()


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def default_state(project_name: str) -> dict[str, Any]:
    return {
        "project_name": project_name,
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "stage": "created",
        "strategy": {},
        "lyrics": {"candidates": [], "top3": [], "final": ""},
        "reviews": [],
        "suno": {"prompt_package": {}, "batches": [], "candidates": [], "top3": []},
    }


def state_path(project_root: Path) -> Path:
    return project_root / "project_state.json"


def load_state(project_root: Path) -> dict[str, Any]:
    path = state_path(project_root)
    if not path.exists():
        raise FileNotFoundError(f"找不到项目状态文件：{path}")
    return json.loads(path.read_text(encoding="utf-8"))


def save_state(project_root: Path, state: dict[str, Any]) -> None:
    state["updated_at"] = now_iso()
    path = state_path(project_root)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp_path.replace(path)


@contextmanager
def project_state_lock(project_root: Path):
    key = str(project_root.resolve())
    with _LOCKS_GUARD:
        lock = _LOCKS.setdefault(key, threading.RLock())
    with lock:
        yield


def append_log(project_root: Path, event: str, payload: dict[str, Any]) -> None:
    log_path = project_root / "logs" / "workflow.log"
    record = {"time": now_iso(), "event": event, "payload": payload}
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
