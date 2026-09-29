from __future__ import annotations

import re
import shutil
import urllib.parse
import urllib.request
import wave
from pathlib import Path
from typing import Any


AUDIO_URL_KEYS = (
    "mp3_url",
    "audio_url",
    "source_audio_url",
    "stream_audio_url",
    "download_url",
    "song_url",
    "url",
)
MAX_AUDIO_BYTES = 80 * 1024 * 1024


def download_candidate_mp3(items: list[dict[str, Any]], target_dir: Path) -> list[dict[str, Any]]:
    target_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []
    for index, item in enumerate(items, start=1):
        audio_url = find_audio_url(item)
        title = str(item.get("title") or "未命名歌曲").strip()
        file_stem = _safe_name(f"{title}_{index:02d}")
        target_path = target_dir / f"{file_stem}.mp3"
        record = {
            "candidate_number": index,
            "id": item.get("id"),
            "title": item.get("title"),
            "source_url": audio_url,
            "path": str(target_path),
            "downloaded": False,
        }
        if not audio_url:
            record["error"] = "No MP3/audio URL found in Suno result item."
            results.append(record)
            continue
        try:
            _download_audio(audio_url, target_path)
            record["downloaded"] = True
            record["audio_check"] = audio_file_diagnostics(target_path)
        except Exception as exc:
            record["error"] = str(exc)
        results.append(record)
    return results


def audio_file_diagnostics(path: Path | str) -> dict[str, Any]:
    target = Path(path)
    result: dict[str, Any] = {
        "path": str(target),
        "exists": target.exists(),
        "ok": False,
        "format": "",
        "size_bytes": 0,
        "duration_sec": None,
        "reason": "",
    }
    if not target.exists() or not target.is_file():
        result["reason"] = "文件不存在"
        return result
    size = target.stat().st_size
    result["size_bytes"] = size
    if size < 1024:
        result["reason"] = "文件过小，可能不是完整音频"
    suffix = target.suffix.lower().lstrip(".")
    with target.open("rb") as handle:
        header = handle.read(16)
    if suffix == "wav" or header.startswith(b"RIFF"):
        result["format"] = "wav"
        try:
            with wave.open(str(target), "rb") as handle:
                frames = handle.getnframes()
                rate = handle.getframerate()
                result["duration_sec"] = round(frames / rate, 3) if rate else None
            result["ok"] = size >= 1024
            if not result["reason"]:
                result["reason"] = "OK"
            return result
        except wave.Error as exc:
            result["reason"] = f"WAV 解析失败：{exc}"
            return result
    if suffix in {"mp3", "mpeg"} or header.startswith(b"ID3") or (len(header) >= 2 and header[0] == 0xFF and (header[1] & 0xE0) == 0xE0):
        result["format"] = "mp3"
        header_ok = header.startswith(b"ID3") or (len(header) >= 2 and header[0] == 0xFF and (header[1] & 0xE0) == 0xE0)
        result["ok"] = header_ok and size >= 1024
        if not header_ok:
            result["reason"] = "MP3 文件头异常"
        elif size < 1024:
            result["reason"] = "MP3 文件过小，可能下载不完整"
        else:
            result["reason"] = "OK"
        return result
    result["format"] = suffix or "unknown"
    if not result["reason"]:
        result["reason"] = "无法识别音频格式"
    return result


def download_top_mp3(items: list[dict[str, Any]], target_dir: Path) -> list[dict[str, Any]]:
    return download_candidate_mp3(items, target_dir)


def find_audio_url(value: Any) -> str:
    if isinstance(value, dict):
        for key in AUDIO_URL_KEYS:
            candidate = value.get(key)
            if isinstance(candidate, str) and _looks_like_audio(candidate):
                return candidate
        for child in value.values():
            found = find_audio_url(child)
            if found:
                return found
    if isinstance(value, list):
        for child in value:
            found = find_audio_url(child)
            if found:
                return found
    if isinstance(value, str) and _looks_like_audio(value):
        return value
    return ""


def _download_audio(source: str, target_path: Path) -> None:
    parsed = urllib.parse.urlparse(source)
    if parsed.scheme in ("http", "https"):
        request = urllib.request.Request(source, headers={"User-Agent": "ai-music-workflow/0.1"})
        with urllib.request.urlopen(request, timeout=120) as response:
            content_type = response.headers.get("Content-Type", "").lower()
            if content_type and not (
                content_type.startswith("audio/")
                or "octet-stream" in content_type
                or "mpeg" in content_type
            ):
                raise ValueError(f"Unexpected audio content type: {content_type}")
            data = response.read(MAX_AUDIO_BYTES + 1)
        if len(data) > MAX_AUDIO_BYTES:
            raise ValueError("Audio file is too large to download safely.")
        target_path.write_bytes(data)
        return
    local = Path(source)
    if local.exists() and local.is_file():
        shutil.copy2(local, target_path)
        return
    raise ValueError(f"Unsupported audio source: {source}")


def _looks_like_audio(value: str) -> bool:
    lower = value.lower().split("?", 1)[0]
    if re.search(r"/sil(?:-|/)|sil-\d+\.mp3", lower):
        return False
    if lower.endswith((".mp3", ".mpeg", ".wav", ".m4a", ".aac", ".ogg")):
        return True
    return value.startswith(("http://", "https://")) and "audio" in lower


def _safe_name(value: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\s]+', "_", value.strip())
    return cleaned.strip("._")[:80] or "song"
