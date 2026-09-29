from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path
from typing import Any

from .paths import slugify_project_name


SUPPORTED_BRIEF_SUFFIXES = {".docx", ".pdf"}


def parse_brief_document(filename: str, content: bytes) -> dict[str, Any]:
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_BRIEF_SUFFIXES:
        raise ValueError("目前支持 .docx 和 .pdf 收歌需求文档。")
    if len(content) > 12 * 1024 * 1024:
        raise ValueError("文档过大，请控制在 12MB 以内，或先复制正文到需求文本框。")

    text = _read_docx_bytes(content) if suffix == ".docx" else _read_pdf_bytes(content)
    text = _normalize_text(text)
    if not text:
        raise ValueError("没有读取到可用文本。PDF 如果是扫描图片，请先 OCR 或改用 Word 文档。")
    parsed = parse_brief_text(text, source_name=filename)
    parsed["source"] = {
        "filename": filename,
        "suffix": suffix,
        "text_length": len(text),
        "local_only": True,
    }
    return parsed


def parse_brief_text(text: str, source_name: str = "") -> dict[str, Any]:
    normalized = _normalize_text(text)
    first_title = _first_title(normalized, source_name)
    ip_title = _first_value(
        normalized,
        ["IP / 作品名", "IP/作品名", "IP介绍", "IP 介绍", "作品名", "项目名称", "项目名"],
    )
    song_use = _detect_song_use(normalized)
    audience = _first_value(normalized, ["用户画像", "目标听众", "受众", "听众画像", "用户人群"])
    deadline = _first_value(normalized, ["截止时间", "交付时间", "deadline", "ddl"])
    core_emotion = "\n".join(
        item
        for item in [
            _first_value(normalized, ["情绪定位", "核心情绪", "情绪方向"]),
            _first_value(normalized, ["歌曲主题/核心表达", "歌曲主题", "核心表达"]),
        ]
        if item
    ).strip()
    style_refs = "\n".join(
        item
        for item in [
            _first_value(normalized, ["曲风定位", "曲风方向", "音乐风格"]),
            _first_value(normalized, ["参考样歌", "参考歌曲", "参考歌"]),
            _first_value(normalized, ["作曲&编曲方向建议", "作曲编曲方向建议", "编曲方向", "作曲方向"]),
        ]
        if item
    ).strip()
    keywords = _first_value(normalized, ["歌词关键词", "关键词", "关键字"])
    must = "\n".join(
        item
        for item in [
            _first_value(normalized, ["必须出现", "必须保留", "需要体现", "需突出"]),
            _first_value(normalized, ["相关故事/背景介绍", "故事/背景介绍", "故事背景", "背景介绍"]),
        ]
        if item
    ).strip()
    avoid = _first_value(normalized, ["禁止方向", "避免方向", "不要", "避雷"])

    project_name_source = first_title or ip_title or Path(source_name).stem
    project_name = _project_name_from_title(project_name_source)
    if ip_title and first_title and ip_title not in first_title:
        display_title = f"{ip_title}｜{first_title}"
    else:
        display_title = ip_title or first_title

    fields = {
        "newName": project_name,
        "briefIpTitle": display_title,
        "briefSongUse": song_use,
        "briefDeadline": deadline,
        "briefAudience": audience,
        "briefCoreEmotion": core_emotion,
        "briefStyleRefs": style_refs,
        "briefKeywords": keywords,
        "briefMust": must,
        "briefAvoid": avoid,
        "briefBackground": _first_value(normalized, ["补充背景", "补充说明"]) or _fallback_background(normalized),
    }
    fields = {key: value for key, value in fields.items() if value}
    fields["newBrief"] = _build_structured_brief(fields, normalized)
    return {"status": "parsed", "fields": fields, "text_preview": normalized[:1200]}


def _read_docx_bytes(content: bytes) -> str:
    try:
        from docx import Document
    except Exception as exc:  # pragma: no cover - dependency error path
        raise ValueError("缺少 Word 解析依赖 python-docx。") from exc
    try:
        doc = Document(BytesIO(content))
    except Exception as exc:
        raise ValueError("Word 文档读取失败，请确认是 .docx 文件。") from exc
    parts: list[str] = []
    for paragraph in doc.paragraphs:
        value = paragraph.text.strip()
        if value:
            parts.append(value)
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def _read_pdf_bytes(content: bytes) -> str:
    try:
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(content))
        text = "\n".join((page.extract_text() or "").strip() for page in reader.pages)
        if text.strip():
            return text
    except Exception:
        pass
    try:
        import pdfplumber

        with pdfplumber.open(BytesIO(content)) as pdf:
            return "\n".join((page.extract_text() or "").strip() for page in pdf.pages)
    except Exception as exc:
        raise ValueError("PDF 文本读取失败。如果是扫描件，请先 OCR 后再导入。") from exc


def _normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t\u3000]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _first_title(text: str, source_name: str) -> str:
    for raw in text.splitlines()[:8]:
        line = raw.strip(" -*#\t")
        if len(line) >= 4 and not re.match(r"^[\w /]+[:：]", line):
            return line[:80]
    return Path(source_name).stem[:80]


def _first_value(text: str, labels: list[str]) -> str:
    for label in labels:
        pattern = rf"(?:^|\n)\s*[*\-•\d.、]*\s*{re.escape(label)}\s*[:：]\s*(.+?)(?=\n\s*[*\-•\d.、]*\s*[\u4e00-\u9fffA-Za-z /&]+?\s*[:：]|\n\s*\*\s*|\Z)"
        match = re.search(pattern, text, flags=re.IGNORECASE | re.S)
        if match:
            value = _clean_value(match.group(1))
            if value:
                return value
    return ""


def _clean_value(value: str) -> str:
    value = re.sub(r"\n\s*[*\-•]\s*", "\n", value.strip())
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip(" -；;")


def _detect_song_use(text: str) -> str:
    explicit = _first_value(text, ["歌曲用途", "用途"])
    if explicit:
        return explicit
    for item in ["主题曲", "插曲", "宣传曲", "角色曲", "商单 Demo"]:
        if item in text:
            return item
    return ""


def _project_name_from_title(value: str) -> str:
    value = value.strip() or "new_project"
    quoted = re.search(r"[“”\"《]([^“”\"《》]{2,40})[“”\"》]", value)
    if quoted:
        value = quoted.group(1)
    value = re.sub(r"(动画歌曲|歌曲|收歌需求|歌曲需求|主题曲|宣传曲|插曲|角色曲)", "", value).strip(" -_｜|《》“”")
    try:
        return slugify_project_name(value[:48])
    except ValueError:
        return "new_project"


def _fallback_background(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines[:8])[:1000]


def _build_structured_brief(fields: dict[str, str], raw_text: str) -> str:
    labels = [
        ("项目名", fields.get("newName", "")),
        ("IP / 作品名", fields.get("briefIpTitle", "")),
        ("歌曲用途", fields.get("briefSongUse", "")),
        ("目标听众", fields.get("briefAudience", "")),
        ("截止时间", fields.get("briefDeadline", "")),
        ("核心情绪", fields.get("briefCoreEmotion", "")),
        ("曲风与参考歌", fields.get("briefStyleRefs", "")),
        ("关键词", fields.get("briefKeywords", "")),
        ("必须出现", fields.get("briefMust", "")),
        ("禁止方向", fields.get("briefAvoid", "")),
        ("补充背景", fields.get("briefBackground", "")),
    ]
    rows = [f"{label}：{value}" for label, value in labels if value]
    if rows:
        return "【歌曲创作需求】\n" + "\n".join(rows)
    return raw_text
