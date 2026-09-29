from __future__ import annotations

import csv
import importlib.util
import json
import math
import shutil
import subprocess
import sys
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .producer_profile import library_root


AUDIO_SUFFIXES = {".wav", ".mp3", ".m4a", ".flac", ".aac", ".ogg"}
MIX_MARKERS = ("mix", "master", "demo", "full", "final", "整曲", "母带", "全曲", "成品")
ROLE_ALIASES = {
    "vocals": ("vocal", "vocals", "leadvox", "lead_vocal", "voice", "人声", "主唱", "唱"),
    "backing_vocals": ("backing", "backing_vocal", "harmony", "choir", "和声", "合唱", "叠唱"),
    "drums": ("drum", "drums", "beat", "kick", "snare", "perc", "鼓", "鼓组", "打击", "军鼓", "底鼓"),
    "bass": ("bass", "sub", "低频", "贝斯", "低音"),
    "guitar": ("guitar", "gt", "吉他", "电吉他", "木吉他"),
    "piano": ("piano", "keys", "keyboard", "钢琴", "键盘"),
    "synth": ("synth", "pad", "lead", "arp", "合成器", "铺底", "音色"),
    "strings": ("string", "strings", "violin", "cello", "弦乐", "小提琴", "大提琴"),
    "fx": ("fx", "sfx", "riser", "impact", "noise", "效果", "音效", "转场"),
    "instrumental": ("instrumental", "inst", "伴奏"),
}
DEFAULT_SEGMENT_LABELS = ["Intro", "Verse", "Pre-Chorus", "Chorus", "Bridge", "Outro"]
OPTIONAL_AUDIO_TOOLS = {
    "numpy": {"module": "numpy", "purpose": "基础 WAV 特征计算"},
    "librosa": {"module": "librosa", "purpose": "MP3/M4A/FLAC 解码与高级音乐特征"},
    "soundfile": {"module": "soundfile", "purpose": "常见音频格式读取"},
    "essentia": {"module": "essentia", "purpose": "genre/mood/embedding 等模型化音乐标签"},
    "basic_pitch": {"module": "basic_pitch", "purpose": "旋律、音高、MIDI 线索提取"},
    "demucs": {"module": "demucs", "command": "demucs", "purpose": "无现成分轨时的可选兜底分轨"},
}
AUDIO_TOOL_PACKAGE_GROUPS = {
    "recommended": ["librosa", "soundfile"],
    "deep": ["basic-pitch", "demucs"],
    "optional": ["essentia"],
    "all": ["librosa", "soundfile", "basic-pitch", "demucs", "essentia"],
}


@dataclass
class AudioData:
    samples: Any
    sample_rate: int
    channels: int
    duration: float
    loader: str


def analyze_producer_audio_library(workspace: Path, deep: bool = False) -> dict[str, Any]:
    root = library_root(workspace)
    root.mkdir(parents=True, exist_ok=True)
    projects_root = root / "completed_projects"
    projects_root.mkdir(parents=True, exist_ok=True)
    analyses: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    for project_dir in sorted(path for path in projects_root.iterdir() if path.is_dir()):
        audio_files = _collect_project_audio_files(project_dir)
        if not audio_files:
            continue
        try:
            analysis = analyze_project_audio(project_dir, audio_files, deep=deep)
            analyses.append(analysis)
        except Exception as exc:
            skipped.append({"project": project_dir.name, "error": f"{type(exc).__name__}: {exc}"})
    profile = build_audio_style_profile(analyses, skipped)
    profile_path = root / "audio_style_profile.md"
    profile_path.write_text(profile, encoding="utf-8")
    tools = audio_tool_status()
    return {
        "status": "analyzed",
        "library": str(root),
        "project_count": len(analyses),
        "skipped": skipped,
        "profile": str(profile_path),
        "deep": deep,
        "tools": tools,
    }


