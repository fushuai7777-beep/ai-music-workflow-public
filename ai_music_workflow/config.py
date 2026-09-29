from __future__ import annotations

import base64
import ctypes
import json
import os
from ctypes import wintypes
from pathlib import Path
from typing import Any


LOCAL_SECRETS_FILENAME = ".ai_music_workflow.secrets.json"
ENCRYPTED_LOCAL_SECRETS_FILENAME = ".ai_music_workflow.secrets.enc.json"


DEFAULT_CONFIG: dict[str, Any] = {
    "mock": {"enabled": True},
    "models": {},
    "model_routing": {},
    "feishu": {
        "webhook_url": "",
        "secret": "",
        "file_public_base_url": "",
        "event_listener": {"enabled": False, "auto_start": False, "mode": "long_connection"},
    },
    "suno": {"api": {"enabled": False}, "browser_fallback": {"enabled": True}},
    "review": {"max_rounds": 3},
    "scoring": {
        "lyrics": ["主题贴合度", "结构完整度", "Hook记忆点", "可唱性", "情绪推进", "语言自然度", "商业传播性"],
        "songs": ["音质", "旋律记忆点", "歌词贴合", "情绪表达", "商业完成度"],
    },
}


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(workspace: Path, config_path: str | None = None) -> dict[str, Any]:
    load_local_secrets(workspace)
    path = Path(config_path) if config_path else workspace / "config.yaml"
    if not path.exists():
        config = dict(DEFAULT_CONFIG)
        config["_workspace"] = str(workspace)
        return config
    text = path.read_text(encoding="utf-8")
    loaded = parse_config_text(text)
    config = deep_merge(DEFAULT_CONFIG, loaded)
    config["_workspace"] = str(workspace)
    return config


def load_local_secrets(workspace: Path) -> dict[str, str]:
    encrypted_path = workspace / ENCRYPTED_LOCAL_SECRETS_FILENAME
    plaintext_path = workspace / LOCAL_SECRETS_FILENAME
    if encrypted_path.exists():
        loaded = _read_encrypted_local_secrets(encrypted_path)
    elif plaintext_path.exists():
        loaded = _read_plaintext_local_secrets(plaintext_path)
        _write_encrypted_local_secrets(encrypted_path, loaded)
        verified = _read_encrypted_local_secrets(encrypted_path)
        if verified != loaded:
            raise ValueError("本机凭证加密迁移校验失败，已保留旧明文凭证文件")
        plaintext_path.unlink()
    else:
        return {}
    _apply_secrets_to_environment(loaded)
    return loaded


def save_local_secrets(workspace: Path, values: dict[str, str]) -> Path:
    path = workspace / ENCRYPTED_LOCAL_SECRETS_FILENAME
    existing = load_local_secrets(workspace)
    existing.update({name: value for name, value in values.items() if value})
    _write_encrypted_local_secrets(path, existing)
    _apply_secrets_to_environment(existing)
    plaintext_path = workspace / LOCAL_SECRETS_FILENAME
    if plaintext_path.exists():
        plaintext_path.unlink()
    return path


def local_secrets_status(workspace: Path) -> dict[str, Any]:
    encrypted_path = workspace / ENCRYPTED_LOCAL_SECRETS_FILENAME
    plaintext_path = workspace / LOCAL_SECRETS_FILENAME
    encrypted_exists = encrypted_path.exists()
    plaintext_exists = plaintext_path.exists()
    return {
        "status": "encrypted" if encrypted_exists else ("legacy_plaintext" if plaintext_exists else "missing"),
        "encrypted": encrypted_exists,
        "legacy_plaintext": plaintext_exists,
        "backend": "windows_dpapi_current_user_with_machine_fallback" if _dpapi_available() else "unavailable",
        "path": str((encrypted_path if encrypted_exists or not plaintext_exists else plaintext_path).resolve()),
        "encrypted_path": str(encrypted_path.resolve()),
        "legacy_path": str(plaintext_path.resolve()),
        "local_only": True,
        "safe_note": "本机凭证优先使用 Windows 当前用户 DPAPI 加密保存，并保留本机 DPAPI 兜底密文供 App 服务进程读取；不会进入文档、日志、风格库、迁移包或安装包。",
    }


