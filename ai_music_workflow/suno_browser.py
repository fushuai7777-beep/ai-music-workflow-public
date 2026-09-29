from __future__ import annotations

import asyncio
import json
import itertools
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .audio import find_audio_url


DEFAULT_DEBUG_URL = "http://127.0.0.1:9222"


@dataclass
class BrowserAutomationError(RuntimeError):
    message: str
    details: dict[str, Any] | None = None

    def __str__(self) -> str:
        if not self.details:
            return self.message
        return f"{self.message}；详情：{self.details}"


def execute_suno_browser_task(task_path: Path, debug_url: str = DEFAULT_DEBUG_URL, wait_seconds: int = 900) -> dict[str, Any]:
    task = json.loads(task_path.read_text(encoding="utf-8"))
    return asyncio.run(_execute(task, task_path, debug_url.rstrip("/"), wait_seconds))


def collect_suno_browser_diagnostics(task_path: Path, debug_url: str = DEFAULT_DEBUG_URL) -> dict[str, Any]:
    task = json.loads(task_path.read_text(encoding="utf-8"))
    return asyncio.run(_diagnose_only(task, task_path, debug_url.rstrip("/")))


async def _execute(task: dict[str, Any], task_path: Path, debug_url: str, wait_seconds: int) -> dict[str, Any]:
    target = _find_suno_target(debug_url)
    websocket_url = target.get("webSocketDebuggerUrl")
    if not websocket_url:
        raise BrowserAutomationError("已找到 Chrome 页面，但没有开放远程调试 WebSocket。", {"target": target})
    async with _CdpClient(str(websocket_url)) as client:
        await client.call("Runtime.enable")
        page_ready = await _eval_json(client, _page_probe_script())
        if not page_ready.get("isSuno"):
            raise BrowserAutomationError("当前远程调试页面不是 Suno Create 页面。", page_ready)
        fill_result = await _eval_json(client, _fill_script(task))
        if not fill_result.get("ok") and _needs_keyboard_lyrics_retry(fill_result):
            keyboard_result = await _keyboard_replace_lyrics(client, str(task.get("lyrics") or ""))
            verify_result = await _eval_json(client, _verify_fill_script(task))
            fill_result = {
                **verify_result,
                "initial_fill_result": fill_result,
                "keyboard_lyrics_retry": keyboard_result,
            }
        if not fill_result.get("ok"):
            raise BrowserAutomationError("没有找到可填写的 Suno 输入框，无法自动填入制作包。", fill_result)
        before_click = await _eval_json(client, _collect_clip_id_script())
        known_clip_ids = {
            str(item)
            for item in before_click.get("clipIds", [])
            if isinstance(item, str) and _looks_like_clip_id(item)
        }
        target_audio_count = _target_audio_count(task)
        generation_clicks = _generation_clicks(task)
        click_results: list[dict[str, Any]] = []
        for click_index in range(generation_clicks):
            click_result = await _eval_json(client, _click_generate_script())
            click_results.append({**click_result, "click_index": click_index + 1})
            if not click_result.get("ok"):
                break
            if click_index < generation_clicks - 1:
                await asyncio.sleep(3)
        _write_diagnostics(
            task_path,
            {
                "stage": "after_click",
                "page_ready": page_ready,
                "fill_result": fill_result,
                "before_click": before_click,
                "target_audio_count": target_audio_count,
                "generation_clicks": generation_clicks,
                "click_result": click_results[-1] if click_results else {},
                "click_results": click_results,
            },
        )
        if not click_results or not click_results[-1].get("ok"):
            raise BrowserAutomationError(
                "制作包已填入，但没有找到可点击的生成按钮。请确认页面处于 Create 模式且账号已登录。",
                click_results[-1] if click_results else {},
            )
        try:
            items = await _wait_for_audio_items(client, wait_seconds, known_clip_ids, target_audio_count=target_audio_count)
        except BrowserAutomationError as exc:
            diagnostics = await _collect_diagnostics(
                client,
                task_path,
                {
                    "stage": "wait_failed",
                    "page_ready": page_ready,
                    "fill_result": fill_result,
                    "before_click": before_click,
                    "target_audio_count": target_audio_count,
                    "generation_clicks": generation_clicks,
                    "click_result": click_results[-1] if click_results else {},
                    "click_results": click_results,
                    "wait_error": {"message": exc.message, "details": exc.details or {}},
                },
                known_clip_ids,
            )
            details = {**(exc.details or {}), "diagnostic_path": diagnostics.get("diagnostic_path")}
            raise BrowserAutomationError(exc.message, details) from exc
    results_path = task_path.parent / "suno_results_browser_auto.json"
    payload = {
        "status": "browser_completed",
        "source": "chrome_remote_debugging",
        "task_file": str(task_path),
        "target_audio_count": _target_audio_count(task),
        "items": items,
    }
    results_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {**payload, "results_file": str(results_path)}


async def _diagnose_only(task: dict[str, Any], task_path: Path, debug_url: str) -> dict[str, Any]:
    target = _find_suno_target(debug_url)
    websocket_url = target.get("webSocketDebuggerUrl")
    if not websocket_url:
        raise BrowserAutomationError("已找到 Chrome 页面，但没有开放远程调试 WebSocket。", {"target": target})
    async with _CdpClient(str(websocket_url)) as client:
        await client.call("Runtime.enable")
        page_ready = await _eval_json(client, _page_probe_script())
        before_click = await _eval_json(client, _collect_clip_id_script())
        known_clip_ids = {
            str(item)
            for item in before_click.get("clipIds", [])
            if isinstance(item, str) and _looks_like_clip_id(item)
        }
        return await _collect_diagnostics(
            client,
            task_path,
            {"stage": "diagnose_only", "page_ready": page_ready, "before_click": before_click, "task_title": task.get("title")},
            known_clip_ids,
        )


def _find_suno_target(debug_url: str) -> dict[str, Any]:
    try:
        with urllib.request.urlopen(f"{debug_url}/json", timeout=5) as response:
            targets = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise BrowserAutomationError(
            "无法连接 Chrome 远程调试端口。请先用带 --remote-debugging-port=9222 的 Chrome 打开 Suno Create。",
            {"debug_url": debug_url, "error": str(exc)},
        ) from exc
    pages = [target for target in targets if target.get("type") == "page"]
    suno_pages = [target for target in pages if "suno.com" in str(target.get("url", "")).lower()]
    if not suno_pages:
        raise BrowserAutomationError(
            "没有找到已打开的 Suno 页面。请在带远程调试端口的 Chrome 中打开 https://suno.com/create。",
            {"open_pages": [target.get("url") for target in pages[:8]]},
        )
    create_pages = [target for target in suno_pages if "/create" in str(target.get("url", "")).lower()]
    return create_pages[0] if create_pages else suno_pages[0]


async def _collect_diagnostics(
    client: "_CdpClient",
    task_path: Path,
    base: dict[str, Any],
    known_clip_ids: set[str] | None = None,
) -> dict[str, Any]:
    diagnostics = {
        **base,
        "form_probe": await _eval_json(client, _form_probe_script()),
        "button_probe": await _eval_json(client, _button_probe_script()),
        "network_probe": await _eval_json(client, _network_probe_script()),
        "audio_probe": await _eval_json(client, _collect_audio_script(known_clip_ids or set())),
    }
    return _write_diagnostics(task_path, diagnostics)


