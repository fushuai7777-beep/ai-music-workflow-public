from __future__ import annotations

from typing import Any


def score_lyrics(text: str, criteria: list[str], context: str = "") -> dict[str, Any]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    has_sections = sum(1 for token in ["Verse", "Chorus", "Bridge", "主歌", "副歌", "桥段"] if token in text)
    hook_bonus = 1 if any("副歌" in line or "Chorus" in line for line in lines) else 0
    natural_bonus = 1 if not any(word in text for word in ["仿佛", "命运", "星辰大海", "时光长河"]) else 0
    base = min(7, max(4, len(lines) // 4))
    scores = {}
    alignment = _theme_alignment(context, text)
    for index, criterion in enumerate(criteria):
        modifier = (index % 3) + has_sections + hook_bonus + natural_bonus
        value = min(10, base + modifier)
        if "主题" in criterion or "贴合" in criterion:
            value = min(value, alignment["score"])
        scores[criterion] = value
    total = round(sum(scores.values()) / max(1, len(scores)), 2)
    if not alignment["eligible"]:
        total = min(total, alignment["score"])
    return {"scores": scores, "total": total, "alignment": alignment}


def score_song(item: dict[str, Any], criteria: list[str]) -> dict[str, Any]:
    text = " ".join(str(v) for v in item.values())
    base = 7
    if any(word in text.lower() for word in ["favorite", "best", "selected", "抓耳", "清晰"]):
        base += 1
    scores = {criterion: min(10, base + (idx % 2)) for idx, criterion in enumerate(criteria)}
    total = round(sum(scores.values()) / max(1, len(scores)), 2)
    return {"scores": scores, "total": total}


def _theme_alignment(context: str, text: str) -> dict[str, Any]:
    if not context:
        return {"eligible": True, "score": 10, "required_hits": [], "off_topic_hits": []}
    ip_specific_terms = [
        "十轮",
        "赌局",
        "霍雨浩",
        "史莱克",
        "圣灵教",
        "日月帝国",
        "斗罗",
        "马小桃",
        "橘子",
        "晨露刀",
        "冰熊王",
    ]
    battle_terms = [
        "战斗",
        "热血",
        "破局",
        "反击",
        "孤勇",
        "压迫",
        "战旗",
        "万军",
        "锋芒",
        "寒光",
        "逆转",
        "无双",
        "出击",
        "冲破",
        "战鼓",
        "敌人",
        "风暴",
        "防线",
        "燃烧",
        "信念",
        "觉醒",
        "勇敢",
        "能量",
        "电影感",
        "并肩",
        "长夜",
        "黑夜",
        "光芒",
        "烈火",
        "威胁",
        "战场",
        "不屈",
        "退路",
        "勋章",
        "硝烟",
        "倒数",
        "守住",
        "冲锋",
    ]
    strict_ip = any(word in context for word in ip_specific_terms)
    trigger_hits = _unique_hits(ip_specific_terms + battle_terms, context)
    if len(trigger_hits) < 2:
        return {"eligible": True, "score": 10, "required_hits": [], "off_topic_hits": []}
    required_hits = _unique_hits((ip_specific_terms if strict_ip else []) + battle_terms, text)
    ip_hits = _unique_hits(ip_specific_terms, text)
    off_topic_hits = [
        word
        for word in ["失恋", "地铁", "直播", "咖啡", "闹钟", "沙发", "别放手", "问候", "连麦", "循环"]
        if word in text and word not in context
    ]
    score = 10
    if strict_ip:
        if len(required_hits) < 4 or not ip_hits:
            score = 4
        elif len(required_hits) < 6:
            score = 7
    else:
        if len(required_hits) < 3:
            score = 4
        elif len(required_hits) < 5:
            score = 7
    if off_topic_hits:
        score = min(score, 5)
    eligible = score >= 7
    return {
        "eligible": eligible,
        "score": score,
        "required_hits": required_hits,
        "off_topic_hits": off_topic_hits,
        "mode": "ip_strict" if strict_ip else "generic_battle",
    }


def _unique_hits(words: list[str], text: str) -> list[str]:
    return [word for word in dict.fromkeys(words) if word and word in text]
