from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from . import app_server, startup, workflow


def main(argv: list[str] | None = None) -> int:
    _prefer_utf8_stdio()
    parser = argparse.ArgumentParser(prog="ai-music-workflow", description="AI音乐创作本地自动化工作流")
    parser.add_argument("--workspace", default=".", help="工作区路径，默认当前目录")
    parser.add_argument("--config", default=None, help="配置文件路径，默认 config.yaml")
    sub = parser.add_subparsers(dest="command", required=True)
    serve_app = sub.add_parser("serve-app", help="启动本地网页控制台")
    serve_app.add_argument("--host", default="127.0.0.1")
    serve_app.add_argument("--port", type=int, default=8765)
    serve_app.add_argument("--no-open", action="store_true", help="启动后不自动打开浏览器")

    setup_feishu = sub.add_parser("setup-feishu", help="Configure Feishu real-time review")
    setup_feishu.add_argument("--non-interactive", action="store_true")

    sub.add_parser("init-config", help="复制配置模板为 config.yaml")
    sub.add_parser("init-producer-library", help="创建制作人风格资料库固定文件夹")
    analyze_audio = sub.add_parser("analyze-producer-audio", help="分析制作人资料库中的已完成作品音频和分轨")
    analyze_audio.add_argument("--deep", action="store_true", help="预留深度分析开关；默认优先使用现成分轨，不自动分轨")
    sub.add_parser("refresh-producer-profile", help="刷新制作人综合风格画像")
    flow_self_check = sub.add_parser("flow-self-check", help="安全测试模式：本地 mock 全流程自检，不调用真实模型、飞书或 Suno")
    flow_self_check.add_argument("--keep-workspace", action="store_true", help="保留临时自检工作区，便于排查")
    sub.add_parser("console-ui-check", help="检查本地控制台关键页面结构，防止滚动、审核入口和状态徽标等 UI 回归")
    sub.add_parser("console-layout-check", help="检查本地控制台布局风险和截图巡检计划，防止溢出、遮挡和响应式回归")
    screenshot_check = sub.add_parser("console-screenshot-check", help="Run Playwright screenshot QA for the local console")
    screenshot_check.add_argument("--base-url", default="http://127.0.0.1:8765")
    screenshot_check.add_argument("--output-dir", default=None)
    screenshot_check.add_argument("--timeout-ms", type=int, default=12000)
    selected_project_check = sub.add_parser("console-selected-project-check", help="Run screenshot QA after selecting a real project")
    selected_project_check.add_argument("name")
    selected_project_check.add_argument("--base-url", default="http://127.0.0.1:8765")
    selected_project_check.add_argument("--output-dir", default=None)
    selected_project_check.add_argument("--timeout-ms", type=int, default=12000)
    backup_export = sub.add_parser("backup-export", help="导出不含密钥的项目和风格库迁移包")
    backup_export.add_argument("--output-dir", default=None, help="备份包输出目录，默认工作区 backups/")
    backup_import = sub.add_parser("backup-import", help="导入备份迁移包中的项目和风格库")
    backup_import.add_argument("archive")
    backup_import.add_argument("--overwrite", action="store_true", help="允许覆盖同名项目或风格库文件")
    sub.add_parser("desktop-app-check", help="检查桌面 App 封装准备状态和敏感文件排除边界")
    sub.add_parser("desktop-app-manifest", help="生成桌面 App 封装清单文件")
    release_safety = sub.add_parser("release-safety-check", help="发布前安全扫描：检查可分发文件、封装清单和敏感信息边界")
    release_safety.add_argument("--write-report", action="store_true", help="写入 docs/release_safety_report.json")
    desktop_launcher = sub.add_parser("desktop-app-launcher", help="生成本机桌面启动器脚本")
    desktop_launcher.add_argument("--host", default="127.0.0.1")
    desktop_launcher.add_argument("--port", type=int, default=8765)
    desktop_launcher.add_argument("--python-exe", default=None, help="可选：指定本机 Python 路径")
    build_backend = sub.add_parser("build-pyinstaller-backend", help="构建 PyInstaller one-folder 后端 sidecar")
    build_backend.add_argument("--python-exe", default=None, help="可选：指定用于执行 PyInstaller 的 Python")
    build_backend.add_argument("--plan-only", action="store_true", help="只输出构建计划，不执行 PyInstaller")
    build_backend.add_argument("--no-clean", action="store_true", help="不使用 PyInstaller --clean")
    sub.add_parser("tauri-sidecar-check", help="检查 Tauri sidecar 联调所需后端包和 Node/Rust 工具链")
    sub.add_parser("check-models", help="检查真实模型环境变量配置")
    sub.add_parser("audio-tool-status", help="检查本机音频分析增强工具安装状态")
    desktop_smoke = sub.add_parser("desktop-workspace-smoke-check", help="Check local desktop App workspace startup resolution")
    desktop_smoke.add_argument("--app-data-dir", default=None, help="Local AppData-style folder to inspect; defaults to --workspace")
    desktop_smoke.add_argument("--env-workspace", default=None, help="Optional workspace path that simulates the desktop environment override")
    desktop_smoke.add_argument("--health-url", default="http://127.0.0.1:8765/api/health", help="Local desktop backend health URL to wait for")
    desktop_smoke.add_argument("--health-timeout-seconds", type=float, default=20, help="Seconds to wait for the health URL")
    test_models = sub.add_parser("test-models", help="真实发起短请求，验证 active 模型是否可调用")
    test_models.add_argument("--providers", default=None, help="逗号分隔的模型名，例如 deepseek,doubao,gpt")

    setup_model = sub.add_parser("setup-model", help="首次使用：选择并接入真实模型")
    setup_model.add_argument("provider", nargs="?", help="可选：gpt、deepseek、doubao、grok、kimi、qwen、gemini、claude")

    create = sub.add_parser("create-project", help="创建项目")
    create.add_argument("name")
    brief_group = create.add_mutually_exclusive_group(required=True)
    brief_group.add_argument("--brief")
    brief_group.add_argument("--brief-file", help="从 UTF-8/GB18030 文本文件读取项目需求，避免 Windows 终端中文参数乱码")
    create.add_argument("--reference", action="append", default=[])

    start = sub.add_parser("start-project", help="启动项目，并按配置自动启动飞书实时监听")
    start.add_argument("name")
    start_group = start.add_mutually_exclusive_group()
    start_group.add_argument("--listen-feishu", action="store_true", help="本次启动强制开启飞书长连接监听")
    start_group.add_argument("--no-listen-feishu", action="store_true", help="本次启动不启动飞书长连接监听")

    listen = sub.add_parser("listen-feishu", help="启动飞书长连接审核监听")
    listen.add_argument("name")

    for command in ["make-strategy", "polish-lyrics", "make-suno-prompt", "generate-suno", "rank-suno", "continue-suno"]:
        cmd = sub.add_parser(command)
        cmd.add_argument("name")

    run_suno_browser = sub.add_parser("run-suno-browser", help="准备并推进 Suno 网页自动化任务")
    run_suno_browser.add_argument("name")
    run_suno_browser.add_argument("--dry-run", action="store_true")
    run_suno_browser.add_argument("--execute", action="store_true", help="连接已打开的 Chrome，自动填入 Suno、点击生成并抓取音频结果")
    run_suno_browser.add_argument("--wait-seconds", type=int, default=900, help="等待 Suno 返回音频链接的最长秒数")

    reconcile_suno = sub.add_parser("reconcile-suno-state", help="根据项目里已有 Suno 结果和下载文件修复状态")
    reconcile_suno.add_argument("name")

    poll_suno = sub.add_parser("poll-suno-results", help="轮询第三方 Suno API 异步出歌结果")
    poll_suno.add_argument("name")
    poll_suno.add_argument("--wait-seconds", type=int, default=0)
    poll_suno.add_argument("--rank", action="store_true", help="拿到音频后立刻下载全部候选并推送飞书")

    write = sub.add_parser("write-lyrics")
    write.add_argument("name")
    write.add_argument("--providers", default=None, help="逗号分隔的模型名，例如 deepseek,doubao")
    write.add_argument("--versions-per-model", type=int, default=1, help="每个模型生成几版歌词")

    send_lyrics = sub.add_parser("send-lyrics-review")
    send_lyrics.add_argument("name")
    send_lyrics.add_argument("--dry-run", action="store_true")

    fetch_lyrics = sub.add_parser("fetch-lyrics-review")
    fetch_lyrics.add_argument("name")
    fetch_lyrics.add_argument("--limit", type=int, default=20)

    sync_feishu = sub.add_parser("sync-feishu-review")
    sync_feishu.add_argument("name")
    sync_feishu.add_argument("--limit", type=int, default=20)

    apply = sub.add_parser("apply-review")
    apply.add_argument("name")
    apply.add_argument("--notes", default=None)
    apply.add_argument("--notes-file", default=None, help="从 UTF-8/GB18030 文本文件读取审核意见，避免 Windows 终端中文参数乱码")

    send_suno = sub.add_parser("send-suno-review")
    send_suno.add_argument("name")
    send_suno.add_argument("--dry-run", action="store_true")

    import_suno = sub.add_parser("import-suno-results", help="导入人工或第三方 Suno 返回的真实音频结果")
    import_suno.add_argument("name")
    import_suno.add_argument("results_file")

    args = parser.parse_args(argv)
    workspace = Path(args.workspace).resolve()
    _add_workspace_app_deps(workspace)

    if args.command == "init-config":
        target = workspace / "config.yaml"
        if target.exists():
            print(f"配置已存在：{target}")
        else:
            shutil.copy2(workspace / "config.example.yaml", target)
            print(f"已创建配置：{target}")
        library = workflow.init_producer_library(workspace)
        print(f"制作人风格资料库：{library['path']}")
        print()
        print(workflow.model_setup_overview())
        return 0

    try:
        if args.command == "serve-app":
            app_server.serve_app(workspace, host=args.host, port=args.port, open_browser=not args.no_open)
            return 0
        result = _dispatch(args, workspace)
    except (RuntimeError, ValueError) as exc:
        print(f"流程停止：{exc}")
        return 1
    if isinstance(result, (dict, list)):
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result)
    return 0


