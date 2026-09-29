from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from typing import Any

from .config import env_or_value


@dataclass
class ModelResult:
    provider: str
    text: str
    raw: dict[str, Any]


class BaseProvider:
    def __init__(self, name: str, config: dict[str, Any]):
        self.name = name
        self.config = config

    def enabled(self) -> bool:
        return bool(self.config.get("enabled")) and bool(env_or_value(str(self.config.get("api_key", ""))))

    def generate(self, prompt: str, purpose: str) -> ModelResult:
        raise NotImplementedError


class OpenAICompatibleProvider(BaseProvider):
    def generate(self, prompt: str, purpose: str) -> ModelResult:
        url = env_or_value(str(self.config["base_url"]))
        api_key = env_or_value(str(self.config["api_key"]))
        if not url:
            raise ValueError(f"{self.name} 已启用但缺少 base_url。")
        payload = {
            "model": env_or_value(str(self.config.get("model", "gpt-4.1"))),
            "messages": [
                {"role": "system", "content": "你是一名资深中文商业音乐创作总监。输出要具体、可唱、少套话。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.8,
        }
        data = _post_json(url, payload, {"Authorization": f"Bearer {api_key}"})
        text = data["choices"][0]["message"]["content"]
        return ModelResult(self.name, text, data)


class GeminiProvider(BaseProvider):
    def generate(self, prompt: str, purpose: str) -> ModelResult:
        api_key = env_or_value(str(self.config["api_key"]))
        model = self.config.get("model", "gemini-1.5-pro")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        data = _post_json(url, payload, {})
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return ModelResult(self.name, text, data)


class ClaudeProvider(BaseProvider):
    def generate(self, prompt: str, purpose: str) -> ModelResult:
        api_key = env_or_value(str(self.config["api_key"]))
        url = "https://api.anthropic.com/v1/messages"
        payload = {
            "model": self.config.get("model", "claude-3-5-sonnet-latest"),
            "max_tokens": 3000,
            "messages": [{"role": "user", "content": prompt}],
        }
        headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01"}
        data = _post_json(url, payload, headers)
        text = "".join(part.get("text", "") for part in data.get("content", []))
        return ModelResult(self.name, text, data)


class MockProvider(BaseProvider):
    def enabled(self) -> bool:
        return True

    def generate(self, prompt: str, purpose: str) -> ModelResult:
        variant = self.config.get("variant", self.name)
        if purpose == "strategy":
            text = _mock_strategy(prompt)
        elif purpose == "polish":
            text = _mock_polish(prompt, variant)
        elif purpose == "suno":
            text = _mock_suno(prompt)
        elif purpose == "assistant":
            text = "已收到你的项目问题。当前处于本地模拟模式，请接入真实模型后获取结合项目资料的详细回答。"
        else:
            text = _mock_lyrics(prompt, variant)
        return ModelResult(self.name, text, {"mock": True, "variant": variant})


def build_providers(config: dict[str, Any]) -> list[BaseProvider]:
    providers: list[BaseProvider] = []
    models = config.get("models", {})
    for name, provider_config in sorted(models.items(), key=lambda item: _provider_order(item[0])):
        if name == "gemini":
            provider = GeminiProvider(name, provider_config)
        elif name == "claude":
            provider = ClaudeProvider(name, provider_config)
        else:
            provider = OpenAICompatibleProvider(name, provider_config)
        if provider.enabled():
            providers.append(provider)
    if not providers and config.get("mock", {}).get("enabled", True):
        providers.extend(
            [
                MockProvider("mock_pop", {"variant": "流行叙事"}),
                MockProvider("mock_hook", {"variant": "短视频钩子"}),
                MockProvider("mock_warm", {"variant": "温暖质感"}),
            ]
        )
    return providers


def _provider_order(name: str) -> int:
    preferred = [
        "deepseek",
        "doubao",
        "qwen",
        "kimi",
        "zhipu",
        "gpt",
        "grok",
        "minimax",
        "baichuan",
        "baidu_ernie",
        "gemini",
        "claude",
        "openai",
        "spark",
    ]
    try:
        return preferred.index(name)
    except ValueError:
        return len(preferred)


DOMESTIC_PROVIDER_NAMES = {
    "deepseek": "DeepSeek",
    "doubao": "豆包 / 火山方舟",
    "kimi": "Kimi / Moonshot",
    "qwen": "通义千问 Qwen",
    "zhipu": "智谱 GLM",
    "minimax": "MiniMax",
    "baichuan": "百川智能",
    "baidu_ernie": "百度文心 / 千帆",
    "spark": "讯飞星火",
}


def _post_json(url: str, payload: dict[str, Any], headers: dict[str, str]) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req_headers = {"Content-Type": "application/json", **headers}
    request = urllib.request.Request(url, data=body, headers=req_headers, method="POST")
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.loads(response.read().decode("utf-8"))


def _mock_strategy(prompt: str) -> str:
    return (
        "创作定位：中文流行商业单曲，旋律清晰，副歌需要一句可重复传播的核心短句。\n\n"
        "歌曲结构：Intro 4小节 / Verse A / Pre-Chorus / Chorus / Verse B / Chorus / Bridge / Final Chorus / Outro。\n\n"
        "情绪曲线：主歌克制叙事，预副歌抬升期待，副歌释放品牌或人物的核心情绪，尾奏保留温暖余韵。\n\n"
        "歌词策略：每段使用具体生活画面，避免空泛宏大词；副歌用短句复现，便于记忆和合唱。\n\n"
        "编曲方向：中速律动，钢琴或吉他建立亲近感，副歌加入鼓组、贝斯和宽阔和声。"
    )


def _mock_lyrics(prompt: str, variant: str) -> str:
    hook = "把今天唱成一束光"
    if "短视频" in variant:
        hook = "这一秒就发亮"
    if "温暖" in variant:
        hook = "你在身旁就是光"
    return f"""标题：《{hook}》

[Verse 1]
街角的灯慢慢亮
杯口还留着一点香
我们把匆忙放一旁
听风经过旧橱窗

[Pre-Chorus]
有些话不用很响
靠近就有了方向

[Chorus]
{hook}
照见我平凡的愿望
{hook}
让心跳跟着节拍摇晃
哪怕世界人来人往
我也记得这份滚烫

[Verse 2]
雨后的路泛着光
笑声落在白衬衫上
每个普通的晚上
都值得被认真收藏

[Bridge]
别急着奔向远方
答案就在手掌

[Final Chorus]
{hook}
唱到夜色都晴朗
{hook}
把明天轻轻点亮"""


def _mock_polish(prompt: str, variant: str) -> str:
    marker = "【去AI味修订】"
    if marker in prompt:
        return prompt.split(marker, 1)[-1].strip()
    return prompt + "\n\n修订说明：已压缩空泛表达，强化画面和副歌复现。"


def _mock_suno(prompt: str) -> str:
    lyrics = _extract_final_lyrics(prompt)
    return f"""【Description 描述框内容】
Chinese warm narrative pop, cozy city morning coffee vibe, soft natural Mandarin female vocal, relaxed intimate singing without belting. Main instrumentation: acoustic guitar light strum, warm piano motif, subtle shaker, soft bass, brushed drums, bright but gentle backing vocals. Tempo 92BPM, clean commercial mix, low saturation warm timbre, everyday healing romance. Strict song layout: Verse1 → Pre-Chorus → Chorus1 → Verse2 → Chorus2 → Bridge → Final Chorus → Outro with soft humming fade. Keep the hook catchy, natural, and easy to sing.

【Tags 标签框直接复制】
Chinese Pop,Mandarin Vocal,Acoustic Guitar,Warm Piano,Coffee Song,Healing Pop,City Morning,Catchy Chorus,Soft Vocal,Narrative Pop,Commercial Pop,Cozy

【Lyrics 歌词框规整排版（分段标注段落，Suno 精准识别段落停顿）】
{lyrics}

【Production Notes 制作建议】
建议先生成4版，优先筛选副歌第一句是否有记忆点、中文咬字是否自然、主歌咖啡和通勤画面是否清楚。若旋律太亢奋，可在 Description 里追加 “more laid-back, less EDM, softer percussion”。"""


def _extract_final_lyrics(prompt: str) -> str:
    marker = "最终歌词："
    if marker in prompt:
        return prompt.split(marker, 1)[-1].strip()
    marker = "歌词："
    if marker in prompt:
        return prompt.split(marker, 1)[-1].strip()
    return """[Verse 1]
街角的灯慢慢亮
杯口还留着一点香
我们把匆忙放一旁
听风经过旧橱窗

[Pre-Chorus]
有些话不用很响
靠近就有了方向

[Chorus 1]
把今天唱成一束光
照见我平凡的愿望
让心跳跟着节拍摇晃
我也记得这份滚烫

[Bridge]
别急着奔向远方
答案就在手掌

[Outro｜soft humming fade]
把明天轻轻点亮"""
