from __future__ import annotations

import json
import http.server
import os
import math
import shutil
import sys
import threading
import tempfile
import unittest
import wave
from unittest.mock import patch
import zipfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from ai_music_workflow import app_server, audio, cli, startup, suno_browser, workflow
from ai_music_workflow.brief_import import parse_brief_document, parse_brief_text
from ai_music_workflow.config import ENCRYPTED_LOCAL_SECRETS_FILENAME, load_config, load_local_secrets, local_secrets_status, save_local_secrets
from ai_music_workflow.documents import write_docx
from ai_music_workflow.feishu import send_review_message
from ai_music_workflow.paths import project_dir
from ai_music_workflow.producer_learning import load_learning_memory
from ai_music_workflow.producer_profile import build_producer_context, library_root
from ai_music_workflow.scoring import score_lyrics
from ai_music_workflow.state import load_state, save_state


class WorkflowTest(unittest.TestCase):
    def setUp(self) -> None:
        self.env_patch = patch.dict(os.environ, {"AI_MUSIC_WORKFLOW_DISABLE_WINDOWS_USER_ENV": "1"})
        self.env_patch.start()
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copy2(Path(__file__).resolve().parents[1] / "config.example.yaml", self.tmp / "config.yaml")

    def tearDown(self) -> None:
        self.env_patch.stop()
        shutil.rmtree(self.tmp)

    def _write_minimal_release_workspace(self) -> None:
        package_dir = self.tmp / "ai_music_workflow"
        package_dir.mkdir(exist_ok=True)
        for filename in ("__main__.py", "pyinstaller_entry.py", "cli.py", "app_server.py", "workflow.py"):
            (package_dir / filename).write_text("# source\n", encoding="utf-8")
        (self.tmp / "config.example.yaml").write_text("models: []\n", encoding="utf-8")
        (self.tmp / "requirements.txt").write_text("fastapi\nuvicorn\n", encoding="utf-8")
        (self.tmp / "start_local_console.cmd").write_text(
            "python -m ai_music_workflow serve-app --host 127.0.0.1 --port 8765\n",
            encoding="utf-8",
        )
        (self.tmp / "README.md").write_text("API Key 和 App Secret 不得随未来 App/安装包一起打包\n", encoding="utf-8")
        (self.tmp / "docs").mkdir(exist_ok=True)
        (self.tmp / "docs" / "DEVELOPMENT.md").write_text("Public Development Guide\n\n## Desktop App Direction\n\n## Release Safety\n", encoding="utf-8")
        (self.tmp / "docs" / "DESKTOP_APP_DECISION.md").write_text("Tauri + PyInstaller\n", encoding="utf-8")
        tauri_dir = self.tmp / "desktop_app_shell" / "src-tauri"
        (tauri_dir / "src").mkdir(parents=True, exist_ok=True)
        (self.tmp / "desktop_app_shell" / "scripts").mkdir(parents=True, exist_ok=True)
        (self.tmp / "desktop_app_shell" / "package.json").write_text('{"private":true}\n', encoding="utf-8")
        (self.tmp / "desktop_app_shell" / "scripts" / "start-backend-dev.ps1").write_text(
            "python -m ai_music_workflow serve-app --host 127.0.0.1 --port 8765 --no-open\n",
            encoding="utf-8",
        )
        (self.tmp / "desktop_app_shell" / "web").mkdir(parents=True, exist_ok=True)
        (self.tmp / "desktop_app_shell" / "web" / "index.html").write_text("<main>starting</main>\n", encoding="utf-8")
        (tauri_dir / "Cargo.toml").write_text("[package]\nname='shell'\nversion='0.1.0'\nedition='2021'\n", encoding="utf-8")
        (tauri_dir / "build.rs").write_text("fn main() {}\n", encoding="utf-8")
        (tauri_dir / "src" / "main.rs").write_text("fn main() {}\n", encoding="utf-8")
        (tauri_dir / "tauri.conf.json").write_text('{"productName":"AI Music Workflow"}\n', encoding="utf-8")
        (tauri_dir / "icons").mkdir(exist_ok=True)
        (tauri_dir / "icons" / "icon.ico").write_bytes(b"ico")
        (self.tmp / ".gitignore").write_text(
            "\n".join(
                [
                    ".ai_music_workflow.secrets.json",
                    ".ai_music_workflow.secrets.enc.json",
                    ".ai_music_workflow_workspace.json",
                    ".ai_music_workflow_model_health.json",
                    ".ai_music_workflow_library_paths.json",
                    "config.yaml",
                    "projects/",
                    "producer_style_library/",
                    "backups/",
                    "chrome_suno_profile/",
                    ".chrome-suno-automation-profile/",
                    ".app_deps/",
                    "desktop_launcher/",
                    "reports/pyinstaller/",
                    "tools/archive/",
                    "docs/INTERNAL_DEVELOPMENT_LOG.md",
                    "docs/2026-07-21-github-release-and-demo-video-plan.md",
                    ".git",
                    ".tmp_*",
                ]
            ),
            encoding="utf-8",
        )
        (self.tmp / ".ai_music_workflow.secrets.json").write_text('{"DEEPSEEK_API_KEY":"sk-test"}', encoding="utf-8")
        (self.tmp / "projects").mkdir(exist_ok=True)
        (self.tmp / "producer_style_library").mkdir(exist_ok=True)
        (self.tmp / "backups").mkdir(exist_ok=True)

        workflow.write_desktop_app_manifest(self.tmp)

    def test_suno_placeholder_silence_url_is_not_audio(self) -> None:
        self.assertEqual(audio.find_audio_url({"audio_url": "https://cdn1.suno.ai/sil-100.mp3"}), "")
        self.assertEqual(audio.find_audio_url({"audio_url": "https://cdn1.suno.ai/sil-001.mp3?x=1"}), "")
        self.assertEqual(
            audio.find_audio_url({"audio_url": "https://cdn1.suno.ai/11111111-1111-4111-8111-111111111111.mp3"}),
            "https://cdn1.suno.ai/11111111-1111-4111-8111-111111111111.mp3",
        )

    def test_suno_browser_collects_clip_api_and_filters_placeholder(self) -> None:
        script = suno_browser._collect_audio_script({"11111111-1111-4111-8111-111111111111"})
        self.assertIn("studio-api-prod.suno.com/api/clip/", script)
        self.assertIn("sil-\\d+\\.mp3", script)
        self.assertIn("suno_browser_clip_api", script)
        self.assertIn("suno_browser_resource_api", script)
        self.assertIn("apiUrls", script)
        self.assertIn("apiFetchStatuses", script)
        self.assertIn("11111111-1111-4111-8111-111111111111", script)

    def test_suno_browser_diagnostic_scripts_cover_buttons_and_network(self) -> None:
        self.assertIn("buttons", suno_browser._button_probe_script())
        self.assertIn("sunoApiUrls", suno_browser._network_probe_script())
        self.assertIn("fields", suno_browser._form_probe_script())
        click_script = suno_browser._click_generate_script()
        self.assertIn("scoreButton", click_script)
        self.assertIn("exact_create_song", click_script)
        self.assertIn("negativePatterns", click_script)

    def test_suno_browser_websocket_dependency_is_declared(self) -> None:
        requirements = (Path.cwd() / "requirements.txt").read_text(encoding="utf-8")

        self.assertIn("websockets", requirements)

    def test_cli_adds_workspace_app_deps_to_python_path(self) -> None:
        deps = self.tmp / ".app_deps"
        deps.mkdir()
        deps_text = str(deps.resolve())
        original = list(sys.path)
        try:
            sys.path = [item for item in sys.path if item != deps_text]

            cli._add_workspace_app_deps(self.tmp)

            self.assertEqual(sys.path[0], deps_text)
        finally:
            sys.path = original

    def test_suno_browser_fill_script_avoids_blind_search_inputs(self) -> None:
        script = suno_browser._fill_script(
            {
                "title": "demo title",
                "lyrics": "[Verse]\nhello",
                "description": "Chinese Rock",
                "tags_text": "Rock",
            }
        )

        self.assertIn("lyrics-textarea", script)
        self.assertIn("titleFieldFound", script)
        self.assertIn("advancedModeSwitch", script)
        self.assertIn("customLyricsSwitch", script)
        self.assertIn("instrumentalSwitch", script)
        self.assertIn("lyricsValueOk", script)
        self.assertIn("descriptionValueOk", script)
        self.assertIn("validationErrors", script)
        self.assertIn("lyrics_field_missing", script)
        self.assertIn("aria-pressed", script)
        self.assertIn("aria-checked", script)
        self.assertIn("advanced", script)
        self.assertIn("custom\\s*lyrics", script)
        self.assertIn("instrumental", script)
        self.assertIn("cleanupCount", script)
        self.assertIn("polish", script)
        self.assertIn("contenteditable", script)
        self.assertIn("execCommand", script)
        self.assertIn("selectNodeContents", script)
        self.assertIn("normalizeForCompare", script)
        self.assertIn("lyrics_duplicate_suspected", script)
        self.assertIn("lyrics_value_too_long", script)
        self.assertIn("richTextboxes", script)
        self.assertIn("richTextboxCount", script)
        self.assertIn("歌词编辑器", script)
        self.assertIn("合作写作提示", script)
        self.assertIn("ask anything", script)
        self.assertNotIn("textareas[0]", script)
        self.assertNotIn("inputs[0]", script)
        self.assertNotIn("inputs[1]", script)

    def test_suno_browser_has_keyboard_retry_for_rich_lyrics_editor(self) -> None:
        source = Path(suno_browser.__file__).read_text(encoding="utf-8")
        focus_script = suno_browser._focus_lyrics_field_script()
        verify_script = suno_browser._verify_fill_script(
            {
                "lyrics": "[Verse]\nhello",
                "description": "Chinese Rock",
            }
        )

        self.assertTrue(suno_browser._needs_keyboard_lyrics_retry({"lyricsDuplicateSuspected": True}))
        self.assertIn("Input.insertText", source)
        self.assertIn("Input.dispatchKeyEvent", source)
        self.assertIn("lyrics_duplicate_suspected", verify_script)
        self.assertIn("lyrics_value_too_long", verify_script)
        self.assertIn("scoreLyricsField", focus_script)

    def test_audio_file_diagnostics_marks_valid_and_tiny_mp3(self) -> None:
        valid = self.tmp / "valid.mp3"
        tiny = self.tmp / "tiny.mp3"
        valid.write_bytes(b"ID3" + b"\0" * 2048)
        tiny.write_bytes(b"ID3")

        valid_check = audio.audio_file_diagnostics(valid)
        tiny_check = audio.audio_file_diagnostics(tiny)

        self.assertTrue(valid_check["ok"])
        self.assertEqual(valid_check["format"], "mp3")
        self.assertFalse(tiny_check["ok"])
        self.assertIn("过小", tiny_check["reason"])

    def test_create_project_rejects_corrupted_brief(self) -> None:
        with self.assertRaisesRegex(ValueError, "疑似乱码"):
            workflow.create_project(self.tmp, "bad_brief", ("?" * 12) + "Suno" + ("?" * 8))

    def test_full_mock_flow(self) -> None:
        root = workflow.create_project(self.tmp, "demo", "为咖啡品牌写一首温暖中文流行歌")
        self.assertRegex(root.name, r"^\d{8}_demo$")
        self.assertTrue((root / "01_brief" / "brief.md").exists())

        strategy = workflow.make_strategy(self.tmp, "demo")
        self.assertTrue(strategy.exists())
        self.assertIn("batches", str(strategy))
        self.assertTrue((root / "04_docs" / "strategy.docx").exists())

        top3 = workflow.write_lyrics(self.tmp, "demo")
        self.assertEqual(len(top3), 3)

        lyrics_doc = workflow.polish_lyrics(self.tmp, "demo")
        self.assertTrue(lyrics_doc.exists())
        self.assertIn("batches", str(lyrics_doc))
        self.assertTrue((root / "04_docs" / "lyrics_candidates.docx").exists())

        review = workflow.send_lyrics_review(self.tmp, "demo", dry_run=True)
        self.assertTrue(review["dry_run"])

        final_doc = workflow.apply_review(self.tmp, "demo")
        self.assertTrue(final_doc.exists())
        self.assertIn("batches", str(final_doc))
        self.assertTrue((root / "04_docs" / "lyrics_final.docx").exists())

        suno_doc = workflow.make_suno_prompt(self.tmp, "demo")
        self.assertTrue(suno_doc.exists())
        self.assertIn("prompt_batches", str(suno_doc))
        self.assertTrue((root / "04_docs" / "suno_prompt_package.docx").exists())
        suno_state = load_state(root)
        package = suno_state["suno"]["prompt_package"]
        self.assertIn("description", package)
        self.assertIn("tags_text", package)
        self.assertIn("lyrics", package)
        self.assertIn("prompt_model", package)
        self.assertIn("Chinese", package["description"])
        self.assertIn(",", package["tags_text"])

        suno_review = workflow.send_suno_review(self.tmp, "demo", dry_run=True)
        self.assertTrue(suno_review["dry_run"])

        generation = workflow.generate_suno(self.tmp, "demo")
        self.assertEqual(generation["status"], "fallback_created")
        state = json.loads((root / "project_state.json").read_text(encoding="utf-8"))
        self.assertEqual(state["stage"], "suno_browser_task_ready")
        self.assertEqual(generation["items"], [])
        self.assertTrue(Path(generation["task_file"]).exists())
        self.assertIn("05_suno", generation["task_file"])
        self.assertIn("batches", generation["task_file"])

        with self.assertRaisesRegex(RuntimeError, "真实 Suno 音频"):
            workflow.rank_suno(self.tmp, "demo")

        state = json.loads((root / "project_state.json").read_text(encoding="utf-8"))
        self.assertEqual(state["stage"], "suno_waiting_for_audio")

    def test_lyrics_review_doc_keeps_compact_metadata_and_selectable_lyrics(self) -> None:
        root = workflow.create_project(self.tmp, "clean_lyrics_review_doc", "demo")
        state = load_state(root)
        state["lyrics"]["top3"] = [
            {
                "version": "mock_pop V1",
                "provider": "mock_pop",
                "variant": "高燃说明版",
                "score": {"total": 9.8},
                "text": "[Verse 1]\n第一版歌词正文\n[Chorus]\n第一版副歌",
            },
            {
                "version": "mock_hook V1",
                "provider": "mock_hook",
                "variant": "副歌钩子版",
                "score": {"total": 9.4},
                "text": "[Verse 1]\n第二版歌词正文\n[Chorus]\n第二版副歌",
            },
        ]
        save_state(root, state)

        with patch(
            "ai_music_workflow.workflow._generate_first_success",
            side_effect=lambda _root, _config, prompt, _purpose: SimpleNamespace(
                provider="mock_polish",
                text=prompt + "\n\n修订说明：已压缩空泛表达。",
            ),
        ):
            doc_path = workflow.polish_lyrics(self.tmp, "clean_lyrics_review_doc")

        if doc_path.suffix == ".docx":
            with zipfile.ZipFile(doc_path) as zf:
                document_text = zf.read("word/document.xml").decode("utf-8")
        else:
            document_text = doc_path.read_text(encoding="utf-8")

        self.assertIn("V1", document_text)
        self.assertIn("V2", document_text)
        self.assertIn("第一版歌词正文", document_text)
        self.assertIn("第二版歌词正文", document_text)
        self.assertIn("来源", document_text)
        self.assertIn("评分", document_text)
        self.assertIn("mock_pop", document_text)
        self.assertIn("mock_hook", document_text)
        self.assertIn("mock_polish", document_text)
        self.assertIn("润色模型", document_text)
        self.assertNotIn("高燃说明版", document_text)
        self.assertNotIn("副歌钩子版", document_text)
        self.assertNotIn("制作人风格资料库", document_text)
        self.assertNotIn("项目需求", document_text)
        self.assertNotIn("创作方案", document_text)
        self.assertNotIn("待修订歌词", document_text)
        self.assertNotIn("修订说明", document_text)

    def test_generate_suno_writes_custom_target_audio_count(self) -> None:
        root = workflow.create_project(self.tmp, "custom_suno_count", "demo")
        state = load_state(root)
        state["stage"] = "suno_prompt_ready"
        state["suno"]["prompt_package"] = {
            "title": "Count Test",
            "description": "Chinese rock",
            "style_prompt": "Chinese rock",
            "tags": ["Rock"],
            "tags_text": "Rock",
            "lyrics": "[Verse]\n测试",
        }
        save_state(root, state)

        generation = workflow.generate_suno(self.tmp, "custom_suno_count", target_count=5)
        task = json.loads(Path(generation["task_file"]).read_text(encoding="utf-8"))
        updated = load_state(root)

        self.assertEqual(generation["target_audio_count"], 5)
        self.assertEqual(task["target_audio_count"], 5)
        self.assertEqual(task["generation_clicks"], 3)
        self.assertEqual(updated["suno"]["target_audio_count"], 5)

    def test_flow_self_check_runs_safe_mock_flow(self) -> None:
        result = workflow.run_flow_self_check(self.tmp)

        self.assertEqual(result["status"], "passed")
        self.assertTrue(result["safe_mode"])
        self.assertFalse(result["external_calls"])
        self.assertEqual(result["checks"]["top3_count"], 1)
        self.assertEqual(result["checks"]["archive_status"], "archived")
        self.assertEqual(result["checks"]["learning_records"], 1)
        self.assertEqual(result["checks"]["final_stage"], "suno_final_approved")
        self.assertEqual(result["checks"]["learning_review_status"], "approved")
        temp_root = self.tmp / ".tmp_flow_tests"
        self.assertTrue(temp_root.exists())
        self.assertFalse(any(temp_root.iterdir()))

    def test_apply_review_accepts_inline_notes(self) -> None:
        root = workflow.create_project(self.tmp, "inline_notes", "为咖啡品牌写一首温暖中文流行歌")
        workflow.make_strategy(self.tmp, "inline_notes")
        workflow.write_lyrics(self.tmp, "inline_notes")
        workflow.polish_lyrics(self.tmp, "inline_notes")

        notes = "选择第二版，副歌加强清晨咖啡香气，但不要太广告。"
        final_doc = workflow.apply_review(self.tmp, "inline_notes", notes)

        self.assertTrue(final_doc.exists())
        state = load_state(root)
        self.assertEqual(state["lyrics"]["review_notes"], notes)
        self.assertEqual(state["lyrics"]["final_model"], "mock_pop")
        self.assertIn("【生成模型】最终歌词修订：mock_pop", state["lyrics"]["final"])
        self.assertIn("【生成模型】最终歌词修订：mock_pop", (root / "03_lyrics" / "lyrics_final.md").read_text(encoding="utf-8"))

    def test_setup_model_guidance(self) -> None:
        gpt = workflow.setup_model("gpt")
        self.assertIn("OPENAI_API_KEY", gpt)
        self.assertIn("GPT_MODEL", gpt)
        self.assertIn("check-models", gpt)

        doubao = workflow.setup_model("doubao")
        self.assertIn("ARK_API_KEY", doubao)
        self.assertIn("DOUBAO_MODEL", doubao)

    def test_test_models_reports_success_and_failure(self) -> None:
        case = self

        class FakeProvider:
            def __init__(self, name: str, should_fail: bool = False) -> None:
                self.name = name
                self.should_fail = should_fail

            def generate(self, prompt: str, purpose: str):
                case.assertEqual(purpose, "smoke_test")
                case.assertIn("OK", prompt)
                if self.should_fail:
                    raise RuntimeError("quota exceeded")
                return SimpleNamespace(provider=self.name, text="OK", raw={})

        providers = [FakeProvider("deepseek"), FakeProvider("gpt", should_fail=True)]
        with patch("ai_music_workflow.workflow.build_providers", return_value=providers):
            result = workflow.test_models(self.tmp)

        self.assertEqual([item["name"] for item in result], ["deepseek", "gpt"])
        self.assertTrue(result[0]["ok"])
        self.assertFalse(result[1]["ok"])
        self.assertEqual(result[1]["error_type"], "RuntimeError")
        health = workflow.load_model_health(self.tmp)
        self.assertTrue(health["deepseek"]["ok"])
        self.assertFalse(health["gpt"]["ok"])
        self.assertEqual(health["gpt"]["error_type"], "RuntimeError")

    def test_model_health_prioritizes_recent_success(self) -> None:
        class FakeProvider:
            def __init__(self, name: str) -> None:
                self.name = name
                self.config = {"model": name}

        deepseek = FakeProvider("deepseek")
        gpt = FakeProvider("gpt")
        doubao = FakeProvider("doubao")
        workflow.update_model_health(self.tmp, "gpt", {"ok": False, "error": "timeout"})
        workflow.update_model_health(self.tmp, "doubao", {"ok": True, "elapsed_sec": 1.2})

        ordered = workflow._order_providers_by_health(self.tmp, [gpt, deepseek, doubao])

        self.assertEqual([item.name for item in ordered], ["doubao", "deepseek", "gpt"])

    def test_generate_first_success_records_model_health(self) -> None:
        calls: list[str] = []

        class FakeProvider:
            def __init__(self, name: str, should_fail: bool = False) -> None:
                self.name = name
                self.should_fail = should_fail
                self.config = {"model": name}

            def generate(self, prompt: str, purpose: str):
                calls.append(self.name)
                if self.should_fail:
                    raise RuntimeError("timeout")
                return SimpleNamespace(provider=self.name, text="OK", raw={})

        root = workflow.create_project(self.tmp, "health_record", "demo")
        config = {"_workspace": str(self.tmp)}
        providers = [FakeProvider("gpt", should_fail=True), FakeProvider("deepseek")]

        with patch("ai_music_workflow.workflow.build_providers", return_value=providers):
            result = workflow._generate_first_success(root, config, "hello", "strategy")

        health = workflow.load_model_health(self.tmp)
        self.assertEqual(result.provider, "deepseek")
        self.assertEqual(calls, ["gpt", "deepseek"])
        self.assertFalse(health["gpt"]["ok"])
        self.assertTrue(health["deepseek"]["ok"])

    def test_strategy_alignment_rejects_generic_romance_for_battle_brief(self) -> None:
        brief = "斗罗大陆动画歌曲十轮战主题曲，突出霍雨浩孤身赴战、十轮赌局、绝境反击、连胜破局。"
        strategy = "这是一首短视频都市情绪BGM，标题《别放手》，主打地铁失恋和直播循环。"

        result = workflow._validate_strategy_alignment(brief, strategy)

        self.assertFalse(result["ok"])
        self.assertTrue(result["reasons"])

    def test_strategy_alignment_accepts_battle_specific_plan(self) -> None:
        brief = "斗罗大陆动画歌曲十轮战主题曲，突出霍雨浩孤身赴战、十轮赌局、绝境反击、连胜破局。"
        strategy = "围绕斗罗大陆十轮战，霍雨浩以孤勇入局，面对史莱克、圣灵教、日月帝国压力，以战斗、反击、破局和无双锋芒推进。禁用方向：不要写地铁、咖啡或都市失恋。"

        result = workflow._validate_strategy_alignment(brief, strategy)

        self.assertTrue(result["ok"])

    def test_lyrics_scoring_rejects_off_theme_battle_candidate(self) -> None:
        context = "斗罗大陆十轮战主题曲，霍雨浩孤身赴战，绝境反击，连胜破局，战斗热血。"
        bad = "[Verse]\n地铁三号线开往南边\n别放手 别放手\n我在直播间等你问候"
        good = "[Verse]\n十轮战旗压过城墙\n霍雨浩孤身踏进万军中央\n[Chorus]\n寒光破局 逆转无双\n一轮一轮把黑夜斩亮"

        bad_score = score_lyrics(bad, ["主题贴合度", "结构完整度"], context=context)
        good_score = score_lyrics(good, ["主题贴合度", "结构完整度"], context=context)

        self.assertFalse(bad_score["alignment"]["eligible"])
        self.assertTrue(good_score["alignment"]["eligible"])
        self.assertLess(bad_score["total"], good_score["total"])

    def test_lyrics_scoring_accepts_generic_battle_animation_candidate(self) -> None:
        context = "年轻动画观众的中文商业主题曲，勇敢、热血、战斗、电影感、现代摇滚流行，战鼓推进，副歌 Hook 要强。"
        good = """# 《破晓出击》
[Verse 1]
暗潮在涌动 信号划破长空
心跳像战鼓 震碎了沉默
[Chorus]
冲破这黑夜 让光芒炸裂
燃烧的信念 像烈火不灭
并肩作战 我们是最后防线
逆光出击 绝不后退"""
        bad = "[Verse]\n地铁三号线开往南边\n别放手 别放手\n我在直播间等你问候"

        good_score = score_lyrics(good, ["主题贴合度", "结构完整度"], context=context)
        bad_score = score_lyrics(bad, ["主题贴合度", "结构完整度"], context=context)

        self.assertTrue(good_score["alignment"]["eligible"])
        self.assertEqual(good_score["alignment"]["mode"], "generic_battle")
        self.assertFalse(bad_score["alignment"]["eligible"])
        self.assertLess(bad_score["total"], good_score["total"])

    def test_lyrics_scoring_keeps_ip_battle_brief_strict(self) -> None:
        context = "斗罗大陆十轮战主题曲，霍雨浩孤身赴战，绝境反击，连胜破局，战斗热血。"
        generic = """[Verse]
暗潮在涌动 信号划破长空
心跳像战鼓 震碎了沉默
[Chorus]
冲破这黑夜 让光芒炸裂
并肩作战 我们是最后防线"""

        score = score_lyrics(generic, ["主题贴合度", "结构完整度"], context=context)

        self.assertEqual(score["alignment"]["mode"], "ip_strict")
        self.assertFalse(score["alignment"]["eligible"])

    def test_assistant_model_routing_prefers_configured_provider(self) -> None:
        calls: list[str] = []

        class FakeProvider:
            def __init__(self, name: str) -> None:
                self.name = name
                self.config = {"model": f"{name}-model", "base_url": "https://example.test"}

            def generate(self, prompt: str, purpose: str):
                calls.append(self.name)
                return SimpleNamespace(provider=self.name, text=f"{self.name} ok", raw={})

        config = {"model_routing": {"assistant": "gpt"}}
        providers = [FakeProvider("deepseek"), FakeProvider("gpt")]

        with patch("ai_music_workflow.workflow.build_providers", return_value=providers):
            result = workflow._generate_first_success(self.tmp, config, "hello", "assistant")

        self.assertEqual(result.provider, "gpt")
        self.assertEqual(calls, ["gpt"])

    def test_write_lyrics_uses_configured_lyrics_provider_first(self) -> None:
        calls: list[str] = []

        class FakeProvider:
            def __init__(self, name: str) -> None:
                self.name = name
                self.config = {"model": f"{name}-model", "base_url": ""}

            def generate(self, prompt: str, purpose: str):
                calls.append(self.name)
                text = "[Verse]\n十轮战旗压过城墙\n霍雨浩孤身踏进万军中央\n[Chorus]\n寒光破局 逆转无双\n一轮一轮把黑夜斩亮"
                return SimpleNamespace(provider=self.name, text=text, raw={})

        root = workflow.create_project(self.tmp, "lyrics_route", "斗罗大陆十轮战主题曲，霍雨浩孤身赴战，绝境反击。")
        state = load_state(root)
        state["strategy"] = {"text": "创作方案：十轮赌局，孤身赴战，绝境反击，连胜破局。"}
        save_state(root, state)
        config_path = self.tmp / "config.yaml"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        config["model_routing"] = {"lyrics": "gpt"}
        config_path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

        with patch("ai_music_workflow.workflow.build_providers", return_value=[FakeProvider("deepseek"), FakeProvider("gpt")]):
            candidates = workflow.write_lyrics(self.tmp, "lyrics_route", versions_per_provider=1)

        self.assertEqual(calls, ["gpt"])
        self.assertEqual({item["provider"] for item in candidates}, {"gpt"})

    def test_model_routing_status_hides_keys(self) -> None:
        class FakeProvider:
            name = "deepseek"
            config = {"model": "deepseek-chat", "base_url": "https://api.deepseek.com/chat/completions", "api_key": "secret"}

        with patch("ai_music_workflow.workflow.build_providers", return_value=[FakeProvider()]):
            status = workflow.model_routing_status(self.tmp)

        self.assertEqual(status["assistant"]["name"], "deepseek")
        self.assertEqual(status["assistant"]["model"], "deepseek-chat")
        self.assertEqual(status["routes"]["strategy"]["provider"]["name"], "deepseek")
        self.assertIn("lyrics", status["routes"])
        self.assertNotIn("api_key", status["assistant"])
        self.assertNotIn("api_key", status["active_providers"][0])
        self.assertNotIn("api_key", json.dumps(status, ensure_ascii=False))

    def test_model_routing_status_supports_task_specific_routes(self) -> None:
        class FakeProvider:
            def __init__(self, name: str) -> None:
                self.name = name
                self.config = {"model": f"{name}-model", "base_url": ""}

        config_path = self.tmp / "config.yaml"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        config["model_routing"] = {"strategy": "doubao", "lyrics": "deepseek", "suno": "doubao", "assistant": "deepseek"}
        config_path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

        with patch("ai_music_workflow.workflow.build_providers", return_value=[FakeProvider("deepseek"), FakeProvider("doubao")]):
            status = workflow.model_routing_status(self.tmp)

        self.assertEqual(status["routes"]["strategy"]["provider"]["name"], "doubao")
        self.assertEqual(status["routes"]["lyrics"]["provider"]["name"], "deepseek")
        self.assertEqual(status["routes"]["suno"]["provider"]["name"], "doubao")
        self.assertEqual(status["routes"]["assistant"]["provider"]["name"], "deepseek")

    def test_model_routing_status_groups_assistant_real_and_test_models(self) -> None:
        class FakeProvider:
            def __init__(self, name: str, model: str) -> None:
                self.name = name
                self.config = {"model": model, "variant": model, "base_url": ""}

        with patch(
            "ai_music_workflow.workflow.build_providers",
            return_value=[
                FakeProvider("mock_pop", "流行叙事"),
                FakeProvider("deepseek", "deepseek-chat"),
                FakeProvider("mock_warm", "温暖质感"),
            ],
        ):
            status = workflow.model_routing_status(self.tmp)

        picker = status["assistant_picker"]
        self.assertTrue(picker["has_real_providers"])
        self.assertEqual([item["name"] for item in picker["real_providers"]], ["deepseek"])
        self.assertEqual([item["name"] for item in picker["test_providers"]], ["mock_pop", "mock_warm"])
        self.assertFalse(picker["real_providers"][0]["is_mock"])
        self.assertTrue(picker["test_providers"][0]["is_mock"])
        self.assertIn("真实模型", picker["selection_note"])

    def test_model_routing_status_warns_when_assistant_only_has_test_models(self) -> None:
        class FakeProvider:
            def __init__(self, name: str, variant: str) -> None:
                self.name = name
                self.config = {"variant": variant}

        with patch(
            "ai_music_workflow.workflow.build_providers",
            return_value=[FakeProvider("mock_pop", "流行叙事"), FakeProvider("mock_hook", "短视频钩子")],
        ):
            status = workflow.model_routing_status(self.tmp)

        picker = status["assistant_picker"]
        self.assertFalse(picker["has_real_providers"])
        self.assertEqual(picker["real_providers"], [])
        self.assertEqual([item["group"] for item in picker["test_providers"]], ["test", "test"])
        self.assertIn("测试模型", picker["selection_note"])

    def test_app_server_updates_assistant_model_route(self) -> None:
        fake_status = {
            "routing": {"assistant": "", "strategy": ""},
            "assistant": {"name": "deepseek", "model": "deepseek-chat", "base_url": ""},
            "routes": {},
            "active_providers": [
                {"name": "deepseek", "model": "deepseek-chat", "base_url": ""},
                {"name": "doubao", "model": "ep-demo", "base_url": ""},
            ],
        }

        with patch("ai_music_workflow.app_server.workflow.model_routing_status", return_value=fake_status):
            result = app_server.set_model_routing(self.tmp, {"assistant": "doubao", "strategy": "deepseek", "lyrics": "doubao"})

        config = json.loads((self.tmp / "config.yaml").read_text(encoding="utf-8"))
        self.assertEqual(config["model_routing"]["assistant"], "doubao")
        self.assertEqual(config["model_routing"]["strategy"], "deepseek")
        self.assertEqual(config["model_routing"]["lyrics"], "doubao")
        self.assertEqual(result["config_path"], str((self.tmp / "config.yaml").resolve()))

    def test_app_server_rejects_unavailable_assistant_model_route(self) -> None:
        fake_status = {"active_providers": [{"name": "deepseek", "model": "deepseek-chat"}]}

        with patch("ai_music_workflow.app_server.workflow.model_routing_status", return_value=fake_status):
            with self.assertRaisesRegex(ValueError, "gpt"):
                app_server.set_model_routing(self.tmp, {"assistant": "gpt"})

    def test_app_server_saves_known_and_custom_model_config(self) -> None:
        known = app_server.save_model_config(
            self.tmp,
            "deepseek",
            {
                "api_key": "sk-test-deepseek",
                "model": "deepseek-chat",
                "base_url": "https://api.deepseek.com/chat/completions",
            },
        )
        custom = app_server.save_model_config(
            self.tmp,
            "siliconflow",
            {
                "api_key": "sk-test-custom",
                "model": "deepseek-ai/DeepSeek-V3",
                "base_url": "https://api.siliconflow.cn/v1/chat/completions",
            },
        )

        config_text = (self.tmp / "config.yaml").read_text(encoding="utf-8")
        config = json.loads(config_text)
        encrypted_secrets = self.tmp / ENCRYPTED_LOCAL_SECRETS_FILENAME
        secrets = load_local_secrets(self.tmp)
        guides = app_server.get_model_config_guides(self.tmp)
        names = {item["name"] for item in guides["providers"]}

        self.assertEqual(known["api_key_env"], "DEEPSEEK_API_KEY")
        self.assertEqual(custom["api_key_env"], "CUSTOM_SILICONFLOW_API_KEY")
        self.assertEqual(config["models"]["deepseek"]["api_key_env"], "DEEPSEEK_API_KEY")
        self.assertEqual(config["models"]["siliconflow"]["api_key_env"], "CUSTOM_SILICONFLOW_API_KEY")
        self.assertEqual(config["models"]["deepseek"]["api_key"], "${DEEPSEEK_API_KEY}")
        self.assertEqual(config["models"]["siliconflow"]["api_key"], "${CUSTOM_SILICONFLOW_API_KEY}")
        self.assertNotIn("sk-test", config_text)
        self.assertFalse((self.tmp / ".ai_music_workflow.secrets.json").exists())
        self.assertTrue(encrypted_secrets.exists())
        self.assertNotIn("sk-test", encrypted_secrets.read_text(encoding="utf-8"))
        self.assertEqual(secrets["DEEPSEEK_API_KEY"], "sk-test-deepseek")
        self.assertEqual(secrets["CUSTOM_SILICONFLOW_API_KEY"], "sk-test-custom")
        self.assertEqual(guides["secrets_status"]["status"], "encrypted")
        self.assertIn("siliconflow", names)

    def test_local_secrets_migrate_plaintext_to_encrypted_file(self) -> None:
        plaintext = self.tmp / ".ai_music_workflow.secrets.json"
        plaintext.write_text(json.dumps({"DEEPSEEK_API_KEY": "sk-test-legacy"}, ensure_ascii=False), encoding="utf-8")

        loaded = load_local_secrets(self.tmp)
        encrypted = self.tmp / ENCRYPTED_LOCAL_SECRETS_FILENAME
        status = local_secrets_status(self.tmp)

        self.assertEqual(loaded["DEEPSEEK_API_KEY"], "sk-test-legacy")
        self.assertFalse(plaintext.exists())
        self.assertTrue(encrypted.exists())
        self.assertNotIn("sk-test-legacy", encrypted.read_text(encoding="utf-8"))
        self.assertEqual(status["status"], "encrypted")

    def test_app_server_lists_projects_and_details(self) -> None:
        root = workflow.create_project(self.tmp, "console_demo", "demo")
        workflow.make_strategy(self.tmp, "console_demo")

        projects = app_server.list_projects(self.tmp)
        detail = app_server.get_project_detail(self.tmp, root.name)

        self.assertEqual(projects[0]["name"], root.name)
        self.assertEqual(projects[0]["stage"], "strategy_ready")
        self.assertIsNotNone(detail)
        self.assertEqual(detail["stage"], "strategy_ready")
        self.assertTrue(detail["workflow_steps"])
        self.assertEqual(detail["workflow_steps"][1]["status"], "current")
        self.assertIn("歌词", detail["current_task"])
        self.assertIn("make_strategy", {item.get("event") for item in detail["recent_logs"]})
        self.assertIn("timeline", detail)
        self.assertTrue(any(item.get("event") == "make_strategy" for item in detail["timeline"]["items"]))
        self.assertTrue(any(item.get("title") == "创作方案生成" for item in detail["timeline"]["items"]))
        self.assertIn("model_sources", detail["timeline"])
        self.assertIn("decision_count", detail["timeline"])
        self.assertTrue(any(item["name"] == "strategy.docx" for item in detail["artifacts"]))
        self.assertTrue(any(item.get("group") for item in detail["artifacts"]))
        self.assertTrue(any(item.get("purpose") for item in detail["artifacts"]))
        self.assertEqual(projects[0]["display_name"], "console_demo")
        self.assertEqual(projects[0]["stage_label"], "创作方案已生成")
        self.assertEqual(projects[0]["progress_label"], "2/7 方案")
        self.assertEqual(projects[0]["project_kind"], "测试项目")
        self.assertIn("archived", projects[0])
        self.assertFalse(projects[0]["archived"])
        self.assertIn("work_priority", projects[0])
        self.assertIn("priority_label", projects[0])
        self.assertIn("project_bucket", projects[0])
        self.assertIn("bucket_label", projects[0])
        self.assertIn("bucket_hint", projects[0])
        self.assertEqual(projects[0]["project_bucket"], "test")
        self.assertEqual(projects[0]["bucket_label"], "测试项目")
        self.assertIn("last_activity", projects[0])
        self.assertIn("search_text", projects[0])
        self.assertEqual(projects[0]["last_activity"]["event"], "make_strategy")
        self.assertNotIn("folder_tree", projects[0])
        docs = next(item for item in detail["folder_tree"]["children"] if item["name"] == "04_docs")
        self.assertTrue(any(item["name"] == "strategy.docx" for item in docs["children"]))

        state = load_state(root)
        state["archive"] = {"producer_library": {"path": "producer_style_library/completed_projects/console_demo"}}
        save_state(root, state)
        archived_projects = app_server.list_projects(self.tmp)
        self.assertTrue(archived_projects[0]["archived"])
        self.assertEqual(archived_projects[0]["project_bucket"], "archived")

    def test_project_detail_groups_artifacts_by_producer_use(self) -> None:
        root = workflow.create_project(self.tmp, "artifact_cabinet", "demo")
        docs = root / "04_docs"
        suno = root / "05_suno"
        final = root / "06_final"
        docs.mkdir(exist_ok=True)
        suno.mkdir(exist_ok=True)
        final.mkdir(exist_ok=True)
        (docs / "strategy.docx").write_text("strategy", encoding="utf-8")
        (docs / "lyrics_final.docx").write_text("lyrics", encoding="utf-8")
        (suno / "prompt_package.json").write_text("{}", encoding="utf-8")
        (suno / "candidate_01.mp3").write_bytes(b"audio")
        (final / "project_review.md").write_text("review", encoding="utf-8")

        detail = app_server.get_project_detail(self.tmp, root.name)
        groups = detail["artifact_groups"]
        labels = [item["label"] for item in groups]
        by_key = {item["key"]: item for item in groups}

        self.assertIn("创作文本", labels)
        self.assertIn("Suno 制作", labels)
        self.assertIn("音频听审", labels)
        self.assertIn("定稿归档", labels)
        self.assertEqual(by_key["creative_text"]["primary_action"], "查看方案/歌词")
        self.assertEqual(by_key["suno_package"]["primary_action"], "打开制作包")
        self.assertEqual(by_key["audio_review"]["primary_action"], "试听音频")
        self.assertTrue(any(item["name"] == "lyrics_final.docx" for item in by_key["creative_text"]["items"]))
        self.assertTrue(any(item["name"] == "prompt_package.json" for item in by_key["suno_package"]["items"]))
        self.assertTrue(any(item["name"] == "candidate_01.mp3" for item in by_key["audio_review"]["items"]))
        self.assertLessEqual(len(by_key["creative_text"]["items"]), 8)

    def test_project_detail_layers_artifacts_by_stage_and_debug_data(self) -> None:
        root = workflow.create_project(self.tmp, "artifact_layers", "demo")
        docs = root / "04_docs"
        suno = root / "05_suno"
        final = root / "06_final"
        docs.mkdir(exist_ok=True)
        suno.mkdir(exist_ok=True)
        final.mkdir(exist_ok=True)
        (docs / "strategy.docx").write_text("strategy", encoding="utf-8")
        (suno / "suno_prompt_package.docx").write_text("package", encoding="utf-8")
        (suno / "browser_task.json").write_text("{}", encoding="utf-8")
        (suno / "suno_results_browser_auto.json").write_text("{}", encoding="utf-8")
        (suno / "candidate_01.mp3").write_bytes(b"audio")
        (final / "project_review.md").write_text("review", encoding="utf-8")
        state = load_state(root)
        state["stage"] = "suno_ranked"
        save_state(root, state)

        detail = app_server.get_project_detail(self.tmp, root.name)
        layers = detail["artifact_layers"]
        by_key = {item["key"]: item for item in layers}
        current_keys = [item["key"] for item in by_key["current"]["groups"]]
        debug_names = [
            item["name"]
            for group in by_key["debug"]["groups"]
            for item in group["items"]
        ]
        history_keys = [item["key"] for item in by_key["history"]["groups"]]

        self.assertEqual([item["key"] for item in layers], ["current", "history", "debug"])
        self.assertIn("audio_review", current_keys)
        self.assertNotIn("debug_data", current_keys)
        self.assertIn("browser_task.json", debug_names)
        self.assertIn("suno_results_browser_auto.json", debug_names)
        self.assertNotIn("debug_data", history_keys)
        escaped = json.dumps(layers, ensure_ascii=False).encode("unicode_escape").decode("ascii")
        self.assertIn("\\u5f53\\u524d\\u9636\\u6bb5\\u76f8\\u5173", escaped)
        self.assertIn("\\u5168\\u90e8\\u5386\\u53f2\\u4ea7\\u7269", escaped)
        self.assertIn("\\u8c03\\u8bd5\\u4e0e\\u81ea\\u52a8\\u5316\\u6570\\u636e", escaped)

    def test_project_detail_groups_next_actions_by_risk_and_stage(self) -> None:
        project = workflow.create_project(self.tmp, "action_groups", "demo")
        state = load_state(project)
        state["stage"] = "suno_browser_task_ready"
        save_state(project, state)

        detail = app_server.get_project_detail(self.tmp, project.name)
        groups = detail["action_groups"]
        labels = [item["label"] for item in groups]
        by_key = {item["key"]: item for item in groups}

        self.assertEqual([item["key"] for item in groups], ["review", "recovery", "recommended", "danger"])
        escaped_labels = json.dumps(labels, ensure_ascii=True)
        self.assertIn("\\u4eba\\u5de5\\u5904\\u7406\\u5165\\u53e3", escaped_labels)
        self.assertIn("\\u6062\\u590d\\u4e0e\\u6392\\u969c", escaped_labels)
        self.assertIn("\\u624b\\u52a8\\u751f\\u6210\\u6574\\u7406", escaped_labels)
        self.assertIn("\\u5916\\u90e8\\u6267\\u884c\\u5f52\\u6863", escaped_labels)
        self.assertEqual(by_key["recommended"]["tone"], "ready")
        self.assertTrue(any(item["action"] == "run_suno_browser_plan" for item in by_key["recovery"]["actions"]))
        self.assertTrue(any(item["action"] == "run_suno_browser_execute" for item in by_key["danger"]["actions"]))
        self.assertIn("执行前确认", by_key["danger"]["hint"])
        self.assertEqual(detail["recommended_actions"], ["run_suno_browser_plan", "run_suno_browser_execute"])

    def test_app_server_project_list_exposes_producer_task_focus(self) -> None:
        created = workflow.create_project(self.tmp, "producer_task_created", "demo")
        review = workflow.create_project(self.tmp, "producer_task_review", "demo")
        state = load_state(review)
        state["stage"] = "lyrics_review_ready"
        state["lyrics"]["top3"] = [{"version": "V1"}, {"version": "V2"}]
        save_state(review, state)

        projects = app_server.list_projects(self.tmp)
        created_item = next(row for row in projects if row["name"] == created.name)
        created_focus = created_item["task_focus"]
        self.assertEqual(created_focus["action"], "make_strategy")
        self.assertEqual(created_focus["action_label"], "生成创作方案")
        self.assertEqual(created_focus["action_target"], "project_action")

        item = next(row for row in projects if row["name"] == review.name)
        focus = item["task_focus"]

        self.assertEqual(focus["priority"], "waiting_decision")
        self.assertIn("等待你审核", focus["headline"])
        self.assertIn("歌词", focus["reason"])
        self.assertEqual(focus["action_label"], "进入审核工作台")
        self.assertEqual(focus["action_target"], "review")

    def test_test_project_next_action_keeps_workflow_step_actionable(self) -> None:
        summary = app_server.project_next_action_summary("test", "suno_ranked", pending_review_count=1)

        self.assertEqual(summary["action"], "review_feedback")
        self.assertEqual(summary["target"], "review")
        self.assertNotIn("用于流程验证", summary["instruction"])
        self.assertNotIn("用于流程验证", summary["task_hint"])
        self.assertIn("审核", summary["instruction"])
        self.assertIn("试听全部候选音频并定稿", app_server.project_next_step_text("test", "suno_ranked"))

    def test_final_project_list_exposes_three_way_decision_guidance(self) -> None:
        final_project = workflow.create_project(self.tmp, "producer_task_final", "demo")
        state = load_state(final_project)
        state["stage"] = "suno_final_approved"
        save_state(final_project, state)

        projects = app_server.list_projects(self.tmp)
        item = next(row for row in projects if row["name"] == final_project.name)
        focus = item["task_focus"]
        summary = item["next_action_summary"]
        card = item["project_card"]

        self.assertEqual(item["project_bucket"], "final")
        self.assertEqual(summary["action"], "final_decision")
        self.assertEqual(summary["action_label"], "处理定稿")
        self.assertEqual(summary["target"], "final")
        self.assertIn("整理项目复盘", summary["instruction"])
        self.assertIn("提交学习样本审核", summary["instruction"])
        self.assertIn("仅归档项目", summary["instruction"])
        self.assertEqual(focus["headline"], "选择定稿处理")
        self.assertEqual(focus["action_label"], "处理定稿")
        self.assertEqual(focus["action_target"], "final")
        self.assertIn("复盘", focus["priority_reason"])
        self.assertIn("学习样本审核", card["next_step"])
        self.assertIn("仅归档项目", card["next_step"])

    def test_archived_project_detail_uses_history_and_learning_guidance(self) -> None:
        archived_project = workflow.create_project(self.tmp, "archived_history_guidance", "demo")
        state = load_state(archived_project)
        state["stage"] = "suno_final_approved"
        state["archive"] = {"producer_library": True}
        save_state(archived_project, state)

        detail = app_server.get_project_detail(self.tmp, archived_project.name)

        self.assertTrue(detail["archived"])
        self.assertIn("已归档", detail["project_stage_brief"]["why_here"])
        self.assertNotIn("等待复盘、学习样本审核或归档", detail["project_stage_brief"]["why_here"])
        self.assertEqual(detail["review_workspace"]["decision_guide"]["label"], "已归档项目")
        self.assertIn("重新提交学习样本审核", detail["review_workspace"]["decision_guide"]["decision"])
        self.assertNotIn("只归档项目", detail["review_workspace"]["decision_guide"]["decision"])

    def test_project_list_distinguishes_learning_states_after_final_decision(self) -> None:
        archived_only = workflow.create_project(self.tmp, "learning_state_archive_only", "demo")
        archived_only_state = load_state(archived_only)
        archived_only_state["stage"] = "suno_final_approved"
        archived_only_state["archive"] = {
            "producer_library": {
                "learning": {"status": "skipped_requires_explicit_learning_approval"}
            }
        }
        save_state(archived_only, archived_only_state)

        learned = workflow.create_project(self.tmp, "learning_state_learned", "demo")
        learned_state = load_state(learned)
        learned_state["stage"] = "suno_final_approved"
        learned_state["learning_review"] = {"status": "approved"}
        learned_state["archive"] = {
            "producer_library": {
                "learning": {"status": "learning_memory_updated"}
            }
        }
        save_state(learned, learned_state)

        rejected = workflow.create_project(self.tmp, "learning_state_rejected", "demo")
        rejected_state = load_state(rejected)
        rejected_state["stage"] = "suno_final_approved"
        rejected_state["learning_review"] = {"status": "rejected"}
        save_state(rejected, rejected_state)

        rows = {row["name"]: row for row in app_server.list_projects(self.tmp)}

        self.assertEqual(rows[archived_only.name]["learning_status"]["key"], "archived_without_learning")
        self.assertIn("已归档未学习", rows[archived_only.name]["project_card"]["learning_label"])
        self.assertIn("不影响后续偏好", rows[archived_only.name]["project_card"]["learning_summary"])
        self.assertEqual(rows[learned.name]["learning_status"]["key"], "learned")
        self.assertIn("已归档并学习", rows[learned.name]["project_card"]["learning_label"])
        self.assertIn("后续创作会参考", rows[learned.name]["project_card"]["learning_summary"])
        self.assertEqual(rows[rejected.name]["learning_status"]["key"], "learning_rejected")
        self.assertIn("学习样本被拒绝", rows[rejected.name]["project_card"]["learning_label"])
        self.assertIn("不影响后续偏好", rows[rejected.name]["project_card"]["learning_summary"])

    def test_app_server_project_list_exposes_readable_project_cards(self) -> None:
        review = workflow.create_project(self.tmp, "readable_project_card", "demo")
        state = load_state(review)
        state["stage"] = "lyrics_review_ready"
        state["lyrics"]["top3"] = [{"version": "V1"}, {"version": "V2"}]
        save_state(review, state)

        projects = app_server.list_projects(self.tmp)
        item = next(row for row in projects if row["name"] == review.name)
        card = item["project_card"]

        self.assertEqual(card["title"], "readable_project_card")
        self.assertIn("等待歌词审核", card["stage_summary"])
        self.assertIn("当前阶段", card["stage_label"])
        self.assertIn("最近动作", card["recent_label"])
        self.assertIn("下一步", card["next_label"])
        self.assertIn("进入右侧审核工作台", card["next_step"])
        self.assertLessEqual(len(card["folder_hint"]), 80)

    def test_home_task_deck_renders_schedule_style_focus(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("renderTaskFocusCard", html)
        self.assertIn("renderTaskProjectSwitchNotice", html)
        self.assertIn("最近待处理项目", html)
        self.assertIn("切到该项目", html)
        self.assertIn("project-workspace-stage", html)
        self.assertIn("project-dossier-card", html)
        self.assertIn("task-command-center", html)
        self.assertIn("task-command-head", html)
        self.assertIn("task-decision-layout", html)
        self.assertIn("task-side-stack", html)
        self.assertIn("task-card compact", html)
        self.assertIn("task-command-center .task-card.compact", html)
        self.assertIn("task-mini-grid two-col", html)
        self.assertIn("task-focus-head", html)
        self.assertIn("task-project-meta", html)
        self.assertIn("task-next-panel", html)
        self.assertIn("task.action || nextSummary.action", html)
        self.assertIn("cleanTarget === \"project_action\"", html)
        self.assertIn("isTaskProjectAction(target, action)", html)
        self.assertIn("runActionForProject(name || currentProject, action)", html)
        self.assertIn("actionFeedbackPanel\")?.scrollIntoView", html)
        self.assertIn("priority_reason", html)
        self.assertIn("建议下一步", html)
        self.assertIn("优先原因", html)
        self.assertIn("今天先处理", html)

    def test_project_list_ui_renders_readable_project_cards(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("renderReadableProjectCard", html)
        self.assertIn("project_card", html)
        self.assertIn("compact-home-shell", html)
        self.assertIn("compact-project-rail", html)
        self.assertIn("project-list-heading", html)
        self.assertIn("project-list-shell", html)
        self.assertIn("project-list-item", html)
        self.assertIn("project-list-action", html)
        self.assertIn("project-card-details", html)
        self.assertIn("project-card-detail-body", html)
        self.assertIn("project-list-recent", html)
        self.assertIn("project-title-block", html)
        self.assertIn("project-title-line", html)
        self.assertIn("project-card-main", html)
        self.assertIn("project-card-mini-meta", html)
        self.assertIn("project-card-meta-pill", html)
        self.assertIn("project-card-next-action", html)
        self.assertIn("project-card-footer", html)
        self.assertIn("project-card-secondary-meta", html)
        self.assertIn("project-stage-dot", html)
        self.assertIn("project-stage-meta", html)
        self.assertIn("project-list-stage", html)
        self.assertIn("project-current-marker", html)
        self.assertIn("aria-current", html)
        self.assertIn('role="button"', html)
        self.assertIn('tabindex="0"', html)
        self.assertIn("projectCardKeydown", html)
        self.assertIn("<summary>资料与记录</summary>", html)
        self.assertIn('onclick="event.stopPropagation()"', html)
        self.assertIn("@media (max-width: 1280px) and (min-width: 1001px)", html)
        self.assertIn(".compact-project-rail .project-card-grid", html)
        self.assertIn("selectProjectWithFeedback", html)
        self.assertIn("enterProjectFromCard", html)
        self.assertIn("project-open-action", html)
        self.assertIn("project-open-action compact", html)
        self.assertIn("project-card-subline", html)
        self.assertIn("data-action-label", html)
        self.assertIn("projectCardActionLabel", html)
        self.assertIn("project-action-label", html)
        self.assertIn(">进入</button>", html)
        self.assertIn("event.stopPropagation(); enterProjectFromCard", html)
        self.assertIn("secondaryClass", html)
        self.assertIn("archivedClass", html)
        self.assertIn("testClass", html)
        self.assertIn("当前阶段", html)
        self.assertIn("最近动作", html)
        self.assertIn("下一步", html)

    def test_home_ui_prefers_unified_next_action_summary(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("next_action_summary", html)
        self.assertIn("nextSummary.instruction", html)
        self.assertIn("nextSummary.task_hint", html)
        self.assertIn("nextSummary.action_label", html)

    def test_home_project_cards_do_not_render_learning_state_summary(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("projectLearningFilterLabel", html)
        self.assertNotIn("learning_label", html)
        self.assertNotIn("learning_summary", html)

    def test_home_project_cards_keep_learning_state_out_of_card_chrome(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("projectLearningFilterLabel", html)
        self.assertNotIn("project-learning-badge", html)
        self.assertNotIn("project-folder-details", html)

    def test_home_project_list_has_learning_status_filter(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("projectLearningFilter", html)
        self.assertIn("setProjectLearningFilter", html)
        self.assertIn("projectFilterLabel", html)
        self.assertIn("projectLearningFilterLabel", html)
        self.assertIn('showUiActionFeedback("filter"', html)
        self.assertIn("project_filter", html)
        self.assertIn("project_learning_filter", html)
        self.assertIn("已切换项目筛选", html)
        self.assertIn("已切换学习筛选", html)
        self.assertIn("learning-filter-learned", html)
        self.assertIn("learning_status", html)
        self.assertIn("learningStatus.key", html)
        self.assertIn("renderProjectListGroups", html)
        self.assertIn("projectListGroupMeta", html)
        self.assertIn("project-list-group", html)
        self.assertIn("data-project-group", html)

    def test_home_project_filter_entry_is_slim_and_moves_secondary_filters(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("projectMoreFilterDetails", html)
        self.assertIn("project-more-filter-body", html)
        self.assertIn("secondary-filter-tabs", html)
        self.assertIn("filter-archived", html)
        self.assertIn("filter-test", html)
        self.assertIn("\\u66f4\\u591a\\u7b5b\\u9009", escaped)
        self.assertIn("\\u5df2\\u5b8c\\u6210", escaped)
        self.assertNotIn('<button id="filter-archived"', html.split('<div class="filter-tabs project-progress-tabs">', 1)[1].split("</div>", 1)[0])
        self.assertNotIn('<button id="filter-test"', html.split('<div class="filter-tabs project-progress-tabs">', 1)[1].split("</div>", 1)[0])
        self.assertLess(html.index('id="filter-final"'), html.index('id="projectMoreFilterDetails"'))
        self.assertLess(html.index('id="projectMoreFilterDetails"'), html.index('id="learningFilterDetails"'))

    def test_home_project_empty_state_is_compact_navigation(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("project-empty-compact", html)
        self.assertIn("project-empty-title", html)
        self.assertIn("project-empty-detail", html)
        self.assertIn("project-empty-actions", html)
        self.assertIn("projectEmptyDetail", html)
        self.assertIn("projectEmptyTitle", html)
        self.assertIn("正式项目暂无待审", html)
        self.assertIn("没有出歌项目", html)
        self.assertNotIn("如果要开始新歌，先在上方新建项目；如果找历史内容，可以切到已归档或测试项目。", html)
        self.assertNotIn("说明当前没有歌词、制作包、听审或学习样本等待你决定。可以回到进行中项目继续推进。", html)
        self.assertNotIn("完成听审并选择最终版本后，项目会来到这里准备复盘、学习样本审核或归档。", html)

    def test_home_project_empty_state_exposes_hidden_project_shortcuts(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("projectHiddenShortcutActions", html)
        self.assertIn("renderProjectHiddenShortcuts", html)
        self.assertIn("mergeProjectEmptyActions", html)
        self.assertIn("project-hidden-shortcuts", html)
        self.assertIn("project-empty-action-grid", html)
        self.assertIn("projectMatchesCurrentListFilters", html)
        self.assertIn("projectShortcutCount", html)
        self.assertIn("current.label = item.label", html)
        self.assertIn("clearProjectListFilters", html)
        self.assertIn("\\u67e5\\u770b\\u6d4b\\u8bd5\\u9879\\u76ee", escaped)
        self.assertIn("\\u67e5\\u770b\\u5df2\\u5f52\\u6863", escaped)
        self.assertIn("\\u6e05\\u9664\\u7b5b\\u9009", escaped)
        self.assertIn("\\u5df2\\u6536\\u8d77", escaped)

    def test_home_project_rail_uses_short_secondary_hints(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("rail-subtitle compact", html)
        self.assertIn("project-filter-mini-hint", html)
        self.assertIn("\\u5f55\\u5165\\u65b0\\u9700\\u6c42\\u3001\\u7b5b\\u9009\\u9879\\u76ee\\u3002", escaped)
        self.assertIn("\\u6309\\u9636\\u6bb5\\u67e5\\u627e\\u3002", escaped)
        self.assertIn("\\u6d4b\\u8bd5/\\u5f52\\u6863/\\u5b66\\u4e60\\u6309\\u9700\\u5c55\\u5f00\\u3002", escaped)
        self.assertNotIn("\\u5728\\u8fd9\\u91cc\\u5f55\\u5165\\u65b0\\u9700\\u6c42\\u3001\\u7b5b\\u9009\\u9879\\u76ee\\uff1b\\u53f3\\u4fa7\\u5de5\\u4f5c\\u533a\\u4f1a\\u663e\\u793a\\u5f53\\u524d\\u6700\\u8be5\\u5904\\u7406\\u7684\\u4e8b\\u3002", escaped)
        self.assertNotIn("\\u5148\\u6309\\u5f53\\u524d\\u5de5\\u4f5c\\u9636\\u6bb5\\u627e\\u9879\\u76ee\\uff1a\\u8fdb\\u884c\\u4e2d\\u3001\\u5f85\\u5ba1\\u6838\\u3001\\u51fa\\u6b4c\\u4e2d\\u3001\\u5df2\\u5b8c\\u6210\\u3002", escaped)
        self.assertNotIn("\\u65e5\\u5e38\\u9ed8\\u8ba4\\u53ea\\u770b\\u6b63\\u5f0f\\u9879\\u76ee\\uff1b\\u6d4b\\u8bd5\\u9879\\u76ee\\u3001\\u5df2\\u5f52\\u6863\\u548c\\u5b66\\u4e60\\u72b6\\u6001\\u6309\\u9700\\u5c55\\u5f00\\u3002", escaped)

    def test_home_create_drawer_and_project_cards_keep_auxiliary_info_folded(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("create-project-summary-line", html)
        self.assertIn("project-card-subline", html)
        self.assertIn("project-open-action compact", html)
        self.assertIn("data-action-label", html)
        self.assertIn("\\u65b0\\u5efa\\u9879\\u76ee", escaped)
        self.assertIn("Word/PDF \\u6216\\u624b\\u52a8\\u5f55\\u5165", escaped)
        self.assertIn("\\u8d44\\u6599\\u4e0e\\u8bb0\\u5f55", escaped)
        self.assertIn("\\u6700\\u8fd1", escaped)
        self.assertNotIn("\\u5f55\\u5165\\u65b0\\u9700\\u6c42\\u3001\\u5bfc\\u5165 Word/PDF\\uff0c\\u521b\\u5efa\\u540e\\u518d\\u751f\\u6210\\u521b\\u4f5c\\u65b9\\u6848\\u3002", escaped)
        self.assertNotIn("\\u672c\\u673a\\u8349\\u7a3f", escaped)
        self.assertNotIn("\\u652f\\u6301\\u6587\\u6863\\u5bfc\\u5165", escaped)
        self.assertNotIn("3 \\u6b65\\u5f55\\u5165", escaped)

    def test_home_project_filter_counts_and_group_hints_are_compact(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("projectFilterCountText", html)
        self.assertIn("projectFilterSummaryText", html)
        self.assertIn("project-list-group-hint compact", html)
        self.assertIn("\\u67e5\\u770b\\uff1a", escaped)
        self.assertIn('parts.join(" \\xb7 ")', escaped)
        self.assertIn("\\u5df2\\u6536\\u8d77", escaped)
        self.assertIn("\\u5361\\u70b9\\u6062\\u590d", escaped)
        self.assertIn("\\u7b49\\u4f60\\u51b3\\u5b9a", escaped)
        self.assertNotIn("\\u9879\\u76ee\\u9636\\u6bb5\\uff1a", escaped)
        self.assertNotIn("\\uff0c\\u5df2\\u6536\\u8d77", escaped)
        self.assertNotIn("\\u4f18\\u5148\\u67e5\\u770b\\u505c\\u6b62\\u539f\\u56e0\\u3001\\u7f3a\\u5931\\u914d\\u7f6e\\u6216\\u5931\\u8d25\\u6062\\u590d\\u3002", escaped)
        self.assertNotIn("\\u9700\\u8981\\u5236\\u4f5c\\u4eba\\u51b3\\u5b9a\\uff1a\\u901a\\u8fc7\\u3001\\u4fee\\u6539\\u3001\\u91cd\\u751f\\u6210\\u6216\\u5b9a\\u7a3f\\u3002", escaped)

    def test_home_project_filters_separate_primary_and_advanced_logic(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn('data-filter-tier="primary"', html)
        self.assertIn('data-filter-tier="advanced"', html)
        self.assertIn("activeAdvancedProjectFilterCount", html)
        self.assertIn("projectAdvancedFilterStateText", html)
        self.assertIn("clearProjectAdvancedFilters", html)
        self.assertIn("\\u9ad8\\u7ea7\\u7b5b\\u9009\\u672a\\u542f\\u7528", escaped)
        self.assertIn("\\u6e05\\u9664\\u9ad8\\u7ea7\\u7b5b\\u9009", escaped)
        self.assertIn("\\u9ad8\\u7ea7\\u7b5b\\u9009\\u5df2\\u542f\\u7528", escaped)
        self.assertNotIn('if (learningFilter !== "all") parts.push(`学习：', html)
        self.assertNotIn('projectLearningFilter !== "all" ? learningLabel : "正式项目优先"', html)

    def test_home_project_filters_keep_test_review_counts_separate(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("function isTestProject", html)
        self.assertIn("function isPendingReviewProject", html)
        self.assertIn("project_kind", html)
        self.assertIn("isTestProject(p) && isPendingReviewProject(p)", html)
        self.assertIn("!isTestProject(p) && isPendingReviewProject(p)", html)
        self.assertIn("function projectMatchesFilter", html)
        self.assertIn('if (filter === "test") return isTestProject(p);', html)
        self.assertIn("return !p.archived && !isTestProject(p);", html)
        self.assertIn("return allProjects.filter(p => !isTestProject(p) && !p.archived);", html)
        self.assertIn("studioMetricReviewLabel", html)
        self.assertIn("task-mini-note", html)
        self.assertIn("含 ${testReviewCount} 项待审", html)
        self.assertIn("\\u6b63\\u5f0f\\u5f85\\u5ba1\\u6838", escaped)
        self.assertIn("\\u6d4b\\u8bd5\\u9879\\u76ee\\u6709", escaped)

    def test_home_task_focus_can_jump_to_final_decision_area(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("focusHomeTarget", html)
        self.assertIn('key === "final"', html)
        self.assertIn("return scrollToFinalReviewBox();", html)
        self.assertIn("focusHomeTarget(target);", html)

    def test_project_detail_ui_renders_stage_brief_panel(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("project_stage_brief", html)
        self.assertIn("renderProjectStageBrief", html)
        self.assertIn("project-stage-brief", html)
        self.assertIn("home-density-compact", html)
        self.assertIn("home-brief-label", html)
        self.assertIn(">原因<", html)
        self.assertIn(">下一步<", html)
        self.assertIn(">决策<", html)

    def test_project_detail_ui_renders_artifact_cabinet(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("renderArtifactCabinet", html)
        self.assertIn("artifact_groups", html)
        self.assertIn("artifact-cabinet", html)
        self.assertIn("renderArtifactOverview", html)
        self.assertIn("artifact-overview-strip", html)
        self.assertIn("artifact-latest-card", html)
        escaped = html.encode("unicode_escape").decode("ascii")
        self.assertIn("artifactButtonLabel", html)
        self.assertIn("renderArtifactLayers", html)
        self.assertIn("artifact_layers", html)
        self.assertIn("artifact-layer-stack", html)
        self.assertIn("artifact-layer-current", html)
        self.assertIn("artifact-layer-history", html)
        self.assertIn("artifact-layer-debug", html)
        self.assertIn("\\u5f53\\u524d\\u9636\\u6bb5\\u76f8\\u5173", escaped)
        self.assertIn("\\u5168\\u90e8\\u5386\\u53f2\\u4ea7\\u7269", escaped)
        self.assertIn("\\u8c03\\u8bd5\\u4e0e\\u81ea\\u52a8\\u5316\\u6570\\u636e", escaped)
        self.assertIn("\\u67e5\\u770b\\u521b\\u4f5c\\u65b9\\u6848", escaped)
        self.assertIn("\\u67e5\\u770b\\u6b4c\\u8bcd\\u5ba1\\u6838\\u7a3f", escaped)
        self.assertIn("\\u8bd5\\u542c\\u5019\\u9009\\u97f3\\u9891", escaped)
        self.assertIn("\\u67e5\\u770b\\u542c\\u5ba1\\u62a5\\u544a", escaped)
        self.assertIn("\\u67e5\\u770b\\u51fa\\u6b4c\\u4efb\\u52a1", escaped)
        self.assertIn("artifact-more-note", html)
        self.assertIn("\\u5df2\\u6536\\u8d77", escaped)
        self.assertIn("\\u6253\\u5f00\\u76f8\\u5173\\u6587\\u4ef6", escaped)
        self.assertIn("创作文本", html)
        self.assertIn("Suno 制作", html)
        self.assertIn("音频听审", html)
        self.assertIn("定稿归档", html)

    def test_project_detail_ui_renders_action_groups(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("renderActionGroups", html)
        self.assertIn("action_groups", html)
        self.assertIn("action-group", html)
        self.assertIn("toolboxActionLabels", html)
        self.assertIn("toolboxActionOrder", html)
        self.assertIn("sortToolboxActions", html)
        self.assertIn("renderToolboxActionControl", html)
        escaped = html.encode("unicode_escape").decode("ascii")
        self.assertIn("\\u4eba\\u5de5\\u5904\\u7406\\u5165\\u53e3", escaped)
        self.assertIn("\\u6062\\u590d\\u4e0e\\u6392\\u969c", escaped)
        self.assertIn("\\u624b\\u52a8\\u751f\\u6210\\u6574\\u7406", escaped)
        self.assertIn("\\u5916\\u90e8\\u6267\\u884c\\u5f52\\u6863", escaped)
        self.assertIn("\\u53bb\\u5ba1\\u6838\\u4e2d\\u5fc3", escaped)
        self.assertIn("\\u53bb\\u5b9a\\u7a3f\\u4e2d\\u5fc3", escaped)
        self.assertIn("\\u68c0\\u67e5\\u6267\\u884c\\u8ba1\\u5212", escaped)
        self.assertIn("\\u7ee7\\u7eed/\\u6062\\u590d\\u6d41\\u7a0b", escaped)
        self.assertIn("\\u6267\\u884c\\u7f51\\u9875\\u51fa\\u6b4c", escaped)

    def test_project_detail_exposes_feishu_mobile_status_and_recent_records(self) -> None:
        root = workflow.create_project(self.tmp, "mobile_status", "demo")
        state = load_state(root)
        state["stage"] = "suno_ranked"
        state["feishu_mobile"] = {
            "enabled": True,
            "review_type": "suno_audio",
            "decision": "回复“选择 01 定稿 / 重新生成音频 / 调整提示词：...”。",
            "summary": "等待手机端听审。",
            "candidate_count": 2,
            "updated_at": "2026-06-16T02:40:00",
        }
        save_state(root, state)
        communication_dir = root / "07_communication"
        communication_dir.mkdir(parents=True, exist_ok=True)
        (communication_dir / "feishu_mobile_messages.jsonl").write_text(
            json.dumps(
                {
                    "time": "2026-06-16T02:41:00",
                    "source": "feishu_mobile",
                    "message_id": "m1",
                    "type": "question",
                    "text": "现在需要我做什么？",
                    "reply": "请听审候选并选择最终版本。",
                    "provider": "mock_chat",
                },
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )

        detail = app_server.get_project_detail(self.tmp, root.name)

        status = detail["feishu_mobile"]
        self.assertTrue(status["enabled"])
        self.assertEqual(status["candidate_count"], 2)
        self.assertIn("选择 01 定稿", status["decision"])
        self.assertIn("项目助手：现在需要我做什么", status["reply_examples"])
        self.assertEqual(status["recent_messages"][0]["text"], "现在需要我做什么？")
        self.assertNotIn("api_key", json.dumps(status, ensure_ascii=False).lower())

    def test_home_review_workspace_has_feishu_mobile_status_card(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("feishuMobileStatus", html)
        self.assertIn("renderFeishuMobileStatus", html)
        self.assertIn("飞书移动入口", html)
        self.assertIn("手机端可回复", html)

    def test_feishu_connection_status_explains_runtime_health_and_network_fluctuation(self) -> None:
        config = json.loads((self.tmp / "config.yaml").read_text(encoding="utf-8"))
        config["feishu"]["event_listener"]["enabled"] = True
        (self.tmp / "config.yaml").write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
        status_path = self.tmp / ".ai_music_workflow_feishu_listener_status.json"
        status_path.write_text(
            json.dumps(
                {
                    "status": "running",
                    "mode": "app_polling",
                    "scope": "workspace",
                    "started_at": "2026-06-19T06:45:00",
                    "last_poll_at": "2026-06-19T06:51:27",
                    "last_success_at": "2026-06-19T06:51:27",
                    "processed_count": 2,
                    "last_error": {"type": "URLError", "message": "HTTP 502 Bad Gateway"},
                    "last_error_at": "2026-06-19T06:49:02",
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        with (
            patch.dict(
                os.environ,
                {"FEISHU_APP_ID": "test-app", "FEISHU_APP_SECRET": "test-secret", "FEISHU_CHAT_ID": "test-chat"},
            ),
            patch("ai_music_workflow.startup.importlib.util.find_spec", return_value=object()),
        ):
            status = app_server.get_feishu_connection_status(self.tmp)

        health = status["health"]
        self.assertEqual(health["state"], "network_fluctuation")
        self.assertEqual(health["tone"], "waiting")
        self.assertIn("临时网络波动", health["label"])
        self.assertIn("已恢复", health["summary"])
        self.assertIn("继续观察", health["next_action"])
        self.assertEqual(health["last_success_at"], "2026-06-19T06:51:27")
        self.assertEqual(health["last_error_at"], "2026-06-19T06:49:02")
        self.assertNotIn("test-secret", json.dumps(status, ensure_ascii=False).lower())
        self.assertNotIn("api_key", json.dumps(status, ensure_ascii=False).lower())

    def test_settings_feishu_page_renders_listener_health_panel(self) -> None:
        settings_html = app_server._SETTINGS_HTML

        for marker in [
            "renderFeishuListenerHealth",
            "监听健康",
            "正常轮询中",
            "临时网络波动",
            "监听已停止",
        ]:
            self.assertIn(marker, settings_html)

    def test_project_timeline_redacts_sensitive_values(self) -> None:
        fake_key = "sk" + "-proj-" + "abcdefghijklmnopqrstuvwxyz123456"
        timeline = app_server.build_project_timeline(
            {"stage": "created"},
            [
                {
                    "time": "2026-06-14T12:00:00",
                    "event": "project_chat_action",
                    "payload": {"action": {"reply_text": f"请检查 {fake_key}"}},
                }
            ],
        )

        text = json.dumps(timeline, ensure_ascii=False)
        self.assertIn("[已隐藏密钥]", text)
        self.assertNotIn("sk-proj-", text)

    def test_project_timeline_backfills_legacy_state_milestones(self) -> None:
        timeline = app_server.build_project_timeline(
            {
                "created_at": "2026-07-14T10:00:00",
                "stage": "suno_ranked",
                "strategy": {"provider": "deepseek", "docx": str(self.tmp / "strategy.docx")},
                "lyrics": {
                    "review_docx": str(self.tmp / "lyrics_candidates.docx"),
                    "final_docx": str(self.tmp / "lyrics_final.docx"),
                    "final_model": "doubao",
                },
                "suno": {
                    "prompt_docx": str(self.tmp / "suno_prompt_package.docx"),
                    "prompt_package": {"prompt_model": "doubao", "title": "demo song"},
                    "batches": [{"status": "fallback_created", "task_file": str(self.tmp / "browser_task.json")}],
                    "latest_report": str(self.tmp / "suno_selection_report.docx"),
                    "downloads": [{"candidate_number": 1, "title": "demo song", "path": str(self.tmp / "demo_01.mp3")}],
                },
            },
            [],
        )

        events = [item["event"] for item in timeline["items"]]
        self.assertIn("create_project", events)
        self.assertIn("make_strategy", events)
        self.assertIn("polish_lyrics", events)
        self.assertIn("apply_review", events)
        self.assertIn("make_suno_prompt", events)
        self.assertIn("generate_suno", events)
        self.assertIn("rank_suno", events)
        self.assertIn("deepseek", timeline["model_sources"])
        self.assertIn("doubao", timeline["model_sources"])

    def test_timeline_ui_empty_state_explains_future_auto_records(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("renderTimelineEmptyState", html)
        self.assertIn("timeline-empty-state", html)
        self.assertIn("make_strategy", html)
        self.assertIn("rank_suno", html)

    def test_project_timeline_uses_review_notes_when_notes_source_is_unreadable(self) -> None:
        unreadable_notes = ("?" * 2) + "V1" + ("?" * 8)
        timeline = app_server.build_project_timeline(
            {
                "stage": "lyrics_final_ready",
                "lyrics": {"review_notes": "use V1 as final lyrics"},
            },
            [
                {
                    "time": "2026-06-09T05:00:02",
                    "event": "apply_review",
                    "payload": {"notes_source": unreadable_notes, "model": "deepseek"},
                }
            ],
        )

        text = json.dumps(timeline, ensure_ascii=False)
        self.assertIn("use V1 as final lyrics", text)
        self.assertNotIn("??V1", text)

    def test_project_timeline_skips_unreadable_review_action_notes(self) -> None:
        unreadable_notes = ("?" * 2) + "V1" + ("?" * 8)
        timeline = app_server.build_project_timeline(
            {"stage": "lyrics_review_ready"},
            [
                {
                    "time": "2026-06-09T04:55:47",
                    "event": "feishu_event_review",
                    "payload": {
                        "message_id": "app_review_abc",
                        "stage": "lyrics_review_ready",
                        "action": {
                            "type": "lyrics_review_ignored",
                            "notes": unreadable_notes,
                            "reply_text": "Please use a clear review command.",
                        },
                    },
                }
            ],
        )

        text = json.dumps(timeline, ensure_ascii=False)
        self.assertIn("Please use a clear review command.", text)
        self.assertNotIn("??V1", text)

    def test_project_timeline_summarizes_key_decisions_for_producer(self) -> None:
        timeline = app_server.build_project_timeline(
            {"stage": "suno_final_approved"},
            [
                {
                    "time": "2026-06-19T09:00:00",
                    "event": "suno_final_selection_saved",
                    "payload": {
                        "stage": "suno_final_approved",
                        "notes": "选择01作为最终结果保存",
                        "selections": [{"candidate_number": 1, "title": "十轮战"}],
                        "final_dir": str(self.tmp / "06_final"),
                    },
                },
                {
                    "time": "2026-06-19T09:05:00",
                    "event": "archive_project_to_producer_library",
                    "payload": {
                        "archive_path": str(self.tmp / "producer_style_library" / "completed_projects" / "song"),
                        "learning": {"status": "skipped_requires_explicit_learning_approval"},
                    },
                },
            ],
        )

        final_decision = timeline["final_decision"]
        self.assertEqual(final_decision["event"], "archive_project_to_producer_library")
        self.assertIn("decision_summary", final_decision)
        self.assertEqual(final_decision["decision_summary"]["label"], "归档决定")
        self.assertIn("不写入学习记忆", final_decision["decision_summary"]["impact"])
        self.assertIn("已归档项目", timeline["decision_highlights"][-1]["label"])
        selection = timeline["decision_highlights"][0]
        self.assertEqual(selection["label"], "最终选择")
        self.assertIn("候选 01", selection["decision"])

    def test_project_timeline_unifies_app_feishu_and_learning_audit_trail(self) -> None:
        timeline = app_server.build_project_timeline(
            {"stage": "suno_final_approved"},
            [
                {
                    "time": "2026-06-20T10:00:00",
                    "event": "feishu_event_review",
                    "payload": {
                        "message_id": "app_review_abc",
                        "stage": "lyrics_review_ready",
                        "action": {"type": "lyrics_review_applied", "notes": "通过 V1"},
                    },
                },
                {
                    "time": "2026-06-20T10:05:00",
                    "event": "sync_feishu_workspace",
                    "payload": {
                        "message_id": "om_123",
                        "action": "suno_audio_review_notes_recorded",
                    },
                },
                {
                    "time": "2026-06-20T10:10:00",
                    "event": "submit_project_learning_review",
                    "payload": {"docx": str(self.tmp / "learning_review.docx")},
                },
                {
                    "time": "2026-06-20T10:20:00",
                    "event": "learning_review_approved",
                    "payload": {
                        "notes": "加入学习",
                        "profile_path": str(self.tmp / "producer_style_library" / "learning_profile.md"),
                    },
                },
            ],
        )

        audit = timeline["audit_summary"]
        self.assertEqual(audit["app_review_count"], 1)
        self.assertEqual(audit["feishu_review_count"], 1)
        self.assertEqual(audit["learning_decision_count"], 2)
        self.assertIn("App 内审核", audit["channels"])
        self.assertIn("飞书移动端", audit["channels"])
        self.assertIn("学习样本审核", audit["channels"])

        items_by_event = {item["event"]: item for item in timeline["items"]}
        self.assertEqual(items_by_event["feishu_event_review"]["channel_label"], "App 内审核")
        self.assertEqual(items_by_event["sync_feishu_workspace"]["channel_label"], "飞书移动端")
        self.assertEqual(items_by_event["learning_review_approved"]["decision_kind"], "学习样本")
        self.assertIn("会影响后续创作偏好", items_by_event["learning_review_approved"]["learning_effect"])
        self.assertEqual(timeline["final_decision"]["event"], "learning_review_approved")

    def test_timeline_ui_renders_audit_source_and_learning_effect(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("renderTimelineAuditSummary", html)
        self.assertIn("audit_summary", html)
        self.assertIn("channel_label", html)
        self.assertIn("decision_kind", html)
        self.assertIn("learning_effect", html)
        self.assertIn("来源渠道", html)
        self.assertIn("学习影响", html)

    def test_project_timeline_provides_filter_counts_and_tags(self) -> None:
        timeline = app_server.build_project_timeline(
            {"stage": "suno_final_approved"},
            [
                {"time": "2026-06-20T09:00:00", "event": "make_strategy", "payload": {"provider": "deepseek"}},
                {
                    "time": "2026-06-20T09:10:00",
                    "event": "feishu_event_review",
                    "payload": {"message_id": "app_review_1", "action": {"type": "lyrics_review_applied"}},
                },
                {
                    "time": "2026-06-20T09:20:00",
                    "event": "sync_feishu_workspace",
                    "payload": {"message_id": "om_1", "action": "suno_audio_review_notes_recorded"},
                },
                {"time": "2026-06-20T09:30:00", "event": "submit_project_learning_review", "payload": {}},
                {"time": "2026-06-20T09:40:00", "event": "generate_suno", "payload": {"status": "fallback_created"}},
                {"time": "2026-06-20T09:50:00", "event": "archive_project_to_producer_library", "payload": {}},
            ],
        )

        filters = {item["key"]: item for item in timeline["filters"]}
        self.assertEqual(filters["all"]["count"], 6)
        self.assertEqual(filters["review"]["count"], 3)
        self.assertEqual(filters["feishu"]["count"], 1)
        self.assertEqual(filters["learning"]["count"], 2)
        self.assertEqual(filters["model"]["count"], 1)
        self.assertEqual(filters["suno"]["count"], 2)
        self.assertEqual(filters["archive"]["count"], 1)

        items_by_event = {item["event"]: item for item in timeline["items"]}
        self.assertIn("app", items_by_event["feishu_event_review"]["filter_tags"])
        self.assertIn("review", items_by_event["feishu_event_review"]["filter_tags"])
        self.assertIn("feishu", items_by_event["sync_feishu_workspace"]["filter_tags"])
        self.assertIn("learning", items_by_event["submit_project_learning_review"]["filter_tags"])
        self.assertIn("suno", items_by_event["generate_suno"]["filter_tags"])

    def test_timeline_ui_has_filter_and_collapse_controls(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("timelineFilter", html)
        self.assertIn("timelineExpanded", html)
        self.assertIn("renderTimelineFilters", html)
        self.assertIn("setTimelineFilter", html)
        self.assertIn("toggleTimelineExpanded", html)
        self.assertIn("timeline-filter-chip", html)
        self.assertIn("timeline-expand-row", html)
        self.assertIn("只看", html)
        self.assertIn("展开全部", html)
        self.assertIn("收起时间线", html)

    def test_project_timeline_links_review_events_to_review_workspace_targets(self) -> None:
        timeline = app_server.build_project_timeline(
            {"stage": "learning_review_ready"},
            [
                {
                    "time": "2026-06-20T10:00:00",
                    "event": "feishu_event_review",
                    "payload": {"message_id": "app_review_1", "action": {"type": "lyrics_review_applied"}},
                },
                {
                    "time": "2026-06-20T10:05:00",
                    "event": "sync_feishu_workspace",
                    "payload": {"message_id": "om_1", "action": "suno_audio_review_notes_recorded"},
                },
                {"time": "2026-06-20T10:10:00", "event": "submit_project_learning_review", "payload": {}},
                {"time": "2026-06-20T10:20:00", "event": "suno_final_selection_saved", "payload": {}},
            ],
        )

        items_by_event = {item["event"]: item for item in timeline["items"]}
        self.assertEqual(items_by_event["feishu_event_review"]["review_target"], "lyrics")
        self.assertEqual(items_by_event["sync_feishu_workspace"]["review_target"], "audio")
        self.assertEqual(items_by_event["submit_project_learning_review"]["review_target"], "learning")
        self.assertEqual(items_by_event["suno_final_selection_saved"]["review_target"], "final")
        self.assertEqual(items_by_event["submit_project_learning_review"]["review_target_label"], "学习样本审核")

    def test_timeline_ui_can_jump_to_related_review_workspace_section(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("review_target", html)
        self.assertIn("review_target_label", html)
        self.assertIn("timelineJumpToReviewTarget", html)
        self.assertIn("timeline-review-link", html)
        self.assertIn("reviewBlockQueue", html)
        self.assertIn("reviewBlockLyrics", html)
        self.assertIn("reviewBlockSunoPackage", html)
        self.assertIn("reviewBlockAudio", html)
        self.assertIn("reviewBlockLearning", html)
        self.assertIn("reviewBlockFinal", html)
        self.assertIn('audio: ["reviewBlockAudio", "reviewBlockQueue"]', html)
        self.assertIn('suno_prompt: ["reviewBlockSunoPackage", "reviewBlockQueue"]', html)
        self.assertIn('learning: ["reviewBlockLearning", "reviewBlockQueue"]', html)
        self.assertIn('const block = node.id === "reviewBlockQueue" ? "center" : "start";', html)
        self.assertIn('node.scrollIntoView({behavior:"smooth", block});', html)
        self.assertIn("查看对应审核区", html)
        self.assertIn("timeline-review-highlight", html)
        self.assertIn("focusReviewTarget", html)
        self.assertIn("reviewTargetButtonLabel", html)
        self.assertIn('setConsoleView("review")', html)
        self.assertIn("buttonWithHelp(item.hint || (item.active ?", html)
        self.assertNotIn('onclick="reviewTaskAnchor(${JSON.stringify(item.target)})"', html)

    def test_app_server_projects_are_sorted_by_work_priority(self) -> None:
        normal = workflow.create_project(self.tmp, "alpha_song", "demo")
        review = workflow.create_project(self.tmp, "beta_song", "demo")
        blocked = workflow.create_project(self.tmp, "gamma_song", "demo")

        normal_state = load_state(normal)
        normal_state["stage"] = "strategy_ready"
        save_state(normal, normal_state)

        review_state = load_state(review)
        review_state["stage"] = "lyrics_review_ready"
        review_state["lyrics"]["top3"] = [{"version": "V1", "text": "demo"}]
        save_state(review, review_state)

        blocked_state = load_state(blocked)
        blocked_state["stage"] = "suno_browser_needs_attention"
        save_state(blocked, blocked_state)

        projects = app_server.list_projects(self.tmp)

        self.assertEqual([item["display_name"] for item in projects[:3]], ["gamma_song", "beta_song", "alpha_song"])
        self.assertEqual([item["project_bucket"] for item in projects[:3]], ["needs_attention", "review", "active"])
        self.assertLess(projects[0]["work_priority"], projects[1]["work_priority"])
        self.assertLess(projects[1]["work_priority"], projects[2]["work_priority"])

    def test_migration_backup_excludes_local_credentials_and_raw_config(self) -> None:
        root = workflow.create_project(self.tmp, "backup_song", "demo")
        secret_file = root / "03_lyrics" / "leaked_secret.md"
        secret_file.write_text("sk-test-secret-value-1234567890", encoding="utf-8")
        library = self.tmp / "producer_style_library" / "style_notes"
        library.mkdir(parents=True, exist_ok=True)
        (library / "note.md").write_text("副歌要有记忆点", encoding="utf-8")
        config = json.loads((self.tmp / "config.yaml").read_text(encoding="utf-8"))
        config["models"]["deepseek"]["api_key"] = "sk-test-deepseek-secret-123456"
        config["feishu"]["open_api"]["app_secret"] = "secret-value-123456789"
        config["feishu"]["open_api"]["app_id"] = "cli_secret_app_id"
        (self.tmp / "config.yaml").write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
        save_local_secrets(self.tmp, {"DEEPSEEK_API_KEY": "sk-test-local-secret-123456"})

        result = workflow.create_migration_backup(self.tmp)
        archive = Path(result["path"])

        self.assertTrue(archive.exists())
        with zipfile.ZipFile(archive) as zf:
            names = set(zf.namelist())
            joined = "\n".join(names)
            manifest = json.loads(zf.read("migration/backup_manifest.json").decode("utf-8"))
            config_reference = zf.read("migration/config_reference.json").decode("utf-8")
            readme = zf.read("migration/README_IMPORT.md").decode("utf-8")

        self.assertIn(f"projects/{root.name}/01_brief/brief.md", joined)
        self.assertIn("producer_style_library/style_notes/note.md", names)
        self.assertIn("migration/config_reference.json", names)
        self.assertIn("migration/README_IMPORT.md", names)
        self.assertNotIn(".ai_music_workflow.secrets.json", joined)
        self.assertNotIn(ENCRYPTED_LOCAL_SECRETS_FILENAME, joined)
        self.assertNotIn("config.yaml", names)
        self.assertNotIn("leaked_secret.md", joined)
        self.assertNotIn("sk-test", config_reference)
        self.assertIn("[需在新机器重新配置]", config_reference)
        self.assertIn("API Key", readme)
        self.assertGreaterEqual(result["skipped_count"], 1)
        self.assertTrue(any("leaked_secret.md" in item["path"] for item in manifest["skipped_files"]))

    def test_migration_backup_includes_custom_primary_library_without_path_config(self) -> None:
        from ai_music_workflow.producer_library_paths import library_paths_config_path, save_library_paths_config

        custom_library = self.tmp.parent / f"producer_library_{self.tmp.name}"
        try:
            save_library_paths_config(self.tmp, primary_path=str(custom_library), external_paths=[])
            note = custom_library / "style_notes" / "custom_note.md"
            note.parent.mkdir(parents=True, exist_ok=True)
            note.write_text("custom primary producer library note", encoding="utf-8")

            result = workflow.create_migration_backup(self.tmp)
            with zipfile.ZipFile(result["path"]) as zf:
                names = set(zf.namelist())
                joined = "\n".join(names)

            self.assertIn("producer_style_library/style_notes/custom_note.md", names)
            self.assertNotIn(library_paths_config_path(self.tmp).name, joined)
            self.assertNotIn(str(custom_library), joined)
        finally:
            shutil.rmtree(custom_library, ignore_errors=True)

    def test_import_migration_backup_restores_projects_and_library_without_overwrite(self) -> None:
        root = workflow.create_project(self.tmp, "import_source", "demo")
        library = self.tmp / "producer_style_library" / "style_notes"
        library.mkdir(parents=True, exist_ok=True)
        (library / "note.md").write_text("保留强 Hook", encoding="utf-8")
        archive = Path(workflow.create_migration_backup(self.tmp)["path"])
        target = self.tmp / "target_workspace"
        target.mkdir()

        result = workflow.import_migration_backup(target, str(archive))
        second = workflow.import_migration_backup(target, str(archive))

        self.assertTrue((target / "projects" / root.name / "project_state.json").exists())
        self.assertTrue((target / "producer_style_library" / "style_notes" / "note.md").exists())
        self.assertGreater(result["imported_count"], 0)
        self.assertEqual(second["imported_count"], 0)
        self.assertGreater(second["skipped_count"], 0)

    def test_desktop_app_readiness_and_manifest_exclude_local_data(self) -> None:
        package_dir = self.tmp / "ai_music_workflow"
        package_dir.mkdir(exist_ok=True)
        for filename in ("__main__.py", "pyinstaller_entry.py", "cli.py", "app_server.py", "workflow.py"):
            (package_dir / filename).write_text("# source\n", encoding="utf-8")
        (self.tmp / "config.example.yaml").write_text("models: []\n", encoding="utf-8")
        (self.tmp / "requirements.txt").write_text("fastapi\nuvicorn\n", encoding="utf-8")
        (self.tmp / "README.md").write_text("API Key 和 App Secret 不得随未来 App/安装包一起打包\n", encoding="utf-8")
        (self.tmp / "docs").mkdir(exist_ok=True)
        (self.tmp / "docs" / "DEVELOPMENT.md").write_text(
            "Public Development Guide\n\n## Desktop App Direction\n\n## Release Safety\n",
            encoding="utf-8",
        )
        (self.tmp / "docs" / "DESKTOP_APP_DECISION.md").write_text("Tauri + PyInstaller\n", encoding="utf-8")
        tauri_dir = self.tmp / "desktop_app_shell" / "src-tauri"
        (tauri_dir / "src").mkdir(parents=True, exist_ok=True)
        (self.tmp / "desktop_app_shell" / "scripts").mkdir(parents=True, exist_ok=True)
        (self.tmp / "desktop_app_shell" / "package.json").write_text('{"private":true}\n', encoding="utf-8")
        (self.tmp / "desktop_app_shell" / "scripts" / "start-backend-dev.ps1").write_text(
            "python -m ai_music_workflow serve-app --host 127.0.0.1 --port 8765 --no-open\n",
            encoding="utf-8",
        )
        (self.tmp / "desktop_app_shell" / "web").mkdir(parents=True, exist_ok=True)
        (self.tmp / "desktop_app_shell" / "web" / "index.html").write_text("<main>starting</main>\n", encoding="utf-8")
        (tauri_dir / "Cargo.toml").write_text("[package]\nname='shell'\nversion='0.1.0'\nedition='2021'\n", encoding="utf-8")
        (tauri_dir / "build.rs").write_text("fn main() {}\n", encoding="utf-8")
        (tauri_dir / "src" / "main.rs").write_text("fn main() {}\n", encoding="utf-8")
        (tauri_dir / "tauri.conf.json").write_text('{"productName":"AI Music Workflow"}\n', encoding="utf-8")
        (tauri_dir / "icons").mkdir(exist_ok=True)
        (tauri_dir / "icons" / "icon.ico").write_bytes(b"ico")
        (self.tmp / ".gitignore").write_text(
            "\n".join(
                [
                    ".ai_music_workflow.secrets.json",
                    ".ai_music_workflow.secrets.enc.json",
                    ".ai_music_workflow_workspace.json",
                    ".ai_music_workflow_model_health.json",
                    ".ai_music_workflow_library_paths.json",
                    "config.yaml",
                    "projects/",
                    "producer_style_library/",
                    "backups/",
                    "chrome_suno_profile/",
                    ".chrome-suno-automation-profile/",
                    ".app_deps/",
                    "desktop_launcher/",
                    "reports/pyinstaller/",
                    "tools/archive/",
                    "docs/INTERNAL_DEVELOPMENT_LOG.md",
                    "docs/2026-07-21-github-release-and-demo-video-plan.md",
                    ".git",
                    ".tmp_*",
                ]
            ),
            encoding="utf-8",
        )
        (self.tmp / ".ai_music_workflow.secrets.json").write_text('{"DEEPSEEK_API_KEY":"sk-test"}', encoding="utf-8")
        (self.tmp / "projects").mkdir(exist_ok=True)
        (self.tmp / "producer_style_library").mkdir(exist_ok=True)
        (self.tmp / "backups").mkdir(exist_ok=True)

        status = workflow.desktop_app_readiness(self.tmp)
        result = workflow.write_desktop_app_manifest(self.tmp)
        manifest = json.loads((self.tmp / "docs" / "desktop_app_packaging_manifest.json").read_text(encoding="utf-8"))

        self.assertTrue(status["ready"])
        self.assertEqual(status["launch_command"], "python -m ai_music_workflow serve-app")
        self.assertIn("Tauri", status["recommended_shape"])
        self.assertIn("PyInstaller", status["recommended_shape"])
        self.assertIn("projects/", status["must_exclude"])
        self.assertIn("producer_style_library/", status["must_exclude"])
        self.assertIn(".ai_music_workflow_library_paths.json", status["must_exclude"])
        self.assertIn(".ai_music_workflow.secrets.json", status["must_exclude"])
        self.assertIn(".ai_music_workflow.secrets.enc.json", status["must_exclude"])
        self.assertIn("desktop_launcher/", status["must_exclude"])
        self.assertIn("reports/pyinstaller/", status["must_exclude"])
        self.assertIn("tools/archive/", status["must_exclude"])
        self.assertIn("launcher", status)
        self.assertIn("desktop_app_shell/", status["package_include"])
        required_sources = status["checks"][0]["details"]["required"]
        self.assertIn("ai_music_workflow/pyinstaller_entry.py", required_sources)
        self.assertTrue(result["ready"])
        self.assertIn("ai_music_workflow/", manifest["package_include"])
        self.assertIn("desktop_app_shell/", manifest["package_include"])
        self.assertEqual(manifest["decision_doc"], "docs/DESKTOP_APP_DECISION.md")
        self.assertIn("Tauri", manifest["recommended_shape"])
        self.assertIn("config.yaml", manifest["must_exclude"])
        self.assertIn(".ai_music_workflow_library_paths.json", manifest["must_exclude"])
        self.assertIn("backups/", manifest["must_exclude"])
        self.assertIn("desktop_launcher/", manifest["must_exclude"])
        self.assertEqual(manifest["launcher"]["local_dir"], "desktop_launcher/")
        self.assertNotIn(str(self.tmp), json.dumps(manifest, ensure_ascii=False))
        self.assertNotIn("sk-test", json.dumps(manifest, ensure_ascii=False))

    def test_pyinstaller_backend_build_plan_uses_freeze_entry_and_report_dir(self) -> None:
        self._write_minimal_release_workspace()
        (self.tmp / "ai_music_workflow" / "assets").mkdir(exist_ok=True)

        result = workflow.build_pyinstaller_backend(self.tmp, run=False)
        command_text = " ".join(result["command"])

        self.assertEqual(result["status"], "planned")
        self.assertIn("ai_music_workflow_backend", result["name"])
        self.assertIn("ai_music_workflow/pyinstaller_entry.py", result["entry"])
        self.assertIn("reports/pyinstaller/dist", result["dist_dir"].replace("\\", "/"))
        self.assertIn("reports/pyinstaller/build", result["work_dir"].replace("\\", "/"))
        self.assertIn("reports/pyinstaller/", result["must_exclude"])
        self.assertIn("ai_music_workflow\\pyinstaller_entry.py", command_text)
        self.assertIn("ai_music_workflow\\assets", command_text)
        self.assertNotIn("config.yaml", command_text)
        self.assertNotIn("projects", command_text)
        self.assertNotIn("producer_style_library", command_text)

    def test_pyinstaller_backend_build_runs_command_and_reports_dist(self) -> None:
        self._write_minimal_release_workspace()
        (self.tmp / "ai_music_workflow" / "assets").mkdir(exist_ok=True)
        exe = self.tmp / "reports" / "pyinstaller" / "dist" / "ai_music_workflow_backend" / "ai_music_workflow_backend.exe"

        def fake_run(command, cwd, env, capture_output, text, encoding, errors):
            exe.parent.mkdir(parents=True, exist_ok=True)
            exe.write_text("exe", encoding="utf-8")
            return SimpleNamespace(returncode=0, stdout="built", stderr="")

        with patch("subprocess.run", side_effect=fake_run) as run:
            result = workflow.build_pyinstaller_backend(self.tmp, run=True)

        self.assertEqual(result["status"], "built")
        self.assertTrue(result["exe_exists"])
        self.assertGreater(result["file_count"], 0)
        self.assertGreater(result["dist_size_bytes"], 0)
        self.assertEqual(run.call_count, 1)
        self.assertIn("built", result["stdout"])

    def test_tauri_sidecar_readiness_reports_toolchain_and_backend(self) -> None:
        self._write_minimal_release_workspace()
        exe = self.tmp / "reports" / "pyinstaller" / "dist" / "ai_music_workflow_backend" / "ai_music_workflow_backend.exe"
        exe.parent.mkdir(parents=True, exist_ok=True)
        exe.write_text("exe", encoding="utf-8")

        def fake_which(name: str) -> str | None:
            return f"C:/tools/{name}.exe" if name in {"node", "npm"} else None

        with (
            patch("shutil.which", side_effect=fake_which),
            patch("ai_music_workflow.desktop_app.Path.home", return_value=self.tmp / "home"),
            patch.dict(
                os.environ,
                {
                    "USERPROFILE": str(self.tmp / "no_userprofile"),
                    "ProgramFiles": str(self.tmp / "pf"),
                    "ProgramFiles(x86)": str(self.tmp / "pfx86"),
                },
            ),
        ):
            result = workflow.tauri_sidecar_readiness(self.tmp)

        self.assertFalse(result["ready"])
        self.assertTrue(result["backend"]["exe_exists"])
        self.assertTrue(result["toolchain"]["node"]["ok"])
        self.assertTrue(result["toolchain"]["npm"]["ok"])
        self.assertFalse(result["toolchain"]["cargo"]["ok"])
        self.assertFalse(result["toolchain"]["msvc_linker"]["ok"])
        self.assertEqual(result["next_action"], "install_rust_cargo")
        self.assertIn("cargo", result["missing"])

    def test_tauri_sidecar_readiness_finds_cargo_in_default_user_install_path(self) -> None:
        self._write_minimal_release_workspace()
        exe = self.tmp / "reports" / "pyinstaller" / "dist" / "ai_music_workflow_backend" / "ai_music_workflow_backend.exe"
        exe.parent.mkdir(parents=True, exist_ok=True)
        exe.write_text("exe", encoding="utf-8")
        home = self.tmp / "home"
        cargo = home / ".cargo" / "bin" / "cargo.exe"
        cargo.parent.mkdir(parents=True, exist_ok=True)
        cargo.write_text("cargo", encoding="utf-8")

        def fake_which(name: str) -> str | None:
            return f"C:/tools/{name}.exe" if name in {"node", "npm", "link"} else None

        with patch("shutil.which", side_effect=fake_which), patch("ai_music_workflow.desktop_app.Path.home", return_value=home):
            result = workflow.tauri_sidecar_readiness(self.tmp)

        self.assertTrue(result["ready"])
        self.assertTrue(result["toolchain"]["cargo"]["ok"])
        self.assertTrue(result["toolchain"]["msvc_linker"]["ok"])
        self.assertEqual(result["toolchain"]["cargo"]["path"], str(cargo))
        self.assertEqual(result["next_action"], "run_tauri_dev")

    def test_tauri_sidecar_readiness_reports_missing_visual_cpp_build_tools(self) -> None:
        self._write_minimal_release_workspace()
        exe = self.tmp / "reports" / "pyinstaller" / "dist" / "ai_music_workflow_backend" / "ai_music_workflow_backend.exe"
        exe.parent.mkdir(parents=True, exist_ok=True)
        exe.write_text("exe", encoding="utf-8")

        def fake_which(name: str) -> str | None:
            return f"C:/tools/{name}.exe" if name in {"node", "npm", "cargo"} else None

        with patch("shutil.which", side_effect=fake_which), patch.dict(os.environ, {"ProgramFiles": str(self.tmp / "pf"), "ProgramFiles(x86)": str(self.tmp / "pfx86")}):
            result = workflow.tauri_sidecar_readiness(self.tmp)

        self.assertFalse(result["ready"])
        self.assertTrue(result["toolchain"]["cargo"]["ok"])
        self.assertFalse(result["toolchain"]["msvc_linker"]["ok"])
        self.assertEqual(result["next_action"], "install_visual_cpp_build_tools")
        self.assertIn("msvc_linker", result["missing"])

    def test_tauri_sidecar_readiness_finds_visual_studio_linker_install_path(self) -> None:
        self._write_minimal_release_workspace()
        exe = self.tmp / "reports" / "pyinstaller" / "dist" / "ai_music_workflow_backend" / "ai_music_workflow_backend.exe"
        exe.parent.mkdir(parents=True, exist_ok=True)
        exe.write_text("exe", encoding="utf-8")
        home = self.tmp / "home"
        cargo = home / ".cargo" / "bin" / "cargo.exe"
        cargo.parent.mkdir(parents=True, exist_ok=True)
        cargo.write_text("cargo", encoding="utf-8")
        program_files = self.tmp / "Program Files"
        linker = program_files / "Microsoft Visual Studio" / "18" / "Community" / "VC" / "Tools" / "MSVC" / "14.51.36231" / "bin" / "Hostx64" / "x64" / "link.exe"
        linker.parent.mkdir(parents=True, exist_ok=True)
        linker.write_text("link", encoding="utf-8")

        def fake_which(name: str) -> str | None:
            return f"C:/tools/{name}.exe" if name in {"node", "npm"} else None

        with (
            patch("shutil.which", side_effect=fake_which),
            patch("ai_music_workflow.desktop_app.Path.home", return_value=home),
            patch.dict(os.environ, {"ProgramFiles": str(program_files), "ProgramFiles(x86)": str(self.tmp / "x86")}),
        ):
            result = workflow.tauri_sidecar_readiness(self.tmp)

        self.assertTrue(result["ready"])
        self.assertEqual(result["toolchain"]["msvc_linker"]["path"], str(linker))
        self.assertEqual(result["next_action"], "run_tauri_dev")

    def test_tauri_shell_declares_backend_dev_autostart_without_secrets(self) -> None:
        repo = Path(__file__).resolve().parents[1]
        config = json.loads((repo / "desktop_app_shell" / "src-tauri" / "tauri.conf.json").read_text(encoding="utf-8"))
        command = config["build"]["beforeDevCommand"]
        script_path = repo / "desktop_app_shell" / "scripts" / "start-backend-dev.ps1"
        script = script_path.read_text(encoding="utf-8")

        self.assertIn("start-backend-dev.ps1", command)
        self.assertIn("serve-app", script)
        self.assertIn("Set-Location", script)
        self.assertIn("--host", script)
        self.assertIn("127.0.0.1", script)
        self.assertIn("--port", script)
        self.assertIn("8765", script)
        self.assertIn("--no-open", script)
        self.assertIn("AI_MUSIC_WORKFLOW_PYTHON", script)
        self.assertEqual(config["build"]["frontendDist"], "../web")
        self.assertTrue(config["bundle"]["active"])
        self.assertEqual(config["bundle"]["targets"], ["nsis"])
        self.assertEqual(
            config["bundle"]["resources"]["../../reports/pyinstaller/dist/ai_music_workflow_backend"],
            "backend",
        )
        self.assertTrue((repo / "desktop_app_shell" / "web" / "index.html").exists())
        for forbidden in ("API_KEY", "APP_SECRET", "sk-", "ark-", "xai-", "apikey-"):
            self.assertNotIn(forbidden, script)

    def test_tauri_shell_has_backend_process_manager_for_packaged_app(self) -> None:
        repo = Path(__file__).resolve().parents[1]
        source = (repo / "desktop_app_shell" / "src-tauri" / "src" / "main.rs").read_text(encoding="utf-8")

        self.assertIn("BackendProcess", source)
        self.assertIn("impl Drop for BackendProcess", source)
        self.assertIn("Command::new", source)
        self.assertIn("serve-app", source)
        self.assertIn("on_window_event", source)
        self.assertIn("CloseRequested", source)
        self.assertIn("resource_dir", source)
        self.assertIn("backend_resource_candidates", source)
        self.assertIn("app_data_dir", source)
        self.assertIn("--host", source)
        self.assertIn("127.0.0.1", source)
        self.assertIn("--port", source)
        self.assertIn("8765", source)
        self.assertIn("--no-open", source)
        self.assertIn(".kill()", source)
        for forbidden in ("API_KEY", "APP_SECRET", "sk-", "ark-", "xai-", "apikey-"):
            self.assertNotIn(forbidden, source)

    def test_desktop_workspace_selection_writes_local_restart_pointer(self) -> None:
        target = self.tmp / "chosen_workspace"
        target.mkdir()

        result = workflow.save_desktop_workspace_selection(self.tmp, str(target))
        pointer = self.tmp / ".ai_music_workflow_workspace.json"
        saved = json.loads(pointer.read_text(encoding="utf-8"))
        status = workflow.desktop_workspace_selection_status(self.tmp)

        self.assertEqual(result["status"], "saved")
        self.assertTrue(result["restart_required"])
        self.assertEqual(Path(result["selected_workspace"]), target.resolve())
        self.assertEqual(Path(saved["selected_workspace"]), target.resolve())
        self.assertEqual(Path(status["selected_workspace"]), target.resolve())
        self.assertTrue(status["pointer_exists"])
        self.assertTrue(status["local_only"])
        self.assertIn(".ai_music_workflow_workspace.json", workflow.desktop_app_readiness(self.tmp)["must_exclude"])
        for forbidden in ("API_KEY", "APP_SECRET", "sk-", "ark-", "xai-", "apikey-"):
            self.assertNotIn(forbidden, pointer.read_text(encoding="utf-8"))

    def test_desktop_workspace_selection_rejects_missing_path(self) -> None:
        with self.assertRaisesRegex(ValueError, "workspace path does not exist"):
            workflow.save_desktop_workspace_selection(self.tmp, str(self.tmp / "missing_workspace"))

    def test_tauri_shell_reads_workspace_pointer_before_appdata_fallback(self) -> None:
        repo = Path(__file__).resolve().parents[1]
        source = (repo / "desktop_app_shell" / "src-tauri" / "src" / "main.rs").read_text(encoding="utf-8")

        self.assertIn("WORKSPACE_POINTER_FILE", source)
        self.assertIn("workspace_from_pointer", source)
        self.assertIn("selected_workspace", source)
        self.assertLess(source.index("workspace_from_pointer"), source.index("create_dir_all"))
        for forbidden in ("API_KEY", "APP_SECRET", "sk-", "ark-", "xai-", "apikey-"):
            self.assertNotIn(forbidden, source)

    def test_desktop_workspace_smoke_check_reports_appdata_pointer_and_env_override(self) -> None:
        app_data = self.tmp / "appdata_workspace"
        app_data.mkdir()
        chosen = self.tmp / "chosen_workspace"
        chosen.mkdir()
        env_workspace = self.tmp / "env_workspace"
        env_workspace.mkdir()
        workflow.save_desktop_workspace_selection(app_data, str(chosen))

        result = workflow.desktop_workspace_smoke_check(app_data, env_workspace=str(env_workspace))
        scenarios = {item["key"]: item for item in result["scenarios"]}

        self.assertTrue(result["ready"])
        self.assertEqual(Path(scenarios["default_appdata"]["resolved_workspace"]), app_data.resolve())
        self.assertEqual(scenarios["default_appdata"]["source"], "appdata_fallback")
        self.assertEqual(Path(scenarios["saved_pointer"]["resolved_workspace"]), chosen.resolve())
        self.assertEqual(scenarios["saved_pointer"]["source"], "workspace_pointer")
        self.assertEqual(Path(scenarios["env_override"]["resolved_workspace"]), env_workspace.resolve())
        self.assertEqual(scenarios["env_override"]["source"], "environment_override")
        self.assertTrue(all(item["ok"] for item in result["scenarios"]))
        self.assertTrue(result["local_only"])
        self.assertNotIn("API_KEY", json.dumps(result, ensure_ascii=False))

    def test_desktop_workspace_smoke_check_waits_for_health_endpoint(self) -> None:
        app_data = self.tmp / "appdata_workspace"
        app_data.mkdir()

        class HealthHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                if self.path != "/api/health":
                    self.send_response(404)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"status":"ok"}')

            def log_message(self, format: str, *args: object) -> None:
                return

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), HealthHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            health_url = f"http://127.0.0.1:{server.server_port}/api/health"
            result = workflow.desktop_workspace_smoke_check(app_data, health_url=health_url, health_timeout_seconds=2)
        finally:
            server.shutdown()
            server.server_close()

        self.assertTrue(result["ready"])
        self.assertEqual(result["health"]["status"], "ok")
        self.assertEqual(result["health"]["source"], health_url)
        self.assertGreaterEqual(result["health"]["attempts"], 1)

    def test_cli_exposes_desktop_workspace_smoke_check_command(self) -> None:
        repo = Path(__file__).resolve().parents[1]
        source = (repo / "ai_music_workflow" / "cli.py").read_text(encoding="utf-8")

        self.assertIn("desktop-workspace-smoke-check", source)
        self.assertIn("app-data-dir", source)
        self.assertIn("env-workspace", source)
        self.assertIn("health-url", source)

    def test_release_safety_check_scans_distributable_files(self) -> None:
        self._write_minimal_release_workspace()

        result = workflow.release_safety_check(self.tmp, write_report=True)
        report = self.tmp / "docs" / "release_safety_report.json"

        self.assertTrue(result["ready"])
        self.assertTrue(report.exists())
        self.assertIn("secret_scan", {item["key"] for item in result["checks"]})
        self.assertIn("runtime_security", {item["key"] for item in result["checks"]})
        self.assertIn("docs/desktop_app_packaging_manifest.json", result["scanned_files"])
        self.assertIn("start_local_console.cmd", result["scanned_files"])
        self.assertIn("desktop_app_shell/src-tauri/tauri.conf.json", result["scanned_files"])
        self.assertIn("desktop_app_shell/src-tauri/src/main.rs", result["scanned_files"])
        self.assertIn("desktop_app_shell/web/index.html", result["scanned_files"])
        self.assertNotIn(".ai_music_workflow.secrets.json", "\n".join(result["scanned_files"]))

    def test_release_safety_check_preserves_manifest(self) -> None:
        self._write_minimal_release_workspace()
        manifest = self.tmp / "docs" / "desktop_app_packaging_manifest.json"
        before = manifest.read_bytes() + b"\n"
        manifest.write_bytes(before)

        result = workflow.release_safety_check(self.tmp)

        self.assertTrue(result["ready"])
        self.assertEqual(manifest.read_bytes(), before)
        self.assertFalse((self.tmp / "docs" / "release_safety_report.json").exists())

    def test_release_safety_check_rejects_unsafe_manifest_without_repair(self) -> None:
        self._write_minimal_release_workspace()
        manifest = self.tmp / "docs" / "desktop_app_packaging_manifest.json"
        data = json.loads(manifest.read_text(encoding="utf-8"))
        data["package_include"].append("config.yaml")
        data["must_exclude"].remove("config.yaml")
        data["runtime_security"]["local_api_token"] = "disabled"
        manifest.write_text(json.dumps(data), encoding="utf-8")
        before = manifest.read_bytes()

        result = workflow.release_safety_check(self.tmp, write_report=True)
        checks = {item["key"]: item for item in result["checks"]}

        self.assertFalse(result["ready"])
        for key in ("sensitive_files_excluded", "must_exclude_boundaries", "runtime_security"):
            self.assertFalse(checks[key]["ok"], key)
        self.assertEqual(manifest.read_bytes(), before)
        report = json.loads((self.tmp / "docs" / "release_safety_report.json").read_text(encoding="utf-8"))
        self.assertFalse(report["ready"])

    def test_release_safety_check_rejects_missing_or_invalid_manifest(self) -> None:
        self._write_minimal_release_workspace()
        manifest = self.tmp / "docs" / "desktop_app_packaging_manifest.json"
        for content in (None, "{", "[]"):
            with self.subTest(content=content):
                if content is None:
                    manifest.unlink()
                else:
                    manifest.write_text(content, encoding="utf-8")

                result = workflow.release_safety_check(self.tmp)

                self.assertFalse(result["ready"])
                if content is None:
                    self.assertFalse(manifest.exists())
                else:
                    self.assertEqual(manifest.read_text(encoding="utf-8"), content)

    def test_release_safety_check_flags_git_tracked_local_only_files(self) -> None:
        self._write_minimal_release_workspace()

        result = workflow.release_safety_check(
            self.tmp,
            tracked_files=[
                "README.md",
                "config.yaml",
                "tools/archive/legacy_launchers/start_old.cmd",
            ],
        )
        check_map = {item["key"]: item for item in result["checks"]}

        self.assertFalse(result["ready"])
        self.assertFalse(check_map["tracked_release_boundary"]["ok"])
        self.assertIn("config.yaml", check_map["tracked_release_boundary"]["details"]["tracked_forbidden"])
        self.assertIn(
            "tools/archive/legacy_launchers/start_old.cmd",
            check_map["tracked_release_boundary"]["details"]["tracked_forbidden"],
        )

    def test_release_safety_check_scans_root_launcher_for_local_paths(self) -> None:
        self._write_minimal_release_workspace()
        local_python = "C:" + "\\Users\\Administrator\\python.exe"
        (self.tmp / "start_local_console.cmd").write_text(
            f'set "PYTHON_EXE={local_python}"\n',
            encoding="utf-8",
        )

        result = workflow.release_safety_check(self.tmp)
        check_map = {item["key"]: item for item in result["checks"]}

        self.assertFalse(result["ready"])
        self.assertFalse(check_map["absolute_path_scan"]["ok"])
        self.assertIn("start_local_console.cmd", {hit["file"] for hit in result["absolute_path_hits"]})

    def test_release_safety_check_scans_new_markdown_docs(self) -> None:
        self._write_minimal_release_workspace()
        (self.tmp / "docs" / "GITHUB_RELEASE_CHECKLIST.md").write_text(
            "Release checklist uses relative paths only.\n",
            encoding="utf-8",
        )

        result = workflow.release_safety_check(self.tmp)

        self.assertIn("docs/GITHUB_RELEASE_CHECKLIST.md", result["scanned_files"])
        self.assertTrue(result["ready"])

    def test_release_safety_check_skips_local_only_docs(self) -> None:
        self._write_minimal_release_workspace()
        (self.tmp / "docs" / "INTERNAL_DEVELOPMENT_LOG.md").write_text(
            "Internal log with local path C:\\private\\secret.txt\n",
            encoding="utf-8",
        )
        (self.tmp / "docs" / "2026-07-21-github-release-and-demo-video-plan.md").write_text(
            "Private filming notes C:\\private\\video.txt\n",
            encoding="utf-8",
        )

        result = workflow.release_safety_check(self.tmp)

        self.assertNotIn("docs/INTERNAL_DEVELOPMENT_LOG.md", result["scanned_files"])
        self.assertNotIn("docs/2026-07-21-github-release-and-demo-video-plan.md", result["scanned_files"])
        self.assertTrue(result["ready"])

    def test_release_safety_check_flags_secret_and_absolute_path(self) -> None:
        self._write_minimal_release_workspace()
        live_key = "sk" + "-liveabcdefghijklmnopqrstuvwxyz123456"
        (self.tmp / "ai_music_workflow" / "leak.py").write_text(
            f'API_KEY = "{live_key}"\n'
            f'LOCAL_PATH = "{self.tmp}\\private\\file.txt"\n',
            encoding="utf-8",
        )

        result = workflow.release_safety_check(self.tmp)
        check_map = {item["key"]: item for item in result["checks"]}

        self.assertFalse(result["ready"])
        self.assertFalse(check_map["secret_scan"]["ok"])
        self.assertFalse(check_map["absolute_path_scan"]["ok"])
        self.assertNotIn(live_key, json.dumps(result, ensure_ascii=False))
        self.assertNotIn(str(self.tmp), json.dumps(result, ensure_ascii=False))

    def test_release_safety_check_allows_generic_local_path_words(self) -> None:
        self._write_minimal_release_workspace()
        (self.tmp / "docs" / "DEVELOPMENT.md").write_text(
            "Installed files appeared under a temporary local install-test directory.\n",
            encoding="utf-8",
        )
        (self.tmp / "ai_music_workflow" / "app_pages.py").write_text(
            'placeholder="例如选择一个新的本地工作区文件夹路径"\n',
            encoding="utf-8",
        )

        result = workflow.release_safety_check(self.tmp)
        check_map = {item["key"]: item for item in result["checks"]}

        self.assertTrue(check_map["absolute_path_scan"]["ok"])
        self.assertEqual(result["absolute_path_hits"], [])

    def test_desktop_launcher_installer_writes_local_only_script(self) -> None:
        python_exe = "C:" + "\\LocalPython\\python.exe"
        result = workflow.install_desktop_launcher(self.tmp, python_exe=python_exe)
        launcher = Path(result["path"])
        script = launcher.read_text(encoding="utf-8")

        self.assertTrue(launcher.exists())
        self.assertIn("desktop_launcher", str(launcher))
        self.assertIn("serve-app --host 127.0.0.1 --port 8765 --no-open", script)
        self.assertIn(python_exe, script)
        self.assertIn("http://127.0.0.1:8765", script)
        self.assertNotIn("sk-test", script)
        status = workflow.desktop_launcher_status(self.tmp)
        self.assertTrue(status["installed"])
        self.assertTrue(status["local_only"])

    def test_local_launchers_require_current_runtime_health_marker(self) -> None:
        repo = Path(__file__).resolve().parents[1]
        root_launcher = (repo / "start_local_console.cmd").read_text(encoding="utf-8")
        generated = workflow.install_desktop_launcher(self.tmp, python_exe=sys.executable)
        desktop_launcher = Path(generated["path"]).read_text(encoding="utf-8")
        tauri_main = (repo / "desktop_app_shell" / "src-tauri" / "src" / "main.rs").read_text(encoding="utf-8")

        for script in (root_launcher, desktop_launcher):
            self.assertIn("/api/health", script)
            self.assertIn("runtime_token", script)
            self.assertIn("ai_music_workflow_console", script)
            self.assertIn("OPEN_URL", script)
            self.assertIn("?v=", script)

        self.assertIn("GET /api/health HTTP/1.1", tauri_main)
        self.assertIn("read_to_string", tauri_main)
        self.assertIn("ai_music_workflow_console", tauri_main)
        self.assertNotIn('TcpStream::connect(format!("{}:{}", BACKEND_HOST, BACKEND_PORT)).is_ok()', tauri_main)
        self.assertNotRegex(root_launcher, r"[A-Za-z]:\\")

    def test_app_server_setup_status_summarizes_readiness(self) -> None:
        with patch("ai_music_workflow.app_server._is_port_open", return_value=False):
            status = app_server.get_setup_status(self.tmp)

        keys = {item["key"] for item in status["sections"]}
        self.assertEqual(keys, {"models", "feishu", "suno", "audio", "library", "backup", "desktop_app", "maintenance"})
        self.assertIn(status["overall"], {"ready", "setup_needed"})
        self.assertTrue(status["checklist"])
        self.assertIn("real_active_count", status["models"])
        self.assertIn("health", status["models"])
        self.assertIn("config_guides", status["models"])
        self.assertIn("rows", status["models"])
        self.assertIn("learning_center", status)
        self.assertIn("backup", status)
        self.assertIn("safe_note", status["backup"])
        self.assertIn("desktop_app", status)
        self.assertIn("must_exclude", status["desktop_app"])
        self.assertIn("launcher", status["desktop_app"])
        self.assertIn("workspace_selection", status["desktop_app"])
        self.assertTrue(status["desktop_app"]["workspace_selection"]["local_only"])
        self.assertIn("record_count", status["learning_center"])
        self.assertFalse(status["suno"]["chrome_ready"])
        self.assertIn("local_qa", status)
        self.assertIn("playwright_installed", status["local_qa"])
        self.assertIn("chromium_ready", status["local_qa"])
        self.assertIn("screenshot_check_ready", status["local_qa"])
        self.assertIn("maintenance", status)
        self.assertEqual(status["maintenance"]["local_qa"], status["local_qa"])
        suno_section = next(item for item in status["sections"] if item["key"] == "suno")
        self.assertEqual(suno_section["label"], "需要出歌时再打开")

    def test_app_server_maintenance_status_contains_local_qa_tools(self) -> None:
        with patch("ai_music_workflow.app_server._playwright_dependency_status") as dependency:
            dependency.return_value = {
                "playwright_installed": True,
                "chromium_ready": True,
                "screenshot_check_ready": True,
                "install_hint": "",
            }
            status = app_server.get_setup_status(self.tmp)
            direct = app_server.get_maintenance_status(self.tmp)

        local_qa = status["local_qa"]
        self.assertTrue(local_qa["screenshot_check_ready"])
        maintenance = status["maintenance"]
        self.assertEqual(maintenance["local_qa"]["screenshot_check_ready"], True)
        self.assertIn("local_qa", direct)
        self.assertIn("desktop_app", direct)
        self.assertIn("reports", direct)
        self.assertTrue(direct["local_qa"]["screenshot_check_ready"])
        maintenance_section = next(item for item in status["sections"] if item["key"] == "maintenance")
        self.assertEqual(maintenance_section["label"], "诊断工具可用")
        self.assertEqual(maintenance_section["action"], "showMaintenanceGuide")

    def test_report_maintenance_archives_temp_reports_without_pyinstaller(self) -> None:
        reports = self.tmp / "reports"
        reports.mkdir()
        (reports / "tauri_dev_err.log").write_text("debug error\n", encoding="utf-8")
        (reports / "product_design_settings_ui_audit_20260615.md").write_text("audit\n", encoding="utf-8")
        console_layout = reports / "console_layout"
        old_run = console_layout / "20260615_010000"
        latest_run = console_layout / "20260617_010000"
        old_run.mkdir(parents=True)
        latest_run.mkdir(parents=True)
        (old_run / "layout_report.md").write_text("old\n", encoding="utf-8")
        (latest_run / "layout_report.md").write_text("latest\n", encoding="utf-8")
        selected_layout = reports / "selected_project_layout" / "20260618_010000"
        selected_layout.mkdir(parents=True)
        (selected_layout / "layout_report.md").write_text("selected\n", encoding="utf-8")
        pyinstaller = reports / "pyinstaller" / "dist"
        pyinstaller.mkdir(parents=True)
        (pyinstaller / "backend.exe").write_text("exe\n", encoding="utf-8")

        status = workflow.report_maintenance_status(self.tmp, keep_latest_console=1)
        self.assertEqual(status["temp_file_count"], 2)
        self.assertEqual(status["old_console_layout_count"], 1)
        self.assertTrue(status["protected"]["pyinstaller"])
        self.assertEqual(Path(status["latest_selected_project_layout_path"]), selected_layout.resolve())
        self.assertEqual(Path(status["latest_selected_project_layout_report"]), (selected_layout / "layout_report.md").resolve())

        result = workflow.archive_maintenance_reports(self.tmp, keep_latest_console=1)
        self.assertEqual(result["status"], "archived")
        archive_root = Path(result["archive_path"])
        self.assertTrue((archive_root / "tauri_dev_err.log").exists())
        self.assertTrue((archive_root / "product_design_settings_ui_audit_20260615.md").exists())
        self.assertTrue((archive_root / "console_layout" / "20260615_010000" / "layout_report.md").exists())
        self.assertTrue((reports / "console_layout" / "20260617_010000" / "layout_report.md").exists())
        self.assertTrue((reports / "pyinstaller" / "dist" / "backend.exe").exists())
        self.assertFalse((reports / "tauri_dev_err.log").exists())

    def test_app_server_report_maintenance_routes_and_ui_entry(self) -> None:
        source = Path(app_server.__file__).read_text(encoding="utf-8")
        self.assertIn('/api/maintenance/reports', source)
        self.assertIn('/api/maintenance/reports/archive', source)
        self.assertIn('/api/settings/maintenance', source)
        self.assertIn("报告归档", app_server._SETTINGS_HTML)
        self.assertIn("archiveMaintenanceReports", app_server._SETTINGS_HTML)
        self.assertIn('/api/console/selected-project-check', source)
        self.assertIn("selectedProjectScreenshotCheck", app_server._SETTINGS_HTML)
        self.assertIn("selectedProjectQaName", app_server._SETTINGS_HTML)
        self.assertIn("renderSelectedProjectQaCard", app_server._SETTINGS_HTML)
        self.assertIn("copySelectedProjectQaCommand", app_server._SETTINGS_HTML)
        self.assertIn("openLatestSelectedProjectReport", app_server._SETTINGS_HTML)
        self.assertIn("loadMaintenanceReportsStatus", app_server._SETTINGS_HTML)

    def test_feishu_listener_status_explains_missing_items_and_next_action(self) -> None:
        config = load_config(self.tmp)
        config["feishu"]["open_api"]["enabled"] = True
        config["feishu"]["event_listener"] = {"enabled": True, "auto_start": True, "mode": "long_connection"}

        with patch("ai_music_workflow.startup.importlib.util.find_spec", return_value=None):
            status = startup.feishu_listener_status(config)

        self.assertFalse(status["ready"])
        self.assertEqual(status["status_text"], "缺少配置")
        self.assertIn("飞书 App ID", status["missing_labels"])
        self.assertIn("飞书 App Secret", status["missing_labels"])
        self.assertIn("审核群 Chat ID", status["missing_labels"])
        self.assertIn("飞书长连接 SDK", status["missing_labels"])
        self.assertIn("先补齐", status["next_action"])
        self.assertTrue(status["checks"])
        self.assertNotIn("secret_test", json.dumps(status, ensure_ascii=False))

    def test_feishu_listener_status_detects_project_local_app_deps_sdk(self) -> None:
        deps_root = self.tmp / ".app_deps"
        package = deps_root / "lark_oapi"
        package.mkdir(parents=True)
        (package / "__init__.py").write_text("# local sdk marker\n", encoding="utf-8")
        config = load_config(self.tmp)
        config["feishu"]["open_api"]["enabled"] = True
        config["feishu"]["open_api"]["app_id"] = "${FEISHU_APP_ID}"
        config["feishu"]["open_api"]["app_secret"] = "${FEISHU_APP_SECRET}"
        config["feishu"]["open_api"]["receive_id"] = "${FEISHU_CHAT_ID}"
        config["feishu"]["event_listener"] = {"enabled": True, "auto_start": True, "mode": "long_connection"}
        save_local_secrets(
            self.tmp,
            {
                "FEISHU_APP_ID": "cli_test",
                "FEISHU_APP_SECRET": "secret_test",
                "FEISHU_CHAT_ID": "oc_test",
            },
        )

        status = startup.feishu_listener_status(config, workspace=self.tmp)

        self.assertTrue(status["sdk_installed"])
        self.assertTrue(status["ready"])
        self.assertNotIn("lark-oapi", status["missing"])

    def test_app_server_feishu_status_and_start_action_are_safe_without_project(self) -> None:
        status = app_server.get_feishu_connection_status(self.tmp)
        start_result = app_server.start_feishu_listener_background(self.tmp, "")

        self.assertIn("status_text", status["listener"])
        self.assertIn(start_result["status"], {"not_ready", "started"})
        if start_result["status"] == "started":
            self.assertEqual(start_result["project"], "__workspace__")
            self.assertEqual(start_result["runtime"]["mode"], "app_polling")
            self.assertEqual(start_result["runtime"]["scope"], "workspace")
        self.assertNotIn("App Secret", json.dumps(start_result, ensure_ascii=False))

    def test_app_server_feishu_runtime_status_treats_app_polling_as_running(self) -> None:
        runtime_path = self.tmp / ".ai_music_workflow_feishu_listener_status.json"
        runtime_path.write_text(
            json.dumps(
                {
                    "status": "running",
                    "mode": "app_polling",
                    "scope": "workspace",
                    "project": "__workspace__",
                    "started_at": "2026-06-17T06:00:00",
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        status = app_server.get_feishu_connection_status(self.tmp)

        self.assertEqual(status["runtime"]["status"], "running")
        self.assertEqual(status["runtime"]["mode"], "app_polling")
        self.assertEqual(status["runtime"]["scope"], "workspace")
        self.assertEqual(status["runtime"]["project"], "__workspace__")
        self.assertEqual(status["runtime"]["label"], "运行中")

    def test_console_feishu_settings_exposes_check_and_start_controls(self) -> None:
        for html in (app_server._INDEX_HTML, app_server._SETTINGS_HTML):
            self.assertIn("checkFeishuConnection", html)
            self.assertIn("startFeishuListener", html)
            self.assertIn("检查飞书连接", html)
            self.assertIn("启动飞书监听", html)
            self.assertIn("最近收到消息", html)

    def test_feishu_settings_makes_listener_start_the_primary_action(self) -> None:
        self.assertIn(
            '{label:"启动飞书监听", action:"startFeishuListener", primary:true',
            app_server._SETTINGS_HTML,
        )
        self.assertIn(
            "飞书监听会在 App 后端运行",
            app_server._SETTINGS_HTML,
        )
        self.assertIn("项目助手：现在项目到哪一步了", app_server._SETTINGS_HTML)
        self.assertIn("飞书消息格式", app_server._SETTINGS_HTML)
        self.assertIn("修改意见：副歌更燃一点，加入更强战斗感", app_server._SETTINGS_HTML)
        self.assertIn("选择 01 定稿", app_server._SETTINGS_HTML)
        self.assertIn("不要在飞书消息里发送 API Key", app_server._SETTINGS_HTML)

    def test_app_server_auto_starts_workspace_feishu_listener_on_app_startup(self) -> None:
        source = Path(app_server.__file__).read_text(encoding="utf-8")

        self.assertIn("auto_start_feishu_listener_on_startup", source)
        self.assertIn("start_feishu_listener_background(workspace, \"\")", source)

    def test_sync_feishu_workspace_routes_replies_by_latest_project_push(self) -> None:
        first = workflow.create_project(self.tmp, "feishu_route_alpha", "demo")
        second = workflow.create_project(self.tmp, "feishu_route_beta", "demo")
        for root in (first, second):
            state = load_state(root)
            state["stage"] = "lyrics_review_ready"
            state["feishu_sync"] = {"last_seen_create_time": "100", "last_seen_message_id": "old"}
            save_state(root, state)
        payload = {
            "data": {
                "items": [
                    {
                        "message_id": "alpha_app",
                        "create_time": "101",
                        "msg_type": "text",
                        "sender": {"sender_type": "app"},
                        "body": {"content": json.dumps({"text": f"项目：{first.name}\n阶段：歌词审核"}, ensure_ascii=False)},
                    },
                    {
                        "message_id": "alpha_user",
                        "create_time": "102",
                        "msg_type": "text",
                        "sender": {"sender_type": "user"},
                        "body": {"content": json.dumps({"text": "alpha feedback"}, ensure_ascii=False)},
                    },
                    {
                        "message_id": "beta_app",
                        "create_time": "103",
                        "msg_type": "text",
                        "sender": {"sender_type": "app"},
                        "body": {"content": json.dumps({"text": f"项目：{second.name}\n阶段：歌词审核"}, ensure_ascii=False)},
                    },
                    {
                        "message_id": "beta_user",
                        "create_time": "104",
                        "msg_type": "text",
                        "sender": {"sender_type": "user"},
                        "body": {"content": json.dumps({"text": "beta feedback"}, ensure_ascii=False)},
                    },
                ]
            }
        }

        handled: list[tuple[str, str]] = []

        def fake_handle(workspace: Path, root: Path, state: dict[str, Any], message: dict[str, Any], config_path: str | None) -> dict[str, Any]:
            handled.append((root.name, str(message.get("text") or "")))
            return {"type": "handled"}

        with (
            patch("ai_music_workflow.workflow.fetch_recent_messages", return_value=payload),
            patch("ai_music_workflow.workflow._handle_review_message", side_effect=fake_handle),
        ):
            result = workflow.sync_feishu_workspace(self.tmp, limit=20)

        self.assertEqual(result["status"], "processed")
        self.assertEqual(handled, [(first.name, "alpha feedback"), (second.name, "beta feedback")])

    def test_app_server_setup_status_model_guides_match_active_models(self) -> None:
        app_server.save_model_config(
            self.tmp,
            "deepseek",
            {
                "api_key": "sk-test-deepseek",
                "model": "deepseek-chat",
                "base_url": "https://api.deepseek.com/chat/completions",
            },
        )

        with patch("ai_music_workflow.app_server._is_port_open", return_value=False):
            status = app_server.get_setup_status(self.tmp)

        rows = {item["name"]: item for item in workflow.check_models(self.tmp)}
        guides = {item["name"]: item for item in status["models"]["config_guides"]["providers"]}
        model_state = {item["name"]: item for item in status["models"]["model_state"]["providers"]}
        self.assertTrue(rows["deepseek"]["active"])
        self.assertTrue(guides["deepseek"]["active"])
        self.assertTrue(guides["deepseek"]["has_key"])
        self.assertIn("已接入", guides["deepseek"]["status_text"])
        self.assertEqual(guides["deepseek"]["status_class"], "ready")
        self.assertEqual(model_state["deepseek"]["connection_label"], "已接入")
        self.assertEqual(model_state["deepseek"]["connection_class"], "ready")
        self.assertIn("html", status["models"]["config_guides"])
        self.assertIn('data-model-status="deepseek"', status["models"]["config_guides"]["html"])
        self.assertIn('data-model-health-status="deepseek"', status["models"]["config_guides"]["html"])
        self.assertIn("已接入", status["models"]["config_guides"]["html"])

    def test_app_server_model_state_keeps_connection_and_health_separate(self) -> None:
        app_server.save_model_config(
            self.tmp,
            "deepseek",
            {
                "api_key": "sk-test-deepseek",
                "model": "deepseek-chat",
                "base_url": "https://api.deepseek.com/chat/completions",
            },
        )
        app_server.save_model_config(
            self.tmp,
            "gpt",
            {
                "api_key": "sk-test-gpt",
                "model": "gpt-test",
                "base_url": "https://api.openai.com/v1/chat/completions",
            },
        )
        workflow.update_model_health(self.tmp, "deepseek", {"ok": True, "elapsed_sec": 0.2, "preview": "OK"})
        workflow.update_model_health(self.tmp, "gpt", {"ok": False, "error_type": "URLError", "error": "network"})

        state = app_server.get_model_state(self.tmp)
        providers = {item["name"]: item for item in state["providers"]}

        self.assertEqual(providers["deepseek"]["connection_label"], "已接入")
        self.assertEqual(providers["deepseek"]["health_label"], "测试通过")
        self.assertEqual(providers["gpt"]["connection_label"], "已接入")
        self.assertEqual(providers["gpt"]["connection_class"], "ready")
        self.assertEqual(providers["gpt"]["health_label"], "测试失败")
        self.assertEqual(providers["gpt"]["health_class"], "blocked")
        self.assertIn('data-model-status="gpt">已接入', state["html"])
        self.assertIn('data-model-health-status="gpt">测试失败', state["html"])

    def test_app_server_model_state_marks_cached_health_and_recheck_action(self) -> None:
        app_server.save_model_config(
            self.tmp,
            "gpt",
            {
                "api_key": "sk-test-gpt",
                "model": "gpt-test",
                "base_url": "https://api.openai.com/v1/chat/completions",
            },
        )
        workflow.update_model_health(
            self.tmp,
            "gpt",
            {"ok": False, "error_type": "URLError", "error": "network"},
        )

        state = app_server.get_model_state(self.tmp)
        provider = {item["name"]: item for item in state["providers"]}["gpt"]

        self.assertEqual(provider["health_source"], "cached")
        self.assertEqual(provider["health_source_label"], "缓存结果")
        self.assertIn("上次测试", provider["health_age_label"])
        self.assertEqual(provider["health_action"], "testSingleModel")
        self.assertIn("重新检测", provider["health_next"])
        self.assertIn("缓存结果", state["html"])
        self.assertIn("上次测试", state["html"])
        self.assertIn("一键重新检测", state["html"])

    def test_app_server_model_test_route_precedes_dynamic_config_route(self) -> None:
        source = Path(app_server.__file__).read_text(encoding="utf-8")

        self.assertLess(
            source.index('@app.post("/api/config/models/test")'),
            source.index('@app.post("/api/config/models/{provider_name}")'),
        )

    def test_console_ui_check_covers_key_workbench_surfaces(self) -> None:
        result = app_server.console_ui_check()

        self.assertEqual(result["status"], "passed")
        keys = {item["key"] for item in result["checks"]}
        self.assertIn("home_scroll", keys)
        self.assertIn("home_studio_summary", keys)
        self.assertIn("home_producer_task_deck", keys)
        self.assertIn("home_low_priority_modules", keys)
        self.assertIn("home_button_help_consistency", keys)
        self.assertIn("home_onboarding_guide", keys)
        self.assertIn("home_review_workspace", keys)
        self.assertIn("formal_visual_system", keys)
        self.assertIn("core_workspace_polish", keys)
        self.assertIn("brand_icon_assets", keys)
        self.assertIn("models_status_badges", keys)
        self.assertIn("models_state_hierarchy", keys)
        self.assertIn("models_setup_guide", keys)
        self.assertIn("models_result_explainer", keys)
        self.assertIn("settings_split_pages", keys)
        self.assertIn("no_nested_help_wrap", keys)

    def test_console_ui_has_formal_visual_system_tokens(self) -> None:
        combined = "\n".join(
            [
                app_server._INDEX_HTML,
                app_server._MODEL_CONFIG_HTML,
                app_server._SETTINGS_HTML,
            ]
        )

        for marker in [
            "formal-ui-polish",
            "ui-density-refined",
            "--shadow-panel",
            "--shadow-card",
            "--shadow-button",
            "--focus-ring",
            "transform: translateY(-1px)",
            "Microsoft YaHei UI",
        ]:
            self.assertIn(marker, combined)

    def test_console_ui_has_core_workspace_polish_markers(self) -> None:
        html = app_server._INDEX_HTML

        for marker in [
            "core-workspace-polish",
            "project-stage-table",
            "review-command",
            "review-decision-guide",
            "suno-primary-card main",
            "suno-current-downloads",
            "box-shadow: var(--shadow-card)",
        ]:
            self.assertIn(marker, html)

    def test_console_layout_check_covers_visual_regression_surfaces(self) -> None:
        result = app_server.console_layout_check()

        self.assertEqual(result["status"], "passed")
        self.assertTrue(result["ready"])
        self.assertEqual([item["key"] for item in result["viewports"]], ["desktop", "tablet", "mobile"])
        surface_keys = {item["key"] for item in result["surfaces"]}
        self.assertIn("home", surface_keys)
        self.assertIn("home_review", surface_keys)
        self.assertIn("home_suno", surface_keys)
        self.assertIn("home_final", surface_keys)
        self.assertIn("home_assistant", surface_keys)
        self.assertIn("home_records", surface_keys)
        self.assertIn("home_settings", surface_keys)
        self.assertIn("models", surface_keys)
        self.assertIn("settings", surface_keys)
        check_keys = {item["key"] for item in result["checks"]}
        self.assertIn("home_overflow_protection", check_keys)
        self.assertIn("home_critical_panels", check_keys)
        self.assertIn("models_overflow_protection", check_keys)
        self.assertIn("settings_overflow_protection", check_keys)
        self.assertIn("screenshot_plan", result)
        self.assertTrue(any(item["surface"] == "home" and item["viewport"] == "mobile" for item in result["screenshot_plan"]))
        home_plan = [item for item in result["screenshot_plan"] if item["surface"] == "home"]
        self.assertTrue(all("producerTaskDeck" in item["critical_regions"] for item in home_plan))
        self.assertTrue(all("setupCenter" not in item["critical_regions"] for item in home_plan))
        self.assertTrue(any(item["route"] == "/?view=review" and item["surface"] == "home_review" for item in result["screenshot_plan"]))
        self.assertTrue(any(item["route"] == "/?view=suno" and item["surface"] == "home_suno" for item in result["screenshot_plan"]))
        self.assertTrue(any(item["route"] == "/?view=final" and item["surface"] == "home_final" for item in result["screenshot_plan"]))
        self.assertTrue(any(item["route"] == "/?view=assistant" and item["surface"] == "home_assistant" for item in result["screenshot_plan"]))
        self.assertTrue(any(item["route"] == "/?view=records" and item["surface"] == "home_records" for item in result["screenshot_plan"]))
        self.assertTrue(any(item["route"] == "/?view=settings" and item["surface"] == "home_settings" for item in result["screenshot_plan"]))
        self.assertTrue(any(item["surface"] == "settings" and item["viewport"] == "mobile" for item in result["screenshot_plan"]))
        self.assertTrue(any(item["surface"] == "settings_feishu" for item in result["screenshot_plan"]))
        self.assertTrue(any(item["surface"] == "settings_suno" for item in result["screenshot_plan"]))
        self.assertTrue(any(item["surface"] == "settings_library" for item in result["screenshot_plan"]))
        self.assertTrue(any(item["surface"] == "settings_maintenance" for item in result["screenshot_plan"]))
        settings_plan = [item for item in result["screenshot_plan"] if item["surface"].startswith("settings")]
        self.assertTrue(all("settings-sidebar" in item["critical_regions"] for item in settings_plan))
        self.assertTrue(all("settingsNav" not in item["critical_regions"] for item in settings_plan))

    def test_console_screenshot_check_writes_reports_with_runner(self) -> None:
        calls = []

        def fake_runner(plan, base_url, report_dir, timeout_ms):
            calls.append({"plan": plan, "base_url": base_url, "report_dir": report_dir, "timeout_ms": timeout_ms})
            report_dir.mkdir(parents=True, exist_ok=True)
            captures = []
            for item in plan:
                filename = f"{item['surface']}_{item['viewport']}.png"
                (report_dir / filename).write_bytes(b"fake-png")
                captures.append(
                    {
                        "surface": item["surface"],
                        "viewport": item["viewport"],
                        "route": item["route"],
                        "path": str((report_dir / filename).resolve()),
                        "ok": True,
                        "checks": {
                            "not_blank": True,
                            "no_horizontal_overflow": True,
                            "critical_regions_present": True,
                            "console_errors": [],
                        },
                    }
                )
            return captures

        result = app_server.console_screenshot_check(
            self.tmp,
            base_url="http://127.0.0.1:8765",
            runner=fake_runner,
            timestamp="20260615_120000",
        )

        self.assertEqual(result["status"], "passed")
        self.assertTrue(result["ready"])
        self.assertEqual(calls[0]["base_url"], "http://127.0.0.1:8765")
        self.assertTrue(any(item["surface"] == "models" for item in calls[0]["plan"]))
        report_dir = Path(result["report_dir"])
        self.assertTrue((report_dir / "layout_report.json").exists())
        self.assertTrue((report_dir / "layout_report.md").exists())
        report = json.loads((report_dir / "layout_report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "passed")
        self.assertIn("home_mobile.png", "\n".join(item["path"] for item in report["captures"]))

    def test_console_selected_project_check_writes_reports_with_runner(self) -> None:
        project = self.tmp / "projects" / "demo_project"
        (project / "logs").mkdir(parents=True)
        save_state(project, {"project_name": "demo_project", "stage": "suno_final_approved"})
        calls = []

        def fake_runner(plan, base_url, report_dir, timeout_ms, project_name):
            calls.append(
                {
                    "plan": plan,
                    "base_url": base_url,
                    "report_dir": report_dir,
                    "timeout_ms": timeout_ms,
                    "project_name": project_name,
                }
            )
            report_dir.mkdir(parents=True, exist_ok=True)
            captures = []
            for item in plan:
                filename = f"{item['surface']}_{item['viewport']}.png"
                (report_dir / filename).write_bytes(b"fake-png")
                captures.append(
                    {
                        "surface": item["surface"],
                        "viewport": item["viewport"],
                        "route": item["route"],
                        "console_view": item["console_view"],
                        "path": str((report_dir / filename).resolve()),
                        "ok": True,
                        "checks": {
                            "project_selected": True,
                            "not_blank": True,
                            "no_horizontal_overflow": True,
                            "critical_regions_present": True,
                            "console_errors": [],
                        },
                    }
                )
            return captures

        result = app_server.console_selected_project_check(
            self.tmp,
            "demo_project",
            base_url="http://127.0.0.1:8765",
            runner=fake_runner,
            timestamp="20260629_120000",
        )

        self.assertEqual(result["status"], "passed")
        self.assertTrue(result["ready"])
        self.assertEqual(result["project"]["name"], "demo_project")
        self.assertEqual(calls[0]["project_name"], "demo_project")
        self.assertTrue(any(item["surface"] == "selected_records" for item in calls[0]["plan"]))
        self.assertTrue(any(item["console_view"] == "review" for item in calls[0]["plan"]))
        report_dir = Path(result["report_dir"])
        self.assertIn("selected_project_layout", str(report_dir))
        self.assertTrue((report_dir / "layout_report.json").exists())
        report = json.loads((report_dir / "layout_report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["kind"], "selected_project_screenshot_check")
        self.assertIn("selected_records_mobile.png", "\n".join(item["path"] for item in report["captures"]))

    def test_app_server_suno_browser_status_reads_debug_tabs(self) -> None:
        tabs = [{"title": "Suno Create", "url": "https://suno.com/create"}]

        with patch("ai_music_workflow.app_server._is_port_open", return_value=True):
            with patch("ai_music_workflow.app_server._chrome_debug_tabs", return_value=tabs):
                status = app_server.suno_browser_status(self.tmp)

        self.assertTrue(status["chrome_ready"])
        self.assertTrue(status["suno_tab_open"])
        self.assertTrue(status["suno_create_ready"])
        self.assertEqual(status["chrome_debug_port"], 9222)

    def test_app_server_open_suno_browser_starts_dedicated_chrome(self) -> None:
        chrome = self.tmp / "chrome.exe"
        chrome.write_text("fake", encoding="utf-8")

        with patch("ai_music_workflow.app_server._is_port_open", return_value=False):
            with patch("ai_music_workflow.app_server.find_chrome_executable", return_value=chrome):
                with patch("ai_music_workflow.app_server.subprocess.Popen") as popen:
                    result = app_server.open_suno_dedicated_browser(self.tmp)

        args = popen.call_args.args[0]
        self.assertEqual(result["status"], "started")
        self.assertIn("--remote-debugging-port=9222", args)
        self.assertTrue(any(str((self.tmp / "chrome_suno_profile").resolve()) in item for item in args))
        self.assertIn("https://suno.com/create", args)

    def test_app_server_open_suno_browser_reuses_debug_chrome(self) -> None:
        with patch("ai_music_workflow.app_server._is_port_open", return_value=True):
            with patch("ai_music_workflow.app_server._open_chrome_debug_url", return_value=True) as opener:
                result = app_server.open_suno_dedicated_browser(self.tmp)

        self.assertEqual(result["status"], "opened_existing_debug_chrome")
        opener.assert_called_once_with("https://suno.com/create")

    def test_app_server_renames_project_folder_and_state(self) -> None:
        root = workflow.create_project(self.tmp, "old_name", "demo")

        result = app_server.rename_project(self.tmp, root.name, "new name")
        renamed = Path(result["path"])
        state = load_state(renamed)

        self.assertFalse(root.exists())
        self.assertTrue(renamed.exists())
        self.assertTrue(renamed.name.endswith("_new_name"))
        self.assertEqual(result["display_name"], "new name")
        self.assertEqual(state["project_name"], "new_name")
        self.assertEqual(state["project_display_name"], "new name")
        self.assertEqual(state["project_folder"], renamed.name)

    def test_app_server_job_store_records_success_and_failure(self) -> None:
        store = app_server.JobStore()
        ok_job = store.start("ok", lambda: {"path": self.tmp})
        fail_job = store.start("fail", lambda: (_ for _ in ()).throw(RuntimeError("boom")))

        import time

        deadline = time.time() + 3
        while time.time() < deadline:
            if store.get(ok_job.id).status == "completed" and store.get(fail_job.id).status == "failed":
                break
            time.sleep(0.05)

        self.assertEqual(store.get(ok_job.id).status, "completed")
        self.assertEqual(store.get(ok_job.id).result["path"], str(self.tmp))
        self.assertEqual(store.get(fail_job.id).status, "failed")
        self.assertIn("boom", store.get(fail_job.id).error)
        failed_response = app_server._job_response(store.get(fail_job.id))
        self.assertEqual(failed_response["recovery"]["category"], "unknown")
        self.assertTrue(failed_response["recovery"]["next_steps"])

    def test_app_server_recovery_hints_for_common_failures(self) -> None:
        model_hint = app_server.recovery_hint_for_error("OpenAI API key 401", "make_strategy")
        suno_hint = app_server.recovery_hint_for_error("Suno browser login required", "run_suno_browser_execute")
        audio_hint = app_server.recovery_hint_for_error("MP3 audio download failed", "rank_suno")

        self.assertEqual(model_hint["category"], "model_config")
        self.assertEqual(suno_hint["category"], "suno_browser")
        self.assertEqual(audio_hint["category"], "audio_download")
        self.assertTrue(any(item["action"] == "testModels" for item in model_hint["actions"]))

    def test_app_server_project_detail_exposes_recovery_for_suno_attention(self) -> None:
        root = workflow.create_project(self.tmp, "recovery_demo", "demo")
        state = load_state(root)
        state["stage"] = "suno_browser_needs_attention"
        state["suno"]["browser_automation_error"] = {"details": {"reason": "login"}}
        save_state(root, state)

        detail = app_server.get_project_detail(self.tmp, root.name)

        self.assertEqual(detail["recovery"]["category"], "suno_browser")
        self.assertTrue(any(item["action"] == "run_suno_browser_execute" for item in detail["recovery"]["actions"]))

    def test_app_server_open_path_rejects_outside_workspace(self) -> None:
        outside = self.tmp.parent / f"{self.tmp.name}_outside.txt"
        outside.write_text("x", encoding="utf-8")

        try:
            with self.assertRaisesRegex(ValueError, "工作区"):
                app_server.open_local_path(self.tmp, str(outside))
        finally:
            outside.unlink(missing_ok=True)

    def test_app_server_action_mapping_calls_workflow(self) -> None:
        root = workflow.create_project(self.tmp, "console_action", "demo")
        with patch("ai_music_workflow.workflow.make_strategy", return_value=root / "04_docs" / "strategy.docx") as make_strategy:
            result = app_server.ACTIONS["make_strategy"](self.tmp, "console_action", {})

        make_strategy.assert_called_once()
        self.assertEqual(result, root / "04_docs" / "strategy.docx")

    def test_app_server_write_lyrics_accepts_provider_list(self) -> None:
        with patch("ai_music_workflow.workflow.write_lyrics", return_value=[]) as write_lyrics:
            app_server.ACTIONS["write_lyrics"](
                self.tmp,
                "console_action",
                {"providers": ["deepseek", "doubao"], "versions_per_model": 2},
            )

        write_lyrics.assert_called_once_with(
            self.tmp,
            "console_action",
            versions_per_provider=2,
            provider_names=["deepseek", "doubao"],
        )

    def test_human_text_outputs_utf8(self) -> None:
        root = workflow.create_project(self.tmp, "utf8_brief", "中文测试：十轮战，孤身赴战。")
        raw = (root / "01_brief" / "brief.md").read_bytes()

        self.assertIn("中文测试", raw.decode("utf-8"))

    def test_app_server_requires_runtime_api_token(self) -> None:
        token = app_server._new_runtime_api_token()
        self.assertEqual(app_server.APP_HEALTH_MARKER, "ai_music_workflow_console")
        self.assertNotEqual(token, app_server._new_runtime_api_token())
        self.assertFalse(app_server._requires_api_token("/api/health"))
        self.assertFalse(app_server._requires_api_token("/api/file"))
        self.assertTrue(app_server._requires_api_token("/api/projects"))
        self.assertFalse(app_server._requires_api_token("/models"))
        self.assertFalse(app_server._requires_api_token("/settings"))
        self.assertFalse(app_server._requires_api_token("/settings/feishu"))
        self.assertFalse(app_server._has_valid_api_token(SimpleNamespace(headers={}), token))
        self.assertTrue(app_server._has_valid_api_token(SimpleNamespace(headers={"x-ai-music-token": token}), token))
        self.assertFalse(app_server._has_valid_api_file_token("", token))
        self.assertTrue(app_server._has_valid_api_file_token(token, token))

        page = app_server._inject_runtime_api_token(app_server._INDEX_HTML, token)
        self.assertIn("AI_MUSIC_API_TOKEN", page)
        self.assertIn("X-AI-Music-Token", page)
        self.assertIn("/api/file?path=", page)
        self.assertIn("&token=", page)

    def test_app_server_legacy_stale_client_paths_do_not_spam_401(self) -> None:
        for path in (
            "/api/overview",
            "/api/strategies",
            "/api/training/status",
            "/api/ai/providers",
            "/api/realtime/status",
            "/api/debug/client-log",
            "/api/debug/logs",
        ):
            self.assertTrue(app_server._is_legacy_unauthenticated_client_path(path))
            self.assertTrue(app_server._requires_api_token(path))

        self.assertFalse(app_server._is_legacy_unauthenticated_client_path("/api/projects"))
        self.assertTrue(app_server._requires_api_token("/api/projects"))
        self.assertFalse(app_server._is_legacy_unauthenticated_client_path("/api/health"))
        self.assertFalse(app_server._requires_api_token("/api/health"))

    def test_app_server_exposes_split_settings_pages(self) -> None:
        settings_html = app_server._SETTINGS_HTML

        self.assertIn("设置中心", settings_html)
        self.assertIn("settingsSections", settings_html)
        self.assertIn("renderSettingsSection", settings_html)
        self.assertIn("runSettingsAction", settings_html)
        self.assertIn("libraryPrimaryPathInput", settings_html)
        self.assertIn("libraryExternalPathsInput", settings_html)
        self.assertIn("saveLibraryPaths", settings_html)
        self.assertIn("/api/producer-library/paths", settings_html)
        self.assertIn("/api/desktop-app/workspace", settings_html)
        self.assertIn("/api/desktop-app/workspace-smoke", settings_html)
        self.assertIn("desktopWorkspacePathInput", settings_html)
        self.assertIn("desktopWorkspaceCreateInput", settings_html)
        self.assertIn("saveDesktopWorkspaceSelection", settings_html)
        self.assertIn("runDesktopWorkspaceSmokeCheck", settings_html)
        self.assertIn("selectedProjectQaCard", settings_html)
        self.assertIn("selectedProjectQaName", settings_html)
        self.assertIn("selectedProjectScreenshotCheck", settings_html)
        self.assertIn("copySelectedProjectQaCommand", settings_html)
        self.assertIn("openLatestSelectedProjectReport", settings_html)
        self.assertIn("loadMaintenanceReportsStatus", settings_html)
        self.assertIn("latest_selected_project_layout_path", settings_html)
        self.assertIn("/api/console/selected-project-check", settings_html)
        self.assertIn("/api/maintenance/reports", settings_html)
        self.assertIn("/api/settings/maintenance", settings_html)
        self.assertIn("ai_music_workflow_last_project", settings_html)
        self.assertIn("运行启动诊断", settings_html)
        self.assertIn("renderDesktopWorkspaceManager", settings_html)
        self.assertIn("renderAudioToolDetails", settings_html)
        self.assertIn("音频能力等级", settings_html)
        self.assertIn("推荐安装命令", settings_html)
        self.assertIn("audio-tool-tier", settings_html)
        self.assertIn("安装基础增强工具", settings_html)
        self.assertIn("installAudioToolsBasic", settings_html)
        self.assertIn("/api/config/audio-tools/install", settings_html)
        self.assertIn("不会显示 API Key", settings_html)
        self.assertIn("不会上传", settings_html)
        for route in [
            "/settings/models",
            "/settings/appearance",
            "/settings/feishu",
            "/settings/suno",
            "/settings/audio",
            "/settings/library",
            "/settings/backup",
            "/settings/desktop",
            "/settings/maintenance",
        ]:
            self.assertIn(route, settings_html)

        home_html = app_server._INDEX_HTML
        self.assertIn("openSettingsSection", home_html)
        self.assertIn("ai_music_workflow_last_project", home_html)
        self.assertIn("/settings/feishu", home_html)
        self.assertIn("/settings/suno", home_html)
        self.assertIn("/settings/library", home_html)

    def test_settings_models_stays_inside_settings_center_shell(self) -> None:
        settings_html = app_server._SETTINGS_HTML

        self.assertIn("settingsNav", settings_html)
        self.assertIn("settingsMain", settings_html)
        self.assertIn("modelConfigPanel", settings_html)
        self.assertIn("loadSettingsModelCenter", settings_html)
        self.assertIn("saveModelConfig", settings_html)
        self.assertIn("testSingleModel", settings_html)
        self.assertIn("modelCards", settings_html)
        self.assertIn("modelHealth", settings_html)
        self.assertNotIn("route-list", settings_html)

        server_source = Path(app_server.__file__).read_text(encoding="utf-8")

        self.assertIn('"models", "feishu"', server_source)
        self.assertNotIn('if section == "models"', server_source)

    def test_settings_page_renders_route_module_before_status_load(self) -> None:
        settings_html = app_server._SETTINGS_HTML

        self.assertIn('let activeSettingsSection = "models";', settings_html)
        self.assertIn("function normalizeSettingsSectionKey", settings_html)
        self.assertIn("function renderInitialSettingsPage", settings_html)
        self.assertIn("renderSettingsSection(activeSettingsSection, {loadModel:false})", settings_html)
        self.assertIn("renderInitialSettingsPage();", settings_html)
        self.assertIn('if (normalizeSettingsSectionKey(currentSectionKey()) === "maintenance")', settings_html)
        self.assertIn("loadMaintenanceReportsStatus(false);", settings_html)
        self.assertIn("loadSettingsStatus(false);", settings_html)
        self.assertIn("activeSettingsSection = normalizeSettingsSectionKey(currentSectionKey())", settings_html)
        for section in [
            "appearance",
            "models",
            "feishu",
            "suno",
            "audio",
            "library",
            "backup",
            "desktop",
            "maintenance",
        ]:
            self.assertIn(f'data-settings-section="{section}"', settings_html)
            self.assertIn(f'key:"{section}"', settings_html)

    def test_settings_pages_share_unified_app_shell_and_navigation(self) -> None:
        settings_html = app_server._SETTINGS_HTML

        for marker in [
            "settings-app-shell",
            "settings-sidebar",
            "settings-content",
            "settings-inspector",
            "settings-shortcut-rail",
            "settings-section-hero",
            "settings-section-body",
            "renderSettingsShortcuts",
            "renderSettingsFrame",
            "data-settings-section",
        ]:
            self.assertIn(marker, settings_html)

        for section in ["appearance", "models", "feishu", "suno", "audio", "library", "backup", "desktop", "maintenance"]:
            self.assertIn(f"data-settings-section=\"{section}\"", settings_html)

    def test_settings_quick_tabs_wrap_on_mobile(self) -> None:
        settings_html = app_server._SETTINGS_HTML

        self.assertIn(".settings-shortcut-rail { flex-wrap: wrap; overflow-x: visible; }", settings_html)

    def test_settings_navigation_uses_desktop_primary_and_mobile_collapsed_sidebar(self) -> None:
        settings_html = app_server._SETTINGS_HTML

        for marker in [
            "settingsShortcutRail",
            "常用设置",
            "settings-desktop-primary-nav",
            "settings-mobile-collapsible-nav",
            "settingsSidebarPanel",
            "settingsSidebarSummary",
            "settingsMobileNav",
            "renderSettingsShortcuts",
        ]:
            self.assertIn(marker, settings_html)

        self.assertIn("@media (max-width: 900px)", settings_html)
        self.assertIn(".settings-sidebar-panel { display: none; }", settings_html)
        self.assertIn(".settings-mobile-collapsible-nav { display: block; }", settings_html)
        self.assertNotIn('id="settingsQuickTabs" class="settings-quick-tabs"', settings_html)

    def test_settings_inspector_uses_human_readable_feedback_cards(self) -> None:
        settings_html = app_server._SETTINGS_HTML

        for marker in [
            "操作反馈与下一步",
            "settingsFeedback",
            "settingsFeedbackStatus",
            "settingsFeedbackRecent",
            "settingsFeedbackNext",
            "查看技术详情",
            "setSettingsFeedback",
            "setSettingsTechnical",
            "操作失败",
        ]:
            self.assertIn(marker, settings_html)

        self.assertNotIn("<h2>操作结果</h2>\n          <pre id=\"settingsOutput\">等待操作</pre>", settings_html)

    def test_settings_module_status_defaults_to_summary_not_raw_json(self) -> None:
        settings_html = app_server._SETTINGS_HTML

        for marker in [
            "settings-status-summary",
            "settingsSummaryLabel",
            "settingsSummaryNext",
            "settings-diagnostic-details",
            "诊断详情",
            "renderSettingsModuleSummary",
            "renderSettingsDiagnosticDetails",
        ]:
            self.assertIn(marker, settings_html)

        self.assertNotIn("<h3>本模块状态</h3>", settings_html)
        self.assertNotIn("<pre>${esc(JSON.stringify(detail.raw || state || {}, null, 2))}</pre>", settings_html)

    def test_settings_long_running_diagnostics_have_completion_summaries(self) -> None:
        settings_html = app_server._SETTINGS_HTML

        for marker in [
            "setSettingsJobResultFeedback",
            "exportBackup",
            "archiveMaintenanceReports",
            "screenshotCheck",
            "selectedProjectScreenshotCheck",
            "refreshProducerProfile",
            "analyzeProducerAudio",
            "setSettingsJobResultFeedback(\"exportBackup\", done)",
            "setSettingsJobResultFeedback(\"archiveMaintenanceReports\", done)",
            "setSettingsJobResultFeedback(\"screenshotCheck\", done)",
            "setSettingsJobResultFeedback(\"selectedProjectScreenshotCheck\", done, {project})",
            "setSettingsJobResultFeedback(\"refreshProducerProfile\", done)",
            "setSettingsJobResultFeedback(\"analyzeProducerAudio\", done)",
            "result.report_dir || result.report_path || result.report_md",
        ]:
            self.assertIn(marker, settings_html)

        self.assertNotIn("return watchJob(job.job_id, () => loadSettingsStatus(false));", settings_html)

    def test_settings_loading_states_are_explicit(self) -> None:
        settings_html = app_server._SETTINGS_HTML

        for marker in [
            "settingsSyncPill",
            "settings-sync-pill",
            "settings-loading-card",
            "updateSettingsSyncState",
            "正在同步模型配置",
            "正在读取健康记录",
            "最后同步",
            "同步失败，请点击刷新设置状态重试",
        ]:
            self.assertIn(marker, settings_html)

    def test_settings_modules_prioritize_one_primary_action(self) -> None:
        settings_html = app_server._SETTINGS_HTML

        for marker in [
            "settings-primary-action",
            "settings-secondary-actions",
            "更多操作",
            "renderSettingsActions",
            "primaryAction",
            "secondaryActions",
        ]:
            self.assertIn(marker, settings_html)

        self.assertNotIn('<div class="actions">${detail.actions.map(action => actionButton(action)).join("")}</div>', settings_html)

    def test_model_config_cards_support_search_grouping_and_bulk_collapse(self) -> None:
        panel_html = app_server.render_model_config_panel_html(
            [
                {
                    "name": "deepseek",
                    "label": "DeepSeek",
                    "status_class": "ready",
                    "status_text": "已接入",
                    "health_class": "ready",
                    "health_label": "测试通过",
                    "active": True,
                    "has_key": True,
                    "model": "deepseek-chat",
                    "base_url": "https://api.deepseek.com/chat/completions",
                    "api_key_env": "DEEPSEEK_API_KEY",
                    "note": "DeepSeek",
                    "detection_text": "可用于生成",
                },
                {
                    "name": "grok",
                    "label": "Grok / xAI",
                    "status_class": "waiting",
                    "status_text": "缺 API Key",
                    "health_class": "idle",
                    "health_label": "待配置",
                    "active": False,
                    "has_key": False,
                    "model": "grok-4",
                    "base_url": "https://api.x.ai/v1/chat/completions",
                    "api_key_env": "GROK_API_KEY",
                    "note": "Grok",
                    "detection_text": "暂不可用于生成",
                },
            ]
        )

        self.assertIn("modelConfigSearch", panel_html)
        self.assertIn("model-filter-segment", panel_html)
        self.assertIn("model-group-section", panel_html)
        self.assertIn("data-model-group=\"ready\"", panel_html)
        self.assertIn("data-model-group=\"needs_config\"", panel_html)
        self.assertIn("data-model-group=\"custom\"", panel_html)
        self.assertIn("data-search-text=", panel_html)
        self.assertIn("collapseAllModelCards", panel_html)
        self.assertIn("expandReadyModelCards", panel_html)

        for html in (app_server._MODEL_CONFIG_HTML, app_server._SETTINGS_HTML):
            self.assertIn("applyModelConfigFilter", html)
            self.assertIn("toggleModelGroup", html)
            self.assertIn("collapseAllModelCards", html)
            self.assertIn("expandReadyModelCards", html)

    def test_priority_model_config_cards_open_when_credentials_are_missing(self) -> None:
        deepseek_html = app_server._render_model_config_card_html(
            {
                "name": "deepseek",
                "label": "DeepSeek",
                "status_class": "waiting",
                "status_text": "缺 API Key",
                "health_class": "idle",
                "health_label": "待配置",
                "active": False,
                "generation_ready": False,
                "has_key": False,
                "model": "deepseek-chat",
                "base_url": "https://api.deepseek.com/chat/completions",
                "api_key_env": "DEEPSEEK_API_KEY",
                "note": "DeepSeek",
                "detection_text": "缺 API Key",
            },
            "needs_config",
        )
        doubao_html = app_server._render_model_config_card_html(
            {
                "name": "doubao",
                "label": "豆包 / 火山方舟",
                "status_class": "waiting",
                "status_text": "缺模型 ID",
                "health_class": "idle",
                "health_label": "待配置",
                "active": False,
                "generation_ready": False,
                "has_key": True,
                "model": "",
                "model_default": "ep-xxxxxxxxxxxxxxxx",
                "base_url": "https://ark.cn-beijing.volces.com/api/v3/chat/completions",
                "api_key_env": "ARK_API_KEY",
                "note": "豆包",
                "detection_text": "缺模型 ID",
            },
            "needs_config",
        )

        self.assertIn('data-default-open="true"', deepseek_html)
        self.assertIn("填写 API Key", deepseek_html)
        self.assertIn('id="model_deepseek_api_key"', deepseek_html)
        self.assertIn('data-default-open="true"', doubao_html)
        self.assertIn("填写模型 ID / Endpoint ID", doubao_html)
        self.assertIn('id="model_doubao_api_key"', doubao_html)

    def test_model_config_cards_use_backend_state_as_single_source_of_truth(self) -> None:
        for html in (app_server._MODEL_CONFIG_HTML, app_server._SETTINGS_HTML):
            self.assertIn("modelGuides.html", html)
            self.assertIn("renderBackendModelConfigHtml", html)
            self.assertNotIn("function renderModelConfigCard(", html)
            self.assertNotIn("function renderCustomModelCard(", html)
            self.assertNotIn("const statusText = item.connection_label || item.status_text || (active ? \"已接入\"", html)

    def test_model_config_card_separates_connection_generation_and_health(self) -> None:
        card_html = app_server._render_model_config_card_html(
            {
                "name": "gpt",
                "label": "GPT / OpenAI",
                "status_class": "ready",
                "status_text": "已接入",
                "health_class": "blocked",
                "health_label": "测试失败",
                "active": True,
                "generation_ready": True,
                "has_key": True,
                "model": "gpt-4.1",
                "base_url": "https://api.openai.com/v1/chat/completions",
                "api_key_env": "OPENAI_API_KEY",
                "note": "OpenAI",
                "detection_text": "已接入 · 可用于生成 · 测试失败 · gpt-4.1",
                "health_source_label": "缓存结果",
                "health_age_label": "上次测试：2026-06-13T02:05:13",
                "health_next": "测试失败不等于未接入，这是缓存失败记录，建议一键重新检测后再判断是否可用。",
            },
            "ready",
        )

        self.assertIn("接入状态", card_html)
        self.assertIn("生成能力", card_html)
        self.assertIn("真实测试", card_html)
        self.assertIn("已可用于生成方案、歌词和制作包", card_html)
        self.assertIn("测试失败不等于未接入", card_html)
        self.assertIn("缓存结果", card_html)
        self.assertIn("上次测试", card_html)
        self.assertIn("一键重新检测", card_html)
        self.assertIn('data-model-readiness="generation-ready"', card_html)
        self.assertIn('data-model-health-status="gpt"', card_html)

    def test_model_health_ui_labels_cached_and_live_results(self) -> None:
        for html in (app_server._MODEL_CONFIG_HTML, app_server._SETTINGS_HTML):
            self.assertIn("缓存记录", html)
            self.assertIn("上次测试", html)
            self.assertIn("本次实时测试", html)
            self.assertIn("一键重新检测", html)

    def test_model_config_card_has_provider_specific_setup_guide(self) -> None:
        doubao_html = app_server._render_model_config_card_html(
            {
                "name": "doubao",
                "label": "豆包 / 火山方舟",
                "status_class": "waiting",
                "status_text": "缺模型 ID",
                "health_class": "idle",
                "health_label": "待配置",
                "active": False,
                "generation_ready": False,
                "has_key": True,
                "model": "",
                "model_default": "ep-xxxxxxxxxxxxxxxx",
                "base_url": "https://ark.cn-beijing.volces.com/api/v3/chat/completions",
                "api_key_env": "ARK_API_KEY",
                "key_url": "https://console.volcengine.com/ark",
                "note": "豆包",
                "detection_text": "缺模型 ID · 暂不可用于生成 · 待配置",
            },
            "needs_config",
        )
        gpt_html = app_server._render_model_config_card_html(
            {
                "name": "gpt",
                "label": "GPT / OpenAI",
                "status_class": "waiting",
                "status_text": "缺 API Key",
                "health_class": "idle",
                "health_label": "待配置",
                "active": False,
                "generation_ready": False,
                "has_key": False,
                "model": "gpt-5.5",
                "base_url": "https://api.openai.com/v1/chat/completions",
                "api_key_env": "OPENAI_API_KEY",
                "key_url": "https://platform.openai.com/api-keys",
                "note": "OpenAI",
                "detection_text": "缺 API Key · 暂不可用于生成 · 待配置",
            },
            "needs_config",
        )

        self.assertIn("配置向导", doubao_html)
        self.assertIn("必填 1：API Key", doubao_html)
        self.assertIn("必填 2：模型 ID / Endpoint ID", doubao_html)
        self.assertIn("火山方舟推理接入点 ID", doubao_html)
        self.assertIn("资源 ID 不是模型 ID", doubao_html)
        self.assertIn("Base URL 已默认使用火山方舟北京接口", doubao_html)
        self.assertIn("API Key 只保存到本机凭证", doubao_html)
        self.assertIn("OpenAI API Keys", gpt_html)
        self.assertIn("模型 ID 示例：gpt-5.5", gpt_html)
        self.assertIn("常见错误", gpt_html)

    def test_model_config_operations_explain_common_failure_causes(self) -> None:
        for html in (app_server._MODEL_CONFIG_HTML, app_server._SETTINGS_HTML):
            self.assertIn("explainModelOperationResult", html)
            self.assertIn("modelOperationText", html)
            self.assertIn("Key 问题", html)
            self.assertIn("模型 ID / Endpoint ID 问题", html)
            self.assertIn("Base URL 问题", html)
            self.assertIn("网络问题", html)
            self.assertIn("额度或限流问题", html)
            self.assertIn("测试失败原因", html)
            self.assertIn("保存失败原因", html)
            self.assertIn("applyModelJobFeedback", html)
            self.assertIn("explainModelSaveError", html)

    def test_model_config_operation_output_is_summary_first(self) -> None:
        html = app_server._MODEL_CONFIG_HTML

        for marker in [
            "configOutputSummary",
            "model-output-summary",
            "model-output-details",
            "setModelOperationOutput",
            "查看技术详情",
            "保存、刷新或测试模型后，这里只显示可读摘要。",
            "模型配置已同步",
            "模型测试进行中",
            "完整响应可展开技术详情",
        ]:
            self.assertIn(marker, html)

        self.assertNotIn('<section class="panel"><h2>操作结果</h2><pre id="configOutput">等待操作</pre></section>', html)

    def test_home_settings_area_is_compact_entry_overview(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("settingsHomeOverview", html)
        self.assertIn("settings-only-panel", html)
        self.assertIn("low-priority-home-panel", html)
        self.assertIn("settings-home-grid", html)
        self.assertIn("进入设置页", html)
        self.assertIn("首页只显示状态总览", html)
        self.assertIn("body[data-console-view=\"settings\"] #settingsHomeOverview", html)
        self.assertIn("system-status-cache", html)
        self.assertIn('<div class="cards system-status-cache" hidden>', html)
        self.assertNotIn("<h3>模型使用策略</h3>", html)
        self.assertNotIn("<h3>调试信息</h3>", html)
        self.assertNotIn("<h3>详细返回</h3>", html)

    def test_home_secondary_overviews_are_folded_into_support_drawer(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("homeSupportOverviewDrawer", html)
        self.assertIn("home-support-overview-drawer", html)
        self.assertIn("home-support-overview-body", html)
        self.assertIn("dashboardGrid", html)
        self.assertIn("workflowSteps", html)
        self.assertIn("\\u5907\\u7528\\u603b\\u89c8", escaped)
        self.assertIn("\\u65e5\\u5e38\\u4f18\\u5148\\u770b\\u4efb\\u52a1\\u53f0", escaped)
        self.assertIn("\\u5c55\\u5f00\\u67e5\\u770b\\u9879\\u76ee\\u5206\\u5e03\\u548c\\u9636\\u6bb5\\u8fdb\\u5ea6", escaped)
        self.assertLess(html.index("homeSupportOverviewDrawer"), html.index("dashboardGrid"))
        self.assertLess(html.index("dashboardGrid"), html.index("workflowSteps"))
        self.assertNotIn('<section class="panel dashboard low-priority-home-panel compact-dashboard-panel">', html)
        self.assertNotIn('<section class="panel workflow-panel low-priority-home-panel compact-workflow-panel">', html)

    def test_project_records_keeps_artifact_history_folded(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("project-records-slim-shell", html)
        self.assertIn("recordsTimelinePanel", html)
        self.assertIn("recordsArtifactsDrawer", html)
        self.assertIn("recordsRawLogDrawer", html)
        self.assertIn("recordsArtifacts", html)
        self.assertIn("logs", html)
        self.assertIn("\\u5173\\u952e\\u65f6\\u95f4\\u7ebf", escaped)
        self.assertIn("\\u6587\\u4ef6\\u4e0e\\u4ea7\\u7269", escaped)
        self.assertIn("\\u539f\\u59cb\\u8c03\\u8bd5\\u65e5\\u5fd7", escaped)
        self.assertIn("\\u9ed8\\u8ba4\\u6536\\u8d77", escaped)
        self.assertIn("\\u6392\\u67e5\\u65f6\\u518d\\u5c55\\u5f00", escaped)
        timeline_index = html.index("recordsTimelinePanel")
        records_artifacts_index = html.index("recordsArtifactsDrawer")
        raw_log_index = html.index("recordsRawLogDrawer")
        self.assertLess(html.index("project-records-primary"), records_artifacts_index)
        self.assertLess(timeline_index, records_artifacts_index)
        self.assertLess(records_artifacts_index, raw_log_index)
        self.assertNotIn('<details open>\n              <summary>产物历史</summary>', html)

    def test_new_project_can_import_word_or_pdf_brief(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("create-project-drawer", html)
        self.assertIn("createProjectDrawer", html)
        self.assertIn("create-project-summary", html)
        self.assertIn("create-project-summary-line", html)
        self.assertIn("briefDocumentInput", html)
        self.assertIn("importBriefDocument", html)
        self.assertIn("/api/projects/brief/import", html)
        self.assertIn("支持 .docx 和可复制文本的 .pdf", html)
        self.assertIn("applyImportedBriefFields", html)

    def test_parse_brief_text_extracts_song_request_fields(self) -> None:
        text = """
斗罗大陆动画歌曲”十轮战“主题曲 收歌需求
IP介绍：斗罗大陆2绝世唐门
用户画像：14-28岁，男性用户居多
相关故事/背景介绍：霍雨浩孤身赴战，连续反击，打穿敌方阵线。
歌曲主题/核心表达：突出霍雨浩在绝境中孤身入局的大男主爽感。
曲风定位：热血战斗歌 / 大男主破局爽歌
参考样歌：《The Fear》《逆战》
情绪定位：孤勇、燃爽、战斗、压迫、反击、爆发
歌词关键词：十轮、赌局、战旗、孤身、万军、锋芒、破局、寒光、逆转、无双
"""

        result = parse_brief_text(text, source_name="ten_rounds.docx")
        fields = result["fields"]

        self.assertEqual(fields["newName"], "十轮战")
        self.assertIn("斗罗大陆2绝世唐门", fields["briefIpTitle"])
        self.assertEqual(fields["briefSongUse"], "主题曲")
        self.assertIn("14-28岁", fields["briefAudience"])
        self.assertIn("孤勇", fields["briefCoreEmotion"])
        self.assertIn("热血战斗歌", fields["briefStyleRefs"])
        self.assertIn("十轮", fields["briefKeywords"])
        self.assertIn("霍雨浩", fields["briefMust"])
        self.assertIn("【歌曲创作需求】", fields["newBrief"])

    def test_parse_brief_document_reads_docx_locally(self) -> None:
        from docx import Document

        doc = Document()
        doc.add_paragraph("动画歌曲《星火》主题曲 收歌需求")
        doc.add_paragraph("用户画像：18-24岁，二次元平台用户")
        doc.add_paragraph("曲风定位：燃向摇滚")
        with tempfile.SpooledTemporaryFile() as stream:
            doc.save(stream)
            stream.seek(0)
            result = parse_brief_document("brief.docx", stream.read())

        self.assertEqual(result["status"], "parsed")
        self.assertTrue(result["source"]["local_only"])
        self.assertEqual(result["fields"]["newName"], "星火")
        self.assertIn("二次元平台用户", result["fields"]["briefAudience"])

    def test_app_server_favicon_svg_is_available(self) -> None:
        icon = app_server._favicon_svg()

        self.assertIn("<svg", icon)
        self.assertIn("viewBox", icon)
        self.assertIn("waveprint-logo", icon)
        self.assertIn("#0f4b42", icon)

    def test_brand_icon_suite_uses_waveprint_logo(self) -> None:
        asset_dir = Path(app_server.__file__).resolve().parent / "assets" / "brand"
        expected_files = [
            "logo-waveprint.svg",
            "app-icon.svg",
            "app-mark-original-06.png",
            "app-icon-original-06.png",
            "original-06-source-crop.png",
            "favicon.svg",
            "favicon.ico",
            "favicon-32.png",
            "icon-16.png",
            "icon-32.png",
            "icon-48.png",
            "icon-64.png",
            "icon-128.png",
            "icon-256.png",
            "icon-512.png",
        ]

        for name in expected_files:
            self.assertTrue((asset_dir / name).exists(), name)

        icon = app_server._favicon_svg()
        self.assertIn("waveprint-logo", icon)
        self.assertIn("wave-bars", icon)
        self.assertIn("fingerprint-ridges", icon)
        self.assertIn("upper-fingerprint-ridges", icon)
        self.assertIn("lower-fingerprint-ridges", icon)
        self.assertIn("waveprint-clear-band", icon)
        self.assertIn("waveprint-wave-isolation-band", icon)
        self.assertNotIn("<use href=\"#mark\"", (asset_dir / "app-icon.svg").read_text(encoding="utf-8"))
        self.assertIn("app-mark-original-06.png", app_server._INDEX_HTML)
        self.assertNotIn('src="/assets/brand/app-icon-original-06.png"', app_server._INDEX_HTML)
        self.assertNotIn('src="/assets/brand/app-icon.svg"', app_server._INDEX_HTML)
        self.assertIn("app-mark-img", app_server._INDEX_HTML)
        self.assertNotIn('<div class="app-mark">AI</div>', app_server._INDEX_HTML)
        for html in (app_server._INDEX_HTML, app_server._MODEL_CONFIG_HTML, app_server._SETTINGS_HTML):
            self.assertIn('/assets/brand/favicon-32.png', html)
            self.assertIn('/assets/brand/icon-256.png', html)

    def test_app_server_exposes_apply_review_action(self) -> None:
        self.assertIn("apply_review", app_server.recommended_actions("lyrics_review_ready"))
        self.assertNotIn("send_lyrics_review", app_server.recommended_actions("lyrics_review_ready"))
        self.assertNotIn("send_suno_review", app_server.recommended_actions("suno_prompt_ready"))
        with patch("ai_music_workflow.workflow.apply_review", return_value=self.tmp / "lyrics_final.docx") as apply_review:
            result = app_server.ACTIONS["apply_review"](self.tmp, "console_action", {"notes": "采用V1"})

        apply_review.assert_called_once_with(self.tmp, "console_action", notes_input="采用V1")
        self.assertEqual(result, self.tmp / "lyrics_final.docx")

    def test_app_server_project_review_actions_keep_structured_feedback(self) -> None:
        payload = {"notes": "最终有效", "structured_review": {"ratings": {"overall": 9}, "final_choice_reason": "副歌爆点有效"}}
        with patch("ai_music_workflow.workflow.write_project_review", return_value=self.tmp / "project_review.md") as write_review:
            result = app_server.ACTIONS["write_project_review"](self.tmp, "console_action", payload)
        write_review.assert_called_once_with(self.tmp, "console_action", notes="最终有效", structured_review=payload["structured_review"])
        self.assertEqual(result, self.tmp / "project_review.md")

        with patch("ai_music_workflow.workflow.archive_project_to_producer_library", return_value={"status": "archived"}) as archive:
            result = app_server.ACTIONS["archive_project"](self.tmp, "console_action", payload)
        archive.assert_called_once_with(
            self.tmp,
            "console_action",
            notes="最终有效",
            structured_review=payload["structured_review"],
            include_learning=False,
        )
        self.assertEqual(result["status"], "archived")

        with patch("ai_music_workflow.workflow.submit_project_learning_review", return_value={"status": "learning_review_ready"}) as learning_review:
            result = app_server.ACTIONS["submit_learning_review"](self.tmp, "console_action", payload)
        learning_review.assert_called_once_with(
            self.tmp,
            "console_action",
            notes="最终有效",
            structured_review=payload["structured_review"],
            dry_run=False,
            notify_feishu=True,
        )
        self.assertEqual(result["status"], "learning_review_ready")

        with patch("ai_music_workflow.workflow.resync_review_to_feishu", return_value={"status": "feishu_synced"}) as resync:
            result = app_server.ACTIONS["resync_feishu_review"](self.tmp, "console_action", {"dry_run": True})
        resync.assert_called_once_with(self.tmp, "console_action", dry_run=True)
        self.assertEqual(result["status"], "feishu_synced")

    def test_app_server_review_feedback_uses_workflow_review_handler(self) -> None:
        self.assertIn("review_feedback", app_server.recommended_actions("suno_ranked"))
        self.assertNotIn("send_suno_review", app_server.recommended_actions("suno_ranked"))
        with patch("ai_music_workflow.workflow.handle_feishu_review_text", return_value={"status": "processed"}) as handler:
            result = app_server.ACTIONS["review_feedback"](self.tmp, "console_action", {"text": "选取01作为最终结果保存"})

        self.assertEqual(result["status"], "processed")
        self.assertEqual(handler.call_args.args[:3], (self.tmp, "console_action", "选取01作为最终结果保存"))
        self.assertTrue(handler.call_args.kwargs["message_id"].startswith("app_review_"))

    def test_cli_apply_review_routes_non_lyrics_stage_to_stage_handler(self) -> None:
        root = workflow.create_project(self.tmp, "cli_stage_review", "demo")
        state = load_state(root)
        state["stage"] = "suno_ranked"
        save_state(root, state)
        args = SimpleNamespace(
            command="apply-review",
            name="cli_stage_review",
            notes="重新生成音频",
            notes_file=None,
            config=None,
        )

        with patch("ai_music_workflow.workflow.handle_feishu_review_text", return_value={"status": "processed"}) as handler:
            result = cli._dispatch(args, self.tmp)

        self.assertEqual(result["status"], "processed")
        self.assertEqual(handler.call_args.args[:3], (self.tmp, "cli_stage_review", "重新生成音频"))

    def test_send_suno_review_rejects_after_audio_review_stage(self) -> None:
        root = workflow.create_project(self.tmp, "suno_review_guard", "demo")
        state = load_state(root)
        state["stage"] = "suno_ranked"
        state["suno"]["prompt_docx"] = str(root / "04_docs" / "suno_prompt_package.docx")
        (root / "04_docs").mkdir(parents=True, exist_ok=True)
        (root / "04_docs" / "suno_prompt_package.docx").write_bytes(b"docx")
        save_state(root, state)

        with self.assertRaisesRegex(RuntimeError, "rank-suno"):
            workflow.send_suno_review(self.tmp, "suno_review_guard", dry_run=True)

    def test_app_server_assistant_chat_uses_project_chat_handler(self) -> None:
        with patch("ai_music_workflow.workflow.handle_project_chat_text", return_value={"status": "assistant_replied"}) as handler:
            result = app_server.ACTIONS["assistant_chat"](self.tmp, "console_action", {"text": "这版哪里还能优化？"})

        self.assertEqual(result["status"], "assistant_replied")
        self.assertEqual(handler.call_args.args[:3], (self.tmp, "console_action", "这版哪里还能优化？"))
        self.assertTrue(handler.call_args.kwargs["message_id"].startswith("app_chat_"))

    def test_app_server_generate_suno_accepts_custom_audio_count(self) -> None:
        with patch("ai_music_workflow.workflow.generate_suno", return_value={"status": "fallback_created"}) as generate:
            result = app_server.ACTIONS["generate_suno"](self.tmp, "console_action", {"audio_count": 5})

        self.assertEqual(result["status"], "fallback_created")
        self.assertEqual(generate.call_args.args[:2], (self.tmp, "console_action"))
        self.assertEqual(generate.call_args.kwargs["target_count"], 5)

    def test_app_server_review_workspace_exposes_suno_audio_and_final_selection(self) -> None:
        state = {
            "stage": "suno_ranked",
            "assistant": {"messages": [{"text": "hello", "reply": "hi"}]},
            "lyrics": {"final": "final lyrics", "final_model": "deepseek"},
            "suno": {
                "prompt_package": {"description": "rock", "tags_text": "Rock", "lyrics": "[Verse]"},
                "candidates": [{"candidate_number": 1, "title": "Song"}],
                "downloads": [{"candidate_number": 1, "path": str(self.tmp / "song.mp3")}],
                "final_selection": {"status": "approved"},
            },
        }

        workspace = app_server.build_review_workspace(state)

        self.assertEqual(workspace["stage"], "suno_ranked")
        self.assertTrue(workspace["app_primary"])
        self.assertEqual(workspace["focus_type"], "suno_audio")
        self.assertIn("App 内音频听审", workspace["headline"])
        self.assertIn("飞书", workspace["external_review"]["label"])
        self.assertEqual(workspace["pending_reviews"][0]["type"], "suno_audio")
        self.assertEqual(workspace["pending_reviews"][0]["count"], 1)
        self.assertIn("App 内", workspace["pending_reviews"][0]["primary_action"])
        self.assertEqual(workspace["lyrics"]["final_model"], "deepseek")
        self.assertEqual(workspace["suno_candidates"][0]["title"], "Song")
        self.assertEqual(workspace["final_selection"]["status"], "approved")
        self.assertEqual(workspace["assistant_messages"][0]["reply"], "hi")
        self.assertEqual(workspace["review_center"]["title"], "主审核中心")
        self.assertEqual(workspace["review_center"]["mode"], "suno_audio")
        self.assertIn("听审工作台", workspace["review_center"]["sections"])
        self.assertIn("制作人对话", workspace["review_center"]["sections"])
        quick_labels = [item["label"] for item in workspace["review_center"]["quick_commands"]]
        self.assertIn("选择 01 定稿", quick_labels)
        self.assertIn("重新生成音频", quick_labels)

    def test_review_workspace_backfills_processing_for_legacy_assistant_messages(self) -> None:
        state = {
            "stage": "suno_final_approved",
            "assistant": {
                "messages": [
                    {
                        "type": "question",
                        "text": "现在项目到哪一步了？",
                        "reply": "当前处于本地模拟模式。",
                        "provider": "mock_pop",
                    }
                ]
            },
        }

        workspace = app_server.build_review_workspace(state)

        message = workspace["assistant_messages"][0]
        self.assertEqual(message["provider"], "local_status")
        self.assertIn("成品已定稿", message["reply"])
        self.assertIn("提交学习样本审核", message["reply"])
        processing = workspace["assistant_messages"][0]["processing"]
        self.assertEqual(processing["mode"], "local")
        self.assertFalse(processing["model_required"])
        self.assertFalse(processing["external_model_used"])
        self.assertIn("本地状态", processing["label"])

    def test_review_workspace_backfills_suno_status_questions_as_local(self) -> None:
        state = {
            "stage": "suno_browser_task_ready",
            "suno": {"prompt_package": {"description": "Chinese rock", "tags_text": "Rock", "lyrics": "[Verse]"}},
            "assistant": {
                "messages": [
                    {
                        "type": "question",
                        "text": "检查 Suno 浏览器准备状态，告诉我还缺什么",
                        "reply": "当前处于本地模拟模式。",
                        "provider": "mock_pop",
                    }
                ]
            },
        }

        workspace = app_server.build_review_workspace(state)

        message = workspace["assistant_messages"][0]
        self.assertEqual(message["provider"], "local_status")
        self.assertIn("Suno 浏览器准备状态", message["reply"])
        processing = workspace["assistant_messages"][0]["processing"]
        self.assertEqual(processing["mode"], "local")
        self.assertFalse(processing["model_required"])
        self.assertFalse(processing["external_model_used"])
        self.assertFalse(processing["may_cost"])

    def test_home_review_center_combines_audio_listening_and_chat_controls(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("主审核中心", html)
        self.assertIn("听审工作台", html)
        self.assertIn("学习样本审核", html)
        self.assertIn("通过并加入学习", html)
        self.assertIn("不加入学习", html)
        self.assertIn("制作人对话联动", html)
        self.assertIn("mainReviewCenter", html)
        self.assertIn("submitAudioReviewCommand", html)
        self.assertIn("selectCandidateForFinal", html)
        self.assertIn("fillTemplate(\"reviewWorkbenchText\"", html)
        self.assertIn("填入选 ${code}", html)
        self.assertIn("不会直接提交", html)
        self.assertIn("sendReviewTextToAssistant", html)

    def test_app_server_review_workspace_has_pending_lyrics_and_suno_prompt(self) -> None:
        lyrics_state = {
            "stage": "lyrics_review_ready",
            "lyrics": {"top3": [{"version": "V1"}, {"version": "V2"}], "review_docx": str(self.tmp / "lyrics.docx")},
        }
        suno_state = {
            "stage": "suno_prompt_ready",
            "suno": {"prompt_package": {"description": "rock"}, "prompt_docx": str(self.tmp / "suno.docx")},
        }
        learning_state = {
            "stage": "learning_review_ready",
            "learning_review": {"docx": str(self.tmp / "learning.docx"), "status": "waiting_for_producer"},
        }

        lyrics_workspace = app_server.build_review_workspace(lyrics_state)
        suno_workspace = app_server.build_review_workspace(suno_state)
        learning_workspace = app_server.build_review_workspace(learning_state)

        self.assertEqual(lyrics_workspace["pending_reviews"][0]["type"], "lyrics")
        self.assertEqual(lyrics_workspace["pending_reviews"][0]["count"], 2)
        self.assertEqual(lyrics_workspace["focus_type"], "lyrics")
        self.assertTrue(lyrics_workspace["app_primary"])
        self.assertEqual(suno_workspace["pending_reviews"][0]["type"], "suno_prompt")
        self.assertEqual(suno_workspace["pending_reviews"][0]["count"], 1)
        self.assertEqual(suno_workspace["focus_type"], "suno_prompt")
        self.assertIn("App 内", suno_workspace["headline"])
        self.assertEqual(learning_workspace["pending_reviews"][0]["type"], "learning_sample")
        self.assertEqual(learning_workspace["pending_reviews"][0]["count"], 1)
        self.assertEqual(learning_workspace["focus_type"], "learning_sample")
        self.assertIn("App 内", learning_workspace["external_review"]["summary"])

    def test_review_workspace_exposes_dual_link_status_for_learning_review(self) -> None:
        state = {
            "stage": "learning_review_ready",
            "learning_review": {
                "status": "waiting_for_producer",
                "docx": str(self.tmp / "learning.docx"),
                "app_review": {"status": "waiting_for_producer"},
                "mobile_review": {"status": "feishu_failed", "sent": False, "channel": "feishu", "error": "offline"},
            },
        }

        workspace = app_server.build_review_workspace(state)

        links = workspace["review_links"]
        self.assertEqual(links["app"]["status"], "waiting")
        self.assertEqual(links["feishu"]["status"], "failed")
        self.assertTrue(links["feishu"]["can_resync"])
        self.assertIn("offline", links["feishu"]["detail"])
        self.assertEqual(links["sync_summary"]["state"], "app_waiting_feishu_failed")
        self.assertEqual(links["sync_summary"]["primary_channel"], "app")
        self.assertIn("App", links["sync_summary"]["next_action"])

    def test_review_workspace_summarizes_dual_waiting_when_feishu_sent(self) -> None:
        state = {
            "stage": "learning_review_ready",
            "learning_review": {
                "status": "waiting_for_producer",
                "docx": str(self.tmp / "learning.docx"),
                "app_review": {"status": "waiting_for_producer"},
                "mobile_review": {"status": "sent", "sent": True, "channel": "feishu", "updated_at": "2026-06-19T08:00:00"},
            },
        }

        workspace = app_server.build_review_workspace(state)

        summary = workspace["review_links"]["sync_summary"]
        self.assertEqual(summary["state"], "dual_waiting")
        self.assertEqual(summary["primary_channel"], "both")
        self.assertIn("App", summary["label"])
        self.assertIn("飞书", summary["label"])
        self.assertEqual(workspace["review_links"]["feishu"]["updated_at"], "2026-06-19T08:00:00")

    def test_review_workspace_explains_learning_memory_status(self) -> None:
        final_workspace = app_server.build_review_workspace({"stage": "suno_final_approved"})
        learning_workspace = app_server.build_review_workspace(
            {
                "stage": "learning_review_ready",
                "learning_review": {
                    "status": "waiting_for_producer",
                    "docx": str(self.tmp / "learning.docx"),
                    "app_review": {"status": "waiting_for_producer"},
                },
            }
        )
        archived_workspace = app_server.build_review_workspace(
            {
                "stage": "suno_final_approved",
                "archive": {
                    "producer_library": {
                        "learning": {"status": "skipped_requires_explicit_learning_approval"},
                    },
                },
            }
        )

        self.assertEqual(final_workspace["learning_decision"]["state"], "not_submitted")
        self.assertIn("尚未加入学习记忆", final_workspace["learning_decision"]["label"])
        self.assertIn("提交学习样本审核", final_workspace["learning_decision"]["next_action"])
        self.assertEqual(learning_workspace["learning_decision"]["state"], "waiting_review")
        self.assertIn("通过后才会写入学习记忆", learning_workspace["learning_decision"]["impact"])
        self.assertEqual(archived_workspace["learning_decision"]["state"], "archived_without_learning")
        self.assertIn("只归档", archived_workspace["learning_decision"]["label"])

    def test_review_workspace_pending_items_are_actionable_task_cards(self) -> None:
        lyrics_workspace = app_server.build_review_workspace(
            {
                "stage": "lyrics_review_ready",
                "lyrics": {"top3": [{"version": "V1"}, {"version": "V2"}, {"version": "V3"}], "review_docx": str(self.tmp / "lyrics.docx")},
            }
        )
        learning_workspace = app_server.build_review_workspace(
            {
                "stage": "learning_review_ready",
                "learning_review": {"status": "waiting_for_producer", "docx": str(self.tmp / "learning.docx")},
            }
        )

        lyrics_task = lyrics_workspace["pending_reviews"][0]
        self.assertIn("decision_prompt", lyrics_task)
        self.assertIn("选择最终歌词方向", lyrics_task["decision_prompt"])
        self.assertIn("重新生成歌词", lyrics_task["available_actions"])
        self.assertIn("通过后会进入歌词定稿", lyrics_task["risk_note"])
        self.assertEqual(lyrics_task["file_label"], "歌词审核文档")

        learning_task = learning_workspace["pending_reviews"][0]
        self.assertIn("是否写入制作人学习记忆", learning_task["decision_prompt"])
        self.assertIn("不加入学习", learning_task["available_actions"])
        self.assertIn("通过后才会写入学习记忆", learning_task["risk_note"])
        self.assertEqual(learning_task["file_label"], "学习样本审核文档")

    def test_review_workspace_exposes_current_decision_guide(self) -> None:
        lyrics_workspace = app_server.build_review_workspace(
            {
                "stage": "lyrics_review_ready",
                "lyrics": {"top3": [{"version": "V1"}, {"version": "V2"}]},
            }
        )
        suno_workspace = app_server.build_review_workspace(
            {
                "stage": "suno_prompt_ready",
                "suno": {"prompt_package": {"description": "rock", "tags_text": "Rock", "lyrics": "[Verse]"}},
            }
        )
        ranked_workspace = app_server.build_review_workspace(
            {
                "stage": "suno_ranked",
                "suno": {"candidates": [{"candidate_number": 1, "title": "A"}]},
            }
        )

        guide = lyrics_workspace["decision_guide"]

        self.assertEqual(guide["stage"], "lyrics_review_ready")
        self.assertIn("focus", guide)
        self.assertIn("decision", guide)
        self.assertIn("outcomes", guide)
        self.assertEqual([item["action"] for item in guide["outcomes"]], ["approve", "revise", "regenerate"])
        self.assertTrue(guide["focus"])
        self.assertTrue(guide["decision"])
        self.assertTrue(guide["next_hint"])
        self.assertEqual(suno_workspace["decision_guide"]["focus_type"], "suno_prompt")
        self.assertEqual(ranked_workspace["decision_guide"]["focus_type"], "suno_audio")
        self.assertIn("regenerate", [item["action"] for item in ranked_workspace["decision_guide"]["outcomes"]])

    def test_review_workspace_exposes_current_task_priority(self) -> None:
        audio_workspace = app_server.build_review_workspace(
            {
                "stage": "suno_ranked",
                "suno": {"candidates": [{"candidate_number": 1, "title": "A"}]},
            }
        )
        priority = audio_workspace["review_priority"]

        self.assertEqual(priority["state"], "active")
        self.assertEqual(priority["primary_type"], "suno_audio")
        self.assertIn("成品音频听审", priority["primary_title"])
        self.assertIn("先听完全部候选", priority["why"])
        self.assertIn("选择最终版本", priority["after"])
        self.assertFalse(priority["navigation_only"])

    def test_review_workspace_explains_empty_state_and_next_action(self) -> None:
        created_workspace = app_server.build_review_workspace({"stage": "created"})
        final_lyrics_workspace = app_server.build_review_workspace(
            {
                "stage": "lyrics_final_ready",
                "lyrics": {"final": "final lyrics"},
            }
        )

        created_empty = created_workspace["review_empty_state"]
        self.assertEqual(created_empty["state"], "no_review_needed")
        self.assertIn("当前不用审核", created_empty["headline"])
        self.assertIn("项目刚创建", created_empty["why"])
        self.assertEqual(created_empty["next_action"], "make_strategy")
        self.assertIn("生成创作方案", created_empty["next_label"])
        self.assertEqual(created_empty["target"], "actions")

        final_empty = final_lyrics_workspace["review_empty_state"]
        self.assertEqual(final_empty["state"], "ready_for_next_step")
        self.assertIn("最终歌词已准备好", final_empty["why"])
        self.assertEqual(final_empty["next_action"], "make_suno_prompt")
        self.assertIn("生成 Suno 制作包", final_empty["next_label"])

    def test_next_action_summary_stays_consistent_across_entry_points(self) -> None:
        root = workflow.create_project(self.tmp, "next_action_consistency", "demo")
        state = load_state(root)
        state["stage"] = "lyrics_final_ready"
        state["lyrics"]["final"] = "[Verse 1]\n测试歌词"
        save_state(root, state)

        project = next(item for item in app_server.list_projects(self.tmp) if item["name"] == root.name)
        detail = app_server.get_project_detail(self.tmp, root.name)
        summary = project["next_action_summary"]
        empty_state = detail["review_workspace"]["review_empty_state"]

        self.assertEqual(summary, detail["next_action_summary"])
        self.assertEqual(summary["action"], "make_suno_prompt")
        self.assertEqual(summary["action_label"], "生成 Suno 制作包")
        self.assertEqual(project["project_card"]["next_step"], summary["instruction"])
        self.assertEqual(project["task_focus"]["reason"], summary["task_hint"])
        self.assertEqual(empty_state["next_action"], summary["action"])
        self.assertEqual(empty_state["next_label"], summary["action_label"])
        self.assertEqual(empty_state["next_hint"], summary["review_hint"])
        self.assertEqual(empty_state["target"], summary["target"])

    def test_project_detail_exposes_stage_brief_for_top_panel(self) -> None:
        review = workflow.create_project(self.tmp, "stage_brief_review", "demo")
        state = load_state(review)
        state["stage"] = "suno_prompt_ready"
        state["suno"]["prompt_package"] = {"title": "测试歌", "description": "Chinese Rock"}
        save_state(review, state)

        ready = workflow.create_project(self.tmp, "stage_brief_ready", "demo")
        ready_state = load_state(ready)
        ready_state["stage"] = "lyrics_final_ready"
        ready_state["lyrics"]["final"] = "[Verse 1]\n测试歌词"
        save_state(ready, ready_state)

        review_brief = app_server.get_project_detail(self.tmp, review.name)["project_stage_brief"]
        ready_brief = app_server.get_project_detail(self.tmp, ready.name)["project_stage_brief"]

        self.assertEqual(review_brief["stage"], "suno_prompt_ready")
        self.assertTrue(review_brief["decision_required"])
        self.assertIn("需要你决策", review_brief["decision_label"])
        self.assertIn("Suno 制作包", review_brief["why_here"])
        self.assertEqual(review_brief["next_action_label"], "进入审核工作台")
        self.assertEqual(review_brief["target"], "review")

        self.assertFalse(ready_brief["decision_required"])
        self.assertIn("不需要你审核", ready_brief["decision_label"])
        self.assertIn("最终歌词", ready_brief["why_here"])
        self.assertEqual(ready_brief["next_action_label"], "生成 Suno 制作包")
        self.assertEqual(ready_brief["target"], "actions")

    def test_review_priority_prefers_earlier_workflow_step_when_multiple_pending(self) -> None:
        pending = [
            {"type": "learning_sample", "title": "制作人学习样本审核", "primary_action": "确认是否学习"},
            {"type": "suno_audio", "title": "成品音频听审", "primary_action": "选择最终版本"},
            {"type": "lyrics", "title": "歌词候选审核", "primary_action": "选择歌词"},
        ]

        priority = app_server.build_review_priority(pending, "learning_review_ready", {"next_hint": "按顺序处理"})

        self.assertEqual(priority["primary_type"], "lyrics")
        self.assertEqual([item["type"] for item in priority["ordered_tasks"]], ["lyrics", "suno_audio", "learning_sample"])
        self.assertIn("歌词决定", priority["why"])
        self.assertEqual(priority["count"], 3)

    def test_review_workspace_exposes_feedback_history_comparison(self) -> None:
        fake_key = "sk" + "-proj-" + "secret-value-1234567890"
        logs = [
            {
                "time": "2026-06-20T11:00:00",
                "event": "feishu_event_review",
                "payload": {
                    "message_id": "app_review_1",
                    "stage": "suno_prompt_ready",
                    "action": {
                        "type": "suno_prompt_feedback",
                        "notes": f"调整提示词：加入高品质音频 {fake_key}",
                        "reply_text": "已按意见生成新版 Suno 制作包。",
                    },
                    "provider": "doubao",
                },
            },
            {
                "time": "2026-06-20T11:10:00",
                "event": "sync_feishu_workspace",
                "payload": {
                    "stage": "suno_ranked",
                    "action": "suno_audio_review_notes_recorded",
                    "summary": "飞书听审意见已转成重新出歌任务。",
                },
            },
        ]

        workspace = app_server.build_review_workspace({"stage": "suno_ranked"}, logs=logs)

        history = workspace["review_history"]
        self.assertEqual(history["count"], 2)
        self.assertEqual(history["items"][0]["target"], "suno_prompt")
        self.assertEqual(history["items"][0]["source"], "App 内审核")
        self.assertEqual(history["items"][0]["model"], "doubao")
        self.assertIn("调整提示词", history["items"][0]["feedback"])
        self.assertIn("已按意见生成新版", history["items"][0]["result"])
        self.assertEqual(history["items"][1]["target"], "audio")
        self.assertEqual(history["items"][1]["source"], "飞书移动端")
        text = json.dumps(history, ensure_ascii=False)
        self.assertIn("[已隐藏密钥]", text)
        self.assertNotIn(fake_key, text)

    def test_review_workspace_ui_renders_feedback_history_comparison(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("renderReviewHistoryComparison", html)
        self.assertIn("review_history", html)
        self.assertIn("renderReviewCollapsible", html)
        self.assertIn("reviewHistoryPanel", html)
        self.assertIn("review-history-panel", html)
        self.assertIn("\\u4e0a\\u4e00\\u8f6e\\u53cd\\u9988", escaped)
        self.assertIn("\\u5904\\u7406\\u7ed3\\u679c", escaped)
        self.assertIn("\\u6765\\u6e90", escaped)
        self.assertIn("\\u5c55\\u5f00\\u67e5\\u770b\\u4e0a\\u4e00\\u8f6e\\u53cd\\u9988", escaped)

    def test_review_workspace_ui_collapses_secondary_context_panels(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("renderReviewCollapsible", html)
        self.assertIn("reviewLinkStatusPanel", html)
        self.assertIn("reviewHistoryPanel", html)
        self.assertIn("feishuMobileStatus", html)
        self.assertIn("review-mobile-strip", html)
        self.assertIn("review-sync-strip", html)
        self.assertIn("<details", html)
        self.assertIn("\\u5ba1\\u6838\\u540c\\u6b65\\u72b6\\u6001", escaped)
        self.assertIn("\\u5386\\u53f2\\u53cd\\u9988\\u5bf9\\u7167", escaped)
        self.assertIn("\\u98de\\u4e66\\u79fb\\u52a8\\u5165\\u53e3", escaped)
        self.assertIn("\\u79fb\\u52a8\\u540c\\u6b65\\u72b6\\u6001", escaped)
        self.assertIn("\\u9700\\u8981\\u770b\\u79fb\\u52a8\\u7aef\\u72b6\\u6001\\u65f6\\u5c55\\u5f00", escaped)

    def test_review_workspace_ui_moves_mobile_and_history_after_material_sections(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("renderFeishuMobileStatus(data, context={})", html)
        self.assertIn("hasPendingReview", html)
        self.assertIn("open: shouldOpen", html)
        self.assertIn("if (!shouldOpen)", html)
        self.assertIn("\\u6709\\u5f85\\u5904\\u7406\\u79fb\\u52a8\\u7aef\\u4e8b\\u9879\\u65f6\\u624d\\u9ed8\\u8ba4\\u5c55\\u5f00", escaped)
        self.assertIn("\\u5f53\\u524d\\u6ca1\\u6709\\u79fb\\u52a8\\u7aef\\u5f85\\u5904\\u7406\\u4e8b\\u9879", escaped)
        self.assertIn("\\u7a7a\\u95f2\\u65f6\\u4fdd\\u6301\\u6536\\u8d77", escaped)
        self.assertLess(html.index("renderReviewDecisionGuide(data.decision_guide)"), html.index("renderReviewHistoryComparison(data.review_history)"))
        self.assertLess(html.index("renderPendingReviewQueue(pendingReviews)"), html.index("renderFeishuMobileStatus(feishuMobile, {hasPendingReview"))

    def test_review_workspace_ui_renders_learning_decision_panel(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("renderLearningDecisionPanel", html)
        self.assertIn("learning_decision", html)
        self.assertIn("学习记忆状态", html)
        self.assertIn("只归档不学习", html)
        self.assertIn("通过后才会写入学习记忆", html)

    def test_review_workspace_ui_renders_learning_panel_as_collapsible_context(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("renderLearningDecisionPanel", html)
        self.assertIn("learning-decision-panel", html)
        self.assertIn("open: item.state === \"waiting_review\"", html)
        self.assertIn("\\u53ea\\u5728\\u9700\\u8981\\u786e\\u8ba4\\u662f\\u5426\\u5b66\\u4e60\\u65f6\\u5c55\\u5f00", escaped)

    def test_review_workspace_ui_renders_next_step_as_compact_strip(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("review-next-step-strip", html)
        self.assertIn("review-next-step-head", html)
        self.assertIn("\\u4e0b\\u4e00\\u6b65\\u63d0\\u793a", escaped)
        self.assertIn("\\u5f53\\u524d\\u6ca1\\u6709\\u9700\\u8981\\u63d0\\u4ea4\\u7684\\u5ba1\\u6838\\u610f\\u89c1", escaped)
        self.assertNotIn("<h3>当前不用审核</h3>", html)

    def test_review_workspace_ui_renders_actionable_review_task_cards(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("renderPendingReviewTaskCard", html)
        self.assertIn("decision_prompt", html)
        self.assertIn("要你决定", html)
        self.assertIn("可选操作", html)
        self.assertIn("风险提示", html)
        self.assertIn("相关文件", html)

    def test_review_workspace_ui_collapses_single_item_pending_queue(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("renderPendingReviewQueue", html)
        self.assertIn("review-pending-queue", html)
        self.assertIn("open: items.length > 1", html)
        self.assertIn("blocks.push(renderPendingReviewQueue(pendingReviews));", html)
        self.assertIn("\\u5f53\\u524d\\u53ea\\u6709 1 \\u9879\\u5f85\\u5ba1", escaped)
        self.assertIn("\\u4e3b\\u51b3\\u7b56\\u5df2\\u5728\\u4e0a\\u65b9\\u5c55\\u793a", escaped)

    def test_review_workspace_ui_opens_stage_sections_only_when_active(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("activeLyricsReview", html)
        self.assertIn("activeSunoPromptReview", html)
        self.assertIn("activeAudioReview", html)
        self.assertIn("open: activeLyricsReview", html)
        self.assertIn("open: activeSunoPromptReview", html)
        self.assertIn("open: activeAudioReview", html)
        self.assertIn("review-stage-section", html)
        self.assertIn('if (node.tagName === "DETAILS") node.open = true;', html)
        self.assertIn("\\u672a\\u5230\\u6b4c\\u8bcd\\u5ba1\\u6838\\u9636\\u6bb5\\u6216\\u6b4c\\u8bcd\\u5df2\\u5b8c\\u6210", escaped)
        self.assertIn("\\u672a\\u5230\\u5236\\u4f5c\\u5305\\u5ba1\\u6838\\u9636\\u6bb5\\u6216\\u5236\\u4f5c\\u5305\\u5df2\\u901a\\u8fc7", escaped)
        self.assertIn("\\u672a\\u5230\\u542c\\u5ba1\\u9636\\u6bb5\\u6216\\u97f3\\u9891\\u5df2\\u5b9a\\u7a3f", escaped)

    def test_review_workspace_ui_uses_single_formal_review_input(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("reviewDecisionComposer", html)
        self.assertIn("reviewWorkbenchText", html)
        self.assertIn("focusReviewDecisionComposer", html)
        self.assertIn("focus({preventScroll:true})", html)
        self.assertIn("requestAnimationFrame(() => requestAnimationFrame", html)
        self.assertIn("reviewDraftTargetFromStage", html)
        self.assertIn('return "reviewWorkbenchText";', html)
        self.assertNotIn('id="lyricsReviewText"', html)
        self.assertNotIn('id="sunoPromptReviewText"', html)
        self.assertNotIn('id="audioReviewText"', html)
        self.assertNotIn('value="lyricsReviewText"', html)
        self.assertNotIn('value="sunoPromptReviewText"', html)
        self.assertNotIn('value="audioReviewText"', html)
        self.assertIn("\\u6b63\\u5f0f\\u5ba1\\u6838\\u610f\\u89c1\\u8bf7\\u5728\\u4e0a\\u65b9", escaped)
        self.assertIn("\\u56de\\u5230\\u5ba1\\u6838\\u51b3\\u7b56\\u533a", escaped)
        self.assertIn("\\u5e76\\u628a\\u5149\\u6807\\u653e\\u8fdb\\u5ba1\\u6838\\u610f\\u89c1\\u6846", escaped)

    def test_review_workspace_ui_renders_current_decision_guide(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("renderReviewDecisionGuide", html)
        self.assertIn("decision_guide", html)
        self.assertIn("reviewTargetFromReviewType", html)
        self.assertIn("\\u5f53\\u524d\\u9700\\u8981\\u4f60\\u51b3\\u5b9a", escaped)
        self.assertIn("\\u5f53\\u524d\\u4efb\\u52a1", escaped)
        self.assertIn("\\u9700\\u8981\\u51b3\\u5b9a", escaped)
        self.assertIn("\\u8df3\\u5230\\u5904\\u7406\\u4f4d\\u7f6e", escaped)
        self.assertIn("\\u9009\\u62e9\\u540e\\u7684\\u7ed3\\u679c", escaped)

    def test_review_workspace_ui_avoids_duplicate_priority_panel(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("\\u8df3\\u5230\\u5904\\u7406\\u4f4d\\u7f6e", escaped)
        self.assertNotIn("blocks.push(renderReviewPriorityPanel(data.review_priority));", html)
        self.assertNotIn("\\u4e3a\\u4ec0\\u4e48\\u5148\\u5904\\u7406", escaped)
        self.assertNotIn("\\u5904\\u7406\\u540e\\u4f1a\\u8fdb\\u5165", escaped)

    def test_review_workspace_ui_renders_empty_state_panel(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("renderReviewEmptyState", html)
        self.assertIn("renderModuleEmptyLine", html)
        self.assertIn("module-empty-line", html)
        self.assertIn("review_empty_state", html)
        self.assertIn("review-empty-panel", html)
        self.assertIn("review-next-step-strip", html)
        self.assertIn("\\u4e0b\\u4e00\\u6b65\\u63d0\\u793a", escaped)
        self.assertIn("\\u5f53\\u524d\\u6ca1\\u6709\\u9700\\u8981\\u63d0\\u4ea4\\u7684\\u5ba1\\u6838\\u610f\\u89c1", escaped)

    def test_review_workspace_ui_has_stage_specific_review_templates(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("renderReviewTemplateButtons", html)
        self.assertIn("review-template-chip", html)
        self.assertIn("lyrics_select_v2", html)
        self.assertIn("lyrics_minor_revision", html)
        self.assertIn("suno_approve_generate", html)
        self.assertIn("suno_high_quality_audio", html)
        self.assertIn("audio_select_01", html)
        self.assertIn("audio_regenerate_all", html)
        self.assertIn("learning_approve", html)
        self.assertIn("learning_archive_only", html)
        self.assertIn("\\u9009\\u62e9V2\\u4f5c\\u4e3a\\u6700\\u7ec8\\u6b4c\\u8bcd", escaped)
        self.assertIn("\\u901a\\u8fc7\\uff0c\\u5f00\\u59cb\\u51fa\\u6b4c", escaped)
        self.assertIn("\\u5168\\u90e8\\u4e0d\\u6ee1\\u610f\\uff0c\\u91cd\\u65b0\\u751f\\u6210\\u97f3\\u9891", escaped)

    def test_review_workspace_ui_has_dual_link_status_and_resync_action(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("renderReviewLinkStatus", html)
        self.assertIn("resyncFeishuReview", html)
        self.assertIn("review_links", html)
        self.assertIn("sync_summary", html)
        self.assertIn("review-sync-strip", html)
        self.assertIn("needsAttention", html)
        self.assertIn("open: needsAttention", html)
        self.assertIn("审核同步状态", html)
        self.assertIn("同步总览", html)
        self.assertIn("下一步建议", html)

    def test_review_action_feedback_ui_summarizes_completed_actions(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("actionFeedbackPanel", html)
        self.assertIn("renderActionFeedback", html)
        self.assertIn("renderCompactActionFeedback", html)
        self.assertIn("renderActionJobState", html)
        self.assertIn("summarizeActionResult", html)
        self.assertIn("collectActionResultFiles", html)
        self.assertIn("renderActionOutcomeCards", html)
        self.assertIn("actionFeedbackPrimaryTarget", html)
        self.assertIn("actionFeedbackFileSummary", html)
        self.assertIn("action-feedback-job-state", html)
        self.assertIn("pending_submission:true", html)
        self.assertIn("request_submitting", html)
        self.assertIn("job_started", html)
        self.assertIn("runActionForProject(projectName, action)", html)
        self.assertIn('renderActionFeedback({status:"running", action, pending_submission:true', html)
        self.assertIn("showInstantFeedback", html)
        self.assertIn("instant_feedback", html)
        self.assertIn("instant_navigation", html)
        self.assertIn("instant_file_open", html)
        escaped = html.encode("unicode_escape").decode("ascii")
        self.assertIn("\\u6587\\u4ef6\\u6e05\\u5355", escaped)
        self.assertIn("instant_check", html)
        self.assertIn("compact_feedback", html)
        self.assertIn("action-feedback compact", html)
        self.assertIn("action-feedback-compact-line", html)
        self.assertIn("操作已响应", html)
        self.assertIn("轻量操作", html)
        self.assertIn("action-feedback-outcome", html)
        self.assertIn("刚刚完成", html)
        self.assertIn("生成文件", html)
        self.assertIn("下一步建议", html)
        self.assertIn("打开文件", html)

        escaped = html.encode("unicode_escape").decode("ascii")
        self.assertIn("\\u521a\\u521a\\u5904\\u7406", escaped)
        self.assertIn("\\u751f\\u6210\\u6216\\u66f4\\u65b0", escaped)
        self.assertIn("\\u5efa\\u8bae\\u4e0b\\u4e00\\u6b65", escaped)
        self.assertIn("\\u67e5\\u770b\\u5ba1\\u6838\\u5de5\\u4f5c\\u53f0", escaped)
        self.assertIn("\\u67e5\\u770b\\u51fa\\u6b4c\\u9a7e\\u9a76\\u8231", escaped)
        self.assertIn("\\u8bf7\\u6c42\\u5df2\\u63a5\\u6536", escaped)
        self.assertIn("\\u540e\\u53f0\\u4efb\\u52a1\\u5df2\\u521b\\u5efa", escaped)
        self.assertIn("\\u8bf7\\u4e0d\\u8981\\u91cd\\u590d\\u70b9\\u51fb", escaped)

    def test_action_feedback_ui_renders_producer_receipt_checklist(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("renderActionReceiptChecklist", html)
        self.assertIn("actionFeedbackNotice", html)
        self.assertIn("action-feedback-receipt", html)
        self.assertIn("action-feedback-receipt-cell", html)

        escaped = html.encode("unicode_escape").decode("ascii")
        self.assertIn("\\u521a\\u521a\\u505a\\u4e86\\u4ec0\\u4e48", escaped)
        self.assertIn("\\u751f\\u6210\\u4e86\\u4ec0\\u4e48\\u6587\\u4ef6", escaped)
        self.assertIn("\\u4e0b\\u4e00\\u6b65\\u53bb\\u54ea", escaped)
        self.assertIn("\\u9700\\u8981\\u6ce8\\u610f", escaped)

    def test_home_common_navigation_paths_have_feedback(self) -> None:
        html = app_server._INDEX_HTML

        for marker in [
            "setConsoleView",
            "selectProjectWithFeedback",
            "openTaskFocus",
            "focusHomeTarget",
            "scrollToReviewWorkspace",
            "scrollToSunoRecovery",
            "scrollToActionsPanel",
            "scrollToFinalReviewBox",
            "focusReviewTarget",
            "focusReviewDecisionComposer",
            "openSunoDiagnostics",
            "showInstantFeedback",
            "instant_navigation",
            "select_project",
            "任务台定位",
            "已进入项目",
            "已切到审核中心",
            "已切到出歌中心",
            "已切到定稿中心",
            "已切到制作人对话",
            "已切到项目记录",
            "已切到设置中心",
            "已定位到审核决策区",
        ]:
            self.assertIn(marker, html)

    def test_lightweight_ui_actions_use_unified_feedback_wrapper(self) -> None:
        html = app_server._INDEX_HTML

        for marker in [
            "showUiActionFeedback",
            "uiActionFeedbackCopy",
            "ui_action_feedback",
            "ui_action_navigation",
            "ui_action_selection",
            "ui_action_filter",
            "ui_action_prefill",
            "ui_action_open",
            "selectProjectWithFeedback(projectName)",
            "setProjectFilter(kind)",
            "setProjectLearningFilter(kind)",
            "fillAssistantPrompt(text)",
            "fillTemplate(targetId, text)",
            "selectCandidateForFinal(code)",
            "focusReviewDecisionComposer()",
            "scrollToProjectOperations()",
            "openSunoDiagnostics()",
        ]:
            self.assertIn(marker, html)

    def test_review_workspace_assistant_handoff_has_clear_feedback(self) -> None:
        html = app_server._INDEX_HTML

        for marker in [
            "instant_assistant_prefill",
            "已填入制作人对话",
            "内容已放进制作人对话输入框，还没有发送，也不会推进项目流程。",
            "assistant_prefill",
            "instant_review_handoff",
            "已转交助手整理",
            "整理完成后，请回到审核决策区确认内容，再作为正式审核提交。",
            "review_to_assistant",
            "setReviewSubmitStatus(statusId, \"已转交助手整理",
            "sendReviewTextToAssistant('reviewWorkbenchText')",
        ]:
            self.assertIn(marker, html)

    def test_audio_review_regeneration_shows_submit_status(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("audioReviewStatus", html)
        self.assertIn("reviewDecisionStatus", html)
        self.assertIn("review-submit-status", html)
        self.assertIn("setReviewSubmitStatus", html)
        self.assertIn("reviewStatusIds", html)
        self.assertIn("reviewSubmitActionLabel", html)
        self.assertIn("updateReviewSubmitStatusFromJob", html)
        self.assertIn("pending_submission", html)
        self.assertIn('submitReviewText(value, {source:"audioReview", statusId:"reviewDecisionStatus", secondaryStatusId:"audioReviewStatus"})', html)
        self.assertIn("focusReviewDecisionComposer", html)
        self.assertIn("\\u5df2\\u63a5\\u6536", escaped)
        self.assertIn("\\u6b63\\u5728\\u521b\\u5efa\\u540e\\u53f0\\u4efb\\u52a1", escaped)
        self.assertIn("\\u540e\\u53f0\\u4efb\\u52a1\\u5df2\\u521b\\u5efa", escaped)
        self.assertIn("\\u5904\\u7406\\u5b8c\\u6210", escaped)
        self.assertIn("\\u5904\\u7406\\u5931\\u8d25", escaped)
        self.assertIn("\\u91cd\\u65b0\\u751f\\u6210\\u97f3\\u9891", escaped)
        self.assertIn("\\u9009\\u62e9\\u6700\\u7ec8\\u7248\\u672c", escaped)
        self.assertIn("\\u586b\\u5165\\u9009 01", escaped)
        self.assertIn("\\u8fd8\\u6ca1\\u6709\\u6b63\\u5f0f\\u63d0\\u4ea4", escaped)

    def test_final_review_ui_renders_three_way_decision_panel(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("renderFinalDecisionChoices", html)
        self.assertIn("final-decision-panel", html)
        self.assertIn("final-decision-grid", html)
        self.assertIn("final_decision_review", html)
        self.assertIn("final_decision_learning", html)
        self.assertIn("final_decision_archive", html)
        self.assertIn("finalizationPanel", html)
        self.assertIn("viewFinalButton", html)
        self.assertIn('body[data-console-view="final"] #finalizationPanel', html)
        self.assertIn('setConsoleView("final")', html)
        self.assertIn("\\u5148\\u6574\\u7406\\u9879\\u76ee\\u590d\\u76d8", escaped)
        self.assertIn("\\u63d0\\u4ea4\\u5b66\\u4e60\\u6837\\u672c\\u5ba1\\u6838", escaped)
        self.assertIn("\\u53ea\\u4fdd\\u5b58\\u9879\\u76ee\\u8d44\\u6599", escaped)

    def test_suno_center_shows_generation_count_and_current_downloads(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("renderSunoCenterGeneratePanel", html)
        self.assertIn("renderSunoGenerateControl(\"center\")", html)
        self.assertIn("sunoGeneratePanel", html)
        self.assertIn("sunoAudioCount${suffix}", html)
        self.assertIn("context === \"center\" ? \"Center\" : \"\"", html)
        self.assertIn("runGenerateSunoWithCount(${JSON.stringify(inputId)})", html)
        self.assertIn("renderSunoCurrentDownloads", html)
        self.assertIn("sunoCurrentDownloads", html)
        self.assertIn("suno-current-table", html)
        self.assertIn("audio-asset-row", html)
        self.assertIn("renderSunoPrimaryTask", html)
        self.assertIn("sunoPrimaryTask", html)
        self.assertIn("suno-center-workbench", html)
        self.assertIn("suno-center-sidebar", html)
        self.assertIn(".suno-center-workbench, .suno-center-summary", html)
        self.assertIn(".final-audio-library, .suno-current-downloads", html)
        self.assertIn("renderSunoDiagnostics", html)
        self.assertIn("sunoDiagnostics", html)
        self.assertIn("renderSunoBlockingBanner", html)
        self.assertIn("sunoBlockingIssue", html)
        self.assertIn("openSunoDiagnostics", html)
        self.assertIn("suno-blocking-banner", html)
        self.assertIn("sunoBlockingBanner", html)
        self.assertIn('if (item.action === "scrollReview") return focusReviewTarget("audio");', html)
        self.assertIn("suno-primary-grid", html)
        self.assertIn("suno-diagnostics-body", html)
        self.assertIn("\\u51fa\\u6b4c\\u4e2d\\u5fc3", escaped)
        self.assertIn("\\u5f53\\u524d\\u6279\\u6b21", escaped)
        self.assertIn("\\u672c\\u8f6e\\u51fa\\u6b4c\\u8bbe\\u7f6e", escaped)
        self.assertIn("\\u5f53\\u524d\\u51fa\\u6b4c\\u4efb\\u52a1", escaped)
        self.assertIn("\\u5f53\\u524d\\u4e0b\\u8f7d\\u97f3\\u4e50", escaped)
        self.assertIn("\\u9ad8\\u7ea7\\u8bca\\u65ad\\u4e0e\\u6062\\u590d", escaped)
        self.assertIn("\\u65e5\\u5e38\\u51fa\\u6b4c\\u4e0d\\u7528\\u5c55\\u5f00\\u8fd9\\u91cc", escaped)
        self.assertIn("\\u5b8c\\u6574\\u5386\\u53f2\\u8bf7\\u5230\\u5b9a\\u7a3f\\u4e2d\\u5fc3\\u67e5\\u770b", escaped)

    def test_final_center_shows_all_project_audio_library(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("renderFinalAudioLibrary", html)
        self.assertIn("renderFinalSelectionSummary", html)
        self.assertIn("collectFinalAudioRows", html)
        self.assertIn("finalSelectionSummary", html)
        self.assertIn("finalAudioLibrary", html)
        self.assertIn("finalAudioLibraryDetails", html)
        self.assertIn("renderAudioAssetCard", html)
        self.assertIn("renderAudioAssetRow", html)
        self.assertIn("audio-asset-table", html)
        self.assertIn("final-selected-table", html)
        self.assertIn("final-audio-table", html)
        self.assertIn("final-audio-library", html)
        self.assertIn("final-selection-summary", html)
        self.assertIn("final-audio-library-details", html)
        self.assertIn("\\u6700\\u7ec8\\u9009\\u62e9", escaped)
        self.assertIn("\\u672c\\u9879\\u76ee\\u5168\\u90e8\\u751f\\u6210\\u97f3\\u9891", escaped)
        self.assertIn("\\u9700\\u8981\\u56de\\u770b\\u5168\\u90e8 Suno \\u6279\\u6b21", escaped)

    def test_timeline_ui_highlights_key_decisions(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("renderDecisionHighlights", html)
        self.assertIn("decision_highlights", html)
        self.assertIn("decision-summary-card", html)
        self.assertIn("renderTimelineDecisionSnapshot", html)
        self.assertIn("timeline-decision-snapshot", html)
        self.assertIn("timeline-latest-card", html)
        self.assertIn("timeline-item-shell", html)
        self.assertIn("timeline-primary-meta", html)
        self.assertIn("timeline-detail-drawer", html)
        self.assertIn("renderTimelineItemDetails", html)
        self.assertIn("关键决策", html)
        self.assertIn("决策影响", html)

    def test_app_server_next_action_labels_are_stage_friendly(self) -> None:
        html = app_server._INDEX_HTML
        escaped = html.encode("unicode_escape").decode("ascii")

        self.assertIn("提交听审意见", html)
        self.assertIn("审核工作台", html)
        self.assertIn("审核决策区", html)
        self.assertIn("reviewWorkbenchText", html)
        self.assertIn("submitWorkbenchReview", html)
        self.assertIn("renderReviewDecisionComposer", html)
        self.assertIn("setConsoleView", html)
        self.assertIn("data-console-view", html)
        self.assertIn('body[data-console-view="home"] .work-surface > :not(#producerTaskDeck):not(#actionFeedbackPanel):not(#projectOperationsGrid)', html)
        self.assertIn('panel.style.display = ""', html)
        self.assertIn("刷新项目", html)
        self.assertIn("viewReviewButton", html)
        self.assertIn("viewSunoButton", html)
        self.assertIn("viewAssistantButton", html)
        self.assertIn("viewRecordsButton", html)
        self.assertIn("viewSettingsButton", html)
        self.assertIn("body[data-console-view=\"review\"] .workspace-rail", html)
        self.assertIn("body[data-console-view=\"review\"] .review-workbench", html)
        self.assertIn("body[data-console-view=\"suno\"] .workspace-rail", html)
        self.assertIn("body[data-console-view=\"suno\"] #sunoRecoverySection", html)
        self.assertIn("body[data-console-view=\"assistant\"] #assistantPanel", html)
        self.assertIn("body[data-console-view=\"records\"] #projectRecordsPanel", html)
        self.assertIn("body[data-console-view=\"settings\"] #settingsHomeOverview", html)
        self.assertIn("function initialConsoleViewFromUrl()", html)
        self.assertIn('params.get("view")', html)
        self.assertIn("setConsoleView(initialConsoleViewFromUrl())", html)
        self.assertIn("setConsoleView(\"suno\")", html)
        self.assertIn("setConsoleView(\"assistant\")", html)
        self.assertIn("setConsoleView('settings')", html)
        self.assertIn("出歌中心", html)
        self.assertIn("设置中心", html)
        self.assertIn("quickReviewText", html)
        self.assertIn("submitQuickReview", html)
        self.assertIn("workflowSteps", html)
        self.assertIn("renderWorkflowProgress", html)
        self.assertIn("project-stage-table", html)
        self.assertIn("aria-label=\"项目详情表\"", html)
        self.assertIn("projectOperationsDrawer", html)
        self.assertIn("projectOperationsGrid", html)
        self.assertIn("scrollToProjectOperations", html)
        self.assertIn("project-operations-drawer", html)
        self.assertIn("project-operations-empty-hint", html)
        self.assertIn("project-operations-mini-grid", html)
        self.assertIn("project-operations-section-title", html)
        self.assertIn("compact-dashboard-panel", html)
        self.assertIn("compact-workflow-panel", html)
        self.assertIn("compact-records-panel", html)
        escaped = html.encode("unicode_escape").decode("ascii")
        self.assertIn("\\u8f85\\u52a9\\u5de5\\u5177\\u7bb1", escaped)
        self.assertIn("\\u8f85\\u52a9\\u5de5\\u5177\\u7bb1\\u6309\\u94ae", escaped)
        self.assertIn("\\u4f4e\\u9891\\u5de5\\u5177", escaped)
        self.assertIn("\\u6b63\\u5e38\\u63a8\\u8fdb\\u8bf7\\u4f18\\u5148\\u4f7f\\u7528\\u4efb\\u52a1\\u53f0", escaped)
        self.assertIn("\\u6062\\u590d\\u5de5\\u5177", escaped)
        self.assertIn("\\u5173\\u952e\\u4ea7\\u7269\\u5165\\u53e3", escaped)
        self.assertIn("备用操作", html)
        self.assertIn("projectRecordsPanel", html)
        self.assertIn("recordsArtifacts", html)
        self.assertIn("project-records-primary", html)
        self.assertIn("project-records-slim-shell", html)
        self.assertIn("recordsTimelinePanel", html)
        self.assertIn("recordsArtifactsDrawer", html)
        self.assertIn("recordsRawLogDrawer", html)
        self.assertIn("\\u5173\\u952e\\u65f6\\u95f4\\u7ebf", escaped)
        self.assertIn("\\u6587\\u4ef6\\u4e0e\\u4ea7\\u7269", escaped)
        self.assertIn("\\u539f\\u59cb\\u8c03\\u8bd5\\u65e5\\u5fd7", escaped)
        self.assertIn("dashboardGrid", html)
        self.assertIn("renderDashboard", html)
        self.assertIn("studioSummary", html)

        self.assertIn("compact-studio-summary", html)
        self.assertIn("studio-summary-metrics", html)
        self.assertIn("studioMetricReview", html)
        self.assertIn("renderStudioSummary", html)
        self.assertIn("renderPendingProjectRestoreState", html)
        self.assertIn("pendingProjectRestoreName", html)
        self.assertIn("正在读取项目资料", html)
        self.assertIn("producerTaskDeck", html)
        self.assertIn("制作人任务台", html)
        self.assertIn("renderProducerTaskDeck", html)
        self.assertIn("assistantPanel", html)
        self.assertIn("assistantComposer", html)
        self.assertIn("assistantQuickPrompt", html)
        self.assertIn("assistantStagePrompts", html)
        self.assertIn("renderAssistantStagePrompts", html)
        self.assertIn("assistantPromptChip", html)
        self.assertIn("fillAssistantPromptFromChip", html)
        self.assertIn("assistantReviewContextSummary", html)
        self.assertIn("candidateCodesFromWorkspace", html)
        self.assertIn("reviewContextText", html)
        self.assertIn("assistantStagePromptCache", html)
        self.assertIn("fillAssistantPromptFromChipIndex", html)
        self.assertIn("assistant-stage-context-card", html)
        self.assertIn("assistant-stage-context-label", html)
        self.assertIn("assistant-stage-prompt-card", html)
        self.assertIn("assistantPromptPrimary", html)
        self.assertIn("当前阶段助手建议", html)
        self.assertIn("renderAssistantModelSelect", html)
        self.assertIn("真实可用模型", html)
        self.assertIn("测试模型", html)
        self.assertIn("assistantModelNotice", html)
        self.assertIn("assistantPendingMessages", html)
        self.assertIn("assistant-message-status", html)
        self.assertIn("sendAssistantChatWithStatus", html)
        self.assertIn("assistantResultKind", html)
        self.assertIn("action_request", html)
        self.assertIn("opinion", html)
        self.assertIn("question", html)
        self.assertIn("sunoAudioCount", html)
        self.assertIn("runGenerateSunoWithCount", html)
        self.assertIn("生成数量", html)
        self.assertIn("流程指令已处理", html)
        self.assertIn("普通对话已回复", html)
        self.assertIn("修改意见已记录", html)
        self.assertIn("fillAssistantPrompt", html)
        self.assertIn("assistant-review-handoff", html)
        self.assertIn("assistantReviewDraft", html)
        self.assertIn("assistantReviewDraftTarget", html)
        self.assertIn("draftReviewFromAssistant", html)
        self.assertIn("applyAssistantDraftToReview", html)
        self.assertIn("submitAssistantDraftAsReview", html)
        self.assertIn('onclick="applyAssistantDraftToReview()"', html)
        self.assertIn('onclick="submitAssistantDraftAsReview()"', html)
        self.assertIn("reviewTargetFromInputId", html)
        self.assertIn('setConsoleView("review")', html)
        self.assertIn("applyAssistantDraftToReview({submit: true})", html)
        self.assertIn("sendReviewTextToAssistant('reviewWorkbenchText')", html)
        self.assertNotIn("sendReviewTextToAssistant('lyricsReviewText')", html)
        self.assertNotIn("sendReviewTextToAssistant('sunoPromptReviewText')", html)
        self.assertLess(html.index("workflowSteps"), html.index("reviewWorkspace"))
        self.assertLess(html.index('id="reviewWorkspace"'), html.index('id="assistantPanel"'))
        self.assertIn("home-panel-toggle", html)
        self.assertIn("toggleHomePanel", html)
        self.assertIn("focusHomeTarget", html)
        self.assertIn("expandHomePanel('review')", html)
        self.assertIn("reviewBlockLearning", html)
        self.assertIn("timeline-review-highlight", html)
        self.assertIn('data-home-panel="review"', html)
        self.assertIn('data-home-panel="assistant"', html)
        self.assertIn("home-panel-body", html)
        self.assertIn("home-density-compact", html)
        self.assertIn("home-brief-label", html)
        self.assertIn("review-panel-summary", html)
        self.assertIn("suno-compact-hint", html)
        self.assertIn("chooseFocusProject", html)
        self.assertIn('task.action_target || nextSummary.target || "project"', html)
        self.assertIn("onboardingGuide", html)
        self.assertIn("开工向导", html)
        self.assertIn("renderOnboardingGuide", html)
        self.assertIn("onboardingChecklist", html)
        self.assertIn("onboardingSetupAction", html)
        self.assertIn("onboardingHelpText", html)
        self.assertIn('if (action === "showFeishuGuide") return "openSettingsFeishu"', html)
        self.assertIn('if (action === "loadLibrary") return "openSettingsLibrary"', html)
        self.assertIn("dismissOnboardingGuide", html)
        self.assertIn("renderOnboardingCollapsed", html)
        self.assertIn("expandOnboardingGuide", html)
        self.assertIn("onboardingGuideCollapsed", html)
        self.assertIn("compact-onboarding", html)
        self.assertIn("autoCollapseForProject", html)
        self.assertIn("autoCollapseDefault", html)
        self.assertIn("onboardingManualExpanded", html)
        self.assertIn("Boolean(currentProject) && !onboardingManualExpanded", html)
        self.assertIn("if (setupStatus) renderOnboardingGuide(setupStatus);", html)
        self.assertIn("setupStrip", html)
        self.assertIn("setupCenter", html)
        self.assertIn("priority-settings-panel", html)
        self.assertIn("settings-only-panel", html)
        self.assertIn("setup-loading-card", html)
        self.assertLess(html.index('class="panel control-panel"'), html.index("项目列表"))
        self.assertLess(html.index("项目列表"), html.index('id="onboardingGuide"'))
        self.assertLess(html.index('id="onboardingGuide"'), html.index('id="producerTaskDeck"'))
        self.assertLess(html.index('id="producerTaskDeck"'), html.index("setupCenter"))
        self.assertLess(html.index("setupCenter"), html.index("dashboardGrid"))
        self.assertIn("项目概览", html)
        self.assertNotIn("系统准备状态", html)
        self.assertNotIn("${readinessMini(\"模型\"", html)
        self.assertIn("setupDebugInfo", html)
        self.assertIn("buildSetupDebugSnapshot", html)
        self.assertIn("copySetupDebugInfo", html)
        self.assertIn("debug-raw", html)
        self.assertIn("/api/config/model-state", html)
        self.assertIn("data-model-health-status", html)
        self.assertIn("setupActionsForItem", html)
        self.assertIn("renderSetupItemButtons", html)
        self.assertIn("renderSetupChecklistButton", html)
        self.assertIn("focusSetupSection", html)
        self.assertIn("onclick='focusSetupSection", html)
        self.assertIn("renderProducerLibraryEntry", html)
        self.assertIn("library-entry", html)
        self.assertIn("library-stats", html)
        self.assertIn("refreshProducerProfile", html)
        self.assertIn("analyzeProducerAudio", html)
        self.assertIn("/api/producer-library/refresh-profile", html)
        self.assertIn("/api/producer-library/analyze-audio", html)
        self.assertIn("loadSetupStatus", html)
        self.assertIn("renderSetupStatus", html)
        self.assertIn("runFlowSelfCheck", html)
        self.assertIn("X-AI-Music-Token", html)
        self.assertIn("AI_MUSIC_API_TOKEN", app_server._inject_runtime_api_token(html, "test-token"))
        self.assertIn("/api/flow-self-check", html)
        self.assertIn("app-ui-v1-20260614", html)
        self.assertIn("app-frame", html)
        self.assertIn("app-topbar", html)
        self.assertIn("workspace-rail", html)
        self.assertIn("rail-header", html)
        self.assertIn("rail-title", html)
        self.assertIn("rail-subtitle", html)
        self.assertIn("compact-home-shell", html)
        self.assertIn("compact-project-rail", html)
        self.assertIn("work-surface", html)
        self.assertIn("project-workspace-stage", html)
        self.assertIn("control-panel", html)
        self.assertIn("section-kicker", html)
        self.assertIn("topCurrentProject", html)
        self.assertIn("project-dossier-card", html)
        self.assertIn("project-detail-head", html)
        self.assertIn("project-detail-kicker", html)
        self.assertIn("project-detail-title-line", html)
        self.assertIn("project-detail-dot", html)
        self.assertIn("projectHeaderKind", html)
        self.assertIn("projectHeaderProgress", html)
        self.assertIn("project-detail-path", html)
        self.assertIn("project-detail-status", html)
        self.assertIn("task-command-center", html)
        self.assertIn("task-command-head", html)
        self.assertIn("setup-card-appearance", html)
        self.assertIn("theme-options", html)
        self.assertIn("theme-choice", html)
        self.assertIn("repeat(auto-fit, minmax(min(100%, 260px), 1fr))", html)
        self.assertIn("repeat(auto-fit, minmax(min(100%, 112px), 1fr))", html)
        self.assertIn("repeat(auto-fit, minmax(min(100%, 96px), 1fr))", html)
        self.assertIn("white-space: normal", html)
        self.assertIn("overflow-wrap: anywhere", html)
        self.assertIn("applyConsoleTheme", html)
        self.assertIn("ai_music_workflow_theme", html)
        self.assertIn("studio-green", html)
        self.assertIn("studio-blue", html)
        self.assertIn("warm-paper", html)
        self.assertIn("night-desk", html)
        self.assertIn("选择控制台主题颜色", html)
        self.assertIn("html {\n      min-height: 100%;\n      overflow-y: scroll;", html)
        self.assertIn("body {\n      margin: 0;\n      min-height: 100vh;\n      overflow-y: visible;", html)
        self.assertIn("main { padding: 0; overflow: visible; min-width: 0; }", html)
        self.assertIn(".app-frame {\n      min-height: 100vh;\n      display: block;", html)
        self.assertIn(".studio-summary.compact-studio-summary { grid-template-columns: minmax(0, 1fr); padding: 12px; gap: 10px; }", html)
        self.assertIn(".studio-summary.compact-studio-summary #studioSummaryPath { display: none; }", html)
        self.assertIn(".studio-summary.compact-studio-summary .studio-summary-actions { display: none; }", html)
        self.assertIn("@media (max-width: 620px)", html)
        self.assertIn("aside {\n      border: 1px solid rgba(213,221,216,.88);", html)
        self.assertIn("renderProducerLearningPanel", html)
        self.assertIn("library-sections", html)
        self.assertIn("library-section", html)
        self.assertIn("learning-center", html)
        self.assertIn("collectFinalReviewPayload", html)
        self.assertIn("项目结果评分", html)
        self.assertIn("finalChoiceReason", html)
        self.assertIn("\\u9879\\u76ee\\u8bb0\\u5f55", escaped)
        self.assertIn("project-records-slim-shell", html)
        self.assertIn("\\u5173\\u952e\\u65f6\\u95f4\\u7ebf", escaped)
        self.assertIn("\\u6587\\u4ef6\\u4e0e\\u4ea7\\u7269", escaped)
        self.assertIn("\\u539f\\u59cb\\u8c03\\u8bd5\\u65e5\\u5fd7", escaped)
        self.assertIn("renderProjectTimeline", html)
        self.assertIn("timeline-summary", html)
        self.assertIn("App 内审核主入口", html)
        self.assertIn("未选择项目", html)
        self.assertIn("飞书移动审核与沟通入口", html)
        self.assertIn("review-primary", html)
        self.assertIn("review-queue-item", html)
        self.assertIn("renderReviewTaskOverview", html)
        self.assertIn("review-task-overview", html)
        self.assertIn("review-task-overview-head", html)
        self.assertIn("\u5ba1\u6838\u9636\u6bb5\u5bfc\u822a", html)
        self.assertIn("\u6b63\u5f0f\u610f\u89c1\u7edf\u4e00", html)
        self.assertIn("\u4e0d\u5728\u8fd9\u91cc\u63d0\u4ea4\u610f\u89c1", html)
        self.assertNotIn("\u6b63\u5728\u8df3\u5230\u5f53\u524d\u9700\u8981\u5904\u7406\u7684\u5ba1\u6838\u6750\u6599\u6216\u5f85\u5ba1\u6838\u961f\u5217\u3002", html)
        self.assertIn("review-material-table", html)
        self.assertIn("renderReviewMaterialSummary", html)
        self.assertIn("review-material-summary", html)
        self.assertIn("review-material-metric", html)
        self.assertIn("review-material-row", html)
        self.assertIn("review-material-actions", html)
        self.assertIn("review-task-lane", html)
        self.assertIn("review-task-anchor", html)
        self.assertIn("Suno 稳定性与恢复", html)
        self.assertIn("Suno 出歌驾驶舱", html)
        self.assertIn("sunoDriverSteps", html)
        self.assertIn("renderSunoDriverSteps", html)
        self.assertIn("renderSunoRecovery", html)
        self.assertIn("renderSunoBlockingBanner", html)
        self.assertIn("sunoBlockingIssue", html)
        self.assertIn("openSunoDiagnostics", html)
        self.assertIn("suno-blocking-banner", html)
        self.assertIn("当前下载音乐", html)
        self.assertIn("音频状态", html)
        self.assertIn("出歌阶段显示 Chrome", html)
        self.assertIn("当前还未进入出歌", html)
        self.assertIn("未进入出歌", html)
        self.assertIn("需要出歌时再打开", html)
        self.assertIn("renderModelHealth", html)
        self.assertIn("health-list", html)
        self.assertIn("openSunoBrowser", html)
        self.assertIn("打开 Suno 专用浏览器", html)
        self.assertIn("showSetupGuide", html)
        self.assertIn("真实测试模型", html)
        self.assertIn("projectSearch", html)
        self.assertIn("project-list-heading", html)
        self.assertIn("project-filter-panel", html)
        self.assertIn("project-filter-toolbar", html)
        self.assertIn("project-filter-mode", html)
        self.assertIn("\\u9879\\u76ee\\u9636\\u6bb5", escaped)
        self.assertIn("\\u8fdb\\u884c\\u4e2d", escaped)
        self.assertIn("learningFilterDetails", html)
        self.assertIn("learning-filter-details compact", html)
        self.assertIn("\\u66f4\\u591a\\u7b5b\\u9009", escaped)
        self.assertIn("\\u5b66\\u4e60\\u6837\\u672c\\u5ba1\\u6838\\u65f6\\u4f7f\\u7528", escaped)
        self.assertIn("\\u67e5\\u770b\\uff1a\\u8fdb\\u884c\\u4e2d", escaped)
        self.assertIn(".compact-project-rail .project-filter-hint", html)
        self.assertIn(".compact-project-rail .project-list-recent", html)
        self.assertIn("label.endsWith", html)
        self.assertIn("learning-filter-tabs", html)
        self.assertIn("\\u6e05\\u9664\\u5b66\\u4e60\\u7b5b\\u9009", escaped)
        self.assertIn("isRunningProject", html)
        self.assertIn("priority_label", html)
        self.assertIn("project_bucket", html)
        self.assertIn("bucket_label", html)
        self.assertIn("projectNextStepText", html)
        self.assertIn("projectEmptyText", html)
        self.assertIn("projectEmptyState", html)
        self.assertIn("renderProjectEmptyState", html)
        self.assertIn("clearProjectSearch", html)
        self.assertIn("project-empty-state", html)
        self.assertIn("project-primary-action", html)
        self.assertIn("工作台", html)
        self.assertIn("待我审核", html)
        self.assertIn("出歌中", html)
        self.assertIn("已完成", html)
        self.assertIn("测试项目", html)
        self.assertIn("last_activity", html)
        self.assertIn("setProjectFilter(${JSON.stringify(card.filter)})", html)
        self.assertIn("filter-archived", html)
        self.assertIn("filter-test", html)
        self.assertIn('projectFilter === "archived"', html)
        self.assertIn('projectFilter === "test"', html)
        self.assertIn("!p.archived", html)
        self.assertIn("renderArtifacts", html)
        self.assertIn("artifact-groups", html)
        self.assertIn("createWizardStep", html)
        self.assertIn("buildStructuredBrief", html)
        self.assertIn("briefCoreEmotion", html)
        self.assertIn("createPage3", html)
        self.assertIn("dataset.autoBrief", html)
        self.assertIn("recoveryPanel", html)
        self.assertIn("renderRecovery", html)
        self.assertIn("runRecoveryAction", html)
        self.assertIn("reviewTemplates", html)
        self.assertIn("fillTemplate", html)
        self.assertIn("createBranchFrom", html)
        self.assertIn("提交学习样本审核", html)
        self.assertIn("仅归档项目", html)
        self.assertIn("保存本项目复盘", html)
        self.assertIn("finalReviewText", html)
        self.assertIn("检查/修复音频状态", html)
        self.assertIn("自动继续下一步", html)
        self.assertIn("请先在下方逐首试听音频", html)
        self.assertIn("help-icon", html)
        self.assertIn("help-pop", html)
        self.assertIn("buttonWithHelp", html)
        self.assertIn('data-help-scope="project-rename"', html)
        self.assertIn('data-help-scope="settings-entry"', html)
        self.assertIn('data-help-scope="review-collapse"', html)
        self.assertIn('data-help-scope="assistant-model-route"', html)
        self.assertIn('data-help-scope="assistant-send"', html)
        self.assertIn('data-help-scope="assistant-clear"', html)
        self.assertIn('aria-label="说明"', html)
        self.assertNotIn("查看说明", html)
        self.assertIn("打开模型配置", html)
        self.assertIn("openModelConfigCenter", html)
        self.assertIn("/models?v=app-ui-v1-20260614", html)
        self.assertIn("飞书接入方法", html)
        self.assertIn("检查音频工具", html)
        self.assertIn("打开风格库", html)
        self.assertIn("if (reveal && data.path) await openPath(data.path)", html)
        self.assertIn("操作失败：", html)
        self.assertIn("revealModelHealth", html)
        self.assertIn("modelStatusRows", html)
        self.assertIn("app-ui-v1-20260614", html)
        self.assertIn("模型使用策略", html)
        self.assertIn("modelRoutingPanel", html)
        self.assertIn("renderModelRoutingPanel", html)
        self.assertIn("saveModelRoutingStrategy", html)
        self.assertIn("resetModelRoutingStrategy", html)
        self.assertIn("route_summary", html)
        self.assertIn("本地备份与迁移", html)
        self.assertIn("exportMigrationBackup", html)
        self.assertIn("/api/backups/export", html)
        self.assertIn("importMigrationBackup", html)
        self.assertIn("不会包含 API Key", html)
        self.assertIn("桌面 App 封装准备", html)
        self.assertIn("checkDesktopAppReadiness", html)
        self.assertIn("writeDesktopAppManifest", html)
        self.assertIn("releaseSafetyCheck", html)
        self.assertIn("/api/release-safety", html)
        self.assertIn("发布前安全检查", html)
        self.assertIn("installDesktopLauncher", html)
        self.assertIn("openDesktopLauncherFolder", html)
        self.assertIn("/api/desktop-app/readiness", html)
        self.assertIn("/api/desktop-app/manifest", html)
        self.assertIn("/api/desktop-app/launcher", html)
        self.assertIn("工作区选择", html)
        self.assertIn("安装包只能包含程序源码和模板", html)
        self.assertIn("生成本机启动器", html)
        self.assertIn("Tauri 桌面外壳", html)
        self.assertIn("PyInstaller Python 后端 sidecar", html)
        self.assertIn('cache: "no-store"', html)

        model_html = app_server._MODEL_CONFIG_HTML
        self.assertIn("模型配置中心", model_html)
        self.assertIn("app-ui-v1-20260614", model_html)
        self.assertIn("/api/config/model-state", model_html)
        self.assertIn("data-model-health-status", model_html)
        self.assertIn("saveModelConfig", model_html)
        self.assertIn("saveCustomModelConfig", model_html)
        self.assertIn("testSingleModel", model_html)
        self.assertIn("不会上传", model_html)
        self.assertIn("不会随未来 App/安装包一起打包", model_html)
        self.assertIn('cache: "no-store"', model_html)
        self.assertIn("X-AI-Music-Token", model_html)
        self.assertIn("AI_MUSIC_API_TOKEN", app_server._inject_runtime_api_token(model_html, "test-token"))
        self.assertIn("applyModelStatusBadges", model_html)
        self.assertIn("data-model-status", model_html)
        self.assertIn("modelGuides.html", model_html)
        panel_html = app_server.render_model_config_panel_html(
            [
                {
                    "name": "deepseek",
                    "label": "DeepSeek",
                    "status_class": "ready",
                    "status_text": "已接入 / 测试通过",
                    "active": True,
                    "has_key": True,
                    "model": "deepseek-chat",
                    "base_url": "https://api.deepseek.com/chat/completions",
                    "api_key_env": "DEEPSEEK_API_KEY",
                    "note": "DeepSeek",
                    "detection_text": "可用于生成",
                }
            ]
        )
        self.assertIn("模型接入配置", panel_html)
        self.assertIn("自定义模型", panel_html)
        self.assertIn("添加自定义模型", panel_html)
        self.assertIn("当前检测：", panel_html)
        self.assertIn("status_text", str(app_server.get_model_config_guides(self.tmp)))

    def test_console_restores_last_selected_project_after_reload(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("restoreLastSelectedProject", html)
        self.assertIn("selectedProjectNameFromUrl", html)
        self.assertIn("projectIdentityValues", html)
        self.assertIn("findProjectBySavedName", html)
        self.assertIn("rememberSelectedProjectName", html)
        self.assertIn("updateConsoleUrlViewParam", html)
        self.assertIn("updateConsoleUrlProjectParam", html)
        self.assertIn("function lastSelectedProjectName()", html)
        self.assertIn("lastSelectedProjectName()", html)
        self.assertIn("await restoreLastSelectedProject();", html)
        self.assertIn("projectIdentityValues(project).includes(saved)", html)
        self.assertIn("selectProject(match.name, false)", html)
        self.assertIn('params.get("project")', html)
        self.assertIn('url.searchParams.set("project", name)', html)
        self.assertIn('url.searchParams.set("view", next)', html)

    def test_console_preserves_selected_project_when_opening_settings_pages(self) -> None:
        html = app_server._INDEX_HTML
        settings_html = app_server._SETTINGS_HTML
        model_html = app_server._MODEL_CONFIG_HTML

        self.assertIn("consoleUrlWithProject", html)
        self.assertIn("settingsUrlWithProject", html)
        self.assertIn("openSettingsSection", html)
        self.assertIn("window.location.href = settingsUrlWithProject", html)
        self.assertIn("currentProject || lastSelectedProjectName()", html)
        self.assertIn('url.searchParams.set("project", project)', html)
        self.assertIn('url.searchParams.set("returnProject", project)', html)
        self.assertIn("selectedConsoleViewName", html)
        self.assertIn("settingsReturnViewName", settings_html)
        self.assertIn("settingsReturnViewName", model_html)
        self.assertIn('url.searchParams.set("returnView", returnView)', html)
        self.assertIn('url.searchParams.set("view", returnView)', settings_html)
        self.assertIn('url.searchParams.set("view", returnView)', model_html)
        self.assertIn('params.get("returnView")', settings_html)
        self.assertIn('params.get("returnView")', model_html)
        self.assertIn('params.get("returnProject")', settings_html)
        self.assertIn('params.get("returnProject")', model_html)
        self.assertIn("settingsBackToConsoleUrl", settings_html)
        self.assertIn("settingsBackToConsoleUrl", model_html)
        self.assertIn("window.location.href=settingsBackToConsoleUrl()", settings_html)
        self.assertIn("window.location.href=settingsBackToConsoleUrl()", model_html)

    def test_app_server_exposes_desktop_workspace_smoke_api(self) -> None:
        source = Path(app_server.__file__).read_text(encoding="utf-8")

        self.assertIn('/api/desktop-app/workspace-smoke', source)
        self.assertIn('desktop_workspace_smoke_check', source)
        self.assertIn('health_url', source)
        self.assertIn('health_timeout_seconds', source)

    def test_app_server_exposes_audio_tool_install_api(self) -> None:
        source = Path(app_server.__file__).read_text(encoding="utf-8")

        self.assertIn('/api/config/audio-tools/install', source)
        self.assertIn('install_audio_tools', source)
        self.assertIn('group', source)

    def test_app_server_setup_status_exposes_onboarding_steps(self) -> None:
        status = app_server.get_setup_status(self.tmp)

        self.assertEqual(status["onboarding"]["title"], "开工向导")
        step_keys = [item["key"] for item in status["onboarding"]["steps"]]
        self.assertEqual(step_keys, ["models", "feishu", "suno", "library", "backup", "project"])
        self.assertTrue(any(item["action"] == "openModelConfigCenter" or item["action"] == "loadModels" for item in status["onboarding"]["steps"]))
        self.assertFalse(any("API Key" in str(item.get("detail", "")) for item in status["onboarding"]["steps"]))

    def test_app_server_suno_recovery_exposes_driver_steps(self) -> None:
        root = self.tmp / "projects" / "suno_driver"
        root.mkdir(parents=True)
        task = root / "05_suno" / "task.json"
        task.parent.mkdir(parents=True)
        task.write_text("{}", encoding="utf-8")
        state = {
            "stage": "suno_browser_task_ready",
            "suno": {
                "batches": [{"task_file": str(task), "batch_dir": str(task.parent)}],
                "browser_automation_plan": str(root / "05_suno" / "plan.md"),
            },
        }

        with patch("ai_music_workflow.app_server.suno_browser_status", return_value={"chrome_ready": True, "suno_create_ready": True, "suno_tab_open": True}):
            status = app_server.build_suno_recovery_status(self.tmp, root, state)

        steps = status["driver_steps"]
        self.assertEqual([item["key"] for item in steps], ["browser", "plan", "execute", "download", "review"])
        self.assertEqual(steps[0]["status"], "done")
        self.assertEqual(steps[1]["status"], "done")
        self.assertEqual(steps[2]["status"], "current")
        self.assertTrue(any(item["action"] == "run_suno_browser_execute" for item in status["driver_actions"]))

    def test_create_branch_from_final_lyrics_uses_independent_subfolder(self) -> None:
        root = workflow.create_project(self.tmp, "branch_source", "demo")
        state = load_state(root)
        state["stage"] = "lyrics_final_ready"
        state["strategy"] = {"text": "创作方案"}
        state["lyrics"] = {
            "candidates": [],
            "top3": [],
            "final": "[Verse]\n最终歌词",
            "final_model": "deepseek",
        }
        (root / "02_strategy" / "strategy.md").write_text("创作方案", encoding="utf-8")
        (root / "03_lyrics" / "lyrics_final.md").write_text("[Verse]\n最终歌词", encoding="utf-8")
        save_state(root, state)

        result = workflow.create_project_branch(self.tmp, "branch_source", "lyrics", reason="换一个编曲方向")
        branch_root = Path(result["branch_path"])
        branch_state = load_state(branch_root)

        self.assertEqual(branch_root.parent, root / "07_branches")
        self.assertEqual(branch_state["stage"], "lyrics_final_ready")
        self.assertEqual(branch_state["lyrics"]["final"], "[Verse]\n最终歌词")
        self.assertEqual(branch_state["branch"]["source_project"], root.name)
        self.assertTrue((branch_root / "00_branch" / "branch_info.json").exists())
        self.assertTrue((branch_root / "03_lyrics" / "lyrics_final.md").exists())
        self.assertEqual(project_dir(self.tmp, branch_root.name), branch_root)
        detail = app_server.get_project_detail(self.tmp, branch_root.name)
        self.assertEqual(detail["project_kind"], "分支项目")
        self.assertTrue(any(step["can_branch"] and step["branch_point"] == "lyrics" for step in detail["workflow_steps"]))

    def test_create_branch_rejects_missing_final_lyrics(self) -> None:
        workflow.create_project(self.tmp, "branch_missing", "demo")

        with self.assertRaisesRegex(RuntimeError, "最终歌词"):
            workflow.create_project_branch(self.tmp, "branch_missing", "lyrics")

    def test_archive_final_project_to_producer_library_and_review(self) -> None:
        root = workflow.create_project(self.tmp, "archive_done", "demo")
        state = load_state(root)
        state["stage"] = "suno_final_approved"
        final_dir = root / "06_final"
        final_dir.mkdir(parents=True, exist_ok=True)
        final_mp3 = final_dir / "final_01.mp3"
        final_mp3.write_bytes(b"ID3")
        state["suno"]["prompt_package"] = {"title": "Song", "tags_text": "Rock", "description": "Chinese Rock"}
        state["suno"]["final_selection"] = {
            "status": "approved",
            "selections": [{"candidate_number": 1, "title": "Song", "final_path": str(final_mp3)}],
        }
        state["learning_review"] = {"status": "approved"}
        save_state(root, state)

        structured_review = {
            "ratings": {"overall": 9, "lyrics": 8, "melody": 9, "arrangement": 7, "vocal": 8, "suno_prompt": 9},
            "final_choice_reason": "副歌爆点有效，人声贴合大男主气质。",
            "rejected_reason": "其他候选鼓组太满，情绪推进不够清晰。",
            "suno_prompt_effectiveness": "Rock 标签有效，Chinese Rock 描述能稳定方向。",
            "keep_next_time": "保留副歌爆点和清晰战斗推进。",
            "avoid_next_time": "鼓组可以更克制，避免压住人声。",
        }
        review_path = workflow.write_project_review(self.tmp, "archive_done", notes="副歌爆点有效，鼓组可以更克制。", structured_review=structured_review)
        result = workflow.archive_project_to_producer_library(
            self.tmp,
            "archive_done",
            notes="归档复盘。",
            structured_review=structured_review,
            include_learning=True,
        )
        updated = load_state(root)
        archive_root = Path(result["archive_path"])

        self.assertTrue(review_path.exists())
        review_text = review_path.read_text(encoding="utf-8")
        self.assertIn("归档复盘", review_text)
        self.assertIn("整体满意度：9/10", review_text)
        review_json = final_dir / "project_review.json"
        self.assertTrue(review_json.exists())
        review_data = json.loads(review_json.read_text(encoding="utf-8"))
        self.assertEqual(review_data["ratings"]["overall"], 9)
        self.assertEqual(review_data["final_choice_reason"], "副歌爆点有效，人声贴合大男主气质。")
        self.assertTrue((archive_root / "review.md").exists())
        self.assertTrue((archive_root / "project_review.json").exists())
        self.assertTrue((archive_root / "06_final" / "final_01.mp3").exists())
        archived_state = json.loads((archive_root / "project_state.json").read_text(encoding="utf-8"))
        self.assertEqual(archived_state["final_review"]["structured"]["ratings"]["overall"], 9)
        self.assertEqual(updated["archive"]["producer_library"]["archive_path"], str(archive_root))
        learning = updated["archive"]["producer_library"]["learning"]
        self.assertEqual(learning["status"], "learning_memory_updated")
        self.assertTrue(Path(learning["memory_path"]).exists())
        self.assertTrue(Path(learning["profile_path"]).exists())
        memory = json.loads(Path(learning["memory_path"]).read_text(encoding="utf-8"))
        self.assertEqual(memory["summary"]["record_count"], 1)
        self.assertEqual(memory["summary"]["average_ratings"]["overall"], 9.0)
        self.assertEqual(memory["records"][0]["project"], root.name)
        self.assertEqual(memory["records"][0]["ratings"]["suno_prompt"], 9)
        library_status = app_server.get_producer_library_status(self.tmp)
        self.assertTrue(library_status["learning_profile_exists"])
        self.assertEqual(library_status["learning_record_count"], 1)
        learning_center = app_server.get_producer_learning_center(self.tmp)
        self.assertEqual(learning_center["status"], "ready")
        self.assertEqual(learning_center["record_count"], 1)
        self.assertTrue(learning_center["memory_exists"])
        self.assertTrue(learning_center["profile_exists"])
        self.assertEqual(learning_center["sources"][0]["project"], root.name)
        self.assertEqual(learning_center["average_ratings"]["overall"], 9.0)
        self.assertIn("Rock", [item["label"] for item in learning_center["suno_tags"]])
        self.assertIn("submit_learning_review", app_server.recommended_actions("suno_final_approved"))
        self.assertIn("archive_project", app_server.recommended_actions("suno_final_approved"))

    def test_archive_project_does_not_learn_without_explicit_approval(self) -> None:
        root = workflow.create_project(self.tmp, "archive_no_learning", "demo")
        state = load_state(root)
        state["stage"] = "suno_final_approved"
        final_dir = root / "06_final"
        final_dir.mkdir(parents=True, exist_ok=True)
        final_mp3 = final_dir / "final_01.mp3"
        final_mp3.write_bytes(b"ID3")
        state["suno"]["prompt_package"] = {"title": "Test Song", "tags_text": "Pop", "description": "test"}
        state["suno"]["final_selection"] = {
            "status": "approved",
            "selections": [{"candidate_number": 1, "title": "Test Song", "final_path": str(final_mp3)}],
        }
        save_state(root, state)

        result = workflow.archive_project_to_producer_library(self.tmp, "archive_no_learning", notes="流程回归测试项目。")

        self.assertEqual(result["learning"]["status"], "skipped_requires_explicit_learning_approval")
        memory = load_learning_memory(self.tmp)
        self.assertEqual(memory["summary"].get("record_count", 0), 0)

    def test_submit_project_learning_review_opens_app_and_feishu_review_links(self) -> None:
        root = workflow.create_project(self.tmp, "learning_submit", "demo")
        state = load_state(root)
        state["stage"] = "suno_final_approved"
        final_dir = root / "06_final"
        final_dir.mkdir(parents=True, exist_ok=True)
        final_mp3 = final_dir / "final_01.mp3"
        final_mp3.write_bytes(b"ID3")
        state["suno"]["prompt_package"] = {"title": "Learning Song", "tags_text": "Rock", "description": "warm vocal"}
        state["suno"]["final_selection"] = {
            "status": "approved",
            "selections": [{"candidate_number": 1, "title": "Learning Song", "final_path": str(final_mp3)}],
        }
        state["learning_review"] = {"status": "approved"}
        save_state(root, state)

        with patch(
            "ai_music_workflow.workflow.send_review_message",
            return_value={"sent": True, "dry_run": True, "channel": "feishu", "text": "mobile review"},
        ) as send_review:
            result = workflow.submit_project_learning_review(self.tmp, "learning_submit", notes="拟学习：温暖人声。", dry_run=True)

        updated = load_state(root)
        self.assertEqual(result["status"], "learning_review_ready")
        self.assertTrue(result["app_review"]["enabled"])
        self.assertTrue(result["review"]["sent"])
        send_review.assert_called_once()
        self.assertEqual(updated["stage"], "learning_review_ready")
        self.assertEqual(updated["learning_review"]["status"], "waiting_for_producer")
        self.assertEqual(updated["learning_review"]["app_review"]["status"], "waiting_for_producer")
        self.assertTrue(updated["learning_review"]["review"]["sent"])
        self.assertEqual(updated["learning_review"]["mobile_review"]["channel"], "feishu")
        self.assertTrue(Path(updated["learning_review"]["review_path"]).exists())
        self.assertEqual(load_learning_memory(self.tmp)["summary"].get("record_count", 0), 0)

    def test_submit_project_learning_review_keeps_app_review_when_feishu_fails(self) -> None:
        root = workflow.create_project(self.tmp, "learning_feishu_fail", "demo")
        state = load_state(root)
        state["stage"] = "suno_final_approved"
        final_dir = root / "06_final"
        final_dir.mkdir(parents=True, exist_ok=True)
        final_mp3 = final_dir / "final_01.mp3"
        final_mp3.write_bytes(b"ID3")
        state["suno"]["prompt_package"] = {"title": "Learning Song", "tags_text": "Rock", "description": "warm vocal"}
        state["suno"]["final_selection"] = {
            "status": "approved",
            "selections": [{"candidate_number": 1, "title": "Learning Song", "final_path": str(final_mp3)}],
        }
        save_state(root, state)

        with patch("ai_music_workflow.workflow.send_review_message", side_effect=RuntimeError("feishu offline")):
            result = workflow.submit_project_learning_review(self.tmp, "learning_feishu_fail", notes="拟学习：温暖人声。", dry_run=True)

        updated = load_state(root)
        self.assertEqual(result["status"], "learning_review_ready")
        self.assertEqual(updated["stage"], "learning_review_ready")
        self.assertEqual(updated["learning_review"]["app_review"]["status"], "waiting_for_producer")
        self.assertEqual(updated["learning_review"]["mobile_review"]["status"], "feishu_failed")
        self.assertIn("feishu offline", updated["learning_review"]["mobile_review"]["error"])
        self.assertEqual(load_learning_memory(self.tmp)["summary"].get("record_count", 0), 0)

    def test_learning_review_approval_archives_and_updates_learning_memory(self) -> None:
        root = workflow.create_project(self.tmp, "learning_approve", "demo")
        state = load_state(root)
        state["stage"] = "suno_final_approved"
        final_dir = root / "06_final"
        final_dir.mkdir(parents=True, exist_ok=True)
        final_mp3 = final_dir / "final_01.mp3"
        final_mp3.write_bytes(b"ID3")
        state["suno"]["prompt_package"] = {"title": "Approved Song", "tags_text": "Rock", "description": "warm vocal"}
        state["suno"]["final_selection"] = {
            "status": "approved",
            "selections": [{"candidate_number": 1, "title": "Approved Song", "final_path": str(final_mp3)}],
        }
        save_state(root, state)
        workflow.submit_project_learning_review(self.tmp, "learning_approve", notes="拟学习：温暖人声。", dry_run=True)

        result = workflow.handle_feishu_review_text(
            self.tmp,
            "learning_approve",
            "通过，加入学习样本",
            message_id="learning_ok_1",
            create_time="401",
        )

        action = result["processed"][0]["action"]
        updated = load_state(root)
        self.assertEqual(action["type"], "learning_review_approved_and_archived")
        self.assertEqual(updated["stage"], "suno_final_approved")
        self.assertEqual(updated["archive"]["producer_library"]["learning"]["status"], "learning_memory_updated")
        self.assertEqual(load_learning_memory(self.tmp)["summary"]["record_count"], 1)

    def test_learning_review_rejection_takes_precedence_over_learning_keyword(self) -> None:
        root = workflow.create_project(self.tmp, "learning_reject", "demo")
        state = load_state(root)
        state["stage"] = "suno_final_approved"
        final_dir = root / "06_final"
        final_dir.mkdir(parents=True, exist_ok=True)
        final_mp3 = final_dir / "final_01.mp3"
        final_mp3.write_bytes(b"ID3")
        state["suno"]["prompt_package"] = {"title": "Rejected Song", "tags_text": "Rock", "description": "warm vocal"}
        state["suno"]["final_selection"] = {
            "status": "approved",
            "selections": [{"candidate_number": 1, "title": "Rejected Song", "final_path": str(final_mp3)}],
        }
        save_state(root, state)
        workflow.submit_project_learning_review(self.tmp, "learning_reject", notes="拟学习：温暖人声。", dry_run=True)

        result = workflow.handle_feishu_review_text(
            self.tmp,
            "learning_reject",
            "不加入学习",
            message_id="learning_reject_1",
            create_time="402",
        )

        action = result["processed"][0]["action"]
        updated = load_state(root)
        self.assertEqual(action["type"], "learning_review_rejected")
        self.assertEqual(updated["stage"], "suno_final_approved")
        self.assertEqual(updated["learning_review"]["status"], "rejected")
        self.assertNotIn("archive", updated)
        self.assertEqual(load_learning_memory(self.tmp)["summary"].get("record_count", 0), 0)

    def test_archive_include_learning_requires_learning_review_approval(self) -> None:
        root = workflow.create_project(self.tmp, "archive_requires_review", "demo")
        state = load_state(root)
        state["stage"] = "suno_final_approved"
        final_dir = root / "06_final"
        final_dir.mkdir(parents=True, exist_ok=True)
        final_mp3 = final_dir / "final_01.mp3"
        final_mp3.write_bytes(b"ID3")
        state["suno"]["prompt_package"] = {"title": "Needs Review", "tags_text": "Pop", "description": "test"}
        state["suno"]["final_selection"] = {
            "status": "approved",
            "selections": [{"candidate_number": 1, "title": "Needs Review", "final_path": str(final_mp3)}],
        }
        save_state(root, state)

        with self.assertRaisesRegex(RuntimeError, "学习样本审核"):
            workflow.archive_project_to_producer_library(self.tmp, "archive_requires_review", include_learning=True)

    def test_remove_project_from_producer_learning_updates_profile(self) -> None:
        root = workflow.create_project(self.tmp, "learning_remove", "demo")
        state = load_state(root)
        state["stage"] = "suno_final_approved"
        final_dir = root / "06_final"
        final_dir.mkdir(parents=True, exist_ok=True)
        final_mp3 = final_dir / "final_01.mp3"
        final_mp3.write_bytes(b"ID3")
        state["suno"]["prompt_package"] = {"title": "Learned Song", "tags_text": "Rock", "description": "warm vocal"}
        state["suno"]["final_selection"] = {
            "status": "approved",
            "selections": [{"candidate_number": 1, "title": "Learned Song", "final_path": str(final_mp3)}],
        }
        state["learning_review"] = {"status": "approved"}
        save_state(root, state)
        workflow.archive_project_to_producer_library(self.tmp, "learning_remove", notes="正式学习样本。", include_learning=True)

        result = workflow.remove_project_from_producer_learning(self.tmp, "learning_remove", reason="测试样本不纳入学习。")

        self.assertEqual(result["status"], "learning_record_removed")
        memory = load_learning_memory(self.tmp)
        self.assertEqual(memory["summary"].get("record_count", 0), 0)
        self.assertTrue(Path(result["profile_path"]).exists())

    def test_app_server_resolve_workspace_path_rejects_outside_access(self) -> None:
        inside = self.tmp / "inside.mp3"
        inside.write_bytes(b"ID3")
        self.assertEqual(app_server.resolve_workspace_path(self.tmp, str(inside)), inside.resolve())
        outside = Path(tempfile.gettempdir()).resolve().parent / "outside.mp3"
        with self.assertRaises(ValueError):
            app_server.resolve_workspace_path(self.tmp, str(outside))

    def test_write_lyrics_multiple_versions_per_provider(self) -> None:
        root = workflow.create_project(self.tmp, "multi_versions", "为热血动画写一首战斗主题曲")
        workflow.make_strategy(self.tmp, "multi_versions")

        top3 = workflow.write_lyrics(self.tmp, "multi_versions", versions_per_provider=2, provider_names=["mock_pop"])

        state = load_state(root)
        self.assertEqual(len(state["lyrics"]["candidates"]), 2)
        self.assertEqual(len(top3), 2)
        self.assertTrue((root / "03_lyrics" / "mock_pop_V1.md").exists())
        self.assertTrue((root / "03_lyrics" / "mock_pop_V2.md").exists())
        self.assertIn("variant", state["lyrics"]["candidates"][0])

    def test_docx_generation_blocks_question_mark_corruption(self) -> None:
        with self.assertRaisesRegex(ValueError, "疑似乱码"):
            write_docx(
                self.tmp / "bad.docx",
                "歌词候选审核稿",
                [("V1｜doubao｜" + ("?" * 16) + "｜评分 10.0", "正文")],
            )
        self.assertFalse((self.tmp / "bad.docx").exists())

        heading = workflow._polished_heading(
            {
                "review_version": "V1",
                "provider": "doubao",
                "source_version": "V2",
                "variant": "燃战候选版本",
                "score": {"total": 10.0},
            }
        )
        self.assertIn("燃战候选版本", heading)

    def test_public_text_files_do_not_contain_literal_mojibake(self) -> None:
        mojibake_phrases = [
            "发布",
            "项目",
            "配置",
            "模型",
            "安全",
            "文档",
            "启动",
            "控制台",
            "创作",
            "歌词",
            "审核",
            "飞书",
            "下载",
            "音频",
            "风格库",
            "开发",
            "密钥",
            "本地",
            "生成",
            "流程",
            "说明",
            "使用",
            "参数",
            "路径",
        ]
        mojibake_markers = {"\ufffd"}
        for phrase in mojibake_phrases:
            for encoding in ("gbk", "cp936", "cp1252", "latin1"):
                for errors in ("ignore", "replace"):
                    marker = phrase.encode("utf-8").decode(encoding, errors=errors)
                    if len(marker) >= 2 and marker != phrase:
                        mojibake_markers.add(marker)
        offenders: list[str] = []
        public_paths = [Path("README.md")]
        for root in [Path("ai_music_workflow"), Path("tests"), Path("docs")]:
            suffixes = {".py"} if root.name in {"ai_music_workflow", "tests"} else {".md"}
            public_paths.extend(path for path in root.rglob("*") if path.suffix in suffixes)
        excluded = {
            Path("docs/INTERNAL_DEVELOPMENT_LOG.md"),
            Path("docs/2026-07-21-github-release-and-demo-video-plan.md"),
        }
        for path in public_paths:
            if path in excluded or "__pycache__" in path.parts:
                continue
            text = path.read_text(encoding="utf-8")
            for line_no, line in enumerate(text.splitlines(), 1):
                if ("?" * 4) in line or any(marker and marker in line for marker in mojibake_markers):
                    offenders.append(f"{path}:{line_no}")

        self.assertEqual(offenders, [])

    def test_rank_downloads_mp3_from_suno_item(self) -> None:
        root = workflow.create_project(self.tmp, "download_demo", "测试下载Suno音频")
        source_mp3 = self.tmp / "source.mp3"
        source_mp3.write_bytes(b"fake mp3 bytes")

        state = load_state(root)
        state["suno"]["batches"].append(
            {
                "status": "done",
                "items": [
                    {"id": "song_a", "title": "A", "mp3_url": str(source_mp3), "notes": "抓耳"},
                    {"id": "song_b", "title": "B", "mp3_url": str(source_mp3), "notes": "清晰"},
                    {"id": "song_c", "title": "C", "mp3_url": str(source_mp3), "notes": "完整"},
                    {"id": "song_d", "title": "D", "mp3_url": str(source_mp3), "notes": "另一版"},
                ],
            }
        )
        save_state(root, state)

        report = workflow.rank_suno(self.tmp, "download_demo")
        ranked = load_state(root)
        downloads = ranked["suno"]["downloads"]
        self.assertEqual(len(downloads), 4)
        self.assertTrue(all(item["downloaded"] for item in downloads))
        self.assertEqual([item["candidate_number"] for item in downloads], [1, 2, 3, 4])
        self.assertEqual(ranked["suno"]["top3"], [])
        self.assertEqual(len(ranked["suno"]["candidates"]), 4)
        self.assertIn("Suno候选歌曲已全部下载并按歌名+编号整理", ranked["reviews"][-1]["result"]["summary"])
        self.assertIn("系统不做自动排序", ranked["reviews"][-1]["result"]["summary"])
        from docx import Document

        report_text = "\n".join(paragraph.text for paragraph in Document(report).paragraphs)
        self.assertIn("Suno候选歌曲听审清单", report_text)
        self.assertIn("候选歌曲编号", report_text)
        self.assertIn("候选 04", report_text)
        self.assertNotIn("Top 3", report_text)
        self.assertIn("05_suno", str(report))
        self.assertIn("batches", str(report))
        for item in downloads:
            self.assertTrue(Path(item["path"]).stem.startswith(f"{item['title']}_{item['candidate_number']:02d}"))
            self.assertTrue(Path(item["path"]).exists())
            self.assertEqual(Path(item["path"]).parent.name, "downloads")
            self.assertEqual(Path(item["path"]).parent.parent, report.parent)

    def test_rank_uses_latest_suno_audio_batch_only(self) -> None:
        root = workflow.create_project(self.tmp, "latest_batch", "测试重新生成后只听审最新批次")
        source_mp3 = self.tmp / "source.mp3"
        source_mp3.write_bytes(b"fake mp3 bytes")
        state = load_state(root)
        state["suno"]["prompt_package"] = {"title": "十轮战"}
        state["suno"]["batches"].append(
            {"status": "manual_imported", "items": [{"id": "old_song", "title": "旧歌", "mp3_url": str(source_mp3)}]}
        )
        state["suno"]["batches"].append(
            {
                "status": "manual_imported",
                "items": [
                    {"id": "new_song_1", "title": "?" * 3, "mp3_url": str(source_mp3)},
                    {"id": "new_song_2", "title": "新歌", "mp3_url": str(source_mp3)},
                ],
            }
        )
        save_state(root, state)

        workflow.rank_suno(self.tmp, "latest_batch")

        ranked = load_state(root)
        self.assertEqual([item["id"] for item in ranked["suno"]["candidates"]], ["new_song_1", "new_song_2"])
        self.assertEqual(ranked["suno"]["candidates"][0]["title"], "十轮战")
        self.assertEqual(len(ranked["suno"]["downloads"]), 2)

    def test_rank_suno_clears_stale_browser_automation_error(self) -> None:
        root = workflow.create_project(self.tmp, "rank_clears_error", "demo")
        source_mp3 = self.tmp / "source.mp3"
        source_mp3.write_bytes(b"ID3" + b"\0" * 2048)
        state = load_state(root)
        state["suno"]["prompt_package"] = {"title": "十轮战"}
        state["suno"]["browser_automation_error"] = {"message": "old failure"}
        state["suno"]["batches"].append(
            {
                "status": "manual_imported",
                "items": [{"id": "song_1", "title": "十轮战", "mp3_url": str(source_mp3)}],
            }
        )
        save_state(root, state)

        workflow.rank_suno(self.tmp, "rank_clears_error")

        ranked = load_state(root)
        self.assertEqual(ranked["stage"], "suno_ranked")
        self.assertNotIn("browser_automation_error", ranked["suno"])

    def test_reconcile_suno_state_from_legacy_downloads(self) -> None:
        root = workflow.create_project(self.tmp, "legacy_suno", "demo")
        downloads_dir = root / "05_suno" / "downloads"
        downloads_dir.mkdir(parents=True)
        (downloads_dir / "十轮战_01.mp3").write_bytes(b"one")
        (downloads_dir / "十轮战_02.mp3").write_bytes(b"two")
        (downloads_dir / "十轮战_03.mp3").write_bytes(b"three")
        report_path = root / "04_docs" / "suno_selection_report.docx"
        report_path.write_bytes(b"report")
        state = load_state(root)
        state["stage"] = "suno_ranked"
        state["suno"]["prompt_package"] = {"title": "十轮战"}
        state["suno"]["batches"].append(
            {
                "status": "manual_imported",
                "items": [
                    {"id": "a", "title": "?" * 3, "mp3_url": "https://cdn.example.test/a.mp3"},
                    {"id": "b", "title": "十轮战", "mp3_url": "https://cdn.example.test/b.mp3"},
                ],
            }
        )
        save_state(root, state)

        result = workflow.reconcile_suno_state(self.tmp, "legacy_suno")

        self.assertEqual(result["downloaded_count"], 3)
        self.assertEqual(result["valid_audio_count"], 0)
        self.assertEqual(result["invalid_audio_count"], 3)
        repaired = load_state(root)
        self.assertEqual(repaired["suno"]["candidates"][0]["title"], "十轮战")
        self.assertEqual(len(repaired["suno"]["downloads"]), 3)
        self.assertTrue(all(item["downloaded"] for item in repaired["suno"]["downloads"]))
        self.assertFalse(repaired["suno"]["downloads"][0]["audio_check"]["ok"])
        self.assertTrue(repaired["suno"]["downloads"][-1]["reconciled_from_file"])
        self.assertEqual(repaired["suno"]["latest_report"], str(report_path))
        detail = app_server.get_project_detail(self.tmp, "legacy_suno")
        self.assertTrue(detail["suno_recovery"]["visible"])
        self.assertEqual(detail["suno_recovery"]["audio"]["invalid"], 3)
        self.assertTrue(any(item["key"] == "audio" for item in detail["suno_recovery"]["checks"]))

    def test_reconcile_suno_state_reads_current_batch_downloads(self) -> None:
        root = workflow.create_project(self.tmp, "batch_downloads_suno", "demo")
        batch_dir = root / "05_suno" / "batches" / "suno_real"
        downloads_dir = batch_dir / "downloads"
        downloads_dir.mkdir(parents=True)
        (downloads_dir / "Real_Song_01.mp3").write_bytes(b"ID3" + b"\0" * 2048)
        (downloads_dir / "Real_Song_02.mp3").write_bytes(b"ID3" + b"\0" * 2048)
        state = load_state(root)
        state["stage"] = "suno_ranked"
        state["suno"]["prompt_package"] = {"title": "Real Song"}
        state["suno"]["current_batch_dir"] = str(batch_dir)
        state["suno"]["batches"].append(
            {
                "status": "manual_imported",
                "batch_dir": str(batch_dir),
                "items": [
                    {"id": "a", "title": "Real Song", "mp3_url": "https://cdn.example.test/a.mp3"},
                    {"id": "b", "title": "Real Song", "mp3_url": "https://cdn.example.test/b.mp3"},
                ],
            }
        )
        save_state(root, state)

        result = workflow.reconcile_suno_state(self.tmp, "batch_downloads_suno")

        self.assertEqual(result["downloaded_count"], 2)
        self.assertEqual(result["valid_audio_count"], 2)
        repaired = load_state(root)
        self.assertEqual(repaired["suno"]["downloads"][0]["path"], str(downloads_dir / "Real_Song_01.mp3"))
        self.assertTrue(all(item["downloaded"] for item in repaired["suno"]["downloads"]))

    def test_import_suno_results_requires_audio_urls(self) -> None:
        root = workflow.create_project(self.tmp, "import_suno", "测试导入Suno结果")
        source_mp3 = self.tmp / "source.mp3"
        source_mp3.write_bytes(b"fake mp3 bytes")
        results_file = self.tmp / "suno_results.json"
        results_file.write_text(
            json.dumps({"items": [{"id": "song_a", "title": "A", "mp3_url": str(source_mp3)}]}, ensure_ascii=False),
            encoding="utf-8",
        )

        result = workflow.import_suno_results(self.tmp, "import_suno", str(results_file))

        state = load_state(root)
        self.assertEqual(result["status"], "imported")
        self.assertIn("batches", result["batch_dir"])
        self.assertTrue(Path(state["suno"]["batches"][-1]["batch_results_file"]).exists())
        self.assertEqual(state["stage"], "suno_results_ready")
        self.assertEqual(state["suno"]["batches"][-1]["status"], "manual_imported")

    def test_feishu_open_api_dry_run_includes_files(self) -> None:
        mp3 = self.tmp / "song.mp3"
        mp3.write_bytes(b"fake")
        config = {
            "feishu": {
                "open_api": {
                    "enabled": True,
                    "app_id": "cli_xxx",
                    "app_secret": "secret",
                    "receive_id_type": "chat_id",
                    "receive_id": "oc_xxx",
                }
            }
        }
        result = send_review_message(config, "demo", "Suno成品审核", self.tmp / "report.docx", "请审核", [mp3], dry_run=True)
        self.assertTrue(result["dry_run"])
        self.assertTrue(result["open_api"]["enabled"])
        self.assertEqual(len(result["open_api"]["files"]), 2)

    def test_feishu_open_api_send_marks_text_message_sent(self) -> None:
        config = {
            "feishu": {
                "open_api": {
                    "enabled": True,
                    "app_id": "cli_xxx",
                    "app_secret": "secret",
                    "receive_id_type": "chat_id",
                    "receive_id": "oc_xxx",
                }
            }
        }
        with (
            patch("ai_music_workflow.feishu._tenant_access_token", return_value="token"),
            patch("ai_music_workflow.feishu._send_open_api_message", return_value={"code": 0}),
            patch("ai_music_workflow.feishu._upload_and_send_file", return_value={"sent": True}),
        ):
            result = send_review_message(config, "demo", "歌词审核", self.tmp / "report.docx", "请审核")
        self.assertTrue(result["sent"])
        self.assertTrue(result["open_api"]["text"]["sent"])
        compact = workflow._compact_review_result(result)
        self.assertTrue(compact["open_api"]["message_sent"])

    def test_sync_feishu_review_initializes_then_processes_new_messages(self) -> None:
        root = workflow.create_project(self.tmp, "sync_demo", "demo")
        state = load_state(root)
        state["stage"] = "lyrics_review_ready"
        save_state(root, state)
        first_payload = {
            "data": {
                "items": [
                    {
                        "message_id": "old_user",
                        "create_time": "100",
                        "msg_type": "text",
                        "sender": {"sender_type": "user"},
                        "body": {"content": '{"text":"old feedback"}'},
                    }
                ]
            }
        }
        second_payload = {
            "data": {
                "items": [
                    {
                        "message_id": "new_user",
                        "create_time": "101",
                        "msg_type": "text",
                        "sender": {"sender_type": "user"},
                        "body": {"content": '{"text":"new feedback"}'},
                    },
                    {
                        "message_id": "old_user",
                        "create_time": "100",
                        "msg_type": "text",
                        "sender": {"sender_type": "user"},
                        "body": {"content": '{"text":"old feedback"}'},
                    },
                ]
            }
        }

        with patch("ai_music_workflow.workflow.fetch_recent_messages", return_value=first_payload):
            initialized = workflow.sync_feishu_review(self.tmp, "sync_demo")
        self.assertEqual(initialized["status"], "initialized")
        self.assertEqual(initialized["processed"], [])

        with (
            patch("ai_music_workflow.workflow.fetch_recent_messages", return_value=second_payload),
            patch("ai_music_workflow.workflow._handle_review_message", return_value={"type": "handled"}),
        ):
            processed = workflow.sync_feishu_review(self.tmp, "sync_demo")
        self.assertEqual(processed["status"], "processed")
        self.assertEqual(len(processed["processed"]), 1)
        self.assertEqual(processed["processed"][0]["messages"][0]["text"], "new feedback")

        state = load_state(root)
        self.assertEqual(state["feishu_sync"]["last_seen_create_time"], "101")

    def test_sync_feishu_review_first_run_processes_feedback_after_project_review_push(self) -> None:
        root = workflow.create_project(self.tmp, "sync_anchor", "demo")
        state = load_state(root)
        state["stage"] = "suno_ranked"
        save_state(root, state)
        payload = {
            "data": {
                "items": [
                    {
                        "message_id": "user_feedback",
                        "create_time": "102",
                        "msg_type": "text",
                        "sender": {"sender_type": "user"},
                        "body": {"content": json.dumps({"text": "重新生成：这两版的中国元素太明显了"}, ensure_ascii=False)},
                    },
                    {
                        "message_id": "app_review",
                        "create_time": "101",
                        "msg_type": "text",
                        "sender": {"sender_type": "app"},
                        "body": {"content": json.dumps({"text": f"项目：{root.name}\n阶段：Suno成品听审"}, ensure_ascii=False)},
                    },
                    {
                        "message_id": "old_user",
                        "create_time": "100",
                        "msg_type": "text",
                        "sender": {"sender_type": "user"},
                        "body": {"content": json.dumps({"text": "旧消息"}, ensure_ascii=False)},
                    },
                ]
            }
        }

        with (
            patch("ai_music_workflow.workflow.fetch_recent_messages", return_value=payload),
            patch("ai_music_workflow.workflow._handle_review_message", return_value={"type": "handled"}) as handle,
        ):
            processed = workflow.sync_feishu_review(self.tmp, "sync_anchor")

        self.assertEqual(processed["status"], "processed")
        self.assertEqual(len(processed["processed"]), 1)
        self.assertEqual(processed["processed"][0]["messages"][0]["message_id"], "user_feedback")
        self.assertEqual(handle.call_args.args[3]["text"], "重新生成：这两版的中国元素太明显了")

    def test_sync_feishu_review_batches_multiple_new_messages_once(self) -> None:
        root = workflow.create_project(self.tmp, "sync_batch", "demo")
        state = load_state(root)
        state["stage"] = "suno_ranked"
        state["feishu_sync"] = {"last_seen_create_time": "100", "last_seen_message_id": "old"}
        save_state(root, state)
        payload = {
            "data": {
                "items": [
                    {
                        "message_id": "msg_2",
                        "create_time": "102",
                        "msg_type": "text",
                        "sender": {"sender_type": "user"},
                        "body": {"content": '{"text":"重新生成两首发来审核"}'},
                    },
                    {
                        "message_id": "msg_1",
                        "create_time": "101",
                        "msg_type": "text",
                        "sender": {"sender_type": "user"},
                        "body": {"content": '{"text":"调整提示词：加入高品质音频"}'},
                    },
                ]
            }
        }

        with (
            patch("ai_music_workflow.workflow.fetch_recent_messages", return_value=payload),
            patch("ai_music_workflow.workflow._handle_review_message", return_value={"type": "handled"}) as handle,
        ):
            processed = workflow.sync_feishu_review(self.tmp, "sync_batch")

        self.assertEqual(len(processed["processed"]), 1)
        self.assertEqual(len(processed["processed"][0]["messages"]), 2)
        combined = handle.call_args.args[3]
        self.assertIn("调整提示词", combined["text"])
        self.assertIn("合并审核意见", combined["text"])
        self.assertIn("高品质音频", combined["text"])
        self.assertIn("重新生成两首", combined["text"])

    def test_sync_feishu_review_sends_acknowledgement_for_processed_message(self) -> None:
        root = workflow.create_project(self.tmp, "sync_ack", "demo")
        state = load_state(root)
        state["stage"] = "lyrics_review_ready"
        state["feishu_sync"] = {"last_seen_create_time": "100", "last_seen_message_id": "old"}
        save_state(root, state)
        payload = {
            "data": {
                "items": [
                    {
                        "message_id": "new_user",
                        "create_time": "101",
                        "msg_type": "text",
                        "sender": {"sender_type": "user"},
                        "body": {"content": '{"text":"通过"}'},
                    }
                ]
            }
        }

        with (
            patch("ai_music_workflow.workflow.fetch_recent_messages", return_value=payload),
            patch(
                "ai_music_workflow.workflow._handle_review_message",
                return_value={"type": "handled", "reply_text": "已处理"},
            ),
            patch("ai_music_workflow.workflow.send_text_message", return_value={"sent": True}) as send_text,
        ):
            processed = workflow.sync_feishu_review(self.tmp, "sync_ack")

        self.assertEqual(processed["status"], "processed")
        self.assertTrue(processed["replies"][0]["sent"])
        self.assertIn("已处理", processed["replies"][0]["text"])
        send_text.assert_called_once()

    def test_sync_feishu_review_skips_when_not_waiting_for_review(self) -> None:
        workflow.create_project(self.tmp, "sync_skip", "demo")

        with patch("ai_music_workflow.workflow.fetch_recent_messages") as fetch:
            result = workflow.sync_feishu_review(self.tmp, "sync_skip")

        self.assertEqual(result["status"], "not_waiting_for_review")
        self.assertEqual(result["stage"], "created")
        self.assertEqual(result["processed"], [])
        fetch.assert_not_called()

    def test_feishu_review_message_is_mobile_review_and_chat_ready(self) -> None:
        document = self.tmp / "mobile_review.docx"
        document.write_bytes(b"docx")
        config = {"feishu": {"open_api": {"enabled": False}}}

        result = send_review_message(config, "mobile_demo", "歌词审核", document, "请审核歌词", dry_run=True)

        text = result["text"]
        self.assertIn("移动审核与沟通", text)
        self.assertIn("现在需要我做什么", text)
        self.assertIn("重新生成歌词", text)
        self.assertIn("选择 01 定稿", text)
        self.assertNotIn("API Key", text)
        self.assertNotIn("App Secret", text)

    def test_sync_feishu_mobile_chat_handles_prefixed_question_outside_review_stage(self) -> None:
        root = workflow.create_project(self.tmp, "mobile_chat_sync", "demo")
        state = load_state(root)
        state["stage"] = "created"
        state["feishu_mobile"] = {"enabled": True}
        state["feishu_sync"] = {"last_seen_create_time": "100", "last_seen_message_id": "old"}
        save_state(root, state)
        payload = {
            "data": {
                "items": [
                    {
                        "message_id": "mobile_q_1",
                        "create_time": "101",
                        "msg_type": "text",
                        "sender": {"sender_type": "user"},
                        "body": {"content": json.dumps({"text": "项目助手：现在项目到哪一步了"}, ensure_ascii=False)},
                    }
                ]
            }
        }

        with (
            patch("ai_music_workflow.workflow.fetch_recent_messages", return_value=payload),
            patch("ai_music_workflow.workflow._generate_first_success") as generate,
        ):
            result = workflow.sync_feishu_review(self.tmp, "mobile_chat_sync")

        self.assertEqual(result["status"], "processed")
        self.assertEqual(result["processed"][0]["action"]["type"], "mobile_assistant_replied")
        self.assertIn("项目已创建", result["replies"][0]["text"])
        self.assertIn("本地项目状态直接回答", result["replies"][0]["text"])
        generate.assert_not_called()
        communication = root / "07_communication" / "feishu_mobile_messages.jsonl"
        self.assertTrue(communication.exists())
        self.assertIn("现在项目到哪一步", communication.read_text(encoding="utf-8"))

    def test_feishu_mobile_communication_record_redacts_secrets(self) -> None:
        root = workflow.create_project(self.tmp, "mobile_chat_record", "demo")

        result = workflow.handle_feishu_review_text(
            self.tmp,
            "mobile_chat_record",
            "项目助手：后续加强副歌，api_key=sk-secret1234567890",
            message_id="mobile_secret",
            create_time="102",
        )

        self.assertEqual(result["status"], "assistant_replied")
        communication_dir = root / "07_communication"
        jsonl = (communication_dir / "feishu_mobile_messages.jsonl").read_text(encoding="utf-8")
        markdown = (communication_dir / "feishu_mobile.md").read_text(encoding="utf-8")
        self.assertIn("mobile_secret", jsonl)
        self.assertIn("后续加强副歌", markdown)
        self.assertIn("[已隐藏", jsonl)
        self.assertNotIn("sk-secret1234567890", jsonl)
        self.assertNotIn("sk-secret1234567890", markdown)

    def test_suno_review_chinese_regenerate_feedback_revises_prompt(self) -> None:
        text = "重新生成：这两版的中国元素太明显了"
        self.assertTrue(workflow._is_suno_prompt_revision_request(text))
        self.assertTrue(workflow._is_suno_audio_regenerate_request(text))

    def test_lyrics_review_question_does_not_apply_review(self) -> None:
        root = workflow.create_project(self.tmp, "review_guard", "demo")
        state = load_state(root)
        state["stage"] = "lyrics_review_ready"
        state["lyrics"]["top3"] = [{"text": "候选歌词"}]
        save_state(root, state)

        with patch("ai_music_workflow.workflow.apply_review") as apply:
            result = workflow.handle_feishu_review_text(
                self.tmp,
                "review_guard",
                "副歌为什么这样写？",
                message_id="question_1",
                create_time="200",
            )

        apply.assert_not_called()
        self.assertEqual(result["processed"][0]["action"]["type"], "lyrics_review_ignored")
        self.assertIn("暂不修改歌词", result["reply_text"])

    def test_review_feedback_rejects_corrupted_question_marks(self) -> None:
        root = workflow.create_project(self.tmp, "review_corrupted", "demo")
        state = load_state(root)
        state["stage"] = "lyrics_review_ready"
        state["lyrics"]["top3"] = [{"text": "候选歌词"}]
        save_state(root, state)

        with patch("ai_music_workflow.workflow.apply_review") as apply:
            result = workflow.handle_feishu_review_text(
                self.tmp,
                "review_corrupted",
                ("?" * 2) + "V1" + ("?" * 8),
                message_id="corrupted_1",
                create_time="199",
            )

        apply.assert_not_called()
        self.assertEqual(result["processed"][0]["action"]["type"], "review_text_corrupted")
        self.assertIn("疑似乱码", result["reply_text"])

    def test_lyrics_review_explicit_command_applies_once(self) -> None:
        root = workflow.create_project(self.tmp, "review_command", "demo")
        state = load_state(root)
        state["stage"] = "lyrics_review_ready"
        state["lyrics"]["top3"] = [{"text": "候选歌词"}]
        save_state(root, state)

        with patch("ai_music_workflow.workflow.apply_review", return_value=root / "04_docs" / "lyrics_final.docx") as apply:
            result = workflow.handle_feishu_review_text(
                self.tmp,
                "review_command",
                "修改意见：选择V1，副歌更短",
                message_id="command_1",
                create_time="201",
            )
            duplicate = workflow.handle_feishu_review_text(
                self.tmp,
                "review_command",
                "修改意见：选择V1，副歌更短",
                message_id="command_1",
                create_time="201",
            )

        self.assertEqual(result["processed"][0]["action"]["type"], "lyrics_review_applied")
        self.assertEqual(duplicate["status"], "duplicate_message")
        apply.assert_called_once()

    def test_lyrics_review_regenerate_does_not_apply_final(self) -> None:
        root = workflow.create_project(self.tmp, "review_regen", "demo")
        state = load_state(root)
        state["stage"] = "lyrics_review_ready"
        state["lyrics"]["top3"] = [{"text": "候选歌词"}]
        save_state(root, state)

        with (
            patch("ai_music_workflow.workflow.apply_review") as apply,
            patch(
                "ai_music_workflow.workflow.regenerate_lyrics_candidates",
                return_value={"status": "lyrics_candidates_regenerated", "docx": str(root / "03_lyrics" / "batches" / "new.docx")},
            ) as regenerate,
        ):
            result = workflow.handle_feishu_review_text(
                self.tmp,
                "review_regen",
                "重新生成歌词，副歌要更燃",
                message_id="regen_lyrics_1",
                create_time="202",
            )

        apply.assert_not_called()
        regenerate.assert_called_once()
        self.assertEqual(result["processed"][0]["action"]["type"], "lyrics_candidates_regenerated")

    def test_project_assistant_requires_prefix_outside_review_stage(self) -> None:
        addressed, cleaned = startup._strip_project_assistant_prefix("项目助理：现在进度？")
        self.assertTrue(addressed)
        self.assertEqual(cleaned, "现在进度？")
        addressed, cleaned = startup._strip_project_assistant_prefix("普通群聊")
        self.assertFalse(addressed)
        self.assertEqual(cleaned, "普通群聊")

    def test_start_project_reports_missing_feishu_listener_dependency(self) -> None:
        workflow.create_project(self.tmp, "listener_demo", "demo")
        config_path = self.tmp / "config.yaml"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        config["feishu"]["open_api"]["enabled"] = True
        config["feishu"]["open_api"]["app_id"] = "cli_xxx"
        config["feishu"]["open_api"]["app_secret"] = "secret"
        config["feishu"]["open_api"]["receive_id"] = "oc_xxx"
        config["feishu"]["event_listener"] = {"enabled": True, "auto_start": True, "mode": "long_connection"}
        config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")

        with patch("ai_music_workflow.startup.importlib.util.find_spec", return_value=None):
            result = startup.start_project(self.tmp, "listener_demo")

        self.assertEqual(result["status"], "started")
        self.assertEqual(result["feishu_listener"]["status"], "not_started")
        self.assertIn("lark-oapi", result["feishu_listener"]["missing"])
        self.assertIn("pip install lark-oapi", result["feishu_listener"]["install"])

    def test_local_feishu_secrets_work_without_windows_environment(self) -> None:
        config_path = self.tmp / "config.yaml"
        config_data = json.loads(config_path.read_text(encoding="utf-8"))
        config_data["feishu"]["open_api"]["enabled"] = True
        config_data["feishu"]["event_listener"] = {"enabled": True, "auto_start": True, "mode": "long_connection"}
        config_path.write_text(json.dumps(config_data, ensure_ascii=False, indent=2), encoding="utf-8")
        save_local_secrets(
            self.tmp,
            {
                "FEISHU_APP_ID": "cli_test",
                "FEISHU_APP_SECRET": "secret_test",
                "FEISHU_CHAT_ID": "oc_test",
            },
        )
        with (
            patch.dict(
                os.environ,
                {
                    "FEISHU_APP_ID": "",
                    "FEISHU_APP_SECRET": "",
                    "FEISHU_CHAT_ID": "",
                },
            ),
            patch("ai_music_workflow.startup.importlib.util.find_spec", return_value=object()),
        ):
            config = load_config(self.tmp)
            status = startup.feishu_listener_status(config)

        self.assertTrue(status["ready"])
        self.assertEqual(status["missing"], [])

    def test_setup_feishu_reuses_saved_local_secrets_without_prompting(self) -> None:
        save_local_secrets(
            self.tmp,
            {
                "FEISHU_APP_ID": "cli_saved",
                "FEISHU_APP_SECRET": "secret_saved",
                "FEISHU_CHAT_ID": "oc_saved",
            },
        )
        with patch("builtins.input") as prompt, patch("ai_music_workflow.startup._masked_secret_input") as secret_prompt:
            result = startup.setup_feishu(self.tmp)

        self.assertEqual(result["status"], "configured")
        prompt.assert_not_called()
        secret_prompt.assert_not_called()

    def test_project_assistant_answers_question_outside_review_stage(self) -> None:
        root = workflow.create_project(self.tmp, "assistant_question", "为动画写一首热血主题曲")
        with patch(
            "ai_music_workflow.workflow._generate_first_success",
            return_value=SimpleNamespace(provider="deepseek", text="副歌采用短句重复，是为了强化混剪爆点和记忆度。"),
        ):
            result = workflow.handle_feishu_review_text(
                self.tmp,
                "assistant_question",
                "副歌为什么这样写？",
                message_id="msg_1",
                create_time="100",
            )

        self.assertEqual(result["status"], "assistant_replied")
        self.assertEqual(result["message_type"], "question")
        self.assertIn("回答来源：deepseek", result["reply_text"])
        self.assertEqual(result["processing"]["mode"], "external_model")
        self.assertTrue(result["processing"]["model_required"])
        self.assertTrue(result["processing"]["external_model_used"])
        self.assertTrue(result["processing"]["may_cost"])
        self.assertFalse(result["processing"]["project_state_changed"])
        feedback = (root / "01_brief" / "project_feedback.md").read_text(encoding="utf-8")
        self.assertIn("副歌为什么这样写？", feedback)

    def test_project_assistant_answers_progress_question_locally(self) -> None:
        root = workflow.create_project(self.tmp, "assistant_progress", "demo")
        state = load_state(root)
        state["stage"] = "suno_final_approved"
        save_state(root, state)

        with patch(
            "ai_music_workflow.workflow._generate_first_success",
            return_value=SimpleNamespace(provider="mock_pop", text="已收到你的项目问题。"),
        ) as generate:
            result = workflow.handle_project_chat_text(
                self.tmp,
                "assistant_progress",
                "现在项目到哪一步了？",
                message_id="msg_progress",
                create_time="100a",
            )

        self.assertEqual(result["status"], "assistant_replied")
        self.assertEqual(result["message_type"], "question")
        self.assertEqual(result["provider"], "local_status")
        self.assertEqual(result["processing"]["mode"], "local")
        self.assertFalse(result["processing"]["model_required"])
        self.assertFalse(result["processing"]["external_model_used"])
        self.assertFalse(result["processing"]["may_cost"])
        self.assertFalse(result["processing"]["project_state_changed"])
        self.assertIn("成品已定稿", result["reply_text"])
        self.assertIn("提交学习样本审核", result["reply_text"])
        self.assertIn("仅归档项目", result["reply_text"])
        generate.assert_not_called()

    def test_project_assistant_answers_suno_preparation_question_locally(self) -> None:
        root = workflow.create_project(self.tmp, "assistant_suno_prepare", "demo")
        state = load_state(root)
        state["stage"] = "suno_browser_task_ready"
        state["suno"]["prompt_package"] = {
            "title": "测试歌",
            "description": "Chinese rock",
            "tags_text": "Chinese Rock",
            "lyrics": "[Verse]\n测试",
        }
        save_state(root, state)

        with patch("ai_music_workflow.workflow._generate_first_success") as generate:
            result = workflow.handle_project_chat_text(
                self.tmp,
                "assistant_suno_prepare",
                "说明现在 Suno 出歌需要我准备什么，以及下一步自动化会做什么",
                message_id="msg_suno_prepare",
                create_time="100b",
            )

        self.assertEqual(result["status"], "assistant_replied")
        self.assertEqual(result["message_type"], "question")
        self.assertEqual(result["provider"], "local_status")
        self.assertEqual(result["processing"]["mode"], "local")
        self.assertFalse(result["processing"]["model_required"])
        self.assertFalse(result["processing"]["external_model_used"])
        self.assertFalse(result["processing"]["may_cost"])
        self.assertIn("Suno 出歌前需要准备", result["reply_text"])
        self.assertIn("Description、Tags、Lyrics", result["reply_text"])
        self.assertIn("浏览器自动化", result["reply_text"])
        generate.assert_not_called()

    def test_project_assistant_answers_suno_browser_readiness_question_locally(self) -> None:
        root = workflow.create_project(self.tmp, "assistant_suno_readiness", "demo")
        state = load_state(root)
        state["stage"] = "suno_browser_task_ready"
        save_state(root, state)

        with patch("ai_music_workflow.workflow._generate_first_success") as generate:
            result = workflow.handle_project_chat_text(
                self.tmp,
                "assistant_suno_readiness",
                "检查 Suno 浏览器准备状态，告诉我还缺什么",
                message_id="msg_suno_ready",
                create_time="100c",
            )

        self.assertEqual(result["status"], "assistant_replied")
        self.assertEqual(result["message_type"], "question")
        self.assertEqual(result["provider"], "local_status")
        self.assertEqual(result["processing"]["mode"], "local")
        self.assertFalse(result["processing"]["model_required"])
        self.assertFalse(result["processing"]["external_model_used"])
        self.assertFalse(result["processing"]["may_cost"])
        self.assertIn("Suno 浏览器准备状态", result["reply_text"])
        self.assertIn("打开 Suno 专用浏览器", result["reply_text"])
        generate.assert_not_called()

    def test_assistant_processing_boundaries_separate_local_and_model_work(self) -> None:
        boundaries = workflow.assistant_processing_boundaries()

        self.assertFalse(boundaries["local_status"]["model_required"])
        self.assertFalse(boundaries["local_status"]["may_cost"])
        self.assertIn("检查 Suno 浏览器准备状态，告诉我还缺什么", boundaries["local_status"]["examples"])
        self.assertFalse(boundaries["local_record"]["model_required"])
        self.assertTrue(boundaries["local_guard"]["requires_confirmation"])
        self.assertTrue(boundaries["local_workflow_action"]["project_state_changed"])
        self.assertTrue(boundaries["model_generation"]["model_required"])
        self.assertTrue(boundaries["model_generation"]["may_cost"])
        self.assertFalse(boundaries["model_generation"]["project_state_changed"])
        self.assertTrue(boundaries["model_workflow_action"]["model_required"])
        self.assertTrue(boundaries["model_workflow_action"]["project_state_changed"])

    def test_project_assistant_records_opinion_without_model_call(self) -> None:
        root = workflow.create_project(self.tmp, "assistant_opinion", "demo")
        with patch("ai_music_workflow.workflow._generate_first_success") as generate:
            result = workflow.handle_feishu_review_text(
                self.tmp,
                "assistant_opinion",
                "建议后续版本加强战鼓压迫感",
                message_id="msg_2",
                create_time="101",
            )

        self.assertEqual(result["message_type"], "opinion")
        self.assertIn("回答来源：workflow_recorder", result["reply_text"])
        self.assertEqual(result["processing"]["mode"], "local")
        self.assertFalse(result["processing"]["model_required"])
        self.assertFalse(result["processing"]["external_model_used"])
        self.assertFalse(result["processing"]["may_cost"])
        self.assertFalse(result["processing"]["project_state_changed"])
        generate.assert_not_called()
        feedback = (root / "01_brief" / "project_feedback.md").read_text(encoding="utf-8")
        self.assertIn("加强战鼓压迫感", feedback)

    def test_project_assistant_redacts_secrets_and_prioritizes_action(self) -> None:
        root = workflow.create_project(self.tmp, "assistant_redact", "demo")
        result = workflow.handle_feishu_review_text(
            self.tmp,
            "assistant_redact",
            "能否进入下一步，key=sk-secret1234567890",
            message_id="msg_secret",
            create_time="102",
        )

        self.assertEqual(result["message_type"], "action_request")
        feedback = (root / "01_brief" / "project_feedback.md").read_text(encoding="utf-8")
        self.assertIn("key=[已隐藏密钥]", feedback)
        self.assertNotIn("sk-secret1234567890", feedback)

    def test_project_assistant_guards_archive_learning_request(self) -> None:
        root = workflow.create_project(self.tmp, "assistant_archive_guard", "demo")
        state = load_state(root)
        state["stage"] = "suno_final_approved"
        save_state(root, state)

        with patch(
            "ai_music_workflow.workflow._generate_first_success",
            return_value=SimpleNamespace(provider="mock_pop", text="已收到你的项目问题。"),
        ) as generate:
            result = workflow.handle_project_chat_text(
                self.tmp,
                "assistant_archive_guard",
                "归档并加入制作人风格库",
                message_id="msg_archive",
                create_time="103",
            )

        self.assertEqual(result["status"], "assistant_replied")
        self.assertEqual(result["message_type"], "action_request")
        self.assertEqual(result["provider"], "workflow_guard")
        self.assertEqual(result["processing"]["mode"], "requires_confirmation")
        self.assertTrue(result["processing"]["requires_confirmation"])
        self.assertFalse(result["processing"]["model_required"])
        self.assertFalse(result["processing"]["external_model_used"])
        self.assertFalse(result["processing"]["project_state_changed"])
        self.assertIn("需要你在页面上确认", result["reply_text"])
        self.assertIn("我不会在对话里自动执行", result["reply_text"])
        self.assertNotIn("请在 App 主审核中心选择", result["reply_text"])
        self.assertNotIn("1. 提交学习样本审核", result["reply_text"])
        self.assertNotIn("2. 仅归档项目", result["reply_text"])
        generate.assert_not_called()

        updated = load_state(root)
        self.assertEqual(updated["stage"], "suno_final_approved")
        self.assertNotIn("archive", updated)
        feedback = (root / "01_brief" / "project_feedback.md").read_text(encoding="utf-8")
        self.assertIn("归档并加入制作人风格库", feedback)

    def test_project_assistant_keeps_library_questions_as_questions(self) -> None:
        workflow.create_project(self.tmp, "assistant_library_question", "demo")

        with patch(
            "ai_music_workflow.workflow._generate_first_success",
            return_value=SimpleNamespace(provider="deepseek", text="制作人风格库用于沉淀已审核通过的制作偏好。"),
        ) as generate:
            result = workflow.handle_project_chat_text(
                self.tmp,
                "assistant_library_question",
                "制作人风格库有什么用？",
                message_id="msg_library_question",
                create_time="104",
            )

        self.assertEqual(result["message_type"], "question")
        self.assertEqual(result["provider"], "deepseek")
        self.assertEqual(result["processing"]["mode"], "external_model")
        generate.assert_called_once()

    def test_suno_audio_review_can_regenerate_audio(self) -> None:
        root = workflow.create_project(self.tmp, "suno_regen", "demo")
        state = load_state(root)
        state["stage"] = "suno_ranked"
        state["lyrics"]["final"] = "[Verse 1]\n测试歌词"
        state["suno"]["prompt_package"] = {
            "title": "测试歌",
            "description": "Chinese rock song",
            "style_prompt": "Chinese rock song",
            "tags": ["Rock"],
            "tags_text": "Rock",
            "lyrics": "[Verse 1]\n测试歌词",
            "production_notes": "test",
        }
        save_state(root, state)

        result = workflow.handle_feishu_review_text(
            self.tmp,
            "suno_regen",
            "重新生成音频",
            message_id="suno_regen_1",
            create_time="200",
        )

        updated = load_state(root)
        self.assertEqual(result["processed"][0]["action"]["type"], "suno_regeneration_started")
        self.assertEqual(updated["stage"], "suno_browser_task_ready")
        self.assertTrue(Path(result["processed"][0]["action"]["result"]["task_file"]).exists())
        self.assertIn("batches", result["processed"][0]["action"]["result"]["task_file"])

    def test_suno_audio_regenerate_with_numbered_feedback_does_not_select_candidate(self) -> None:
        root = workflow.create_project(self.tmp, "suno_regen_numbered", "demo")
        state = load_state(root)
        state["stage"] = "suno_ranked"
        state["lyrics"]["final"] = "[Verse 1]\n测试歌词"
        state["suno"]["prompt_package"] = {
            "title": "测试歌",
            "description": "Chinese rock song",
            "style_prompt": "Chinese rock song",
            "tags": ["Rock"],
            "tags_text": "Rock",
            "lyrics": "[Verse 1]\n测试歌词",
            "production_notes": "test",
        }
        state["suno"]["candidates"] = [{"candidate_number": 1, "id": "song_1", "title": "Song One"}]
        save_state(root, state)

        result = workflow.handle_feishu_review_text(
            self.tmp,
            "suno_regen_numbered",
            "重新生成音频。\n1. 清空歌词框\n2. 只保留一份歌词\n3. 保持男声",
            message_id="suno_regen_numbered_1",
            create_time="200",
        )

        updated = load_state(root)
        self.assertEqual(result["processed"][0]["action"]["type"], "suno_regeneration_started")
        self.assertEqual(updated["stage"], "suno_browser_task_ready")
        self.assertNotIn("final_selection", updated["suno"])

    def test_suno_audio_review_can_save_final_selection(self) -> None:
        root = workflow.create_project(self.tmp, "suno_final_select", "demo")
        source_1 = self.tmp / "song_01.mp3"
        source_2 = self.tmp / "song_02.mp3"
        source_1.write_bytes(b"ID3song1")
        source_2.write_bytes(b"ID3song2")
        state = load_state(root)
        state["stage"] = "suno_ranked"
        state["suno"]["candidates"] = [
            {"candidate_number": 1, "id": "song_1", "title": "Song One", "audio_url": str(source_1)},
            {"candidate_number": 2, "id": "song_2", "title": "Song Two", "audio_url": str(source_2)},
        ]
        state["suno"]["downloads"] = [
            {"candidate_number": 1, "id": "song_1", "title": "Song One", "path": str(source_1), "downloaded": True},
            {"candidate_number": 2, "id": "song_2", "title": "Song Two", "path": str(source_2), "downloaded": True},
        ]
        save_state(root, state)

        result = workflow.handle_feishu_review_text(
            self.tmp,
            "suno_final_select",
            "选取01作为最终结果保存",
            message_id="final_select_1",
            create_time="300",
        )

        updated = load_state(root)
        action = result["processed"][0]["action"]
        self.assertEqual(action["type"], "suno_final_selection_saved")
        self.assertEqual(updated["stage"], "suno_final_approved")
        final_selection = updated["suno"]["final_selection"]
        self.assertEqual(final_selection["selections"][0]["candidate_number"], 1)
        self.assertTrue(Path(final_selection["selections"][0]["final_path"]).exists())
        self.assertTrue((root / "06_final" / "final_selection.json").exists())

    def test_project_chat_in_review_stage_answers_question_without_finalizing(self) -> None:
        root = workflow.create_project(self.tmp, "chat_question", "demo")
        state = load_state(root)
        state["stage"] = "suno_ranked"
        state["suno"]["candidates"] = [{"candidate_number": 1, "id": "song_1", "title": "Song One"}]
        save_state(root, state)

        with patch(
            "ai_music_workflow.workflow._generate_first_success",
            return_value=SimpleNamespace(provider="mock_chat", text="可以从副歌爆点继续加强。"),
        ):
            result = workflow.handle_project_chat_text(
                self.tmp,
                "chat_question",
                "这版哪里还能优化？",
                message_id="chat_q_1",
                create_time="301",
            )

        updated = load_state(root)
        self.assertEqual(result["status"], "assistant_replied")
        self.assertEqual(result["message_type"], "question")
        self.assertEqual(updated["stage"], "suno_ranked")
        self.assertNotIn("final_selection", updated["suno"])

    def test_project_chat_in_review_stage_processes_final_selection(self) -> None:
        root = workflow.create_project(self.tmp, "chat_final_select", "demo")
        source_1 = self.tmp / "chat_song_01.mp3"
        source_1.write_bytes(b"ID3song1")
        state = load_state(root)
        state["stage"] = "suno_ranked"
        state["suno"]["candidates"] = [{"candidate_number": 1, "id": "song_1", "title": "Song One", "audio_url": str(source_1)}]
        state["suno"]["downloads"] = [{"candidate_number": 1, "id": "song_1", "title": "Song One", "path": str(source_1), "downloaded": True}]
        save_state(root, state)

        result = workflow.handle_project_chat_text(
            self.tmp,
            "chat_final_select",
            "选取01作为最终结果保存",
            message_id="chat_final_1",
            create_time="302",
        )

        updated = load_state(root)
        self.assertEqual(result["status"], "processed")
        self.assertEqual(result["processed"][0]["action"]["type"], "suno_final_selection_saved")
        self.assertEqual(result["processing"]["mode"], "local")
        self.assertFalse(result["processing"]["model_required"])
        self.assertFalse(result["processing"]["external_model_used"])
        self.assertFalse(result["processing"]["may_cost"])
        self.assertTrue(result["processing"]["project_state_changed"])
        self.assertEqual(updated["stage"], "suno_final_approved")

    def test_assistant_chat_ui_shows_processing_classification(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("assistantProcessingMeta", html)
        self.assertIn("assistantProcessingPreview", html)
        self.assertIn("classifyAssistantDraft", html)
        self.assertIn("renderAssistantProcessingPreview", html)
        self.assertIn("assistant-processing-preview", html)
        self.assertIn("assistant-processing-preview-reason", html)
        self.assertIn("处理方式", html)
        self.assertIn("是否调用模型", html)
        self.assertIn("是否产生费用", html)
        self.assertIn("是否修改项目状态", html)

    def test_action_feedback_files_use_human_readable_labels(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("actionFeedbackFileLabel", html)
        self.assertIn("actionFeedbackFileListSummary", html)
        self.assertIn("browser_task.json", html)
        self.assertIn("打开出歌任务", html)
        self.assertIn("suno_browser_automation_plan.json", html)
        self.assertIn("打开自动化计划", html)
        self.assertIn("suno_results_browser_auto.json", html)
        self.assertIn("打开生成结果", html)
        self.assertIn("suno_selection_report.docx", html)
        self.assertIn("instant_file_open_pending", html)
        self.assertIn("instant_file_open", html)
        self.assertIn("打开听审报告", html)

    def test_job_completion_updates_review_status_before_feedback_render(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("renderActionFeedback failed", html)
        self.assertIn("操作已完成，但结果面板刷新失败；正在重新读取项目状态。", html)
        self.assertIn('typeof setModelOperationOutput === "function"', html)
        self.assertIn("后台任务进行中", html)
        self.assertIn("任务完成后会自动刷新结果和下一步", html)
        self.assertNotIn('title: "模型测试进行中"', html)
        self.assertLess(
            html.index("updateReviewSubmitStatusFromJob(job, meta);"),
            html.index("renderActionFeedback(job, meta);"),
        )
        self.assertIn("else await refreshAll();", html)

    def test_action_group_navigation_buttons_are_deduped_by_target(self) -> None:
        html = app_server._INDEX_HTML

        self.assertIn("visibleGroupedActions", html)
        self.assertIn("groupedActionTargetKey", html)
        self.assertIn('return "final_center"', html)
        self.assertIn('return "review_center"', html)
        self.assertIn("seen.has(key)", html)
        self.assertIn("visibleGroupedActions(group, stage)", html)

    def test_run_suno_browser_creates_project_plan(self) -> None:
        root = workflow.create_project(self.tmp, "suno_browser_plan", "demo")
        state = load_state(root)
        batch_dir = root / "05_suno" / "batches" / "suno_manual"
        batch_dir.mkdir(parents=True)
        task_file = batch_dir / "browser_task.json"
        task_file.write_text(
            json.dumps({"title": "测试歌", "description": "Chinese Pop", "tags_text": "Pop", "lyrics": "[Verse]\n测试"}, ensure_ascii=False),
            encoding="utf-8",
        )
        state["stage"] = "suno_browser_task_ready"
        state["suno"]["batches"].append({"status": "fallback_created", "task_file": str(task_file), "batch_dir": str(batch_dir), "items": []})
        save_state(root, state)

        result = workflow.run_suno_browser(self.tmp, "suno_browser_plan", dry_run=True)

        self.assertEqual(result["status"], "browser_automation_ready")
        self.assertTrue(Path(result["plan_file"]).exists())
        updated = load_state(root)
        self.assertEqual(updated["stage"], "suno_browser_task_ready")
        self.assertIn("browser_automation_plan", updated["suno"])

    def test_run_suno_browser_execute_stops_on_browser_error(self) -> None:
        root = workflow.create_project(self.tmp, "suno_browser_error", "demo")
        state = load_state(root)
        batch_dir = root / "05_suno" / "batches" / "suno_manual"
        batch_dir.mkdir(parents=True)
        task_file = batch_dir / "browser_task.json"
        task_file.write_text(
            json.dumps({"title": "测试歌", "description": "Chinese Pop", "lyrics": "[Verse]\n测试"}, ensure_ascii=False),
            encoding="utf-8",
        )
        state["stage"] = "suno_browser_task_ready"
        state["suno"]["batches"].append({"status": "fallback_created", "task_file": str(task_file), "batch_dir": str(batch_dir), "items": []})
        save_state(root, state)

        with patch("ai_music_workflow.workflow.execute_suno_browser_task", side_effect=workflow.BrowserAutomationError("需要登录", {"reason": "login"})):
            with self.assertRaises(RuntimeError):
                workflow.run_suno_browser(self.tmp, "suno_browser_error", execute=True)

        updated = load_state(root)
        self.assertEqual(updated["stage"], "suno_browser_needs_attention")
        self.assertEqual(updated["suno"]["browser_automation_error"]["details"]["reason"], "login")

    def test_poll_suno_results_updates_async_api_batch(self) -> None:
        root = workflow.create_project(self.tmp, "suno_poll", "demo")
        source_mp3 = self.tmp / "source.mp3"
        source_mp3.write_bytes(b"ID3test")
        state = load_state(root)
        batch_dir = root / "05_suno" / "batches" / "suno_api"
        batch_dir.mkdir(parents=True)
        state["stage"] = "suno_generation_submitted"
        state["suno"]["current_batch_dir"] = str(batch_dir)
        state["suno"]["batches"].append({"status": "submitted", "response": {"task_id": "task_1"}, "items": [], "batch_dir": str(batch_dir)})
        save_state(root, state)

        with patch(
            "ai_music_workflow.workflow.poll_suno_api",
            return_value={"status": "polled", "task_id": "task_1", "items": [{"id": "song_1", "title": "测试歌", "mp3_url": str(source_mp3)}]},
        ):
            result = workflow.poll_suno_results(self.tmp, "suno_poll")

        self.assertTrue(result["has_audio"])
        updated = load_state(root)
        self.assertEqual(updated["stage"], "suno_results_ready")
        self.assertTrue((batch_dir / "suno_poll_result.json").exists())

    def test_suno_audio_review_can_revise_prompt_then_regenerate(self) -> None:
        root = workflow.create_project(self.tmp, "suno_revise", "demo")
        state = load_state(root)
        state["stage"] = "suno_ranked"
        state["lyrics"]["final"] = "[Verse 1]\n测试歌词"
        state["suno"]["prompt_package"] = {
            "title": "测试歌",
            "description": "Chinese rock song",
            "style_prompt": "Chinese rock song",
            "tags": ["Rock"],
            "tags_text": "Rock",
            "lyrics": "[Verse 1]\n测试歌词",
            "production_notes": "test",
        }
        save_state(root, state)

        revised = (
            "【Description 描述框内容】\nChinese epic rock song, heavier drums.\n"
            "【Tags 标签框直接复制】\nChinese Rock,Heavy Drums\n"
            "【Lyrics 歌词框规整排版（分段标注段落，Suno 精准识别段落停顿）】\n[Verse 1]\n测试歌词\n"
            "【Production Notes 制作建议】\n已加强战鼓。"
        )
        with patch(
            "ai_music_workflow.workflow._generate_first_success",
            return_value=SimpleNamespace(provider="deepseek", text=revised),
        ):
            result = workflow.handle_feishu_review_text(
                self.tmp,
                "suno_revise",
                "调整提示词：战鼓更重，并重新生成音频",
                message_id="suno_revise_1",
                create_time="201",
            )

        updated = load_state(root)
        package = updated["suno"]["prompt_package"]
        self.assertEqual(result["processed"][0]["action"]["type"], "suno_prompt_revised_and_regeneration_started")
        self.assertEqual(updated["stage"], "suno_browser_task_ready")
        self.assertIn("heavier drums", package["description"])
        self.assertEqual(package["revision_source"], "suno_audio_review")
        self.assertTrue((root / "04_docs" / "suno_prompt_package.docx").exists())

    def test_suno_audio_review_auto_runs_browser_when_chrome_is_ready(self) -> None:
        root = workflow.create_project(self.tmp, "suno_revise_auto", "demo")
        state = load_state(root)
        state["stage"] = "suno_ranked"
        state["lyrics"]["final"] = "[Verse 1]\n测试歌词"
        state["suno"]["prompt_package"] = {
            "title": "测试歌",
            "description": "Chinese rock song",
            "style_prompt": "Chinese rock song",
            "tags": ["Rock"],
            "tags_text": "Rock",
            "lyrics": "[Verse 1]\n测试歌词",
            "production_notes": "test",
        }
        save_state(root, state)
        revised = (
            "【Description 描述框内容】\nChinese epic rock song, high quality audio, warmer vocal.\n"
            "【Tags 标签框直接复制】\nChinese Rock,High Quality Audio,Warmer Vocal\n"
            "【Lyrics 歌词框规整排版】\n[Verse 1]\n测试歌词\n"
            "【Production Notes 制作建议】\n加入更温暖的人声。"
        )

        with patch(
            "ai_music_workflow.workflow._generate_first_success",
            return_value=SimpleNamespace(provider="deepseek", text=revised),
        ), patch(
            "ai_music_workflow.workflow._suno_browser_debug_ready",
            return_value=(True, ""),
        ), patch(
            "ai_music_workflow.workflow.run_suno_browser",
            return_value={
                "status": "browser_completed",
                "imported": {"count": 2},
                "report": str(root / "05_suno" / "batches" / "suno_auto" / "suno_selection_report.docx"),
            },
        ) as run_browser:
            result = workflow.handle_feishu_review_text(
                self.tmp,
                "suno_revise_auto",
                "调整提示词：加入更高品质音频，更温暖的人声，并重新生成音频",
                message_id="suno_revise_auto_1",
                create_time="203",
            )

        action = result["processed"][0]["action"]
        self.assertEqual(action["type"], "suno_prompt_revised_and_regeneration_started")
        self.assertEqual(action["auto_run"]["status"], "completed")
        self.assertIn("已自动提交 Suno", action["reply_text"])
        run_browser.assert_called_once_with(self.tmp, root.name, config_path=None, execute=True, wait_seconds=900)

    def test_suno_browser_task_ready_can_revise_prompt_again(self) -> None:
        root = workflow.create_project(self.tmp, "suno_task_revise", "demo")
        state = load_state(root)
        state["stage"] = "suno_browser_task_ready"
        state["lyrics"]["final"] = "[Verse 1]\n测试歌词"
        state["suno"]["prompt_package"] = {
            "title": "测试歌",
            "description": "Chinese rock song",
            "style_prompt": "Chinese rock song",
            "tags": ["Rock"],
            "tags_text": "Rock",
            "lyrics": "[Verse 1]\n测试歌词",
            "production_notes": "test",
        }
        save_state(root, state)
        revised = (
            "【Description 描述框内容】\nChinese epic rock song, high quality audio, heavier drums.\n"
            "【Tags 标签框直接复制】\nChinese Rock,High Quality Audio,Heavy Drums\n"
            "【Lyrics 歌词框规整排版】\n[Verse 1]\n测试歌词\n"
            "【Production Notes 制作建议】\n保持高品质母带。"
        )

        with patch(
            "ai_music_workflow.workflow._generate_first_success",
            return_value=SimpleNamespace(provider="deepseek", text=revised),
        ):
            result = workflow.handle_feishu_review_text(
                self.tmp,
                "suno_task_revise",
                "修改意见：调整提示词，加入高品质音频，重新生成两首发来审核",
                message_id="suno_task_revise_1",
                create_time="202",
            )

        updated = load_state(root)
        self.assertEqual(result["processed"][0]["action"]["type"], "suno_prompt_revised_and_regeneration_started")
        self.assertEqual(updated["stage"], "suno_browser_task_ready")
        self.assertIn("high quality audio", updated["suno"]["prompt_package"]["description"])

    def test_missing_prerequisites_stop_instead_of_auto_running(self) -> None:
        workflow.create_project(self.tmp, "strict_steps", "demo")

        with self.assertRaisesRegex(RuntimeError, "创作方案"):
            workflow.write_lyrics(self.tmp, "strict_steps")
        with self.assertRaisesRegex(RuntimeError, "创作方案"):
            workflow.make_suno_prompt(self.tmp, "strict_steps")
        with self.assertRaisesRegex(RuntimeError, "Suno 制作包"):
            workflow.generate_suno(self.tmp, "strict_steps")
        with self.assertRaisesRegex(RuntimeError, "Suno 出歌结果"):
            workflow.rank_suno(self.tmp, "strict_steps")

        root = workflow.create_project(self.tmp, "strict_final", "demo")
        state = load_state(root)
        state["strategy"] = {"text": "创作方案"}
        save_state(root, state)
        with self.assertRaisesRegex(RuntimeError, "最终歌词"):
            workflow.make_suno_prompt(self.tmp, "strict_final")

    def test_suno_package_infers_title(self) -> None:
        package = workflow._parse_suno_package(
            "【Description 描述框内容】\nChinese Pop\n\n【Tags 标签框直接复制】\nChinese Pop,Mandarin\n\n【Lyrics 歌词框规整排版】\n《十轮战》\n[Verse 1]\n一句歌词",
            "",
        )

        self.assertEqual(package["title"], "十轮战")

        hook_package = workflow._parse_suno_package(
            "【Description 描述框内容】\nChinese Pop\n\n【Tags 标签框直接复制】\nChinese Pop,Mandarin\n\n【Lyrics 歌词框规整排版】\n[Chorus]\n十轮战！孤身入局\n[Final Chorus]\n十轮战！逆转无双",
            "",
        )
        self.assertEqual(hook_package["title"], "十轮战")

    def test_producer_library_reads_completed_project_context(self) -> None:
        library = workflow.init_producer_library(self.tmp)
        self.assertTrue(Path(library["path"]).exists())
        sample = library_root(self.tmp) / "completed_projects" / "done_song" / "review.md"
        sample.parent.mkdir(parents=True)
        sample.write_text("制作人偏好：副歌要短句重复，避免空泛口号。key=sk-secret1234567890", encoding="utf-8")

        context = build_producer_context(self.tmp)

        self.assertEqual(context["file_count"], 1)
        self.assertIn("副歌要短句重复", context["summary"])
        self.assertIn("[已隐藏密钥]", context["summary"])
        self.assertNotIn("sk-secret1234567890", context["summary"])

    def test_producer_library_can_use_custom_primary_and_external_sources(self) -> None:
        from ai_music_workflow.producer_library_paths import library_paths_config_path, save_library_paths_config

        primary = self.tmp / "custom_producer_library"
        external = self.tmp / "external_archive"
        external_note = external / "style_notes" / "reference.md"
        external_note.parent.mkdir(parents=True)
        external_note.write_text("external producer preference: concise chorus, warmer vocal.", encoding="utf-8")

        saved = save_library_paths_config(
            self.tmp,
            primary_path=str(primary),
            external_paths=[{"path": str(external), "label": "old archive", "enabled": True}],
        )
        context = build_producer_context(self.tmp)

        self.assertEqual(library_root(self.tmp), primary.resolve())
        self.assertTrue((primary / "README.md").exists())
        self.assertFalse((external / "README.md").exists())
        self.assertEqual(saved["primary_path"], str(primary.resolve()))
        self.assertTrue(library_paths_config_path(self.tmp).exists())
        self.assertEqual(context["file_count"], 1)
        self.assertIn("old archive", context["summary"])
        self.assertIn("warmer vocal", context["summary"])
        self.assertIn(str(external.resolve()), {item["path"] for item in context["sources"]})

    def test_producer_library_status_exposes_path_manager_without_leaking_into_package(self) -> None:
        from ai_music_workflow.producer_library_paths import save_library_paths_config

        primary = self.tmp / "custom_primary"
        external = self.tmp / "external_library"
        save_library_paths_config(
            self.tmp,
            primary_path=str(primary),
            external_paths=[{"path": str(external), "label": "second path", "enabled": False}],
        )

        status = app_server.get_producer_library_status(self.tmp)

        self.assertEqual(status["primary_path"], str(primary.resolve()))
        self.assertEqual(status["path"], str(primary.resolve()))
        self.assertEqual(status["path_config"]["external_paths"][0]["label"], "second path")
        self.assertEqual(status["source_count"], 1)
        self.assertIn(".ai_music_workflow_library_paths.json", workflow.desktop_app_readiness(self.tmp)["must_exclude"])

    def test_producer_library_readme_is_human_readable(self) -> None:
        workflow.init_producer_library(self.tmp)

        readme = (library_root(self.tmp) / "README.md").read_text(encoding="utf-8")

        self.assertIn("制作人风格库", readme)
        self.assertIn("请不要把 API Key", readme)
        self.assertNotIn("?" * 4, readme)

    def test_strategy_prompt_uses_producer_library(self) -> None:
        sample = library_root(self.tmp) / "style_notes" / "producer_preferences.md"
        sample.parent.mkdir(parents=True)
        sample.write_text("制作人偏好：主歌要有具体动作，副歌少用抽象大词。", encoding="utf-8")
        root = workflow.create_project(self.tmp, "producer_prompt", "测试项目")
        captured: dict[str, str] = {}

        def fake_generate(project_root, config, prompt, purpose):
            captured["prompt"] = prompt
            return SimpleNamespace(provider="mock", text="创作方案")

        with patch("ai_music_workflow.workflow._generate_first_success", side_effect=fake_generate):
            workflow.make_strategy(self.tmp, "producer_prompt")

        state = load_state(root)
        self.assertEqual(state["producer_style_library"]["file_count"], 1)
        self.assertIn("副歌少用抽象大词", captured["prompt"])

    def test_analyze_producer_audio_with_mix_and_stems(self) -> None:
        project = library_root(self.tmp) / "completed_projects" / "done_audio"
        audio_dir = project / "audio"
        stems_dir = project / "stems"
        audio_dir.mkdir(parents=True)
        stems_dir.mkdir(parents=True)
        _write_test_wav(audio_dir / "mix.wav", frequency=220)
        _write_test_wav(stems_dir / "vocals.wav", frequency=440)
        _write_test_wav(stems_dir / "鼓.wav", frequency=110)

        result = workflow.analyze_producer_audio(self.tmp)

        self.assertEqual(result["project_count"], 1)
        analysis_dir = project / "analysis"
        self.assertTrue((analysis_dir / "audio_analysis.json").exists())
        self.assertTrue((analysis_dir / "audio_analysis.md").exists())
        self.assertTrue((analysis_dir / "segment_map.json").exists())
        self.assertTrue((analysis_dir / "instrument_balance.csv").exists())
        data = json.loads((analysis_dir / "audio_analysis.json").read_text(encoding="utf-8"))
        self.assertEqual(data["project"], "done_audio")
        self.assertTrue(data["segments"])
        roles = {stem["role"] for stem in data["stems"]}
        self.assertIn("vocals", roles)
        self.assertIn("drums", roles)
        self.assertTrue((library_root(self.tmp) / "audio_style_profile.md").exists())
        self.assertIn("tools", result)

    def test_audio_tool_status_reports_optional_capabilities(self) -> None:
        status = workflow.check_audio_tools()

        self.assertIn("tools", status)
        self.assertIn("numpy", status["tools"])
        self.assertIn("demucs", status["tools"])
        self.assertIn("ready_for_deep_separation", status)

    def test_audio_tool_status_explains_capability_tiers_and_install_plan(self) -> None:
        status = workflow.check_audio_tools()

        self.assertIn("capability_tiers", status)
        self.assertIn("install_plan", status)
        tiers = {item["key"]: item for item in status["capability_tiers"]}
        self.assertEqual(tiers["wav_basic"]["label"], "WAV 基础分析")
        self.assertIn("mp3_m4a_flac", tiers)
        self.assertIn("melody_midi", tiers)
        self.assertIn("mood_tags", tiers)
        self.assertIn("source_separation", tiers)
        self.assertTrue(status["install_plan"]["recommended_command"].startswith("python -m pip install"))
        self.assertIn("librosa", status["install_plan"]["recommended_packages"])
        self.assertIn("basic-pitch", status["install_plan"]["deep_packages"])
        self.assertIn("demucs", status["install_plan"]["deep_packages"])
        self.assertIn("不会上传音频", status["install_plan"]["safety"])

    def test_install_audio_tools_uses_local_app_deps_and_explicit_group(self) -> None:
        with patch("ai_music_workflow.producer_audio.subprocess.run") as run:
            run.return_value.returncode = 0
            result = workflow.install_audio_tools(self.tmp, group="recommended")

        self.assertEqual(result["status"], "installed")
        self.assertEqual(result["group"], "recommended")
        self.assertEqual(result["packages"], ["librosa", "soundfile"])
        self.assertEqual(Path(result["target"]), self.tmp / ".app_deps")
        command = run.call_args.args[0]
        self.assertIn("--target", command)
        self.assertIn(str(self.tmp / ".app_deps"), command)
        self.assertIn("librosa", command)
        self.assertIn("soundfile", command)
        self.assertTrue(result["local_only"])

    def test_analyze_producer_audio_deep_reports_demucs_status(self) -> None:
        project = library_root(self.tmp) / "completed_projects" / "deep_audio"
        audio_dir = project / "audio"
        audio_dir.mkdir(parents=True)
        _write_test_wav(audio_dir / "mix.wav", frequency=220)

        result = workflow.analyze_producer_audio(self.tmp, deep=True)

        self.assertEqual(result["project_count"], 1)
        data = json.loads((project / "analysis" / "audio_analysis.json").read_text(encoding="utf-8"))
        self.assertTrue(data["deep_requested"])
        self.assertIn(data["deep_status"], {"demucs_unavailable", "demucs_available_manual_run_not_started"})
        self.assertIn("tool_status", data)

    def test_analyze_producer_audio_skips_damaged_audio(self) -> None:
        project = library_root(self.tmp) / "completed_projects" / "broken_audio" / "audio"
        project.mkdir(parents=True)
        (project / "mix.wav").write_bytes(b"not a wav")

        result = workflow.analyze_producer_audio(self.tmp)

        self.assertEqual(result["project_count"], 0)
        self.assertTrue(result["skipped"])

    def test_refresh_producer_profile_enters_context(self) -> None:
        project = library_root(self.tmp) / "completed_projects" / "profile_audio" / "audio"
        project.mkdir(parents=True)
        _write_test_wav(project / "mix.wav", frequency=330)
        workflow.analyze_producer_audio(self.tmp)

        result = workflow.refresh_producer_profile(self.tmp)
        context = build_producer_context(self.tmp)

        self.assertTrue(Path(result["profile"]).exists())
        self.assertIn("制作人综合风格画像", context["summary"])
        self.assertIn("制作人音频风格画像", context["summary"])

    def test_archived_project_learning_profile_enters_context(self) -> None:
        root = workflow.create_project(self.tmp, "learning_archive", "demo")
        state = load_state(root)
        state["stage"] = "suno_final_approved"
        state["lyrics"]["review_notes"] = "喜欢副歌爆点，但鼓组需要更克制。"
        state["suno"]["prompt_package"] = {
            "title": "Learning Song",
            "tags_text": "Chinese Rock,High Quality Audio",
            "description": "Chinese rock, explosive chorus, restrained drums",
        }
        final_dir = root / "06_final"
        final_dir.mkdir(parents=True, exist_ok=True)
        final_mp3 = final_dir / "final_01.mp3"
        final_mp3.write_bytes(b"ID3")
        state["suno"]["final_selection"] = {
            "status": "approved",
            "selections": [{"candidate_number": 1, "title": "Learning Song", "final_path": str(final_mp3)}],
        }
        state["learning_review"] = {"status": "approved"}
        save_state(root, state)

        workflow.archive_project_to_producer_library(
            self.tmp,
            "learning_archive",
            notes="最终选择有效，后续保持副歌爆点。",
            include_learning=True,
        )
        result = workflow.refresh_producer_profile(self.tmp)
        context = build_producer_context(self.tmp)

        self.assertTrue(result["has_learning_profile"])
        self.assertIn("制作人自学习偏好记忆", context["summary"])
        self.assertIn("Chinese Rock", context["summary"])


def _write_test_wav(path: Path, frequency: float, duration: float = 1.2, sample_rate: int = 8000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = bytearray()
    for index in range(int(duration * sample_rate)):
        sample = int(16000 * math.sin(2 * math.pi * frequency * index / sample_rate))
        frames.extend(sample.to_bytes(2, byteorder="little", signed=True))
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(bytes(frames))


if __name__ == "__main__":
    unittest.main()
