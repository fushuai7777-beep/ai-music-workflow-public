from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_BREAK
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor


OUTPUT = Path("docs/飞书自建应用接入教程.docx")


SECTIONS = [
    (
        "1. 适用范围",
        [
            "本文档说明如何配置飞书企业自建应用，让本地 AI 音乐创作工作流完成完整审核闭环：推送审核消息、上传 Word/MP3 文件、读取制作人在飞书群里的审核回复。",
            "适用于 ai_music_workflow 当前流程中的 send-lyrics-review、fetch-lyrics-review、send-suno-review 和 rank-suno。",
            "飞书群机器人 Webhook 只能发送文字或链接，不能稳定上传本地附件，也不能读取群消息。因此完整流程推荐使用飞书开放平台企业自建应用 OpenAPI。",
        ],
    ),
    (
        "2. 接入目标",
        [
            "发送歌词审核：把 lyrics_candidates.docx 上传到飞书群，并发送审核提示。",
            "读取歌词审核意见：制作人在群里回复后，用 fetch-lyrics-review 拉取最近消息。",
            "发送 Suno 制作包审核：把 suno_prompt_package.docx 上传到飞书群。",
            "发送成品筛选结果：rank-suno 阶段上传筛选报告和 Top 3 MP3。",
        ],
    ),
    (
        "3. 准备清单",
        [
            "飞书开放平台企业自建应用。",
            "App ID，写入 FEISHU_APP_ID。",
            "App Secret，写入 FEISHU_APP_SECRET。",
            "目标审核群 chat_id，通常以 oc_ 开头，写入 FEISHU_CHAT_ID。",
            "机器人已加入目标审核群。",
            "应用权限已开通，并且已创建新版本发布；如果企业需要管理员审核，需要等待审核通过。",
        ],
    ),
    (
        "4. 创建飞书自建应用",
        [
            "打开飞书开放平台，进入开发者后台。",
            "创建企业自建应用，应用名称可使用“AI音乐工作流助手”。",
            "进入应用详情页，在“凭证与基础信息”复制 App ID 和 App Secret。",
            "在“应用能力”中启用机器人能力。",
            "把机器人加入需要接收审核文件和审核回复的目标飞书群。",
        ],
    ),
    (
        "5. 开通权限",
        [
            "进入应用的“权限管理”，按下面用途搜索并开通权限。不同版本后台的中文权限名称可能略有差异，可以按接口能力或关键词搜索。",
            "发送消息权限：用于 send-lyrics-review、send-suno-review、rank-suno 向群聊发送审核消息。",
            "上传文件/素材权限：用于上传 lyrics_candidates.docx、suno_prompt_package.docx、suno_selection_report.docx 和 MP3。",
            "读取群消息权限：用于 fetch-lyrics-review 拉取制作人在群里的审核回复。已确认缺少该权限时，飞书会返回 need scope: im:message.group_msg。",
            "实时消息还需要事件订阅：进入“事件与回调”，选择“使用长连接接收事件”，添加“接收消息 v2.0”，事件类型为 im.message.receive_v1。",
            "事件配置保存后必须进入“版本管理与发布”创建并发布新版本。只有读取群消息权限、但没有订阅 im.message.receive_v1 时，程序能主动查询消息，却收不到实时推送。",
            "权限开通后必须进入“版本管理与发布”，创建新版本并发布。只保存权限但不发布，tenant_access_token 不会拥有新权限。",
        ],
    ),
    (
        "6. 获取群聊 chat_id",
        [
            "目标群聊 ID 通常是 oc_ 开头的字符串。",
            "可以在飞书群设置或群信息页查看群 ID；如果界面没有显示，可在开放平台 API 调试台中通过群列表或消息上下文查询。",
            "确认机器人已经在这个群里。机器人不在群里时，即使 chat_id 正确，也可能无法发送、上传或读取消息。",
        ],
    ),
    (
        "7. 设置环境变量",
        [
            "推荐把密钥写入系统环境变量，不要把 App Secret 明文写进 config.yaml、README 或聊天记录。",
            '$env:FEISHU_APP_ID="cli_xxx"',
            '$env:FEISHU_APP_SECRET="你的 App Secret"',
            '$env:FEISHU_CHAT_ID="oc_xxx"',
            '[Environment]::SetEnvironmentVariable("FEISHU_APP_ID", $env:FEISHU_APP_ID, "User")',
            '[Environment]::SetEnvironmentVariable("FEISHU_APP_SECRET", $env:FEISHU_APP_SECRET, "User")',
            '[Environment]::SetEnvironmentVariable("FEISHU_CHAT_ID", $env:FEISHU_CHAT_ID, "User")',
        ],
    ),
    (
        "8. 启用项目配置",
        [
            "在 config.yaml 中启用 feishu.open_api.enabled，并继续从环境变量读取密钥：",
            '"feishu": {',
            '  "webhook_url": "",',
            '  "secret": "",',
            '  "file_public_base_url": "",',
            '  "open_api": {',
            '    "enabled": true,',
            '    "base_url": "https://open.feishu.cn/open-apis",',
            '    "app_id": "${FEISHU_APP_ID}",',
            '    "app_secret": "${FEISHU_APP_SECRET}",',
            '    "receive_id_type": "chat_id",',
            '    "receive_id": "${FEISHU_CHAT_ID}",',
            '    "file_type": "stream"',
            "  },",
            '  "event_listener": {',
            '    "enabled": true,',
            '    "auto_start": true,',
            '    "mode": "long_connection"',
            "  }",
            "}",
        ],
    ),
    (
        "9. 验证发送",
        [
            "发送歌词审核稿：",
            "& $py -m ai_music_workflow send-lyrics-review douluo_ten_rounds",
            "成功时，飞书群会收到一条审核文字消息和一个 Word 文件 lyrics_candidates.docx。",
            "发送 Suno 制作包审核：",
            "& $py -m ai_music_workflow send-suno-review douluo_ten_rounds",
            "发送成品筛选报告与 MP3：",
            "& $py -m ai_music_workflow rank-suno douluo_ten_rounds",
        ],
    ),
    (
        "10. 启动项目时自动监听飞书回复",
        [
            "推荐使用飞书长连接监听。它不需要公网回调 URL，程序启动后会主动保持一条连接，收到飞书群消息就实时推进流程。",
            "在飞书开放平台“事件与回调”中，订阅方式必须选择“使用长连接接收事件”，并添加事件“接收消息 v2.0（im.message.receive_v1）”，然后发布应用新版本。",
            "先安装飞书长连接 SDK：",
            "& $py -m pip install lark-oapi",
            "然后启动项目：",
            "& $py -m ai_music_workflow start-project douluo_ten_rounds",
            "当 feishu.event_listener.enabled 和 auto_start 都为 true 时，start-project 会自动启动监听。",
            "监听只会在项目处于等待人工审核阶段时处理飞书回复；收到“通过、同意、继续”等确认并进入下一步后，不会继续读取当前审核阶段的消息。",
            "长连接监听需要这个窗口或进程保持运行。关掉窗口后不会继续接收飞书事件；如需长期无人值守，可以把启动命令放进 Windows 启动项或任务计划程序。",
        ],
    ),
    (
        "11. 验证读取审核回复",
        [
            "制作人在飞书群里回复审核意见后，运行：",
            "& $py -m ai_music_workflow fetch-lyrics-review douluo_ten_rounds --limit 10",
            "如果能返回最近群消息，说明读取审核回复已接通。",
            "如果暂时没有安装长连接 SDK，可用下面命令手动同步作为兜底：",
            "& $py -m ai_music_workflow sync-feishu-review douluo_ten_rounds --limit 20",
            "第一次同步会记录当前群消息位置作为基线；之后只处理新的人工回复，避免重复执行旧审核意见。",
            "当项目已经收到“通过”并进入下一步时，sync-feishu-review 只检查本地项目状态，不会继续请求飞书消息接口；直到下一次进入等待人工审核阶段才会重新读取飞书。",
            "如果返回 need scope: im:message.group_msg，说明应用缺少读取群消息权限。回到权限管理开通该权限，发布新版本，并等待管理员审核通过后再试。",
        ],
    ),
    (
        "12. 常见问题",
        [
            "能发送但收不到回复：应用缺少读取群消息权限，重点检查 im:message.group_msg。",
            "权限已经开通但仍报缺权限：通常是没有发布新版本，或发布后还没通过企业管理员审核。",
            "消息发送成功但文件没有发送：检查上传文件/素材权限，以及机器人是否在目标群里。",
            "chat_id 不正确：目标群 ID 应为 oc_ 开头；不要填 message_id、thread_id 或网页链接。",
            "启动项目后没有实时收到消息：检查 lark-oapi 是否安装，确认 start-project 窗口仍在运行，并确认事件订阅/机器人能力已启用。",
            "不要把 App Secret 写进配置文件。配置文件建议使用 ${FEISHU_APP_SECRET} 这种环境变量占位。",
        ],
    ),
    (
        "13. 当前项目已支持的飞书命令",
        [
            "send-lyrics-review：推送歌词审核文字并上传 lyrics_candidates.docx。",
            "fetch-lyrics-review：拉取飞书群最近消息，用于读取制作人的审核回复。",
            "sync-feishu-review：仅在项目等待人工审核时读取新飞书回复并自动推进，是没有长连接监听时的兜底方案。",
            "start-project：启动项目，并按配置自动启动飞书长连接监听。",
            "listen-feishu：只启动飞书长连接审核监听，收到群消息后实时推进当前等待审核的环节。",
            "send-suno-review：推送 Suno 制作包审核。",
            "rank-suno：生成筛选报告，下载 Top 3 MP3，并推送报告与音频文件。",
        ],
    ),
]


