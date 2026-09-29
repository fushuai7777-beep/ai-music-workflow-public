from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from .producer_profile import ensure_producer_library


MEMORY_RELATIVE_PATH = Path("learning") / "producer_learning_memory.json"
PROFILE_FILENAME = "learning_profile.md"
MAX_RECORDS = 200


def learning_memory_path(workspace: Path) -> Path:
    return ensure_producer_library(workspace) / MEMORY_RELATIVE_PATH


def learning_profile_path(workspace: Path) -> Path:
    return ensure_producer_library(workspace) / PROFILE_FILENAME


def load_learning_memory(workspace: Path) -> dict[str, Any]:
    path = learning_memory_path(workspace)
    if not path.exists():
        return {"version": 1, "records": [], "summary": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {"version": 1, "records": [], "summary": {}}
    if not isinstance(data, dict):
        return {"version": 1, "records": [], "summary": {}}
    records = data.get("records")
    if not isinstance(records, list):
        data["records"] = []
    data.setdefault("version", 1)
    data.setdefault("summary", {})
    return data


def update_producer_learning_memory(
    workspace: Path,
    project_root: Path,
    state: dict[str, Any],
    archive_info: dict[str, Any],
    notes: str = "",
) -> dict[str, Any]:
    memory = load_learning_memory(workspace)
    records = [item for item in memory.get("records", []) if isinstance(item, dict)]
    record = build_learning_record(project_root, state, archive_info, notes)
    records = [item for item in records if item.get("project") != record["project"]]
    records.append(record)
    records = records[-MAX_RECORDS:]
    summary = summarize_learning_records(records)
    memory = {"version": 1, "updated_at": _now(), "records": records, "summary": summary}
    memory_path = learning_memory_path(workspace)
    memory_path.parent.mkdir(parents=True, exist_ok=True)
    memory_path.write_text(json.dumps(memory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    profile_path = learning_profile_path(workspace)
    profile_path.write_text(render_learning_profile(summary, records), encoding="utf-8")
    return {
        "status": "learning_memory_updated",
        "record_count": len(records),
        "memory_path": str(memory_path),
        "profile_path": str(profile_path),
        "project": record["project"],
    }


def remove_producer_learning_record(workspace: Path, project_name: str) -> dict[str, Any]:
    memory = load_learning_memory(workspace)
    records = [item for item in memory.get("records", []) if isinstance(item, dict)]
    before = len(records)
    records = [item for item in records if item.get("project") != project_name]
    summary = summarize_learning_records(records)
    memory = {"version": 1, "updated_at": _now(), "records": records, "summary": summary}
    memory_path = learning_memory_path(workspace)
    memory_path.parent.mkdir(parents=True, exist_ok=True)
    memory_path.write_text(json.dumps(memory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    profile_path = learning_profile_path(workspace)
    profile_path.write_text(render_learning_profile(summary, records), encoding="utf-8")
    return {
        "status": "learning_record_removed" if before != len(records) else "learning_record_not_found",
        "removed_count": before - len(records),
        "record_count": len(records),
        "memory_path": str(memory_path),
        "profile_path": str(profile_path),
        "project": project_name,
    }


def build_learning_record(
    project_root: Path,
    state: dict[str, Any],
    archive_info: dict[str, Any],
    notes: str = "",
) -> dict[str, Any]:
    lyrics = state.get("lyrics", {}) if isinstance(state.get("lyrics"), dict) else {}
    suno = state.get("suno", {}) if isinstance(state.get("suno"), dict) else {}
    prompt_package = suno.get("prompt_package", {}) if isinstance(suno.get("prompt_package"), dict) else {}
    final_selection = suno.get("final_selection", {}) if isinstance(suno.get("final_selection"), dict) else {}
    selections = final_selection.get("selections", []) if isinstance(final_selection.get("selections"), list) else []
    review_notes = str(lyrics.get("review_notes") or "")
    project_review = _read_text(project_root / "06_final" / "project_review.md")
    structured_review = _load_structured_project_review(project_root, state)
    structured_feedback = "\n".join(
        str(structured_review.get(key) or "")
        for key in ("final_choice_reason", "rejected_reason", "suno_prompt_effectiveness", "keep_next_time", "avoid_next_time", "notes")
    )
    feedback_text = "\n".join([notes, review_notes, project_review, structured_feedback])
    tags = _split_tags(str(prompt_package.get("tags_text") or ""))
    description = str(prompt_package.get("description") or "")
    title = str(prompt_package.get("title") or "")
    selected_titles = [str(item.get("title") or item.get("id") or "") for item in selections if isinstance(item, dict)]
    return {
        "project": project_root.name,
        "created_at": _now(),
        "archive_path": str(archive_info.get("archive_path") or ""),
        "stage": str(state.get("stage") or ""),
        "title": title,
        "selected_titles": [item for item in selected_titles if item],
        "suno_tags": tags,
        "suno_description_terms": _style_terms(description),
        "positive_feedback": _feedback_lines(feedback_text, positive=True),
        "revision_feedback": _feedback_lines(feedback_text, positive=False),
        "structured_review": structured_review,
        "ratings": structured_review.get("ratings", {}) if isinstance(structured_review.get("ratings"), dict) else {},
        "lyrics_review_notes": _clip(_redact_sensitive(review_notes), 1200),
        "project_review_notes": _clip(_redact_sensitive(notes or project_review), 1200),
    }


def summarize_learning_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    tag_counter: Counter[str] = Counter()
    style_counter: Counter[str] = Counter()
    positive_counter: Counter[str] = Counter()
    revision_counter: Counter[str] = Counter()
    rating_totals: dict[str, float] = {}
    rating_counts: dict[str, int] = {}
    for record in records:
        tag_counter.update(str(item) for item in record.get("suno_tags", []) if str(item).strip())
        style_counter.update(str(item) for item in record.get("suno_description_terms", []) if str(item).strip())
        for line in record.get("positive_feedback", []):
            positive_counter.update(_keywords_from_feedback(str(line)))
        for line in record.get("revision_feedback", []):
            revision_counter.update(_keywords_from_feedback(str(line)))
        ratings = record.get("ratings", {}) if isinstance(record.get("ratings"), dict) else {}
        for key, value in ratings.items():
            try:
                number = float(value)
            except (TypeError, ValueError):
                continue
            rating_totals[key] = rating_totals.get(key, 0.0) + number
            rating_counts[key] = rating_counts.get(key, 0) + 1
    return {
        "record_count": len(records),
        "updated_at": _now(),
        "frequent_suno_tags": tag_counter.most_common(20),
        "frequent_style_terms": style_counter.most_common(20),
        "positive_preference_terms": positive_counter.most_common(20),
        "revision_preference_terms": revision_counter.most_common(20),
        "average_ratings": {
            key: round(rating_totals[key] / rating_counts[key], 2)
            for key in sorted(rating_totals)
            if rating_counts.get(key)
        },
        "recent_projects": [
            {
                "project": record.get("project", ""),
                "title": record.get("title", ""),
                "selected_titles": record.get("selected_titles", []),
                "ratings": record.get("ratings", {}),
            }
            for record in records[-8:]
        ],
    }


def render_learning_profile(summary: dict[str, Any], records: list[dict[str, Any]]) -> str:
    lines = [
        "# 制作人自学习偏好记忆",
        "",
        "这份文件由已完成并归档的项目自动更新，用于让后续创作更贴近制作人的选择习惯。它不会读取未归档候选，也不会保存 API Key。",
        "",
        f"- 已学习项目数：{summary.get('record_count', 0)}",
        f"- 更新时间：{summary.get('updated_at', '')}",
        "",
        "## 后续创作应优先参考",
        *_format_counter_lines(summary.get("positive_preference_terms", []), "暂无稳定正向偏好。"),
        "",
        "## 后续创作应避免或重点检查",
        *_format_counter_lines(summary.get("revision_preference_terms", []), "暂无稳定修正偏好。"),
        "",
        "## 项目结果评分均值",
        *_format_rating_lines(summary.get("average_ratings", {})),
        "",
        "## 常用 Suno 标签",
        *_format_counter_lines(summary.get("frequent_suno_tags", []), "暂无 Suno 标签样本。"),
        "",
        "## 常见声音/编曲描述词",
        *_format_counter_lines(summary.get("frequent_style_terms", []), "暂无声音风格样本。"),
        "",
        "## 最近学习项目",
    ]
    recent = summary.get("recent_projects", [])
    if recent:
        for item in recent:
            selected = " / ".join(str(v) for v in item.get("selected_titles", []) if str(v).strip())
            lines.append(f"- {item.get('project', '')}：{item.get('title', '')}" + (f"；最终选择：{selected}" if selected else ""))
    else:
        lines.append("- 暂无。")
    lines.extend(["", "## 最近项目反馈原文摘录"])
    for record in records[-5:]:
        lines.append(f"### {record.get('project', '')}")
        for line in (record.get("positive_feedback", []) + record.get("revision_feedback", []))[:6]:
            lines.append(f"- {_clip(str(line), 180)}")
        if not record.get("positive_feedback") and not record.get("revision_feedback"):
            lines.append("- 暂无明确反馈摘录。")
        ratings = record.get("ratings", {}) if isinstance(record.get("ratings"), dict) else {}
        if ratings:
            lines.append("- 评分：" + "，".join(f"{_rating_label(key)} {value}/10" for key, value in ratings.items()))
    return "\n".join(lines).strip() + "\n"


def _format_counter_lines(items: Any, empty: str) -> list[str]:
    if not isinstance(items, list) or not items:
        return [f"- {empty}"]
    lines = []
    for item in items[:12]:
        if isinstance(item, (list, tuple)) and item:
            label = str(item[0])
            count = item[1] if len(item) > 1 else 1
            lines.append(f"- {label}（{count} 次）")
    return lines or [f"- {empty}"]


def _format_rating_lines(items: Any) -> list[str]:
    if not isinstance(items, dict) or not items:
        return ["- 暂无评分样本。"]
    return [f"- {_rating_label(key)}：{value}/10" for key, value in items.items()]


def _rating_label(key: str) -> str:
    labels = {
        "overall": "整体满意度",
        "lyrics": "歌词满意度",
        "melody": "旋律满意度",
        "arrangement": "编曲满意度",
        "vocal": "人声满意度",
        "suno_prompt": "Suno 提示词有效性",
    }
    return labels.get(str(key), str(key))


def _split_tags(text: str) -> list[str]:
    return [item.strip() for item in re.split(r"[,，/、\n]+", text) if item.strip()]


def _style_terms(text: str) -> list[str]:
    terms = _split_tags(text)
    extra = re.findall(r"\b[A-Za-z][A-Za-z0-9+-]{2,}\b", text)
    return list(dict.fromkeys([*_split_tags(",".join(terms)), *extra]))[:80]


def _feedback_lines(text: str, positive: bool) -> list[str]:
    text = _redact_sensitive(text)
    if not text.strip():
        return []
    positive_markers = ("喜欢", "满意", "有效", "好", "通过", "保留", "最终", "选择", "适合", "优秀", "亮点", "爆点")
    revision_markers = ("不要", "避免", "减少", "太", "不够", "不满意", "修改", "调整", "加强", "弱化", "克制", "问题")
    markers = positive_markers if positive else revision_markers
    lines = []
    for raw in re.split(r"[\n。；;]+", text):
        line = raw.strip(" -\t\r")
        if not line:
            continue
        if any(marker in line for marker in markers):
            lines.append(_clip(line, 240))
    return lines[:20]


def _keywords_from_feedback(line: str) -> list[str]:
    stop = {"这个", "当前", "可以", "需要", "作为", "最终", "项目", "版本", "一点", "一些", "更加", "进行"}
    words = re.findall(r"[\u4e00-\u9fff]{2,8}|[A-Za-z][A-Za-z0-9+-]{2,}", line)
    return [word for word in words if word not in stop][:30]


def _read_text(path: Path) -> str:
    if not path.exists() or not path.is_file():
        return ""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _load_structured_project_review(project_root: Path, state: dict[str, Any]) -> dict[str, Any]:
    final_review = state.get("final_review", {}) if isinstance(state.get("final_review"), dict) else {}
    structured = final_review.get("structured", {}) if isinstance(final_review.get("structured"), dict) else {}
    path = project_root / "06_final" / "project_review.json"
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                structured = data
        except Exception:
            pass
    if not isinstance(structured, dict):
        return {}
    cleaned = dict(structured)
    for key in ("final_choice_reason", "rejected_reason", "suno_prompt_effectiveness", "keep_next_time", "avoid_next_time", "notes"):
        cleaned[key] = _clip(_redact_sensitive(str(cleaned.get(key) or "")), 1200)
    ratings = cleaned.get("ratings", {}) if isinstance(cleaned.get("ratings"), dict) else {}
    cleaned["ratings"] = {str(key): value for key, value in ratings.items()}
    return cleaned


def _redact_sensitive(text: str) -> str:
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


def _clip(text: str, limit: int) -> str:
    text = str(text or "").strip()
    return text if len(text) <= limit else text[:limit].rstrip() + "..."


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")