def _write_diagnostics(task_path: Path, diagnostics: dict[str, Any]) -> dict[str, Any]:
    path = task_path.parent / "suno_browser_diagnostics.json"
    payload = {**diagnostics, "diagnostic_path": str(path)}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


async def _wait_for_audio_items(
    client: "_CdpClient",
    wait_seconds: int,
    known_clip_ids: set[str] | None = None,
    target_audio_count: int = 2,
) -> list[dict[str, Any]]:
    started = asyncio.get_running_loop().time()
    deadline = started + max(30, wait_seconds)
    accept_partial_after = started + min(180, max(30, wait_seconds))
    last_probe: dict[str, Any] = {}
    last_items: list[dict[str, Any]] = []
    while asyncio.get_running_loop().time() < deadline:
        probe = await _eval_json(client, _collect_audio_script(known_clip_ids or set()))
        last_probe = probe
        items = [
            item
            for item in probe.get("items", [])
            if isinstance(item, dict) and _is_real_suno_audio_item(item)
        ]
        pending_count = int(probe.get("pendingClipCount") or 0)
        if items:
            last_items = items
        if len(items) >= target_audio_count and pending_count == 0:
            return items
        if items and pending_count == 0 and asyncio.get_running_loop().time() >= accept_partial_after:
            return items
        if probe.get("needsVerification"):
            raise BrowserAutomationError(
                "Suno 页面出现人机验证或登录确认，自动化已暂停。请在 Chrome 完成验证后重新运行。",
                probe,
            )
        await asyncio.sleep(10)
    if last_items:
        return last_items
    raise BrowserAutomationError("等待 Suno 音频链接超时。", last_probe)


