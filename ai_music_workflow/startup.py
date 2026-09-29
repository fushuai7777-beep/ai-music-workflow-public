from __future__ import annotations

import importlib.util
import getpass
import json
import os
import queue
import sys
import threading
from pathlib import Path
from typing import Any

from .config import env_or_value, load_config, load_local_secrets, save_local_secrets
from .feishu import send_text_message
from .paths import project_dir
from .state import append_log, load_state
from . import workflow


LONG_CONNECTION_PACKAGE = "lark-oapi"
LONG_CONNECTION_IMPORT = "lark_oapi"
FEISHU_SECRET_NAMES = ("FEISHU_APP_ID", "FEISHU_APP_SECRET", "FEISHU_CHAT_ID")
FEISHU_EVENT_TYPE = "im.message.receive_v1"
PROJECT_ASSISTANT_PREFIXES = ("项目助理:", "项目助理：", "项目:", "项目：", "/项目", "审核:", "审核：")


def setup_feishu(workspace: Path, interactive: bool = True) -> dict[str, Any]:
    load_local_secrets(workspace)
    labels = {
        "FEISHU_APP_ID": "飞书 App ID",
        "FEISHU_APP_SECRET": "飞书 App Secret",
        "FEISHU_CHAT_ID": "审核群 Chat ID",
    }
    values = {name: env_or_value(f"${{{name}}}") for name in FEISHU_SECRET_NAMES}
    missing = [name for name, value in values.items() if not value]
    if missing and not interactive:
        return {"status": "needs_setup", "missing": missing}
    if missing:
        print("首次使用飞书实时审核，请完成以下配置。")
        print("信息保存在本机项目目录的凭证文件中；App Secret 输入时会显示为 *。")
        for name in missing:
            prompt = f"{labels[name]}: "
            if name == "FEISHU_APP_SECRET":
                value = _masked_secret_input("飞书 App Secret（每个字符显示为 *，输入完成后按回车）: ").strip()
            else:
                value = input(prompt).strip()
            if not value:
                raise RuntimeError(f"{labels[name]}不能为空。")
            values[name] = value
    path = save_local_secrets(workspace, values)
    return {
        "status": "configured",
        "path": str(path),
        "app_id": _masked(values["FEISHU_APP_ID"]),
        "chat_id": _masked(values["FEISHU_CHAT_ID"]),
        "app_secret": "已保存到本机凭证文件，请勿共享该文件",
        "event_subscription_required": {
            "receive_mode": "使用长连接接收事件",
            "event": f"接收消息 v2.0（{FEISHU_EVENT_TYPE}）",
            "publish": "保存后创建并发布应用新版本",
        },
    }


def _masked(value: str) -> str:
    if len(value) <= 8:
        return "*" * len(value)
    return f"{value[:4]}...{value[-4:]}"


def _masked_secret_input(prompt: str) -> str:
    if os.name != "nt":
        return getpass.getpass(prompt)

    import msvcrt

    print(prompt, end="", flush=True)
    characters: list[str] = []
    while True:
        char = msvcrt.getwch()
        if char in ("\r", "\n"):
            print()
            return "".join(characters)
        if char == "\003":
            raise KeyboardInterrupt
        if char == "\b":
            if characters:
                characters.pop()
                print("\b \b", end="", flush=True)
            continue
        if char in ("\x00", "\xe0"):
            msvcrt.getwch()
            continue
        if char.isprintable():
            characters.append(char)
            print("*", end="", flush=True)


