from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path
from typing import Any

from .config import env_or_value


def generate_suno(
    config: dict[str, Any],
    project_root: Path,
    prompt_package: dict[str, Any],
    batch_dir: Path | None = None,
    target_count: int = 2,
) -> dict[str, Any]:
    suno = config.get("suno", {})
    api = suno.get("api", {})
    target_count = max(1, min(int(target_count or 2), 10))
    if api.get("enabled") and api.get("base_url"):
        return _generate_api(api, prompt_package, target_count=target_count)
    generation_clicks = max(1, (target_count + 1) // 2)
    task = {
        "mode": "browser_fallback",
        "message": (
            "未配置Suno第三方API，已生成浏览器自动化/人工兜底任务。"
            "Suno 网页首次生成歌曲通常会触发 hCaptcha 人机验证；"
            "请制作人提前打开 Suno Create 页面、登录账号，并先完成首次验证，"
            "再交给自动化继续生成、下载和推送飞书。"
        ),
        "preflight": [
            "打开 Suno 网页版 Create 页面。",
            "确认账号已登录。",
            "首次生成前先完成可能出现的 hCaptcha 人机验证。",
            "验证完成后保持 Chrome 窗口打开，再启动或继续自动化。",
        ],
        "prompt_package": prompt_package,
        "target_audio_count": target_count,
        "generation_clicks": generation_clicks,
        "title": prompt_package.get("title", ""),
        "description": prompt_package.get("description") or prompt_package.get("style_prompt", ""),
        "style_prompt": prompt_package.get("style_prompt") or prompt_package.get("description", ""),
        "tags": prompt_package.get("tags", []),
        "tags_text": prompt_package.get("tags_text", ""),
        "lyrics": prompt_package.get("lyrics", ""),
    }
    target_dir = batch_dir or project_root / "05_suno"
    target_dir.mkdir(parents=True, exist_ok=True)
    task_path = target_dir / "browser_task.json"
    task_path.write_text(json.dumps(task, ensure_ascii=False, indent=2), encoding="utf-8")
    result = {
        "status": "fallback_created",
        "task_file": str(task_path),
        "items": [],
        "target_audio_count": target_count,
        "generation_clicks": generation_clicks,
    }
    if batch_dir:
        result["batch_dir"] = str(batch_dir)
    return result


def _generate_api(api: dict[str, Any], prompt_package: dict[str, Any], target_count: int = 2) -> dict[str, Any]:
    base_url = str(api["base_url"]).rstrip("/")
    path = str(api.get("generate_path", "/generate"))
    url = base_url + path
    api_key = env_or_value(str(api.get("api_key", "")))
    payload = {
        "prompt": prompt_package.get("lyrics", ""),
        "style": prompt_package.get("style_prompt", ""),
        "tags": prompt_package.get("tags", []),
        "title": prompt_package.get("title", ""),
        "count": max(1, min(int(target_count or 2), 10)),
    }
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=90) as response:
        data = json.loads(response.read().decode("utf-8"))
    return {"status": "submitted", "response": data, "items": _extract_items(data)}


def poll_suno_api(config: dict[str, Any], batch: dict[str, Any], wait_seconds: int = 0) -> dict[str, Any]:
    suno = config.get("suno", {})
    api = suno.get("api", {})
    if not api.get("enabled") or not api.get("base_url"):
        raise RuntimeError("没有配置 Suno API，无法轮询出歌结果。")
    task_id = _extract_task_id(batch)
    if not task_id:
        raise RuntimeError("上一轮 Suno API 提交结果里没有 task_id/id，无法轮询结果。")
    if wait_seconds > 0:
        time.sleep(wait_seconds)
    base_url = str(api["base_url"]).rstrip("/")
    status_path = str(api.get("status_path") or "/status/{task_id}").format(task_id=task_id)
    url = base_url + status_path
    api_key = env_or_value(str(api.get("api_key", "")))
    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    request = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(request, timeout=90) as response:
        data = json.loads(response.read().decode("utf-8"))
    return {"status": "polled", "task_id": task_id, "response": data, "items": _extract_items(data)}


def _extract_items(data: Any) -> list[Any]:
    if isinstance(data, list):
        return data
    if not isinstance(data, dict):
        return []
    items = data.get("items")
    if isinstance(items, list):
        return items
    nested = data.get("data")
    if isinstance(nested, dict):
        for key in ("items", "songs", "audios", "clips"):
            value = nested.get(key)
            if isinstance(value, list):
                return value
    for key in ("songs", "audios", "clips"):
        value = data.get(key)
        if isinstance(value, list):
            return value
    return []


def _extract_task_id(batch: dict[str, Any]) -> str:
    for key in ("task_id", "id", "job_id"):
        value = batch.get(key)
        if value:
            return str(value)
    response = batch.get("response")
    if isinstance(response, dict):
        for key in ("task_id", "id", "job_id"):
            value = response.get(key)
            if value:
                return str(value)
        nested = response.get("data")
        if isinstance(nested, dict):
            for key in ("task_id", "id", "job_id"):
                value = nested.get(key)
                if value:
                    return str(value)
    return ""