def _looks_like_clip_id(value: str) -> bool:
    return bool(re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", value.strip(), re.I))


def _target_audio_count(task: dict[str, Any]) -> int:
    try:
        count = int(task.get("target_audio_count") or 2)
    except (TypeError, ValueError):
        count = 2
    return max(1, min(count, 10))


def _generation_clicks(task: dict[str, Any]) -> int:
    try:
        clicks = int(task.get("generation_clicks") or 0)
    except (TypeError, ValueError):
        clicks = 0
    if clicks <= 0:
        clicks = (_target_audio_count(task) + 1) // 2
    return max(1, min(clicks, 5))


def _is_placeholder_audio_url(value: str) -> bool:
    lower = value.lower()
    return bool(re.search(r"/sil(?:-|/)|sil-\d+\.mp3", lower))


def _is_real_suno_audio_item(item: dict[str, Any]) -> bool:
    audio_url = find_audio_url(item)
    if not audio_url or _is_placeholder_audio_url(audio_url):
        return False
    status = str(item.get("status") or "").strip().lower()
    if status and status not in {"complete", "completed", "ready"}:
        return False
    return True


async def _eval_json(client: "_CdpClient", expression: str) -> dict[str, Any]:
    result = await client.call(
        "Runtime.evaluate",
        {
            "expression": expression,
            "awaitPromise": True,
            "returnByValue": True,
        },
    )
    remote = result.get("result", {})
    if "exceptionDetails" in result:
        raise BrowserAutomationError("Suno 页面脚本执行失败。", result["exceptionDetails"])
    value = remote.get("value")
    if isinstance(value, dict):
        return value
    return {"ok": False, "value": value}


def _needs_keyboard_lyrics_retry(fill_result: dict[str, Any]) -> bool:
    errors = {str(item) for item in fill_result.get("validationErrors", [])}
    return bool(
        fill_result.get("lyricsDuplicateSuspected")
        or fill_result.get("lyricsTooLong")
        or "lyrics_duplicate_suspected" in errors
        or "lyrics_value_too_long" in errors
    )


async def _keyboard_replace_lyrics(client: "_CdpClient", lyrics: str) -> dict[str, Any]:
    focus_result = await _eval_json(client, _focus_lyrics_field_script())
    if not focus_result.get("ok"):
        return {"ok": False, "stage": "focus_lyrics_field", "focus_result": focus_result}
    await _press_ctrl_a(client)
    await _press_key(client, "Backspace", "Backspace", 8)
    await asyncio.sleep(0.2)
    await client.call("Input.insertText", {"text": lyrics})
    await asyncio.sleep(0.8)
    return {"ok": True, "stage": "keyboard_replace_lyrics", "focus_result": focus_result, "insertedLength": len(lyrics)}


async def _press_ctrl_a(client: "_CdpClient") -> None:
    await _dispatch_key(client, "rawKeyDown", "Control", "ControlLeft", 17, modifiers=2)
    await _dispatch_key(client, "rawKeyDown", "a", "KeyA", 65, modifiers=2)
    await _dispatch_key(client, "keyUp", "a", "KeyA", 65, modifiers=2)
    await _dispatch_key(client, "keyUp", "Control", "ControlLeft", 17)


async def _press_key(client: "_CdpClient", key: str, code: str, windows_virtual_key_code: int) -> None:
    await _dispatch_key(client, "rawKeyDown", key, code, windows_virtual_key_code)
    await _dispatch_key(client, "keyUp", key, code, windows_virtual_key_code)


async def _dispatch_key(
    client: "_CdpClient",
    event_type: str,
    key: str,
    code: str,
    windows_virtual_key_code: int,
    modifiers: int = 0,
) -> None:
    await client.call(
        "Input.dispatchKeyEvent",
        {
            "type": event_type,
            "key": key,
            "code": code,
            "windowsVirtualKeyCode": windows_virtual_key_code,
            "nativeVirtualKeyCode": windows_virtual_key_code,
            "modifiers": modifiers,
        },
    )


class _CdpClient:
    def __init__(self, websocket_url: str):
        self.websocket_url = websocket_url
        self._counter = itertools.count(1)
        self._ws: Any = None

    async def __aenter__(self) -> "_CdpClient":
        import websockets

        self._ws = await websockets.connect(self.websocket_url, max_size=16 * 1024 * 1024)
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if self._ws is not None:
            await self._ws.close()

    async def call(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        request_id = next(self._counter)
        await self._ws.send(json.dumps({"id": request_id, "method": method, "params": params or {}}))
        while True:
            message = json.loads(await self._ws.recv())
            if message.get("id") == request_id:
                if "error" in message:
                    raise BrowserAutomationError(f"Chrome 调试接口调用失败：{method}", message["error"])
                return message.get("result", {})


def _json_for_js(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _page_probe_script() -> str:
    return """
(() => {
  return {
    ok: true,
    href: location.href,
    title: document.title,
    isSuno: /suno\\.com/i.test(location.href),
    textSample: document.body ? document.body.innerText.slice(0, 500) : ""
  };
})()
"""


def _form_probe_script() -> str:
    return """
(() => {
  const visible = (el) => {
    const rect = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    return rect.width > 10 && rect.height > 10 && style.visibility !== 'hidden' && style.display !== 'none';
  };
  const fields = [...document.querySelectorAll('textarea,input:not([type]),input[type="text"],input[type="search"]')]
    .filter(visible)
    .map((el, index) => ({
      index,
      tag: el.tagName,
      type: el.getAttribute('type') || '',
      aria: el.getAttribute('aria-label') || '',
      placeholder: el.getAttribute('placeholder') || '',
      testid: el.getAttribute('data-testid') || '',
      valueLength: String(el.value || '').length,
      valuePreview: String(el.value || '').slice(0, 180),
      rect: (() => { const r = el.getBoundingClientRect(); return {x: Math.round(r.x), y: Math.round(r.y), width: Math.round(r.width), height: Math.round(r.height)}; })()
    }));
  return {ok: true, href: location.href, title: document.title, fields};
})()
"""


def _button_probe_script() -> str:
    return """
(() => {
  const visible = (el) => {
    const rect = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    return rect.width > 10 && rect.height > 10 && style.visibility !== 'hidden' && style.display !== 'none';
  };
  const textFor = (el) => [
    el.innerText || '',
    el.textContent || '',
    el.getAttribute('aria-label') || '',
    el.getAttribute('title') || '',
    el.getAttribute('data-testid') || ''
  ].join(' ').trim().replace(/\\s+/g, ' ');
  const buttons = [...document.querySelectorAll('button,[role="button"]')]
    .filter(visible)
    .map((el, index) => {
      const r = el.getBoundingClientRect();
      return {
        index,
        text: textFor(el).slice(0, 160),
        aria: el.getAttribute('aria-label') || '',
        title: el.getAttribute('title') || '',
        testid: el.getAttribute('data-testid') || '',
        disabled: !!(el.disabled || el.getAttribute('aria-disabled') === 'true'),
        rect: {x: Math.round(r.x), y: Math.round(r.y), width: Math.round(r.width), height: Math.round(r.height)}
      };
    });
  return {ok: true, buttons: buttons.slice(0, 80)};
})()
"""


def _network_probe_script() -> str:
    return """
(() => {
  let resources = [];
  try {
    resources = performance.getEntriesByType('resource').map(entry => String(entry.name || ''));
  } catch (_) {}
  const sunoApiUrls = [...new Set(resources.filter(url => /suno\\.com|suno\\.ai|studio-api-prod/i.test(url)))]
    .filter(url => /\\/api\\/|clip|generation|feed|library|workspace|download|audio/i.test(url))
    .slice(-120);
  const audioUrls = [...new Set(resources.filter(url => /\\.(mp3|m4a|wav|aac|ogg)(\\?|$)|audio/i.test(url)))].slice(-80);
  return {ok: true, sunoApiUrls, audioUrls, resourceCount: resources.length};
})()
"""


def _focus_lyrics_field_script() -> str:
    return """
(() => {
  const visible = (el) => {
    const rect = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    return rect.width > 20 && rect.height > 20 && style.visibility !== 'hidden' && style.display !== 'none';
  };
  const metaFor = (el) => [
    el.getAttribute('data-testid') || '',
    el.getAttribute('aria-label') || '',
    el.getAttribute('placeholder') || '',
    el.name || '',
    el.id || '',
    el.closest('label')?.innerText || '',
    el.parentElement?.innerText || ''
  ].join(' ').trim().replace(/\\s+/g, ' ');
  const scoreLyricsField = (el) => {
    const meta = metaFor(el);
    let score = 0;
    if (/lyrics|lyric|vocal|sing/i.test(meta) || /\\u6b4c\\u8bcd|\\u5531/i.test(meta)) score += 10;
    if (/\\u6b4c\\u8bcd\\u7f16\\u8f91\\u5668/i.test(meta)) score += 20;
    if (/custom/i.test(meta) || /\\u81ea\\u5b9a\\u4e49|\\u5df2\\u6709/i.test(meta)) score += 4;
    if (/ask anything|workspace|search/i.test(meta) || /\\u641c\\u7d22|\\u5de5\\u4f5c\\u533a/i.test(meta)) score -= 30;
    if (/style|prompt|genre|description|tag/i.test(meta) || /\\u98ce\\u683c|\\u6b3e\\u5f0f|\\u63d0\\u793a|\\u6807\\u7b7e/i.test(meta)) score -= 9;
    return score;
  };
  const fields = [...document.querySelectorAll('textarea,input:not([type]),input[type="text"],[contenteditable="true"],[role="textbox"]')].filter(visible);
  const textareas = fields.filter(el => el.tagName === 'TEXTAREA');
  const richTextboxes = fields.filter(el => el.tagName !== 'TEXTAREA' && (el.isContentEditable || el.getAttribute('contenteditable') === 'true' || el.getAttribute('role') === 'textbox'));
  const lyricsField =
    [...document.querySelectorAll('[data-testid="lyrics-textarea"]')].find(visible) ||
    richTextboxes.concat(textareas).map(el => [el, scoreLyricsField(el)]).sort((a, b) => b[1] - a[1]).find(item => item[1] > 0)?.[0] ||
    null;
  if (!lyricsField) {
    return {
      ok: false,
      fieldCount: fields.length,
      candidates: richTextboxes.concat(textareas).map(el => ({score: scoreLyricsField(el), meta: metaFor(el).slice(0, 160)})).sort((a, b) => b.score - a.score).slice(0, 8)
    };
  }
  lyricsField.scrollIntoView({block: 'center', inline: 'nearest'});
  lyricsField.focus();
  const value = ('value' in lyricsField && lyricsField.value) ? lyricsField.value : (lyricsField.innerText || lyricsField.textContent || '');
  return {
    ok: true,
    fieldCount: fields.length,
    tag: lyricsField.tagName,
    role: lyricsField.getAttribute('role') || '',
    contenteditable: lyricsField.getAttribute('contenteditable') || '',
    valueLength: String(value || '').length,
    meta: metaFor(lyricsField).slice(0, 200)
  };
})()
"""


def _verify_fill_script(task: dict[str, Any]) -> str:
    description = _json_for_js(task.get("description") or task.get("style_prompt") or "")
    lyrics = _json_for_js(task.get("lyrics") or "")
    return f"""
(() => {{
  const normalizeForCompare = (text) => String(text || '').replace(/\\s+/g, '');
  const visible = (el) => {{
    const rect = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    return rect.width > 20 && rect.height > 20 && style.visibility !== 'hidden' && style.display !== 'none';
  }};
  const fields = [...document.querySelectorAll('textarea,input:not([type]),input[type="text"],[contenteditable="true"],[role="textbox"]')].filter(visible);
  const textareas = fields.filter(el => el.tagName === 'TEXTAREA');
  const richTextboxes = fields.filter(el => el.tagName !== 'TEXTAREA' && (el.isContentEditable || el.getAttribute('contenteditable') === 'true' || el.getAttribute('role') === 'textbox'));
  const metaFor = (el) => [
    el.getAttribute('data-testid') || '',
    el.getAttribute('aria-label') || '',
    el.getAttribute('placeholder') || '',
    el.name || '',
    el.id || '',
    el.closest('label')?.innerText || '',
    el.parentElement?.innerText || ''
  ].join(' ').trim().replace(/\\s+/g, ' ');
  const scoreField = (el, kind) => {{
    const meta = metaFor(el);
    let score = 0;
    if (kind === 'lyrics') {{
      if (/lyrics|lyric|vocal|sing/i.test(meta) || /\\u6b4c\\u8bcd|\\u5531/i.test(meta)) score += 10;
      if (/\\u6b4c\\u8bcd\\u7f16\\u8f91\\u5668/i.test(meta)) score += 20;
      if (/custom/i.test(meta) || /\\u81ea\\u5b9a\\u4e49|\\u5df2\\u6709/i.test(meta)) score += 4;
      if (/ask anything|workspace|search/i.test(meta) || /\\u641c\\u7d22|\\u5de5\\u4f5c\\u533a/i.test(meta)) score -= 30;
      if (/style|prompt|genre|description|tag/i.test(meta) || /\\u98ce\\u683c|\\u6b3e\\u5f0f|\\u63d0\\u793a|\\u6807\\u7b7e/i.test(meta)) score -= 9;
    }} else {{
      if (/style|prompt|genre|description|tag/i.test(meta) || /\\u98ce\\u683c|\\u6b3e\\u5f0f|\\u63d0\\u793a|\\u6807\\u7b7e/i.test(meta)) score += 10;
      if (/lyrics|lyric/i.test(meta) || /\\u6b4c\\u8bcd/i.test(meta)) score -= 9;
      if (/ask anything|workspace|search/i.test(meta) || /\\u641c\\u7d22|\\u5de5\\u4f5c\\u533a/i.test(meta)) score -= 30;
    }}
    return score;
  }};
  const valueFor = (el) => el ? (('value' in el && el.value) ? el.value : (el.innerText || el.textContent || '')) : '';
  const expectedLyrics = {lyrics};
  const expectedDescription = {description};
  const descriptionAnchor = expectedDescription.split(/[.;\\n]/).map(line => line.trim()).find(line => line.length >= 12) || '';
  const lyricsField =
    [...document.querySelectorAll('[data-testid="lyrics-textarea"]')].find(visible) ||
    richTextboxes.concat(textareas).map(el => [el, scoreField(el, 'lyrics')]).sort((a, b) => b[1] - a[1]).find(item => item[1] > 0)?.[0] ||
    null;
  const styleCandidates = textareas.filter(el => el !== lyricsField);
  const styleFieldByValue = styleCandidates.find(el => {{
    const value = valueFor(el);
    return value.length >= Math.min(80, Math.max(20, expectedDescription.length - 20)) &&
      (!descriptionAnchor || value.includes(descriptionAnchor.slice(0, 40)));
  }});
  const styleField =
    styleFieldByValue ||
    styleCandidates.map(el => [el, scoreField(el, 'style')]).sort((a, b) => b[1] - a[1]).find(item => item[1] > 0)?.[0] ||
    null;
  const lyricsValue = valueFor(lyricsField);
  const styleValue = styleField ? (styleField.value || '') : '';
  const lyricsAnchor = expectedLyrics.split(/\\n/).map(line => line.trim()).find(line => line.length >= 5) || '';
  const expectedLyricsNormalized = normalizeForCompare(expectedLyrics);
  const lyricsNormalized = normalizeForCompare(lyricsValue);
  const firstLyricsIndex = expectedLyricsNormalized ? lyricsNormalized.indexOf(expectedLyricsNormalized) : -1;
  const lastLyricsIndex = expectedLyricsNormalized ? lyricsNormalized.lastIndexOf(expectedLyricsNormalized) : -1;
  const lyricsDuplicateSuspected = expectedLyricsNormalized && firstLyricsIndex >= 0 && lastLyricsIndex > firstLyricsIndex;
  const lyricsTooLong = expectedLyricsNormalized && lyricsNormalized.length > Math.ceil(expectedLyricsNormalized.length * 1.35);
  const lyricsValueOk = !!lyricsField && lyricsValue.length >= Math.min(80, Math.max(20, expectedLyrics.length - 20)) && (!lyricsAnchor || lyricsValue.includes(lyricsAnchor.slice(0, 24))) && !lyricsDuplicateSuspected && !lyricsTooLong;
  const descriptionValueOk = !!styleField && styleValue.length >= Math.min(80, Math.max(20, expectedDescription.length - 20)) && (!descriptionAnchor || styleValue.includes(descriptionAnchor.slice(0, 40)));
  const validationErrors = [];
  if (!lyricsField) validationErrors.push('lyrics_field_missing');
  if (lyricsField && !lyricsValueOk) validationErrors.push('lyrics_value_not_confirmed');
  if (lyricsDuplicateSuspected) validationErrors.push('lyrics_duplicate_suspected');
  if (lyricsTooLong) validationErrors.push('lyrics_value_too_long');
  if (!styleField) validationErrors.push('style_field_missing');
  if (styleField && !descriptionValueOk) validationErrors.push('style_value_not_confirmed');
  return {{
    ok: lyricsValueOk && descriptionValueOk,
    assignment: [lyricsField ? 'lyrics' : '', styleField ? 'description' : ''].filter(Boolean),
    fieldCount: fields.length,
    textareaCount: textareas.length,
    richTextboxCount: richTextboxes.length,
    validationErrors,
    lyricsValueLength: lyricsValue.length,
    lyricsNormalizedLength: lyricsNormalized.length,
    expectedLyricsNormalizedLength: expectedLyricsNormalized.length,
    lyricsDuplicateSuspected: !!lyricsDuplicateSuspected,
    lyricsTooLong: !!lyricsTooLong,
    styleValueLength: styleValue.length,
    lyricsValueOk,
    descriptionValueOk,
    lyricsFieldMeta: lyricsField ? metaFor(lyricsField).slice(0, 200) : '',
    styleFieldMeta: styleField ? metaFor(styleField).slice(0, 200) : ''
  }};
}})()
"""


def _fill_script(task: dict[str, Any]) -> str:
    description = _json_for_js(task.get("description") or task.get("style_prompt") or "")
    lyrics = _json_for_js(task.get("lyrics") or "")
    title = _json_for_js(task.get("title") or "")
    tags = _json_for_js(task.get("tags_text") or ",".join(task.get("tags", []) or []))
    return f"""
(async () => {{
  const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms));
  const normalizeForCompare = (text) => String(text || '').replace(/\\s+/g, '');
  const setRichTextValue = (el, value) => {{
    el.focus();
    const selection = window.getSelection();
    const range = document.createRange();
    range.selectNodeContents(el);
    selection.removeAllRanges();
    selection.addRange(range);
    document.execCommand('delete', false, null);
    el.innerHTML = '';
    el.textContent = '';
    el.dispatchEvent(new InputEvent('input', {{bubbles: true, inputType: 'deleteContentBackward'}}));
    el.dispatchEvent(new Event('change', {{bubbles: true}}));
    el.focus();
    document.execCommand('insertText', false, value);
    el.dispatchEvent(new InputEvent('input', {{bubbles: true, inputType: 'insertText', data: value}}));
    el.dispatchEvent(new Event('change', {{bubbles: true}}));
  }};
  const setValue = (el, value) => {{
    if (el.isContentEditable || el.getAttribute('contenteditable') === 'true') {{
      setRichTextValue(el, value);
      return;
    }}
    el.focus();
    const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    const setter = Object.getOwnPropertyDescriptor(proto, 'value')?.set;
    if (setter) setter.call(el, value);
    else el.value = value;
    el.dispatchEvent(new InputEvent('input', {{bubbles: true, inputType: 'insertText', data: value}}));
    el.dispatchEvent(new Event('change', {{bubbles: true}}));
  }};
  const visible = (el) => {{
    const rect = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    return rect.width > 20 && rect.height > 20 && style.visibility !== 'hidden' && style.display !== 'none';
  }};
  const textFor = (el) => [
    el.innerText || '',
    el.textContent || '',
    el.getAttribute('aria-label') || '',
    el.getAttribute('title') || '',
    el.getAttribute('data-testid') || ''
  ].join(' ').trim().replace(/\\s+/g, ' ');
  const isActiveControl = (el) =>
    el.getAttribute('aria-pressed') === 'true' ||
    el.getAttribute('aria-selected') === 'true' ||
    el.getAttribute('aria-checked') === 'true' ||
    el.getAttribute('data-state') === 'active' ||
    el.checked === true ||
    /\\b(active|selected)\\b/i.test(el.className || '');
  const advancedPatterns = [
    /advanced/i,
    /\\u5148\\u8fdb\\u7684|\\u9ad8\\u7ea7/i
  ];
  let advancedModeSwitch = {{found: false, clicked: false, active: false, label: ''}};
  const advancedButton = [...document.querySelectorAll('button,[role="button"]')]
    .filter(visible)
    .find(el => advancedPatterns.some(pattern => pattern.test(textFor(el))));
  if (advancedButton) {{
    advancedModeSwitch = {{
      found: true,
      clicked: false,
      active: isActiveControl(advancedButton),
      label: textFor(advancedButton).slice(0, 120)
    }};
    if (!advancedModeSwitch.active) {{
      advancedButton.click();
      advancedModeSwitch.clicked = true;
      await sleep(900);
    }}
  }}
  const controlTextPatterns = (patterns, excludePatterns=[]) =>
    [...document.querySelectorAll('button,[role="button"],[role="switch"],[role="tab"],input[type="checkbox"]')]
      .filter(visible)
      .find(el => patterns.some(pattern => pattern.test(textFor(el))) && !excludePatterns.some(pattern => pattern.test(textFor(el))));
  let instrumentalSwitch = {{found: false, clicked: false, activeBefore: false, label: ''}};
  const instrumentalControl = controlTextPatterns(
    [/instrumental/i, /\\u7eaf\\u97f3\\u4e50|\\u5668\\u4e50/i],
    [/workspace|search|\\u641c\\u7d22|help|upgrade/i]
  );
  if (instrumentalControl) {{
    instrumentalSwitch = {{
      found: true,
      clicked: false,
      activeBefore: isActiveControl(instrumentalControl),
      label: textFor(instrumentalControl).slice(0, 120)
    }};
    if (instrumentalSwitch.activeBefore) {{
      instrumentalControl.click();
      instrumentalSwitch.clicked = true;
      await sleep(500);
    }}
  }}
  let customLyricsSwitch = {{found: false, clicked: false, active: false, label: ''}};
  const customLyricsControl = controlTextPatterns(
    [
      /custom\\s*lyrics|own\\s*lyrics|my\\s*lyrics/i,
      /\\u81ea\\u5b9a\\u4e49.*\\u6b4c\\u8bcd|\\u6b4c\\u8bcd.*\\u81ea\\u5b9a\\u4e49|\\u8f93\\u5165\\u6b4c\\u8bcd|\\u5df2\\u6709\\u6b4c\\u8bcd/i
    ],
    [/generate|polish|extend|workspace|search|instrumental|\\u751f\\u6210|\\u6da6\\u8272|\\u5ef6\\u957f|\\u641c\\u7d22|\\u7eaf\\u97f3\\u4e50|\\u5668\\u4e50/i]
  );
  if (customLyricsControl) {{
    customLyricsSwitch = {{
      found: true,
      clicked: false,
      active: isActiveControl(customLyricsControl),
      label: textFor(customLyricsControl).slice(0, 120)
    }};
    if (!customLyricsSwitch.active) {{
      customLyricsControl.click();
      customLyricsSwitch.clicked = true;
      await sleep(700);
    }}
  }}
  const fields = [...document.querySelectorAll('textarea,input:not([type]),input[type="text"],[contenteditable="true"],[role="textbox"]')].filter(visible);
  const textareas = fields.filter(el => el.tagName === 'TEXTAREA');
  const richTextboxes = fields.filter(el => el.tagName !== 'TEXTAREA' && (el.isContentEditable || el.getAttribute('contenteditable') === 'true' || el.getAttribute('role') === 'textbox'));
  const inputs = fields.filter(el => el.tagName !== 'TEXTAREA');
  const assignment = [];
  const baseMetaFor = (el) => [
    el.getAttribute('data-testid') || '',
    el.getAttribute('aria-label') || '',
    el.getAttribute('placeholder') || '',
    el.name || '',
    el.id || ''
  ].join(' ');
  const metaFor = (el) => [
    baseMetaFor(el),
    el.closest('label')?.innerText || '',
    el.parentElement?.innerText || ''
  ].join(' ').trim().replace(/\\s+/g, ' ');
  const scoreField = (el, kind) => {{
    const meta = metaFor(el);
    let score = 0;
    if (kind === 'lyrics') {{
      if (/lyrics|lyric|vocal|sing/i.test(meta) || /歌词|唱/i.test(meta)) score += 10;
      if (/歌词编辑器/i.test(meta)) score += 20;
      if (/custom/i.test(meta) || /自定义|输入|已有/i.test(meta)) score += 4;
      if (/ask anything|合作写作提示|帮我写歌词|作词人/i.test(meta)) score -= 30;
      if (/style|prompt|genre|description|tag/i.test(meta) || /风格|款式|提示|标签/i.test(meta)) score -= 9;
    }} else {{
      if (/style|prompt|genre|description|tag/i.test(meta) || /风格|款式|提示|标签/i.test(meta)) score += 10;
      if (/电子鼓|情感陷阱|慢节奏|菲律宾|基督教流行乐/i.test(meta)) score += 8;
      if (el.tagName === 'TEXTAREA' && (el.getAttribute('placeholder') || '').length >= 12) score += 3;
      if (/ask anything|合作写作提示|帮我写歌词|作词人/i.test(meta)) score -= 30;
      if (/lyrics|lyric/i.test(meta) || /歌词/i.test(meta)) score -= 9;
    }}
    return score;
  }};
  const lyricsField =
    [...document.querySelectorAll('[data-testid="lyrics-textarea"]')].find(visible) ||
    richTextboxes.concat(textareas).map(el => [el, scoreField(el, 'lyrics')]).sort((a, b) => b[1] - a[1]).find(item => item[1] > 0)?.[0] ||
    null;
  const styleField =
    textareas.map(el => [el, scoreField(el, 'style')]).filter(item => item[0] !== lyricsField).sort((a, b) => b[1] - a[1]).find(item => item[1] > 0)?.[0] ||
    null;
  const titleField = inputs.find(el => /title|song name|歌曲名称|歌名/i.test(metaFor(el)));
  const cleanupInputs = inputs.filter(el =>
    el !== titleField &&
    /search|搜索|润色歌词|polish\\s*lyrics/i.test(metaFor(el))
  );
  for (const input of cleanupInputs) {{
    if (input.value) setValue(input, '');
  }}
  if (titleField) {{ setValue(titleField, {title}); assignment.push('title'); }}
  if (lyricsField && styleField) {{
    setValue(lyricsField, {lyrics});
    setValue(styleField, {description});
    assignment.push('lyrics','description');
  }} else if (lyricsField) {{
    setValue(lyricsField, {lyrics});
    assignment.push('lyrics');
  }}
  await sleep(800);
  const expectedLyrics = {lyrics};
  const expectedDescription = {description};
  const lyricsAnchor = expectedLyrics.split(/\\n/).map(line => line.trim()).find(line => line.length >= 5) || '';
  const descriptionAnchor = expectedDescription.split(/[.;\\n]/).map(line => line.trim()).find(line => line.length >= 12) || '';
  const valueFor = (el) => el ? (('value' in el && el.value) ? el.value : (el.innerText || el.textContent || '')) : '';
  const lyricsValue = valueFor(lyricsField);
  const styleValue = styleField ? (styleField.value || '') : '';
  const expectedLyricsNormalized = normalizeForCompare(expectedLyrics);
  const lyricsNormalized = normalizeForCompare(lyricsValue);
  const firstLyricsIndex = expectedLyricsNormalized ? lyricsNormalized.indexOf(expectedLyricsNormalized) : -1;
  const lastLyricsIndex = expectedLyricsNormalized ? lyricsNormalized.lastIndexOf(expectedLyricsNormalized) : -1;
  const lyricsDuplicateSuspected = expectedLyricsNormalized && firstLyricsIndex >= 0 && lastLyricsIndex > firstLyricsIndex;
  const lyricsTooLong = expectedLyricsNormalized && lyricsNormalized.length > Math.ceil(expectedLyricsNormalized.length * 1.35);
  const lyricsValueOk = !!lyricsField && lyricsValue.length >= Math.min(80, Math.max(20, expectedLyrics.length - 20)) && (!lyricsAnchor || lyricsValue.includes(lyricsAnchor.slice(0, 24))) && !lyricsDuplicateSuspected && !lyricsTooLong;
  const descriptionValueOk = !!styleField && styleValue.length >= Math.min(80, Math.max(20, expectedDescription.length - 20)) && (!descriptionAnchor || styleValue.includes(descriptionAnchor.slice(0, 40)));
  const validationErrors = [];
  if (!lyricsField) validationErrors.push('lyrics_field_missing');
  if (lyricsField && !lyricsValueOk) validationErrors.push('lyrics_value_not_confirmed');
  if (lyricsDuplicateSuspected) validationErrors.push('lyrics_duplicate_suspected');
  if (lyricsTooLong) validationErrors.push('lyrics_value_too_long');
  if (!styleField) validationErrors.push('style_field_missing');
  if (styleField && !descriptionValueOk) validationErrors.push('style_value_not_confirmed');
  return {{
    ok: assignment.includes('lyrics') && assignment.includes('description') && lyricsValueOk && descriptionValueOk,
    assignment,
    fieldCount: fields.length,
    textareaCount: textareas.length,
    richTextboxCount: richTextboxes.length,
    inputCount: inputs.length,
    titleFieldFound: !!titleField,
    advancedModeSwitch,
    customLyricsSwitch,
    instrumentalSwitch,
    cleanupCount: cleanupInputs.length,
    validationErrors,
    lyricsValueLength: lyricsValue.length,
    lyricsNormalizedLength: lyricsNormalized.length,
    expectedLyricsNormalizedLength: expectedLyricsNormalized.length,
    lyricsDuplicateSuspected: !!lyricsDuplicateSuspected,
    lyricsTooLong: !!lyricsTooLong,
    styleValueLength: styleValue.length,
    lyricsValueOk,
    descriptionValueOk,
    lyricsFieldMeta: lyricsField ? metaFor(lyricsField).slice(0, 200) : '',
    styleFieldMeta: styleField ? metaFor(styleField).slice(0, 200) : ''
  }};
}})()
"""


def _click_generate_script() -> str:
    return """
(async () => {
  const positivePatterns = [
    /创作歌曲/i,
    /create\\s*song/i,
    /generate\\s*song/i,
    /创造/i,
    /创作/i,
    /create/i,
    /generate/i,
    /compose/i
  ];
  const negativePatterns = [
    /生成歌词|润色歌词|歌词/i,
    /上传|导入|添加|保存|下载|分享|复制|清除|删除|取消|关闭|返回/i,
    /workspace|工作区|搜索|search|refresh|刷新|extend|延长|remix|cover|persona|instrumental/i,
    /help|upgrade|subscribe|sign|login|登录|注册|验证/i
  ];
  const visible = (el) => {
    const rect = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    return rect.width > 20 && rect.height > 20 && style.visibility !== 'hidden' && style.display !== 'none';
  };
  const enabled = (el) => !(el.disabled || el.getAttribute('aria-disabled') === 'true');
  const textFor = (el) => [
    el.innerText || '',
    el.textContent || '',
    el.getAttribute('aria-label') || '',
    el.getAttribute('title') || '',
    el.getAttribute('data-testid') || ''
  ].join(' ').trim().replace(/\\s+/g, ' ');
  const metaFor = (el) => [
    textFor(el),
    el.getAttribute('aria-label') || '',
    el.getAttribute('title') || '',
    el.getAttribute('data-testid') || '',
    el.className || ''
  ].join(' ').trim().replace(/\\s+/g, ' ');
  const inCreatePanel = (el) => {
    const rect = el.getBoundingClientRect();
    if (rect.x > Math.min(680, window.innerWidth * 0.45)) return false;
    const hasCreateField = (root) => root && (
      root.querySelector?.('[data-testid="lyrics-textarea"]') ||
      [...root.querySelectorAll?.('textarea') || []].some(item => (item.value || '').length > 20)
    );
    let node = el;
    for (let depth = 0; node && depth < 8; depth += 1, node = node.parentElement) {
      if (hasCreateField(node)) return true;
    }
    return rect.y < Math.max(1200, window.innerHeight * 1.5);
  };
  const buttons = [...document.querySelectorAll('button,[role="button"]')].filter(el => {
    return enabled(el) && visible(el);
  });
  const createButtons = buttons.filter(inCreatePanel);
  const scoreButton = (el) => {
    const rect = el.getBoundingClientRect();
    const meta = metaFor(el);
    let score = 0;
    const reasons = [];
    if (negativePatterns.some(pattern => pattern.test(meta))) {
      score -= 100;
      reasons.push('negative_label');
    }
    if (positivePatterns.some(pattern => pattern.test(meta))) {
      score += 30;
      reasons.push('positive_label');
    }
    if (/创作歌曲|create\\s*song|generate\\s*song/i.test(meta)) {
      score += 60;
      reasons.push('exact_create_song');
    }
    if (/创造|create/i.test(meta) && rect.width >= 140) {
      score += 20;
      reasons.push('large_create_button');
    }
    if (rect.width >= 150 && rect.height >= 36) {
      score += 12;
      reasons.push('primary_size');
    }
    if (rect.y > window.innerHeight * 0.45 || rect.y > 650) {
      score += 8;
      reasons.push('lower_form_position');
    }
    if (rect.x < Math.min(520, window.innerWidth * 0.38)) {
      score += 4;
      reasons.push('left_create_panel');
    }
    return {el, score, reasons, meta, rect};
  };
  const candidates = createButtons
    .map(scoreButton)
    .filter(item => item.score > 0)
    .sort((a, b) => b.score - a.score);
  const found = candidates[0]?.el || null;
  if (!found) {
    return {
      ok: false,
      buttonTexts: createButtons.slice(0, 30).map(el => textFor(el)),
      scoredButtons: createButtons.map(scoreButton).sort((a, b) => b.score - a.score).slice(0, 30).map(item => ({
        score: item.score,
        reasons: item.reasons,
        text: textFor(item.el).slice(0, 140),
        aria: item.el.getAttribute('aria-label') || '',
        title: item.el.getAttribute('title') || '',
        testid: item.el.getAttribute('data-testid') || ''
      })),
      allButtonTexts: buttons.slice(0, 30).map(el => textFor(el))
    };
  }
  const rect = found.getBoundingClientRect();
  const selected = scoreButton(found);
  found.click();
  await new Promise(resolve => setTimeout(resolve, 1500));
  return {
    ok: true,
    clickedScore: selected.score,
    clickedReasons: selected.reasons,
    clickedText: textFor(found),
    clickedAria: found.getAttribute('aria-label') || '',
    clickedTitle: found.getAttribute('title') || '',
    clickedTestId: found.getAttribute('data-testid') || '',
    clickedRect: {x: Math.round(rect.x), y: Math.round(rect.y), width: Math.round(rect.width), height: Math.round(rect.height)},
    candidateButtons: candidates.slice(0, 30).map(item => ({
      score: item.score,
      reasons: item.reasons,
      text: textFor(item.el).slice(0, 140),
      aria: item.el.getAttribute('aria-label') || '',
      title: item.el.getAttribute('title') || '',
      testid: item.el.getAttribute('data-testid') || ''
    }))
  };
})()
"""


def _collect_audio_script_legacy() -> str:
    return """
(() => {
  const anchors = [...document.querySelectorAll('a[href]')].map(a => a.href);
  const sources = [...document.querySelectorAll('audio source[src], audio[src]')].map(a => a.src || a.getAttribute('src'));
  const urls = [...new Set([...anchors, ...sources].filter(Boolean))];
  const audioUrls = urls.filter(url => /\\.(mp3|m4a|wav|aac|ogg)(\\?|$)/i.test(url) || /cdn.*suno.*audio|audio/i.test(url));
  const songUrls = urls.filter(url => /suno\\.com\\/song\\//i.test(url));
  const items = audioUrls.map((audioUrl, index) => ({
    id: (songUrls[index] || audioUrl).split('/').pop().split('?')[0],
    title: document.querySelector('input[type="text"]')?.value || document.title || 'Suno Song',
    audio_url: audioUrl,
    song_url: songUrls[index] || '',
    source: 'suno_browser_cdp'
  }));
  const text = document.body ? document.body.innerText : '';
  return {
    ok: true,
    itemCount: items.length,
    items,
    needsVerification: /captcha|hcaptcha|verify|验证|登录|sign in/i.test(text),
    textSample: text.slice(0, 800)
  };
})()
"""


def _collect_clip_id_script() -> str:
    return """
(() => {
  const uuidRe = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/ig;
  const ids = new Set();
  const addIds = (value) => {
    if (!value) return;
    const matches = String(value).match(uuidRe) || [];
    for (const id of matches) ids.add(id.toLowerCase());
  };
  try {
    for (const entry of performance.getEntriesByType('resource')) addIds(entry.name);
  } catch (_) {}
  for (const el of document.querySelectorAll('[href],[src],audio,source,img')) {
    addIds(el.href || el.src || el.currentSrc || el.getAttribute('href') || el.getAttribute('src'));
  }
  return {ok: true, clipIds: [...ids]};
})()
"""


def _collect_audio_script(excluded_clip_ids: set[str] | None = None) -> str:
    excluded = _json_for_js(sorted(excluded_clip_ids or set()))
    return f"""
(async () => {{
  const excluded = new Set({excluded}.map(item => String(item).toLowerCase()));
  const uuidRe = /[0-9a-f]{{8}}-[0-9a-f]{{4}}-[0-9a-f]{{4}}-[0-9a-f]{{4}}-[0-9a-f]{{12}}/ig;
  const badAudioUrl = (url) => /\\/sil(?:-|\\/)|sil-\\d+\\.mp3/i.test(String(url || ''));
  const looksLikeAudio = (url) => /\\.(mp3|m4a|wav|aac|ogg)(\\?|$)/i.test(String(url || '')) || /audio/i.test(String(url || ''));
  const ids = new Set();
  const addIds = (value) => {{
    if (!value) return;
    const matches = String(value).match(uuidRe) || [];
    for (const id of matches) {{
      const normalized = id.toLowerCase();
      if (!excluded.has(normalized)) ids.add(normalized);
    }}
  }};
  try {{
    for (const entry of performance.getEntriesByType('resource')) addIds(entry.name);
  }} catch (_) {{}}
  for (const el of document.querySelectorAll('[href],[src],audio,source,img')) {{
    addIds(el.href || el.src || el.currentSrc || el.getAttribute('href') || el.getAttribute('src'));
  }}

  const normalizeClip = (clip, id) => {{
    const data = clip?.clip || clip?.data?.clip || clip?.data || clip || {{}};
    const audioUrl = data.audio_url || data.mp3_url || data.source_audio_url || data.download_url || '';
    const status = String(data.status || data.state || '').toLowerCase();
    if (!audioUrl || badAudioUrl(audioUrl) || !looksLikeAudio(audioUrl)) return null;
    if (status && !['complete', 'completed', 'ready'].includes(status)) return null;
    const clipId = String(data.id || data.clip_id || id || '').toLowerCase();
    return {{
      id: clipId,
      title: data.title || data.display_name || document.querySelector('input[type="text"]')?.value || 'Suno Song',
      audio_url: audioUrl,
      song_url: data.share_url || data.public_url || (clipId ? `https://suno.com/song/${{clipId}}` : ''),
      image_url: data.image_url || data.image_large_url || '',
      status: status || 'complete',
      source: 'suno_browser_clip_api'
    }};
  }};

  const firstAudioUrlIn = (value, depth = 0) => {{
    if (depth > 8 || value == null) return '';
    if (typeof value === 'string') return looksLikeAudio(value) && !badAudioUrl(value) ? value : '';
    if (Array.isArray(value)) {{
      for (const item of value) {{
        const found = firstAudioUrlIn(item, depth + 1);
        if (found) return found;
      }}
      return '';
    }}
    if (typeof value === 'object') {{
      const preferred = ['audio_url', 'mp3_url', 'source_audio_url', 'download_url', 'stream_url', 'url'];
      for (const key of preferred) {{
        const found = firstAudioUrlIn(value[key], depth + 1);
        if (found) return found;
      }}
      for (const item of Object.values(value)) {{
        const found = firstAudioUrlIn(item, depth + 1);
        if (found) return found;
      }}
    }}
    return '';
  }};

  const collectObjects = (value, output = [], depth = 0) => {{
    if (depth > 8 || value == null) return output;
    if (Array.isArray(value)) {{
      for (const item of value) collectObjects(item, output, depth + 1);
      return output;
    }}
    if (typeof value === 'object') {{
      const audioUrl = firstAudioUrlIn(value);
      if (audioUrl) output.push(value);
      for (const item of Object.values(value)) collectObjects(item, output, depth + 1);
    }}
    return output;
  }};

  const normalizeObjectItem = (obj, index, source) => {{
    const audioUrl = firstAudioUrlIn(obj);
    if (!audioUrl) return null;
    const idValue = obj.id || obj.clip_id || obj.uuid || (String(audioUrl).match(uuidRe) || [])[0] || `object_${{index}}`;
    const normalizedId = String(idValue).toLowerCase();
    if (excluded.has(normalizedId)) return null;
    const status = String(obj.status || obj.state || '').toLowerCase();
    if (status && !['complete', 'completed', 'ready', 'streaming'].includes(status)) return null;
    return {{
      id: normalizedId,
      title: obj.title || obj.display_name || document.querySelector('input[type="text"]')?.value || 'Suno Song',
      audio_url: audioUrl,
      song_url: obj.share_url || obj.public_url || (normalizedId ? `https://suno.com/song/${{normalizedId}}` : ''),
      image_url: obj.image_url || obj.image_large_url || '',
      status: status || 'complete',
      source
    }};
  }};

  const fetchClip = async (id) => {{
    const endpoints = [
      `https://studio-api-prod.suno.com/api/clip/${{id}}/`,
      `https://suno.com/api/clip/${{id}}/`
    ];
    for (const endpoint of endpoints) {{
      try {{
        const response = await fetch(endpoint, {{credentials: 'include'}});
        if (!response.ok) continue;
        const json = await response.json();
        return {{id, json, endpoint}};
      }} catch (_) {{}}
    }}
    return {{id, json: null, endpoint: ''}};
  }};

  const recentIds = [...ids].slice(-16);
  const fetched = await Promise.all(recentIds.map(fetchClip));
  const apiItems = [];
  const pending = [];
  for (const result of fetched) {{
    const data = result.json?.clip || result.json?.data?.clip || result.json?.data || result.json || {{}};
    const status = String(data.status || data.state || '').toLowerCase();
    const item = normalizeClip(result.json, result.id);
    if (item) apiItems.push(item);
    else if (status && !['complete', 'completed', 'ready'].includes(status)) pending.push({{id: result.id, status}});
  }}

  let resourceUrls = [];
  try {{
    resourceUrls = performance.getEntriesByType('resource').map(entry => String(entry.name || ''));
  }} catch (_) {{}}
  const apiUrls = [...new Set(resourceUrls.filter(url =>
    /suno\\.com|suno\\.ai|studio-api-prod/i.test(url) &&
    /\\/api\\/|clip|generation|feed|library|workspace|download|audio/i.test(url) &&
    !/\\.js|\\.css|\\.png|\\.jpg|\\.webp|stripe|hcaptcha/i.test(url)
  ))].slice(-30);
  const fetchJson = async (url) => {{
    try {{
      const response = await fetch(url, {{credentials: 'include'}});
      const contentType = response.headers.get('content-type') || '';
      const status = response.status;
      if (!response.ok || !/json/i.test(contentType)) {{
        return {{url, ok: response.ok, status, contentType, json: null, error: ''}};
      }}
      return {{url, ok: true, status, contentType, json: await response.json(), error: ''}};
    }} catch (error) {{
      return {{url, ok: false, status: 0, contentType: '', json: null, error: String(error && error.message || error)}};
    }}
  }};
  const apiFetches = await Promise.all(apiUrls.map(fetchJson));
  const resourceItems = [];
  apiFetches.forEach((fetchResult, jsonIndex) => {{
    const json = fetchResult?.json || null;
    for (const [objectIndex, obj] of collectObjects(json).entries()) {{
      const item = normalizeObjectItem(obj, objectIndex, 'suno_browser_resource_api');
      if (item) resourceItems.push(item);
    }}
  }});

  const anchors = [...document.querySelectorAll('a[href]')].map(a => a.href);
  const sources = [...document.querySelectorAll('audio source[src], audio[src]')].map(a => a.src || a.getAttribute('src'));
  const urls = [...new Set([...anchors, ...sources].filter(Boolean))];
  const audioUrls = urls.filter(url => looksLikeAudio(url) && !badAudioUrl(url));
  const songUrls = urls.filter(url => /suno\\.com\\/song\\//i.test(url));
  const fallbackItems = audioUrls.map((audioUrl, index) => {{
    const matches = String(audioUrl).match(uuidRe) || [];
    const clipId = matches[0] ? matches[0].toLowerCase() : '';
    return {{
      id: clipId || (songUrls[index] || audioUrl).split('/').pop().split('?')[0],
      title: document.querySelector('input[type="text"]')?.value || document.title || 'Suno Song',
      audio_url: audioUrl,
      song_url: songUrls[index] || (clipId ? `https://suno.com/song/${{clipId}}` : ''),
      status: 'complete',
      source: 'suno_browser_dom_audio'
    }};
  }}).filter(item => item.id && !excluded.has(String(item.id).toLowerCase()));

  const text = document.body ? document.body.innerText : '';
  const items = apiItems.length ? apiItems : (resourceItems.length ? resourceItems : fallbackItems);
  return {{
    ok: true,
    clipIds: recentIds,
    apiUrls,
    apiFetchStatuses: apiFetches.map(item => item ? ({{
      url: item.url,
      ok: item.ok,
      status: item.status,
      contentType: item.contentType,
      hasJson: !!item.json,
      error: item.error || ''
    }}) : null),
    pendingClipCount: pending.length,
    pending,
    itemCount: items.length,
    items,
    apiItemCount: apiItems.length,
    resourceItemCount: resourceItems.length,
    fallbackItemCount: fallbackItems.length,
    ignoredPlaceholderCount: urls.filter(badAudioUrl).length,
    needsVerification: /captcha|hcaptcha|verify|验证码|登录|sign in/i.test(text),
    textSample: text.slice(0, 800)
  }};
}})()
"""
