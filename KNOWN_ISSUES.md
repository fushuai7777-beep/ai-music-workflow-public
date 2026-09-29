# Known Issues

## 已收口：模型接入配置卡片状态显示不同步

- 记录时间：2026-06-13
- 收口时间：2026-06-15
- 原现象：控制台「模型健康」区域显示 DeepSeek、豆包可用，但「模型接入配置」卡片仍显示「未接入」。
- 当前结论：已通过统一模型状态源收口。后端以 `/api/config/model-state` 作为唯一状态源，并把「接入状态」和「健康状态」拆开：
  - 接入状态：是否已保存 API Key、模型 ID、Base URL 且可参与生成。
  - 健康状态：最近一次真实测试是否通过。
- 关键修复：
  - `/api/config/model-guides` 保持兼容，但内容从 `/api/config/model-state` 派生。
  - 设置中心和模型配置中心均读取 `/api/config/model-state`。
  - 前端更新所有 `data-model-status` 与 `data-model-health-status` 徽标，避免只更新第一个同名 DOM。
- 防回归测试：
  - `tests.test_workflow.WorkflowTest.test_app_server_setup_status_model_guides_match_active_models`
  - `tests.test_workflow.WorkflowTest.test_app_server_model_state_keeps_connection_and_health_separate`
- 若用户浏览器仍显示「未接入」：
  - 先确认页面是否已经重新加载到最新版本。
  - 打开模型配置中心，检查接口返回中的 `connection_label`。
  - 如果接口为「已接入」但 DOM 仍显示「未接入」，优先排查前端渲染、旧页面缓存或多个控制台进程。
