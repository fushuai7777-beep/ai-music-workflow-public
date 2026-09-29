from __future__ import annotations

import base64
import hashlib
import hmac
import json
import mimetypes
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any
from urllib.error import HTTPError

from .config import env_or_value


DEFAULT_OPEN_API_BASE_URL = "https://open.feishu.cn/open-apis"


def send_text_message(config: dict[str, Any], text: str, dry_run: bool = False) -> dict[str, Any]:
    feishu = config.get("feishu", {})
    if not _open_api_enabled(feishu):
        raise RuntimeError("飞书 OpenAPI 未启用或凭证不完整，无法发送消息。")
    if dry_run:
        return {"sent": False, "dry_run": True, "text": text}
    token = _tenant_access_token(feishu)
    response = _send_open_api_message(feishu, token, "text", {"text": text})
    return {"sent": True, "response": response, "text": text}


def send_review_message(
    config: dict[str, Any],
    project_name: str,
    stage: str,
    document_path: Path,
    summary: str,
    extra_files: list[Path] | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    feishu = config.get("feishu", {})
    public_base = str(feishu.get("file_public_base_url", "")).rstrip("/")
    document_ref = _file_ref(document_path, public_base)
    files = extra_files or []
    upload_files = [document_path, *files]
    file_lines = [_file_ref(file_path, public_base) for file_path in files]
    files_text = "\n\nMP3 文件：\n" + "\n".join(f"- {line}" for line in file_lines) if file_lines else ""

    text = (
        "【AI音乐创作审核】\n"
        f"项目：{project_name}\n"
        f"阶段：{stage}\n"
        f"文档：{document_ref}\n\n"
        f"{summary}{files_text}\n\n"
        "建议回复格式：通过 / 修改意见：... / 重新生成：原因..."
    )

    text = _mobile_review_text(project_name, stage, document_ref, summary, files_text)

    payload: dict[str, Any] = {
        "project": project_name,
        "stage": stage,
        "file": str(document_path),
        "summary": summary,
        "text": text,
        "webhook": _send_webhook_text(feishu, text, dry_run),
        "open_api": {"enabled": _open_api_enabled(feishu), "text": None, "files": []},
    }

    if _open_api_enabled(feishu):
        if dry_run:
            payload["open_api"]["text"] = {"sent": False, "dry_run": True}
            payload["open_api"]["files"] = [
                {"path": str(path), "uploaded": False, "sent": False, "dry_run": True} for path in upload_files
            ]
        else:
            token = _tenant_access_token(feishu)
            if not feishu.get("webhook_url"):
                payload["open_api"]["text"] = {
                    "sent": True,
                    "response": _send_open_api_message(feishu, token, "text", {"text": text}),
                }
            payload["open_api"]["files"] = [_upload_and_send_file(feishu, token, path) for path in upload_files]

    open_api_text = payload["open_api"].get("text") or {}
    payload["sent"] = bool(payload["webhook"].get("sent") or open_api_text.get("sent"))
    if payload["open_api"]["files"]:
        payload["sent"] = payload["sent"] or any(item.get("sent") for item in payload["open_api"]["files"])
    payload["dry_run"] = dry_run
    return payload


def fetch_recent_messages(config: dict[str, Any], limit: int = 20) -> dict[str, Any]:
    feishu = config.get("feishu", {})
    if not _open_api_enabled(feishu):
        raise RuntimeError("飞书 OpenAPI 未启用或凭证不完整，无法读取审核回复。")
    token = _tenant_access_token(feishu)
    open_api = feishu.get("open_api", {})
    base_url = str(open_api.get("base_url") or DEFAULT_OPEN_API_BASE_URL).rstrip("/")
    receive_id_type = str(open_api.get("receive_id_type") or "chat_id")
    if receive_id_type != "chat_id":
        raise RuntimeError("当前只支持从群聊 chat_id 拉取审核消息。")
    chat_id = env_or_value(str(open_api.get("receive_id") or ""))
    query = urllib.parse.urlencode(
        {
            "container_id_type": "chat",
            "container_id": chat_id,
            "sort_type": "ByCreateTimeDesc",
            "page_size": max(1, min(limit, 50)),
        }
    )
    return _get_json(f"{base_url}/im/v1/messages?{query}", {"Authorization": f"Bearer {token}"})


def _mobile_review_text(project_name: str, stage: str, document_ref: str, summary: str, files_text: str = "") -> str:
    return (
        "【AI音乐创作移动审核与沟通】\n"
        f"项目：{project_name}\n"
        f"阶段：{stage}\n"
        f"文档：{document_ref}\n\n"
        f"{summary}{files_text}\n\n"
        "你可以直接回复：\n"
        "- 通过 / 同意 / 继续\n"
        "- 修改意见：你的具体意见\n"
        "- 重新生成歌词：原因或方向\n"
        "- 调整提示词：你的意见，并重新生成音频\n"
        "- 重新生成音频\n"
        "- 选择 01 定稿\n"
        "- 项目助手：现在需要我做什么 / 现在项目到哪一步了\n\n"
        "安全提示：本消息只包含审核必要内容，不展示本机凭证或密钥。"
    )


def _send_webhook_text(feishu: dict[str, Any], text: str, dry_run: bool) -> dict[str, Any]:
    webhook_url = env_or_value(str(feishu.get("webhook_url", "")))
    payload: dict[str, Any] = {"msg_type": "text", "content": {"text": text}}
    secret = env_or_value(str(feishu.get("secret", "")))
    if secret:
        timestamp = str(int(time.time()))
        payload["timestamp"] = timestamp
        payload["sign"] = _sign(timestamp, secret)
    if dry_run or not webhook_url:
        return {"sent": False, "dry_run": True, "payload": payload}
    data = _post_json(webhook_url, payload, {})
    return {"sent": True, "response": data, "payload": payload}


def _open_api_enabled(feishu: dict[str, Any]) -> bool:
    open_api = feishu.get("open_api", {})
    return bool(
        open_api.get("enabled")
        and env_or_value(str(open_api.get("app_id", "")))
        and env_or_value(str(open_api.get("app_secret", "")))
        and env_or_value(str(open_api.get("receive_id", "")))
    )


def _tenant_access_token(feishu: dict[str, Any]) -> str:
    open_api = feishu.get("open_api", {})
    base_url = str(open_api.get("base_url") or DEFAULT_OPEN_API_BASE_URL).rstrip("/")
    payload = {
        "app_id": env_or_value(str(open_api.get("app_id", ""))),
        "app_secret": env_or_value(str(open_api.get("app_secret", ""))),
    }
    data = _post_json(f"{base_url}/auth/v3/tenant_access_token/internal", payload, {})
    token = data.get("tenant_access_token") or data.get("data", {}).get("tenant_access_token")
    if not token:
        raise RuntimeError(f"飞书 tenant_access_token 获取失败：{data}")
    return str(token)


def _upload_and_send_file(feishu: dict[str, Any], token: str, path: Path) -> dict[str, Any]:
    upload = _upload_file(feishu, token, path)
    file_key = upload.get("data", {}).get("file_key") or upload.get("file_key")
    if not file_key:
        raise RuntimeError(f"飞书文件上传未返回 file_key：{upload}")
    sent = _send_open_api_message(feishu, token, "file", {"file_key": file_key})
    return {"path": str(path), "uploaded": True, "file_key": file_key, "sent": True, "send_response": sent}


def _upload_file(feishu: dict[str, Any], token: str, path: Path) -> dict[str, Any]:
    open_api = feishu.get("open_api", {})
    base_url = str(open_api.get("base_url") or DEFAULT_OPEN_API_BASE_URL).rstrip("/")
    file_type = str(open_api.get("file_type") or "stream")
    fields = {"file_type": file_type, "file_name": path.name}
    return _post_multipart(f"{base_url}/im/v1/files", fields, "file", path, {"Authorization": f"Bearer {token}"})


def _send_open_api_message(feishu: dict[str, Any], token: str, msg_type: str, content: dict[str, Any]) -> dict[str, Any]:
    open_api = feishu.get("open_api", {})
    base_url = str(open_api.get("base_url") or DEFAULT_OPEN_API_BASE_URL).rstrip("/")
    receive_id_type = str(open_api.get("receive_id_type") or "chat_id")
    receive_id = env_or_value(str(open_api.get("receive_id") or ""))
    query = urllib.parse.urlencode({"receive_id_type": receive_id_type})
    payload = {"receive_id": receive_id, "msg_type": msg_type, "content": json.dumps(content, ensure_ascii=False)}
    return _post_json(f"{base_url}/im/v1/messages?{query}", payload, {"Authorization": f"Bearer {token}"})


def _post_json(url: str, payload: dict[str, Any], headers: dict[str, str]) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise RuntimeError(_http_error_message(exc)) from exc


def _get_json(url: str, headers: dict[str, str]) -> dict[str, Any]:
    request = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise RuntimeError(_http_error_message(exc)) from exc


def _post_multipart(
    url: str,
    fields: dict[str, str],
    file_field: str,
    file_path: Path,
    headers: dict[str, str],
) -> dict[str, Any]:
    boundary = f"----ai-music-workflow-{uuid.uuid4().hex}"
    body = bytearray()
    for name, value in fields.items():
        body.extend(f"--{boundary}\r\n".encode("utf-8"))
        body.extend(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"))
        body.extend(str(value).encode("utf-8"))
        body.extend(b"\r\n")
    mime_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    body.extend(f"--{boundary}\r\n".encode("utf-8"))
    body.extend(
        (
            f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'
            f"Content-Type: {mime_type}\r\n\r\n"
        ).encode("utf-8")
    )
    body.extend(file_path.read_bytes())
    body.extend(b"\r\n")
    body.extend(f"--{boundary}--\r\n".encode("utf-8"))

    request = urllib.request.Request(
        url,
        data=bytes(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}", **headers},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise RuntimeError(_http_error_message(exc)) from exc


def _sign(timestamp: str, secret: str) -> str:
    string_to_sign = f"{timestamp}\n{secret}".encode("utf-8")
    digest = hmac.new(string_to_sign, b"", digestmod=hashlib.sha256).digest()
    return base64.b64encode(digest).decode("utf-8")


def _file_ref(path: Path, public_base: str) -> str:
    if public_base:
        return f"{public_base}/{path.name}"
    return str(path.resolve())


def _http_error_message(exc: HTTPError) -> str:
    body = exc.read().decode("utf-8", errors="replace")
    return f"飞书接口请求失败：HTTP {exc.code} {exc.reason}；响应：{body}"