def _read_plaintext_local_secrets(path: Path) -> dict[str, str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"本地凭证文件无法读取：{path}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"本地凭证文件格式错误：{path}")
    loaded: dict[str, str] = {}
    for name, value in data.items():
        if isinstance(name, str) and isinstance(value, str) and value:
            loaded[name] = value
    return loaded


def _read_encrypted_local_secrets(path: Path) -> dict[str, str]:
    try:
        envelope = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"加密本机凭证文件无法读取：{path}") from exc
    if not isinstance(envelope, dict) or not str(envelope.get("backend") or "").startswith("windows_dpapi"):
        raise ValueError(f"加密本机凭证文件格式错误：{path}")
    ciphertexts = [str(envelope.get("ciphertext") or ""), str(envelope.get("machine_ciphertext") or "")]
    ciphertexts = [item for item in ciphertexts if item]
    if not ciphertexts:
        raise ValueError(f"加密本机凭证文件缺少密文：{path}")
    errors: list[str] = []
    plaintext = ""
    for item in ciphertexts:
        try:
            plaintext = _dpapi_unprotect(item)
            break
        except OSError as exc:
            errors.append(str(exc))
    if not plaintext:
        raise ValueError(f"加密本机凭证无法解密：{path}；{' | '.join(errors)}")
    try:
        data = json.loads(plaintext)
    except json.JSONDecodeError as exc:
        raise ValueError(f"加密本机凭证解密后格式错误：{path}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"加密本机凭证解密后不是对象：{path}")
    return {str(name): str(value) for name, value in data.items() if isinstance(name, str) and isinstance(value, str) and value}


def _write_encrypted_local_secrets(path: Path, values: dict[str, str]) -> None:
    payload = json.dumps(values, ensure_ascii=False, sort_keys=True).encode("utf-8")
    envelope = {
        "version": 1,
        "backend": "windows_dpapi_current_user_with_machine_fallback",
        "scope": "current_user_and_local_machine",
        "ciphertext": _dpapi_protect(payload),
        "machine_ciphertext": _dpapi_protect(payload, local_machine=True),
    }
    path.write_text(json.dumps(envelope, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass


def _apply_secrets_to_environment(values: dict[str, str]) -> None:
    for name, value in values.items():
        if not os.environ.get(name):
            os.environ[name] = value


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi_available() -> bool:
    return os.name == "nt"


def _dpapi_protect(data: bytes, local_machine: bool = False) -> str:
    if not _dpapi_available():
        raise RuntimeError("本机凭证加密需要 Windows DPAPI；当前系统不支持安全加密保存")
    input_buffer = ctypes.create_string_buffer(data)
    blob_in = _DATA_BLOB(len(data), ctypes.cast(input_buffer, ctypes.POINTER(ctypes.c_char)))
    blob_out = _DATA_BLOB()
    flags = 0x4 if local_machine else 0
    if not ctypes.windll.crypt32.CryptProtectData(
        ctypes.byref(blob_in),
        "AI Music Workflow local secrets",
        None,
        None,
        None,
        flags,
        ctypes.byref(blob_out),
    ):
        raise ctypes.WinError()
    try:
        protected = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        return base64.b64encode(protected).decode("ascii")
    finally:
        ctypes.windll.kernel32.LocalFree(blob_out.pbData)


def _dpapi_unprotect(ciphertext: str) -> str:
    if not _dpapi_available():
        raise RuntimeError("本机凭证解密需要 Windows DPAPI；当前系统无法读取加密凭证")
    data = base64.b64decode(ciphertext.encode("ascii"))
    input_buffer = ctypes.create_string_buffer(data)
    blob_in = _DATA_BLOB(len(data), ctypes.cast(input_buffer, ctypes.POINTER(ctypes.c_char)))
    blob_out = _DATA_BLOB()
    if not ctypes.windll.crypt32.CryptUnprotectData(
        ctypes.byref(blob_in),
        None,
        None,
        None,
        None,
        0,
        ctypes.byref(blob_out),
    ):
        raise ctypes.WinError()
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData).decode("utf-8")
    finally:
        ctypes.windll.kernel32.LocalFree(blob_out.pbData)


def parse_config_text(text: str) -> dict[str, Any]:
    stripped = text.strip()
    if not stripped:
        return {}
    try:
        return json.loads(stripped)
    except json.JSONDecodeError as exc:
        raise ValueError("config.yaml 当前支持 JSON-compatible YAML。请以 config.example.yaml 为模板。") from exc


def env_or_value(value: str) -> str:
    if value.startswith("${") and value.endswith("}"):
        expression = value[2:-1]
        if ":-" in expression:
            name, default = expression.split(":-", 1)
            return os.environ.get(name) or _windows_user_env(name) or default
        return os.environ.get(expression) or _windows_user_env(expression) or ""
    return value


def _windows_user_env(name: str) -> str:
    if os.name != "nt":
        return ""
    if os.environ.get("AI_MUSIC_WORKFLOW_DISABLE_WINDOWS_USER_ENV"):
        return ""
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            value, _value_type = winreg.QueryValueEx(key, name)
            return str(value)
    except OSError:
        pass

    # Desktop-launched processes can run under a different HKCU mapping than
    # the local automation host. Fall back to loaded interactive user hives.
    try:
        import winreg

        index = 0
        while True:
            try:
                sid = winreg.EnumKey(winreg.HKEY_USERS, index)
            except OSError:
                break
            index += 1
            if not sid.startswith("S-1-5-21-") or sid.endswith("_Classes"):
                continue
            try:
                with winreg.OpenKey(winreg.HKEY_USERS, f"{sid}\\Environment") as key:
                    value, _value_type = winreg.QueryValueEx(key, name)
                    if value:
                        return str(value)
            except OSError:
                continue
    except OSError:
        pass
    return ""