def set_style_font(style, size: float | None = None, bold: bool = False, color: tuple[int, int, int] | None = None) -> None:
    style.font.name = "Microsoft YaHei"
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    if size:
        style.font.size = Pt(size)
    style.font.bold = bold
    if color:
        style.font.color.rgb = RGBColor(*color)


def add_text_block(doc: Document, text: str) -> None:
    is_command = text.startswith("& $py") or text.startswith("$env:") or text.startswith("[Environment]") or text.startswith('"')
    paragraph = doc.add_paragraph()
    run = paragraph.add_run(text)
    run.font.name = "Consolas" if is_command else "Microsoft YaHei"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    run.font.size = Pt(9.5 if is_command else 10.5)
    if is_command:
        run.font.color.rgb = RGBColor(72, 72, 72)
    paragraph.paragraph_format.space_after = Pt(5 if is_command else 7)
    paragraph.paragraph_format.line_spacing = 1.15


def main() -> None:
    doc = Document()
    for section in doc.sections:
        section.top_margin = Pt(56)
        section.bottom_margin = Pt(56)
        section.left_margin = Pt(64)
        section.right_margin = Pt(64)

    set_style_font(doc.styles["Normal"], 10.5)
    set_style_font(doc.styles["Heading 1"], 15, True, (31, 78, 121))
    set_style_font(doc.styles["Heading 2"], 12.5, True, (31, 78, 121))

    title = doc.add_paragraph()
    title_run = title.add_run("飞书自建应用接入教程")
    title_run.font.name = "Microsoft YaHei"
    title_run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    title_run.font.size = Pt(20)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(31, 78, 121)

    subtitle = doc.add_paragraph()
    subtitle_run = subtitle.add_run("用于 AI 音乐创作工作流的审核推送、附件上传与群聊审核回复读取")
    subtitle_run.font.name = "Microsoft YaHei"
    subtitle_run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    subtitle_run.font.size = Pt(10.5)
    subtitle_run.font.color.rgb = RGBColor(80, 80, 80)
    subtitle.paragraph_format.space_after = Pt(16)

    for heading, body in SECTIONS:
        doc.add_heading(heading, level=1)
        for item in body:
            add_text_block(doc, item)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
