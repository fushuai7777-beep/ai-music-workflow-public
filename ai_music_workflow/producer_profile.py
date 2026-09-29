from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .producer_library_paths import configured_primary_library_root, iter_library_sources


LIBRARY_DIRNAME = "producer_style_library"
SUBDIRS = [
    "completed_projects",
    "style_notes",
    "suno_prompts",
    "lyrics_examples",
    "do_not_use",
    "learning",
]
SUPPORTED_SUFFIXES = {".txt", ".md", ".json", ".docx"}
GENERATED_PROFILE_FILES = {"audio_style_profile.md", "producer_style_profile.md"}
MAX_FILE_CHARS = 6000
MAX_TOTAL_CHARS = 18000


README_TEXT = """# 制作人风格库

这里保存制作人主动放入或项目定稿后归档的素材，用于后续创作参考。
系统只学习这里的内容，不会自动学习未通过审核的 Suno 候选或临时测试文件。

推荐目录

- completed_projects/：已完成并定稿的项目，可包含最终歌词、Suno 制作包、复盘和音频。
- completed_projects/{项目名}/audio/：整曲音频，例如 mix.wav、master.wav、demo.mp3。
- completed_projects/{项目名}/stems/：分轨音频，例如 vocals.wav、drums.wav、bass.wav、guitar.wav、piano.wav、synth.wav、strings.wav、fx.wav。
- style_notes/：制作人的长期偏好、审美判断、常见修改意见。
- suno_prompts/：可复用的 Suno Description、Tags、Lyrics 示例。
- lyrics_examples/：认可的歌词范例。
- do_not_use/：明确不喜欢或后续应避免的方向。

文本资料支持 .txt、.md、.json、.docx。音频分析优先支持 .wav；如果本机依赖完整，也可读取 .mp3、.m4a、.flac。

常用命令

```powershell
python -m ai_music_workflow analyze-producer-audio
python -m ai_music_workflow refresh-producer-profile
```

音频分析会在项目 analysis/ 目录生成 audio_analysis.json、audio_analysis.md、segment_map.json、instrument_balance.csv，并汇总为 audio_style_profile.md 和 producer_style_profile.md。

请不要把 API Key、App Secret、资源 ID、Endpoint ID 等敏感接入信息放进风格库。
"""


STYLE_TEMPLATE = """# 制作人长期偏好

## 常用创作判断
- 

## 歌词偏好
- 

## 编曲 / Suno 偏好
- 

## 常见修改意见
- 

## 不喜欢的方向
- 
"""


def library_root(workspace: Path) -> Path:
    return configured_primary_library_root(workspace)


def ensure_producer_library(workspace: Path) -> Path:
    root = library_root(workspace)
    root.mkdir(parents=True, exist_ok=True)
    for subdir in SUBDIRS:
        (root / subdir).mkdir(parents=True, exist_ok=True)
    _write_if_missing(root / "README.md", README_TEXT)
    _write_if_missing(root / "style_notes" / "producer_preferences.md", STYLE_TEMPLATE)
    return root


def build_producer_context(workspace: Path) -> dict[str, Any]:
    root = ensure_producer_library(workspace)
    entries: list[dict[str, str]] = []
    total = 0
    sources = iter_library_sources(workspace, include_missing=True)
    for source in sources:
        source_root = Path(source["path"])
        if not source.get("enabled") or not source_root.exists():
            continue
        for path in sorted(source_root.rglob("*")):
            if not path.is_file() or path.name.startswith("."):
                continue
            if path.name == "README.md":
                continue
            if path.name in {"audio_analysis.md"}:
                continue
            suffix = path.suffix.lower()
            if suffix not in SUPPORTED_SUFFIXES:
                continue
            text = _read_supported_file(path).strip()
            if not text:
                continue
            if path.name == "producer_preferences.md" and _is_placeholder_preferences(text):
                continue
            text = _redact_sensitive(text)
            remaining = MAX_TOTAL_CHARS - total
            if remaining <= 0:
                break
            clipped = text[: min(MAX_FILE_CHARS, remaining)]
            total += len(clipped)
            relative_path = str(path.relative_to(source_root))
            entry_path = relative_path if source["role"] == "primary" else f"{source['label']}/{relative_path}"
            entries.append(
                {
                    "path": entry_path,
                    "text": clipped,
                    "source": str(source["path"]),
                    "source_label": str(source["label"]),
                    "source_role": str(source["role"]),
                }
            )
        if total >= MAX_TOTAL_CHARS:
            break
    summary = _format_context(entries)
    return {
        "root": str(root),
        "entries": entries,
        "file_count": len(entries),
        "summary": summary,
        "sources": [
            {
                "role": str(source["role"]),
                "label": str(source["label"]),
                "path": str(source["path"]),
                "enabled": bool(source["enabled"]),
                "exists": bool(source["exists"]),
                "read_only": bool(source["read_only"]),
            }
            for source in sources
        ],
    }


def producer_context_block(workspace: Path) -> str:
    context = build_producer_context(workspace)
    summary = str(context.get("summary") or "").strip()
    if not summary:
        return (
            "【制作人风格资料库】\n"
            f"固定目录：{context['root']}\n"
            "当前还没有可读取的制作人历史资料。生成时优先遵循本项目需求；后续可把已完成项目放入该目录以积累个人风格。"
        )
    return (
        "【制作人风格资料库】\n"
        f"固定目录：{context['root']}\n"
        "使用要求：以下内容只作为制作人个人风格、审美偏好和交付习惯参考；必须优先服从当前项目需求，不要照抄旧项目专有角色、IP、客户信息或完整句子。\n\n"
        f"{summary}"
    )


def _format_context(entries: list[dict[str, str]]) -> str:
    if not entries:
        return ""
    lines = []
    for index, entry in enumerate(entries, start=1):
        lines.append(f"### 资料 {index}: {entry['path']}")
        lines.append(entry["text"].strip())
        lines.append("")
    return "\n".join(lines).strip()


def _read_supported_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".docx":
        return _read_docx(path)
    if suffix == ".json":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return json.dumps(data, ensure_ascii=False, indent=2)
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            pass
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="replace")


def _read_docx(path: Path) -> str:
    try:
        from docx import Document
    except Exception:
        return ""
    try:
        doc = Document(path)
    except Exception:
        return ""
    parts: list[str] = []
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text:
            parts.append(text)
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def _redact_sensitive(text: str) -> str:
    import re

    patterns = [
        re.compile(r"\bsk-[A-Za-z0-9_\-]{12,}"),
        re.compile(r"\bsk-proj-[A-Za-z0-9_\-]{12,}"),
        re.compile(r"\bxai-[A-Za-z0-9_\-]{12,}"),
        re.compile(r"\bark-[A-Za-z0-9_\-]{12,}"),
        re.compile(r"\bapikey-[A-Za-z0-9_\-]{12,}"),
    ]
    redacted = text
    for pattern in patterns:
        redacted = pattern.sub("[已隐藏密钥]", redacted)
    return redacted


def _is_placeholder_preferences(text: str) -> bool:
    meaningful_lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped in {"-", "- "}:
            continue
        if stripped.startswith("#"):
            continue
        meaningful_lines.append(stripped)
    return not meaningful_lines


def _write_if_missing(path: Path, text: str) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