def feishu_listener_status(config: dict[str, Any], workspace: Path | None = None) -> dict[str, Any]:
    _add_project_app_deps(workspace)
    feishu = config.get("feishu", {})
    listener = feishu.get("event_listener", {})
    open_api = feishu.get("open_api", {})
    enabled = bool(listener.get("enabled"))
    auto_start = bool(listener.get("auto_start"))
    has_sdk = importlib.util.find_spec(LONG_CONNECTION_IMPORT) is not None
    missing: list[str] = []
    if not env_or_value(str(open_api.get("app_id", ""))):
        missing.append("FEISHU_APP_ID")
    if not env_or_value(str(open_api.get("app_secret", ""))):
        missing.append("FEISHU_APP_SECRET")
    if not env_or_value(str(open_api.get("receive_id", ""))):
        missing.append("FEISHU_CHAT_ID")
    if not has_sdk:
        missing.append(LONG_CONNECTION_PACKAGE)
    missing_labels = [_feishu_missing_label(item) for item in missing]
    if not enabled:
        status_text = "未启用"
        next_action = "如需手机端飞书审核，请先在设置中心开启飞书长连接监听。"
    elif missing:
        status_text = "缺少配置"
        next_action = "先补齐：" + "、".join(missing_labels)
    else:
        status_text = "可启动"
        next_action = "选择项目后可启动飞书实时监听。"
    return {
        "enabled": enabled,
        "auto_start": auto_start,
        "mode": str(listener.get("mode") or "long_connection"),
        "sdk_installed": has_sdk,
        "ready": enabled and not missing,
        "missing": missing,
        "missing_labels": missing_labels,
        "status_text": status_text,
        "next_action": next_action,
        "listening": False,
        "checks": [
            {"key": "app_id", "label": "飞书 App ID", "ok": "FEISHU_APP_ID" not in missing},
            {"key": "app_secret", "label": "飞书 App Secret", "ok": "FEISHU_APP_SECRET" not in missing},
            {"key": "chat_id", "label": "审核群 Chat ID", "ok": "FEISHU_CHAT_ID" not in missing},
            {"key": "sdk", "label": "飞书长连接 SDK", "ok": LONG_CONNECTION_PACKAGE not in missing},
            {"key": "enabled", "label": "长连接监听开关", "ok": enabled},
        ],
    }


def _feishu_missing_label(key: str) -> str:
    return {
        "FEISHU_APP_ID": "飞书 App ID",
        "FEISHU_APP_SECRET": "飞书 App Secret",
        "FEISHU_CHAT_ID": "审核群 Chat ID",
        LONG_CONNECTION_PACKAGE: "飞书长连接 SDK",
    }.get(key, key)


def _add_project_app_deps(workspace: Path | None) -> None:
    if workspace is None:
        return
    deps = workspace / ".app_deps"
    if not deps.exists():
        return
    deps_text = str(deps.resolve())
    if deps_text not in sys.path:
        sys.path.insert(0, deps_text)


def start_project(workspace: Path, name: str, config_path: str | None = None, listen_feishu: bool | None = None) -> dict[str, Any]:
    root = project_dir(workspace, name)
    if not root.exists():
        raise FileNotFoundError(f"项目不存在：{root}")
    config = load_config(workspace, config_path)
    state = load_state(root)
    status = feishu_listener_status(config, workspace=workspace)
    should_listen = bool(listen_feishu) if listen_feishu is not None else bool(status["enabled"] and status["auto_start"])
    result: dict[str, Any] = {
        "status": "started",
        "project": root.name,
        "stage": state.get("stage"),
        "feishu_listener": status,
    }
    if not should_listen:
        result["feishu_listener"]["status"] = "disabled"
        append_log(root, "project_start", {"feishu_listener": "disabled", "stage": state.get("stage")})
        return result
    if not status["ready"]:
        result["feishu_listener"]["status"] = "not_started"
        result["feishu_listener"]["install"] = f"pip install {LONG_CONNECTION_PACKAGE}"
        append_log(root, "project_start", {"feishu_listener": "not_started", "missing": status["missing"], "stage": state.get("stage")})
        return result
    append_log(root, "project_start", {"feishu_listener": "starting", "stage": state.get("stage")})
    return listen_feishu_events(workspace, name, config_path)


