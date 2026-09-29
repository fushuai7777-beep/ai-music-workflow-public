# 桌面 App 技术选型与正式打包决策

更新时间：2026-06-14

## 结论

正式桌面 App 采用：

**Tauri 桌面外壳 + PyInstaller Python 后端 sidecar + 本地 FastAPI 控制台**

当前本机双击启动器继续保留，用作开发期和内部测试期的过渡方案。本机凭证加密和本地 API 随机访问令牌均已完成第一版，Tauri 最小外壳结构已建立在 `desktop_app_shell/`，后续随真实 App 打包继续验证。

## 为什么这样选

本项目的核心已经是 Python 工作流：

- `workflow.py` 管理创作、歌词、Suno 制作包、出歌、听审、归档。
- `app_server.py` 提供本地 FastAPI 控制台。
- 前端暂时是单文件 HTML/CSS/JS。
- Suno 自动化、音频分析、Word 文档、飞书、备份迁移都已经围绕 Python 能力建设。

所以正式 App 不应重写业务逻辑，也不应把 Python 工作流迁到 Node 或 Rust。更稳的方式是让桌面外壳只负责窗口、启动、关闭、托盘、升级和权限边界，业务仍由本地 Python 后端处理。

## 方案对比

| 方案 | 适合度 | 优点 | 主要问题 | 决策 |
| --- | --- | --- | --- | --- |
| Tauri + PyInstaller sidecar | 高 | 轻量、原生窗口、可用系统 WebView、支持外部二进制 sidecar、权限模型更细 | 需要 Rust/Tauri 构建链，sidecar 打包要规范 | 正式路线 |
| Electron + PyInstaller sidecar | 中 | Web 技术成熟，开发快，生态大 | 安装包和内存占用更大，Chromium + Node 暴露面更大 | 备选兜底 |
| PyInstaller 单独打包 | 中低 | 最贴近现有 Python，最快做出 exe | 没有真正桌面外壳，仍要打开浏览器或自带简陋 UI；产品感弱 | 只作为后端 sidecar |
| 原生 Windows WebView2/.NET | 中 | Windows 体验好，体积可控 | 当前项目不是 .NET 技术栈，迁移成本高，跨平台差 | 暂不采用 |

## 推荐架构

```text
AI Music Workflow App
├─ Tauri shell
│  ├─ 原生窗口
│  ├─ 托盘/退出/重启
│  ├─ 启动 Python sidecar
│  ├─ 健康检查
│  └─ 加载 http://127.0.0.1:<local_port>/?token=<runtime_token>
│
├─ Python sidecar
│  ├─ PyInstaller one-folder/one-file 后端包
│  ├─ python -m ai_music_workflow serve-app
│  ├─ 只监听 127.0.0.1
│  └─ 退出 App 时关闭后端进程
│
└─ Local-only data
   ├─ projects/
   ├─ producer_style_library/
   ├─ encrypted credentials
   ├─ backups/
   └─ chrome_suno_profile/
```

## 分阶段实施

### 阶段 0：继续保留当前本机启动器

用途：开发、调试、内部测试。

状态：已完成。

保留原因：它不引入新构建链，方便快速验证控制台和主流程。

### 阶段 1：安全底座

外部试用前必须完成：

1. 本机凭证加密。已完成第一版：Windows DPAPI current-user scope + local-machine fallback，保存到 `.ai_music_workflow.secrets.enc.json`。
2. 本地 API 随机访问令牌。已完成第一版：每次服务启动生成运行态 token，除 `/api/health` 外的 `/api/...` 接口都要求携带 `X-AI-Music-Token`。
3. 启动器和控制台隐藏真实密钥，不在页面、日志、文档、manifest、备份包中展示。

### 阶段 2：PyInstaller 后端包

目标：把 Python 后端打成可被 Tauri 启动的本地二进制。

建议先用 one-folder 模式，因为它更容易调试缺失依赖和资源文件。one-file 模式等稳定后再评估。

必须包含：

- `ai_music_workflow/`
- `requirements.txt` 对应依赖
- 控制台静态 HTML
- 文档生成、音频分析、Suno 自动化需要的运行依赖

必须排除：

- `.ai_music_workflow.secrets.json`
- `config.yaml`
- `projects/`
- `producer_style_library/`
- `backups/`
- `desktop_launcher/`
- `chrome_suno_profile/`
- `.chrome-suno-automation-profile/`
- `.app_deps/`
- `.git`
- 日志和临时目录

### 阶段 3：Tauri 外壳

目标：让用户双击一个真正 App，进入本地控制台窗口。

当前状态：已建立 `desktop_app_shell/` 最小结构，用于后续 Tauri 原型开发；当前阶段不自动安装 Rust、Node 或 Tauri 依赖，也不把 Python 后端打成 sidecar。

Tauri 负责：

- 启动 Python sidecar。
- 监听健康检查结果。
- 打开本地控制台窗口。
- 关闭 App 时停止 sidecar。
- 未来支持托盘、重启、更新和安装包签名。

前端第一版不重写，仍加载现有控制台页面。等产品交互稳定后，再考虑把前端拆成独立静态资源或现代前端工程。

### 阶段 4：发布与商业化

发布前：

- 运行 `release-safety-check` 做发布前安全扫描；正式安装包生成后再接入安装包目录扫描。
- 检查没有真实 Key、本机路径、项目产物、风格库素材和缓存。
- Windows 代码签名。

商业化前：

- 账号许可证。
- 设备绑定。
- 远程停用泄露授权。
- 离线宽限期。

## 打包前硬性门槛

正式生成可发给别人试用的 App 前，必须满足：

- 全量测试通过。
- `flow-self-check` 通过。
- `desktop-app-check` 为 ready。
- `release-safety-check` 通过。
- 本机凭证加密已完成。
- 本地 API token 已完成。
- 安装包不包含真实 API Key、App Secret、资源 ID、Endpoint ID。
- 安装包不包含 `projects/`、`producer_style_library/`、`backups/` 和 Chrome/Suno 缓存。

## 回退策略

如果 Tauri 原型遇到构建链或 sidecar 问题：

1. 保留当前本机启动器继续迭代主流程。
2. 先使用 PyInstaller one-folder 后端包验证依赖完整性。
3. 如 Tauri 阻塞超过一个开发周期，再启用 Electron + PyInstaller sidecar 作为兜底。

## 参考来源

- Tauri 官方文档：`https://v2.tauri.app/start/`
- Tauri sidecar 官方文档：`https://v2.tauri.app/develop/sidecar/`
- Electron 官方文档：`https://www.electronjs.org/docs/latest/`
- PyInstaller 官方文档：`https://pyinstaller.org/en/stable/operating-mode.html`