def refresh_producer_style_profile(workspace: Path) -> dict[str, Any]:
    root = library_root(workspace)
    audio_profile = root / "audio_style_profile.md"
    learning_profile = root / "learning_profile.md"
    text_parts = []
    if learning_profile.exists():
        text_parts.append(learning_profile.read_text(encoding="utf-8", errors="replace"))
    if audio_profile.exists():
        text_parts.append(audio_profile.read_text(encoding="utf-8", errors="replace"))
    final_path = root / "producer_style_profile.md"
    if text_parts:
        content = "# 制作人综合风格画像\n\n" + "\n\n".join(text_parts)
    else:
        content = "# 制作人综合风格画像\n\n当前还没有音频分析结果。请先运行 analyze-producer-audio，或在资料库中补充文本风格资料。"
    final_path.write_text(content, encoding="utf-8")
    return {
        "status": "refreshed",
        "profile": str(final_path),
        "has_audio_profile": audio_profile.exists(),
        "has_learning_profile": learning_profile.exists(),
    }


def analyze_project_audio(project_dir: Path, audio_files: list[Path], deep: bool = False) -> dict[str, Any]:
    roles = {str(path): infer_audio_role(path) for path in audio_files}
    mix_file = _pick_mix_file(audio_files, roles)
    stems = [path for path in audio_files if path != mix_file]
    mix_analysis: dict[str, Any] | None = None
    skipped: list[dict[str, str]] = []
    if mix_file:
        mix_analysis, error = _analyze_audio_file(mix_file)
        if error:
            skipped.append({"file": str(mix_file.relative_to(project_dir)), "error": error})
    stem_analyses = []
    for stem in stems:
        analysis, error = _analyze_audio_file(stem)
        if error:
            skipped.append({"file": str(stem.relative_to(project_dir)), "error": error})
            continue
        analysis["role"] = roles[str(stem)]
        stem_analyses.append(analysis)
    if mix_analysis is None and not stem_analyses:
        raise RuntimeError("; ".join(f"{item['file']}: {item['error']}" for item in skipped) or "没有可分析的音频")
    if mix_analysis is None and stem_analyses:
        mix_analysis = _combine_stems_as_mix(stem_analyses)
    if mix_analysis is None:
        mix_analysis = {"segments": [], "global": {}, "file": str(mix_file) if mix_file else ""}
    segments = _segment_map(mix_analysis, stem_analyses)
    balance = _instrument_balance(segments, stem_analyses)
    report = {
        "project": project_dir.name,
        "source_dir": str(project_dir),
        "mix_file": str(mix_file.relative_to(project_dir)) if mix_file else "",
        "deep_requested": deep,
        "deep_status": _deep_status(deep, stem_analyses),
        "tool_status": audio_tool_status(),
        "global": mix_analysis.get("global", {}),
        "segments": segments,
        "instrument_balance": balance,
        "stems": stem_analyses,
        "skipped": skipped,
        "suno_summary": _suno_summary(mix_analysis.get("global", {}), balance),
    }
    _write_project_outputs(project_dir, report)
    return report


