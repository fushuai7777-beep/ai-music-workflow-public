# AI 音乐创作助手

一个本地优先的 AI 音乐创作工作台，用来把音乐项目从需求整理推进到创作方案、歌词、Suno 制作包、Suno 出歌、听审定稿、归档复盘和制作人风格学习。

公开源码候选版为 [v0.1.1-rc1](https://github.com/fushuai7777-beep/ai-music-workflow-public/releases/tag/v0.1.1-rc1)，使用本地网页控制台。桌面安装包尚未发布。

此仓库从审核后的源码快照开始，不包含内部开发历史、项目资料和视频脚本。候选版已进行本地回归与安装验证；真实模型、Suno 和飞书接入仍需用户按自己的环境验证，不代表正式稳定版。

## 核心能力

- 项目管理：每个音乐需求生成独立项目文件夹，按阶段保存文档、音频和记录。
- 创作流程：生成创作方案、歌词候选、最终歌词和 Suno 可识别制作包。
- 审核工作台：在 App 内完成歌词审核、Suno 制作包审核、音频听审和定稿。
- Suno 自动化：连接已登录的专用 Chrome，自动填入 Description、Tags、Lyrics 并下载候选音频。
- 飞书移动入口：把审核和沟通同步到飞书，方便手机端回复意见。
- 制作人风格学习：只把明确归档并通过学习审核的项目写入长期学习资料。
- 发布安全检查：检查可分发文件中是否误含真实 Key、本机路径或本地产物。

## 快速开始

建议第一次先跑安全 mock 流程，不接真实模型、不连飞书、不打开 Suno。

```powershell
python -m pip install -r requirements.txt
python -m ai_music_workflow init-config
python -m ai_music_workflow flow-self-check
python -m ai_music_workflow serve-app
```

启动后打开：

```text
http://127.0.0.1:8765
```

也可以双击本地启动脚本：

```text
start_local_console.cmd
```

## 第一次使用顺序

1. 先运行 `flow-self-check`，确认本地流程能跑通。
2. 打开本地控制台，进入设置中心。
3. 配置模型，先接一个主力模型即可。
4. 打开 Suno 专用浏览器，登录并完成首次验证。
5. 新建一个测试项目，完成创作、听审、定稿和归档。

需要手机端审核时再配置飞书，本地控制台可以独立完成审核。制作人风格学习也为可选项，归档后由你决定是否提交学习审核。

## 常用命令

```powershell
python -m ai_music_workflow serve-app
python -m ai_music_workflow flow-self-check
python -m ai_music_workflow release-safety-check
python -m ai_music_workflow check-models
python -m ai_music_workflow test-models
python -m ai_music_workflow audio-tool-status
```

项目流程命令：

```powershell
python -m ai_music_workflow create-project demo_song --brief-file brief.txt
python -m ai_music_workflow make-strategy demo_song
python -m ai_music_workflow write-lyrics demo_song
python -m ai_music_workflow polish-lyrics demo_song
python -m ai_music_workflow make-suno-prompt demo_song
python -m ai_music_workflow generate-suno demo_song
python -m ai_music_workflow run-suno-browser demo_song --execute
python -m ai_music_workflow rank-suno demo_song
```

## 模型配置

模型 API Key 必须保存在本机环境变量或本机加密凭证文件中，不要写进文档、日志、项目产物、风格库或 GitHub 仓库。

推荐先使用 App 设置中心配置模型。也可以用命令行查看接入方法：

```powershell
python -m ai_music_workflow setup-model
python -m ai_music_workflow check-models
```

`check-models` 只检查配置是否具备，不会产生模型调用费用。

`test-models` 会真实发起短请求，可能产生 API 调用费用。

## 飞书审核

飞书是移动端审核和沟通入口，桌面 App 内审核仍可独立使用。

飞书配置需要：

- App ID
- App Secret
- Chat ID
- 机器人消息权限
- 群消息读取权限

这些信息只允许保存在本机凭证或环境变量中。详细教程见：

```text
docs/飞书自建应用接入教程.docx
```

## Suno 自动化

Suno 网页自动化依赖用户自己的浏览器登录状态。

使用前请先：

1. 打开 Suno 专用 Chrome。
2. 登录 Suno。
3. 完成首次 hCaptcha 或其他验证。
4. 停留在 Create 页面。

自动化只负责填入制作包、点击生成、等待结果和下载候选音频，不会绕过 Suno 的账号、付费或验证机制。

## 制作人风格库

制作人风格库用于沉淀已完成作品、复盘记录、音频分析和长期偏好。

默认规则：

1. 未定稿项目不会进入学习。
2. 重生成失败版本和不满意候选不会进入学习。
3. 定稿项目也需要制作人明确通过学习样本审核，才会进入长期记忆。
4. 风格库原始素材不上传 GitHub，也不随安装包打包。

## 发布安全

发布前运行：

```powershell
python -m ai_music_workflow release-safety-check
```

这会检查可分发源码、文档和封装清单，避免误带：

- 真实 API Key
- App Secret
- 资源 ID 或 Endpoint ID
- 本机绝对路径
- 本机凭证文件
- 项目产物、风格库、Chrome 缓存或运行日志

完整排除清单和发布验收步骤见 [GitHub 发布检查清单](docs/GITHUB_RELEASE_CHECKLIST.md)。

## 开发文档

继续开发前请先读 [公开开发指南](docs/DEVELOPMENT.md)。桌面封装方案见 [桌面 App 技术路线](docs/DESKTOP_APP_DECISION.md)。内部开发日志和视频拍摄脚本仅在本地保存。

## 当前限制

- 移动端第一版通过飞书实现审核和沟通，不是独立 Android/iOS App。
- Suno 自动化依赖网页结构和用户登录状态，页面变化时可能需要重新适配。
- 深度音频分析能力取决于本机是否安装相关音频工具。
- 真实模型、飞书和 Suno 都可能产生外部服务费用或受第三方平台限制。