def _add_workspace_app_deps(workspace: Path) -> None:
    deps = workspace / ".app_deps"
    if not deps.exists():
        return
    deps_text = str(deps.resolve())
    if deps_text not in sys.path:
        sys.path.insert(0, deps_text)


def _dispatch(args: argparse.Namespace, workspace: Path):
    config_path = args.config
    if args.command == "setup-feishu":
        return startup.setup_feishu(workspace, interactive=not args.non_interactive)
    if args.command == "init-producer-library":
        return workflow.init_producer_library(workspace)
    if args.command == "analyze-producer-audio":
        return workflow.analyze_producer_audio(workspace, deep=args.deep)
    if args.command == "refresh-producer-profile":
        return workflow.refresh_producer_profile(workspace)
    if args.command == "flow-self-check":
        return workflow.run_flow_self_check(workspace, keep_workspace=args.keep_workspace)
    if args.command == "console-ui-check":
        return app_server.console_ui_check()
    if args.command == "console-layout-check":
        return app_server.console_layout_check()
    if args.command == "console-screenshot-check":
        return app_server.console_screenshot_check(
            workspace,
            base_url=args.base_url,
            output_dir=args.output_dir,
            timeout_ms=args.timeout_ms,
        )
    if args.command == "console-selected-project-check":
        return app_server.console_selected_project_check(
            workspace,
            args.name,
            base_url=args.base_url,
            output_dir=args.output_dir,
            timeout_ms=args.timeout_ms,
        )
    if args.command == "backup-export":
        return workflow.create_migration_backup(workspace, output_dir=args.output_dir)
    if args.command == "backup-import":
        return workflow.import_migration_backup(workspace, args.archive, overwrite=args.overwrite)
    if args.command == "desktop-app-check":
        return workflow.desktop_app_readiness(workspace)
    if args.command == "desktop-app-manifest":
        return workflow.write_desktop_app_manifest(workspace)
    if args.command == "release-safety-check":
        return workflow.release_safety_check(workspace, write_report=args.write_report)
    if args.command == "desktop-app-launcher":
        return workflow.install_desktop_launcher(workspace, python_exe=args.python_exe, host=args.host, port=args.port)
    if args.command == "build-pyinstaller-backend":
        return workflow.build_pyinstaller_backend(
            workspace,
            python_exe=args.python_exe,
            run=not args.plan_only,
            clean=not args.no_clean,
        )
    if args.command == "tauri-sidecar-check":
        return workflow.tauri_sidecar_readiness(workspace)
    if args.command == "desktop-workspace-smoke-check":
        app_data_dir = Path(args.app_data_dir).resolve() if args.app_data_dir else workspace
        return workflow.desktop_workspace_smoke_check(
            app_data_dir,
            env_workspace=args.env_workspace,
            health_url=args.health_url,
            health_timeout_seconds=args.health_timeout_seconds,
        )
    if args.command == "create-project":
        brief = _read_text_argument(args.brief_file) if getattr(args, "brief_file", None) else args.brief
        return workflow.create_project(workspace, args.name, brief, args.reference)
    if args.command == "start-project":
        listen_feishu = None
        if args.listen_feishu:
            listen_feishu = True
        if args.no_listen_feishu:
            listen_feishu = False
        return startup.start_project(workspace, args.name, config_path, listen_feishu)
    if args.command == "listen-feishu":
        return startup.listen_feishu_events(workspace, args.name, config_path)
    if args.command == "make-strategy":
        return workflow.make_strategy(workspace, args.name, config_path)
    if args.command == "check-models":
        return workflow.check_models(workspace, config_path)
    if args.command == "test-models":
        providers = [item.strip() for item in args.providers.split(",")] if args.providers else None
        return workflow.test_models(workspace, config_path, providers)
    if args.command == "audio-tool-status":
        return workflow.check_audio_tools()
    if args.command == "setup-model":
        return workflow.setup_model(args.provider)
    if args.command == "write-lyrics":
        providers = [item.strip() for item in args.providers.split(",")] if args.providers else None
        return workflow.write_lyrics(workspace, args.name, config_path, args.versions_per_model, providers)
    if args.command == "polish-lyrics":
        return workflow.polish_lyrics(workspace, args.name, config_path)
    if args.command == "send-lyrics-review":
        return workflow.send_lyrics_review(workspace, args.name, args.dry_run, config_path)
    if args.command == "fetch-lyrics-review":
        return workflow.fetch_lyrics_review(workspace, args.name, args.limit, config_path)
    if args.command == "sync-feishu-review":
        return workflow.sync_feishu_review(workspace, args.name, args.limit, config_path)
    if args.command == "apply-review":
        if args.notes and args.notes_file:
            raise ValueError("--notes 和 --notes-file 只能使用一个")
        notes = _read_text_argument(args.notes_file) if args.notes_file else args.notes
        return workflow.apply_review_by_stage(workspace, args.name, notes, config_path)
    if args.command == "make-suno-prompt":
        return workflow.make_suno_prompt(workspace, args.name, config_path)
    if args.command == "send-suno-review":
        return workflow.send_suno_review(workspace, args.name, args.dry_run, config_path)
    if args.command == "generate-suno":
        return workflow.generate_suno(workspace, args.name, config_path)
    if args.command == "run-suno-browser":
        return workflow.run_suno_browser(
            workspace,
            args.name,
            config_path,
            dry_run=args.dry_run,
            execute=args.execute,
            wait_seconds=args.wait_seconds,
        )
    if args.command == "poll-suno-results":
        return workflow.poll_suno_results(workspace, args.name, config_path, args.wait_seconds, args.rank)
    if args.command == "continue-suno":
        return workflow.continue_suno(workspace, args.name, config_path)
    if args.command == "import-suno-results":
        return workflow.import_suno_results(workspace, args.name, args.results_file, config_path)
    if args.command == "rank-suno":
        return workflow.rank_suno(workspace, args.name, config_path)
    if args.command == "reconcile-suno-state":
        return workflow.reconcile_suno_state(workspace, args.name, config_path)
    raise ValueError(f"未知命令：{args.command}")


def _prefer_utf8_stdio() -> None:
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def _read_text_argument(path: str) -> str:
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(f"找不到文本文件：{source}")
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return source.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    return source.read_text(encoding="utf-8", errors="replace")