def audio_tool_status() -> dict[str, Any]:
    tools = {}
    for name, meta in OPTIONAL_AUDIO_TOOLS.items():
        module_name = str(meta["module"])
        command_name = str(meta.get("command") or "")
        tools[name] = {
            "installed": importlib.util.find_spec(module_name) is not None,
            "command_available": bool(command_name and shutil.which(command_name)),
            "purpose": meta["purpose"],
        }
    ready_for_common_audio = bool(tools["librosa"]["installed"] or tools["soundfile"]["installed"])
    ready_for_deep = bool(tools["demucs"]["installed"] or tools["demucs"]["command_available"])
    capability_tiers = [
        {
            "key": "wav_basic",
            "label": "WAV 基础分析",
            "ready": bool(tools["numpy"]["installed"]),
            "requires": ["numpy", "wave"],
            "unlocks": ["WAV 时长", "RMS 响度", "动态范围", "频谱亮度", "粗段落结构", "分轨能量占比"],
        },
        {
            "key": "mp3_m4a_flac",
            "label": "MP3/M4A/FLAC 读取",
            "ready": ready_for_common_audio,
            "requires": ["librosa", "soundfile"],
            "unlocks": ["常见格式解码", "BPM/节奏", "chroma", "MFCC", "spectral contrast", "tempogram"],
        },
        {
            "key": "melody_midi",
            "label": "旋律 / MIDI 线索",
            "ready": bool(tools["basic_pitch"]["installed"]),
            "requires": ["basic-pitch"],
            "unlocks": ["主旋律音高范围", "入唱或主奏密度", "MIDI 草图", "旋律重复关系"],
        },
        {
            "key": "mood_tags",
            "label": "情绪 / 曲风标签",
            "ready": bool(tools["essentia"]["installed"]),
            "requires": ["essentia"],
            "unlocks": ["genre", "mood", "voice/instrumental", "embedding 标签摘要"],
        },
        {
            "key": "source_separation",
            "label": "无分轨兜底分离",
            "ready": ready_for_deep,
            "requires": ["demucs"],
            "unlocks": ["vocals/drums/bass/other 兜底分离", "无现成分轨时的乐器层次估计"],
        },
    ]
    install_plan = {
        "recommended_packages": ["librosa", "soundfile"],
        "deep_packages": ["basic-pitch", "demucs"],
        "optional_packages": ["essentia"],
        "recommended_command": "python -m pip install librosa soundfile",
        "deep_command": "python -m pip install basic-pitch demucs",
        "optional_command": "python -m pip install essentia",
        "app_deps_hint": "如需安装到本项目本地依赖目录，可使用 python -m pip install --target .app_deps <package>。",
        "safety": "只在本机安装音频分析库；检查和分析不会上传音频，不会读取或输出 API Key、App Secret、资源 ID、Endpoint ID。",
        "next_step": "先安装 librosa + soundfile 解锁 MP3/M4A/FLAC；确认稳定后再按需安装 basic-pitch、demucs、essentia。",
    }
    return {
        "tools": tools,
        "ready_for_wav": bool(tools["numpy"]["installed"]),
        "ready_for_common_audio": ready_for_common_audio,
        "ready_for_deep_separation": ready_for_deep,
        "capability_tiers": capability_tiers,
        "install_plan": install_plan,
        "notes": [
            "WAV 基础分析依赖 numpy + 标准库 wave。",
            "MP3/M4A/FLAC 建议安装 librosa 和 soundfile。",
            "无现成分轨时，--deep 需要 Demucs；当前实现会先检测能力，不会静默伪造分轨。",
            "Essentia 与 Basic Pitch 已纳入能力检测，后续可在安装后接入更细 genre/mood/MIDI 特征。",
        ],
    }


def install_audio_tools(workspace: Path, group: str = "recommended") -> dict[str, Any]:
    selected_group = (group or "recommended").strip().lower()
    if selected_group not in AUDIO_TOOL_PACKAGE_GROUPS:
        raise ValueError(f"unknown audio tool group: {group}")
    packages = AUDIO_TOOL_PACKAGE_GROUPS[selected_group]
    target = workspace / ".app_deps"
    target.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, "-m", "pip", "install", "--target", str(target), *packages]
    completed = subprocess.run(command, capture_output=True, text=True)
    if completed.returncode != 0:
        raise RuntimeError((completed.stderr or completed.stdout or "audio tool installation failed").strip())
    return {
        "status": "installed",
        "group": selected_group,
        "packages": packages,
        "target": str(target),
        "command": command,
        "local_only": True,
        "safety": "安装目录限定在本项目 .app_deps；不会上传音频，不会读取或写入 API Key、App Secret、资源 ID、Endpoint ID。",
        "stdout_tail": (completed.stdout or "")[-2000:],
    }


def _deep_status(deep: bool, stem_analyses: list[dict[str, Any]]) -> str:
    if not deep:
        return "not_requested"
    if stem_analyses:
        return "skipped_existing_stems_preferred"
    tools = audio_tool_status()
    if tools.get("ready_for_deep_separation"):
        return "demucs_available_manual_run_not_started"
    return "demucs_unavailable"


def infer_audio_role(path: Path) -> str:
    name = path.stem.lower().replace(" ", "_").replace("-", "_")
    for role, aliases in ROLE_ALIASES.items():
        if any(alias.lower() in name for alias in aliases):
            return role
    if any(marker in name for marker in MIX_MARKERS):
        return "mix"
    return "unknown"