def listen_feishu_events(workspace: Path, name: str, config_path: str | None = None) -> dict[str, Any]:
    config = load_config(workspace, config_path)
    status = feishu_listener_status(config, workspace=workspace)
    if not status["ready"]:
        raise RuntimeError(
            "飞书长连接监听暂时不能启动；缺少："
            + "、".join(status["missing"])
            + f"。请先安装 {LONG_CONNECTION_PACKAGE} 并确认飞书环境变量已配置。"
        )
    try:
        import lark_oapi as lark  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(f"未安装飞书长连接 SDK，请先执行：pip install {LONG_CONNECTION_PACKAGE}") from exc

    feishu = config.get("feishu", {})
    open_api = feishu.get("open_api", {})
    app_id = env_or_value(str(open_api.get("app_id", "")))
    app_secret = env_or_value(str(open_api.get("app_secret", "")))
    chat_id = env_or_value(str(open_api.get("receive_id", "")))
    seen_message_ids: set[str] = set()
    seen_lock = threading.Lock()
    message_queue: queue.Queue[tuple[str, str, str]] = queue.Queue()

    def process_message(text: str, message_id: str, create_time: str) -> None:
        try:
            result = workflow.handle_feishu_review_text(
                workspace,
                name,
                text,
                message_id=message_id,
                create_time=create_time,
                config_path=config_path,
            )
            if result.get("status") == "duplicate_message":
                print(json.dumps(result, ensure_ascii=False), flush=True)
                return
            if result.get("reply_text"):
                acknowledgement = str(result["reply_text"])
            elif result.get("status") == "processed":
                acknowledgement = "已收到飞书审核消息，工作流已处理。"
            else:
                stage = str(result.get("stage") or "未知")
                acknowledgement = f"已收到消息。当前项目阶段为 {stage}，暂不触发审核流程。"
            send_text_message(config, acknowledgement)
            print(json.dumps(result, ensure_ascii=False), flush=True)
        except Exception as exc:
            append_log(
                project_dir(workspace, name),
                "feishu_event_processing_error",
                {"message_id": message_id, "error_type": type(exc).__name__, "error": str(exc)},
            )
            try:
                send_text_message(config, f"处理这条项目消息时出错：{type(exc).__name__}。我已记录日志，请稍后在本地检查。")
            except Exception:
                pass

    def worker() -> None:
        while True:
            process_message(*message_queue.get())
            message_queue.task_done()

    threading.Thread(target=worker, daemon=True).start()

    def on_message(data: Any) -> None:
        event = getattr(data, "event", None)
        message = getattr(event, "message", None)
        append_log(
            project_dir(workspace, name),
            "feishu_event_received",
            {
                "has_event": event is not None,
                "has_message": message is not None,
                "event_type": FEISHU_EVENT_TYPE,
            },
        )
        if message is None:
            return
        sender = getattr(event, "sender", None)
        sender_type = str(getattr(sender, "sender_type", ""))
        if sender_type in {"app", "bot"}:
            return
        if str(getattr(message, "chat_id", "")) != chat_id:
            return
        if str(getattr(message, "message_type", "")) != "text":
            return
        text = _extract_lark_text(getattr(message, "content", ""))
        if not text:
            return
        message_id = str(getattr(message, "message_id", ""))
        stage = ""
        try:
            stage = str(load_state(project_dir(workspace, name)).get("stage") or "")
        except Exception:
            pass
        if stage not in workflow.FEISHU_REVIEW_WAITING_STAGES:
            addressed, cleaned_text = _strip_project_assistant_prefix(text)
            if not addressed:
                append_log(project_dir(workspace, name), "feishu_event_ignored", {"message_id": message_id, "reason": "not_addressed", "stage": stage})
                return
            text = cleaned_text
        with seen_lock:
            if message_id and message_id in seen_message_ids:
                return
            if message_id:
                seen_message_ids.add(message_id)
                if len(seen_message_ids) > 1000:
                    seen_message_ids.clear()
                    seen_message_ids.add(message_id)
        message_queue.put((text, message_id, str(getattr(message, "create_time", ""))))

    handler = (
        lark.EventDispatcherHandler.builder("", "")
        .register_p2_im_message_receive_v1(on_message)
        .build()
    )
    print(
        "飞书事件订阅检查：开放平台需选择“使用长连接接收事件”，"
        f"并添加“接收消息 v2.0（{FEISHU_EVENT_TYPE}）”，保存后发布应用版本。",
        flush=True,
    )
    client = lark.ws.Client(app_id, app_secret, event_handler=handler)
    client.start()
    return {"status": "listening", "project": name, "feishu_listener": status}


def _extract_lark_text(content: Any) -> str:
    if isinstance(content, str):
        try:
            decoded = json.loads(content)
            return str(decoded.get("text") or "").strip()
        except json.JSONDecodeError:
            return content.strip()
    if isinstance(content, dict):
        return str(content.get("text") or "").strip()
    return ""


def _strip_project_assistant_prefix(text: str) -> tuple[bool, str]:
    stripped = text.strip()
    for prefix in PROJECT_ASSISTANT_PREFIXES:
        if stripped.startswith(prefix):
            return True, stripped[len(prefix) :].strip() or stripped
    return False, stripped
