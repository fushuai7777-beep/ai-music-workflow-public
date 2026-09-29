from __future__ import annotations

from pathlib import Path
from typing import Any

BROKEN_TEXT_MARKERS = ("???", "\ufffd")
BROKEN_HEADING_MARKERS = ("\u9286", "\u951b", "\u9225", "\u0403")


def write_docx(path: Path, title: str, sections: list[tuple[str, str | list[str] | dict[str, Any]]]) -> Path:
    validate_docx_text(title, sections)
    try:
        from docx import Document
        from docx.oxml.ns import qn
    except Exception:
        fallback = path.with_suffix(".txt")
        lines = [title, "=" * len(title), ""]
        for heading, body in sections:
            lines.extend([heading, "-" * len(heading)])
            lines.extend(_body_to_lines(body))
            lines.append("")
        fallback.write_text("\n".join(lines), encoding="utf-8")
        return fallback

    doc = Document()
    _set_chinese_font(doc, qn)
    doc.add_heading(title, level=0)
    for heading, body in sections:
        doc.add_heading(heading, level=1)
        if isinstance(body, list):
            for item in body:
                doc.add_paragraph(str(item), style="List Bullet")
        elif isinstance(body, dict):
            for key, value in body.items():
                doc.add_paragraph(f"{key}: {_plain(value)}")
        else:
            for para in str(body).split("\n\n"):
                doc.add_paragraph(para)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)
    return path


def validate_docx_text(title: str, sections: list[tuple[str, str | list[str] | dict[str, Any]]]) -> None:
    problems = []
    _collect_text_problem(problems, "title", title, heading=True)
    for index, (heading, body) in enumerate(sections, start=1):
        _collect_text_problem(problems, f"section {index} heading", heading, heading=True)
        for label, text in _iter_body_text(body):
            _collect_text_problem(problems, f"section {index} {label}", text, heading=False)
    if problems:
        details = "\n".join(f"- {problem}" for problem in problems[:5])
        raise ValueError(f"检测到疑似乱码或问号串，已停止生成 Word：\n{details}")


def is_likely_corrupted_text(text: str, *, heading: bool = False) -> bool:
    value = str(text)
    if any(marker in value for marker in BROKEN_TEXT_MARKERS):
        return True
    return heading and any(marker in value for marker in BROKEN_HEADING_MARKERS)


def _set_chinese_font(doc: Any, qn: Any) -> None:
    for style_name in ["Normal", "Heading 1", "Heading 2", "Title"]:
        try:
            style = doc.styles[style_name]
        except Exception:
            continue
        style.font.name = "Microsoft YaHei"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")


def _body_to_lines(body: str | list[str] | dict[str, Any]) -> list[str]:
    if isinstance(body, list):
        return [f"- {item}" for item in body]
    if isinstance(body, dict):
        return [f"{key}: {_plain(value)}" for key, value in body.items()]
    return str(body).splitlines()


def _plain(value: Any) -> str:
    if isinstance(value, (list, tuple)):
        return ", ".join(map(str, value))
    if isinstance(value, dict):
        return ", ".join(f"{k}={v}" for k, v in value.items())
    return str(value)


def _iter_body_text(body: str | list[str] | dict[str, Any]) -> list[tuple[str, str]]:
    if isinstance(body, list):
        return [(f"item {index}", str(item)) for index, item in enumerate(body, start=1)]
    if isinstance(body, dict):
        lines = []
        for key, value in body.items():
            lines.append((f"key {key}", f"{key}: {_plain(value)}"))
        return lines
    return [("body", str(body))]


def _collect_text_problem(problems: list[str], location: str, text: str, *, heading: bool) -> None:
    if not is_likely_corrupted_text(text, heading=heading):
        return
    preview = str(text).replace("\n", " ")[:80]
    problems.append(f"{location}: {preview}")