def build_audio_style_profile(analyses: list[dict[str, Any]], skipped: list[dict[str, str]] | None = None) -> str:
    skipped = skipped or []
    if not analyses:
        lines = ["# 制作人音频风格画像", "", "当前没有可分析的音频文件。"]
        if skipped:
            lines.extend(["", "## 跳过记录"])
            lines.extend(f"- {item}" for item in skipped)
        return "\n".join(lines)
    bpms = [_number(item.get("global", {}).get("tempo_bpm")) for item in analyses]
    bpms = [item for item in bpms if item > 0]
    brightness = [_number(item.get("global", {}).get("spectral_centroid_mean")) for item in analyses]
    brightness = [item for item in brightness if item > 0]
    role_totals: dict[str, list[float]] = {}
    segment_templates: list[str] = []
    for analysis in analyses:
        for row in analysis.get("instrument_balance", []):
            for role, value in row.get("roles", {}).items():
                role_totals.setdefault(role, []).append(float(value))
        labels = [segment.get("label") for segment in analysis.get("segments", []) if segment.get("label")]
        if labels:
            segment_templates.append(" -> ".join(labels))
    role_summary = {
        role: round(sum(values) / max(1, len(values)), 4)
        for role, values in sorted(role_totals.items())
    }
    lines = [
        "# 制作人音频风格画像",
        "",
        f"- 已分析作品数：{len(analyses)}",
        f"- 常见 BPM：{_range_text(bpms, 'BPM')}",
        f"- 常见明亮度：{_range_text(brightness, 'spectral centroid')}",
        f"- 常见乐器能量占比：{json.dumps(role_summary, ensure_ascii=False)}",
        f"- 常见段落模板：{'; '.join(segment_templates[:5]) or '暂无'}",
        "",
        "## Suno 可用总结",
    ]
    for analysis in analyses:
        summary = analysis.get("suno_summary", {})
        lines.append(
            f"- {analysis.get('project')}: BPM {summary.get('bpm_range', 'unknown')}；"
            f"主导声部 {', '.join(summary.get('dominant_roles', [])) or 'unknown'}；"
            f"段落 {summary.get('structure_template', 'unknown')}"
        )
    if skipped:
        lines.extend(["", "## 跳过记录"])
        lines.extend(f"- {item}" for item in skipped)
    return "\n".join(lines)


def _collect_project_audio_files(project_dir: Path) -> list[Path]:
    candidates: list[Path] = []
    for subdir_name in ("audio", "stems"):
        subdir = project_dir / subdir_name
        if subdir.exists():
            candidates.extend(path for path in subdir.rglob("*") if path.is_file() and path.suffix.lower() in AUDIO_SUFFIXES)
    return sorted(set(candidates))


def _pick_mix_file(audio_files: list[Path], roles: dict[str, str]) -> Path | None:
    for path in audio_files:
        if roles[str(path)] == "mix":
            return path
    audio_dir_files = [path for path in audio_files if path.parent.name.lower() == "audio"]
    if audio_dir_files:
        return audio_dir_files[0]
    return audio_files[0] if audio_files else None


def _analyze_audio_file(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    try:
        data = _load_audio(path)
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"
    samples = data.samples
    sr = data.sample_rate
    frame = max(512, int(sr * 0.05))
    hop = max(256, frame // 2)
    rms = _frame_rms(samples, frame, hop)
    zcr = _frame_zcr(samples, frame, hop)
    centroid = _frame_spectral_centroid(samples, sr, frame, hop)
    onset = _onset_envelope(rms, zcr, centroid)
    tempo = _estimate_tempo(onset, sr, hop)
    segments = _estimate_segments(rms, centroid, tempo, sr, hop, data.duration)
    global_features = {
        "duration_sec": round(data.duration, 3),
        "sample_rate": sr,
        "channels": data.channels,
        "loader": data.loader,
        "tempo_bpm": tempo,
        "beat_stability": _beat_stability(onset),
        "rms_mean": _mean(rms),
        "rms_peak": _max(rms),
        "dynamic_range": round(_percentile(rms, 95) - _percentile(rms, 10), 6),
        "lufs_proxy": _lufs_proxy(samples),
        "zero_crossing_rate_mean": _mean(zcr),
        "spectral_centroid_mean": _mean(centroid),
        "brightness": _brightness_label(_mean(centroid)),
        "warmth_proxy": round(1.0 / (1.0 + max(0.0, _mean(centroid)) / 2500.0), 4),
        "low_frequency_ratio": _low_frequency_ratio(samples, sr),
        "roughness_proxy": round(_mean(zcr) * _mean(centroid) / 1000.0, 6),
        "possible_key": _estimate_key(samples, sr),
        "onset_density_per_sec": round(sum(1 for value in onset if value > _percentile(onset, 75)) / max(1.0, data.duration), 4),
        "melody_pitch_range_hz": _pitch_range(samples, sr),
    }
    return {
        "file": str(path),
        "role": infer_audio_role(path),
        "global": global_features,
        "segments": segments,
        "activity": _activity_summary(rms, sr, hop),
    }, None


def _load_audio(path: Path) -> AudioData:
    if path.suffix.lower() == ".wav":
        return _load_wav(path)
    try:
        import librosa  # type: ignore[import-not-found]

        samples, sr = librosa.load(str(path), sr=None, mono=True)
        return AudioData(samples=_as_float_array(samples), sample_rate=int(sr), channels=1, duration=float(len(samples) / sr), loader="librosa")
    except ImportError as exc:
        raise RuntimeError(f"当前未安装音频解码库，暂只能直接分析 WAV；请安装 librosa/soundfile 后再分析 {path.suffix}") from exc


def _load_wav(path: Path) -> AudioData:
    import numpy as np

    with wave.open(str(path), "rb") as handle:
        channels = handle.getnchannels()
        sample_rate = handle.getframerate()
        frames = handle.getnframes()
        sample_width = handle.getsampwidth()
        raw = handle.readframes(frames)
    dtype_map = {1: np.uint8, 2: np.int16, 4: np.int32}
    if sample_width not in dtype_map:
        raise RuntimeError(f"不支持的 WAV 位深：{sample_width * 8}bit")
    data = np.frombuffer(raw, dtype=dtype_map[sample_width]).astype("float32")
    if sample_width == 1:
        data = (data - 128.0) / 128.0
    else:
        data = data / float(2 ** (sample_width * 8 - 1))
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return AudioData(samples=data, sample_rate=sample_rate, channels=channels, duration=frames / sample_rate, loader="wave")


def _as_float_array(value: Any) -> Any:
    import numpy as np

    return np.asarray(value, dtype="float32")


def _frame_rms(samples: Any, frame: int, hop: int) -> list[float]:
    import numpy as np

    if len(samples) < frame:
        return [float(np.sqrt(np.mean(samples * samples)))] if len(samples) else [0.0]
    return [float(np.sqrt(np.mean(samples[i : i + frame] ** 2))) for i in range(0, len(samples) - frame + 1, hop)]


def _frame_zcr(samples: Any, frame: int, hop: int) -> list[float]:
    import numpy as np

    values = []
    for i in range(0, max(1, len(samples) - frame + 1), hop):
        chunk = samples[i : i + frame]
        if len(chunk) < 2:
            values.append(0.0)
        else:
            values.append(float(np.mean(np.abs(np.diff(np.signbit(chunk))))))
    return values or [0.0]


def _frame_spectral_centroid(samples: Any, sr: int, frame: int, hop: int) -> list[float]:
    import numpy as np

    values = []
    freqs = np.fft.rfftfreq(frame, d=1.0 / sr)
    window = np.hanning(frame)
    for i in range(0, max(1, len(samples) - frame + 1), hop):
        chunk = samples[i : i + frame]
        if len(chunk) < frame:
            chunk = np.pad(chunk, (0, frame - len(chunk)))
        magnitude = np.abs(np.fft.rfft(chunk * window))
        total = float(np.sum(magnitude))
        values.append(float(np.sum(freqs * magnitude) / total) if total else 0.0)
    return values or [0.0]


def _onset_envelope(rms: list[float], zcr: list[float], centroid: list[float]) -> list[float]:
    length = min(len(rms), len(zcr), len(centroid))
    if length <= 1:
        return [0.0]
    onset = []
    for i in range(1, length):
        onset.append(max(0.0, rms[i] - rms[i - 1]) + max(0.0, zcr[i] - zcr[i - 1]) + max(0.0, centroid[i] - centroid[i - 1]) / 5000.0)
    return onset or [0.0]


def _estimate_tempo(onset: list[float], sr: int, hop: int) -> float:
    import numpy as np

    if len(onset) < 8 or max(onset) <= 0:
        return 0.0
    values = np.asarray(onset, dtype="float32")
    values = values - np.mean(values)
    corr = np.correlate(values, values, mode="full")[len(values) - 1 :]
    min_bpm, max_bpm = 60, 190
    min_lag = max(1, int((60.0 / max_bpm) * sr / hop))
    max_lag = min(len(corr) - 1, int((60.0 / min_bpm) * sr / hop))
    if max_lag <= min_lag:
        return 0.0
    lag = int(np.argmax(corr[min_lag:max_lag]) + min_lag)
    return round(float(60.0 * sr / (hop * lag)), 2) if lag else 0.0


def _estimate_segments(rms: list[float], centroid: list[float], tempo: float, sr: int, hop: int, duration: float) -> list[dict[str, Any]]:
    if duration <= 0:
        return []
    target_segments = max(2, min(8, int(duration // 25) + 2))
    if duration < 20:
        target_segments = 2
    boundaries = [0.0]
    for index in range(1, target_segments):
        boundaries.append(round(duration * index / target_segments, 3))
    boundaries.append(round(duration, 3))
    segments = []
    for index in range(len(boundaries) - 1):
        start = boundaries[index]
        end = boundaries[index + 1]
        start_frame = int(start * sr / hop)
        end_frame = max(start_frame + 1, int(end * sr / hop))
        label = _segment_label(index, len(boundaries) - 1)
        seg_rms = rms[start_frame:end_frame] or [0.0]
        seg_centroid = centroid[start_frame:end_frame] or [0.0]
        segments.append(
            {
                "index": index + 1,
                "label": label,
                "start_sec": start,
                "end_sec": end,
                "confidence": 0.42,
                "energy_mean": _mean(seg_rms),
                "energy_change": round((seg_rms[-1] - seg_rms[0]) if len(seg_rms) > 1 else 0.0, 6),
                "spectral_centroid_mean": _mean(seg_centroid),
                "arrangement_note": _arrangement_note(_mean(seg_rms), _mean(seg_centroid), tempo),
            }
        )
    return segments


def _segment_label(index: int, total: int) -> str:
    if total <= len(DEFAULT_SEGMENT_LABELS):
        return DEFAULT_SEGMENT_LABELS[index]
    if index == 0:
        return "Intro"
    if index == total - 1:
        return "Outro"
    if index == total // 2:
        return "Chorus"
    return f"Section {index + 1}"


def _segment_map(mix_analysis: dict[str, Any], stems: list[dict[str, Any]]) -> list[dict[str, Any]]:
    segments = [dict(segment) for segment in mix_analysis.get("segments", [])]
    for segment in segments:
        active_roles = []
        for stem in stems:
            if _role_energy_in_segment(stem, segment) > 0.02:
                active_roles.append(stem.get("role", "unknown"))
        segment["active_roles"] = sorted(set(active_roles))
        segment["dominant_role"] = active_roles[0] if active_roles else "mix"
    return segments


def _instrument_balance(segments: list[dict[str, Any]], stems: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for segment in segments:
        role_values: dict[str, float] = {}
        total = 0.0
        for stem in stems:
            role = str(stem.get("role") or "unknown")
            value = _role_energy_in_segment(stem, segment)
            role_values[role] = role_values.get(role, 0.0) + value
            total += value
        normalized = {role: round(value / total, 4) if total else 0.0 for role, value in sorted(role_values.items())}
        rows.append(
            {
                "segment": segment.get("label", ""),
                "start_sec": segment.get("start_sec", 0),
                "end_sec": segment.get("end_sec", 0),
                "roles": normalized,
            }
        )
    return rows


def _role_energy_in_segment(stem: dict[str, Any], segment: dict[str, Any]) -> float:
    duration = _number(stem.get("global", {}).get("duration_sec"))
    if duration <= 0:
        return 0.0
    start = _number(segment.get("start_sec"))
    end = _number(segment.get("end_sec"))
    activity = stem.get("activity", {})
    active_ranges = activity.get("active_ranges", [])
    base = _number(stem.get("global", {}).get("rms_mean"))
    if not active_ranges:
        return base
    overlap = 0.0
    for item in active_ranges:
        overlap += max(0.0, min(end, _number(item.get("end_sec"))) - max(start, _number(item.get("start_sec"))))
    coverage = overlap / max(0.001, end - start)
    return base * coverage


def _write_project_outputs(project_dir: Path, report: dict[str, Any]) -> None:
    analysis_dir = project_dir / "analysis"
    analysis_dir.mkdir(parents=True, exist_ok=True)
    (analysis_dir / "audio_analysis.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (analysis_dir / "segment_map.json").write_text(json.dumps(report.get("segments", []), ensure_ascii=False, indent=2), encoding="utf-8")
    with (analysis_dir / "instrument_balance.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        roles = sorted({role for row in report.get("instrument_balance", []) for role in row.get("roles", {})})
        writer = csv.DictWriter(handle, fieldnames=["segment", "start_sec", "end_sec", *roles])
        writer.writeheader()
        for row in report.get("instrument_balance", []):
            writer.writerow({"segment": row["segment"], "start_sec": row["start_sec"], "end_sec": row["end_sec"], **row.get("roles", {})})
    (analysis_dir / "audio_analysis.md").write_text(_markdown_report(report), encoding="utf-8")


def _markdown_report(report: dict[str, Any]) -> str:
    lines = [
        f"# {report.get('project')} 音频风格分析",
        "",
        f"- 深度分析状态: {report.get('deep_status', 'unknown')}",
        f"- Mix 文件: {report.get('mix_file') or '无'}",
        "",
        "## 全局特征",
    ]
    for key, value in report.get("global", {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 段落结构"])
    for segment in report.get("segments", []):
        lines.append(
            f"- {segment.get('label')} {segment.get('start_sec')}s-{segment.get('end_sec')}s："
            f"energy={segment.get('energy_mean')}；roles={', '.join(segment.get('active_roles', [])) or 'none'}"
        )
    lines.extend(["", "## Suno 可用总结", json.dumps(report.get("suno_summary", {}), ensure_ascii=False, indent=2)])
    tool_status = report.get("tool_status", {})
    if tool_status:
        lines.extend(["", "## 分析工具状态"])
        tools = tool_status.get("tools", {})
        for name, info in tools.items():
            lines.append(
                f"- {name}: installed={info.get('installed')}, command_available={info.get('command_available')}, purpose={info.get('purpose')}"
            )
    return "\n".join(lines)


def _combine_stems_as_mix(stems: list[dict[str, Any]]) -> dict[str, Any]:
    longest = max(stems, key=lambda item: _number(item.get("global", {}).get("duration_sec")))
    return {"global": dict(longest.get("global", {})), "segments": list(longest.get("segments", [])), "file": "combined_stems_proxy"}


def _suno_summary(global_features: dict[str, Any], balance: list[dict[str, Any]]) -> dict[str, Any]:
    tempo = _number(global_features.get("tempo_bpm"))
    roles: dict[str, float] = {}
    labels = []
    for row in balance:
        labels.append(str(row.get("segment", "")))
        for role, value in row.get("roles", {}).items():
            roles[role] = roles.get(role, 0.0) + float(value)
    dominant = [role for role, _value in sorted(roles.items(), key=lambda item: item[1], reverse=True)[:4]]
    return {
        "bpm_range": f"{max(0, round(tempo - 4))}-{round(tempo + 4)}" if tempo else "unknown",
        "dominant_roles": dominant,
        "structure_template": " -> ".join(label for label in labels if label),
        "mix_tendency": {
            "brightness": global_features.get("brightness", "unknown"),
            "low_frequency_ratio": global_features.get("low_frequency_ratio", 0),
            "dynamic_range": global_features.get("dynamic_range", 0),
        },
    }


def _activity_summary(rms: list[float], sr: int, hop: int) -> dict[str, Any]:
    threshold = max(_percentile(rms, 60), _mean(rms) * 0.5)
    ranges = []
    start = None
    for index, value in enumerate(rms):
        active = value >= threshold and value > 0.001
        time = index * hop / sr
        if active and start is None:
            start = time
        if not active and start is not None:
            ranges.append({"start_sec": round(start, 3), "end_sec": round(time, 3)})
            start = None
    if start is not None:
        ranges.append({"start_sec": round(start, 3), "end_sec": round(len(rms) * hop / sr, 3)})
    return {"active_threshold": round(threshold, 6), "active_ranges": ranges[:20], "active_density": round(len([v for v in rms if v >= threshold]) / max(1, len(rms)), 4)}


def _beat_stability(onset: list[float]) -> float:
    if not onset or max(onset) <= 0:
        return 0.0
    return round(1.0 - min(1.0, _std(onset) / (abs(_mean(onset)) + 1e-6)), 4)


def _lufs_proxy(samples: Any) -> float:
    import numpy as np

    rms = float(np.sqrt(np.mean(samples * samples))) if len(samples) else 0.0
    return round(20.0 * math.log10(max(rms, 1e-9)), 3)


def _low_frequency_ratio(samples: Any, sr: int) -> float:
    import numpy as np

    if len(samples) < 256:
        return 0.0
    frame = min(8192, max(256, 2 ** int(math.log2(len(samples)))))
    chunk = samples[:frame]
    spectrum = np.abs(np.fft.rfft(chunk * np.hanning(len(chunk))))
    freqs = np.fft.rfftfreq(len(chunk), d=1.0 / sr)
    total = float(np.sum(spectrum))
    low = float(np.sum(spectrum[freqs <= 160]))
    return round(low / total, 4) if total else 0.0


def _estimate_key(samples: Any, sr: int) -> str:
    import numpy as np

    if len(samples) < 1024:
        return "unknown"
    frame = min(16384, len(samples))
    spectrum = np.abs(np.fft.rfft(samples[:frame] * np.hanning(frame)))
    freqs = np.fft.rfftfreq(frame, d=1.0 / sr)
    chroma = [0.0] * 12
    for freq, magnitude in zip(freqs, spectrum):
        if 40 <= freq <= 5000 and magnitude > 0:
            midi = int(round(69 + 12 * math.log2(freq / 440.0)))
            chroma[midi % 12] += float(magnitude)
    names = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
    index = int(np.argmax(chroma)) if max(chroma) > 0 else -1
    return names[index] if index >= 0 else "unknown"


def _pitch_range(samples: Any, sr: int) -> dict[str, float]:
    import numpy as np

    if len(samples) < 1024:
        return {"min_hz": 0.0, "max_hz": 0.0}
    frame = min(4096, len(samples))
    peaks = []
    for i in range(0, max(1, len(samples) - frame), frame):
        chunk = samples[i : i + frame]
        spectrum = np.abs(np.fft.rfft(chunk * np.hanning(len(chunk))))
        freqs = np.fft.rfftfreq(len(chunk), d=1.0 / sr)
        mask = (freqs >= 80) & (freqs <= 1200)
        if np.any(mask):
            masked = spectrum[mask]
            if float(np.max(masked)) > 0:
                peaks.append(float(freqs[mask][int(np.argmax(masked))]))
    if not peaks:
        return {"min_hz": 0.0, "max_hz": 0.0}
    return {"min_hz": round(min(peaks), 2), "max_hz": round(max(peaks), 2)}


def _arrangement_note(energy: float, centroid: float, tempo: float) -> str:
    density = "dense" if energy > 0.12 else "sparse" if energy < 0.04 else "medium"
    brightness = _brightness_label(centroid)
    pace = "fast_push" if tempo >= 140 else "laidback" if 0 < tempo < 90 else "moderate"
    return f"{density}, {brightness}, {pace}"


def _brightness_label(centroid: float) -> str:
    if centroid <= 0:
        return "unknown"
    if centroid < 1200:
        return "warm/dark"
    if centroid > 2800:
        return "bright"
    return "balanced"


def _number(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _mean(values: list[float]) -> float:
    return round(sum(values) / max(1, len(values)), 6)


def _max(values: list[float]) -> float:
    return round(max(values), 6) if values else 0.0


def _std(values: list[float]) -> float:
    mean = _mean(values)
    return math.sqrt(sum((value - mean) ** 2 for value in values) / max(1, len(values)))


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = int((len(ordered) - 1) * percentile / 100.0)
    return float(ordered[index])


def _range_text(values: list[float], unit: str) -> str:
    if not values:
        return "暂无"
    return f"{round(min(values), 2)}-{round(max(values), 2)} {unit}"
