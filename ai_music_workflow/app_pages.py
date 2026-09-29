from __future__ import annotations

_MODEL_CONFIG_HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <link rel="icon" href="/assets/brand/favicon-32.png" type="image/png" sizes="32x32" />
  <link rel="icon" href="/assets/brand/favicon.ico" sizes="any" />
  <link rel="apple-touch-icon" href="/assets/brand/icon-256.png" />
  <meta name="ai-music-model-config-version" content="app-ui-v1-20260614" />
  <title>模型配置中心</title>
  <style>
    :root {
      --bg: #eef2ef;
      --panel: #fbfcf8;
      --ink: #1d2523;
      --muted: #65706c;
      --line: #d5ddd8;
      --green: #1f7a55;
      --yellow: #ad7416;
      --red: #b43b35;
      --gray: #7a7f7a;
      --shadow: 0 16px 45px rgba(30, 47, 42, .12);
      --shadow-panel: 0 18px 42px rgba(30, 47, 42, .11);
      --shadow-card: 0 7px 18px rgba(30, 47, 42, .07);
      --shadow-button: 0 5px 14px rgba(30, 47, 42, .08);
      --focus-ring: 0 0 0 3px rgba(31,122,85,.16);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: linear-gradient(180deg, #f7f9f6 0%, #e7ece8 100%);
      color: var(--ink);
      font: 14px/1.45 "Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", sans-serif;
    }
    body.formal-ui-polish { letter-spacing: 0; }
    button, input { font: inherit; }
    .page { width: min(1180px, calc(100vw - 32px)); margin: 0 auto; padding: 20px 0 34px; }
    .topbar { display: grid; grid-template-columns: 1fr auto; gap: 14px; align-items: start; margin-bottom: 14px; }
    h1 { margin: 0 0 5px; font-size: 24px; letter-spacing: 0; }
    h2 { margin: 0 0 10px; font-size: 16px; }
    h3 { margin: 12px 0 8px; font-size: 14px; }
    .muted { color: var(--muted); font-size: 12px; }
    .panel { background: rgba(251,252,248,.94); border: 1px solid var(--line); box-shadow: var(--shadow-panel); padding: 14px; border-radius: 8px; }
    .layout { display: grid; grid-template-columns: 1fr 330px; gap: 14px; align-items: start; }
    .toolbar, .actions { display: flex; gap: 8px; flex-wrap: wrap; }
    .toolbar { margin-top: 10px; }
    .btn { border: 1px solid #b9ad99; background: #fff8eb; color: var(--ink); padding: 8px 10px; border-radius: 7px; cursor: pointer; min-height: 36px; box-shadow: 0 1px 2px rgba(30,47,42,.04); transition: border-color .16s ease, background .16s ease, box-shadow .16s ease, transform .16s ease; }
    .btn:hover { border-color: #8f7e62; background: #fff2d8; box-shadow: var(--shadow-button); transform: translateY(-1px); }
    .btn:focus-visible, input:focus-visible { outline: none; border-color: rgba(31,122,85,.45); box-shadow: var(--focus-ring); }
    .btn.primary { background: #213f36; color: #fffaf0; border-color: #213f36; }
    .btn.danger { border-color: rgba(180,59,53,.45); color: var(--red); }
    .status { display: inline-flex; align-items: center; gap: 6px; padding: 3px 8px; border-radius: 999px; border: 1px solid var(--line); font-size: 12px; }
    .status.ready { color: var(--green); border-color: rgba(31,122,85,.35); background: rgba(31,122,85,.08); }
    .status.waiting { color: var(--yellow); border-color: rgba(173,116,22,.35); background: rgba(173,116,22,.09); }
    .status.blocked { color: var(--red); border-color: rgba(180,59,53,.35); background: rgba(180,59,53,.09); }
    .status.idle { color: var(--gray); }
    .metric-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 10px; }
    .metric { border: 1px solid var(--line); background: rgba(255,250,240,.7); padding: 10px; border-radius: 8px; }
    .metric strong { display: block; font-size: 20px; margin-top: 4px; }
    .health-list { display: grid; gap: 7px; }
    .health-row { display: grid; grid-template-columns: 78px 72px 1fr; gap: 8px; align-items: start; padding: 7px 0; border-bottom: 1px solid rgba(217,208,191,.55); }
    .health-row:last-child { border-bottom: 0; }
    .health-detail { color: var(--muted); font-size: 12px; overflow-wrap: anywhere; }
    .model-config-toolbar { display: grid; grid-template-columns: minmax(220px, 1fr) auto auto; gap: 8px; align-items: center; margin: 12px 0; }
    .model-search-input { min-height: 36px; }
    .model-filter-segment, .model-bulk-actions { display: flex; flex-wrap: wrap; gap: 6px; }
    .model-group-section { border: 1px solid rgba(213,221,216,.78); border-radius: 8px; background: rgba(255,255,255,.5); margin-top: 10px; overflow: hidden; }
    .model-group-head { width: 100%; border: 0; background: rgba(31,122,85,.06); color: var(--ink); padding: 10px 12px; display: flex; justify-content: space-between; gap: 10px; align-items: center; text-align: left; cursor: pointer; }
    .model-group-head > span:first-child { display: grid; gap: 2px; min-width: 0; }
    .model-group-body { padding: 0 10px 10px; }
    .model-group-section.collapsed .model-group-head { background: rgba(255,250,240,.72); }
    .model-group-empty { padding: 12px; }
    .model-config-grid { display: grid; grid-template-columns: repeat(2, minmax(260px, 1fr)); gap: 10px; margin-top: 10px; }
    .model-card { border: 1px solid rgba(217,208,191,.72); background: rgba(255,253,248,.76); border-radius: 8px; padding: 10px; display: grid; gap: 8px; }
    .model-card-head { display: flex; justify-content: space-between; gap: 10px; align-items: start; }
    .model-card summary { cursor: pointer; font-weight: 800; }
    .model-form { display: grid; gap: 8px; margin-top: 8px; }
    .model-state-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
    .model-state-item { border: 1px solid rgba(213,221,216,.78); background: rgba(255,255,255,.52); border-radius: 8px; padding: 8px; display: grid; gap: 5px; min-width: 0; }
    .model-state-item strong { display: flex; flex-wrap: wrap; gap: 5px; align-items: center; min-width: 0; }
    .model-state-item small { color: var(--muted); font-size: 12px; line-height: 1.35; overflow-wrap: anywhere; }
    .model-setup-guide { border: 1px solid rgba(31,122,85,.18); background: rgba(31,122,85,.045); border-radius: 8px; padding: 10px; display: grid; gap: 9px; }
    .model-guide-head { display: flex; justify-content: space-between; gap: 10px; align-items: baseline; flex-wrap: wrap; }
    .model-guide-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
    .model-guide-item { border: 1px solid rgba(213,221,216,.82); background: rgba(255,253,248,.76); border-radius: 8px; padding: 8px; min-width: 0; }
    .model-guide-item p { margin: 4px 0 0; font-size: 12px; color: #3c4b47; overflow-wrap: anywhere; }
    .model-guide-errors summary { cursor: pointer; font-weight: 800; font-size: 12px; }
    .model-guide-errors ul { margin: 6px 0 0; padding-left: 18px; color: #3c4b47; font-size: 12px; }
    .model-form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
    .model-steps { margin: 0; padding-left: 18px; color: #3c4b47; font-size: 12px; }
    .field { margin-bottom: 10px; }
    .field label { display: block; margin-bottom: 4px; color: var(--muted); font-size: 12px; }
    input { width: 100%; border: 1px solid var(--line); background: #fffdf8; color: var(--ink); border-radius: 7px; padding: 9px; outline: none; }
    .model-operation-panel { display: grid; gap: 10px; }
    .model-output-summary { border: 1px solid rgba(217,208,191,.72); background: rgba(255,255,255,.66); border-radius: 8px; padding: 10px; display: grid; gap: 5px; }
    .model-output-summary strong { overflow-wrap: anywhere; }
    .model-output-summary.ready { border-color: rgba(31,122,85,.42); background: rgba(31,122,85,.07); }
    .model-output-summary.waiting { border-color: rgba(173,116,22,.42); background: rgba(173,116,22,.08); }
    .model-output-summary.blocked { border-color: rgba(180,59,53,.42); background: rgba(180,59,53,.08); }
    .model-output-details { border-top: 1px solid rgba(217,208,191,.72); padding-top: 8px; }
    .model-output-details summary { cursor: pointer; color: var(--muted); font-size: 12px; font-weight: 700; }
    .model-output-details pre { margin-bottom: 0; max-height: 260px; }
    pre { white-space: pre-wrap; word-break: break-word; background: #27251f; color: #f8edd8; border-radius: 8px; padding: 12px; max-height: 360px; overflow: auto; }
    .side-stack { display: grid; gap: 12px; }
    .path { overflow-wrap: anywhere; color: #32413d; font-size: 12px; }
    .help-wrap { display: inline-flex; align-items: center; gap: 4px; position: relative; }
    .help-icon { width: 19px; height: 19px; border-radius: 999px; border: 1px solid rgba(101,112,108,.45); background: #fffdf8; color: #3c4b47; display: inline-grid; place-items: center; font-size: 12px; font-weight: 800; cursor: help; padding: 0; line-height: 1; }
    .help-pop { display: none; position: absolute; z-index: 20; left: 0; top: calc(100% + 7px); width: min(320px, 78vw); border: 1px solid rgba(126,112,86,.38); background: #fffdf8; color: var(--ink); box-shadow: 0 14px 30px rgba(30,47,42,.18); border-radius: 8px; padding: 9px 10px; font-size: 12px; font-weight: 400; text-align: left; white-space: normal; overflow-wrap: anywhere; }
    .help-icon:hover + .help-pop, .help-icon:focus + .help-pop { display: block; }
    @media (max-width: 900px) { .topbar, .layout, .model-config-toolbar, .model-config-grid, .model-state-grid, .model-guide-grid, .model-form-row, .metric-grid { grid-template-columns: 1fr; } }
  </style>
</head>
<body class="formal-ui-polish ui-density-refined">
  <div class="page">
    <div class="topbar">
      <div>
        <h1>模型配置中心</h1>
        <div class="muted">集中管理 GPT、DeepSeek、豆包、Grok 和自定义 OpenAI 兼容模型。API Key 只保存在加密本机凭证文件，不会上传、不会写入生成文档，也不会随未来 App/安装包一起打包。</div>
        <div class="toolbar">
          <button class="btn" onclick="window.location.href=settingsBackToConsoleUrl()">返回创作控制台</button>
          <button class="btn primary" onclick="refreshModelCenter()">刷新状态</button>
          <button class="btn danger" onclick="testModels()">测试全部可用模型</button>
        </div>
      </div>
      <div class="panel">
        <div class="muted">页面版本</div>
        <strong>app-ui-v1-20260614</strong>
        <div class="muted" id="lastRefresh">等待读取</div>
      </div>
    </div>
    <div class="layout">
      <main class="panel">
        <div class="metric-grid">
          <div class="metric"><div class="muted">已接入</div><strong id="activeMetric">-</strong></div>
          <div class="metric"><div class="muted">测试通过</div><strong id="healthyMetric">-</strong></div>
          <div class="metric"><div class="muted">配置项</div><strong id="providerMetric">-</strong></div>
        </div>
        <section id="modelCards"><div class="muted">正在读取模型配置...</div></section>
      </main>
      <aside class="side-stack">
        <section class="panel">
          <h2>模型健康</h2>
          <div class="muted">这里显示的是缓存记录和上次测试时间；需要确认当前可用时，请在模型卡片里点击“一键重新检测”。</div>
          <div id="modelHealth">正在读取...</div>
        </section>
        <section class="panel">
          <h2>本机保存位置</h2>
          <div class="muted">模型 ID 和开关保存在项目配置；API Key 保存在加密本机凭证文件。</div>
          <div class="path" id="configPath"></div>
          <div class="path" id="secretsPath"></div>
        </section>
        <section class="panel model-operation-panel">
          <h2>操作结果</h2>
          <div id="configOutputSummary" class="model-output-summary idle">
            <strong>等待操作</strong>
            <div class="muted">保存、刷新或测试模型后，这里只显示可读摘要。</div>
          </div>
          <details class="model-output-details">
            <summary>查看技术详情</summary>
            <pre id="configOutput">等待操作</pre>
          </details>
        </section>
      </aside>
    </div>
  </div>
  <script>
    function settingsReturnProjectName() {
      const params = new URLSearchParams(window.location.search);
      return (params.get("project") || params.get("returnProject") || "").trim();
    }
    function settingsReturnViewName() {
      const params = new URLSearchParams(window.location.search);
      const view = (params.get("returnView") || params.get("view") || "settings").trim();
      return ["review", "suno", "final", "assistant", "records", "settings"].includes(view) ? view : "settings";
    }
    function settingsBackToConsoleUrl() {
      const url = new URL("/", window.location.origin);
      url.searchParams.set("v", `model-config-center-back-${Date.now()}`);
      const project = settingsReturnProjectName();
      if (project) url.searchParams.set("project", project);
      const returnView = settingsReturnViewName();
      if (returnView && returnView !== "home") url.searchParams.set("view", returnView);
      return `${url.pathname}${url.search}`;
    }
    let modelStatusRows = [];
    let modelGuides = null;
    let activeModelConfigFilter = "all";
    function setModelOperationOutput({title="等待操作", detail="还没有执行操作。", next="", tone="idle", technical=null}={}) {
      const summary = document.getElementById("configOutputSummary");
      if (summary) {
        summary.className = `model-output-summary ${tone || "idle"}`;
        summary.innerHTML = `<strong>${esc(title)}</strong><div class="muted">${esc(detail)}</div>${next ? `<div class="muted"><strong>下一步：</strong>${esc(next)}</div>` : ""}`;
      }
      if (technical !== null) {
        document.getElementById("configOutput").textContent = modelOperationText(technical) || "";
      }
    }
    async function api(path, options={}) {
      try {
        const method = String(options.method || "GET").toUpperCase();
        const requestPath = method === "GET" ? `${path}${path.includes("?") ? "&" : "?"}_=${Date.now()}` : path;
        const headers = {"Content-Type": "application/json", "X-AI-Music-Token": window.AI_MUSIC_API_TOKEN || "", ...(options.headers || {})};
        const res = await fetch(requestPath, {...options, headers, cache: "no-store"});
        if (!res.ok) throw new Error((await res.text()).slice(0, 500));
        return await res.json();
      } catch (err) {
        setModelOperationOutput({
          title: "操作失败",
          detail: err.message || String(err),
          next: "检查当前模型配置和网络后重试。",
          tone: "blocked",
          technical: `操作失败：${err.message || err}`
        });
        throw err;
      }
    }
    function modelOperationText(value) {
      if (value === null || value === undefined) return "";
      if (typeof value === "string") return value;
      if (value instanceof Error) return value.message || String(value);
      try { return JSON.stringify(value, null, 2); } catch (_) { return String(value); }
    }
    function classifyModelOperationIssue(value) {
      const text = modelOperationText(value).toLowerCase();
      const match = words => words.some(word => text.includes(word));
      const rules = [
        {title:"额度或限流问题", words:["quota", "billing", "insufficient", "balance", "payment", "rate limit", "too many requests", "429", "余额", "额度", "欠费", "限流"], detail:"账号余额、API 计费或请求频率可能不满足本次调用。", next:"到模型服务商控制台检查 API 额度、计费状态和限流规则；确认后再点击“测试该模型”。"},
        {title:"Key 问题", words:["api key", "apikey", "unauthorized", "authentication", "invalid key", "incorrect api key", "permission denied", "401", "403", "鉴权", "认证", "无权限", "密钥"], detail:"API Key 可能为空、填错、过期，或没有当前模型权限。", next:"重新复制 API Key，确认它保存到本机凭证文件，并在服务商后台确认该 Key 有调用权限。"},
        {title:"模型 ID / Endpoint ID 问题", words:["model", "endpoint", "deployment", "not found", "does not exist", "resource not found", "ep-", "404", "模型", "接入点"], detail:"模型 ID、Endpoint ID 或火山方舟推理接入点可能和当前服务商不匹配。", next:"回到模型卡片，按配置向导核对模型 ID。豆包请填写推理接入点 ID，不要填写资源 ID。"},
        {title:"Base URL 问题", words:["base url", "invalid url", "unsupported protocol", "404 not found", "chat/completions", "api/v3", "api.x.ai", "api.openai.com", "url"], detail:"接口地址可能缺少 /chat/completions、地区不对，或复制了网页控制台地址。", next:"按该模型卡片里的默认 Base URL 重新填写；OpenAI 兼容接口通常需要指向 chat/completions 路径。"},
        {title:"网络问题", words:["10060", "timeout", "timed out", "connection", "dns", "proxy", "network", "refused", "unreachable", "ssl", "certificate", "连接", "超时", "代理", "网络"], detail:"本机到模型服务商的连接没有成功建立，可能是网络、代理或证书问题。", next:"确认电脑网络和代理设置可访问该服务商，再重新测试；如果服务商在海外，优先检查代理连通性。"}
      ];
      return rules.find(rule => match(rule.words)) || {
        title:"未知配置问题",
        detail:"这次失败没有命中常见分类，需要查看技术详情里的原始错误。",
        next:"把技术详情中的错误文本和服务商名称对应起来，先核对 Key、模型 ID、Base URL，再重试。"
      };
    }
    function explainModelOperationResult(source, providerName="", mode="test") {
      const issue = classifyModelOperationIssue(source);
      const target = providerName ? `“${providerName}”` : "当前模型";
      return {
        status: mode === "save" ? "保存失败原因" : "测试失败原因",
        recent: `${target} 可能是${issue.title}。${issue.detail}`,
        next: issue.next,
        tone: "blocked",
        technical: source
      };
    }
    function modelJobHasFailure(job) {
      const text = modelOperationText(job);
      return job?.status === "failed"
        || /"ok"\s*:\s*false/i.test(text)
        || /"status"\s*:\s*"failed"/i.test(text)
        || /"error"\s*:\s*"[^"]+/i.test(text)
        || /"error_type"\s*:\s*"[^"]+/i.test(text);
    }
    function writeModelOperationFeedback(feedback) {
      const technical = modelOperationText(feedback.technical);
      setModelOperationOutput({
        title: feedback.status,
        detail: feedback.recent,
        next: feedback.next,
        tone: feedback.tone || "blocked",
        technical: `${feedback.status}\n${feedback.recent}\n下一步：${feedback.next}${technical ? "\n\n技术详情：\n" + technical : ""}`
      });
    }
    function applyModelJobFeedback(job, providerName="") {
      if (modelJobHasFailure(job)) {
        writeModelOperationFeedback(explainModelOperationResult(job, providerName, "test"));
        return;
      }
      setModelOperationOutput({
        title: "模型测试完成",
        detail: `本次实时测试：${providerName ? providerName + " " : ""}没有发现失败项。`,
        next: "可回到创作流程继续生成方案、歌词或 Suno 制作包。",
        tone: "ready",
        technical: `模型测试完成\n本次实时测试：${providerName ? providerName + " " : ""}没有发现失败项。\n\n${modelOperationText(job)}`
      });
    }
    function explainModelSaveError(err, providerName="") {
      writeModelOperationFeedback(explainModelOperationResult(err, providerName, "save"));
    }
    function esc(value) { return String(value ?? "").replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch])); }
    function modelDomId(name) { return String(name || "").replace(/[^a-zA-Z0-9_]/g, "_"); }
    function setModelFilter(filter) {
      activeModelConfigFilter = filter || "all";
      document.querySelectorAll("[data-model-filter]").forEach(btn => {
        btn.classList.toggle("primary", btn.dataset.modelFilter === activeModelConfigFilter);
      });
      applyModelConfigFilter();
    }
    function applyModelConfigFilter() {
      const query = (document.getElementById("modelConfigSearch")?.value || "").trim().toLowerCase();
      let visibleCount = 0;
      document.querySelectorAll(".model-card").forEach(card => {
        const group = card.dataset.modelGroup || "";
        const searchText = card.dataset.searchText || "";
        const filterOk = activeModelConfigFilter === "all" || group === activeModelConfigFilter;
        const queryOk = !query || searchText.includes(query);
        const visible = filterOk && queryOk;
        card.hidden = !visible;
        if (visible) visibleCount += 1;
      });
      syncModelGroupVisibility();
      const empty = document.getElementById("modelConfigNoResults");
      if (empty) empty.hidden = visibleCount > 0;
    }
    function syncModelGroupVisibility() {
      document.querySelectorAll(".model-group-section").forEach(section => {
        const count = Array.from(section.querySelectorAll(".model-card")).filter(card => !card.hidden).length;
        const counter = section.querySelector("[data-model-group-count]");
        if (counter) counter.textContent = `${count} 项`;
        section.hidden = count === 0;
      });
    }
    function toggleModelGroup(group) {
      const section = document.querySelector(`[data-model-group-section="${group}"]`);
      if (!section) return;
      const body = section.querySelector(".model-group-body");
      const collapsed = section.classList.toggle("collapsed");
      if (body) body.hidden = collapsed;
    }
    function collapseAllModelCards() {
      document.querySelectorAll(".model-card").forEach(card => card.open = false);
    }
    function expandReadyModelCards() {
      document.querySelectorAll('.model-card[data-model-group="ready"]').forEach(card => {
        card.hidden = false;
        card.open = true;
      });
      setModelFilter("ready");
    }
    function renderModelHealth(health) {
      const names = Object.keys(health || {}).sort();
      if (!names.length) return `<div class="muted">还没有真实测试记录。点击“测试该模型”或“测试全部可用模型”后会显示结果。</div>`;
      return `<div class="health-list">${names.map(name => {
        const item = health[name] || {};
        const ok = Boolean(item.ok);
        const detail = ok ? `${item.elapsed_sec ? item.elapsed_sec + "s · " : ""}${item.preview || ""}` : `${item.error_type || "Error"} · ${item.error || ""}`;
        const tested = item.tested_at ? `上次测试：${item.tested_at}` : "还没有真实测试记录";
        return `<div class="health-row"><strong>${esc(name)}</strong><span class="status ${ok ? "ready" : "blocked"}">${ok ? "可用" : "失败"}</span><div class="health-detail"><strong>缓存记录</strong><br>${esc(tested)}<br>${esc(detail)}</div></div>`;
      }).join("")}</div>`;
    }
    function applyModelStatusBadges() {
      (modelGuides?.providers || []).forEach(item => {
        Array.from(document.querySelectorAll("[data-model-status]"))
          .filter(node => node.dataset.modelStatus === (item.name || ""))
          .forEach(badge => {
            badge.className = `status ${item.connection_class || item.status_class || "idle"}`;
            badge.textContent = item.connection_label || item.status_text || "未接入";
          });
        Array.from(document.querySelectorAll("[data-model-health-status]"))
          .filter(node => node.dataset.modelHealthStatus === (item.name || ""))
          .forEach(badge => {
            badge.className = `status ${item.health_class || "idle"}`;
            badge.textContent = item.health_label || "待配置";
          });
      });
    }
    function renderBackendModelConfigHtml() {
      if (!modelGuides) return `<div class="muted">正在读取模型配置...</div>`;
      return modelGuides.html || "<div class='muted'>暂无模型配置项。请刷新模型状态后重试。</div>";
    }
    async function refreshModelCenter() {
      setModelOperationOutput({
        title: "正在同步模型配置",
        detail: "正在读取模型列表、接入状态和健康记录。",
        next: "同步完成后可继续保存或测试模型。",
        tone: "waiting",
        technical: "正在读取模型配置..."
      });
      modelStatusRows = await api("/api/config/models");
      modelGuides = await api("/api/config/model-state");
      const providers = modelGuides.providers || [];
      document.getElementById("modelCards").innerHTML = renderBackendModelConfigHtml();
      document.getElementById("activeMetric").textContent = providers.filter(x => x.active).length;
      document.getElementById("healthyMetric").textContent = providers.filter(x => x.healthy).length;
      document.getElementById("providerMetric").textContent = providers.length;
      document.getElementById("modelHealth").innerHTML = renderModelHealth((modelGuides.health && modelGuides.health.providers) || {});
      document.getElementById("configPath").textContent = `config.yaml：${modelGuides.config_path || ""}`;
      const secretState = (modelGuides.secrets_status && modelGuides.secrets_status.status) || "missing";
      document.getElementById("secretsPath").textContent = `本机凭证：${secretState} · ${modelGuides.secrets_path || ""}`;
      document.getElementById("lastRefresh").textContent = `最后刷新：${new Date().toLocaleString()}`;
      setModelOperationOutput({
        title: "模型配置已同步",
        detail: `已读取 ${providers.length} 个模型配置，其中 ${providers.filter(x => x.active).length} 个已接入。`,
        next: "需要确认当前可用时，请点击具体模型卡片里的测试按钮。",
        tone: "ready",
        technical: {models: modelStatusRows, providers, config_path: modelGuides.config_path, secrets_path: modelGuides.secrets_path, secrets_status: modelGuides.secrets_status}
      });
      applyModelStatusBadges();
      setModelFilter(activeModelConfigFilter);
    }
    async function saveModelConfig(name) {
      const safe = modelDomId(name);
      const payload = {
        model: document.getElementById(`model_${safe}_model`)?.value || "",
        base_url: document.getElementById(`model_${safe}_base_url`)?.value || "",
        api_key: document.getElementById(`model_${safe}_api_key`)?.value || "",
        api_key_env: document.getElementById(`model_${safe}_api_key_env`)?.value || "",
        enabled: true
      };
      try {
        setModelOperationOutput({title:`正在保存 ${name} 配置`, detail:"配置会写入本机项目配置和本机凭证文件。", next:"保存完成后会自动刷新模型状态。", tone:"waiting", technical:`正在保存 ${name} 配置...`});
        const data = await api(`/api/config/models/${encodeURIComponent(name)}`, {method:"POST", body: JSON.stringify(payload)});
        setModelOperationOutput({title:`${name} 配置已保存`, detail:"已写入本机配置；页面会重新同步状态。", next:"同步后可点击测试该模型确认真实接通。", tone:"ready", technical:data});
        await refreshModelCenter();
      } catch (err) {
        explainModelSaveError(err, name);
      }
    }
    async function saveCustomModelConfig() {
      const name = (document.getElementById("custom_model_name")?.value || "").trim();
      if (!name) return alert("请先填写模型名称");
      const payload = {
        name,
        model: document.getElementById("custom_model_model")?.value || "",
        base_url: document.getElementById("custom_model_base_url")?.value || "",
        api_key: document.getElementById("custom_model_api_key")?.value || "",
        api_key_env: document.getElementById("custom_model_api_key_env")?.value || "",
        enabled: true
      };
      try {
        setModelOperationOutput({title:`正在添加自定义模型 ${name}`, detail:"自定义模型会按 OpenAI 兼容接口保存到本机配置。", next:"添加完成后会自动刷新模型列表。", tone:"waiting", technical:`正在添加自定义模型 ${name}...`});
        const data = await api(`/api/config/models/${encodeURIComponent(name)}`, {method:"POST", body: JSON.stringify(payload)});
        setModelOperationOutput({title:`自定义模型 ${name} 已添加`, detail:"已写入本机配置；页面会重新同步状态。", next:"同步后可点击测试该模型确认真实接通。", tone:"ready", technical:data});
        await refreshModelCenter();
      } catch (err) {
        explainModelSaveError(err, name);
      }
    }
    async function watchJob(id, onComplete=null, providerName="") {
      const timer = setInterval(async () => {
        const job = await api(`/api/jobs/${id}`);
        setModelOperationOutput({
          title: "模型测试进行中",
          detail: `后台任务状态：${job.status || "running"}。`,
          next: "测试完成后这里会显示是否通过；完整响应可展开技术详情。",
          tone: "waiting",
          technical: job
        });
        if (job.status === "completed" || job.status === "failed") {
          clearInterval(timer);
          if (onComplete) await onComplete(job);
          applyModelJobFeedback(job, providerName);
        }
      }, 900);
    }
    async function testSingleModel(name) {
      if (!confirm(`将对 ${name} 发起一次真实 API 测试请求，可能产生少量费用。继续吗？`)) return;
      const job = await api("/api/config/models/test", {method:"POST", body: JSON.stringify({providers:[name]})});
      watchJob(job.job_id, async () => refreshModelCenter(), name);
    }
    async function testModels() {
      if (!confirm("将对当前可用模型发起真实 API 测试请求，可能产生少量费用。继续吗？")) return;
      const job = await api("/api/config/models/test", {method:"POST", body:"{}"});
      watchJob(job.job_id, async () => refreshModelCenter());
    }
    refreshModelCenter();
  </script>
</body>
</html>"""

_SETTINGS_HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <link rel="icon" href="/assets/brand/favicon-32.png" type="image/png" sizes="32x32" />
  <link rel="icon" href="/assets/brand/favicon.ico" sizes="any" />
  <link rel="apple-touch-icon" href="/assets/brand/icon-256.png" />
  <meta name="ai-music-settings-version" content="app-ui-v1-20260615" />
  <title>设置中心</title>
  <style>
    :root {
      --bg: #eef2ef;
      --panel: #fffdf8;
      --ink: #1d2523;
      --muted: #65706c;
      --line: #d5ddd8;
      --green: #1f7a55;
      --yellow: #ad7416;
      --red: #b43b35;
      --gray: #7a7f7a;
      --shadow: 0 14px 38px rgba(30, 47, 42, .12);
      --shadow-panel: 0 18px 42px rgba(30, 47, 42, .10);
      --shadow-card: 0 7px 18px rgba(30, 47, 42, .07);
      --shadow-button: 0 5px 14px rgba(30, 47, 42, .08);
      --focus-ring: 0 0 0 3px rgba(31,122,85,.16);
    }
    * { box-sizing: border-box; }
    html { min-height: 100%; overflow-y: scroll; }
    body {
      min-height: 100vh;
      margin: 0;
      background: linear-gradient(180deg, #f7f9f6 0%, var(--bg) 100%);
      color: var(--ink);
      font: 14px/1.48 "Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", sans-serif;
      overflow-y: visible;
    }
    body.formal-ui-polish { letter-spacing: 0; }
    button, input, textarea { font: inherit; }
    .page { width: min(1160px, calc(100vw - 32px)); margin: 0 auto; padding: 20px 0 34px; }
    .settings-app-shell { display: grid; gap: 14px; }
    .topbar, .settings-command-bar { display: grid; grid-template-columns: 1fr minmax(220px, 280px); gap: 14px; align-items: stretch; margin-bottom: 0; }
    h1 { margin: 0 0 5px; font-size: 24px; letter-spacing: 0; }
    h2 { margin: 0 0 8px; font-size: 18px; }
    h3 { margin: 14px 0 8px; font-size: 14px; }
    .muted { color: var(--muted); font-size: 12px; }
    .panel { background: rgba(255,253,248,.96); border: 1px solid var(--line); border-radius: 8px; box-shadow: var(--shadow-panel); padding: 14px; min-width: 0; }
    .settings-page-lead { background: rgba(255,253,248,.82); border: 1px solid rgba(213,221,216,.82); border-radius: 8px; padding: 14px; }
    .settings-page-badge { display: grid; gap: 4px; align-content: start; }
    .settings-sync-pill { justify-self: start; border: 1px solid rgba(217,208,191,.76); border-radius: 999px; padding: 4px 9px; font-size: 12px; font-weight: 800; background: rgba(255,255,255,.66); color: var(--muted); }
    .settings-sync-pill.syncing { border-color: rgba(173,116,22,.42); background: rgba(173,116,22,.08); color: var(--yellow); }
    .settings-sync-pill.ready { border-color: rgba(31,122,85,.38); background: rgba(31,122,85,.08); color: var(--green); }
    .settings-sync-pill.blocked { border-color: rgba(180,59,53,.42); background: rgba(180,59,53,.08); color: var(--red); }
    .layout, .settings-workspace { display: grid; grid-template-columns: 260px minmax(0, 1fr); gap: 14px; align-items: start; }
    .settings-sidebar { position: sticky; top: 14px; display: grid; gap: 12px; align-self: start; }
    .settings-sidebar-panel { display: block; }
    .settings-mobile-collapsible-nav { display: none; }
    .settings-sidebar-summary { cursor: pointer; font-weight: 800; font-size: 16px; list-style: none; }
    .settings-sidebar-summary::-webkit-details-marker { display: none; }
    .settings-sidebar-note { border-left: 3px solid rgba(31,122,85,.35); background: rgba(31,122,85,.06); padding: 8px 9px; border-radius: 6px; }
    .settings-nav { display: grid; gap: 8px; }
    .nav-card { border: 1px solid rgba(217,208,191,.8); background: rgba(255,255,255,.7); border-radius: 8px; padding: 10px; text-align: left; cursor: pointer; display: grid; gap: 5px; color: var(--ink); }
    .nav-card.active { border-color: rgba(31,122,85,.55); background: rgba(31,122,85,.08); }
    .nav-card.active::before { content: ""; width: 28px; height: 3px; border-radius: 99px; background: var(--green); }
    .nav-card strong { font-size: 14px; }
    .nav-card-meta { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
    .nav-card .status { box-shadow: none; }
    .settings-content { grid-template-columns: minmax(0, 1fr) 310px; }
    .settings-inspector { position: sticky; top: 14px; align-self: start; }
    .settings-feedback { display: grid; gap: 10px; }
    .feedback-card { border: 1px solid rgba(217,208,191,.72); background: rgba(255,255,255,.66); border-radius: 8px; padding: 10px; min-width: 0; }
    .feedback-card strong { display: block; margin-top: 3px; overflow-wrap: anywhere; }
    .feedback-card.current { border-color: rgba(31,122,85,.28); background: rgba(31,122,85,.06); }
    .feedback-card.current.ready { border-color: rgba(31,122,85,.45); }
    .feedback-card.current.waiting { border-color: rgba(173,116,22,.42); background: rgba(173,116,22,.08); }
    .feedback-card.current.blocked { border-color: rgba(180,59,53,.42); background: rgba(180,59,53,.08); }
    .technical-details { border-top: 1px solid rgba(217,208,191,.72); padding-top: 8px; }
    .technical-details summary { cursor: pointer; color: var(--muted); font-size: 12px; }
    .technical-details pre { margin-bottom: 0; max-height: 260px; }
    .settings-shortcut-rail { display: flex; gap: 8px; overflow-x: auto; padding: 2px 0 8px; scrollbar-width: thin; align-items: center; }
    .settings-shortcut-label { color: var(--muted); font-size: 12px; font-weight: 800; white-space: nowrap; }
    .settings-tab { border: 1px solid rgba(217,208,191,.82); background: rgba(255,253,248,.84); color: var(--ink); border-radius: 999px; padding: 7px 10px; white-space: nowrap; cursor: pointer; }
    .settings-tab.active { background: #213f36; border-color: #213f36; color: #fffaf0; }
    .settings-section-hero { border: 1px solid rgba(213,221,216,.86); background: linear-gradient(135deg, rgba(31,122,85,.08), rgba(255,248,235,.88)); border-radius: 8px; padding: 14px; display: flex; justify-content: space-between; gap: 14px; align-items: start; margin-bottom: 12px; }
    .settings-section-hero > div { min-width: 0; }
    .settings-section-kicker { color: var(--green); font-size: 12px; font-weight: 800; margin-bottom: 4px; }
    .settings-section-body { display: grid; gap: 12px; }
    .settings-module-card { border: 1px solid rgba(217,208,191,.72); background: rgba(255,255,255,.58); border-radius: 8px; padding: 12px; min-width: 0; }
    .settings-status-summary { border: 1px solid rgba(213,221,216,.82); background: rgba(255,253,248,.7); border-radius: 8px; padding: 12px; display: grid; gap: 10px; }
    .settings-loading-card { border: 1px dashed rgba(173,116,22,.36); background: rgba(173,116,22,.06); border-radius: 8px; padding: 12px; display: grid; gap: 4px; }
    .summary-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 150px), 1fr)); gap: 8px; }
    .summary-item { border: 1px solid rgba(217,208,191,.7); background: rgba(255,255,255,.68); border-radius: 8px; padding: 10px; min-width: 0; }
    .summary-item strong { display: block; margin-top: 3px; overflow-wrap: anywhere; }
    .settings-diagnostic-details { border-top: 1px solid rgba(217,208,191,.72); padding-top: 8px; }
    .settings-diagnostic-details summary { cursor: pointer; color: var(--muted); font-size: 12px; font-weight: 700; }
    .settings-diagnostic-details pre { margin-bottom: 0; max-height: 260px; }
    .selected-project-qa-card { border: 1px solid rgba(31,122,85,.18); background: rgba(245,250,246,.72); border-radius: 8px; padding: 12px; display: grid; gap: 10px; }
    .selected-project-qa-card .field { margin-bottom: 0; }
    .selected-project-qa-grid { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 8px; align-items: end; }
    .selected-project-qa-actions { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    .audio-tool-details { border: 1px solid rgba(213,221,216,.82); background: rgba(255,253,248,.72); border-radius: 8px; padding: 12px; display: grid; gap: 12px; }
    .audio-tool-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 210px), 1fr)); gap: 8px; }
    .audio-tool-tier { border: 1px solid rgba(217,208,191,.72); background: rgba(255,255,255,.62); border-radius: 8px; padding: 10px; display: grid; gap: 7px; min-width: 0; }
    .audio-tool-tier-head { display: flex; justify-content: space-between; gap: 8px; align-items: start; }
    .audio-tool-tier ul { margin: 0; padding-left: 18px; color: #3c4b47; font-size: 12px; }
    .audio-install-plan { border: 1px solid rgba(31,122,85,.18); background: rgba(31,122,85,.045); border-radius: 8px; padding: 10px; display: grid; gap: 8px; }
    .install-command { font-family: Consolas, "Courier New", monospace; background: #27251f; color: #f8edd8; border-radius: 8px; padding: 9px 10px; overflow-wrap: anywhere; }
    .settings-action-stack { display: grid; gap: 8px; align-items: start; }
    .settings-primary-action { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    .settings-primary-action .btn { min-width: min(100%, 180px); justify-content: center; }
    .settings-secondary-actions { border: 1px solid rgba(217,208,191,.68); background: rgba(255,255,255,.5); border-radius: 8px; padding: 8px 10px; }
    .settings-secondary-actions summary { cursor: pointer; color: var(--muted); font-size: 12px; font-weight: 700; }
    .settings-secondary-actions .actions { margin-top: 8px; }
    .feishu-usage-guide { border: 1px solid rgba(31,122,85,.2); background: rgba(255,253,248,.76); border-radius: 8px; padding: 12px; display: grid; gap: 10px; }
    .feishu-usage-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 210px), 1fr)); gap: 8px; }
    .feishu-usage-item { border: 1px solid rgba(217,208,191,.72); background: rgba(255,255,255,.66); border-radius: 8px; padding: 10px; display: grid; gap: 6px; min-width: 0; }
    .feishu-usage-item code { display: block; font-family: Consolas, "Courier New", monospace; font-size: 12px; line-height: 1.45; background: rgba(33,63,54,.08); color: var(--ink); border-radius: 6px; padding: 7px; overflow-wrap: anywhere; white-space: normal; }
    .feishu-usage-note { border-left: 3px solid rgba(173,116,22,.4); background: rgba(173,116,22,.08); border-radius: 6px; padding: 8px 10px; color: #3c4b47; }
    .feishu-listener-health { border: 1px solid rgba(31,122,85,.2); background: rgba(255,253,248,.76); border-radius: 8px; padding: 12px; display: grid; gap: 10px; margin-bottom: 10px; }
    .feishu-health-head { display: flex; justify-content: space-between; align-items: start; gap: 10px; flex-wrap: wrap; }
    .feishu-health-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 150px), 1fr)); gap: 8px; }
    .feishu-health-item { border: 1px solid rgba(217,208,191,.72); background: rgba(255,255,255,.66); border-radius: 8px; padding: 9px; min-width: 0; }
    .feishu-health-item strong { display: block; margin-top: 3px; overflow-wrap: anywhere; }
    .btn { border: 1px solid #b9ad99; background: #fff8eb; color: var(--ink); padding: 8px 10px; border-radius: 7px; cursor: pointer; min-height: 36px; box-shadow: 0 1px 2px rgba(30,47,42,.04); transition: border-color .16s ease, background .16s ease, box-shadow .16s ease, transform .16s ease; }
    .btn:hover { border-color: #8f7e62; background: #fff2d8; box-shadow: var(--shadow-button); transform: translateY(-1px); }
    .btn:focus-visible, input:focus-visible, textarea:focus-visible, select:focus-visible { outline: none; border-color: rgba(31,122,85,.45); box-shadow: var(--focus-ring); }
    .btn.primary { background: #213f36; border-color: #213f36; color: #fffaf0; }
    .btn.danger { color: var(--red); border-color: rgba(180,59,53,.45); }
    .actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
    .status { display: inline-flex; align-items: center; gap: 6px; padding: 3px 8px; border-radius: 999px; border: 1px solid var(--line); font-size: 12px; white-space: normal; }
    .status.ready { color: var(--green); border-color: rgba(31,122,85,.35); background: rgba(31,122,85,.08); }
    .status.waiting { color: var(--yellow); border-color: rgba(173,116,22,.35); background: rgba(173,116,22,.09); }
    .status.blocked { color: var(--red); border-color: rgba(180,59,53,.35); background: rgba(180,59,53,.09); }
    .status.idle { color: var(--gray); }
    .metric-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 140px), 1fr)); gap: 8px; margin: 10px 0; }
    .metric { border: 1px solid rgba(217,208,191,.78); background: rgba(255,255,255,.66); border-radius: 8px; padding: 10px; min-width: 0; }
    .metric strong { display: block; font-size: 18px; margin-top: 3px; overflow-wrap: anywhere; }
    .guide { border-left: 3px solid rgba(31,122,85,.35); background: rgba(31,122,85,.06); padding: 9px 10px; border-radius: 6px; margin: 10px 0; }
    .health-list { display: grid; gap: 7px; }
    .health-row { display: grid; grid-template-columns: 78px 72px 1fr; gap: 8px; align-items: start; padding: 7px 0; border-bottom: 1px solid rgba(217,208,191,.55); }
    .health-row:last-child { border-bottom: 0; }
    .health-detail { color: var(--muted); font-size: 12px; overflow-wrap: anywhere; }
    .model-section-grid { display: grid; grid-template-columns: 1fr; gap: 12px; align-items: start; }
    .model-config-toolbar { display: grid; grid-template-columns: minmax(220px, 1fr) auto auto; gap: 8px; align-items: center; margin: 12px 0; }
    .model-search-input { min-height: 36px; }
    .model-filter-segment, .model-bulk-actions { display: flex; flex-wrap: wrap; gap: 6px; }
    .model-group-section { border: 1px solid rgba(213,221,216,.78); border-radius: 8px; background: rgba(255,255,255,.5); margin-top: 10px; overflow: hidden; }
    .model-group-head { width: 100%; border: 0; background: rgba(31,122,85,.06); color: var(--ink); padding: 10px 12px; display: flex; justify-content: space-between; gap: 10px; align-items: center; text-align: left; cursor: pointer; }
    .model-group-head > span:first-child { display: grid; gap: 2px; min-width: 0; }
    .model-group-body { padding: 0 10px 10px; }
    .model-group-section.collapsed .model-group-head { background: rgba(255,250,240,.72); }
    .model-group-empty { padding: 12px; }
    .model-config-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr)); gap: 10px; margin-top: 10px; }
    .model-card { border: 1px solid rgba(217,208,191,.72); background: rgba(255,253,248,.76); border-radius: 8px; padding: 10px; display: grid; gap: 8px; }
    .model-card-head { display: flex; justify-content: space-between; gap: 10px; align-items: start; flex-wrap: wrap; min-width: 0; }
    .model-card-head > span { min-width: 0; overflow-wrap: anywhere; }
    .model-card-head .help-wrap { flex-wrap: wrap; justify-content: flex-end; min-width: 0; }
    .model-card-head .status { max-width: 120px; overflow-wrap: anywhere; }
    .model-card summary { cursor: pointer; font-weight: 800; }
    .model-form { display: grid; gap: 8px; margin-top: 8px; }
    .model-state-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
    .model-state-item { border: 1px solid rgba(213,221,216,.78); background: rgba(255,255,255,.52); border-radius: 8px; padding: 8px; display: grid; gap: 5px; min-width: 0; }
    .model-state-item strong { display: flex; flex-wrap: wrap; gap: 5px; align-items: center; min-width: 0; }
    .model-state-item small { color: var(--muted); font-size: 12px; line-height: 1.35; overflow-wrap: anywhere; }
    .model-setup-guide { border: 1px solid rgba(31,122,85,.18); background: rgba(31,122,85,.045); border-radius: 8px; padding: 10px; display: grid; gap: 9px; }
    .model-guide-head { display: flex; justify-content: space-between; gap: 10px; align-items: baseline; flex-wrap: wrap; }
    .model-guide-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
    .model-guide-item { border: 1px solid rgba(213,221,216,.82); background: rgba(255,253,248,.76); border-radius: 8px; padding: 8px; min-width: 0; }
    .model-guide-item p { margin: 4px 0 0; font-size: 12px; color: #3c4b47; overflow-wrap: anywhere; }
    .model-guide-errors summary { cursor: pointer; font-weight: 800; font-size: 12px; }
    .model-guide-errors ul { margin: 6px 0 0; padding-left: 18px; color: #3c4b47; font-size: 12px; }
    .model-form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
    .model-steps { margin: 0; padding-left: 18px; color: #3c4b47; font-size: 12px; }
    .field { margin-bottom: 10px; }
    .field label { display: block; margin-bottom: 4px; color: var(--muted); font-size: 12px; }
    input, textarea { width: 100%; border: 1px solid var(--line); background: #fffdf8; color: var(--ink); border-radius: 7px; padding: 9px; outline: none; min-width: 0; }
    textarea { min-height: 96px; resize: vertical; }
    .library-path-manager { border: 1px solid rgba(213,221,216,.82); background: rgba(255,253,248,.72); border-radius: 8px; padding: 12px; display: grid; gap: 10px; }
    .library-path-grid { display: grid; grid-template-columns: minmax(0, 1fr); gap: 10px; }
    .library-path-list { display: grid; gap: 6px; }
    .library-path-row { border: 1px solid rgba(217,208,191,.72); background: rgba(255,255,255,.62); border-radius: 8px; padding: 8px; overflow-wrap: anywhere; }
    .checkbox-line { display: flex; align-items: center; gap: 8px; color: var(--muted); font-size: 12px; }
    .checkbox-line input { width: auto; min-width: 0; }
    pre { white-space: pre-wrap; word-break: break-word; background: #27251f; color: #f8edd8; border-radius: 8px; padding: 12px; max-height: 420px; overflow: auto; }
    .path { color: #32413d; overflow-wrap: anywhere; font-size: 12px; }
    .split { display: grid; grid-template-columns: 1fr 310px; gap: 14px; align-items: start; }
    .help-wrap { display: inline-flex; align-items: center; gap: 4px; position: relative; }
    .help-icon { width: 19px; height: 19px; border-radius: 999px; border: 1px solid rgba(101,112,108,.45); background: #fffdf8; color: #3c4b47; display: inline-grid; place-items: center; font-size: 12px; font-weight: 800; cursor: help; padding: 0; line-height: 1; }
    .help-pop { display: none; position: absolute; z-index: 20; left: 0; top: calc(100% + 7px); width: min(320px, 78vw); border: 1px solid rgba(126,112,86,.38); background: #fffdf8; color: var(--ink); box-shadow: 0 14px 30px rgba(30,47,42,.18); border-radius: 8px; padding: 9px 10px; font-size: 12px; font-weight: 400; text-align: left; white-space: normal; overflow-wrap: anywhere; }
    .help-icon:hover + .help-pop, .help-icon:focus + .help-pop { display: block; }
    @media (max-width: 900px) { .topbar, .settings-command-bar, .layout, .settings-workspace, .split, .settings-content, .model-section-grid, .model-config-toolbar, .model-config-grid, .model-state-grid, .model-guide-grid, .model-form-row, .selected-project-qa-grid { grid-template-columns: 1fr; } .page { width: min(100vw - 20px, 1160px); } .settings-sidebar, .settings-inspector { position: static; } .settings-sidebar-panel { display: none; } .settings-mobile-collapsible-nav { display: block; } .settings-shortcut-rail { flex-wrap: wrap; overflow-x: visible; } }
  </style>
</head>
<body class="formal-ui-polish ui-density-refined">
  <div class="page settings-app-shell">
    <div class="topbar settings-command-bar">
      <div class="settings-page-lead">
        <h1>设置中心</h1>
        <div class="muted">设置拆成独立页面，避免所有配置堆在一个区域里。API Key、App Secret、资源 ID 和 Endpoint ID 只保存在本机凭证或环境变量，不会显示 API Key、不会上传，也不会进入项目产物、风格库、备份包或安装包。</div>
        <div class="actions">
          <button class="btn" onclick="window.location.href=settingsBackToConsoleUrl()">返回创作控制台</button>
          <button class="btn primary" onclick="loadSettingsStatus(true)">刷新设置状态</button>
        </div>
      </div>
      <div class="panel settings-page-badge">
        <div class="muted">当前模块</div>
        <strong id="currentSectionName">读取中</strong>
        <span id="settingsSyncPill" class="settings-sync-pill syncing">正在同步</span>
        <div class="muted" id="lastRefresh">页面已打开，正在同步状态</div>
      </div>
    </div>
    <div id="settingsShortcutRail" class="settings-shortcut-rail" aria-label="常用设置"></div>
    <div class="settings-section-markers" hidden>
      <span data-settings-section="appearance"></span>
      <span data-settings-section="models"></span>
      <span data-settings-section="feishu"></span>
      <span data-settings-section="suno"></span>
      <span data-settings-section="audio"></span>
      <span data-settings-section="library"></span>
      <span data-settings-section="backup"></span>
      <span data-settings-section="desktop"></span>
      <span data-settings-section="maintenance"></span>
    </div>
    <div class="layout settings-workspace">
      <aside class="panel settings-sidebar">
        <div id="settingsSidebarPanel" class="settings-sidebar-panel settings-desktop-primary-nav">
          <h2>设置模块</h2>
          <div class="muted settings-sidebar-note">桌面端以这里为主导航；顶部只保留常用快捷入口。</div>
          <div id="settingsNav" class="settings-nav"></div>
        </div>
        <details class="settings-mobile-collapsible-nav">
          <summary id="settingsSidebarSummary" class="settings-sidebar-summary">设置模块</summary>
          <div class="muted settings-sidebar-note">移动端从这里展开全部设置模块。</div>
          <div id="settingsMobileNav" class="settings-nav"></div>
        </details>
      </aside>
      <main class="split settings-content">
        <section class="panel" id="settingsMain">
          <div class="settings-loading-card">
            <strong>正在准备设置模块</strong>
            <div class="muted">页面主体会先显示，状态同步完成后自动补齐配置、健康记录和可执行操作。</div>
          </div>
        </section>
        <aside class="panel settings-inspector">
          <h2>操作反馈与下一步</h2>
          <div id="settingsFeedback" class="settings-feedback">
            <div class="feedback-card current idle" id="settingsFeedbackTone">
              <div class="muted">当前状态</div>
              <strong id="settingsFeedbackStatus">等待操作</strong>
            </div>
            <div class="feedback-card">
              <div class="muted">最近操作</div>
              <strong id="settingsFeedbackRecent">还没有执行操作</strong>
            </div>
            <div class="feedback-card">
              <div class="muted">建议下一步</div>
              <strong id="settingsFeedbackNext">选择一个设置模块，或点击当前模块的主按钮。</strong>
            </div>
            <details class="technical-details">
              <summary>查看技术详情</summary>
              <pre id="settingsOutput">等待操作</pre>
            </details>
          </div>
        </aside>
      </main>
    </div>
  </div>
  <script>
    let settingsStatus = null;
    let activeSettingsSection = "models";
    let modelStatusRows = [];
    let modelGuides = null;
    let activeModelConfigFilter = "all";
    const settingsSections = [
      {key:"appearance", title:"外观", path:"/settings/appearance", detail:"选择控制台主题颜色，只保存在当前浏览器本机。"},
      {key:"models", title:"模型", path:"/settings/models", detail:"接入 GPT、DeepSeek、豆包、Grok 或自定义 OpenAI 兼容模型。"},
      {key:"feishu", title:"飞书", path:"/settings/feishu", detail:"配置外部审核提醒；App 内审核不依赖飞书。"},
      {key:"suno", title:"Suno", path:"/settings/suno", detail:"打开专用 Chrome，完成登录和首次验证后执行网页自动化。"},
      {key:"audio", title:"音频工具", path:"/settings/audio", detail:"检查本地音频读取、风格分析和可选深度分轨能力。"},
      {key:"library", title:"制作人风格与学习库", path:"/settings/library", detail:"管理素材库、音频分析和学习画像。"},
      {key:"backup", title:"本地备份与迁移", path:"/settings/backup", detail:"生成迁移包；迁移包不包含任何本机凭证。"},
      {key:"desktop", title:"桌面 App", path:"/settings/desktop", detail:"检查封装准备、清单和本机启动器。"},
      {key:"maintenance", title:"维护与诊断", path:"/settings/maintenance", detail:"运行截图巡检和发布前安全检查。"}
    ];
    const settingsShortcutKeys = ["models", "suno", "library", "maintenance"];
    function settingsReturnProjectName() {
      const params = new URLSearchParams(window.location.search);
      return (params.get("project") || params.get("returnProject") || "").trim();
    }
    function settingsReturnViewName() {
      const params = new URLSearchParams(window.location.search);
      const view = (params.get("returnView") || params.get("view") || "settings").trim();
      return ["review", "suno", "final", "assistant", "records", "settings"].includes(view) ? view : "settings";
    }
    function settingsBackToConsoleUrl() {
      const url = new URL("/", window.location.origin);
      url.searchParams.set("v", `settings-back-${Date.now()}`);
      const project = settingsReturnProjectName();
      if (project) url.searchParams.set("project", project);
      const returnView = settingsReturnViewName();
      if (returnView && returnView !== "home") url.searchParams.set("view", returnView);
      return `${url.pathname}${url.search}`;
    }
    function settingsSectionUrl(path) {
      const url = new URL(path, window.location.origin);
      url.searchParams.set("v", "settings-pages-20260615");
      url.searchParams.set("t", Date.now());
      const project = settingsReturnProjectName();
      if (project) url.searchParams.set("returnProject", project);
      const returnView = settingsReturnViewName();
      if (returnView) url.searchParams.set("returnView", returnView);
      return `${url.pathname}${url.search}`;
    }
    function esc(value) { return String(value ?? "").replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch])); }
    async function api(path, options={}) {
      const method = String(options.method || "GET").toUpperCase();
      const requestPath = method === "GET" ? `${path}${path.includes("?") ? "&" : "?"}_=${Date.now()}` : path;
      const headers = {"Content-Type": "application/json", "X-AI-Music-Token": window.AI_MUSIC_API_TOKEN || "", ...(options.headers || {})};
      const res = await fetch(requestPath, {...options, headers, cache:"no-store"});
      if (!res.ok) throw new Error((await res.text()).slice(0, 500));
      return await res.json();
    }
    function setSettingsTechnical(value) {
      const node = document.getElementById("settingsOutput");
      if (!node) return;
      node.textContent = typeof value === "string" ? value : JSON.stringify(value, null, 2);
    }
    function setSettingsFeedback({status="等待操作", recent="还没有执行操作", next="选择一个设置模块，或点击当前模块的主按钮。", tone="idle", technical=null}={}) {
      const statusNode = document.getElementById("settingsFeedbackStatus");
      const recentNode = document.getElementById("settingsFeedbackRecent");
      const nextNode = document.getElementById("settingsFeedbackNext");
      const toneNode = document.getElementById("settingsFeedbackTone");
      if (statusNode) statusNode.textContent = status;
      if (recentNode) recentNode.textContent = recent;
      if (nextNode) nextNode.textContent = next;
      if (toneNode) toneNode.className = `feedback-card current ${tone || "idle"}`;
      if (technical !== null) setSettingsTechnical(technical);
    }
    function updateSettingsSyncState(state="syncing", detail="") {
      const pill = document.getElementById("settingsSyncPill");
      const refresh = document.getElementById("lastRefresh");
      const labels = {syncing:"正在同步", ready:"已同步", blocked:"同步失败"};
      if (pill) {
        pill.className = `settings-sync-pill ${state}`;
        pill.textContent = labels[state] || labels.syncing;
      }
      if (refresh) {
        if (detail) refresh.textContent = detail;
        else if (state === "syncing") refresh.textContent = "正在同步设置状态";
        else if (state === "ready") refresh.textContent = `最后同步：${new Date().toLocaleString()}`;
        else refresh.textContent = "同步失败，请点击刷新设置状态重试";
      }
    }
    function settingsErrorFeedback(title, err, syncBlocked=false) {
      if (syncBlocked) updateSettingsSyncState("blocked");
      setSettingsFeedback({
        status: "操作失败",
        recent: title,
        next: "先查看技术详情里的错误信息；如果是配置缺失，回到对应模块补齐后重试。",
        tone: "blocked",
        technical: `${title}：${err.message || err}`
      });
    }
    function modelOperationText(value) {
      if (value === null || value === undefined) return "";
      if (typeof value === "string") return value;
      if (value instanceof Error) return value.message || String(value);
      try { return JSON.stringify(value, null, 2); } catch (_) { return String(value); }
    }
    function classifyModelOperationIssue(value) {
      const text = modelOperationText(value).toLowerCase();
      const match = words => words.some(word => text.includes(word));
      const rules = [
        {title:"额度或限流问题", words:["quota", "billing", "insufficient", "balance", "payment", "rate limit", "too many requests", "429", "余额", "额度", "欠费", "限流"], detail:"账号余额、API 计费或请求频率可能不满足本次调用。", next:"到模型服务商控制台检查 API 额度、计费状态和限流规则；确认后再点击“测试该模型”。"},
        {title:"Key 问题", words:["api key", "apikey", "unauthorized", "authentication", "invalid key", "incorrect api key", "permission denied", "401", "403", "鉴权", "认证", "无权限", "密钥"], detail:"API Key 可能为空、填错、过期，或没有当前模型权限。", next:"重新复制 API Key，确认它保存到本机凭证文件，并在服务商后台确认该 Key 有调用权限。"},
        {title:"模型 ID / Endpoint ID 问题", words:["model", "endpoint", "deployment", "not found", "does not exist", "resource not found", "ep-", "404", "模型", "接入点"], detail:"模型 ID、Endpoint ID 或火山方舟推理接入点可能和当前服务商不匹配。", next:"回到模型卡片，按配置向导核对模型 ID。豆包请填写推理接入点 ID，不要填写资源 ID。"},
        {title:"Base URL 问题", words:["base url", "invalid url", "unsupported protocol", "404 not found", "chat/completions", "api/v3", "api.x.ai", "api.openai.com", "url"], detail:"接口地址可能缺少 /chat/completions、地区不对，或复制了网页控制台地址。", next:"按该模型卡片里的默认 Base URL 重新填写；OpenAI 兼容接口通常需要指向 chat/completions 路径。"},
        {title:"网络问题", words:["10060", "timeout", "timed out", "connection", "dns", "proxy", "network", "refused", "unreachable", "ssl", "certificate", "连接", "超时", "代理", "网络"], detail:"本机到模型服务商的连接没有成功建立，可能是网络、代理或证书问题。", next:"确认电脑网络和代理设置可访问该服务商，再重新测试；如果服务商在海外，优先检查代理连通性。"}
      ];
      return rules.find(rule => match(rule.words)) || {
        title:"未知配置问题",
        detail:"这次失败没有命中常见分类，需要查看技术详情里的原始错误。",
        next:"把技术详情中的错误文本和服务商名称对应起来，先核对 Key、模型 ID、Base URL，再重试。"
      };
    }
    function explainModelOperationResult(source, providerName="", mode="test") {
      const issue = classifyModelOperationIssue(source);
      const target = providerName ? `“${providerName}”` : "当前模型";
      return {
        status: mode === "save" ? "保存失败原因" : "测试失败原因",
        recent: `${target} 可能是${issue.title}。${issue.detail}`,
        next: issue.next,
        tone: "blocked",
        technical: source
      };
    }
    function modelJobHasFailure(job) {
      const text = modelOperationText(job);
      return job?.status === "failed"
        || /"ok"\s*:\s*false/i.test(text)
        || /"status"\s*:\s*"failed"/i.test(text)
        || /"error"\s*:\s*"[^"]+/i.test(text)
        || /"error_type"\s*:\s*"[^"]+/i.test(text);
    }
    function applyModelJobFeedback(job, providerName="") {
      if (modelJobHasFailure(job)) {
        setSettingsFeedback(explainModelOperationResult(job, providerName, "test"));
        return;
      }
      setSettingsFeedback({
        status: "模型测试完成",
        recent: `本次实时测试：${providerName ? providerName + " " : ""}没有发现失败项。`,
        next: "可回到创作流程继续生成方案、歌词或 Suno 制作包。",
        tone: "ready",
        technical: job
      });
    }
    function explainModelSaveError(err, providerName="") {
      setSettingsFeedback(explainModelOperationResult(err, providerName, "save"));
    }
    function currentSectionKey() {
      const last = window.location.pathname.split("/").filter(Boolean).pop() || "settings";
      if (last === "settings") return "models";
      if (last === "desktop_app") return "desktop";
      return last;
    }
    function normalizeSettingsSectionKey(key) {
      return settingsSections.some(item => item.key === key) ? key : "models";
    }
    function sectionStatus(section) {
      if (!settingsStatus) return {};
      const backendKey = section.key === "desktop" ? "desktop_app" : section.key;
      return (settingsStatus.sections || []).find(item => item.key === backendKey) || {};
    }
    function settingsNavMarkup() {
      return settingsSections.map(section => {
        const state = sectionStatus(section);
        const active = section.key === activeSettingsSection;
        return `<button class="nav-card ${active ? "active" : ""}" data-settings-section="${esc(section.key)}" onclick="openSettingsSection('${esc(section.key)}')">
          <span class="nav-card-meta"><strong>${esc(section.title)}</strong><span class="status ${esc(state.status || "idle")}">${esc(state.label || "待检查")}</span></span>
          <span class="muted">${esc(state.label || section.detail)}</span>
        </button>`;
      }).join("");
    }
    function renderSettingsNav() {
      const html = settingsNavMarkup();
      ["settingsNav", "settingsMobileNav"].forEach(id => {
        const box = document.getElementById(id);
        if (box) box.innerHTML = html;
      });
    }
    function renderSettingsShortcuts() {
      const box = document.getElementById("settingsShortcutRail");
      if (!box) return;
      const sections = settingsShortcutKeys
        .map(key => settingsSections.find(section => section.key === key))
        .filter(Boolean);
      box.innerHTML = `<span class="settings-shortcut-label">常用设置</span>` + sections.map(section => {
        const active = section.key === activeSettingsSection;
        return `<button class="settings-tab ${active ? "active" : ""}" data-settings-section="${esc(section.key)}" onclick="openSettingsSection('${esc(section.key)}')">${esc(section.title)}</button>`;
      }).join("");
    }
    function openSettingsSection(key) {
      const section = settingsSections.find(item => item.key === key) || settingsSections[0];
      window.location.href = settingsSectionUrl(section.path);
    }
    async function loadSettingsStatus(reveal=false) {
      try {
        updateSettingsSyncState("syncing", reveal ? "正在重新同步全部设置状态" : "正在同步设置状态");
        settingsStatus = await api("/api/setup-status");
        activeSettingsSection = normalizeSettingsSectionKey(currentSectionKey());
        renderSettingsNav();
        renderSettingsShortcuts();
        renderSettingsSection(activeSettingsSection);
        updateSettingsSyncState("ready");
        if (reveal) {
          setSettingsFeedback({
            status: "设置状态已刷新",
            recent: "已重新读取全部设置模块。",
            next: "选择一个模块继续配置；日常创作可返回创作控制台。",
            tone: "ready",
            technical: settingsStatus
          });
        }
      } catch (err) {
        settingsErrorFeedback("读取设置失败", err, true);
      }
    }
    async function loadMaintenanceReportsStatus(reveal=false) {
      try {
        const maintenance = await api("/api/settings/maintenance");
        const reports = maintenance.reports || {};
        settingsStatus = settingsStatus || {};
        settingsStatus.maintenance = maintenance;
        if (normalizeSettingsSectionKey(currentSectionKey()) === "maintenance") {
          renderSettingsNav();
          renderSettingsShortcuts();
          renderSettingsSection("maintenance");
          const refresh = document.getElementById("lastRefresh");
          if (refresh) refresh.textContent = `最后刷新：${new Date().toLocaleString()}`;
          const currentFeedback = document.getElementById("settingsFeedbackStatus")?.textContent || "";
          if (!reveal && currentFeedback.includes("正在读取设置状态")) {
            setSettingsFeedback({
              status:"维护状态已读取",
              recent: reports.latest_selected_project_layout_path ? "已找到最近一次真实项目界面巡检报告。" : "暂未找到真实项目界面巡检报告。",
              next: reports.latest_selected_project_layout_path ? "可以点击“打开最近报告”查看截图和 layout_report.md。" : "先运行一次真实项目巡检，完成后这里会出现报告入口。",
              tone: reports.latest_selected_project_layout_path ? "ready" : "waiting",
              technical: maintenance
            });
          }
        }
        if (reveal) {
          setSettingsFeedback({
            status:"维护报告已刷新",
            recent: reports.latest_selected_project_layout_path ? "已找到最近一次真实项目界面巡检报告。" : "暂未找到真实项目界面巡检报告。",
            next: reports.latest_selected_project_layout_path ? "可以点击“打开最近报告”查看截图和 layout_report.md。" : "先运行一次真实项目巡检，完成后这里会出现报告入口。",
            tone: reports.latest_selected_project_layout_path ? "ready" : "waiting",
            technical: maintenance
          });
        }
        return reports;
      } catch (err) {
        if (reveal) settingsErrorFeedback("读取维护报告失败", err);
        return null;
      }
    }
    function renderSettingsSection(key, options={}) {
      const normalizedKey = normalizeSettingsSectionKey(key);
      activeSettingsSection = normalizedKey;
      const section = settingsSections.find(item => item.key === normalizedKey) || settingsSections[0];
      const state = sectionStatus(section);
      document.getElementById("currentSectionName").textContent = section.title;
      const detail = detailsForSection(normalizedKey);
      if (normalizedKey === "models") {
        renderSettingsModelSection(section, state, detail);
        if (options.loadModel !== false) loadSettingsModelCenter(false);
        return;
      }
      document.getElementById("settingsMain").innerHTML = renderSettingsFrame(section, state, detail, `
        ${detail.metrics || ""}
        ${detail.extra || ""}
        ${renderSettingsModuleSummary(section, state, detail)}
      `);
    }
    function renderSettingsModelSection(section, state, detail) {
      document.getElementById("settingsMain").innerHTML = renderSettingsFrame(section, state, detail, `
        <div class="settings-model-page" id="modelConfigPanel">
          <div class="metric-grid">
            <div class="metric"><div class="muted">已接入</div><strong id="activeMetric">-</strong></div>
            <div class="metric"><div class="muted">测试通过</div><strong id="healthyMetric">-</strong></div>
            <div class="metric"><div class="muted">配置项</div><strong id="providerMetric">-</strong></div>
          </div>
          <div class="model-section-grid">
            <section>
              <div id="modelCards"><div class="settings-loading-card"><strong>正在同步模型配置</strong><div class="muted">稍后会显示已接入模型、待配置模型和自定义模型；不会显示或上传 API Key。</div></div></div>
            </section>
            <aside>
              <h3>模型健康</h3>
              <div class="muted">这里显示缓存记录和上次测试时间；需要确认当前可用时，请在模型卡片里点击“一键重新检测”。</div>
              <div id="modelHealth"><div class="settings-loading-card"><strong>正在读取健康记录</strong><div class="muted">读取完成后会显示缓存状态和上次测试时间。</div></div></div>
              <h3>本机保存位置</h3>
              <div class="muted">模型 ID 和开关保存在项目配置；API Key 保存在加密本机凭证文件。</div>
              <div class="path" id="configPath"></div>
              <div class="path" id="secretsPath"></div>
            </aside>
          </div>
        </div>
      `);
    }
    function renderInitialSettingsPage() {
      activeSettingsSection = normalizeSettingsSectionKey(currentSectionKey());
      const section = settingsSections.find(item => item.key === activeSettingsSection) || settingsSections[0];
      renderSettingsNav();
      renderSettingsShortcuts();
      renderSettingsSection(activeSettingsSection, {loadModel:false});
      const refreshNode = document.getElementById("lastRefresh");
      if (refreshNode) refreshNode.textContent = `正在读取${section.title}状态`;
      updateSettingsSyncState("syncing", `正在同步${section.title}状态`);
      setSettingsFeedback({
        status: "正在读取设置状态",
        recent: `已进入${section.title}设置页，页面主体已先显示。`,
        next: "状态读取完成后会自动补齐配置、健康记录和可执行操作。",
        tone: "waiting",
        technical: `正在读取${section.title}状态...`
      });
    }
    function renderSettingsFrame(section, state, detail, bodyHtml) {
      return `
        <div class="settings-section-frame" data-settings-section="${esc(section.key)}">
          <div class="settings-section-hero">
            <div>
              <div class="settings-section-kicker">设置模块</div>
              <h2>${esc(section.title)}</h2>
              <div class="muted">${esc(section.detail)}</div>
            </div>
            <span class="status ${esc(state.status || "idle")}">${esc(state.label || "待检查")}</span>
          </div>
          <div class="settings-section-body">
            <div class="guide">${detail.guide.map(line => `<div>${esc(line)}</div>`).join("")}</div>
            ${renderSettingsActions(detail.actions)}
            ${bodyHtml || ""}
          </div>
        </div>
      `;
    }
    function renderSettingsModuleSummary(section, state, detail) {
      const primaryAction = (detail.actions || []).find(action => action.primary) || (detail.actions || [])[0] || {};
      const label = state.label || "待检查";
      const statusText = state.status === "ready" ? "可继续" : state.status === "blocked" ? "需要处理" : state.status === "waiting" ? "等待处理" : "待检查";
      const next = primaryAction.label ? `建议点击“${primaryAction.label}”。` : "可先刷新设置状态。";
      const source = Array.isArray(detail.guide) && detail.guide.length ? detail.guide[0] : section.detail;
      return `<section class="settings-status-summary" aria-label="状态摘要">
        <div class="summary-grid">
          <div class="summary-item"><div class="muted">本模块状态</div><strong id="settingsSummaryLabel">${esc(label)}</strong></div>
          <div class="summary-item"><div class="muted">处理判断</div><strong>${esc(statusText)}</strong></div>
          <div class="summary-item"><div class="muted">下一步建议</div><strong id="settingsSummaryNext">${esc(next)}</strong></div>
        </div>
        <div class="guide">${esc(source)}</div>
        ${renderSettingsDiagnosticDetails(detail.raw || state || {})}
      </section>`;
    }
    function renderSettingsDiagnosticDetails(raw) {
      return `<details class="settings-diagnostic-details">
        <summary>诊断详情</summary>
        <pre>${esc(JSON.stringify(raw || {}, null, 2))}</pre>
      </details>`;
    }
    function renderSettingsActions(actions=[]) {
      const list = Array.isArray(actions) ? actions.filter(Boolean) : [];
      if (!list.length) return "";
      const primaryAction = list.find(action => action.primary) || list[0];
      const secondaryActions = list.filter(action => action !== primaryAction);
      return `<div class="settings-action-stack">
        <div class="settings-primary-action">${actionButton(primaryAction)}</div>
        ${secondaryActions.length ? `<details class="settings-secondary-actions"><summary>更多操作</summary><div class="actions">${secondaryActions.map(action => actionButton(action)).join("")}</div></details>` : ""}
      </div>`;
    }
    function actionButton(action) {
      const cls = action.primary ? "btn primary" : (action.danger ? "btn danger" : "btn");
      return `<span class="help-wrap"><button class="${cls}" onclick="runSettingsAction('${esc(action.action)}')">${esc(action.label)}</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">${esc(action.help || action.label)}</span></span>`;
    }
    function metric(label, value) {
      return `<div class="metric"><div class="muted">${esc(label)}</div><strong>${esc(value)}</strong></div>`;
    }
    function renderAudioToolDetails(audio) {
      const tiers = Array.isArray(audio.capability_tiers) ? audio.capability_tiers : [];
      const install = audio.install_plan || {};
      const toolRows = tiers.map(tier => {
        const unlocks = Array.isArray(tier.unlocks) ? tier.unlocks : [];
        const requires = Array.isArray(tier.requires) ? tier.requires.join(" + ") : "";
        return `<div class="audio-tool-tier">
          <div class="audio-tool-tier-head">
            <strong>${esc(tier.label || tier.key || "音频能力")}</strong>
            <span class="status ${tier.ready ? "ready" : "waiting"}">${tier.ready ? "可用" : "待安装"}</span>
          </div>
          <div class="muted">需要：${esc(requires || "内置能力")}</div>
          <ul>${unlocks.map(item => `<li>${esc(item)}</li>`).join("")}</ul>
        </div>`;
      }).join("");
      return `<section class="audio-tool-details">
        <div>
          <h3>音频能力等级</h3>
          <div class="muted">这里显示本机当前能分析到什么深度。先补 MP3/M4A/FLAC 读取，再按需开启旋律、情绪标签和无分轨兜底分离。</div>
        </div>
        <div class="audio-tool-grid">${toolRows || '<div class="muted">还没有读取到音频工具状态。</div>'}</div>
        <div class="audio-install-plan">
          <h3>推荐安装命令</h3>
          <div class="muted">优先安装轻量读取能力；深度包体积和安装时间更大，确认基础流程稳定后再装。</div>
          <div class="install-command">${esc(install.recommended_command || "python -m pip install librosa soundfile")}</div>
          <div class="muted">深度增强：${esc(install.deep_command || "python -m pip install basic-pitch demucs")}</div>
          <div class="muted">${esc(install.safety || "不会上传音频，不会读取或输出本机密钥。")}</div>
        </div>
      </section>`;
    }
    function renderFeishuUsageGuide() {
      return `
        <section class="feishu-usage-guide" aria-label="飞书消息格式">
          <div>
            <h3>飞书消息格式</h3>
            <div class="muted">手机上不需要打开本地控制台。按下面格式回复，App 后端监听会自动读取，并根据推送消息里的项目名归属到对应项目。</div>
          </div>
          <div class="feishu-usage-grid">
            <div class="feishu-usage-item">
              <strong>审核通过</strong>
              <code>通过，可以继续下一步</code>
              <div class="muted">用于歌词、Suno 制作包等需要确认的节点。</div>
            </div>
            <div class="feishu-usage-item">
              <strong>提交修改意见</strong>
              <code>修改意见：副歌更燃一点，加入更强战斗感</code>
              <div class="muted">多条短消息会先合并归纳，再进入处理。</div>
            </div>
            <div class="feishu-usage-item">
              <strong>听审定稿</strong>
              <code>选择 01 定稿</code>
              <div class="muted">用于音频候选听审阶段。</div>
            </div>
            <div class="feishu-usage-item">
              <strong>非审核阶段提问</strong>
              <code>项目助手：现在项目到哪一步了</code>
              <div class="muted">用这个前缀告诉系统这是给助手的项目问题，不是普通群聊。</div>
            </div>
          </div>
          <div class="feishu-usage-note">注意：不要在飞书消息里发送 API Key、App Secret、资源 ID 或 Endpoint ID。监听只处理审核和项目沟通需要的信息。</div>
        </section>
      `;
    }
    function renderFeishuListenerHealth(feishu) {
      const health = (feishu && feishu.health) || {};
      const runtime = (feishu && feishu.runtime) || {};
      const tone = health.tone || "idle";
      const label = health.label || "监听已停止";
      const summary = health.summary || "当前没有可确认正在运行的飞书监听。";
      const next = health.next_action || "点击“启动飞书监听”；如果仍失败，再检查飞书配置和网络。";
      const stateText = {
        healthy: "正常轮询中",
        network_fluctuation: "临时网络波动",
        stopped: "监听已停止",
        starting: "监听启动中",
        needs_setup: "缺少配置",
        disabled: "未启用"
      }[health.state || ""] || label;
      return `
        <section class="feishu-listener-health" aria-label="监听健康">
          <div class="feishu-health-head">
            <div>
              <h3>监听健康</h3>
              <div class="muted">区分正常轮询中、临时网络波动和监听已停止；这里只显示状态摘要，不显示 App Secret 或任何密钥。</div>
            </div>
            <span class="status ${esc(tone)}">${esc(stateText)}</span>
          </div>
          <div>${esc(summary)}</div>
          <div class="feishu-health-grid">
            <div class="feishu-health-item"><span class="muted">最近轮询</span><strong>${esc(health.last_poll_at || runtime.last_poll_at || "暂无")}</strong></div>
            <div class="feishu-health-item"><span class="muted">最近成功</span><strong>${esc(health.last_success_at || runtime.last_success_at || "暂无")}</strong></div>
            <div class="feishu-health-item"><span class="muted">最近波动</span><strong>${esc(health.last_error_at || runtime.last_error_at || "暂无")}</strong></div>
            <div class="feishu-health-item"><span class="muted">已处理消息</span><strong>${esc(health.processed_count ?? runtime.processed_count ?? 0)}</strong></div>
          </div>
          ${health.last_error_message ? `<div class="feishu-usage-note">${esc(health.last_error_message)}</div>` : ""}
          <div class="muted">下一步：${esc(next)}</div>
        </section>
      `;
    }
    function renderLibraryPathManager(library) {
      const config = (library && library.path_config) || {};
      const external = Array.isArray(config.external_paths) ? config.external_paths : [];
      const sourceRows = (library.sources || []).map(item => `
        <div class="library-path-row">
          <strong>${esc(item.role === "primary" ? "主素材库" : (item.label || "外部素材库"))}</strong>
          <div class="muted">${esc(item.exists ? "可读取" : "路径不存在")} · ${esc(item.read_only ? "只读参考" : "写入归档")}</div>
          <div class="path">${esc(item.path || "")}</div>
        </div>
      `).join("");
      const externalLines = external.map(item => {
        const prefix = item.enabled === false ? "# " : "";
        const label = item.label ? `${item.label} | ` : "";
        return `${prefix}${label}${item.path || ""}`;
      }).join("\n");
      return `
        <section class="library-path-manager">
          <div>
            <h3>素材库路径管理</h3>
            <div class="muted">主素材库用于归档和写入学习记录；外部素材库只作为历史参考读取，不会被写入。路径配置只保存在本机，不进入项目、备份包或安装包。</div>
          </div>
          <div class="library-path-grid">
            <div class="field">
              <label>主素材库路径</label>
              <input id="libraryPrimaryPathInput" value="${esc(config.primary_path || library.path || "")}" placeholder="选择或粘贴你的主素材库文件夹路径" />
            </div>
            <div class="field">
              <label>外部素材库路径（一行一个；可写：名称 | 路径；行首 # 表示暂不启用）</label>
              <textarea id="libraryExternalPathsInput" placeholder="旧项目归档 | 粘贴外部素材库文件夹路径">${esc(externalLines)}</textarea>
            </div>
          </div>
          <div class="actions">
            <span class="help-wrap"><button class="btn primary" type="button" onclick="saveLibraryPaths()">保存路径设置</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">保存主素材库和外部素材库路径。只写入本机配置文件，不会上传或进入安装包。</span></span>
            <span class="help-wrap"><button class="btn" type="button" onclick="runSettingsAction('openLibrary')">打开主素材库</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">打开当前主素材库文件夹，用于放入作品、复盘、音频和分轨。</span></span>
          </div>
          <div class="library-path-list">${sourceRows || '<div class="muted">还没有可读取的素材库路径。</div>'}</div>
        </section>
      `;
    }
    function renderDesktopWorkspaceManager(desktop) {
      const workspace = (desktop && desktop.workspace_selection) || {};
      const current = workspace.current_workspace || "";
      const selected = workspace.selected_workspace || current;
      const pointer = workspace.pointer_path || "";
      const restart = Boolean(workspace.restart_required);
      return `
        <section class="library-path-manager desktop-workspace-manager">
          <div>
            <h3>首次启动工作区</h3>
            <div class="muted">安装版 App 默认会在本机 AppData 创建空工作区。这里可以指定下次启动使用的已有工作区，或创建一个新的本地工作区。只保存本机路径，不复制 API Key、不上传、不进入安装包。</div>
          </div>
          <div class="metric-grid">
            ${metric("当前工作区", current ? "已识别" : "未知")}
            ${metric("下次启动", restart ? "待重启生效" : "当前工作区")}
            ${metric("安全边界", "只存路径")}
          </div>
          <div class="path">当前：${esc(current || "未知")}</div>
          <div class="path">指针文件：${esc(pointer || "未生成")}</div>
          <div class="field">
            <label>下次启动使用的工作区路径</label>
            <input id="desktopWorkspacePathInput" value="${esc(selected || "")}" placeholder="例如选择一个新的本地工作区文件夹路径" />
          </div>
          <label class="checkbox-line"><input id="desktopWorkspaceCreateInput" type="checkbox" /> 如果路径不存在，创建新的空工作区</label>
          <div class="actions">
            <span class="help-wrap"><button class="btn primary" type="button" onclick="saveDesktopWorkspaceSelection()">保存工作区选择</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">保存后需要关闭并重新打开桌面 App 才会切换工作区；当前页面不会立即改变。</span></span>
            <span class="help-wrap"><button class="btn" type="button" onclick="runDesktopWorkspaceSmokeCheck()">运行启动诊断</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">检查当前桌面 App 后端是否健康，并确认启动工作区来源：默认 AppData、已保存工作区或环境覆盖。</span></span>
          </div>
        </section>
      `;
    }
    function detailsForSection(key) {
      const data = settingsStatus || {};
      if (key === "appearance") {
        return {
          guide: ["外观设置只影响当前浏览器中的本地控制台，不写入项目、不进入备份或安装包。", "选择主题后会立即生效；如果换浏览器或换机器，需要重新选择。"],
          metrics: `<div class="metric-grid">${metric("保存位置", "浏览器本机")}${metric("项目影响", "无")}${metric("敏感信息", "无")}</div>`,
          actions: [
            {label:"松绿", action:"themeStudioGreen", primary:true, help:"默认工作台主题。"},
            {label:"墨蓝", action:"themeStudioBlue", help:"冷静审稿主题。"},
            {label:"暖纸", action:"themeWarmPaper", help:"柔和长写作主题。"},
            {label:"夜间", action:"themeNightDesk", help:"低亮度主题。"}
          ],
          raw: {storage: "localStorage.ai_music_workflow_theme"}
        };
      }
      if (key === "models") {
        const models = data.models || {};
        return {
          guide: ["这里直接配置 GPT、DeepSeek、豆包、Grok 和自定义 OpenAI 兼容模型，不会离开设置中心。", "真实模型测试只会在你明确点击测试按钮后触发，可能产生少量 API 调用。", "API Key 只进入本机凭证，不会显示 API Key 或写入生成文件。"],
          actions: [
            {label:"刷新模型状态", action:"refreshModels", primary:true, help:"重新读取模型配置、接入状态和健康记录。"},
            {label:"测试全部可用模型", action:"testAllModels", danger:true, help:"对当前 active 模型发起极短真实请求，可能产生少量 API 调用。"}
          ],
          raw: models
        };
      }
      if (key === "feishu") {
        const feishu = data.feishu || {};
        const missingLabels = feishu.missing_labels || feishu.missing || [];
        return {
          guide: ["飞书是移动端审核与沟通入口；手机上可回复审核意见、听审选择和项目问题。", "飞书监听会在 App 后端运行，并默认随 App 启动；按钮只作为自动启动失败时的备用方案。监听会按推送消息里的项目名自动识别项目，不再绑死单个项目。", "非审核阶段想询问进度或补充意见，请在飞书里写：项目助手：现在项目到哪一步了。需要准备 App ID、App Secret 和 Chat ID，并保存在本机凭证或环境变量；不要把 App Secret 写进项目文档、生成文件、风格库或安装包。"],
          metrics: `<div class="metric-grid">${metric("监听健康", feishu.health?.label || feishu.status_text || (feishu.ready ? "可启动" : "未完成"))}${metric("监听开关", feishu.enabled ? "已启用" : "未启用")}${metric("缺失项", missingLabels.length)}${metric("最近轮询", feishu.health?.last_poll_at || feishu.runtime?.last_poll_at || "暂无")}</div>`,
          extra: renderFeishuListenerHealth(feishu) + renderFeishuUsageGuide(),
          actions: [
            {label:"启动飞书监听", action:"startFeishuListener", primary:true, help:"备用按钮。自动启动失败时可手动启动 App 后端飞书监听；监听会自动读取飞书审核/沟通回复，并按推送消息里的项目名归属到对应项目。"},
            {label:"检查飞书连接", action:"checkFeishuConnection", help:"检查 App ID、App Secret、Chat ID、长连接 SDK 和最近事件，不会发送消息。"},
            {label:"刷新状态", action:"refreshStatus", help:"重新读取飞书配置状态。"}
          ],
          raw: feishu
        };
      }
      if (key === "suno") {
        const suno = data.suno || {};
        return {
          guide: ["只有进入出歌环节前才需要打开 Suno 专用浏览器。", "点击按钮会打开带 remote-debugging-port=9222 的 Chrome；制作人需要登录 Suno 并完成首次验证。", "网页自动化仍在项目详情的 Suno 出歌驾驶舱里执行。"],
          metrics: `<div class="metric-grid">${metric("Chrome", suno.chrome_ready ? "已准备" : "未连接")}${metric("Suno 标签页", suno.suno_tab_open ? "已打开" : "未打开")}${metric("Create 页", suno.create_tab_open ? "已打开" : "未打开")}</div>`,
          actions: [
            {label:"打开 Suno 专用浏览器", action:"openSunoBrowser", primary:true, help:"打开正确的 Chrome，并跳转到 Suno Create 页面。"},
            {label:"刷新状态", action:"refreshStatus", help:"检查 Chrome 和 Suno 页面是否可用。"}
          ],
          raw: suno
        };
      }
      if (key === "audio") {
        const audio = data.audio || {};
        return {
          guide: ["音频工具用于读取本地音频、分析历史作品风格。", "基础分析可用就能做常规 BPM、响度、频谱等提取；深度分轨是增强能力。", "检查不会上传音频，也不会调用模型。"],
          metrics: `<div class="metric-grid">${metric("基础分析", audio.ready_for_wav ? "可用" : "未就绪")}${metric("深度分轨", audio.ready_for_deep_separation ? "可用" : "未启用")}${metric("工具数", Object.keys(audio.tools || {}).length)}</div>`,
          actions: [
            {label:"检查音频工具", action:"checkAudioTools", primary:true, help:"重新检查本机音频读取和分析工具状态。"},
            {label:"安装基础增强工具", action:"installAudioToolsBasic", help:"联网安装 librosa 和 soundfile 到本项目 .app_deps，用于读取 MP3/M4A/FLAC。不会上传音频或读取密钥。"}
          ],
          extra: renderAudioToolDetails(audio),
          raw: audio
        };
      }
      if (key === "library") {
        const library = data.library || {};
        const learning = data.learning_center || {};
        return {
          guide: ["素材库负责收集制作人主动放入或定稿归档的素材；学习画像只总结已通过学习审核的偏好。", "系统不会学习未定稿候选，也不会把 API Key 或本机凭证写入风格库。", "音频分析和刷新画像都只处理本地可学习摘要。"],
          metrics: `<div class="metric-grid">${metric("素材文件", library.file_count ?? 0)}${metric("学习项目", learning.record_count ?? library.learning_record_count ?? 0)}${metric("学习画像", library.learning_profile_exists ? "已生成" : "未生成")}</div>`,
          actions: [
            {label:"打开风格库文件夹", action:"openLibrary", primary:true, help:"打开 producer_style_library 本地文件夹。"},
            {label:"刷新制作人画像", action:"refreshProducerProfile", help:"汇总素材、复盘和音频分析，生成制作人画像。"},
            {label:"分析音频素材", action:"analyzeProducerAudio", help:"扫描本地音频和分轨，生成音频风格分析。"}
          ],
          extra: renderLibraryPathManager(library),
          raw: {library, learning}
        };
      }
      if (key === "backup") {
        const backup = data.backup || {};
        return {
          guide: ["迁移包用于换电脑、版本升级和回溯。", "迁移包只包含项目资产和风格库，不包含 API Key、App Secret、本机凭证、原始 config、Chrome 缓存或运行日志。", "导入到新机器后需要重新配置模型和飞书凭证。"],
          metrics: `<div class="metric-grid">${metric("备份数", backup.count ?? 0)}${metric("最近备份", backup.latest ? "已有" : "暂无")}${metric("安全边界", "不含凭证")}</div>`,
          actions: [
            {label:"生成迁移备份", action:"exportBackup", primary:true, help:"创建本地迁移 zip，排除敏感凭证。"},
            {label:"打开备份文件夹", action:"openBackupFolder", help:"打开 backups 本地文件夹。"}
          ],
          raw: backup
        };
      }
      if (key === "desktop") {
        const desktop = data.desktop_app || {};
        return {
          guide: ["桌面 App 路线是 Tauri 外壳 + PyInstaller Python 后端 sidecar + 本地 FastAPI 控制台。", "安装版首次启动会先进入本机 AppData 工作区；可在这里选择已有工作区或创建新工作区，重启后生效。", "封装前必须确认本机凭证、项目产物、风格库素材、备份包、Chrome 缓存都不会进入安装包。"],
          metrics: `<div class="metric-grid">${metric("封装状态", desktop.ready ? "可准备" : "需检查")}${metric("清单", desktop.manifest_path ? "已生成" : "未生成")}${metric("入口", desktop.app_server ? "存在" : "需检查")}</div>`,
        actions: [
          {label:"检查封装状态", action:"checkDesktop", primary:true, help:"检查桌面 App 打包前的源码和配置模板是否齐备。"},
          {label:"运行启动诊断", action:"desktopWorkspaceSmoke", help:"检查当前桌面 App 后端健康状态和启动工作区来源。"},
          {label:"生成封装清单", action:"writeDesktopManifest", help:"生成打包排除清单。"},
          {label:"生成本机启动器", action:"installDesktopLauncher", help:"生成当前电脑可双击启动的本机脚本。"},
          {label:"发布前安全检查", action:"releaseSafety", danger:true, help:"扫描可分发文件，确认没有真实 Key 或本机路径泄露。"}
          ],
          extra: renderDesktopWorkspaceManager(desktop),
          raw: desktop
        };
      }
      const maintenance = data.maintenance || {};
      const reports = maintenance.reports || {};
      return {
        guide: ["维护与诊断用于页面异常、版本升级或打包前检查，不是日常创作入口。", "截图巡检只访问本机控制台页面，不调用模型、飞书或 Suno。", "真实项目巡检会先选中指定项目，再检查工作台、审核、出歌、定稿、沟通和记录页。"],
        metrics: `<div class="metric-grid">${metric("截图巡检", (maintenance.local_qa || {}).screenshot_check_ready ? "可用" : "需安装")}${metric("报告归档", reports.archiveable_count ? `${reports.archiveable_count} 项待归档` : "干净")}${metric("安全检查", "可用")}</div>`,
        actions: [
          {label:"运行截图巡检", action:"screenshotCheck", primary:true, help:"打开本机控制台页面并生成截图报告。"},
          {label:"真实项目界面巡检", action:"selectedProjectScreenshotCheck", help:"先选中指定项目，再检查关键页面在桌面和移动端是否溢出或缺失。"},
          {label:"归档临时报告", action:"archiveMaintenanceReports", help:"把 reports 根目录日志和较旧截图巡检目录移入 tools/archive/reports；默认保留 PyInstaller 后端构建产物。"},
          {label:"发布前安全检查", action:"releaseSafety", danger:true, help:"扫描可分发文件中的敏感信息风险。"},
          {label:"刷新状态", action:"refreshStatus", help:"重新读取维护工具状态。"}
        ],
        extra: renderSelectedProjectQaCard(reports),
        raw: maintenance
      };
    }
    function lastSelectedProjectName() {
      const fromUrl = typeof selectedProjectNameFromUrl === "function" ? selectedProjectNameFromUrl() : "";
      if (fromUrl) return fromUrl;
      try { return localStorage.getItem("ai_music_workflow_last_project") || ""; } catch (err) { return ""; }
    }
    function renderSelectedProjectQaCard(reports={}) {
      const project = lastSelectedProjectName();
      const latestReportPath = reports.latest_selected_project_layout_path || "";
      return `<section class="selected-project-qa-card" id="selectedProjectQaCard">
        <div>
          <h3>真实项目界面巡检</h3>
          <div class="muted">适合 UI 改动后使用。它会选中一个真实项目，逐页检查工作台、审核中心、出歌中心、定稿中心、沟通中心和项目记录。</div>
        </div>
        <div class="selected-project-qa-grid">
          <div class="field">
            <label>项目名</label>
            <input id="selectedProjectQaName" value="${esc(project)}" placeholder="例如 20260623_音乐需求工作单，或先返回工作台选择项目" />
          </div>
          <span class="help-wrap"><button class="btn primary" type="button" onclick="runSettingsAction('selectedProjectScreenshotCheck')">运行真实项目巡检</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">只访问本机控制台，不调用模型、飞书或 Suno。完成后会打开报告文件夹。</span></span>
        </div>
        <div class="selected-project-qa-actions">
          <span class="help-wrap"><button class="btn" type="button" onclick="runSettingsAction('copySelectedProjectQaCommand')">复制命令</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">复制等价命令，适合在命令行复跑同一次检查。</span></span>
          ${latestReportPath ? `<span class="help-wrap"><button class="btn" type="button" onclick="runSettingsAction('openLatestSelectedProjectReport')">打开最近报告</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">打开最近一次真实项目界面巡检的本地报告文件夹。</span></span>` : `<span class="muted">暂无真实项目巡检报告。</span>`}
        </div>
        <div class="muted">最近选中项目：${esc(project || "暂无。返回工作台选择项目后会自动记录。")}</div>
        ${latestReportPath ? `<div class="muted">最近报告：${esc(latestReportPath)}</div>` : ""}
      </section>`;
    }
    async function watchJob(id, onComplete=null, providerName="") {
      const timer = setInterval(async () => {
        try {
          const job = await api(`/api/jobs/${id}`);
          setSettingsFeedback({
            status: job.status === "failed" ? "任务失败" : job.status === "completed" ? "任务完成" : "任务运行中",
            recent: job.name ? `正在处理：${job.name}` : `任务 ${id}`,
            next: job.status === "completed" ? "查看生成结果；如打开了文件夹，可继续人工确认。" : job.status === "failed" ? "展开技术详情查看原因，修正后再重试。" : "保持此页打开，等待任务完成。",
            tone: job.status === "failed" ? "blocked" : job.status === "completed" ? "ready" : "waiting",
            technical: job
          });
          if (job.status === "completed" || job.status === "failed") {
            clearInterval(timer);
            if (onComplete) await onComplete(job);
          }
        } catch (err) {
          clearInterval(timer);
          settingsErrorFeedback("任务读取失败", err);
        }
      }, 900);
    }
    function modelDomId(name) {
      return String(name || "").replace(/[^a-zA-Z0-9_]/g, "_");
    }
    function setModelFilter(filter) {
      activeModelConfigFilter = filter || "all";
      document.querySelectorAll("[data-model-filter]").forEach(btn => {
        btn.classList.toggle("primary", btn.dataset.modelFilter === activeModelConfigFilter);
      });
      applyModelConfigFilter();
    }
    function applyModelConfigFilter() {
      const query = (document.getElementById("modelConfigSearch")?.value || "").trim().toLowerCase();
      let visibleCount = 0;
      document.querySelectorAll(".model-card").forEach(card => {
        const group = card.dataset.modelGroup || "";
        const searchText = card.dataset.searchText || "";
        const filterOk = activeModelConfigFilter === "all" || group === activeModelConfigFilter;
        const queryOk = !query || searchText.includes(query);
        const visible = filterOk && queryOk;
        card.hidden = !visible;
        if (visible) visibleCount += 1;
      });
      syncModelGroupVisibility();
      const empty = document.getElementById("modelConfigNoResults");
      if (empty) empty.hidden = visibleCount > 0;
    }
    function syncModelGroupVisibility() {
      document.querySelectorAll(".model-group-section").forEach(section => {
        const count = Array.from(section.querySelectorAll(".model-card")).filter(card => !card.hidden).length;
        const counter = section.querySelector("[data-model-group-count]");
        if (counter) counter.textContent = `${count} 项`;
        section.hidden = count === 0;
      });
    }
    function toggleModelGroup(group) {
      const section = document.querySelector(`[data-model-group-section="${group}"]`);
      if (!section) return;
      const body = section.querySelector(".model-group-body");
      const collapsed = section.classList.toggle("collapsed");
      if (body) body.hidden = collapsed;
    }
    function collapseAllModelCards() {
      document.querySelectorAll(".model-card").forEach(card => card.open = false);
    }
    function expandReadyModelCards() {
      document.querySelectorAll('.model-card[data-model-group="ready"]').forEach(card => {
        card.hidden = false;
        card.open = true;
      });
      setModelFilter("ready");
    }
    function renderModelHealth(health) {
      const names = Object.keys(health || {}).sort();
      if (!names.length) return `<div class="muted">还没有真实测试记录。点击“测试该模型”或“测试全部可用模型”后会显示结果。</div>`;
      return `<div class="health-list">${names.map(name => {
        const item = health[name] || {};
        const ok = Boolean(item.ok);
        const detail = ok ? `${item.elapsed_sec ? item.elapsed_sec + "s · " : ""}${item.preview || ""}` : `${item.error_type || "Error"} · ${item.error || ""}`;
        const tested = item.tested_at ? `上次测试：${item.tested_at}` : "还没有真实测试记录";
        return `<div class="health-row"><strong>${esc(name)}</strong><span class="status ${ok ? "ready" : "blocked"}">${ok ? "可用" : "失败"}</span><div class="health-detail"><strong>缓存记录</strong><br>${esc(tested)}<br>${esc(detail)}</div></div>`;
      }).join("")}</div>`;
    }
    function renderBackendModelConfigHtml() {
      if (!modelGuides) return `<div class="muted">正在读取模型配置...</div>`;
      return modelGuides.html || "<div class='muted'>暂无模型配置项。请刷新模型状态后重试。</div>";
    }
    function applyModelStatusBadges() {
      (modelGuides?.providers || []).forEach(item => {
        Array.from(document.querySelectorAll("[data-model-status]"))
          .filter(node => node.dataset.modelStatus === (item.name || ""))
          .forEach(badge => {
            badge.className = `status ${item.connection_class || item.status_class || "idle"}`;
            badge.textContent = item.connection_label || item.status_text || "未接入";
          });
        Array.from(document.querySelectorAll("[data-model-health-status]"))
          .filter(node => node.dataset.modelHealthStatus === (item.name || ""))
          .forEach(badge => {
            badge.className = `status ${item.health_class || "idle"}`;
            badge.textContent = item.health_label || "待配置";
          });
      });
    }
    async function loadSettingsModelCenter(reveal=false) {
      const modelCards = document.getElementById("modelCards");
      if (!modelCards) return;
      try {
        if (reveal) {
          setSettingsFeedback({
            status: "正在读取模型配置",
            recent: "正在刷新模型接入状态和健康记录。",
            next: "稍等片刻，刷新完成后再决定是否测试模型。",
            tone: "waiting",
            technical: "正在读取模型配置..."
          });
        }
        modelStatusRows = await api("/api/config/models");
        modelGuides = await api("/api/config/model-state");
        const providers = modelGuides.providers || [];
        modelCards.innerHTML = renderBackendModelConfigHtml();
        document.getElementById("activeMetric").textContent = providers.filter(x => x.active).length;
        document.getElementById("healthyMetric").textContent = providers.filter(x => x.healthy).length;
        document.getElementById("providerMetric").textContent = providers.length;
        document.getElementById("modelHealth").innerHTML = renderModelHealth((modelGuides.health && modelGuides.health.providers) || {});
        document.getElementById("configPath").textContent = `config.yaml：${modelGuides.config_path || ""}`;
        const secretState = (modelGuides.secrets_status && modelGuides.secrets_status.status) || "missing";
        document.getElementById("secretsPath").textContent = `本机凭证：${secretState} · ${modelGuides.secrets_path || ""}`;
        applyModelStatusBadges();
        setModelFilter(activeModelConfigFilter);
        if (reveal) {
          setSettingsFeedback({
            status: "模型配置已刷新",
            recent: `已读取 ${providers.length} 个模型配置，其中 ${providers.filter(x => x.active).length} 个已接入。`,
            next: providers.some(x => x.active) ? "可点击“测试全部可用模型”确认真实接通。" : "先展开模型卡片，填写 API Key 和模型 ID。",
            tone: providers.some(x => x.active) ? "ready" : "waiting",
            technical: {
            models: modelStatusRows,
            providers,
            config_path: modelGuides.config_path,
            secrets_path: modelGuides.secrets_path,
            secrets_status: modelGuides.secrets_status
            }
          });
        }
      } catch (err) {
        settingsErrorFeedback("模型配置读取失败", err);
      }
    }
    async function saveModelConfig(name) {
      const safe = modelDomId(name);
      const payload = {
        model: document.getElementById(`model_${safe}_model`)?.value || "",
        base_url: document.getElementById(`model_${safe}_base_url`)?.value || "",
        api_key: document.getElementById(`model_${safe}_api_key`)?.value || "",
        api_key_env: document.getElementById(`model_${safe}_api_key_env`)?.value || "",
        enabled: true
      };
      setSettingsFeedback({
        status: "正在保存模型配置",
        recent: `正在保存 ${name} 的模型 ID、接口地址和本机凭证引用。`,
        next: "保存完成后建议点击“测试该模型”确认真实可用。",
        tone: "waiting",
        technical: `正在保存 ${name} 配置...`
      });
      try {
        const data = await api(`/api/config/models/${encodeURIComponent(name)}`, {method:"POST", body: JSON.stringify(payload)});
        setSettingsFeedback({
          status: "模型配置已保存",
          recent: `${name} 的配置已写入本机设置。API Key 只保存在本机凭证，不会进入生成文件。`,
          next: "点击“测试该模型”进行一次真实连通测试；如果失败，右侧会按 Key、模型 ID、Base URL、网络或额度分类说明。",
          tone: "ready",
          technical: data
        });
        await loadSettingsModelCenter(false);
        await loadSettingsStatus(false);
      } catch (err) {
        explainModelSaveError(err, name);
      }
    }
    async function saveCustomModelConfig() {
      const name = (document.getElementById("custom_model_name")?.value || "").trim();
      if (!name) return alert("请先填写模型名称");
      const payload = {
        name,
        model: document.getElementById("custom_model_model")?.value || "",
        base_url: document.getElementById("custom_model_base_url")?.value || "",
        api_key: document.getElementById("custom_model_api_key")?.value || "",
        api_key_env: document.getElementById("custom_model_api_key_env")?.value || "",
        enabled: true
      };
      setSettingsFeedback({
        status: "正在添加自定义模型",
        recent: `正在保存 ${name} 的 OpenAI 兼容配置。`,
        next: "添加完成后测试该模型，再把它用于创作流程。",
        tone: "waiting",
        technical: `正在添加自定义模型 ${name}...`
      });
      try {
        const data = await api(`/api/config/models/${encodeURIComponent(name)}`, {method:"POST", body: JSON.stringify(payload)});
        setSettingsFeedback({
          status: "自定义模型已添加",
          recent: `${name} 已进入模型配置列表。`,
          next: "点击“测试该模型”确认接口、模型 ID 和 API Key 是否匹配；失败时会自动分类说明原因。",
          tone: "ready",
          technical: data
        });
        await loadSettingsModelCenter(false);
        await loadSettingsStatus(false);
      } catch (err) {
        explainModelSaveError(err, name);
      }
    }
    async function testSingleModel(name) {
      if (!confirm(`将对 ${name} 发起一次真实 API 测试请求，可能产生少量费用。继续吗？`)) return;
      const job = await api("/api/config/models/test", {method:"POST", body: JSON.stringify({providers:[name]})});
      setSettingsFeedback({
        status: "模型测试已开始",
        recent: `正在测试 ${name} 的真实 API 连通性。`,
        next: "等待测试完成；完成后模型健康区会刷新。",
        tone: "waiting",
        technical: job
      });
      watchJob(job.job_id, async (doneJob) => {
        await loadSettingsModelCenter(false);
        await loadSettingsStatus(false);
        applyModelJobFeedback(doneJob, name);
      });
    }
    async function testModels() {
      if (!confirm("将对当前可用模型发起真实 API 测试请求，可能产生少量费用。继续吗？")) return;
      const job = await api("/api/config/models/test", {method:"POST", body:"{}"});
      setSettingsFeedback({
        status: "模型批量测试已开始",
        recent: "正在测试当前可用模型的真实 API 连通性。",
        next: "等待测试完成；通过的模型可以用于后续创作流程。",
        tone: "waiting",
        technical: job
      });
      watchJob(job.job_id, async (doneJob) => {
        await loadSettingsModelCenter(false);
        await loadSettingsStatus(false);
        applyModelJobFeedback(doneJob);
      });
    }
    function parseLibraryExternalPaths(text) {
      return String(text || "").split(/\r?\n/).map(line => line.trim()).filter(Boolean).map(line => {
        const disabled = line.startsWith("#");
        const clean = disabled ? line.replace(/^#+\s*/, "").trim() : line;
        const parts = clean.split("|").map(part => part.trim()).filter(Boolean);
        if (parts.length >= 2) return {label: parts[0], path: parts.slice(1).join(" | "), enabled: !disabled};
        return {label: "", path: clean, enabled: !disabled};
      }).filter(item => item.path);
    }
    async function saveLibraryPaths() {
      const primary = (document.getElementById("libraryPrimaryPathInput")?.value || "").trim();
      const externalText = document.getElementById("libraryExternalPathsInput")?.value || "";
      const payload = {primary_path: primary, external_paths: parseLibraryExternalPaths(externalText)};
      setSettingsFeedback({
        status: "正在保存素材库路径",
        recent: "系统正在更新本机路径配置。",
        next: "保存后会重新读取风格库状态；外部路径只作为参考读取，不会被写入。",
        tone: "waiting",
        technical: payload
      });
      const data = await api("/api/producer-library/paths", {method:"POST", body: JSON.stringify(payload)});
      setSettingsFeedback({
        status: "素材库路径已保存",
        recent: `主素材库：${data.primary_path || primary || "默认路径"}`,
        next: "把历史作品放入主素材库或外部素材库后，点击“刷新制作人画像”。",
        tone: "ready",
        technical: data
      });
      await loadSettingsStatus(false);
    }
    async function saveDesktopWorkspaceSelection() {
      const selected = (document.getElementById("desktopWorkspacePathInput")?.value || "").trim();
      const create = Boolean(document.getElementById("desktopWorkspaceCreateInput")?.checked);
      if (!selected) {
        setSettingsFeedback({
          status: "工作区未保存",
          recent: "请先填写一个本机文件夹路径。",
          next: "可以粘贴已有项目工作区路径，或勾选创建新的空工作区。",
          tone: "waiting",
          technical: {status: "missing_selected_workspace"}
        });
        return;
      }
      if (!confirm("将保存下次启动使用的工作区路径。当前页面不会立即切换，需要关闭并重新打开桌面 App 后生效。继续吗？")) return;
      const data = await api("/api/desktop-app/workspace", {method:"POST", body: JSON.stringify({selected_workspace:selected, create})});
      setSettingsFeedback({
        status: "工作区选择已保存",
        recent: `下次启动：${data.selected_workspace || selected}`,
        next: "关闭并重新打开桌面 App 后生效；如果是迁移到新工作区，请再导入迁移包并重新配置本机凭证。",
        tone: "ready",
        technical: data
      });
      await loadSettingsStatus(false);
    }
    async function runDesktopWorkspaceSmokeCheck() {
      const data = await api("/api/desktop-app/workspace-smoke", {
        method:"POST",
        body: JSON.stringify({
          health_url: `${window.location.origin}/api/health`,
          health_timeout_seconds: 5
        })
      });
      const health = data.health || {};
      const scenarios = Array.isArray(data.scenarios) ? data.scenarios : [];
      const sourceLabels = {
        appdata_fallback: "默认 AppData 工作区",
        workspace_pointer: "已保存工作区",
        environment_override: "环境变量覆盖"
      };
      const active = scenarios.find(item => item.source === "workspace_pointer") || scenarios.find(item => item.source === "environment_override") || scenarios[0] || {};
      setSettingsFeedback({
        status: data.ready ? "启动诊断通过" : "启动诊断需要处理",
        recent: `后端：${health.status || "未检查"}；工作区来源：${sourceLabels[active.source] || active.source || "未知"}`,
        next: data.ready ? "如果路径符合预期，可以继续安装版验证；如果不是你想要的工作区，请先保存工作区选择并重启桌面 App。" : "查看技术详情里的失败原因，优先处理后端健康或工作区路径不存在的问题。",
        tone: data.ready ? "ready" : "blocked",
        technical: data
      });
      await loadSettingsStatus(false);
    }
    function setSettingsJobResultFeedback(kind, done={}, extra={}) {
      const result = done.result || done || {};
      const failed = done.status === "failed" || result.status === "failed" || result.ok === false || Boolean(done.error || result.error);
      const path = result.report_dir || result.report_path || result.report_md || result.archive_path || result.backup_path || result.path || result.profile_path || result.output_path || "";
      const count = result.file_count ?? result.archived_count ?? result.analyzed_count ?? result.processed_count ?? result.learning_records ?? "";
      const base = {
        status: failed ? "任务处理失败" : "任务处理完成",
        recent: failed ? (done.error || result.error || "任务执行失败。") : (path ? `结果位置：${path}` : "任务已完成，结果已写入本地。"),
        next: failed ? "展开技术详情查看失败原因，修正后再重试。" : "查看结果文件或返回对应模块继续下一步。",
        tone: failed ? "blocked" : "ready",
        technical: done
      };
      const feedback = {
        exportBackup: {
          status: failed ? "迁移备份生成失败" : "迁移备份已生成",
          recent: path ? `备份包位置：${path}` : "已完成项目和风格库备份，凭证不会进入备份包。",
          next: "需要回溯或换电脑时，打开备份文件夹查看；新机器仍需重新配置本机凭证。"
        },
        archiveMaintenanceReports: {
          status: failed ? "报告归档失败" : "报告归档完成",
          recent: path ? `归档位置：${path}` : (count !== "" ? `已归档 ${count} 个报告或日志。` : "已整理旧报告和临时日志。"),
          next: "需要回溯时到归档文件夹查看；日常巡检继续使用最新报告。"
        },
        screenshotCheck: {
          status: failed ? "截图巡检失败" : "截图巡检完成",
          recent: path ? `报告位置：${path}` : "已完成控制台截图和布局检查。",
          next: "查看截图和 layout_report.md；如果仍有页面拥挤，再继续做对应模块 UI 精简。"
        },
        selectedProjectScreenshotCheck: {
          status: failed ? "真实项目巡检失败" : "真实项目巡检完成",
          recent: path ? `项目巡检报告：${path}` : `已完成项目 ${extra.project || ""} 的关键页面巡检。`,
          next: "查看桌面和移动截图，确认按钮跳转、审核中心、出歌中心和定稿中心是否清晰。"
        },
        refreshProducerProfile: {
          status: failed ? "制作人画像刷新失败" : "制作人画像已刷新",
          recent: path ? `画像文件：${path}` : "已汇总风格库和学习记录。",
          next: "后续创作会参考新的制作人偏好；如需确认，可打开风格库查看画像文件。"
        },
        analyzeProducerAudio: {
          status: failed ? "音频素材分析失败" : "音频素材分析完成",
          recent: count !== "" ? `已处理 ${count} 项音频素材。` : "已生成本地音频分析结果。",
          next: "刷新制作人画像，让后续创作参考新的音频风格信息。"
        }
      }[kind] || {};
      setSettingsFeedback({...base, ...feedback, tone: failed ? "blocked" : "ready", technical: done});
    }
    async function runSettingsAction(action) {
      try {
        if (action === "refreshModels") return loadSettingsModelCenter(true);
        if (action === "testAllModels") return testModels();
        if (action === "themeStudioGreen") return applySettingsTheme("studio-green");
        if (action === "themeStudioBlue") return applySettingsTheme("studio-blue");
        if (action === "themeWarmPaper") return applySettingsTheme("warm-paper");
        if (action === "themeNightDesk") return applySettingsTheme("night-desk");
        if (action === "refreshStatus") {
          return normalizeSettingsSectionKey(currentSectionKey()) === "maintenance" ? loadMaintenanceReportsStatus(true) : loadSettingsStatus(true);
        }
        if (action === "checkFeishuConnection") {
          const project = window.currentProject || "";
          const data = await api(`/api/feishu/status?project=${encodeURIComponent(project)}`);
          const listener = data.listener || {};
          const health = data.health || {};
          const recent = data.recent_event || {};
          setSettingsFeedback({
            status: `飞书：${health.label || listener.status_text || "未知"}`,
            recent: health.summary || (recent.label ? `${recent.label} · ${recent.time || ""}` : "最近收到消息：暂无"),
            next: data.next_action || health.next_action || listener.next_action || "如果需要手机端审核，请先配置飞书并选择项目后启动监听。",
            tone: health.tone || (data.can_start ? "ready" : (listener.enabled ? "waiting" : "idle")),
            technical: data
          });
          return loadSettingsStatus(false);
        }
        if (action === "startFeishuListener") {
          const project = window.currentProject || "";
          if (!confirm("将启动 App 后端飞书监听。它会按推送消息里的项目名自动归属回复，只读取飞书审核/沟通消息，不会显示或上传 App Secret。继续吗？")) return;
          const data = await api("/api/feishu/listener/start", {method:"POST", body:JSON.stringify({project})});
          setSettingsFeedback({
            status: data.status === "started" ? "飞书监听已启动" : "飞书监听未启动",
            recent: data.runtime?.scope === "workspace" ? "监听范围：全部项目" : (data.project ? `项目：${data.project}` : "未选择项目"),
            next: data.message || "查看技术详情并修正配置后重试。",
            tone: data.status === "started" ? "ready" : "waiting",
            technical: data
          });
          return loadSettingsStatus(false);
        }
        if (action === "openSunoBrowser") {
          const data = await api("/api/suno/open-browser", {method:"POST", body:"{}"});
          setSettingsFeedback({status:"已尝试打开 Suno 专用浏览器", recent:"系统已请求打开带调试端口的 Chrome。", next:"在 Chrome 中登录 Suno 并完成首次验证后，再回到项目详情执行出歌。", tone:"ready", technical:data});
          return loadSettingsStatus(false);
        }
        if (action === "checkAudioTools") {
          const data = await api("/api/config/audio-tools");
          setSettingsFeedback({status:"音频工具已检查", recent:"已重新读取本地音频分析工具状态。", next:"若基础分析可用，就可以分析制作人风格库音频；深度分轨可后续再安装。", tone:data.ready_for_wav ? "ready" : "waiting", technical:data});
          return loadSettingsStatus(false);
        }
        if (action === "installAudioToolsBasic") {
          if (!confirm("将联网安装 librosa 和 soundfile 到本项目 .app_deps，用于 MP3/M4A/FLAC 分析。不会上传音频，也不会读取或写入 API Key。继续吗？")) return;
          const job = await api("/api/config/audio-tools/install", {method:"POST", body:JSON.stringify({group:"recommended"})});
          setSettingsFeedback({status:"正在安装音频增强工具", recent:"正在安装 librosa 和 soundfile 到本项目 .app_deps。", next:"安装完成后会重新检查音频工具状态；如果失败，请查看技术详情里的 pip 错误。", tone:"waiting", technical:job});
          return watchJob(job.job_id, async (doneJob) => {
            await loadSettingsStatus(false);
            const refreshed = await api("/api/config/audio-tools");
            setSettingsFeedback({status:"音频增强工具安装完成", recent:"已重新检查本机音频分析能力。", next:"若 MP3/M4A/FLAC 读取已可用，可以开始分析制作人风格库音频。", tone:refreshed.ready_for_common_audio ? "ready" : "waiting", technical:{job:doneJob, audio_tools:refreshed}});
          });
        }
        if (action === "openLibrary") {
          const data = await api("/api/producer-library");
          setSettingsFeedback({status:"已读取风格库位置", recent:"正在打开本地制作人风格库文件夹。", next:"把已完成作品、复盘、音频或分轨放入这里，再刷新制作人画像。", tone:"ready", technical:data});
          if (data.path) await openPath(data.path);
          return loadSettingsStatus(false);
        }
        if (action === "refreshProducerProfile") {
          const job = await api("/api/producer-library/refresh-profile", {method:"POST", body:"{}"});
          setSettingsFeedback({status:"正在刷新制作人画像", recent:"系统正在汇总风格库和学习记录。", next:"完成后后续创作会参考新的制作人偏好。", tone:"waiting", technical:job});
          return watchJob(job.job_id, async (done) => {
            await loadSettingsStatus(false);
            setSettingsJobResultFeedback("refreshProducerProfile", done);
          });
        }
        if (action === "analyzeProducerAudio") {
          if (!confirm("将扫描风格库里的本地音频和分轨，不会上传音频。继续吗？")) return;
          const job = await api("/api/producer-library/analyze-audio", {method:"POST", body:JSON.stringify({deep:false})});
          setSettingsFeedback({status:"正在分析音频素材", recent:"系统正在读取本地音频和分轨，不会上传文件。", next:"完成后刷新制作人画像，让后续输出参考音频风格。", tone:"waiting", technical:job});
          return watchJob(job.job_id, async (done) => {
            await loadSettingsStatus(false);
            setSettingsJobResultFeedback("analyzeProducerAudio", done);
          });
        }
        if (action === "exportBackup") {
          if (!confirm("将生成迁移备份包，且不会包含 API Key、App Secret、本机凭证、原始 config 或 Chrome 缓存。继续吗？")) return;
          const job = await api("/api/backups/export", {method:"POST", body:"{}"});
          setSettingsFeedback({status:"正在生成迁移备份", recent:"系统正在打包项目和风格库。", next:"备份完成后可在备份文件夹查看；新机器仍需重新配置凭证。", tone:"waiting", technical:job});
          return watchJob(job.job_id, async (done) => {
            await loadSettingsStatus(false);
            setSettingsJobResultFeedback("exportBackup", done);
          });
        }
        if (action === "openBackupFolder") {
          const data = await api("/api/backups");
          setSettingsFeedback({status:"已读取备份位置", recent:"正在打开本地备份文件夹。", next:"需要回溯或迁移时，优先选择最近一次确认可用的备份包。", tone:data.latest ? "ready" : "waiting", technical:data});
          if (data.path) await openPath(data.path);
          return loadSettingsStatus(false);
        }
        if (action === "checkDesktop") {
          const data = await api("/api/desktop-app/readiness");
          setSettingsFeedback({status:data.ready ? "桌面 App 准备检查通过" : "桌面 App 仍需检查", recent:"已检查封装入口、配置模板和排除边界。", next:data.ready ? "可以继续生成封装清单或进入打包验证。" : "查看技术详情补齐缺失项。", tone:data.ready ? "ready" : "waiting", technical:data});
          return loadSettingsStatus(false);
        }
        if (action === "desktopWorkspaceSmoke") return runDesktopWorkspaceSmokeCheck();
        if (action === "writeDesktopManifest") {
          const data = await api("/api/desktop-app/manifest", {method:"POST", body:"{}"});
          setSettingsFeedback({status:"封装清单已生成", recent:"已更新桌面 App 打包清单。", next:"继续执行发布前安全检查，确认没有敏感信息进入可分发内容。", tone:"ready", technical:data});
          return loadSettingsStatus(false);
        }
        if (action === "installDesktopLauncher") {
          const data = await api("/api/desktop-app/launcher", {method:"POST", body:"{}"});
          setSettingsFeedback({status:"本机启动器已生成", recent:"已生成当前电脑可用的本地启动入口。", next:"用它验证日常启动体验；正式安装包仍走桌面 App 打包流程。", tone:"ready", technical:data});
          return loadSettingsStatus(false);
        }
        if (action === "releaseSafety") {
          const data = await api("/api/release-safety", {method:"POST", body:JSON.stringify({write_report:true})});
          setSettingsFeedback({status:data.ready ? "发布前安全检查通过" : "发布前安全检查发现风险", recent:"已扫描可分发源码、文档和封装清单。", next:data.ready ? "可以继续下一步打包验证。" : "先处理技术详情里列出的风险项。", tone:data.ready ? "ready" : "blocked", technical:data});
          return loadSettingsStatus(false);
        }
        if (action === "archiveMaintenanceReports") {
          if (!confirm("将把 reports 根目录日志和较旧截图巡检目录归档到 tools/archive/reports；不会移动 PyInstaller 后端构建产物，也不会处理项目成果、风格库素材或本机凭证。继续吗？")) return;
          const job = await api("/api/maintenance/reports/archive", {method:"POST", body:JSON.stringify({keep_latest_console:3})});
          setSettingsFeedback({status:"报告归档已开始", recent:"正在整理 reports 临时日志和旧截图巡检目录。", next:"完成后会刷新维护状态；如需回溯，可在 tools/archive/reports 找到归档内容。", tone:"waiting", technical:job});
          return watchJob(job.job_id, async (done) => {
            const result = done.result || {};
            if (result.archive_path) await openPath(result.archive_path);
            await loadSettingsStatus(false);
            setSettingsJobResultFeedback("archiveMaintenanceReports", done);
          });
        }
        if (action === "screenshotCheck") {
          if (!confirm("将用本机 Playwright 打开控制台页面并生成截图报告。只访问本机，不调用模型、飞书或 Suno。继续吗？")) return;
          const job = await api("/api/console/screenshot-check", {method:"POST", body:JSON.stringify({base_url: window.location.origin})});
          setSettingsFeedback({status:"截图巡检已开始", recent:"系统正在打开本机控制台页面并检查布局。", next:"完成后会打开报告文件夹；如失败，先看技术详情里的问题页面。", tone:"waiting", technical:job});
          return watchJob(job.job_id, async (done) => {
            const result = done.result || {};
            if (result.report_dir) await openPath(result.report_dir);
            await loadSettingsStatus(false);
            setSettingsJobResultFeedback("screenshotCheck", done);
          });
        }
        if (action === "selectedProjectScreenshotCheck") {
          const project = (document.getElementById("selectedProjectQaName")?.value || lastSelectedProjectName() || "").trim();
          if (!project) {
            setSettingsFeedback({
              status:"请先选择项目",
              recent:"真实项目界面巡检需要一个项目名。",
              next:"返回创作控制台选择项目，或在这里手动填写项目文件夹名/项目名后再运行。",
              tone:"waiting",
              technical:{action, missing:"project"}
            });
            return;
          }
          if (!confirm(`将选中项目“${project}”并生成桌面/移动截图报告。只访问本机，不调用模型、飞书或 Suno。继续吗？`)) return;
          const job = await api("/api/console/selected-project-check", {method:"POST", body:JSON.stringify({project, base_url: window.location.origin})});
          setSettingsFeedback({status:"真实项目巡检已开始", recent:`正在选中项目：${project}，并检查关键页面。`, next:"完成后会打开报告文件夹；如失败，先看技术详情里的具体页面和检查项。", tone:"waiting", technical:job});
          return watchJob(job.job_id, async (done) => {
            const result = done.result || {};
            if (result.report_dir) await openPath(result.report_dir);
            await loadMaintenanceReportsStatus(false);
            setSettingsJobResultFeedback("selectedProjectScreenshotCheck", done, {project});
          });
        }
        if (action === "copySelectedProjectQaCommand") {
          const project = (document.getElementById("selectedProjectQaName")?.value || lastSelectedProjectName() || "").trim();
          if (!project) {
            setSettingsFeedback({
              status:"请先选择项目",
              recent:"复制巡检命令需要一个项目名。",
              next:"返回创作控制台选择项目，或在这里手动填写项目文件夹名/项目名后再复制。",
              tone:"waiting",
              technical:{action, missing:"project"}
            });
            return;
          }
          const command = `python -m ai_music_workflow console-selected-project-check ${JSON.stringify(project)} --base-url ${JSON.stringify(window.location.origin)} --timeout-ms 30000`;
          const copied = await copyTextToClipboard(command);
          setSettingsFeedback({
            status: copied ? "巡检命令已复制" : "巡检命令已生成",
            recent: copied ? "已复制到剪贴板，可在项目根目录运行。" : "浏览器不允许写入剪贴板，请展开技术详情手动复制。",
            next:"运行后会在 reports/selected_project_layout 生成截图和报告。",
            tone:"ready",
            technical:{command}
          });
          return;
        }
        if (action === "openLatestSelectedProjectReport") {
          let reports = ((settingsStatus || {}).maintenance || {}).reports || {};
          if (!reports.latest_selected_project_layout_path) {
            reports = await loadMaintenanceReportsStatus(false) || reports;
          }
          const latest = reports.latest_selected_project_layout_path || "";
          if (!latest) {
            setSettingsFeedback({
              status:"还没有报告",
              recent:"当前没有找到真实项目界面巡检报告。",
              next:"先运行一次真实项目巡检，完成后这里会出现最近报告入口。",
              tone:"waiting",
              technical:{action}
            });
            return;
          }
          await openPath(latest);
          setSettingsFeedback({
            status:"已打开最近报告",
            recent:"已请求打开最近一次真实项目界面巡检报告文件夹。",
            next:"查看截图和 layout_report.md，确认页面是否仍有溢出或按钮无响应。",
            tone:"ready",
            technical:{path:latest}
          });
          return;
        }
      } catch (err) {
        settingsErrorFeedback("操作失败", err);
      }
    }
    async function copyTextToClipboard(text) {
      try {
        await navigator.clipboard.writeText(text);
        return true;
      } catch (err) {
        return false;
      }
    }
    async function openPath(path) {
      await api("/api/open-path", {method:"POST", body:JSON.stringify({path})});
    }
    function applySettingsTheme(theme) {
      localStorage.setItem("ai_music_workflow_theme", theme);
      document.documentElement.dataset.theme = theme;
      setSettingsFeedback({status:"主题已切换", recent:`已切换到 ${theme}。`, next:"如果刷新浏览器或重新打开控制台，当前浏览器会继续使用这个主题。", tone:"ready", technical:`已切换主题：${theme}`});
    }
    renderInitialSettingsPage();
    if (normalizeSettingsSectionKey(currentSectionKey()) === "maintenance") {
      loadMaintenanceReportsStatus(false);
    } else {
      loadSettingsStatus(false);
    }
  </script>
</body>
</html>"""


_INDEX_HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <link rel="icon" href="/assets/brand/favicon-32.png" type="image/png" sizes="32x32" />
  <link rel="icon" href="/assets/brand/favicon.ico" sizes="any" />
  <link rel="apple-touch-icon" href="/assets/brand/icon-256.png" />
  <meta name="ai-music-console-version" content="app-ui-v1-20260614" />
  <title>AI 音乐创作控制台</title>
  <style>
    :root {
      --bg: #eef2ef;
      --panel: #ffffff;
      --ink: #1d2523;
      --muted: #65706c;
      --line: #d5ddd8;
      --green: #1f7a55;
      --yellow: #ad7416;
      --red: #b43b35;
      --gray: #7a7f7a;
      --blue: #235f9f;
      --shadow: 0 12px 32px rgba(30, 47, 42, .10);
      --soft: #f7f8f4;
      --paper: #fffdf8;
      --accent: #5c6f90;
      --body-bg: #edf1ee;
      --rail-bg-start: #e9f0eb;
      --rail-bg-end: #edf1ee;
      --topbar-bg: rgba(255,255,255,.92);
      --brand-bg: #213f36;
      --primary-bg: #213f36;
      --primary-ink: #fffaf0;
      --hover-bg: #f5faf6;
      --hover-border: rgba(31,122,85,.48);
      --focus-border: rgba(31,122,85,.45);
      --subtle-accent-bg: rgba(92,111,144,.08);
      --subtle-accent-border: rgba(92,111,144,.24);
      --subtle-accent-ink: #344763;
      --theme-preview-a: #213f36;
      --theme-preview-b: #edf1ee;
      --theme-preview-c: #fffdf8;
      --surface-shadow: 0 10px 26px rgba(37, 47, 58, .10);
      --surface-shadow-soft: 0 6px 18px rgba(37, 47, 58, .07);
      --shadow-panel: 0 18px 42px rgba(37, 47, 58, .10);
      --shadow-card: 0 7px 18px rgba(37, 47, 58, .07);
      --shadow-button: 0 5px 14px rgba(37, 47, 58, .09);
      --focus-ring: 0 0 0 3px rgba(31,122,85,.16);
      --line-soft: rgba(213,221,216,.82);
      --surface-solid: rgba(255,255,255,.94);
      --accent-blue: #2f87f6;
      --accent-red: #f25b5f;
      --accent-orange: #e8a137;
      --accent-blue-soft: #eef6ff;
      --accent-red-soft: #fff1f2;
      --accent-orange-soft: #fff7e7;
    }
    html[data-theme="studio-blue"] {
      --body-bg: #eef2f6;
      --rail-bg-start: #e7eef4;
      --rail-bg-end: #eef2f6;
      --brand-bg: #203852;
      --primary-bg: #203852;
      --hover-bg: #f2f6fb;
      --hover-border: rgba(47,91,130,.46);
      --focus-border: rgba(47,91,130,.45);
      --subtle-accent-bg: rgba(47,91,130,.09);
      --subtle-accent-border: rgba(47,91,130,.24);
      --subtle-accent-ink: #263f5a;
      --theme-preview-a: #203852;
      --theme-preview-b: #e7eef4;
      --theme-preview-c: #ffffff;
    }
    html[data-theme="warm-paper"] {
      --body-bg: #f3f0e9;
      --rail-bg-start: #eee8dc;
      --rail-bg-end: #f3f0e9;
      --brand-bg: #5a4430;
      --primary-bg: #5a4430;
      --hover-bg: #fbf5e9;
      --hover-border: rgba(142,104,61,.42);
      --focus-border: rgba(142,104,61,.42);
      --subtle-accent-bg: rgba(142,104,61,.10);
      --subtle-accent-border: rgba(142,104,61,.24);
      --subtle-accent-ink: #5a4430;
      --theme-preview-a: #5a4430;
      --theme-preview-b: #eee8dc;
      --theme-preview-c: #fffaf0;
    }
    html[data-theme="night-desk"] {
      --body-bg: #151b1d;
      --rail-bg-start: #1c2426;
      --rail-bg-end: #151b1d;
      --panel: #20282a;
      --ink: #eef4ef;
      --muted: #a5b1ab;
      --line: #394547;
      --paper: #1c2426;
      --topbar-bg: rgba(24,31,33,.94);
      --brand-bg: #7ab18e;
      --primary-bg: #7ab18e;
      --primary-ink: #101716;
      --hover-bg: #263133;
      --hover-border: rgba(122,177,142,.5);
      --focus-border: rgba(122,177,142,.55);
      --subtle-accent-bg: rgba(122,177,142,.12);
      --subtle-accent-border: rgba(122,177,142,.28);
      --subtle-accent-ink: #b9dec4;
      --theme-preview-a: #7ab18e;
      --theme-preview-b: #151b1d;
      --theme-preview-c: #263133;
      --shadow: 0 12px 32px rgba(0,0,0,.28);
    }
    * { box-sizing: border-box; }
    html {
      min-height: 100%;
      overflow-y: scroll;
    }
    body {
      margin: 0;
      min-height: 100vh;
      overflow-y: visible;
      background:
        radial-gradient(circle at top left, rgba(255,255,255,.86), transparent 34rem),
        linear-gradient(180deg, #f3f6fa 0%, var(--body-bg) 46%, #eef2f6 100%);
      color: var(--ink);
      font: 14px/1.45 "Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", sans-serif;
    }
    body.formal-ui-polish { letter-spacing: 0; }
    button, input, textarea { font: inherit; }
    body.formal-ui-polish button,
    body.formal-ui-polish input,
    body.formal-ui-polish textarea,
    body.formal-ui-polish select { transition: border-color .16s ease, background .16s ease, box-shadow .16s ease, transform .16s ease; }
    .app-frame {
      min-height: 100vh;
      display: block;
      padding: 18px 24px 28px;
    }
    .app-topbar {
      display: grid;
      grid-template-columns: 330px 1fr auto;
      gap: 18px;
      align-items: center;
      min-height: 64px;
      padding: 12px 18px;
      border: 1px solid rgba(213,221,216,.88);
      border-radius: 10px;
      background: rgba(255,255,255,.94);
      backdrop-filter: blur(12px);
      box-shadow: var(--shadow-panel);
      z-index: 30;
    }
    .app-brand { display: flex; align-items: center; gap: 10px; min-width: 0; }
    .app-mark {
      width: 36px;
      height: 36px;
      border-radius: 8px;
      background: #fffdf8;
      border: 1px solid rgba(15, 75, 66, .18);
      box-shadow: 0 4px 12px rgba(29, 37, 35, .08);
      display: grid;
      place-items: center;
      overflow: hidden;
    }
    .app-mark-img { width: 34px; height: 34px; object-fit: contain; display: block; }
    .app-name { font-weight: 900; line-height: 1.1; }
    .app-subtitle { color: var(--muted); font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .app-context { display: flex; gap: 10px; align-items: center; min-width: 0; }
    .app-context-item {
      border-left: 3px solid rgba(92,111,144,.35);
      padding-left: 10px;
      min-width: 0;
    }
    .app-context-item strong { display: block; font-size: 13px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .app-context-item span { color: var(--muted); font-size: 12px; }
    .app-top-actions { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; justify-content: flex-end; }
    .app-view-switch {
      display: inline-flex;
      gap: 4px;
      padding: 3px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: color-mix(in srgb, var(--panel) 82%, transparent);
    }
    .app-view-button {
      border: 0;
      background: transparent;
      color: var(--muted);
      border-radius: 6px;
      min-height: 30px;
      padding: 5px 9px;
      cursor: pointer;
      font-weight: 700;
      white-space: nowrap;
    }
    .app-view-button.active {
      background: var(--primary-bg);
      color: var(--primary-ink);
    }
    .studio-summary {
      margin-top: 14px;
      display: grid;
      grid-template-columns: minmax(260px, 1fr) minmax(360px, auto) minmax(128px, auto);
      gap: 14px;
      align-items: center;
      padding: 16px 18px;
      border: 1px solid rgba(213,221,216,.88);
      border-radius: 12px;
      background: linear-gradient(180deg, rgba(255,255,255,.97), rgba(250,252,249,.94));
      box-shadow: 0 12px 28px rgba(30,47,42,.08);
    }
    .studio-summary-title {
      display: grid;
      gap: 6px;
      min-width: 0;
    }
    .studio-summary-title h1 {
      margin: 0;
      font-size: 21px;
      line-height: 1.2;
      overflow-wrap: anywhere;
    }
    .studio-summary-meta {
      display: flex;
      gap: 8px;
      align-items: center;
      flex-wrap: wrap;
    }
    .studio-summary-metrics {
      display: grid;
      grid-template-columns: repeat(4, minmax(96px, 1fr));
      gap: 8px;
      min-width: 0;
    }
    .studio-metric {
      min-height: 62px;
      display: grid;
      align-content: center;
      gap: 3px;
      padding: 9px 11px;
      border: 1px solid rgba(213,221,216,.88);
      border-left: 4px solid #2b3035;
      border-radius: 9px;
      background: #f8fafc;
      min-width: 0;
    }
    .studio-metric strong {
      font-size: 23px;
      line-height: 1;
      letter-spacing: 0;
    }
    .studio-metric span {
      color: var(--muted);
      font-size: 12px;
      font-weight: 800;
    }
    .studio-metric.danger { border-left-color: var(--accent-red); background: var(--accent-red-soft); }
    .studio-metric.warning { border-left-color: var(--accent-orange); background: var(--accent-orange-soft); }
    .studio-metric.info { border-left-color: var(--accent-blue); background: var(--accent-blue-soft); }
    .studio-summary-actions { display: flex; justify-content: flex-end; gap: 8px; flex-wrap: wrap; }
    .studio-summary-actions .btn { min-height: 34px; padding: 7px 10px; }
    .compact-studio-summary { scroll-margin-top: 12px; }
    body[data-console-view="home"] .work-surface > :not(#producerTaskDeck):not(#actionFeedbackPanel):not(#projectOperationsGrid) {
      display: none !important;
    }
    body[data-console-view="home"] #producerTaskDeck {
      margin-top: 0 !important;
    }
    .shell {
      display: grid;
      grid-template-columns: minmax(320px, 34%) minmax(0, 1fr);
      gap: 16px;
      min-height: calc(100vh - 168px);
      height: auto;
      align-items: start;
      margin-top: 16px;
    }
    aside {
      border: 1px solid rgba(213,221,216,.88);
      border-radius: 12px;
      background: rgba(255,255,255,.93);
      box-shadow: var(--shadow-card);
      padding: 16px;
      overflow: visible;
    }
    .rail-header {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 12px;
      align-items: start;
      padding-bottom: 12px;
      margin-bottom: 12px;
      border-bottom: 1px solid rgba(213,221,216,.72);
    }
    .rail-title {
      margin: 0 0 6px;
      font-size: 17px;
      line-height: 1.2;
      letter-spacing: 0;
    }
    .rail-subtitle {
      margin: 0;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.55;
    }
    .rail-subtitle.compact {
      font-size: 12px;
      line-height: 1.35;
    }
    .rail-actions {
      display: flex;
      justify-content: flex-end;
      gap: 8px;
      flex-wrap: wrap;
    }
    main { padding: 0; overflow: visible; min-width: 0; }
    h1 { margin: 0 0 12px; font-size: 22px; letter-spacing: 0; }
    h2 { margin: 0 0 10px; font-size: 16px; }
    h3 { margin: 12px 0 8px; font-size: 14px; }
    .toolbar { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 14px; }
    .grid { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, .85fr); gap: 14px; align-items: start; }
    .panel {
      background: rgba(255,255,255,.96);
      border: 1px solid rgba(213,221,216,.88);
      box-shadow: var(--shadow-card);
      padding: 18px;
      border-radius: 10px;
      min-width: 0;
    }
    .low-priority-home-panel {
      border-color: rgba(213,221,216,.72);
      background: rgba(255,253,248,.72);
      box-shadow: 0 5px 14px rgba(30,47,42,.045);
    }
    .low-priority-home-panel .muted,
    .low-priority-home-panel .review-panel-summary,
    .low-priority-home-panel .suno-compact-hint {
      font-size: 12px;
      line-height: 1.42;
    }
    .low-priority-home-panel .review-hero,
    .low-priority-home-panel .home-panel-top {
      margin-bottom: 8px;
      padding: 8px 10px;
      background: rgba(255,255,255,.54);
    }
    .home-density-compact .low-priority-home-panel {
      padding: 14px;
    }
    .home-support-overview-drawer {
      display: block;
    }
    .home-support-overview-drawer > summary {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      cursor: pointer;
      list-style: none;
    }
    .home-support-overview-drawer > summary::-webkit-details-marker {
      display: none;
    }
    .home-support-overview-drawer h2,
    .home-support-overview-drawer h3 {
      margin-bottom: 4px;
    }
    .home-support-overview-body {
      display: grid;
      gap: 12px;
      margin-top: 12px;
    }
    .home-support-overview-body .dashboard,
    .home-support-overview-body .workflow-panel {
      padding: 12px;
      border: 1px solid rgba(213,221,216,.72);
      border-radius: 8px;
      background: rgba(255,255,255,.52);
    }
    .workspace-rail .panel {
      padding: 16px;
      border-radius: 10px;
      box-shadow: none;
      background: rgba(255,253,248,.86);
    }
    .compact-project-rail { scroll-margin-top: 12px; }
    .control-panel { border-color: rgba(213,221,216,.92); }
    .section-kicker {
      display: inline-flex;
      align-items: center;
      min-height: 22px;
      padding: 2px 8px;
      border-radius: 999px;
      border: 1px solid rgba(92,111,144,.24);
      background: var(--subtle-accent-bg);
      color: var(--subtle-accent-ink);
      font-size: 12px;
      font-weight: 700;
      margin-bottom: 8px;
    }
    .project-card {
      width: 100%;
      position: relative;
      text-align: left;
      border: 1px solid rgba(213,221,216,.8);
      background: #ffffff;
      border-radius: 7px;
      margin-bottom: 8px;
      overflow: hidden;
      padding: 0;
      cursor: pointer;
      transition: background .16s ease, border-color .16s ease, box-shadow .16s ease, opacity .16s ease;
    }
    .project-card:hover { background: var(--panel); border-color: var(--focus-border); box-shadow: 0 8px 22px rgba(30,47,42,.09); }
    .project-card.active,
    .project-card.current {
      background: #f7fbf8;
      border-color: rgba(31,122,85,.52);
      box-shadow: 0 12px 26px rgba(30,47,42,.13);
    }
    .project-card.current::before {
      content: "";
      position: absolute;
      left: 0;
      top: 0;
      bottom: 0;
      width: 4px;
      background: var(--green);
    }
    .project-card.secondary:not(.current) {
      background: rgba(255,255,255,.48);
      border-color: rgba(213,221,216,.58);
      box-shadow: none;
      opacity: .78;
    }
    .project-card.secondary:not(.current):hover {
      opacity: .95;
      background: rgba(255,255,255,.86);
    }
    .project-card.archived:not(.current) .project-name,
    .project-card.test:not(.current) .project-name {
      color: #42524d;
    }
    .project-card-main {
      display: grid;
      gap: 9px;
      padding: 11px 12px 10px;
    }
    .project-head {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 10px;
      align-items: start;
    }
    .project-status-stack {
      display: flex;
      flex-direction: column;
      align-items: flex-end;
      gap: 5px;
      min-width: 0;
    }
    .project-current-marker {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      max-width: 118px;
      min-height: 22px;
      padding: 2px 8px;
      border-radius: 999px;
      border: 1px solid rgba(31,122,85,.35);
      background: rgba(31,122,85,.10);
      color: var(--green);
      font-size: 11px;
      font-weight: 900;
      line-height: 1.2;
      text-align: center;
    }
    .project-name { font-weight: 900; overflow-wrap: anywhere; line-height: 1.25; font-size: 15px; }
    .project-meta { color: var(--muted); font-size: 12px; margin-top: 6px; display: flex; gap: 8px; flex-wrap: wrap; }
    .project-card-mini-meta {
      display: flex;
      gap: 5px;
      flex-wrap: wrap;
      min-width: 0;
    }
    .project-card-meta-pill {
      display: inline-flex;
      align-items: center;
      min-height: 21px;
      max-width: 100%;
      padding: 2px 7px;
      border-radius: 999px;
      border: 1px solid rgba(213,221,216,.7);
      background: rgba(245,250,246,.72);
      color: #56635f;
      font-size: 11px;
      font-weight: 800;
      overflow-wrap: anywhere;
    }
    .project-card-context {
      color: var(--muted);
      font-size: 11px;
      margin-top: 5px;
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
    }
    .project-card-context span {
      display: inline-flex;
      align-items: center;
      min-height: 20px;
      padding: 1px 6px;
      border-radius: 999px;
      background: rgba(245,250,246,.72);
      border: 1px solid rgba(213,221,216,.62);
      max-width: 100%;
      overflow-wrap: anywhere;
    }
    .project-note { color: #3c4b47; font-size: 12px; margin-top: 7px; }
    .project-recent { color: var(--muted); font-size: 12px; margin-top: 4px; overflow-wrap: anywhere; }
    .project-card-readable-summary {
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      gap: 6px;
      margin-top: 10px;
      padding: 8px;
      border: 1px solid rgba(213,221,216,.65);
      background: rgba(255,253,248,.58);
      border-radius: 7px;
    }
    .project-card-readable-summary.compact {
      gap: 5px;
      margin-top: 7px;
      padding: 0;
      border: 0;
      background: transparent;
    }
    .project-card-summary-line {
      display: grid;
      grid-template-columns: 52px minmax(0, 1fr);
      gap: 8px;
      align-items: start;
      min-width: 0;
    }
    .project-card-readable-summary.compact .project-card-summary-line {
      grid-template-columns: 42px minmax(0, 1fr);
      padding: 5px 7px;
      border: 1px solid rgba(213,221,216,.54);
      background: rgba(255,253,248,.42);
      border-radius: 6px;
    }
    .project-card-summary-line.learning {
      background: rgba(245,250,246,.62);
    }
    .project-card-summary-line span {
      color: var(--muted);
      font-size: 11px;
      font-weight: 800;
    }
    .project-card-summary-line strong {
      color: var(--ink);
      font-size: 13px;
      line-height: 1.35;
      overflow-wrap: anywhere;
    }
    .project-list-shell {
      display: grid;
      gap: 12px;
      padding-top: 2px;
    }
    .project-list-group {
      display: grid;
      gap: 8px;
      min-width: 0;
    }
    .project-list-group-head {
      display: flex;
      justify-content: space-between;
      align-items: start;
      gap: 10px;
      padding: 7px 2px 2px;
      color: var(--ink);
      border-bottom: 1px solid rgba(213,221,216,.7);
    }
    .project-list-group-head strong {
      display: block;
      font-size: 14px;
      line-height: 1.3;
    }
    .project-list-group-head .muted {
      font-size: 11px;
      margin-top: 2px;
    }
    .project-list-group-hint.compact {
      max-width: 220px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .project-list-item {
      display: grid;
      gap: 9px;
    }
    .project-title-block {
      display: grid;
      gap: 5px;
      min-width: 0;
    }
    .project-title-line {
      display: flex;
      gap: 8px;
      align-items: center;
      min-width: 0;
    }
    .project-stage-dot {
      flex: 0 0 auto;
      width: 8px;
      height: 8px;
      border-radius: 999px;
      background: rgba(31,122,85,.5);
      box-shadow: 0 0 0 3px rgba(31,122,85,.08);
    }
    .project-stage-meta {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
    }
    .project-stage-meta span + span::before {
      content: "·";
      margin-right: 6px;
      color: rgba(101,112,108,.68);
    }
    .project-list-row {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 10px;
      align-items: center;
      min-width: 0;
    }
    .project-list-stage {
      display: flex;
      gap: 6px;
      align-items: center;
      flex-wrap: wrap;
      color: var(--muted);
      font-size: 12px;
      margin-top: 4px;
    }
    .project-list-action {
      border: 1px solid rgba(31,122,85,.18);
      border-left: 4px solid rgba(31,122,85,.55);
      background: linear-gradient(180deg, rgba(245,250,246,.92), rgba(255,253,248,.76));
      border-radius: 8px;
      padding: 9px 10px;
      display: grid;
      gap: 4px;
      min-width: 0;
    }
    .project-card-next-action {
      margin-top: 0;
    }
    .project-list-action .project-action-label {
      display: inline-flex;
      align-items: center;
      width: fit-content;
      min-height: 20px;
      padding: 1px 7px;
      border-radius: 999px;
      background: rgba(31,122,85,.1);
      color: var(--green);
      font-size: 11px;
      font-weight: 900;
      margin-bottom: 2px;
    }
    .project-list-action span,
    .project-list-recent span {
      color: var(--muted);
      font-size: 11px;
      font-weight: 800;
    }
    .project-list-action strong,
    .project-list-recent strong {
      color: var(--ink);
      font-size: 13px;
      line-height: 1.35;
      overflow-wrap: anywhere;
    }
    .project-list-action strong {
      font-size: 14px;
      line-height: 1.38;
    }
    .project-list-recent {
      display: grid;
      gap: 3px;
      border: 1px solid rgba(213,221,216,.44);
      background: rgba(255,255,255,.42);
      border-radius: 6px;
      padding: 6px 8px;
      min-width: 0;
    }
    .project-list-recent strong {
      color: #42524d;
      font-weight: 700;
    }
    .project-card-footer {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 9px;
      align-items: center;
      padding: 8px 12px;
      border-top: 1px solid rgba(213,221,216,.55);
      background: rgba(250,252,249,.78);
      min-width: 0;
    }
    .project-card-footer .project-list-recent {
      border: 0;
      background: transparent;
      padding: 0;
    }
    .project-card-footer .project-list-recent strong {
      font-size: 12px;
      font-weight: 700;
    }
    .project-card-subline {
      min-width: 0;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.35;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .project-card-subline strong {
      color: #42524d;
      font-weight: 800;
    }
    .project-card-details {
      border: 1px solid rgba(213,221,216,.54);
      background: rgba(255,255,255,.44);
      border-radius: 6px;
      min-width: 0;
      margin: 0 12px 11px;
    }
    .project-card-details summary {
      cursor: pointer;
      display: flex;
      justify-content: space-between;
      gap: 8px;
      align-items: center;
      list-style: none;
      padding: 6px 8px;
      color: var(--muted);
      font-size: 12px;
      font-weight: 800;
    }
    .project-card-details summary::-webkit-details-marker { display: none; }
    .project-card-details summary::after {
      content: "展开";
      flex: 0 0 auto;
      color: var(--muted);
      font-size: 11px;
      font-weight: 900;
    }
    .project-card-details[open] summary::after { content: "收起"; }
    .project-card-detail-body {
      display: grid;
      gap: 6px;
      padding: 0 8px 8px;
    }
    .project-card-secondary-meta {
      display: grid;
      grid-template-columns: 60px minmax(0, 1fr);
      gap: 7px;
      align-items: start;
      border: 1px solid rgba(213,221,216,.54);
      background: rgba(255,253,248,.54);
      border-radius: 6px;
      padding: 6px 7px;
      min-width: 0;
    }
    .project-card-secondary-meta span {
      color: var(--muted);
      font-size: 11px;
      font-weight: 800;
    }
    .project-card-secondary-meta strong {
      color: var(--ink);
      font-size: 12px;
      line-height: 1.35;
      overflow-wrap: anywhere;
    }
    .project-card-grid { display: grid; gap: 7px; margin-top: 10px; }
    .project-card-row {
      border: 1px solid rgba(213,221,216,.65);
      background: rgba(255,253,248,.58);
      border-radius: 7px;
      padding: 7px 8px;
      min-width: 0;
    }
    .project-card-row span,
    .project-next span {
      display: block;
      color: var(--muted);
      font-size: 11px;
      margin-bottom: 2px;
    }
    .project-card-row strong,
    .project-next strong {
      display: block;
      color: var(--ink);
      font-size: 13px;
      line-height: 1.35;
      overflow-wrap: anywhere;
    }
    .project-next {
      border-left: 3px solid rgba(31,122,85,.42);
      background: rgba(245,250,246,.88);
      border-radius: 6px;
      padding: 7px 8px;
      margin-top: 8px;
      color: #263b35;
      font-size: 12px;
    }
    .project-primary-action {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 8px;
      align-items: center;
      border-left: 3px solid rgba(31,122,85,.48);
      background: rgba(245,250,246,.90);
      border-radius: 7px;
      padding: 8px 9px;
      margin-top: 8px;
    }
    .project-primary-copy {
      display: grid;
      gap: 3px;
      min-width: 0;
    }
    .project-primary-action span {
      color: var(--muted);
      font-size: 11px;
      font-weight: 800;
    }
    .project-primary-action strong {
      color: var(--ink);
      font-size: 13px;
      line-height: 1.35;
      overflow-wrap: anywhere;
    }
    .project-open-action {
      min-height: 30px;
      white-space: nowrap;
    }
    .project-count { margin: 10px 0; color: var(--muted); font-size: 12px; }
    .project-list-heading { margin-top: 16px; }
    .project-search { margin: 8px 0 10px; }
    .project-filter-panel {
      border: 1px solid rgba(213,221,216,.82);
      background: rgba(255,255,255,.62);
      border-radius: 8px;
      padding: 9px;
      display: grid;
      gap: 8px;
      margin: 10px 0 12px;
    }
    .project-filter-panel.compact {
      background: rgba(255,253,248,.72);
    }
    .project-filter-toolbar {
      display: grid;
      gap: 9px;
    }
    .project-filter-mode {
      border: 1px solid rgba(217,208,191,.72);
      background: rgba(255,255,255,.62);
      border-radius: 8px;
      padding: 10px;
      display: grid;
      gap: 9px;
    }
    .project-filter-group {
      display: grid;
      gap: 6px;
      min-width: 0;
    }
    .project-filter-head {
      display: flex;
      justify-content: space-between;
      gap: 8px;
      align-items: center;
      flex-wrap: wrap;
    }
    .project-filter-title {
      font-weight: 900;
      color: var(--ink);
      line-height: 1.2;
    }
    .project-filter-title-row {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    .project-filter-step {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-width: 22px;
      height: 22px;
      padding: 0 7px;
      border-radius: 999px;
      background: rgba(31,122,85,.1);
      border: 1px solid rgba(31,122,85,.2);
      color: var(--green);
      font-size: 12px;
      font-weight: 900;
    }
    .project-filter-hint {
      color: var(--muted);
      font-size: 12px;
      overflow-wrap: anywhere;
    }
    .project-filter-mini-hint {
      color: var(--muted);
      font-size: 12px;
      line-height: 1.25;
      overflow-wrap: anywhere;
    }
    .project-filter-main-row {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 8px;
      align-items: start;
    }
    .project-filter-advanced-label {
      color: var(--muted);
      font-size: 12px;
      font-weight: 800;
    }
    .project-filter-advanced-label strong {
      color: var(--ink);
      font-size: 13px;
    }
    .project-filter-summary {
      border-left: 3px solid rgba(31,122,85,.38);
      background: rgba(245,250,246,.86);
      border-radius: 6px;
      padding: 6px 8px;
      color: #33423d;
      font-size: 12px;
      overflow-wrap: anywhere;
    }
    .project-empty-state {
      display: grid;
      gap: 7px;
    }
    .project-empty-state .muted {
      line-height: 1.5;
    }
    .project-empty-compact {
      padding: 10px 11px;
      border-left-width: 3px;
      background: rgba(255,255,255,.64);
    }
    .project-empty-title {
      display: block;
      font-size: 13px;
      line-height: 1.35;
    }
    .project-empty-detail {
      color: var(--muted);
      font-size: 12px;
      line-height: 1.42;
    }
    .project-empty-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 2px;
    }
    .project-empty-action-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    .project-hidden-shortcuts {
      display: grid;
      gap: 8px;
      padding: 10px 11px;
      border: 1px dashed rgba(173,116,22,.35);
      border-radius: 8px;
      background: rgba(255,249,232,.55);
    }
    .project-hidden-shortcuts strong {
      display: block;
      font-size: 13px;
      line-height: 1.35;
    }
    .project-hidden-shortcut-actions {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
    }
    .filter-tabs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; margin: 0; }
    .project-progress-tabs {
      grid-template-columns: repeat(4, minmax(0, 1fr));
    }
    .project-progress-tabs button {
      min-height: 28px;
      font-size: 12px;
    }
    .project-progress-tabs button.active {
      background: var(--green);
      border-color: var(--green);
      color: #fffaf0;
    }
    .learning-filter-tabs { grid-template-columns: repeat(2, 1fr); }
    .learning-filter-tabs button { min-height: 28px; font-size: 12px; }
    .secondary-filter-tabs { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .project-more-filter-body { border-top: 1px solid rgba(213,221,216,.62); padding-top: 9px; }
    .learning-filter-details {
      border: 1px solid rgba(213,221,216,.82);
      border-radius: 8px;
      background: rgba(255,253,248,.62);
      padding: 0;
    }
    .learning-filter-details:not([open]) {
      background: rgba(255,253,248,.42);
    }
    .learning-filter-details.compact {
      background: rgba(245,250,246,.52);
    }
    .learning-filter-details.nested {
      background: rgba(255,255,255,.42);
      box-shadow: none;
    }
    .learning-filter-details.nested summary {
      padding: 7px 8px;
    }
    .learning-filter-details summary {
      display: flex;
      justify-content: space-between;
      gap: 8px;
      align-items: center;
      cursor: pointer;
      padding: 7px 9px;
      list-style: none;
    }
    .learning-filter-details summary::-webkit-details-marker { display: none; }
    .learning-filter-details summary::after {
      content: "展开";
      color: var(--muted);
      font-size: 12px;
      font-weight: 800;
    }
    .learning-filter-details[open] summary::after { content: "收起"; }
    .learning-filter-body {
      display: grid;
      gap: 8px;
      padding: 0 9px 9px;
    }
    .filter-tabs button {
      min-height: 30px;
      border-radius: 7px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,.76);
      cursor: pointer;
      color: var(--ink);
    }
    .filter-tabs button.active { background: var(--primary-bg); color: var(--primary-ink); border-color: var(--primary-bg); }
    @media (max-width: 1280px) and (min-width: 1001px) {
      .shell.compact-home-shell { grid-template-columns: minmax(280px, 30%) minmax(0, 1fr); gap: 12px; }
      .workspace-rail.compact-project-rail { padding: 12px; }
      .compact-project-rail .rail-header { gap: 8px; padding-bottom: 10px; margin-bottom: 10px; }
      .compact-project-rail .rail-title { font-size: 16px; margin-bottom: 0; }
      .compact-project-rail .rail-subtitle,
      .compact-project-rail .create-form-subtitle,
      .compact-project-rail .project-filter-hint,
      .compact-project-rail .project-list-recent { display: none; }
      .compact-project-rail .panel,
      .compact-project-rail .project-filter-panel,
      .compact-project-rail .project-filter-mode { padding: 10px; }
      .compact-project-rail .brief-import-card { padding: 8px; }
      .compact-project-rail .project-search { margin: 6px 0 8px; }
      .compact-project-rail .project-list-heading { margin-top: 12px; margin-bottom: 8px; font-size: 15px; }
      .compact-project-rail .project-filter-panel { gap: 7px; margin: 8px 0 10px; }
      .compact-project-rail .project-filter-toolbar { gap: 7px; }
      .compact-project-rail .project-progress-tabs,
      .compact-project-rail .filter-tabs { gap: 5px; }
      .compact-project-rail .project-card { padding: 0; margin-bottom: 6px; }
      .compact-project-rail .project-card-main { padding: 9px 10px 8px; }
      .compact-project-rail .project-card-footer { padding: 7px 10px; grid-template-columns: minmax(0, 1fr); }
      .compact-project-rail .project-list-shell { gap: 9px; }
      .compact-project-rail .project-list-action { padding: 7px 8px; }
      .compact-project-rail .project-card-details summary { padding: 5px 7px; }
      .compact-project-rail .project-card-grid,
      .compact-project-rail .project-card-readable-summary { display: none; }
      .compact-project-rail .project-primary-action { padding: 7px 8px; margin-top: 7px; grid-template-columns: minmax(0, 1fr); }
      .compact-project-rail .project-open-action { justify-self: start; }
    }
    .muted { color: var(--muted); font-size: 12px; }
    .status { display: inline-flex; align-items: center; gap: 6px; padding: 3px 8px; border-radius: 999px; border: 1px solid var(--line); font-size: 12px; }
    .status.ready { color: var(--green); border-color: rgba(31,122,85,.35); background: rgba(31,122,85,.08); }
    .status.waiting { color: var(--yellow); border-color: rgba(173,116,22,.35); background: rgba(173,116,22,.09); }
    .status.blocked { color: var(--red); border-color: rgba(180,59,53,.35); background: rgba(180,59,53,.09); }
    .status.idle { color: var(--gray); }
    .btn {
      border: 1px solid #c7d0cb;
      background: #ffffff;
      color: var(--ink);
      padding: 8px 10px;
      border-radius: 7px;
      cursor: pointer;
      min-height: 36px;
      max-width: 100%;
      white-space: normal;
      box-shadow: 0 1px 2px rgba(37,47,58,.04);
    }
    .btn:hover { border-color: var(--hover-border); background: var(--hover-bg); box-shadow: var(--shadow-button); transform: translateY(-1px); }
    .btn:focus-visible,
    .chip:focus-visible,
    .app-view-button:focus-visible,
    .filter-tabs button:focus-visible,
    input:focus-visible,
    textarea:focus-visible,
    select:focus-visible {
      outline: none;
      border-color: var(--focus-border);
      box-shadow: var(--focus-ring);
    }
    .btn.primary { background: var(--primary-bg); color: var(--primary-ink); border-color: var(--primary-bg); }
    .btn.danger { border-color: rgba(180,59,53,.45); color: var(--red); }
    .btn.small { min-height: 28px; padding: 4px 8px; font-size: 12px; }
    .help-wrap { display: inline-flex; align-items: center; gap: 4px; position: relative; min-width: 0; max-width: 100%; }
    .help-icon {
      width: 19px;
      height: 19px;
      border-radius: 999px;
      border: 1px solid rgba(101,112,108,.45);
      background: var(--paper);
      color: #3c4b47;
      display: inline-grid;
      place-items: center;
      font-size: 12px;
      font-weight: 800;
      cursor: help;
      padding: 0;
      line-height: 1;
    }
    .help-pop {
      display: none;
      position: absolute;
      z-index: 20;
      left: 0;
      top: calc(100% + 7px);
      width: min(300px, 78vw);
      border: 1px solid rgba(126,112,86,.38);
      background: var(--paper);
      color: var(--ink);
      box-shadow: 0 14px 30px rgba(30,47,42,.18);
      border-radius: 8px;
      padding: 9px 10px;
      font-size: 12px;
      font-weight: 400;
      text-align: left;
      white-space: normal;
      overflow-wrap: anywhere;
    }
    .help-icon:hover + .help-pop,
    .help-icon:focus + .help-pop { display: block; }
    .field { margin-bottom: 10px; }
    .field label { display: block; margin-bottom: 4px; color: var(--muted); font-size: 12px; }
    input, textarea, select {
      width: 100%;
      border: 1px solid var(--line);
      background: #fffdf8;
      color: var(--ink);
      border-radius: 7px;
      padding: 9px;
      outline: none;
    }
    textarea { min-height: 130px; resize: vertical; }
    .actions { display: flex; gap: 8px; flex-wrap: wrap; }
    .project-operations-panel { box-shadow: 0 8px 22px rgba(30,47,42,.06); }
    .project-operations-drawer { display: grid; gap: 10px; }
    .project-operations-drawer summary {
      cursor: pointer;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      list-style: none;
      border: 1px solid rgba(217,208,191,.74);
      background: rgba(255,253,248,.70);
      border-radius: 8px;
      padding: 10px;
    }
    .project-operations-drawer summary::-webkit-details-marker { display: none; }
    .project-operations-drawer summary h2 { margin: 0 0 2px; }
    .project-operations-body { display: grid; gap: 10px; padding-top: 10px; }
    .project-operations-empty-hint {
      display: grid;
      gap: 9px;
      padding: 10px;
      border: 1px dashed rgba(92,111,144,.28);
      border-radius: 8px;
      background: rgba(245,250,246,.58);
    }
    .project-operations-mini-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 150px), 1fr));
      gap: 8px;
    }
    .project-operations-mini-card {
      border: 1px solid rgba(213,221,216,.72);
      border-radius: 7px;
      background: rgba(255,255,255,.72);
      padding: 8px;
      min-width: 0;
    }
    .project-operations-mini-card strong { display: block; margin-bottom: 3px; }
    .project-operations-section-title {
      margin: 2px 0 0;
      color: var(--muted);
      font-size: 12px;
      font-weight: 900;
      letter-spacing: 0;
    }
    .action-groups { display: grid; gap: 10px; }
    .action-group {
      border: 1px solid rgba(217,208,191,.72);
      background: rgba(255,255,255,.74);
      border-radius: 8px;
      padding: 10px;
      display: grid;
      gap: 8px;
      min-width: 0;
    }
    .action-group.ready { border-color: rgba(31,122,85,.25); background: rgba(245,250,246,.86); }
    .action-group.waiting { border-color: rgba(173,116,22,.30); background: rgba(255,249,232,.78); }
    .action-group.blocked { border-color: rgba(180,59,53,.28); background: rgba(255,247,240,.78); }
    .action-group-head {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: flex-start;
      flex-wrap: wrap;
    }
    .action-group-title { font-weight: 800; }
    .action-group-buttons { display: flex; gap: 8px; flex-wrap: wrap; }
    .action-group-empty { color: var(--muted); font-size: 12px; }
    .suno-generate-control {
      display: grid;
      grid-template-columns: minmax(120px, 170px) auto;
      gap: 8px;
      align-items: end;
      padding: 9px;
      border: 1px solid rgba(173,116,22,.28);
      border-radius: 8px;
      background: rgba(255,249,232,.58);
      max-width: 430px;
    }
    .suno-generate-control .field { margin-bottom: 0; }
    .suno-generate-control input { min-height: 36px; }
    .list { display: grid; gap: 8px; }
    .row {
      display: grid;
      grid-template-columns: 70px 1fr auto;
      gap: 10px;
      align-items: center;
      padding: 8px 0;
      border-bottom: 1px solid rgba(217,208,191,.65);
    }
    .path { overflow-wrap: anywhere; word-break: break-word; color: #32413d; font-size: 12px; min-width: 0; max-width: 100%; }
    pre {
      white-space: pre-wrap;
      word-break: break-word;
      background: #27251f;
      color: #f8edd8;
      border-radius: 8px;
      padding: 12px;
      max-height: 260px;
      overflow: auto;
    }
    .topline {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 12px;
      align-items: start;
      margin-bottom: 14px;
      padding: 16px;
      border: 1px solid rgba(213,221,216,.88);
      border-radius: 10px;
      background: linear-gradient(180deg, rgba(255,255,255,.94), rgba(250,252,249,.86));
      box-shadow: var(--shadow-card);
    }
    .project-workspace-stage {
      display: grid;
      gap: 14px;
      align-content: start;
    }
    .project-workspace-stage .topline,
    .project-workspace-stage .task-deck {
      margin-bottom: 0;
    }
    .project-dossier-card {
      padding: 14px 16px;
      border-color: rgba(213,221,216,.78);
      background: linear-gradient(180deg, rgba(255,255,255,.96), rgba(248,251,250,.9));
      box-shadow: 0 8px 22px rgba(30,47,42,.055);
    }
    .project-detail-head {
      display: grid;
      gap: 8px;
      min-width: 0;
    }
    .project-detail-kicker {
      color: var(--muted);
      font-size: 12px;
      font-weight: 800;
    }
    .project-detail-title-line {
      display: flex;
      gap: 8px;
      align-items: center;
      min-width: 0;
    }
    .project-detail-dot {
      flex: 0 0 auto;
      width: 9px;
      height: 9px;
      border-radius: 999px;
      background: rgba(31,122,85,.55);
      box-shadow: 0 0 0 4px rgba(31,122,85,.08);
    }
    .project-detail-title-line h1 {
      margin: 0;
      line-height: 1.2;
      overflow-wrap: anywhere;
    }
    .project-detail-meta {
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 6px;
      color: var(--muted);
      font-size: 12px;
    }
    .project-detail-meta span + span::before {
      content: "·";
      margin-right: 6px;
      color: rgba(101,112,108,.68);
    }
    .project-detail-path {
      max-width: min(100%, 760px);
      color: var(--muted);
      font-size: 12px;
      overflow-wrap: anywhere;
      border: 1px solid rgba(213,221,216,.58);
      background: rgba(255,255,255,.48);
      border-radius: 7px;
      padding: 6px 8px;
    }
    .project-detail-actions {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      margin-top: 2px;
    }
    .project-detail-status {
      display: flex;
      justify-content: flex-end;
      min-width: 0;
    }
    .cards { display: grid; grid-template-columns: repeat(4, minmax(120px, 1fr)); gap: 10px; margin-bottom: 14px; }
    .metric { border: 1px solid var(--line); background: rgba(255,255,255,.82); padding: 10px; border-radius: 8px; }
    .metric strong { display: block; font-size: 18px; }
    .setup-strip { display: grid; grid-template-columns: repeat(5, minmax(120px, 1fr)); gap: 8px; margin-bottom: 14px; }
    .setup-pill {
      border: 1px solid var(--line);
      background: rgba(255,255,255,.82);
      border-radius: 8px;
      padding: 9px;
      cursor: pointer;
      min-height: 74px;
      text-align: left;
    }
    .setup-pill:hover { background: var(--hover-bg); border-color: var(--hover-border); }
    .setup-pill strong { display: block; margin-bottom: 4px; }
    .setup-pill.ready { border-color: rgba(31,122,85,.32); background: rgba(245,250,246,.96); }
    .setup-pill.waiting { border-color: rgba(173,116,22,.35); background: rgba(255,249,232,.95); }
    .setup-pill.blocked { border-color: rgba(180,59,53,.34); background: rgba(255,247,240,.95); }
    .setup-center { display: grid; gap: 12px; }
    .settings-home-head {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: flex-start;
      flex-wrap: wrap;
      margin-bottom: 10px;
    }
    .settings-home-grid { grid-template-columns: repeat(auto-fit, minmax(min(100%, 150px), 1fr)); }
    .settings-home-card { min-height: 132px; align-content: start; }
    .settings-home-card .actions { margin-top: auto; }
    .setup-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr)); gap: 10px; align-items: start; }
    .setup-item {
      border: 1px solid rgba(217,208,191,.72);
      background: rgba(255,255,255,.76);
      border-radius: 8px;
      padding: 10px;
      display: grid;
      gap: 7px;
      min-width: 0;
      overflow: hidden;
    }
    .setup-item-head { display: flex; justify-content: space-between; gap: 10px; align-items: center; flex-wrap: wrap; min-width: 0; }
    .checklist { display: grid; gap: 7px; }
    .check-row {
      display: grid;
      grid-template-columns: 22px 1fr auto;
      gap: 8px;
      align-items: center;
      padding: 7px 0;
      border-bottom: 1px solid rgba(217,208,191,.55);
    }
    .check-row:last-child { border-bottom: 0; }
    .checkmark {
      width: 18px;
      height: 18px;
      border-radius: 999px;
      border: 1px solid var(--line);
      display: inline-grid;
      place-items: center;
      font-size: 12px;
      color: var(--muted);
      background: #fffdf8;
    }
    .checkmark.done { background: var(--green); color: #fffaf0; border-color: var(--green); }
    .guide-box { border: 1px solid var(--line); border-radius: 8px; padding: 10px; background: #fffdf8; }
    .health-list { display: grid; gap: 7px; }
    .health-row {
      display: grid;
      grid-template-columns: 92px 72px 1fr;
      gap: 8px;
      align-items: start;
      padding: 7px 0;
      border-bottom: 1px solid rgba(217,208,191,.55);
    }
    .health-row:last-child { border-bottom: 0; }
    .health-detail { color: var(--muted); font-size: 12px; overflow-wrap: anywhere; }
    .model-config-grid { display: grid; grid-template-columns: repeat(2, minmax(240px, 1fr)); gap: 10px; margin-top: 10px; }
    .model-card { border: 1px solid rgba(217,208,191,.72); background: rgba(255,253,248,.76); border-radius: 8px; padding: 10px; display: grid; gap: 8px; }
    .model-card-head { display: flex; justify-content: space-between; gap: 10px; align-items: start; }
    .model-card summary { cursor: pointer; font-weight: 800; }
    .model-form { display: grid; gap: 8px; margin-top: 8px; }
    .model-state-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
    .model-state-item { border: 1px solid rgba(213,221,216,.78); background: rgba(255,255,255,.52); border-radius: 8px; padding: 8px; display: grid; gap: 5px; min-width: 0; }
    .model-state-item strong { display: flex; flex-wrap: wrap; gap: 5px; align-items: center; min-width: 0; }
    .model-state-item small { color: var(--muted); font-size: 12px; line-height: 1.35; overflow-wrap: anywhere; }
    .model-setup-guide { border: 1px solid rgba(31,122,85,.18); background: rgba(31,122,85,.045); border-radius: 8px; padding: 10px; display: grid; gap: 9px; }
    .model-guide-head { display: flex; justify-content: space-between; gap: 10px; align-items: baseline; flex-wrap: wrap; }
    .model-guide-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
    .model-guide-item { border: 1px solid rgba(213,221,216,.82); background: rgba(255,253,248,.76); border-radius: 8px; padding: 8px; min-width: 0; }
    .model-guide-item p { margin: 4px 0 0; font-size: 12px; color: #3c4b47; overflow-wrap: anywhere; }
    .model-guide-errors summary { cursor: pointer; font-weight: 800; font-size: 12px; }
    .model-guide-errors ul { margin: 6px 0 0; padding-left: 18px; color: #3c4b47; font-size: 12px; }
    .model-form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
    .model-steps { margin: 0; padding-left: 18px; color: #3c4b47; font-size: 12px; }
    .routing-panel { display: grid; gap: 10px; }
    .routing-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr)); gap: 10px; min-width: 0; }
    .routing-card {
      border: 1px solid rgba(217,208,191,.72);
      background: rgba(255,253,248,.76);
      border-radius: 8px;
      padding: 10px;
      display: grid;
      gap: 8px;
      min-width: 0;
    }
    .routing-card-head { display: flex; justify-content: space-between; gap: 10px; align-items: start; min-width: 0; }
    .routing-card-head > div { min-width: 0; }
    .routing-card select { width: 100%; }
    .routing-model { color: #25443b; font-size: 12px; overflow-wrap: anywhere; }
    .task-deck {
      margin-bottom: 14px;
      border-color: rgba(31,122,85,.22);
      border-radius: 12px;
      padding: 16px;
      background: linear-gradient(180deg, rgba(255,253,248,.98), rgba(246,250,247,.92));
      box-shadow: 0 12px 28px rgba(30,47,42,.075);
    }
    .task-command-center {
      padding: 18px;
      border-color: rgba(31,122,85,.3);
      background:
        linear-gradient(135deg, rgba(31,122,85,.06), rgba(255,255,255,.4) 38%, rgba(255,248,232,.44)),
        linear-gradient(180deg, rgba(255,253,248,.98), rgba(246,250,247,.94));
      box-shadow: 0 14px 34px rgba(30,47,42,.09);
    }
    .task-deck-head {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 12px;
      align-items: start;
      margin-bottom: 10px;
      padding-bottom: 10px;
      border-bottom: 1px solid rgba(213,221,216,.68);
    }
    .task-command-head {
      margin-bottom: 14px;
      padding-bottom: 12px;
      border-bottom-color: rgba(31,122,85,.16);
    }
    .task-deck-head h2 { margin-bottom: 3px; font-size: 17px; }
    .task-deck-head .muted { max-width: 620px; }
    .task-grid {
      display: grid;
      grid-template-columns: minmax(0, 1.25fr) minmax(220px, .75fr) minmax(220px, .75fr);
      gap: 10px;
      align-items: stretch;
    }
    .task-decision-layout {
      display: grid;
      grid-template-columns: minmax(0, 1.55fr) minmax(236px, .72fr);
      gap: 10px;
      align-items: stretch;
    }
    .task-side-stack {
      display: grid;
      gap: 8px;
      align-content: start;
    }
    .task-card {
      border: 1px solid rgba(217,208,191,.76);
      background: rgba(255,255,255,.68);
      border-radius: 10px;
      padding: 10px;
      min-width: 0;
      display: grid;
      gap: 7px;
      align-content: start;
    }
    .task-card.primary {
      border-color: rgba(31,122,85,.28);
      background: linear-gradient(180deg, rgba(247,251,248,.94), rgba(255,253,248,.82));
    }
    .task-command-center .task-card.primary {
      background: linear-gradient(180deg, rgba(255,255,255,.9), rgba(247,251,248,.86));
      box-shadow: 0 10px 26px rgba(30,47,42,.07);
    }
    .task-card.compact {
      padding: 9px;
      gap: 6px;
      box-shadow: none;
    }
    .task-command-center .task-card.compact {
      border-color: rgba(217,208,191,.62);
      background: rgba(255,255,255,.56);
    }
    .task-switch-notice {
      border: 1px solid rgba(214,148,43,.32);
      background: rgba(255,248,232,.78);
      border-radius: 9px;
      padding: 10px;
      margin-bottom: 10px;
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 10px;
      align-items: center;
    }
    .task-switch-notice strong,
    .task-switch-notice .muted { overflow-wrap: anywhere; }
    .task-focus-card {
      position: relative;
      overflow: hidden;
      padding-left: 14px;
    }
    .task-command-center .task-focus-card {
      padding: 14px 14px 14px 18px;
    }
    .task-focus-card::before {
      content: "";
      position: absolute;
      left: 0;
      top: 0;
      bottom: 0;
      width: 3px;
      background: rgba(31,122,85,.58);
    }
    .task-focus-head {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 10px;
      align-items: start;
      min-width: 0;
    }
    .task-project-meta {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      align-items: center;
      color: var(--muted);
      font-size: 12px;
      margin-top: 4px;
    }
    .task-project-meta span + span::before {
      content: "·";
      margin-right: 6px;
      color: rgba(101,112,108,.68);
    }
    .task-next-panel {
      border: 1px solid rgba(31,122,85,.18);
      border-left: 4px solid rgba(31,122,85,.55);
      background: linear-gradient(180deg, rgba(245,250,246,.92), rgba(255,253,248,.76));
      border-radius: 8px;
      padding: 9px 10px;
      display: grid;
      gap: 4px;
      min-width: 0;
    }
    .task-command-center .task-next-panel {
      margin-top: 2px;
      background: linear-gradient(180deg, rgba(245,250,246,.98), rgba(255,253,248,.86));
    }
    .task-next-panel strong {
      font-size: 14px;
      line-height: 1.38;
      overflow-wrap: anywhere;
    }
    .task-focus-meta {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 7px;
    }
    .task-focus-meta-item {
      border: 1px solid rgba(217,208,191,.46);
      background: rgba(255,255,255,.46);
      border-radius: 7px;
      padding: 7px;
      min-width: 0;
    }
    .task-focus-meta-item strong { display: block; margin-top: 3px; overflow-wrap: anywhere; color: #42524d; font-weight: 700; }
    .task-label {
      color: var(--muted);
      font-size: 12px;
      font-weight: 700;
    }
    .task-title {
      font-size: 17px;
      line-height: 1.25;
      font-weight: 900;
      overflow-wrap: anywhere;
    }
    .task-note {
      color: #3c4b47;
      font-size: 13px;
      overflow-wrap: anywhere;
    }
    .task-mini-grid { display: grid; gap: 7px; }
    .task-mini-grid.two-col {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    .task-mini {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 7px;
      align-items: center;
      border-top: 1px solid rgba(217,208,191,.58);
      padding-top: 6px;
      min-width: 0;
    }
    .task-mini:first-child { border-top: 0; padding-top: 0; }
    .task-mini strong { overflow-wrap: anywhere; }
    .task-mini-note { grid-column: 1 / -1; color: var(--muted); font-size: 11px; font-weight: 600; }
    .task-command-center .task-mini {
      padding-top: 5px;
    }
    .onboarding-panel {
      margin-bottom: 14px;
      border-color: rgba(92,111,144,.24);
      background: linear-gradient(180deg, rgba(248,251,250,.96), rgba(255,253,248,.92));
    }
    .onboarding-panel.collapsed {
      padding: 11px 13px;
      box-shadow: 0 8px 22px rgba(30,47,42,.07);
    }
    .onboarding-head {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      align-items: flex-start;
      flex-wrap: wrap;
      margin-bottom: 10px;
    }
    .onboarding-panel.collapsed .onboarding-head { margin-bottom: 0; }
    .onboarding-collapsed {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      align-items: center;
      flex-wrap: wrap;
      width: 100%;
    }
    .onboarding-collapsed-title {
      font-weight: 900;
      margin-bottom: 3px;
    }
    .onboarding-collapsed-meta {
      display: flex;
      gap: 8px;
      align-items: center;
      flex-wrap: wrap;
    }
    .onboarding-steps {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 170px), 1fr));
      gap: 8px;
    }
    .onboarding-step {
      border: 1px solid rgba(217,208,191,.72);
      background: rgba(255,255,255,.78);
      border-radius: 8px;
      padding: 9px;
      min-width: 0;
      display: grid;
      gap: 6px;
      align-content: start;
    }
    .onboarding-step.done {
      border-color: rgba(31,122,85,.32);
      background: rgba(245,250,246,.92);
    }
    .onboarding-step strong { overflow-wrap: anywhere; }
    .dashboard { margin-bottom: 14px; }
    .dashboard-grid { display: grid; grid-template-columns: repeat(4, minmax(150px, 1fr)); gap: 10px; }
    .dash-card {
      border: 1px solid var(--line);
      background: #ffffff;
      border-radius: 8px;
      padding: 11px;
      min-height: 112px;
      cursor: pointer;
    }
    .dash-card:hover { border-color: rgba(31,122,85,.44); background: #f5faf6; }
    .dash-card strong { display: block; font-size: 24px; line-height: 1; margin: 6px 0 8px; }
    .dash-list { display: grid; gap: 5px; }
    .dash-link {
      border: 0;
      background: transparent;
      color: #25443b;
      padding: 0;
      text-align: left;
      cursor: pointer;
      font-size: 12px;
      overflow-wrap: anywhere;
    }
    .artifact-groups { display: grid; gap: 10px; }
    .artifact-layer-stack { display: grid; gap: 10px; min-width: 0; }
    .artifact-layer {
      border: 1px solid rgba(213,221,216,.82);
      background: rgba(255,253,248,.72);
      border-radius: 8px;
      padding: 10px;
      min-width: 0;
    }
    .artifact-layer[open] { background: rgba(255,255,255,.9); }
    .artifact-layer > summary {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 10px;
      align-items: center;
      cursor: pointer;
      list-style: none;
    }
    .artifact-layer > summary::-webkit-details-marker { display: none; }
    .artifact-layer-title { font-weight: 900; overflow-wrap: anywhere; }
    .artifact-layer-hint { color: var(--muted); font-size: 12px; margin-top: 3px; }
    .artifact-layer-body { margin-top: 10px; display: grid; gap: 10px; }
    .artifact-layer-current { border-color: rgba(31,122,85,.38); }
    .artifact-layer-history { border-color: rgba(92,111,144,.24); }
    .artifact-layer-debug { background: rgba(245,248,245,.55); }
    .artifact-cabinet { display: grid; gap: 10px; min-width: 0; max-width: 100%; overflow: hidden; }
    .artifact-overview-strip {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 150px), 1fr));
      gap: 8px;
    }
    .artifact-latest-card {
      border: 1px solid rgba(31,122,85,.22);
      background: rgba(245,250,246,.82);
      border-radius: 8px;
      padding: 9px;
      min-width: 0;
      display: grid;
      gap: 5px;
    }
    .artifact-latest-card strong {
      display: block;
      overflow-wrap: anywhere;
      line-height: 1.25;
    }
    .artifact-latest-card .path {
      font-size: 11px;
      max-height: 34px;
      overflow: hidden;
    }
    .artifact-cabinet-summary {
      border-left: 3px solid rgba(31,122,85,.42);
      background: rgba(245,250,246,.72);
      border-radius: 7px;
      padding: 8px 10px;
      color: #33423d;
      font-size: 12px;
    }
    .artifact-group {
      border: 1px solid rgba(217,208,191,.72);
      background: rgba(255,255,255,.78);
      border-radius: 8px;
      overflow: hidden;
      min-width: 0;
    }
    .artifact-group-head {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: center;
      padding: 9px 10px;
      background: rgba(245,248,245,.92);
      border-bottom: 1px solid rgba(217,208,191,.72);
    }
    .artifact-group-title { font-weight: 800; }
    .artifact-purpose { margin-top: 2px; max-width: 520px; }
    .artifact-action {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      justify-content: flex-end;
    }
    .artifact-empty { padding: 9px 10px; color: var(--muted); font-size: 12px; }
    .artifact-more-note {
      border-top: 1px solid rgba(217,208,191,.5);
      padding: 8px 10px;
      color: var(--muted);
      font-size: 12px;
      background: rgba(245,248,245,.62);
    }
    .artifact-row {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 10px;
      align-items: center;
      padding: 9px 10px;
      border-bottom: 1px solid rgba(217,208,191,.5);
      min-width: 0;
    }
    .artifact-row:last-child { border-bottom: 0; }
    .artifact-row > div { min-width: 0; }
    .artifact-name { font-weight: 700; overflow-wrap: anywhere; word-break: break-word; }
    .recovery-card {
      border: 1px solid rgba(180,59,53,.28);
      background: rgba(255,247,240,.92);
      border-radius: 8px;
      padding: 10px;
      margin: 10px 0;
      display: grid;
      gap: 8px;
    }
    .recovery-card.waiting {
      border-color: rgba(173,116,22,.32);
      background: rgba(255,249,232,.92);
    }
    .recovery-title { display: flex; justify-content: space-between; gap: 10px; align-items: center; }
    .recovery-title strong { font-size: 14px; }
    .recovery-list { margin: 0; padding-left: 18px; color: #3c4b47; font-size: 12px; }
    .recovery-detail {
      max-height: 90px;
      overflow: auto;
      border: 1px solid rgba(217,208,191,.7);
      border-radius: 7px;
      padding: 8px;
      background: rgba(255,255,255,.76);
      color: #5a4641;
      font-size: 12px;
      white-space: pre-wrap;
      word-break: break-word;
    }
    .wizard-steps { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; margin-bottom: 10px; }
    .wizard-step {
      border: 1px solid var(--line);
      background: rgba(255,255,255,.76);
      color: var(--muted);
      border-radius: 7px;
      min-height: 30px;
      cursor: pointer;
      font-size: 12px;
      font-weight: 800;
    }
    .wizard-step.active { background: var(--primary-bg); border-color: var(--primary-bg); color: var(--primary-ink); }
    .wizard-page { display: none; }
    .wizard-page.active { display: block; }
    .create-form-head {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: start;
      padding-bottom: 10px;
      border-bottom: 1px solid rgba(213,221,216,.68);
    }
    .create-form-head h2 { margin: 0 0 3px; font-size: 16px; }
    .create-form-subtitle {
      color: var(--muted);
      font-size: 12px;
      line-height: 1.45;
    }
    .brief-import-card {
      border: 1px solid rgba(31,122,85,.18);
      background: rgba(245,250,246,.64);
      border-radius: 9px;
      padding: 9px;
      display: grid;
      gap: 7px;
    }
    .brief-import-head {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 8px;
      align-items: start;
      min-width: 0;
    }
    .brief-import-head strong {
      display: block;
      line-height: 1.25;
      overflow-wrap: anywhere;
    }
    .brief-import-head .muted {
      margin-top: 3px;
      line-height: 1.42;
    }
    .brief-import-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .brief-import-row input[type="file"] {
      min-width: min(100%, 180px);
      flex: 1 1 180px;
      border: 1px solid rgba(217,208,191,.72);
      background: rgba(255,253,248,.76);
      border-radius: 7px;
      padding: 6px;
      min-height: 32px;
    }
    .brief-import-status {
      font-size: 12px;
      color: var(--muted);
      overflow-wrap: anywhere;
      padding: 6px 8px;
      border-radius: 7px;
      background: rgba(255,253,248,.62);
      border: 1px solid rgba(217,208,191,.56);
    }
    .control-panel {
      display: grid;
      gap: 12px;
    }
    [data-ui="create-project-drawer"] {
      gap: 0;
      padding: 0;
      overflow: hidden;
    }
    [data-ui="create-project-drawer"][open] {
      display: grid;
      gap: 12px;
      padding: 16px;
    }
    [data-ui="create-project-drawer"]:not([open]) {
      display: block;
      padding: 0;
    }
    .create-project-summary {
      cursor: pointer;
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 10px;
      align-items: start;
      list-style: none;
      padding: 14px 16px;
      min-width: 0;
    }
    .create-project-summary::-webkit-details-marker { display: none; }
    .create-project-summary::after {
      content: "展开";
      align-self: center;
      min-height: 24px;
      padding: 3px 9px;
      border-radius: 999px;
      border: 1px solid rgba(31,122,85,.24);
      background: rgba(31,122,85,.08);
      color: var(--green);
      font-size: 12px;
      font-weight: 900;
      line-height: 1.35;
    }
    [data-ui="create-project-drawer"][open] .create-project-summary {
      margin: -16px -16px 0;
      border-bottom: 1px solid rgba(213,221,216,.68);
    }
    [data-ui="create-project-drawer"][open] .create-project-summary::after { content: "收起"; }
    .create-project-summary h2 { margin: 0 0 3px; font-size: 16px; }
    .create-project-summary-line {
      display: flex;
      gap: 8px;
      align-items: center;
      flex-wrap: wrap;
      min-width: 0;
    }
    .create-project-summary-line h2 { margin: 0; }
    .create-project-summary-line span {
      color: var(--muted);
      font-size: 12px;
      font-weight: 800;
    }
    .control-panel .field { margin-bottom: 9px; }
    .control-panel .field label {
      font-weight: 800;
      color: #46544f;
    }
    .control-panel input,
    .control-panel textarea,
    .control-panel select {
      min-height: 34px;
      background: rgba(255,253,248,.92);
    }
    .control-panel textarea { min-height: 104px; }
    .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
    .wizard-preview { min-height: 220px; }
    .field.compact textarea { min-height: 76px; }
    .rating-grid { display: grid; grid-template-columns: repeat(3, minmax(110px, 1fr)); gap: 8px; }
    .rating-grid .field { margin-bottom: 0; }
    .rating-grid input { padding: 7px 8px; }
    .review-structure-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
    .review-structure-grid textarea { min-height: 78px; }
    .review-primary {
      border: 1px solid rgba(31,122,85,.28);
      background: linear-gradient(180deg, rgba(245,250,246,.96), rgba(255,255,255,.94));
    }
    .review-workbench {
      align-items: start;
    }
    body[data-console-view="review"] .shell {
      grid-template-columns: minmax(0, 1fr);
    }
    body[data-console-view="review"] .workspace-rail {
      display: none;
    }
    body[data-console-view="review"] .work-surface {
      padding: 18px 22px 28px;
    }
    body[data-console-view="review"] .work-surface > :not(#reviewPanel):not(#actionFeedbackPanel) {
      display: none;
    }
    body[data-console-view="review"] #reviewPanel {
      margin-top: 0 !important;
      min-height: 0;
    }
    body[data-console-view="review"] #reviewPanel .home-panel-toggle {
      display: none;
    }
    body[data-console-view="review"] #reviewPanel .home-panel-body {
      display: block !important;
    }
    body[data-console-view="review"] .review-panel-top {
      align-items: center;
    }
    body[data-console-view="review"] .review-panel-summary::after {
      content: " 左侧是待审核队列，右侧是本次决策和材料。";
    }
    body[data-console-view="review"] .review-workbench {
      display: grid;
      grid-template-columns: minmax(260px, .72fr) minmax(0, 1.28fr);
      gap: 12px;
    }
    body[data-console-view="review"] #mainReviewCenter,
    body[data-console-view="review"] .review-note,
    body[data-console-view="review"] .review-center-shell,
    body[data-console-view="review"] .review-collapsible,
    body[data-console-view="review"] .review-history-panel {
      grid-column: 1 / -1;
    }
    body[data-console-view="review"] .review-task-overview,
    body[data-console-view="review"] #reviewBlockQueue {
      grid-column: 1;
    }
    body[data-console-view="review"] .review-command,
    body[data-console-view="review"] .review-decision-guide,
    body[data-console-view="review"] .review-priority-panel,
    body[data-console-view="review"] .review-empty-panel,
    body[data-console-view="review"] #reviewBlockLyrics,
    body[data-console-view="review"] #reviewBlockSunoPackage,
    body[data-console-view="review"] #reviewBlockAudio,
    body[data-console-view="review"] #reviewBlockLearning,
    body[data-console-view="review"] #reviewBlockFinal {
      grid-column: 2;
    }
    body[data-console-view="review"] .review-task-overview {
      position: sticky;
      top: 12px;
      z-index: 1;
    }
    body[data-console-view="suno"] .shell {
      grid-template-columns: minmax(0, 1fr);
    }
    body[data-console-view="suno"] .workspace-rail {
      display: none;
    }
    body[data-console-view="suno"] .work-surface {
      padding: 18px 22px 28px;
    }
    body[data-console-view="suno"] .work-surface > :not(#sunoRecoverySection):not(#actionFeedbackPanel) {
      display: none;
    }
    body[data-console-view="suno"] #sunoRecoverySection {
      display: block !important;
      margin-top: 0 !important;
      min-height: 0;
    }
    body[data-console-view="suno"] #sunoRecoveryPanel {
      display: grid;
      gap: 12px;
    }
    body[data-console-view="suno"] .suno-driver-steps {
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 170px), 1fr));
    }
    body[data-console-view="final"] .shell {
      grid-template-columns: minmax(0, 1fr);
    }
    body[data-console-view="final"] .workspace-rail {
      display: none;
    }
    body[data-console-view="final"] .work-surface {
      padding: 18px 22px 28px;
    }
    body[data-console-view="final"] .work-surface > :not(#finalizationPanel):not(#actionFeedbackPanel) {
      display: none;
    }
    body[data-console-view="final"] #finalizationPanel {
      display: block !important;
      margin-top: 0 !important;
      min-height: 0;
    }
    body[data-console-view="final"] #quickReview {
      display: grid;
      gap: 12px;
    }
    body[data-console-view="assistant"] .shell {
      grid-template-columns: minmax(0, 1fr);
    }
    body[data-console-view="assistant"] .workspace-rail {
      display: none;
    }
    body[data-console-view="assistant"] .work-surface {
      padding: 18px 22px 28px;
    }
    body[data-console-view="assistant"] .work-surface > :not(#assistantPanel):not(#actionFeedbackPanel) {
      display: none;
    }
    body[data-console-view="assistant"] #assistantPanel {
      display: block !important;
      margin-top: 0 !important;
      min-height: 0;
    }
    body[data-console-view="assistant"] #assistantPanel .home-panel-toggle {
      display: none;
    }
    body[data-console-view="assistant"] #assistantPanel .home-panel-body {
      display: block !important;
    }
    body[data-console-view="assistant"] #assistantChatLog {
      min-height: 220px;
      max-height: none;
    }
    body[data-console-view="records"] .shell {
      grid-template-columns: minmax(0, 1fr);
    }
    body[data-console-view="records"] .workspace-rail {
      display: none;
    }
    body[data-console-view="records"] .work-surface {
      padding: 18px 22px 28px;
    }
    body[data-console-view="records"] .work-surface > :not(#projectRecordsPanel):not(#actionFeedbackPanel) {
      display: none;
    }
    body[data-console-view="records"] #projectRecordsPanel {
      display: block !important;
      margin-top: 0 !important;
      min-height: 0;
    }
    body[data-console-view="settings"] .shell {
      grid-template-columns: minmax(0, 1fr);
    }
    body[data-console-view="settings"] .workspace-rail {
      display: none;
    }
    body[data-console-view="settings"] .work-surface {
      padding: 18px 22px 28px;
    }
    body[data-console-view="settings"] .work-surface > :not(#settingsHomeOverview):not(#actionFeedbackPanel) {
      display: none;
    }
    .settings-only-panel {
      display: none;
    }
    body[data-console-view="settings"] #settingsHomeOverview {
      display: block !important;
      margin-top: 0 !important;
      min-height: 0;
    }
    .project-records-slim-shell,
    .project-records-grid {
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      gap: 12px;
      align-items: start;
      min-width: 0;
      max-width: 100%;
    }
    .project-records-card {
      border: 1px solid rgba(217,208,191,.72);
      background: rgba(255,253,248,.62);
      border-radius: 8px;
      padding: 12px;
      min-width: 0;
      max-width: 100%;
      overflow: hidden;
    }
    .project-records-card * { min-width: 0; }
    .project-records-card .path,
    .project-records-card .muted,
    .project-records-card strong {
      overflow-wrap: anywhere;
      word-break: break-word;
    }
    .project-records-primary {
      border-color: rgba(31,122,85,.24);
      background: linear-gradient(180deg, rgba(245,250,246,.88), rgba(255,253,248,.68));
    }
    .records-timeline-panel {
      border-left: 4px solid rgba(31,122,85,.55);
    }
    .record-section-head {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: flex-start;
      margin-bottom: 10px;
    }
    .record-section-head h3 {
      margin: 0 0 4px;
    }
    .record-section-tag {
      flex: 0 0 auto;
      font-size: 12px;
      font-weight: 800;
      color: var(--muted);
      border: 1px solid rgba(213,221,216,.82);
      border-radius: 999px;
      padding: 2px 8px;
      background: rgba(255,255,255,.68);
    }
    .project-records-drawer {
      border: 1px solid rgba(217,208,191,.72);
      background: rgba(255,253,248,.62);
      border-radius: 8px;
      padding: 0;
      overflow: hidden;
    }
    .project-records-drawer > summary {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      align-items: flex-start;
      list-style: none;
      cursor: pointer;
      padding: 12px;
    }
    .project-records-drawer > summary::-webkit-details-marker {
      display: none;
    }
    .project-records-drawer h3 {
      margin: 0 0 4px;
    }
    .project-records-drawer-body {
      display: grid;
      gap: 10px;
      padding: 0 12px 12px;
      border-top: 1px solid rgba(217,208,191,.64);
    }
    .records-raw-log-drawer pre {
      margin: 10px 0 0;
      max-height: 320px;
      max-width: 100%;
      overflow: auto;
    }
    .project-records-card details {
      border-top: 1px solid rgba(217,208,191,.7);
      padding-top: 10px;
      margin-top: 10px;
    }
    .project-records-card summary {
      cursor: pointer;
      font-weight: 800;
      color: var(--muted);
    }
    .review-hero {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      align-items: flex-start;
      margin-bottom: 10px;
      padding: 10px 12px;
      border: 1px solid rgba(213,221,216,.72);
      border-radius: 8px;
      background: linear-gradient(135deg, rgba(255,253,248,.92), rgba(245,250,246,.72));
    }
    .review-hero h2 { margin-bottom: 4px; }
    .review-note {
      border-left: 3px solid rgba(31,122,85,.42);
      background: rgba(245,250,246,.78);
      border-radius: 6px;
      padding: 8px 10px;
      color: #33423d;
      font-size: 12px;
      margin-bottom: 10px;
    }
    .review-command {
      grid-column: 1 / -1;
      border: 1px solid rgba(31,122,85,.30);
      background: linear-gradient(180deg, rgba(255,253,248,.98), rgba(245,250,246,.92));
      border-radius: 8px;
      padding: 12px;
      display: grid;
      gap: 10px;
      box-shadow: var(--shadow-card);
    }
    .review-command-head {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: flex-start;
      flex-wrap: wrap;
    }
    .review-command textarea { min-height: 86px; }
    .review-command .template-row { margin-bottom: 2px; }
    .review-submit-status {
      border: 1px solid rgba(31,122,85,.22);
      background: rgba(245,250,246,.9);
      border-radius: 8px;
      padding: 8px 10px;
      color: #213f36;
      font-size: 12px;
      display: none;
    }
    .review-submit-status.waiting { display: block; border-color: rgba(173,116,22,.28); background: rgba(255,248,232,.92); color: #705019; }
    .review-submit-status.ready { display: block; border-color: rgba(31,122,85,.28); background: rgba(238,249,243,.92); color: #1f6b4d; }
    .review-submit-status.blocked { display: block; border-color: rgba(174,64,47,.3); background: rgba(255,241,238,.92); color: #9b2f20; }
    .review-queue { display: grid; gap: 8px; margin-bottom: 10px; }
    .review-queue-item {
      display: grid;
      grid-template-columns: minmax(90px, 130px) 1fr auto;
      gap: 10px;
      align-items: center;
      border: 1px solid rgba(217,208,191,.72);
      border-radius: 8px;
      padding: 8px;
      background: rgba(255,255,255,.82);
    }
    .review-task-overview {
      display: grid;
      gap: 0;
      margin: 10px 0;
      border: 1px solid rgba(213,221,216,.86);
      border-radius: 8px;
      overflow: hidden;
      background: rgba(255,255,255,.92);
      box-shadow: var(--shadow-card);
    }
    .review-task-overview-head {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: center;
      padding: 10px 12px;
      border-bottom: 1px solid rgba(217,208,191,.58);
      background: rgba(245,250,246,.72);
      flex-wrap: wrap;
    }
    .review-task-overview-head strong { overflow-wrap: anywhere; }
    .review-task-lane {
      border: 0;
      border-bottom: 1px solid rgba(217,208,191,.58);
      background: rgba(255,255,255,.76);
      border-radius: 0;
      padding: 10px 12px;
      display: grid;
      grid-template-columns: minmax(150px, .8fr) minmax(0, 1fr) minmax(120px, auto);
      gap: 10px;
      align-items: center;
      min-width: 0;
    }
    .review-task-lane:last-child { border-bottom: 0; }
    .review-task-lane.active {
      border-left: 4px solid rgba(31,122,85,.55);
      background: rgba(245,250,246,.86);
    }
    .review-task-lane-head {
      display: flex;
      justify-content: space-between;
      gap: 8px;
      align-items: start;
    }
    .review-task-lane strong {
      overflow-wrap: anywhere;
      line-height: 1.25;
    }
    .review-task-anchor { justify-self: start; }
    .review-material-table {
      display: grid;
      gap: 0;
      border: 1px solid rgba(213,221,216,.86);
      border-radius: 8px;
      overflow: hidden;
      background: rgba(255,255,255,.9);
    }
    .review-material-summary {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 150px), 1fr));
      gap: 8px;
      margin-bottom: 9px;
    }
    .review-material-metric {
      border: 1px solid rgba(213,221,216,.78);
      background: rgba(245,250,246,.68);
      border-radius: 8px;
      padding: 8px 9px;
      min-width: 0;
    }
    .review-material-metric strong {
      display: block;
      font-size: 18px;
      line-height: 1.2;
      overflow-wrap: anywhere;
    }
    .review-material-metric span {
      color: var(--muted);
      font-size: 11px;
      font-weight: 800;
    }
    .review-material-metric .muted {
      margin-top: 2px;
      font-size: 11px;
    }
    .review-material-row {
      display: grid;
      grid-template-columns: minmax(120px, .34fr) minmax(0, 1fr) auto;
      gap: 10px;
      align-items: start;
      padding: 10px 12px;
      border-bottom: 1px solid rgba(217,208,191,.55);
      min-width: 0;
    }
    .review-material-row:last-child { border-bottom: 0; }
    .review-material-head {
      display: grid;
      gap: 4px;
      min-width: 0;
    }
    .review-material-head strong,
    .review-material-body strong {
      overflow-wrap: anywhere;
    }
    .review-material-body {
      display: grid;
      gap: 7px;
      min-width: 0;
    }
    .review-material-actions {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
      justify-content: flex-end;
      min-width: 0;
    }
    .review-material-row.audio-item {
      border-bottom: 1px solid rgba(217,208,191,.55);
      padding: 10px 12px;
    }
    .review-material-row.audio-item:last-child { border-bottom: 0; }
    .review-task-card {
      border: 1px solid rgba(213,221,216,.86);
      background: rgba(255,253,248,.82);
      border-radius: 8px;
      padding: 10px;
      display: grid;
      gap: 9px;
      min-width: 0;
    }
    .review-task-head { display: flex; justify-content: space-between; gap: 10px; align-items: start; flex-wrap: wrap; }
    .review-task-grid { display: grid; grid-template-columns: 1.1fr 1fr 1fr; gap: 8px; }
    .review-task-cell { border: 1px solid rgba(217,208,191,.72); background: rgba(255,255,255,.64); border-radius: 8px; padding: 8px; min-width: 0; }
    .review-task-cell strong { display: block; margin-top: 3px; overflow-wrap: anywhere; }
    .review-action-tags { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 5px; }
    .review-action-tag { border: 1px solid rgba(92,111,144,.24); background: var(--subtle-accent-bg); color: var(--subtle-accent-ink); border-radius: 999px; padding: 2px 7px; font-size: 12px; }
    .review-task-risk { border-left: 3px solid rgba(173,116,22,.38); background: rgba(173,116,22,.08); border-radius: 6px; padding: 7px 8px; color: #3c4b47; font-size: 12px; }
    .suno-recovery {
      border: 1px solid rgba(173,116,22,.28);
      background: linear-gradient(180deg, rgba(255,249,232,.94), rgba(255,255,255,.9));
    }
    .suno-center-shell {
      display: grid;
      gap: 10px;
    }
    .suno-center-workbench {
      display: grid;
      grid-template-columns: minmax(260px, .72fr) minmax(0, 1.28fr);
      gap: 12px;
      align-items: start;
    }
    .suno-center-sidebar {
      display: grid;
      gap: 10px;
      min-width: 0;
    }
    .suno-center-summary {
      display: grid;
      grid-template-columns: minmax(0, 1.25fr) minmax(220px, .75fr);
      gap: 10px;
      align-items: stretch;
    }
    .suno-primary-card,
    .suno-diagnostics {
      border: 1px solid rgba(173,116,22,.24);
      background: rgba(255,255,255,.92);
      border-radius: 8px;
      padding: 12px;
      min-width: 0;
      box-shadow: var(--shadow-card);
    }
    .suno-primary-card {
      display: grid;
      gap: 10px;
    }
    .suno-primary-card.main {
      border-color: rgba(31,122,85,.30);
      background: linear-gradient(180deg, rgba(245,250,246,.96), rgba(255,253,248,.92));
    }
    .suno-primary-grid {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
    }
    .suno-primary-cell {
      border: 1px solid rgba(217,208,191,.72);
      background: rgba(255,253,248,.82);
      border-radius: 8px;
      padding: 9px;
      min-width: 0;
    }
    .suno-primary-cell span {
      display: block;
      color: var(--muted);
      font-size: 12px;
      margin-bottom: 3px;
    }
    .suno-primary-cell strong {
      display: block;
      overflow-wrap: anywhere;
      line-height: 1.35;
    }
    .suno-quick-actions {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }
    .suno-diagnostics summary {
      cursor: pointer;
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: center;
      list-style: none;
      font-weight: 800;
    }
    .suno-diagnostics summary::-webkit-details-marker { display: none; }
    .suno-diagnostics .muted {
      overflow-wrap: anywhere;
    }
    .suno-diagnostics-body {
      display: grid;
      gap: 10px;
      padding-top: 10px;
      margin-top: 10px;
      border-top: 1px solid rgba(217,208,191,.72);
    }
    .suno-driver {
      border: 1px solid rgba(173,116,22,.26);
      background: rgba(255,255,255,.92);
      border-radius: 8px;
      padding: 10px;
      display: grid;
      gap: 10px;
      margin-bottom: 10px;
      box-shadow: var(--shadow-card);
    }
    .suno-driver-head {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: flex-start;
      flex-wrap: wrap;
    }
    .suno-driver-steps {
      display: grid;
      grid-template-columns: repeat(5, minmax(110px, 1fr));
      gap: 8px;
    }
    .suno-driver-step {
      border: 1px solid rgba(217,208,191,.72);
      border-radius: 8px;
      background: #fffdf8;
      padding: 9px;
      min-width: 0;
      display: grid;
      gap: 5px;
      align-content: start;
    }
    .suno-driver-step.done { border-color: rgba(31,122,85,.34); background: rgba(245,250,246,.94); }
    .suno-driver-step.current { border-color: rgba(173,116,22,.42); background: rgba(255,249,232,.96); }
    .suno-driver-step.blocked { border-color: rgba(180,59,53,.34); background: rgba(255,247,240,.95); }
    .suno-driver-step strong { overflow-wrap: anywhere; }
    .suno-blocking-banner {
      border: 1px solid rgba(180,59,53,.36);
      background: linear-gradient(180deg, rgba(255,247,240,.98), rgba(255,253,248,.94));
      border-left: 4px solid var(--red);
      border-radius: 8px;
      padding: 12px;
      display: grid;
      gap: 10px;
      min-width: 0;
    }
    .suno-blocking-banner.waiting {
      border-color: rgba(173,116,22,.35);
      border-left-color: var(--yellow);
      background: linear-gradient(180deg, rgba(255,249,232,.96), rgba(255,253,248,.94));
    }
    .suno-blocking-head {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: flex-start;
      flex-wrap: wrap;
    }
    .suno-blocking-title { font-weight: 900; overflow-wrap: anywhere; }
    .suno-blocking-detail { color: #33423d; overflow-wrap: anywhere; }
    .suno-blocking-actions { display: flex; gap: 8px; flex-wrap: wrap; }
    .suno-check-grid { display: grid; grid-template-columns: repeat(5, minmax(110px, 1fr)); gap: 8px; }
    .suno-check {
      border: 1px solid rgba(217,208,191,.72);
      border-radius: 8px;
      background: #ffffff;
      padding: 8px;
      min-width: 0;
    }
    .suno-check strong { display: block; margin-bottom: 3px; }
    .suno-audio-row {
      display: grid;
      grid-template-columns: 80px 1fr 120px auto;
      gap: 8px;
      align-items: center;
      border-top: 1px solid rgba(217,208,191,.65);
      padding: 8px 0;
    }
    .timeline { display: grid; gap: 10px; }
    .timeline-empty-state {
      border: 1px dashed rgba(31,122,85,.28);
      border-radius: 8px;
      padding: 14px;
      background: rgba(245,250,246,.72);
      display: grid;
      gap: 9px;
    }
    .timeline-empty-state strong { font-size: 14px; }
    .timeline-empty-list { display: flex; gap: 6px; flex-wrap: wrap; }
    .timeline-empty-list span {
      display: inline-flex;
      align-items: center;
      min-height: 22px;
      padding: 2px 7px;
      border-radius: 999px;
      border: 1px solid rgba(213,221,216,.82);
      background: rgba(255,255,255,.76);
      color: #42524d;
      font-size: 12px;
      font-weight: 800;
    }
    .timeline-summary { display: grid; grid-template-columns: repeat(3, minmax(110px, 1fr)); gap: 8px; margin-bottom: 10px; }
    .timeline-decision-snapshot {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr));
      gap: 8px;
      margin-bottom: 10px;
    }
    .timeline-latest-card {
      border: 1px solid rgba(31,122,85,.20);
      background: rgba(245,250,246,.82);
      border-radius: 8px;
      padding: 10px;
      display: grid;
      gap: 5px;
      min-width: 0;
    }
    .timeline-latest-card strong {
      overflow-wrap: anywhere;
      line-height: 1.28;
    }
    .timeline-latest-card .muted {
      overflow-wrap: anywhere;
    }
    .timeline-filter-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
      margin: 10px 0;
      padding: 8px;
      border: 1px solid rgba(213,221,216,.78);
      border-radius: 8px;
      background: rgba(255,255,255,.58);
    }
    .timeline-filter-list { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }
    .timeline-filter-chip {
      border: 1px solid rgba(213,221,216,.9);
      background: rgba(255,253,248,.84);
      color: var(--ink);
      border-radius: 999px;
      padding: 5px 9px;
      min-height: 30px;
      cursor: pointer;
      font-size: 12px;
    }
    .timeline-filter-chip.active {
      background: var(--primary-bg);
      color: var(--primary-ink);
      border-color: var(--primary-bg);
    }
    .timeline-expand-row {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: center;
      margin-top: 10px;
      padding: 8px 10px;
      border: 1px dashed rgba(101,112,108,.32);
      border-radius: 8px;
      background: rgba(255,253,248,.58);
    }
    .timeline-review-link { margin-top: 8px; }
    .timeline-review-highlight {
      outline: 2px solid rgba(31,122,85,.48);
      box-shadow: 0 0 0 6px rgba(31,122,85,.08);
      transition: outline-color .2s ease, box-shadow .2s ease;
    }
    .timeline-audit {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 160px), 1fr));
      gap: 8px;
      margin-bottom: 10px;
      padding: 10px;
      border: 1px solid rgba(31,122,85,.18);
      border-radius: 8px;
      background: rgba(245,250,246,.78);
    }
    .timeline-audit-item {
      min-width: 0;
      border: 1px solid rgba(213,221,216,.72);
      border-radius: 7px;
      padding: 8px;
      background: rgba(255,255,255,.72);
    }
    .timeline-audit-item strong { display: block; font-size: 15px; overflow-wrap: anywhere; }
    .decision-summary-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr)); gap: 8px; margin: 8px 0 12px; }
    .decision-summary-card {
      border: 1px solid rgba(31,122,85,.24);
      border-radius: 8px;
      background: rgba(245,250,246,.86);
      padding: 10px;
      display: grid;
      gap: 6px;
      min-width: 0;
    }
    .decision-summary-head { display: flex; justify-content: space-between; gap: 8px; align-items: center; flex-wrap: wrap; }
    .decision-summary-card strong { overflow-wrap: anywhere; }
    .decision-impact, .decision-next { font-size: 12px; color: #2f4b43; overflow-wrap: anywhere; }
    .decision-impact span, .decision-next span { color: var(--muted); font-weight: 700; margin-right: 4px; }
    .timeline-item {
      border: 1px solid rgba(217,208,191,.72);
      border-radius: 8px;
      background: #ffffff;
      padding: 10px;
      display: grid;
      gap: 7px;
    }
    .timeline-item-shell {
      position: relative;
      grid-template-columns: 14px minmax(0, 1fr);
      column-gap: 10px;
      align-items: start;
    }
    .timeline-item-shell::before {
      content: "";
      position: absolute;
      left: 16px;
      top: 30px;
      bottom: 10px;
      width: 1px;
      background: rgba(213,221,216,.86);
    }
    .timeline-dot {
      width: 12px;
      height: 12px;
      border-radius: 999px;
      margin-top: 5px;
      border: 2px solid #ffffff;
      background: var(--green);
      box-shadow: 0 0 0 2px rgba(31,122,85,.22);
      z-index: 1;
    }
    .timeline-main { min-width: 0; display: grid; gap: 7px; }
    .timeline-head { display: flex; justify-content: space-between; gap: 10px; align-items: flex-start; }
    .timeline-title { font-weight: 800; }
    .timeline-meta { color: var(--muted); font-size: 12px; display: flex; gap: 8px; flex-wrap: wrap; }
    .timeline-primary-meta {
      color: var(--muted);
      font-size: 12px;
      display: flex;
      gap: 7px;
      flex-wrap: wrap;
      align-items: center;
    }
    .timeline-primary-meta span {
      display: inline-flex;
      align-items: center;
      min-height: 21px;
      padding: 2px 7px;
      border-radius: 999px;
      border: 1px solid rgba(213,221,216,.72);
      background: rgba(245,250,246,.72);
    }
    .timeline-summary-text {
      color: #33423d;
      line-height: 1.55;
      overflow-wrap: anywhere;
    }
    .timeline-decisions { display: grid; gap: 4px; }
    .timeline-decision {
      border-left: 3px solid rgba(31,122,85,.45);
      background: rgba(245,250,246,.76);
      padding: 6px 8px;
      border-radius: 6px;
      font-size: 12px;
    }
    .timeline-files { display: flex; gap: 6px; flex-wrap: wrap; }
    .timeline-detail-drawer {
      border-top: 1px solid rgba(217,208,191,.56);
      padding-top: 6px;
    }
    .timeline-detail-drawer summary {
      cursor: pointer;
      color: var(--muted);
      font-size: 12px;
      font-weight: 800;
      list-style: none;
    }
    .timeline-detail-drawer summary::-webkit-details-marker { display: none; }
    .timeline-detail-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 150px), 1fr));
      gap: 6px;
      margin-top: 7px;
    }
    .timeline-detail-cell {
      border: 1px solid rgba(217,208,191,.64);
      border-radius: 7px;
      padding: 7px 8px;
      background: rgba(255,253,248,.72);
      min-width: 0;
    }
    .timeline-detail-cell span { display: block; color: var(--muted); font-size: 11px; font-weight: 800; }
    .timeline-detail-cell strong { display: block; margin-top: 2px; overflow-wrap: anywhere; font-size: 12px; }
    .template-row { display: flex; flex-wrap: wrap; gap: 6px; margin: 7px 0 10px; }
    .review-template-chip { display: inline-grid; gap: 2px; align-content: center; text-align: left; max-width: min(100%, 220px); }
    .review-template-chip strong { font-size: 12px; line-height: 1.2; overflow-wrap: anywhere; }
    .review-template-chip span { color: var(--muted); font-size: 11px; line-height: 1.25; overflow-wrap: anywhere; }
    .chip {
      min-height: 28px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: #fffdf8;
      color: #25443b;
      padding: 4px 9px;
      cursor: pointer;
      font-size: 12px;
    }
    .chip:hover { border-color: #8f7e62; background: #fff8ea; }
    .home-density-compact .workflow-panel { margin-bottom: 12px; }
    .stage-brief {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 8px;
      align-items: start;
      margin-bottom: 10px;
    }
    .stage-brief strong { font-size: 16px; line-height: 1.25; }
    .home-brief-label {
      color: var(--muted);
      font-size: 11px;
      font-weight: 800;
      letter-spacing: 0;
    }
    .project-stage-brief-cell {
      border: 1px solid rgba(213,221,216,.78);
      background: rgba(255,253,248,.68);
      border-radius: 8px;
      padding: 8px 9px;
      min-width: 0;
      display: grid;
      gap: 4px;
    }
    .project-stage-brief-cell strong { display: block; overflow-wrap: anywhere; }
    .project-stage-brief-cell .muted { overflow-wrap: anywhere; }
    .project-stage-brief-actions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 2px; }
    .project-stage-table {
      grid-column: 1 / -1;
      display: grid;
      grid-template-columns: minmax(150px, .55fr) minmax(0, 1.45fr);
      border: 1px solid rgba(31,122,85,.22);
      border-radius: 8px;
      overflow: hidden;
      background: linear-gradient(180deg, rgba(255,253,248,.96), rgba(245,250,246,.86));
      box-shadow: var(--shadow-card);
    }
    .project-stage-table .project-stage-brief-cell {
      display: grid;
      grid-template-columns: 108px minmax(0, 1fr);
      gap: 10px;
      align-items: start;
      border: 0;
      border-bottom: 1px solid rgba(217,208,191,.55);
      border-radius: 0;
      background: rgba(255,255,255,.42);
      padding: 10px 12px;
    }
    .project-stage-table .project-stage-brief-cell:last-child { border-bottom: 0; }
    .project-stage-table .project-stage-brief-cell.wide { grid-column: 1 / -1; }
    .stepper {
      display: grid;
      grid-template-columns: repeat(7, minmax(72px, 1fr));
      gap: 6px;
    }
    .step {
      min-height: 58px;
      border: 1px solid var(--line);
      background: #fffdf8;
      border-radius: 8px;
      padding: 8px;
      display: grid;
      gap: 5px;
      align-content: start;
    }
    .step-dot {
      width: 18px;
      height: 18px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: #f3f0e8;
    }
    .step.done .step-dot { background: var(--green); border-color: var(--green); }
    .step.current { border-color: rgba(173,116,22,.48); background: #fff6df; }
    .step.current .step-dot { background: #ad7416; border-color: #ad7416; }
    .step-label { font-size: 12px; font-weight: 700; }
    .review-grid { display: grid; grid-template-columns: repeat(2, minmax(240px, 1fr)); gap: 12px; }
    .review-grid > .review-hero,
    .review-grid > .review-note { grid-column: 1 / -1; }
    .review-center-shell { grid-column: 1 / -1; border: 1px solid rgba(31,122,85,.22); background: linear-gradient(135deg, rgba(245,250,246,.96), rgba(255,253,248,.92)); border-radius: 8px; padding: 12px; display: grid; gap: 10px; }
    .review-center-head { display: flex; justify-content: space-between; gap: 12px; align-items: flex-start; flex-wrap: wrap; }
    .review-center-title { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .review-center-title h2 { margin: 0; }
    .review-center-sections { display: flex; gap: 7px; flex-wrap: wrap; }
    .review-center-quick { display: flex; gap: 7px; flex-wrap: wrap; }
    .review-chat-link { border-left: 3px solid rgba(92,111,144,.42); background: rgba(255,255,255,.72); border-radius: 7px; padding: 8px 10px; color: #344763; font-size: 12px; }
    .review-decision-guide { grid-column: 1 / -1; border: 1px solid rgba(31,122,85,.28); background: linear-gradient(180deg, rgba(255,253,248,.96), rgba(245,250,246,.86)); border-radius: 8px; padding: 12px; display: grid; gap: 10px; box-shadow: var(--shadow-card); }
    .review-decision-head { display: flex; justify-content: space-between; gap: 10px; align-items: center; flex-wrap: wrap; }
    .review-decision-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
    .review-decision-cell { border: 1px solid rgba(213,221,216,.78); background: rgba(255,255,255,.68); border-radius: 8px; padding: 9px; min-width: 0; }
    .review-decision-cell strong { display: block; margin-top: 3px; overflow-wrap: anywhere; }
    .review-outcomes { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
    .review-outcome { border: 1px solid rgba(217,208,191,.78); background: rgba(245,250,246,.72); border-radius: 8px; padding: 9px; min-width: 0; }
    .review-outcome strong { display: block; overflow-wrap: anywhere; }
    .review-priority-panel { border: 1px solid rgba(31,122,85,.26); background: linear-gradient(180deg, rgba(245,250,246,.96), rgba(255,253,248,.88)); border-radius: 8px; padding: 11px; display: grid; gap: 10px; }
    .review-priority-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
    .review-priority-cell { border: 1px solid rgba(213,221,216,.82); background: rgba(255,255,255,.66); border-radius: 8px; padding: 9px; min-width: 0; }
    .review-priority-cell strong { display: block; margin-top: 3px; overflow-wrap: anywhere; }
    .review-priority-order { display: flex; flex-wrap: wrap; gap: 6px; }
    .review-empty-panel { border: 1px solid rgba(173,116,22,.22); background: rgba(255,249,232,.55); border-radius: 8px; padding: 10px 11px; display: grid; gap: 7px; }
    .review-next-step-strip { grid-column: 1 / -1; }
    .review-next-step-head { display: flex; justify-content: space-between; gap: 10px; align-items: center; flex-wrap: wrap; }
    .review-empty-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
    .review-empty-cell { border: 1px solid rgba(217,208,191,.82); background: rgba(255,255,255,.7); border-radius: 8px; padding: 9px; min-width: 0; }
    .review-empty-cell strong { display: block; margin-top: 3px; overflow-wrap: anywhere; }
    .review-collapsible { border: 1px solid rgba(92,111,144,.22); background: rgba(255,255,255,.7); border-radius: 8px; overflow: hidden; min-width: 0; }
    .review-collapsible[open] { background: rgba(255,253,248,.86); }
    .review-collapsible summary { cursor: pointer; list-style: none; display: flex; justify-content: space-between; gap: 10px; align-items: center; padding: 10px 11px; }
    .review-collapsible summary::-webkit-details-marker { display: none; }
    .review-collapsible-title { display: grid; gap: 3px; min-width: 0; }
    .review-collapsible-title strong { overflow-wrap: anywhere; }
    .review-collapsible-title strong::before { content: "▸ "; color: var(--muted); font-weight: 800; }
    .review-collapsible[open] .review-collapsible-title strong::before { content: "▾ "; }
    .review-collapsible-body { border-top: 1px solid rgba(217,208,191,.72); padding: 10px 11px; display: grid; gap: 9px; }
    .review-collapsible.review-block,
    .review-collapsible.review-history-panel,
    .review-collapsible.review-link-status { padding: 0; display: block; gap: 0; }
    .review-collapsible.review-block { border-top: 1px solid rgba(92,111,144,.22); }
    .review-mobile-strip { grid-column: 1 / -1; border: 1px solid rgba(92,111,144,.18); background: rgba(255,255,255,.68); border-radius: 8px; padding: 9px 10px; display: flex; justify-content: space-between; gap: 10px; align-items: center; flex-wrap: wrap; min-width: 0; }
    .review-mobile-strip-main { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; min-width: 0; }
    .review-mobile-strip-main strong { overflow-wrap: anywhere; }
    .review-mobile-strip-meta { color: var(--muted); font-size: 12px; min-width: min(100%, 260px); overflow-wrap: anywhere; }
    .review-sync-strip { grid-column: 1 / -1; border-color: rgba(92,111,144,.18); background: rgba(255,255,255,.66); }
    .review-sync-strip:not([open]) summary { padding: 8px 10px; }
    .review-sync-strip:not([open]) .review-collapsible-title { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .review-sync-strip:not([open]) .review-collapsible-title strong::before { content: ""; }
    .review-sync-strip:not([open]) .review-collapsible-title .muted { font-size: 12px; }
    .review-history-panel { border: 1px solid rgba(92,111,144,.24); background: rgba(255,255,255,.72); border-radius: 8px; padding: 11px; display: grid; gap: 9px; }
    .review-history-list { display: grid; gap: 8px; }
    .review-history-row { border: 1px solid rgba(217,208,191,.78); background: rgba(255,253,248,.78); border-radius: 8px; padding: 9px; display: grid; gap: 7px; min-width: 0; }
    .review-history-meta { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
    .review-history-grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 8px; }
    .review-history-cell { border-left: 3px solid rgba(92,111,144,.28); background: rgba(245,250,246,.58); border-radius: 6px; padding: 7px 8px; min-width: 0; }
    .review-history-cell strong { display: block; margin-bottom: 3px; overflow-wrap: anywhere; }
    .review-link-status { grid-column: 1 / -1; border: 1px solid rgba(92,111,144,.22); background: rgba(255,255,255,.72); border-radius: 8px; padding: 10px; display: grid; gap: 9px; }
    .review-sync-summary { border: 1px solid rgba(31,122,85,.18); background: rgba(245,250,246,.82); border-radius: 8px; padding: 10px; display: grid; gap: 6px; }
    .review-sync-head { display: flex; justify-content: space-between; gap: 10px; align-items: center; flex-wrap: wrap; }
    .review-link-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
    .review-link-card { border: 1px solid rgba(213,221,216,.82); background: rgba(255,253,248,.78); border-radius: 8px; padding: 9px; display: grid; gap: 6px; min-width: 0; }
    .review-link-card-head { display: flex; justify-content: space-between; gap: 8px; align-items: center; flex-wrap: wrap; }
    .learning-decision-panel { grid-column: 1 / -1; border: 1px solid rgba(31,122,85,.22); background: rgba(245,250,246,.88); border-radius: 8px; padding: 10px; display: grid; gap: 9px; }
    .learning-decision-head { display: flex; justify-content: space-between; gap: 10px; align-items: center; flex-wrap: wrap; }
    .learning-decision-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
    .learning-decision-item { border: 1px solid rgba(213,221,216,.82); background: rgba(255,253,248,.72); border-radius: 8px; padding: 9px; min-width: 0; }
    .learning-decision-item strong { display: block; margin-top: 3px; overflow-wrap: anywhere; }
    .final-decision-panel { border: 1px solid rgba(31,122,85,.24); background: linear-gradient(180deg, rgba(245,250,246,.94), rgba(255,253,248,.86)); border-radius: 8px; padding: 12px; display: grid; gap: 10px; margin-bottom: 12px; }
    .final-decision-head { display: flex; justify-content: space-between; gap: 10px; align-items: start; flex-wrap: wrap; }
    .final-decision-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 9px; }
    .final-decision-card { border: 1px solid rgba(213,221,216,.82); background: rgba(255,255,255,.68); border-radius: 8px; padding: 10px; display: grid; gap: 7px; align-content: start; min-width: 0; }
    .final-decision-card strong { display: block; overflow-wrap: anywhere; }
    .final-decision-card.primary { border-color: rgba(31,122,85,.35); background: rgba(245,250,246,.94); }
    .final-decision-card.warning { border-color: rgba(173,116,22,.34); background: rgba(255,249,232,.82); }
    .final-decision-note { border-left: 3px solid rgba(173,116,22,.4); background: rgba(173,116,22,.08); border-radius: 7px; padding: 8px 10px; color: #3c4b47; }
    .final-audio-library, .suno-current-downloads { border: 1px solid rgba(31,122,85,.22); background: linear-gradient(180deg, rgba(245,250,246,.94), rgba(255,253,248,.9)); border-radius: 8px; padding: 12px; display: grid; gap: 10px; margin-bottom: 12px; min-width: 0; box-shadow: var(--shadow-card); }
    .final-selection-summary { border: 1px solid rgba(31,122,85,.28); background: linear-gradient(180deg, rgba(245,250,246,.96), rgba(255,253,248,.9)); border-radius: 8px; padding: 12px; display: grid; gap: 10px; margin-bottom: 12px; box-shadow: var(--shadow-card); }
    .final-selected-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr)); gap: 10px; }
    .final-audio-library-details { border: 1px solid rgba(213,221,216,.82); background: rgba(255,253,248,.72); border-radius: 8px; margin-bottom: 12px; overflow: hidden; }
    .final-audio-library-details summary { display: flex; justify-content: space-between; gap: 10px; align-items: center; cursor: pointer; padding: 11px 12px; list-style: none; }
    .final-audio-library-details summary::-webkit-details-marker { display: none; }
    .final-audio-library-details summary::after { content: "展开"; color: var(--muted); font-size: 12px; font-weight: 800; }
    .final-audio-library-details[open] summary::after { content: "收起"; }
    .final-audio-library-details .final-audio-library { border: 0; border-top: 1px solid rgba(213,221,216,.72); border-radius: 0; margin-bottom: 0; background: rgba(245,250,246,.66); }
    .final-audio-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr)); gap: 10px; }
    .final-audio-card { border: 1px solid rgba(213,221,216,.82); background: rgba(255,255,255,.72); border-radius: 8px; padding: 10px; display: grid; gap: 8px; min-width: 0; }
    .final-audio-card strong { overflow-wrap: anywhere; }
    .final-audio-card audio { width: 100%; }
    .audio-asset-table {
      display: grid;
      gap: 0;
      border: 1px solid rgba(213,221,216,.86);
      border-radius: 8px;
      overflow: hidden;
      background: rgba(255,255,255,.9);
    }
    .audio-asset-row {
      display: grid;
      grid-template-columns: minmax(128px, .32fr) minmax(0, 1fr) auto;
      gap: 10px;
      align-items: start;
      padding: 10px 12px;
      border-bottom: 1px solid rgba(217,208,191,.55);
      min-width: 0;
    }
    .audio-asset-row:last-child { border-bottom: 0; }
    .audio-asset-head,
    .audio-asset-body {
      display: grid;
      gap: 5px;
      min-width: 0;
    }
    .audio-asset-head strong,
    .audio-asset-body strong {
      overflow-wrap: anywhere;
    }
    .audio-asset-actions {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
      justify-content: flex-end;
      min-width: 0;
    }
    .review-block { border-top: 1px solid var(--line); padding-top: 10px; min-width: 0; }
    .review-title { display: flex; justify-content: space-between; gap: 10px; align-items: center; margin-bottom: 8px; }
    .action-feedback { margin-top: 14px; border: 1px solid rgba(31,122,85,.25); background: linear-gradient(180deg, rgba(245,250,246,.96), rgba(255,253,248,.9)); border-radius: 8px; padding: 12px; display: grid; gap: 10px; box-shadow: 0 8px 24px rgba(30,47,42,.06); }
    .action-feedback.failed { border-color: rgba(180,59,53,.34); background: rgba(255,247,240,.95); }
    .action-feedback.compact { padding: 9px 10px; gap: 6px; border-color: rgba(31,122,85,.18); background: rgba(245,250,246,.86); box-shadow: none; }
    .action-feedback-head { display: flex; justify-content: space-between; gap: 10px; align-items: start; flex-wrap: wrap; }
    .action-feedback-compact-line { display: flex; justify-content: space-between; gap: 10px; align-items: center; flex-wrap: wrap; min-width: 0; }
    .action-feedback-compact-line strong { overflow-wrap: anywhere; }
    .action-feedback-compact-line .muted { flex: 1; min-width: min(100%, 240px); }
    .action-feedback-job-state { border: 1px solid rgba(31,122,85,.18); background: rgba(255,255,255,.72); border-radius: 8px; padding: 8px 10px; display: flex; justify-content: space-between; gap: 8px; align-items: center; flex-wrap: wrap; color: #33423d; }
    .action-feedback-job-state strong { overflow-wrap: anywhere; }
    .action-feedback-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 170px), 1fr)); gap: 8px; }
    .action-feedback-item { border: 1px solid rgba(213,221,216,.78); background: rgba(255,255,255,.62); border-radius: 8px; padding: 9px; min-width: 0; }
    .action-feedback-outcomes { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
    .action-feedback-outcome { border: 1px solid rgba(213,221,216,.78); background: rgba(255,253,248,.72); border-radius: 8px; padding: 10px; min-width: 0; }
    .action-feedback-outcome strong { display: block; margin-top: 3px; overflow-wrap: anywhere; }
    .action-feedback-outcome .muted { margin-bottom: 2px; }
    .action-feedback-receipt { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; }
    .action-feedback-receipt-cell { border: 1px solid rgba(213,221,216,.82); background: rgba(255,255,255,.68); border-radius: 8px; padding: 10px; min-width: 0; display: grid; gap: 5px; align-content: start; }
    .action-feedback-receipt-cell strong { display: block; overflow-wrap: anywhere; line-height: 1.35; }
    .action-feedback-notice { border-left: 3px solid rgba(173,116,22,.42); background: rgba(255,249,232,.72); border-radius: 7px; padding: 8px 10px; color: #4e4331; overflow-wrap: anywhere; }
    .action-feedback-next { display: flex; justify-content: space-between; gap: 8px; align-items: center; flex-wrap: wrap; border-top: 1px solid rgba(217,208,191,.65); padding-top: 9px; }
    .action-feedback-files { display: flex; flex-wrap: wrap; gap: 7px; }
    .module-empty-line {
      border-left: 3px solid rgba(31,122,85,.34);
      background: rgba(245,250,246,.78);
      border-radius: 7px;
      padding: 9px 10px;
      color: #33423d;
      display: flex;
      justify-content: space-between;
      gap: 8px;
      align-items: center;
      flex-wrap: wrap;
      overflow-wrap: anywhere;
    }
    .module-empty-line strong { color: var(--ink); }
    .snippet { max-height: 180px; overflow: auto; border: 1px solid var(--line); border-radius: 7px; padding: 9px; background: #ffffff; white-space: pre-wrap; word-break: break-word; font-size: 12px; }
    .audio-item { display: grid; gap: 8px; border-bottom: 1px solid rgba(217,208,191,.65); padding: 10px 0; }
    audio { width: 100%; height: 36px; }
    .chat-log { display: grid; gap: 8px; max-height: 280px; overflow: auto; margin-bottom: 10px; }
    .bubble { border: 1px solid var(--line); border-radius: 8px; padding: 9px; background: #ffffff; white-space: pre-wrap; word-break: break-word; }
    .bubble.user { border-color: #c7b890; background: #fff8ea; }
    .bubble.assistant { border-color: #bfd0c7; background: #f5faf6; }
    .assistant-turn { display: grid; gap: 6px; }
    .assistant-turn-head { display: flex; justify-content: space-between; gap: 8px; align-items: center; flex-wrap: wrap; }
    .assistant-message-status { font-size: 12px; }
    .assistant-message-status.sending { color: var(--yellow); border-color: rgba(173,116,22,.35); background: rgba(173,116,22,.09); }
    .assistant-message-status.done { color: var(--green); border-color: rgba(31,122,85,.35); background: rgba(31,122,85,.08); }
    .assistant-message-status.failed { color: var(--red); border-color: rgba(180,59,53,.35); background: rgba(180,59,53,.09); }
    .assistant-message-meta { color: var(--muted); font-size: 12px; margin-top: 5px; }
    .assistant-processing-meta { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 118px), 1fr)); gap: 6px; margin-top: 7px; }
    .assistant-processing-pill { border: 1px solid rgba(213,221,216,.82); background: rgba(255,253,248,.72); border-radius: 7px; padding: 6px 7px; font-size: 12px; min-width: 0; }
    .assistant-processing-pill strong { display: block; font-size: 11px; color: var(--muted); margin-bottom: 2px; }
    .assistant-processing-preview {
      border: 1px solid rgba(213,221,216,.82);
      background: rgba(245,250,246,.78);
      border-radius: 8px;
      padding: 9px;
      display: grid;
      gap: 7px;
      margin-top: 8px;
    }
    .assistant-processing-preview.waiting { border-color: rgba(173,116,22,.32); background: rgba(255,249,232,.68); }
    .assistant-processing-preview.blocked { border-color: rgba(180,59,53,.28); background: rgba(255,244,242,.68); }
    .assistant-processing-preview.ready { border-color: rgba(31,122,85,.28); background: rgba(245,250,246,.86); }
    .assistant-processing-preview-head { display: flex; justify-content: space-between; gap: 8px; align-items: center; flex-wrap: wrap; }
    .assistant-processing-preview-title { font-weight: 900; color: var(--ink); overflow-wrap: anywhere; }
    .assistant-processing-preview-reason { color: #33423d; font-size: 12px; overflow-wrap: anywhere; }
    .assistant-panel { margin: 14px 0; border-color: rgba(31,122,85,.24); background: linear-gradient(180deg, rgba(255,253,248,.96), rgba(247,251,248,.92)); }
    .home-collapsible-section.collapsed .home-panel-body { display: none; }
    .home-panel-top { display: flex; justify-content: space-between; gap: 12px; align-items: flex-start; flex-wrap: wrap; margin-bottom: 12px; }
    .home-panel-toggle { min-width: 64px; }
    .home-panel-body { min-width: 0; }
    .review-panel-top h2 { margin-bottom: 4px; }
    .review-panel-summary,
    .suno-compact-hint { color: var(--muted); font-size: 12px; overflow-wrap: anywhere; }
    .assistant-head { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 12px; align-items: start; margin-bottom: 12px; }
    .assistant-title { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .assistant-title h2 { margin: 0; }
    .assistant-model-tools { display: flex; gap: 7px; align-items: center; flex-wrap: wrap; justify-content: flex-end; min-width: 0; }
    .assistant-model-tools select { width: min(260px, 100%); min-width: 180px; }
    .assistant-composer { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 10px; align-items: end; }
    .assistant-composer textarea { min-height: 88px; }
    .assistant-send-stack { display: grid; gap: 7px; min-width: 86px; }
    .assistant-send-stack .help-wrap {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      width: 100%;
    }
    .assistant-send-stack .btn { width: 100%; }
    .assistant-quick-row { display: flex; gap: 6px; flex-wrap: wrap; margin: 8px 0 10px; }
    .assistant-quick-row .chip { background: rgba(255,255,255,.74); }
    .assistant-stage-prompts {
      border: 1px solid rgba(31,122,85,.22);
      background: linear-gradient(135deg, rgba(255,253,248,.95), rgba(239,248,242,.86));
      border-radius: 8px;
      padding: 11px;
      margin: 6px 0 10px;
      display: grid;
      gap: 10px;
    }
    .assistant-stage-prompts-head { display: flex; justify-content: space-between; gap: 8px; align-items: center; flex-wrap: wrap; }
    .assistant-stage-prompts-head strong { font-size: 14px; }
    .assistant-review-handoff {
      border: 1px solid rgba(173,116,22,.28);
      background: linear-gradient(135deg, rgba(255,249,232,.78), rgba(255,253,248,.92));
      border-radius: 8px;
      padding: 11px;
      margin: 0 0 10px;
      display: grid;
      gap: 9px;
    }
    .assistant-review-handoff-head {
      display: flex;
      justify-content: space-between;
      gap: 8px;
      align-items: center;
      flex-wrap: wrap;
    }
    .assistant-review-handoff-head strong { font-size: 14px; }
    .assistant-review-draft { min-height: 74px; }
    .assistant-review-actions { display: flex; gap: 8px; flex-wrap: wrap; align-items: end; }
    .assistant-review-actions .field { margin-bottom: 0; width: min(100%, 230px); }
    .review-draft-target { min-height: 36px; }
    .assistant-message-actions { margin-top: 7px; }
    .assistant-stage-context-card {
      border-left: 3px solid rgba(31,122,85,.42);
      background: rgba(255,255,255,.72);
      border-radius: 7px;
      padding: 8px 10px;
      display: grid;
      gap: 3px;
    }
    .assistant-stage-context-label { color: var(--muted); font-size: 12px; font-weight: 700; }
    .assistant-stage-context-text { color: #2f423d; font-size: 12px; overflow-wrap: anywhere; }
    .assistant-stage-prompt-list { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 170px), 1fr)); gap: 7px; }
    .assistant-stage-prompt-card {
      border: 1px solid rgba(191,208,199,.86);
      background: rgba(255,255,255,.78);
      color: var(--ink);
      border-radius: 8px;
      padding: 8px 9px;
      min-height: 42px;
      text-align: left;
      cursor: pointer;
    }
    .assistant-stage-prompt-card:hover { border-color: rgba(31,122,85,.42); background: #ffffff; }
    .assistantPromptPrimary {
      border-color: rgba(31,122,85,.58);
      background: rgba(31,122,85,.10);
      font-weight: 800;
    }
    .assistantPromptChip { text-align: left; }
    .debug-box {
      border: 1px solid rgba(101,112,108,.28);
      background: rgba(245,248,245,.86);
      border-radius: 8px;
      padding: 10px;
      display: grid;
      gap: 8px;
    }
    .debug-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 170px), 1fr)); gap: 8px; min-width: 0; }
    .debug-card {
      border: 1px solid rgba(217,208,191,.72);
      background: #ffffff;
      border-radius: 8px;
      padding: 8px;
      min-width: 0;
    }
    .debug-card strong { display: block; margin-bottom: 3px; }
    .debug-raw {
      margin-top: 4px;
      max-height: 150px;
      background: #343129;
      color: #f8edd8;
      border-radius: 7px;
      padding: 9px;
      overflow: auto;
      white-space: pre-wrap;
      word-break: break-word;
      font-size: 12px;
    }
    .library-entry {
      border-color: rgba(31,122,85,.3);
      background: linear-gradient(180deg, rgba(248,252,248,.92), rgba(255,253,248,.84));
    }
    .library-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 96px), 1fr)); gap: 7px; }
    .library-stat {
      border: 1px solid rgba(217,208,191,.72);
      background: #ffffff;
      border-radius: 8px;
      padding: 8px;
      min-width: 0;
    }
    .library-stat strong { display: block; font-size: 18px; line-height: 1.1; margin-top: 3px; overflow-wrap: anywhere; }
    .library-hint {
      border-left: 3px solid rgba(31,122,85,.45);
      background: rgba(245,250,246,.86);
      padding: 7px 9px;
      border-radius: 6px;
      color: #3c4b47;
      font-size: 12px;
    }
    .library-sections { display: grid; gap: 8px; }
    .library-section {
      border: 1px solid rgba(217,208,191,.72);
      background: rgba(255,253,248,.72);
      border-radius: 8px;
      padding: 8px 10px;
    }
    .library-section summary {
      cursor: pointer;
      font-weight: 800;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }
    .library-section summary::after {
      content: "展开";
      color: var(--muted);
      font-size: 12px;
      font-weight: 600;
    }
    .library-section[open] summary::after { content: "收起"; }
    .library-section-body {
      display: grid;
      gap: 9px;
      padding-top: 9px;
    }
    .appearance-entry {
      border-color: var(--subtle-accent-border);
      background: linear-gradient(180deg, color-mix(in srgb, var(--panel) 86%, var(--hover-bg) 14%), color-mix(in srgb, var(--panel) 96%, transparent));
    }
    .theme-options {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 112px), 1fr));
      gap: 8px;
    }
    .theme-choice {
      display: grid;
      grid-template-columns: 34px 1fr;
      gap: 8px;
      align-items: center;
      min-height: 48px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: color-mix(in srgb, var(--panel) 88%, transparent);
      color: var(--ink);
      padding: 7px 8px;
      cursor: pointer;
      text-align: left;
      min-width: 0;
    }
    .theme-choice:hover,
    .theme-choice.active {
      border-color: var(--hover-border);
      background: var(--hover-bg);
    }
    .theme-choice.active { box-shadow: inset 0 0 0 1px var(--hover-border); }
    .theme-swatch {
      width: 32px;
      height: 32px;
      border-radius: 8px;
      border: 1px solid rgba(101,112,108,.28);
      background: linear-gradient(135deg, var(--swatch-a) 0 42%, var(--swatch-b) 42% 72%, var(--swatch-c) 72% 100%);
    }
    .theme-choice strong { display: block; font-size: 12px; overflow-wrap: anywhere; }
    .theme-choice span { display: block; color: var(--muted); font-size: 11px; min-width: 0; overflow-wrap: anywhere; }
    .learning-center { display: grid; gap: 10px; }
    .learning-summary { display: grid; grid-template-columns: repeat(3, minmax(92px, 1fr)); gap: 8px; }
    .learning-pill-list { display: flex; gap: 6px; flex-wrap: wrap; }
    .learning-pill {
      display: inline-flex;
      gap: 5px;
      align-items: center;
      border: 1px solid rgba(31,122,85,.25);
      background: rgba(31,122,85,.07);
      color: #213f36;
      border-radius: 999px;
      padding: 4px 8px;
      font-size: 12px;
    }
    .learning-source {
      border-top: 1px solid rgba(217,208,191,.64);
      padding-top: 8px;
      display: grid;
      gap: 4px;
    }
    .learning-columns { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    @media (max-width: 1000px) {
      html { overflow-y: scroll; }
      body { min-height: 100vh; overflow-y: visible; }
      .app-frame { min-height: 100vh; display: block; padding: 12px; }
      .app-topbar { grid-template-columns: 1fr; height: auto; padding: 12px; gap: 8px; position: static; }
      .app-top-actions { display: grid; grid-template-columns: 1fr; justify-content: stretch; width: 100%; min-width: 0; overflow: hidden; }
      .app-top-actions > .btn.small { justify-self: start; }
      .app-view-switch { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); width: 100%; max-width: 100%; min-width: 0; overflow: visible; }
      .app-view-button { min-width: 0; padding: 8px 6px; text-align: center; }
      .studio-summary.compact-studio-summary { grid-template-columns: minmax(0, 1fr); padding: 12px; gap: 10px; }
      .studio-summary.compact-studio-summary .studio-summary-title { gap: 4px; }
      .studio-summary.compact-studio-summary .studio-summary-title h1 { font-size: 18px; }
      .studio-summary.compact-studio-summary #studioSummaryPath { display: none; }
      .studio-summary.compact-studio-summary .studio-summary-metrics { grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 6px; }
      .studio-summary.compact-studio-summary .studio-metric { min-height: 42px; padding: 7px 8px; border-left-width: 3px; }
      .studio-summary.compact-studio-summary .studio-metric strong { font-size: 18px; }
      .studio-summary.compact-studio-summary .studio-metric span { font-size: 11px; }
      .studio-summary.compact-studio-summary .studio-summary-actions { display: none; }
      .shell { grid-template-columns: 1fr; }
      aside { border-right: 1px solid rgba(213,221,216,.88); border-bottom: 1px solid rgba(213,221,216,.88); overflow: visible; }
      .rail-header { grid-template-columns: 1fr; }
      .rail-actions { justify-content: flex-start; }
      .grid, .cards, .task-grid, .task-decision-layout, .task-focus-meta, .setup-strip, .setup-grid, .dashboard-grid, .review-grid, .stage-brief, .project-stage-table, .project-stage-table .project-stage-brief-cell, .review-task-lane, .review-material-row, .audio-asset-row, .model-config-grid, .model-state-grid, .model-guide-grid, .model-form-row, .learning-summary, .learning-columns, .rating-grid, .review-structure-grid, .timeline-summary, .timeline-audit, .review-queue-item, .review-task-grid, .review-link-grid, .learning-decision-grid, .final-decision-grid, .review-decision-grid, .review-outcomes, .review-priority-grid, .review-empty-grid, .review-history-grid, .action-feedback-outcomes, .action-feedback-receipt, .suno-center-workbench, .suno-center-summary, .suno-primary-grid, .suno-check-grid, .suno-driver-steps, .suno-audio-row, .assistant-head, .assistant-composer, .project-records-grid { grid-template-columns: 1fr; }
      body[data-console-view="review"] .review-workbench { grid-template-columns: 1fr; }
      body[data-console-view="review"] .review-task-overview,
      body[data-console-view="review"] #reviewBlockQueue,
      body[data-console-view="review"] #reviewBlockLyrics,
      body[data-console-view="review"] .review-command,
      body[data-console-view="review"] .review-decision-guide,
      body[data-console-view="review"] .review-priority-panel,
      body[data-console-view="review"] .review-empty-panel,
      body[data-console-view="review"] #reviewBlockSunoPackage,
      body[data-console-view="review"] #reviewBlockAudio,
      body[data-console-view="review"] #reviewBlockLearning,
      body[data-console-view="review"] #reviewBlockFinal { grid-column: 1; }
      body[data-console-view="review"] .review-task-overview { position: static; }
      .assistant-model-tools { justify-content: flex-start; }
      .stepper { grid-template-columns: repeat(2, minmax(120px, 1fr)); }
    }
    @media (max-width: 620px) {
      .studio-summary.compact-studio-summary .studio-summary-metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
  </style>
  <script>
    (() => {
      const allowed = ["studio-green", "studio-blue", "warm-paper", "night-desk"];
      const saved = localStorage.getItem("ai_music_workflow_theme") || "studio-green";
      document.documentElement.dataset.theme = allowed.includes(saved) ? saved : "studio-green";
    })();
  </script>
</head>
<body class="formal-ui-polish ui-density-refined core-workspace-polish">
  <div class="app-frame">
    <header class="app-topbar">
      <div class="app-brand">
        <div class="app-mark"><img class="app-mark-img" src="/assets/brand/app-mark-original-06.png" alt="" /></div>
        <div>
          <div class="app-name">音乐创作助手</div>
          <div class="app-subtitle" id="consoleVersion">App UI v1 · 2026-06-14</div>
        </div>
      </div>
      <div class="app-context">
        <div class="app-context-item">
          <span>当前项目</span>
          <strong id="topCurrentProject">未选择项目</strong>
        </div>
        <div class="app-context-item">
          <span>工作区</span>
          <strong>本地控制台</strong>
        </div>
      </div>
      <div class="app-top-actions">
        <div class="app-view-switch" aria-label="切换工作区">
          <button class="app-view-button active" id="viewHomeButton" onclick="setConsoleView('home')">工作台</button>
          <button class="app-view-button" id="viewReviewButton" onclick="setConsoleView('review')">审核中心</button>
          <button class="app-view-button" id="viewSunoButton" onclick="setConsoleView('suno')">出歌中心</button>
          <button class="app-view-button" id="viewFinalButton" onclick="setConsoleView('final')">定稿中心</button>
          <button class="app-view-button" id="viewAssistantButton" onclick="setConsoleView('assistant')">沟通中心</button>
          <button class="app-view-button" id="viewRecordsButton" onclick="setConsoleView('records')">项目记录</button>
          <button class="app-view-button" id="viewSettingsButton" onclick="setConsoleView('settings')">设置中心</button>
        </div>
        <button class="btn small" onclick="refreshAll()">刷新</button>
      </div>
    </header>
    <section class="studio-summary compact-studio-summary" id="studioSummary">
      <div class="studio-summary-title">
        <div class="section-kicker">制作项目总览</div>
        <h1 id="studioSummaryTitle">选择一个项目</h1>
        <div class="studio-summary-meta">
          <span id="studioSummaryStage" class="status idle">未选择</span>
          <span id="studioSummaryPath" class="muted">本地工作区控制台</span>
        </div>
      </div>
      <div class="studio-summary-metrics" aria-label="项目状态总览">
        <div class="studio-metric danger">
          <span id="studioMetricReviewLabel">待审核</span>
          <strong id="studioMetricReview">0</strong>
        </div>
        <div class="studio-metric warning">
          <span>出歌中</span>
          <strong id="studioMetricRunning">0</strong>
        </div>
        <div class="studio-metric info">
          <span>已完成</span>
          <strong id="studioMetricFinal">0</strong>
        </div>
        <div class="studio-metric">
          <span>可用模型</span>
          <strong id="studioMetricModels">0</strong>
        </div>
      </div>
      <div class="studio-summary-actions">
        <button class="btn primary" onclick="openTaskFocus()">处理当前任务</button>
        <button class="btn" onclick="setConsoleView('review')">审核中心</button>
      </div>
    </section>
    <div class="shell app-shell compact-home-shell">
    <aside class="workspace-rail compact-project-rail">
      <div class="rail-header">
        <div>
          <div class="section-kicker">项目工作区</div>
          <h2 class="rail-title">新建与选择项目</h2>
          <p class="rail-subtitle compact">录入新需求、筛选项目。</p>
        </div>
        <div class="rail-actions">
          <button class="btn small" onclick="refreshAll()">刷新项目</button>
        </div>
      </div>
      <details class="panel control-panel" id="createProjectDrawer" data-ui="create-project-drawer">
        <summary class="create-project-summary">
          <div>
            <div class="create-project-summary-line">
              <h2>新建项目</h2>
              <span>Word/PDF 或手动录入</span>
            </div>
          </div>
        </summary>
        <div class="brief-import-card">
          <div class="brief-import-head">
            <div>
              <strong>导入需求文档</strong>
              <div class="muted">支持 .docx 和可复制文本的 .pdf；只在本机解析，导入后仍可手动调整。</div>
            </div>
            <span class="status ready">本机解析</span>
          </div>
          <div class="brief-import-row">
            <input id="briefDocumentInput" type="file" accept=".docx,.pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,application/pdf" />
            <button class="btn small" onclick="importBriefDocument()">识别并填入</button>
          </div>
          <div id="briefImportStatus" class="brief-import-status">未选择文档</div>
        </div>
        <div class="wizard-steps">
          <button id="createStep1" class="wizard-step active" onclick="switchCreateStep(1)">1 项目信息</button>
          <button id="createStep2" class="wizard-step" onclick="switchCreateStep(2)">2 创作需求</button>
          <button id="createStep3" class="wizard-step" onclick="switchCreateStep(3)">3 确认创建</button>
        </div>
        <div id="createPage1" class="wizard-page active">
          <div class="field"><label>项目名</label><input id="newName" placeholder="例如 douluo_ten_rounds" /></div>
          <div class="field"><label>IP / 作品名</label><input id="briefIpTitle" placeholder="例如 斗罗大陆2绝世唐门" /></div>
          <div class="two-col">
            <div class="field"><label>歌曲用途</label><select id="briefSongUse">
              <option value="">未选择</option>
              <option>主题曲</option>
              <option>插曲</option>
              <option>宣传曲</option>
              <option>角色曲</option>
              <option>商单 Demo</option>
            </select></div>
            <div class="field"><label>截止时间</label><input id="briefDeadline" placeholder="可选" /></div>
          </div>
          <div class="field compact"><label>目标听众</label><textarea id="briefAudience" placeholder="年龄、性别、平台、核心画像"></textarea></div>
          <div class="actions"><button class="btn primary" onclick="switchCreateStep(2)">下一步</button></div>
        </div>
        <div id="createPage2" class="wizard-page">
          <div class="field compact"><label>核心情绪</label><textarea id="briefCoreEmotion" placeholder="孤勇、燃爽、压迫、反击、爆发..."></textarea></div>
          <div class="field compact"><label>曲风与参考歌</label><textarea id="briefStyleRefs" placeholder="热血战斗歌；参考 The Fear / 逆战..."></textarea></div>
          <div class="field"><label>关键词</label><input id="briefKeywords" placeholder="十轮、赌局、战旗、孤身、万军..." /></div>
          <div class="field compact"><label>必须出现</label><textarea id="briefMust" placeholder="必须保留的人物、情节、意象、表达"></textarea></div>
          <div class="field compact"><label>禁止方向</label><textarea id="briefAvoid" placeholder="不要太恋爱、不要古风堆词、不要空泛口号..."></textarea></div>
          <div class="field compact"><label>补充背景</label><textarea id="briefBackground" placeholder="剧情背景、客户要求、参考说明"></textarea></div>
          <div class="actions">
            <button class="btn" onclick="switchCreateStep(1)">上一步</button>
            <button class="btn primary" onclick="switchCreateStep(3)">整理需求</button>
          </div>
        </div>
        <div id="createPage3" class="wizard-page">
          <div class="field"><label>整理后的完整需求</label><textarea id="newBrief" class="wizard-preview" oninput="this.dataset.autoBrief='0'" placeholder="系统会自动整理，也可以直接粘贴完整需求；中文长文本优先在这里输入，避免命令行参数乱码"></textarea></div>
          <div class="actions">
            <button class="btn" onclick="switchCreateStep(2)">上一步</button>
            <button class="btn" onclick="updateBriefPreview()">重新整理</button>
            <button class="btn primary" onclick="createProject()">创建项目</button>
          </div>
        </div>
      </details>
      <h2 class="project-list-heading">项目列表</h2>
      <div class="project-search">
        <input id="projectSearch" placeholder="搜索项目名、阶段、最近动作或分组" oninput="renderProjectList()" />
      </div>
      <div class="project-filter-panel compact" aria-label="项目筛选">
        <div class="project-filter-toolbar">
          <div class="project-filter-mode">
            <div class="project-filter-head">
              <div>
                <div class="project-filter-title-row">
                  <span class="project-filter-step">1</span>
                  <div class="project-filter-title">项目阶段</div>
                </div>
                <div class="project-filter-mini-hint">按阶段查找。</div>
              </div>
              <span class="status ready">常用筛选</span>
            </div>
            <div class="filter-tabs project-progress-tabs">
              <button id="filter-main" class="active" data-filter-tier="primary" onclick="setProjectFilter('main')">进行中</button>
              <button id="filter-review" data-filter-tier="primary" onclick="setProjectFilter('review')">待审核</button>
              <button id="filter-running" data-filter-tier="primary" onclick="setProjectFilter('running')">出歌中</button>
              <button id="filter-final" data-filter-tier="primary" onclick="setProjectFilter('final')">已完成</button>
            </div>
          </div>
          <details id="projectMoreFilterDetails" class="learning-filter-details compact project-more-filter-details">
            <summary>
              <div>
                <div class="project-filter-advanced-label"><strong>更多筛选</strong> · 测试、归档与学习</div>
                <div class="project-filter-mini-hint">测试/归档/学习按需展开。</div>
              </div>
              <span id="projectMoreFilterBadge" class="status idle">高级筛选未启用</span>
            </summary>
            <div class="learning-filter-body project-more-filter-body">
              <div class="filter-tabs secondary-filter-tabs" aria-label="项目辅助筛选">
                <button id="filter-archived" data-filter-tier="advanced" onclick="setProjectFilter('archived')">已归档</button>
                <button id="filter-test" data-filter-tier="advanced" onclick="setProjectFilter('test')">测试项目</button>
              </div>
              <details id="learningFilterDetails" class="learning-filter-details nested">
                <summary>
                  <div>
                    <div class="project-filter-advanced-label"><strong>学习状态</strong></div>
                    <div class="project-filter-mini-hint">学习样本审核时使用。</div>
                  </div>
                  <span id="learningFilterBadge" class="status idle">全部学习状态</span>
                </summary>
                <div class="learning-filter-body">
                  <div class="filter-tabs learning-filter-tabs" aria-label="学习状态筛选">
                    <button id="learning-filter-all" class="active" data-filter-tier="advanced" onclick="setProjectLearningFilter('all')">全部学习状态</button>
                    <button id="learning-filter-learned" data-filter-tier="advanced" onclick="setProjectLearningFilter('learned')">已归档并学习</button>
                    <button id="learning-filter-archived_without_learning" data-filter-tier="advanced" onclick="setProjectLearningFilter('archived_without_learning')">已归档未学习</button>
                    <button id="learning-filter-learning_rejected" data-filter-tier="advanced" onclick="setProjectLearningFilter('learning_rejected')">学习被拒绝</button>
                    <button id="learning-filter-learning_waiting_review" data-filter-tier="advanced" onclick="setProjectLearningFilter('learning_waiting_review')">待学习审核</button>
                    <button id="learning-filter-learning_feedback_received" data-filter-tier="advanced" onclick="setProjectLearningFilter('learning_feedback_received')">学习需调整</button>
                  </div>
                  <div class="actions">
                    <button class="btn small" onclick="setProjectLearningFilter('all')">清除学习筛选</button>
                    <button class="btn small" onclick="clearProjectAdvancedFilters()">清除高级筛选</button>
                  </div>
                </div>
              </details>
            </div>
          </details>
        </div>
        <div id="projectFilterSummary" class="project-filter-summary">查看：进行中</div>
      </div>
      <div id="projectCount" class="project-count">读取项目中...</div>
      <div id="projects" class="project-list-shell"></div>
      <section class="panel onboarding-panel compact-onboarding" id="onboardingGuide">
        <div class="onboarding-head">
          <div>
            <h2>开工向导</h2>
            <div class="muted">第一次使用时按这里完成模型、审核、Suno、风格库、备份和项目创建。</div>
          </div>
          <span class="status idle">等待读取</span>
        </div>
        <div id="onboardingChecklist" class="onboarding-steps"></div>
      </section>
    </aside>
    <main class="work-surface home-density-compact project-workspace-stage">
      <div class="topline project-dossier-card">
        <div class="project-detail-head">
          <div class="project-detail-kicker">当前项目档案</div>
          <div class="project-detail-title-line">
            <span class="project-detail-dot" aria-hidden="true"></span>
            <h1 id="title">选择一个项目</h1>
          </div>
          <div class="project-detail-meta">
            <span id="projectHeaderKind">本地工作区</span>
            <span id="projectHeaderProgress">等待选择项目</span>
          </div>
          <div id="subtitle" class="project-detail-path">本地工作区控制台</div>
          <div class="project-detail-actions">
            <span class="help-wrap" data-help-scope="project-rename"><button class="btn small" onclick="renameCurrentProject()">修改项目名</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">只修改当前项目显示名和文件夹命名，不会重新生成方案、歌词或音频。</span></span>
          </div>
        </div>
        <div class="project-detail-status"><div id="stageBadge" class="status idle">未选择</div></div>
      </div>
      <section class="panel task-deck task-command-center" id="producerTaskDeck">
        <div class="task-deck-head task-command-head">
          <div>
            <h2>制作人任务台</h2>
            <div class="muted">这里优先显示当前最需要制作人判断的事。</div>
          </div>
          <span class="status idle">等待项目数据</span>
        </div>
        <div class="task-decision-layout">
          <div class="task-card primary task-focus-card">
            <div class="task-label">今天先处理</div>
            <div class="task-title">选择一个项目</div>
            <div class="task-note">左侧选择项目后，这里会显示当前最适合执行的下一步。</div>
          </div>
          <div class="task-side-stack">
            <div class="task-card compact">
              <div class="task-label">等待你决定</div>
              <div class="task-note">读取项目中...</div>
            </div>
            <div class="task-card compact">
              <div class="task-label">项目概览</div>
              <div class="task-note">读取项目中...</div>
            </div>
          </div>
        </div>
      </section>
      <section class="panel settings-home-overview priority-settings-panel settings-only-panel low-priority-home-panel" id="settingsHomeOverview">
        <div class="settings-home-head">
          <div>
            <h2>准备状态与设置中心</h2>
            <div class="muted">首页只显示状态总览；配置、检测、备份和诊断进入设置页处理。</div>
          </div>
          <span class="help-wrap" data-help-scope="settings-entry"><button class="btn small primary" onclick="openSettingsSection('models')">进入设置页</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">跳到设置中心的模型配置页；不会自动测试模型，也不会显示或上传密钥。</span></span>
        </div>
        <div id="setupStrip" class="setup-strip"></div>
        <div id="setupCenter" class="setup-center settings-home-grid">
          <div class="setup-grid settings-home-grid setup-loading-card">
            <div class="setup-item settings-home-card">
              <div class="setup-item-head">
                <strong>读取准备状态</strong>
                <span class="status idle">读取中</span>
              </div>
              <div class="muted">正在读取模型、飞书、Suno、音频工具和风格库状态。</div>
            </div>
          </div>
        </div>
        <pre id="configOutput" hidden>等待操作</pre>
        <div id="modelRoutingPanel" hidden></div>
        <div id="setupDebugInfo" hidden></div>
      </section>
      <div class="cards system-status-cache" hidden>
        <div class="metric"><span class="muted">模型</span><strong id="modelMetric">-</strong></div>
        <div class="metric"><span class="muted">飞书监听</span><strong id="feishuMetric">-</strong></div>
        <div class="metric"><span class="muted">音频工具</span><strong id="audioMetric">-</strong></div>
        <div class="metric"><span class="muted">任务</span><strong id="jobMetric">空闲</strong></div>
      </div>
      <details id="homeSupportOverviewDrawer" class="panel low-priority-home-panel home-support-overview-drawer">
        <summary>
          <div>
            <h2>备用总览</h2>
            <div class="muted">日常优先看任务台；展开查看项目分布和阶段进度。</div>
          </div>
          <span class="status idle">可展开</span>
        </summary>
        <div class="home-support-overview-body">
          <section class="dashboard compact-dashboard-panel">
            <h3>今日工作台</h3>
            <div id="dashboardGrid" class="dashboard-grid"></div>
          </section>
          <section class="workflow-panel compact-workflow-panel">
            <h3>阶段进度</h3>
            <div id="projectStageBrief" class="stage-brief project-stage-brief">
              <div class="project-stage-brief-cell">
                <div class="home-brief-label">阶段</div>
                <strong id="workflowStage">未选择项目</strong>
              </div>
              <div class="project-stage-brief-cell">
                <div class="home-brief-label">原因</div>
                <strong id="workflowWhy">选择项目后显示。</strong>
              </div>
              <div class="project-stage-brief-cell">
                <div class="home-brief-label">下一步</div>
                <strong id="workflowNext">选择项目后显示。</strong>
              </div>
              <div class="project-stage-brief-cell">
                <div class="home-brief-label">决策</div>
                <strong id="workflowDecision">未选择项目</strong>
              </div>
            </div>
            <div id="workflowSteps" class="stepper"></div>
          </section>
        </div>
      </details>
      <section class="panel review-primary home-collapsible-section" id="reviewPanel" data-home-panel="review" style="margin-top:14px">
        <div class="home-panel-top review-panel-top">
          <div>
            <h2>主审核中心</h2>
            <div class="review-panel-summary">审核、听审、定稿、学习样本都在这里。</div>
          </div>
          <span class="help-wrap" data-help-scope="review-collapse"><button class="btn small home-panel-toggle" data-home-panel-toggle="review" onclick="toggleHomePanel('review')">收起</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">只折叠或展开当前浏览器里的审核中心显示，不会提交审核意见或推进流程。</span></span>
        </div>
        <div class="home-panel-body" data-home-panel-body="review">
        <div id="reviewWorkspace" class="review-grid review-workbench">
          <div class="review-hero">
            <div>
              <h2>审核工作台</h2>
              <div class="muted">App 内审核主入口。请选择左侧项目；进入歌词审核、Suno 制作包审核或音频听审阶段后，审核内容会在这里集中处理。</div>
            </div>
            <span class="status idle">未选择项目</span>
          </div>
          <div class="review-note"><strong>飞书移动审核与沟通入口</strong>：手机端可处理审核、听审、反馈和项目沟通；桌面 App 内审核工作台仍可完整使用。</div>
        </div>
        </div>
      </section>
      <section class="panel assistant-panel home-collapsible-section" id="assistantPanel" data-home-panel="assistant">
        <div class="assistant-head home-panel-top">
          <div>
            <div class="assistant-title">
              <h2>制作人对话</h2>
              <span class="status ready">随时沟通</span>
            </div>
            <div class="muted">问进度、记意见、发指令。建议先选项目。</div>
          </div>
          <div class="assistant-model-tools">
            <div>
              <div class="muted">当前对话模型</div>
              <strong id="assistantModelName">读取中</strong>
              <div id="assistantModelNotice" class="muted">真实模型优先；测试模型仅用于流程演示。</div>
            </div>
            <select id="assistantModelSelect" aria-label="选择制作人对话模型"></select>
            <span class="help-wrap" data-help-scope="assistant-model-route"><button class="btn small" onclick="saveAssistantModelRoute()">切换</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">只切换制作人对话区使用的模型，不影响歌词、方案或 Suno 制作包的模型策略。</span></span>
            <span class="help-wrap" data-help-scope="assistant-collapse"><button class="btn small home-panel-toggle" data-home-panel-toggle="assistant" onclick="toggleHomePanel('assistant')">收起</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">只折叠或展开当前浏览器里的制作人对话区，不会清空对话记录。</span></span>
          </div>
        </div>
        <div class="home-panel-body" data-home-panel-body="assistant">
        <div id="assistantStagePrompts" class="assistant-stage-prompts"></div>
        <div id="assistantReviewHandoff" class="assistant-review-handoff">
          <div class="assistant-review-handoff-head">
            <div>
              <strong>审核意见中转</strong>
              <div class="muted">先让助手整理反馈，再回填到对应审核框；确认无误后再正式提交。</div>
            </div>
            <span class="status waiting">人工确认后提交</span>
          </div>
          <div class="field compact">
            <label>助手整理后的审核草稿</label>
            <textarea id="assistantReviewDraft" class="assistant-review-draft" placeholder="可以从下方对话回复点“转成审核草稿”，也可以手动粘贴整理后的意见。"></textarea>
          </div>
          <div class="assistant-review-actions">
            <div class="field compact">
              <label>回填位置</label>
              <select id="assistantReviewDraftTarget" class="review-draft-target">
                <option value="reviewWorkbenchText">审核决策区</option>
              </select>
            </div>
            <button class="btn" onclick="applyAssistantDraftToReview()">回填到审核框</button>
            <span class="help" title="切换到审核中心，把草稿写入所选审核框；不会自动提交。">?</span>
            <button class="btn primary" onclick="submitAssistantDraftAsReview()">作为正式审核提交</button>
            <span class="help" title="先回填到审核框，再按正式审核意见提交；会推进当前审核流程。">?</span>
          </div>
        </div>
        <div id="assistantChatLog" class="chat-log"></div>
        <div class="assistant-quick-row">
          <button class="chip assistantQuickPrompt" onclick="fillAssistantPrompt('现在项目到哪一步了？')">项目进度</button>
          <button class="chip assistantQuickPrompt" onclick="fillAssistantPrompt('这版哪里还可以优化？')">优化建议</button>
          <button class="chip assistantQuickPrompt" onclick="fillAssistantPrompt('把我的反馈整理成下一步修改方案')">整理反馈</button>
          <button class="chip assistantQuickPrompt" onclick="fillAssistantPrompt('重新生成音频，方向更贴近当前项目需求')">重新出歌</button>
        </div>
        <div class="assistant-composer" id="assistantComposer">
          <div class="field">
            <label>随时提问、记录意见或发流程指令</label>
            <textarea id="assistantChatInput" placeholder="例如：这版哪里还可以优化？ / 选取01作为最终结果保存 / 调整提示词：减少中国元素，并重新生成音频" oninput="renderAssistantProcessingPreview()" onkeydown="if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') sendAssistantChatWithStatus()"></textarea>
            <div id="assistantProcessingPreview" class="assistant-processing-preview ready" aria-live="polite">
              <div class="assistant-processing-preview-head">
                <span class="assistant-processing-preview-title">发送前判断</span>
                <span class="status idle">等待输入</span>
              </div>
              <div class="assistant-processing-preview-reason">输入内容后，这里会先提示本地处理、模型生成、费用和项目状态影响。</div>
            </div>
          </div>
          <div class="assistant-send-stack">
            <span class="help-wrap" data-help-scope="assistant-send"><button class="btn primary" onclick="sendAssistantChatWithStatus()">发送</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">发送前会先判断本地处理还是调用模型；可能产生费用或推进流程时会在预览区提示。</span></span>
            <span class="help-wrap" data-help-scope="assistant-clear"><button class="btn" onclick="document.getElementById('assistantChatInput').value=''; renderAssistantProcessingPreview()">清空</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">只清空当前输入框，不删除对话记录，也不会修改项目状态。</span></span>
          </div>
        </div>
        </div>
      </section>
      <section id="actionFeedbackPanel" class="action-feedback" style="display:none"></section>
      <section class="panel finalization-workspace" id="finalizationPanel" style="display:none">
        <div class="review-hero">
          <div>
            <h2>定稿中心</h2>
            <div class="suno-compact-hint">项目完成后的复盘、学习样本审核和归档入口。</div>
          </div>
          <span class="status idle" id="finalizationStatus">未进入定稿</span>
        </div>
        <div id="quickReview"></div>
      </section>
      <section class="panel suno-recovery" id="sunoRecoverySection" style="margin-top:14px">
        <div id="sunoRecoveryPanel">
          <div class="review-hero">
            <div>
              <h2>Suno 出歌驾驶舱</h2>
              <div class="suno-compact-hint">出歌中心 · 出歌阶段显示 Chrome、Suno、批次和音频状态。</div>
            </div>
            <span class="status idle">未选择项目</span>
          </div>
          <div class="module-empty-line"><strong>当前还未进入出歌；歌词和 Suno 制作包通过后，这里会出现生成数量和出歌任务。</strong></div>
        </div>
      </section>
      <div class="grid" id="projectOperationsGrid">
        <section class="panel project-operations-panel low-priority-home-panel">
          <details id="projectOperationsDrawer" class="project-operations-drawer">
            <summary>
              <div>
                <h2>辅助工具箱</h2>
                <div class="muted">备用操作、恢复工具和关键产物集中在这里；正常推进请优先使用任务台和审核中心。</div>
              </div>
              <span class="status idle">低频工具</span>
            </summary>
            <div class="project-operations-body">
              <div id="actionHint" class="muted">选择项目后，这里只显示备用操作和恢复工具；正常推进请优先使用任务台。</div>
              <div id="projectOperationsEmptyHint" class="project-operations-empty-hint">
                <strong>还没选择项目</strong>
                <div class="muted">选择项目后，这里会显示不常用但可追溯的工具；日常流程入口仍在任务台和审核中心。</div>
                <div class="project-operations-mini-grid">
                  <div class="project-operations-mini-card">
                    <strong>备用操作</strong>
                    <div class="muted">手动执行或继续某个低频流程。</div>
                  </div>
                  <div class="project-operations-mini-card">
                    <strong>恢复工具</strong>
                    <div class="muted">流程中断、Suno 状态异常时再使用。</div>
                  </div>
                  <div class="project-operations-mini-card">
                    <strong>关键产物</strong>
                    <div class="muted">快速打开方案、歌词、制作包和听审报告。</div>
                  </div>
                </div>
              </div>
              <div id="recoveryPanel"></div>
              <div id="actions" class="actions"></div>
              <h3 class="project-operations-section-title">关键产物入口</h3>
              <div id="artifacts" class="list"></div>
            </div>
          </details>
        </section>
      </div>
      <section class="panel project-records-panel low-priority-home-panel compact-records-panel" id="projectRecordsPanel" style="margin-top:14px">
        <div class="review-hero">
          <div>
            <h2>项目记录</h2>
            <div class="muted">关键时间线优先；产物历史和调试日志默认作为只读归档。</div>
          </div>
          <span class="status idle">可追溯</span>
        </div>
        <div class="project-records-slim-shell">
          <div id="recordsTimelinePanel" class="project-records-card project-records-primary records-timeline-panel">
            <div class="record-section-head">
              <div>
                <h3>关键时间线</h3>
                <div class="muted">显示关键决策、审核轨迹和最近动作。</div>
              </div>
              <span class="record-section-tag">默认显示</span>
            </div>
            <div id="timeline">选择项目后显示</div>
          </div>
          <details id="recordsArtifactsDrawer" class="project-records-drawer records-artifacts-drawer">
            <summary>
              <div>
                <h3>文件与产物</h3>
                <div class="muted">方案、歌词、制作包、听审报告等项目文件；默认收起，查看资料时再展开。</div>
              </div>
              <span class="status idle">默认收起</span>
            </summary>
            <div class="project-records-drawer-body">
              <div id="recordsArtifacts" class="list">选择项目后显示</div>
            </div>
          </details>
          <details id="recordsRawLogDrawer" class="project-records-drawer records-raw-log-drawer">
            <summary>
              <div>
                <h3>原始调试日志</h3>
                <div class="muted">保留最近运行日志，仅用于排查失败原因；排查时再展开。</div>
              </div>
              <span class="status idle">排查时再展开</span>
            </summary>
            <div class="project-records-drawer-body">
              <pre id="logs">选择项目后显示</pre>
            </div>
          </details>
        </div>
      </section>
    </main>
  </div>
  </div>
  <script>
    let currentProject = "";
    let currentProjectDetail = null;
    let pendingProjectRestoreName = "";
    let timelineFilter = "all";
    let timelineExpanded = false;
    let modelRouting = null;
    let assistantPendingMessages = [];
    let assistantStagePromptCache = [];
    let projectFilter = "main";
    let projectLearningFilter = "all";
    let createWizardStep = 1;
    let allProjects = [];
    let setupStatus = null;
    let onboardingManualExpanded = false;
    let modelGuides = null;
    let modelStatusRows = [];
    let producerLibraryStatus = null;
    let backupStatus = null;
    let desktopAppStatus = null;
    let setupDebugSnapshot = null;
    let lastApiError = "";
    const THEME_STORAGE_KEY = "ai_music_workflow_theme";
    const ONBOARDING_STORAGE_KEY = "ai_music_workflow_onboarding_dismissed";
    const HOME_PANEL_STORAGE_PREFIX = "ai_music_workflow_home_panel_";
    const consoleThemes = [
      {key: "studio-green", label: "松绿", hint: "默认工作台", a: "#213f36", b: "#edf1ee", c: "#fffdf8"},
      {key: "studio-blue", label: "墨蓝", hint: "冷静审稿", a: "#203852", b: "#e7eef4", c: "#ffffff"},
      {key: "warm-paper", label: "暖纸", hint: "柔和长写作", a: "#5a4430", b: "#eee8dc", c: "#fffaf0"},
      {key: "night-desk", label: "夜间", hint: "低亮度", a: "#7ab18e", b: "#151b1d", c: "#263133"}
    ];
    const reviewTemplates = {
      lyrics_review_ready: [
        {id: "lyrics_approve", label: "通过", hint: "方向可用", text: "通过"},
        {id: "lyrics_select_v1", label: "选 V1", hint: "保存为最终歌词", text: "选择V1作为最终歌词"},
        {id: "lyrics_select_v2", label: "选 V2", hint: "保存为最终歌词", text: "选择V2作为最终歌词"},
        {id: "lyrics_minor_revision", label: "小修歌词", hint: "口语/记忆点", text: "修改意见：副歌更口语，强化副歌记忆点，主歌减少设定解释"},
        {id: "lyrics_regenerate", label: "重写歌词", hint: "方向不满意", text: "重新生成歌词"}
      ],
      suno_prompt_ready: [
        {id: "suno_approve_generate", label: "开始出歌", hint: "确认制作包", text: "通过，开始出歌"},
        {id: "suno_high_quality_audio", label: "提升音质", hint: "高品质/人声", text: "修改意见：加入高品质音频，更温暖的人声，加强副歌爆点"},
        {id: "suno_arrangement_revision", label: "改编曲", hint: "鼓组/人声", text: "调整提示词：减少过重鼓组，突出人声，并重新生成音频"},
        {id: "suno_regenerate_prompt", label: "重做制作包", hint: "结构重写", text: "重新生成 Suno 制作包，方向："}
      ],
      suno_ranked: [
        {id: "audio_select_01", label: "填入选 01", hint: "再提交", text: "选取01作为最终结果保存"},
        {id: "audio_select_02", label: "填入选 02", hint: "再提交", text: "选取02作为最终结果保存"},
        {id: "audio_regenerate_all", label: "全部重出", hint: "都不满意", text: "全部不满意，重新生成音频"},
        {id: "audio_prompt_revision", label: "调提示词", hint: "再出一轮", text: "调整提示词：副歌更炸，人声更靠前，并重新生成音频"}
      ],
      learning_review_ready: [
        {id: "learning_approve", label: "加入学习", hint: "长期偏好", text: "通过并加入学习记忆"},
        {id: "learning_archive_only", label: "只归档", hint: "不学习", text: "仅归档，不加入学习"},
        {id: "learning_revise_summary", label: "改学习摘要", hint: "先修正", text: "修改意见：这次是流程测试，不代表长期偏好"}
      ]
    };
    const actionLabels = {
      make_strategy: "生成创作方案",
      write_lyrics: "生成歌词",
      polish_lyrics: "整理候选歌词",
      send_lyrics_review: "推送歌词审核",
      apply_review: "确认歌词定稿",
      review_feedback: "提交审核意见",
      make_suno_prompt: "生成 Suno 制作包",
      send_suno_review: "推送 Suno 制作包审核",
      generate_suno: "开始 Suno 出歌",
      run_suno_browser_plan: "生成网页执行计划",
      run_suno_browser_execute: "执行 Suno 网页自动化",
      continue_suno: "自动继续下一步",
      rank_suno: "下载全部音频并推送成品听审",
      reconcile_suno_state: "检查/修复音频状态",
      write_project_review: "保存本项目复盘",
      submit_learning_review: "提交学习样本审核",
      resync_feishu_review: "重新同步飞书",
      archive_project: "仅归档项目"
    };
    const toolboxActionLabels = {
      make_strategy: "手动生成方案",
      write_lyrics: "手动生成歌词",
      polish_lyrics: "整理歌词候选",
      apply_review: "去审核中心",
      review_feedback: "去审核中心",
      make_suno_prompt: "手动生成制作包",
      generate_suno: "创建出歌任务",
      run_suno_browser_plan: "检查执行计划",
      run_suno_browser_execute: "执行网页出歌",
      continue_suno: "继续/恢复流程",
      rank_suno: "整理下载音频",
      reconcile_suno_state: "修复音频状态",
      write_project_review: "去定稿中心",
      submit_learning_review: "去定稿中心",
      resync_feishu_review: "重新同步飞书",
      archive_project: "去定稿中心"
    };
    const toolboxActionOrder = [
      "review_feedback", "apply_review", "write_project_review", "submit_learning_review",
      "continue_suno", "reconcile_suno_state", "run_suno_browser_plan",
      "make_strategy", "write_lyrics", "polish_lyrics", "make_suno_prompt", "generate_suno", "rank_suno",
      "run_suno_browser_execute", "resync_feishu_review", "archive_project"
    ];
    const actionGroupLabels = {
      review: "人工处理入口",
      recovery: "恢复与排障",
      recommended: "手动生成整理",
      danger: "外部执行归档"
    };
    const setupHelpText = {
      loadModels: "打开独立模型配置中心，集中查看接入状态、填写 API Key、保存配置和发起真实测试。",
      testModels: "会对当前 active 模型发起极短 API 请求，用来确认 Key、额度和网络是否可用。可能产生少量 API 费用。",
      loadAudioTools: "检查本地音频分析能力，包括基础音频读取和可选深度分轨工具，不会上传音频。",
      loadLibrary: "打开本机制作人风格库文件夹，并同步显示素材数量和画像状态。不会上传文件，也不会自动学习未归档项目。",
      exportBackup: "生成一个不含 API Key、本机凭证、原始 config、日志和 Chrome 缓存的迁移包，用于换电脑或版本升级。",
      importBackup: "从本机迁移包导入 projects 和 producer_style_library。默认不覆盖同名文件，导入后需要重新配置凭证。",
      openBackupFolder: "打开本机 backups 文件夹，查看已生成的迁移包。",
      checkDesktopApp: "检查未来桌面 App/安装包是否具备安全封装条件，不会执行真实打包。",
      writeDesktopAppManifest: "生成桌面 App 封装清单，明确包含源码和必须排除的本机数据。",
      releaseSafetyCheck: "扫描可分发文件、封装清单和敏感信息边界；不调用模型、飞书或 Suno。",
      consoleScreenshotCheck: "用 Playwright 打开本地控制台首页和模型配置页，按桌面、窄屏、手机尺寸截图并检查溢出、空白页和关键面板。",
      showLocalQaGuide: "说明本地 QA 截图巡检依赖 Playwright 和 Chromium；它只访问本机控制台，不调用外部服务。",
      installDesktopLauncher: "生成一个本机双击启动器，保存到 desktop_launcher/。它会启动本地控制台并打开浏览器，不包含任何 API Key。",
      openDesktopLauncherFolder: "打开本机启动器所在文件夹，方便把启动器复制到桌面快捷使用。",
      openSunoBrowser: "会打开带 9222 调试端口的 Chrome，并进入 Suno Create 页面。不会自动登录或处理验证。",
      showFeishuGuide: "说明飞书接入需要的 App ID、App Secret、群 Chat ID 和机器人权限，不会发送消息。",
      showSunoGuide: "说明 Suno 自动化前需要制作人手动完成的登录和首次验证步骤。",
      showMaintenanceGuide: "打开维护与诊断说明。这里放界面截图巡检、封装检查和发布前安全扫描，日常创作不需要频繁使用。",
      focusCreateProject: "把光标移动到新建项目入口，方便开始创建第一个项目。"
    };
    const setupActionLabels = {
      loadModels: "打开模型配置",
      testModels: "真实测试模型",
      loadAudioTools: "检查音频工具",
      loadLibrary: "打开风格库",
      exportBackup: "生成迁移备份",
      importBackup: "导入迁移包",
      openBackupFolder: "打开备份文件夹",
      checkDesktopApp: "检查封装状态",
      writeDesktopAppManifest: "生成封装清单",
      releaseSafetyCheck: "发布前安全检查",
      consoleScreenshotCheck: "界面截图巡检",
      showLocalQaGuide: "本地 QA 说明",
      installDesktopLauncher: "生成本机启动器",
      openDesktopLauncherFolder: "打开启动器文件夹",
      openSunoBrowser: "打开 Suno 专用浏览器",
      showFeishuGuide: "飞书接入方法",
      showSunoGuide: "Suno 准备说明",
      showMaintenanceGuide: "维护诊断说明",
      focusCreateProject: "创建项目"
    };
    const actionHelpText = {
      make_strategy: "根据项目需求生成创作方案，会调用当前可用文本模型，并写入方案文档。",
      write_lyrics: "按创作方案生成多版歌词候选，会调用文本模型，并进入歌词候选阶段。",
      polish_lyrics: "整理候选歌词并生成审核文档，不会自动定稿。",
      apply_review: "根据审核意见确认最终歌词，会改变项目状态并生成最终歌词文档。",
      review_feedback: "提交当前阶段的审核意见，系统会识别通过、选择版本、修改或重生成。",
      make_suno_prompt: "根据最终歌词和创作方案生成 Suno 可识别的描述、标签和歌词排版。",
      generate_suno: "创建 Suno 出歌任务或网页自动化任务，需要已有 Suno 制作包。",
      run_suno_browser_plan: "生成网页自动化执行计划，用于检查将要填入 Suno 的内容，不会实际点击生成。",
      run_suno_browser_execute: "会控制已登录的 Suno 页面填入制作包并尝试生成歌曲。请先完成登录和首次验证。",
      continue_suno: "根据当前 Suno 状态继续下一步，可能检查结果、等待音频或推进听审。",
      rank_suno: "下载全部候选音频并生成听审材料，不会自动替制作人排序定稿。",
      reconcile_suno_state: "扫描本地音频和状态文件，尝试修复音频下载或听审状态。",
      write_project_review: "保存本项目复盘，只写入当前项目，不会加入制作人风格库。",
      submit_learning_review: "把拟加入制作人学习库的信息放入 App 内审核工作台，并同步推送飞书；通过后才会写入学习记忆。",
      resync_feishu_review: "把当前待审核内容重新同步到飞书。可能发送飞书消息；App 内审核不会因此被覆盖。",
      archive_project: "只把已定稿项目和复盘复制到本地归档区，不会更新制作人学习记忆。",
      create_branch: "从当前流程节点复制出独立分支项目，后续文件会保存在分支子文件夹中。",
      assistant_chat: "向制作人助手发送消息，可能调用当前助手模型，也可能根据内容触发项目指令。"
    };
    function actionLabel(action, stage) {
      if (action === "review_feedback") {
        if (stage === "suno_ranked") return "提交听审意见";
        if (stage === "suno_prompt_ready") return "提交制作包审核意见";
        if (stage === "lyrics_review_ready") return "提交歌词审核意见";
      }
      return actionLabels[action] || action;
    }
    function actionHelp(action, stage) {
      if (action === "review_feedback") {
        if (stage === "suno_ranked") return "提交听审意见，例如选取01作为最终结果、重新生成音频，或要求调整提示词后重生成。";
        if (stage === "suno_prompt_ready") return "提交制作包审核意见，例如通过、调整提示词，或要求重新生成音频。";
        if (stage === "lyrics_review_ready") return "提交歌词审核意见，例如通过、选择V1、修改意见或重新生成歌词。";
      }
      return actionHelpText[action] || "执行当前流程推荐操作。";
    }
    function helpIcon(text) {
      if (!text) return "";
      const help = esc(text);
      return `<button class="help-icon" type="button" aria-label="${help}" title="${help}">?</button><span class="help-pop">${help}</span>`;
    }
    function artifactButtonLabel(item={}, group="") {
      const rawPath = String(item.path || item.name || "");
      const name = rawPath.split(/[\\\/]/).pop().toLowerCase();
      const full = rawPath.toLowerCase();
      const groupName = String(group || item.group || item.type || item.label || "");
      if (name.includes("strategy")) return "查看创作方案";
      if (name.includes("lyrics_candidates")) return "查看歌词审核稿";
      if (name.includes("lyrics_final") || name.includes("final_lyrics")) return "查看最终歌词";
      if (name.includes("suno_selection_report") || groupName.includes("听审报告")) return "查看听审报告";
      if (name.includes("suno_prompt") || name.includes("prompt_package")) return "查看 Suno 制作包";
      if (name.includes("browser_task")) return "查看出歌任务";
      if (name.includes("execution_plan") || name.includes("browser_plan") || groupName.includes("执行计划")) return "查看网页计划";
      if (name.includes("suno_results") || name.includes("poll") || groupName.includes("结果检查")) return "查看音频结果";
      if (/\.(mp3|wav|m4a|flac)$/i.test(name) || groupName.includes("音频")) return "试听候选音频";
      if (full.includes("\\batches\\") || full.includes("/batches/") || groupName.includes("批次目录")) return "打开出歌批次";
      if (name.endsWith(".json")) return "查看数据文件";
      if (groupName.includes("定稿") || groupName.includes("归档")) return "查看定稿文件";
      if (groupName.includes("复盘") || groupName.includes("学习")) return "查看复盘学习材料";
      if (/\.(docx|md|txt)$/i.test(name)) return "查看文档";
      return "打开相关文件";
    }
    function normalizeOpenButtonLabel(label, onClick) {
      const rawLabel = String(label || "");
      const genericLabels = new Set(["打开", "文件", "文档", "审核文档", "相关文件", "任务文件", "Suno任务文件", "执行计划", "网页执行计划", "批次目录", "结果检查", "音频结果检查"]);
      if (!genericLabels.has(rawLabel)) return label;
      const match = String(onClick || "").match(/openPath\((.*)\)/);
      if (!match) return label;
      try {
        const path = JSON.parse(match[1]);
        return artifactButtonLabel({path, label: rawLabel}, "");
      } catch (err) {
        return label;
      }
    }
    function openPathHelpText(item={}, group="") {
      const label = artifactButtonLabel(item, group);
      const name = item.name || item.label || item.path || "本地文件";
      if (label.includes("批次")) return "打开本轮出歌批次文件夹，用于查看任务、下载结果和候选音频；不会修改项目状态。";
      if (label.includes("音频")) return "打开本地音频文件，方便单独试听或检查下载结果；不会修改项目状态。";
      if (label.includes("网页计划") || label.includes("出歌任务") || label.includes("数据")) return "打开本地自动化数据文件，只用于排查或追溯；不会重新执行出歌。";
      return `打开${name}，只查看本地内容，不会提交审核、生成音频或修改项目状态。`;
    }
    function buttonWithHelp(label, onClick, classes, helpText) {
      const visibleLabel = normalizeOpenButtonLabel(label, onClick);
      return `<span class="help-wrap"><button class="${esc(classes || "btn")}" onclick="${esc(onClick)}">${esc(visibleLabel)}</button>${helpIcon(helpText)}</span>`;
    }
    function setupActionLabel(action, fallback="处理") {
      return setupActionLabels[action] || fallback;
    }
    function actionHint(stage) {
      if (stage === "suno_ranked") return "请先在下方逐首试听音频，再提交最终选择、修改意见，或要求重新生成。";
      if (stage === "suno_prompt_ready") return "请先在下方审核 Suno 制作包，确认后再进入出歌。";
      if (stage === "lyrics_review_ready") return "请先在下方审核歌词候选，选择版本或填写修改意见。";
      if (stage === "suno_browser_needs_attention") return "Suno 网页自动化需要处理，通常是浏览器登录、验证或页面状态需要检查。";
      if (stage === "suno_final_approved") return "项目已完成定稿。保存复盘只记录在本项目；提交学习样本审核并通过后，后续创作才会读取这些制作习惯。";
      return "这里会根据项目阶段显示建议操作；主要审核内容在下方审核工作台。";
    }
    async function api(path, options={}) {
      try {
        const method = String(options.method || "GET").toUpperCase();
        const requestPath = method === "GET"
          ? `${path}${path.includes("?") ? "&" : "?"}_=${Date.now()}`
          : path;
        const headers = {"Content-Type": "application/json", "X-AI-Music-Token": window.AI_MUSIC_API_TOKEN || "", ...(options.headers || {})};
        const res = await fetch(requestPath, {...options, headers, cache: "no-store"});
        if (!res.ok) throw new Error((await res.text()).slice(0, 500));
        return await res.json();
      } catch (err) {
        lastApiError = err.message || String(err);
        const output = document.getElementById("configOutput");
        if (output) output.textContent = `操作失败：${err.message || err}`;
        renderSetupDebugInfo(setupStatus);
        throw err;
      }
    }
    async function loadModelRouting() {
      const data = await api("/api/config/model-routing");
      modelRouting = data;
      renderAssistantModelSelect(data);
      renderModelRoutingPanel(data);
      renderSetupDebugInfo(setupStatus);
    }
    function renderAssistantModelSelect(data) {
      const current = data.assistant || null;
      const picker = data.assistant_picker || {};
      const active = data.active_providers || [];
      const realProviders = picker.real_providers || active.filter(item => !item.is_mock);
      const testProviders = picker.test_providers || active.filter(item => item.is_mock);
      const nameNode = document.getElementById("assistantModelName");
      const select = document.getElementById("assistantModelSelect");
      const notice = document.getElementById("assistantModelNotice");
      if (nameNode) nameNode.textContent = current ? `${current.name} / ${current.model}` : "无可用模型";
      if (!select) return;
      const renderOptions = (items) => items.map(item => {
        const selected = current && current.name === item.name ? "selected" : "";
        const label = item.selection_label || `${item.name} / ${item.model}`;
        return `<option value="${esc(item.name)}" ${selected}>${esc(label)}</option>`;
      }).join("");
      let html = "";
      if (realProviders.length) html += `<optgroup label="真实可用模型">${renderOptions(realProviders)}</optgroup>`;
      if (testProviders.length) html += `<optgroup label="测试模型">${renderOptions(testProviders)}</optgroup>`;
      select.innerHTML = html || `<option value="">无可用模型</option>`;
      select.disabled = !html;
      if (notice) {
        notice.textContent = picker.selection_note || (
          realProviders.length
            ? "真实模型优先；测试模型仅用于流程演示。"
            : "当前仅有测试模型，请先接入真实模型。"
        );
      }
    }
    function renderModelRoutingPanel(data) {
      const panel = document.getElementById("modelRoutingPanel");
      if (!panel) return;
      const active = data.active_providers || [];
      const routes = data.routes || {};
      const purposes = data.available_purposes || Object.keys(routes).map(key => ({
        purpose: key,
        label: routes[key].label || key,
        description: routes[key].description || ""
      }));
      if (!purposes.length) {
        panel.innerHTML = `<div class="muted">暂无可配置的模型使用策略。</div>`;
        return;
      }
      const cards = purposes.map(item => {
        const route = routes[item.purpose] || {};
        const provider = route.provider || null;
        const current = route.configured || "";
        const options = [
          `<option value="" ${current ? "" : "selected"}>自动选择可用模型</option>`,
          ...active.map(model => {
            const selected = model.name === current ? "selected" : "";
            return `<option value="${esc(model.name)}" ${selected}>${esc(model.name)} / ${esc(model.model)}</option>`;
          })
        ].join("");
        const statusClass = provider ? (route.configured_available || !current ? "ready" : "waiting") : "blocked";
        const statusText = provider
          ? (current ? (route.configured_available ? "固定模型" : "回退中") : "自动选择")
          : "无可用模型";
        const modelText = provider ? `${provider.name} / ${provider.model}` : "无可用模型";
        const fallback = route.fallback_reason ? `<div class="muted">${esc(route.fallback_reason)}</div>` : "";
        return `
          <div class="routing-card">
            <div class="routing-card-head">
              <div>
                <strong>${esc(item.label || item.purpose)}</strong>
                <div class="muted">${esc(item.description || "")}</div>
              </div>
              <span class="status ${statusClass}">${esc(statusText)}</span>
            </div>
            <div class="routing-model">当前执行：${esc(modelText)}</div>
            <select id="route_${esc(item.purpose)}">${options}</select>
            ${fallback}
          </div>
        `;
      }).join("");
      panel.innerHTML = `
        <div class="muted">为不同创作环节指定更合适的模型；留空时会自动选择当前可用且健康的模型。</div>
        <div class="routing-grid">${cards}</div>
        <div class="actions">
          ${buttonWithHelp("保存模型策略", "saveModelRoutingStrategy()", "btn primary", "只保存每个环节选择的模型名称，不保存 API Key；保存后后续生成会按这个策略选择模型。")}
          ${buttonWithHelp("全部改为自动", "resetModelRoutingStrategy()", "btn", "清空固定模型选择，让流程按可用性和健康状态自动选择。")}
        </div>
      `;
    }
    async function saveAssistantModelRoute() {
      const select = document.getElementById("assistantModelSelect");
      const assistant = select.value || "";
      const data = await api("/api/config/model-routing", {method:"POST", body: JSON.stringify({assistant})});
      document.getElementById("configOutput").textContent = JSON.stringify(data, null, 2);
      await loadModelRouting();
    }
    async function saveModelRoutingStrategy() {
      const payload = {};
      const routes = modelRouting && modelRouting.routes ? modelRouting.routes : {};
      Object.keys(routes).forEach(purpose => {
        const select = document.getElementById(`route_${purpose}`);
        if (select) payload[purpose] = select.value || "";
      });
      const data = await api("/api/config/model-routing", {method:"POST", body: JSON.stringify(payload)});
      document.getElementById("configOutput").textContent = JSON.stringify(data, null, 2);
      await loadModelRouting();
      await loadSetupStatus();
    }
    async function resetModelRoutingStrategy() {
      const routes = modelRouting && modelRouting.routes ? modelRouting.routes : {};
      Object.keys(routes).forEach(purpose => {
        const select = document.getElementById(`route_${purpose}`);
        if (select) select.value = "";
      });
      await saveModelRoutingStrategy();
    }
    async function refreshAll() {
      allProjects = await api("/api/projects");
      renderStudioSummary();
      renderProducerTaskDeck();
      renderDashboard();
      renderProjectList();
      if (currentProject) await selectProject(currentProject, false);
    }
    async function restoreLastSelectedProject() {
      if (currentProject) return false;
      const saved = lastSelectedProjectName();
      if (!saved) return false;
      const projects = allProjects || [];
      const match = findProjectBySavedName(saved, projects);
      if (!match || !match.name) return false;
      await selectProject(match.name, false);
      return true;
    }
    function projectIdentityValues(project) {
      const raw = [
        project?.name,
        project?.project_name,
        project?.display_name,
        project?.project_card?.folder_hint,
        project?.project_card?.title,
        project?.path ? String(project.path).split(/[\\\\/]/).filter(Boolean).pop() : "",
      ];
      return [...new Set(raw.map(value => String(value || "").trim()).filter(Boolean))];
    }
    function findProjectBySavedName(savedName, projects) {
      const saved = String(savedName || "").trim();
      if (!saved) return null;
      return (projects || []).find(project => projectIdentityValues(project).includes(saved)) || null;
    }
    async function loadSetupStatus() {
      setupStatus = await api("/api/setup-status");
      renderSetupStatus(setupStatus);
      renderOnboardingGuide(setupStatus);
      renderSetupDebugInfo(setupStatus);
      renderStudioSummary();
      renderProducerTaskDeck();
      return setupStatus;
    }
    function renderStudioSummary() {
      const pool = allProjects || [];
      const formalPool = pool.filter(p => !isTestProject(p));
      const current = currentProjectDetail || null;
      const reviewCount = formalPool.filter(p => isPendingReviewProject(p)).length;
      const testReviewCount = pool.filter(p => isTestProject(p) && isPendingReviewProject(p)).length;
      const runningCount = formalPool.filter(p => isRunningProject(p)).length;
      const finalCount = formalPool.filter(p => (p.project_bucket || "") === "final" || p.stage === "suno_final_approved").length;
      const realModelCount = setupStatus && setupStatus.models ? Number(setupStatus.models.real_active_count || 0) : 0;
      const title = current ? (current.display_name || current.name || "当前项目") : "选择一个项目";
      const stage = current ? (current.stage_label || current.stage || "刚创建") : "未选择";
      const tone = current ? (current.status_tone || "idle") : "idle";
      const path = current ? `${current.project_kind || "正式项目"} · ${current.progress_label || ""}` : "从左侧选择项目，右侧会显示当前最该处理的工作";
      const titleNode = document.getElementById("studioSummaryTitle");
      const stageNode = document.getElementById("studioSummaryStage");
      const pathNode = document.getElementById("studioSummaryPath");
      if (titleNode) titleNode.textContent = title;
      if (stageNode) {
        stageNode.className = `status ${tone}`;
        stageNode.textContent = stage;
      }
      if (pathNode) pathNode.textContent = testReviewCount && !reviewCount ? `${path} · 测试项目另有 ${testReviewCount} 项待审核` : path;
      const setMetric = (id, value) => {
        const node = document.getElementById(id);
        if (node) node.textContent = String(Number(value || 0));
      };
      setMetric("studioMetricReview", reviewCount);
      const reviewLabelNode = document.getElementById("studioMetricReviewLabel");
      if (reviewLabelNode) reviewLabelNode.textContent = testReviewCount ? "正式待审核" : "待审核";
      setMetric("studioMetricRunning", runningCount);
      setMetric("studioMetricFinal", finalCount);
      setMetric("studioMetricModels", realModelCount);
    }
    function renderOnboardingGuide(data) {
      const panel = document.getElementById("onboardingGuide");
      const list = document.getElementById("onboardingChecklist");
      if (!panel || !list) return;
      const onboarding = (data && data.onboarding) || {};
      const steps = onboarding.steps || [];
      const guideState = localStorage.getItem(ONBOARDING_STORAGE_KEY);
      const completeCount = Number(onboarding.complete_count || steps.filter(item => item.done).length || 0);
      const totalCount = Number(onboarding.total_count || steps.length || 0);
      const autoCollapseComplete = Boolean(onboarding.complete) && guideState !== "0";
      const autoCollapseForProject = Boolean(currentProject) && !onboardingManualExpanded;
      const autoCollapseDefault = guideState !== "0" && !onboardingManualExpanded;
      if (guideState === "1" || autoCollapseComplete || autoCollapseForProject || autoCollapseDefault) {
        renderOnboardingCollapsed(panel, list, onboarding, completeCount, totalCount);
        return;
      }
      panel.classList.remove("collapsed");
      panel.style.display = "";
      panel.querySelector(".onboarding-head").innerHTML = `
        <div>
          <h2>${esc(onboarding.title || "开工向导")}</h2>
          <div class="muted">${esc(onboarding.summary || "第一次使用时按这里完成基础准备。")}</div>
        </div>
        <div class="actions">
          <span class="status ${onboarding.complete ? "ready" : "waiting"}">${completeCount}/${totalCount || 0}</span>
          ${buttonWithHelp("收起", "dismissOnboardingGuide()", "btn small", "只在当前浏览器本地收起开工向导；不会写入项目或备份。")}
        </div>
      `;
      list.innerHTML = steps.map((item, index) => `
        <div class="onboarding-step ${item.done ? "done" : ""}">
          <span class="status ${item.done ? "ready" : "waiting"}">${item.done ? "完成" : `第 ${index + 1} 步`}</span>
          <strong>${esc(item.label || "")}</strong>
          <div class="muted">${esc(item.detail || "")}</div>
          <div class="actions">${buttonWithHelp(item.done ? "查看" : "处理", `runSetupAction(${JSON.stringify(onboardingSetupAction(item.action || ""))})`, `btn small ${item.done ? "" : "primary"}`, onboardingHelpText(item.action || ""))}</div>
        </div>
      `).join("");
    }
    function onboardingSetupAction(action) {
      if (action === "showFeishuGuide") return "openSettingsFeishu";
      if (action === "loadLibrary") return "openSettingsLibrary";
      if (action === "showSunoGuide") return "openSettingsSuno";
      if (action === "loadAudioTools") return "openSettingsAudio";
      if (action === "exportBackup") return "openSettingsBackup";
      return action || "";
    }
    function onboardingHelpText(action) {
      if (action === "showFeishuGuide") return "打开飞书设置页，查看 App 内审核、飞书移动审核和接入说明。";
      if (action === "loadLibrary") return "打开制作人风格与学习库设置页，查看素材库路径、学习画像和音频分析入口。";
      if (action === "showSunoGuide") return "打开 Suno 设置页，查看专用浏览器、登录和首次验证说明。";
      if (action === "loadAudioTools") return "打开音频工具设置页，查看本机音频分析能力。";
      if (action === "exportBackup") return "打开备份设置页，生成或导入不含本机凭证的迁移包。";
      return setupHelpText[action] || "打开对应设置入口，不会自动触发真实外部调用。";
    }
    function renderOnboardingCollapsed(panel, list, onboarding, completeCount, totalCount) {
      panel.classList.add("collapsed");
      const done = Boolean(onboarding && onboarding.complete);
      panel.style.display = "";
      const message = done ? "基础准备已完成；需要复查时可展开。" : "已收起；仍有准备项可继续处理。";
      panel.querySelector(".onboarding-head").innerHTML = `
        <div class="onboarding-collapsed" id="onboardingGuideCollapsed">
          <div>
            <div class="onboarding-collapsed-title">开工向导</div>
            <div class="muted">${esc(message)}</div>
          </div>
          <div class="onboarding-collapsed-meta">
            <span class="status ${done ? "ready" : "waiting"}">${completeCount}/${totalCount || 0}</span>
            ${buttonWithHelp("展开", "expandOnboardingGuide()", "btn small", "展开开工向导，只影响当前浏览器本地显示，不会写入项目或触发外部调用。")}
          </div>
        </div>
      `;
      list.innerHTML = "";
    }
    function expandOnboardingGuide() {
      onboardingManualExpanded = true;
      localStorage.setItem(ONBOARDING_STORAGE_KEY, "0");
      if (setupStatus) renderOnboardingGuide(setupStatus);
    }
    function dismissOnboardingGuide() {
      onboardingManualExpanded = false;
      localStorage.setItem(ONBOARDING_STORAGE_KEY, "1");
      if (setupStatus) renderOnboardingGuide(setupStatus);
    }
    function applyHomePanelState(key) {
      const panel = document.querySelector(`[data-home-panel="${key}"]`);
      if (!panel) return;
      const collapsed = localStorage.getItem(`${HOME_PANEL_STORAGE_PREFIX}${key}`) === "1";
      panel.classList.toggle("collapsed", collapsed);
      const button = document.querySelector(`[data-home-panel-toggle="${key}"]`);
      if (button) button.textContent = collapsed ? "展开" : "收起";
    }
    function applyHomePanelStates() {
      ["review", "assistant"].forEach(applyHomePanelState);
    }
    function setHomePanelCollapsed(key, collapsed) {
      if (collapsed) localStorage.setItem(`${HOME_PANEL_STORAGE_PREFIX}${key}`, "1");
      else localStorage.removeItem(`${HOME_PANEL_STORAGE_PREFIX}${key}`);
      applyHomePanelState(key);
    }
    function toggleHomePanel(key) {
      const collapsed = localStorage.getItem(`${HOME_PANEL_STORAGE_PREFIX}${key}`) === "1";
      setHomePanelCollapsed(key, !collapsed);
    }
    function expandHomePanel(key) {
      setHomePanelCollapsed(key, false);
    }
    function initialConsoleViewFromUrl() {
      const params = new URLSearchParams(window.location.search);
      const view = params.get("view") || "";
      return ["review", "suno", "final", "assistant", "records", "settings"].includes(view) ? view : "home";
    }
    function selectedProjectNameFromUrl() {
      const params = new URLSearchParams(window.location.search);
      return (params.get("project") || "").trim();
    }
    function lastSelectedProjectName() {
      const fromUrl = selectedProjectNameFromUrl();
      if (fromUrl) return fromUrl;
      try { return localStorage.getItem("ai_music_workflow_last_project") || ""; } catch (err) { return ""; }
    }
    function renderPendingProjectRestoreState(name) {
      const pendingName = String(name || "").trim();
      if (!pendingName || currentProjectDetail) return;
      const titleNode = document.getElementById("title");
      const topNode = document.getElementById("topCurrentProject");
      const subtitleNode = document.getElementById("subtitle");
      const stageNode = document.getElementById("stageBadge");
      const kindNode = document.getElementById("projectHeaderKind");
      const progressNode = document.getElementById("projectHeaderProgress");
      if (titleNode) titleNode.textContent = "正在读取项目资料";
      if (topNode) topNode.textContent = pendingName;
      if (subtitleNode) subtitleNode.textContent = `正在加载：${pendingName}`;
      if (stageNode) {
        stageNode.className = "status waiting";
        stageNode.textContent = "读取中";
      }
      if (kindNode) kindNode.textContent = "项目深链";
      if (progressNode) progressNode.textContent = "正在恢复上次选择";
    }
    function updateConsoleUrlViewParam(next) {
      try {
        const url = new URL(window.location.href);
        if (next && next !== "home") url.searchParams.set("view", next);
        else url.searchParams.delete("view");
        if (currentProject) url.searchParams.set("project", currentProject);
        window.history.replaceState({}, "", `${url.pathname}${url.search}${url.hash}`);
      } catch (err) {}
    }
    function updateConsoleUrlProjectParam(name) {
      try {
        const url = new URL(window.location.href);
        if (name) url.searchParams.set("project", name);
        else url.searchParams.delete("project");
        window.history.replaceState({}, "", `${url.pathname}${url.search}${url.hash}`);
      } catch (err) {}
    }
    function consoleUrlWithProject(path="/") {
      const url = new URL(path, window.location.origin);
      const project = (currentProject || lastSelectedProjectName() || "").trim();
      if (project) url.searchParams.set("project", project);
      return url;
    }
    function selectedConsoleViewName() {
      const current = (document.body.dataset.consoleView || initialConsoleViewFromUrl() || "home").trim();
      return ["review", "suno", "final", "assistant", "records", "settings"].includes(current) ? current : "home";
    }
    function settingsUrlWithProject(path) {
      const url = new URL(path, window.location.origin);
      url.searchParams.set("v", "settings-pages-20260615");
      url.searchParams.set("t", Date.now());
      const project = (currentProject || lastSelectedProjectName() || "").trim();
      if (project) url.searchParams.set("returnProject", project);
      const returnView = selectedConsoleViewName();
      if (returnView) url.searchParams.set("returnView", returnView);
      return `${url.pathname}${url.search}`;
    }
    function rememberSelectedProjectName(name) {
      try { localStorage.setItem("ai_music_workflow_last_project", name); } catch (err) {}
      updateConsoleUrlProjectParam(name);
    }
    function setConsoleView(view) {
      const next = view === "review" ? "review" : view === "suno" ? "suno" : view === "final" ? "final" : view === "assistant" ? "assistant" : view === "records" ? "records" : view === "settings" ? "settings" : "home";
      updateConsoleUrlViewParam(next);
      const pendingRestore = pendingProjectRestoreName || (!currentProjectDetail ? lastSelectedProjectName() : "");
      if (pendingRestore && !currentProjectDetail) renderPendingProjectRestoreState(pendingRestore);
      document.body.dataset.consoleView = next;
      document.getElementById("viewHomeButton")?.classList.toggle("active", next === "home");
      document.getElementById("viewReviewButton")?.classList.toggle("active", next === "review");
      document.getElementById("viewSunoButton")?.classList.toggle("active", next === "suno");
      document.getElementById("viewFinalButton")?.classList.toggle("active", next === "final");
      document.getElementById("viewAssistantButton")?.classList.toggle("active", next === "assistant");
      document.getElementById("viewRecordsButton")?.classList.toggle("active", next === "records");
      document.getElementById("viewSettingsButton")?.classList.toggle("active", next === "settings");
      if (next === "review") {
        expandHomePanel("review");
        document.getElementById("reviewPanel")?.scrollIntoView({behavior:"smooth", block:"start"});
      } else if (next === "suno") {
        document.getElementById("sunoRecoverySection")?.scrollIntoView({behavior:"smooth", block:"start"});
      } else if (next === "final") {
        document.getElementById("finalizationPanel")?.scrollIntoView({behavior:"smooth", block:"start"});
      } else if (next === "assistant") {
        expandHomePanel("assistant");
        document.getElementById("assistantPanel")?.scrollIntoView({behavior:"smooth", block:"start"});
      } else if (next === "records") {
        document.getElementById("projectRecordsPanel")?.scrollIntoView({behavior:"smooth", block:"start"});
      } else if (next === "settings") {
        document.getElementById("settingsHomeOverview")?.scrollIntoView({behavior:"smooth", block:"start"});
      } else {
        document.getElementById("title")?.scrollIntoView({behavior:"smooth", block:"start"});
      }
      const labels = pendingRestore && !currentProjectDetail ? [
        "正在读取项目资料",
        "已收到项目深链，正在恢复项目详情和当前工作区。",
        "请稍等片刻；读取完成后会自动显示该项目的当前阶段和材料。"
      ] : {
        home: ["已回到工作台", "这里优先显示制作人任务台、新建项目和项目列表。", "查看今天先处理的项目，或选择一个项目继续。"],
        review: ["已切到审核中心", "这里集中处理歌词审核、制作包审核、音频听审和学习样本审核。", "在审核决策区提交通过、修改意见或选择最终版本。"],
        suno: ["已切到出歌中心", "这里查看当前批次、下载音频和 Suno 高级诊断。", "确认浏览器和音频状态后继续出歌或听审。"],
        final: ["已切到定稿中心", "这里处理最终选择、项目复盘、学习样本审核和归档。", "确认最终音频后选择复盘、学习或仅归档。"],
        assistant: ["已切到制作人对话", "这里可以询问项目进度、记录意见或让助手整理审核草稿。", "输入问题或选择推荐指令后发送。"],
        records: ["已切到项目记录", "这里查看关键时间线、项目产物和原始日志。", "优先查看关键时间线；需要排障时再展开原始日志。"],
        settings: ["已切到设置中心", "这里查看模型、飞书、Suno、音频工具和风格库状态。", "进入对应设置页处理配置和检测。"]
      }[next] || ["页面已切换", "已定位到对应模块。", "查看页面变化后继续。"];
      showInstantFeedback({
        type: "instant_navigation",
        title: labels[0],
        actionLabel: "一级入口切换",
        detail: labels[1],
        nextAction: labels[2],
        action: `view_${next}`
      });
    }
    function focusHomeTarget(target) {
      const key = String(target || "project");
      let node = null;
      if (key === "review") {
        setConsoleView("review");
        expandHomePanel('review');
        const stage = currentProjectDetail?.stage || "";
        const reviewTargets = {
          lyrics_review_ready: ["reviewWorkbenchText", "reviewBlockLyrics", "reviewWorkspace"],
          suno_prompt_ready: ["reviewWorkbenchText", "reviewBlockSunoPackage", "reviewWorkspace"],
          suno_ranked: ["reviewBlockAudio", "reviewWorkbenchText", "reviewWorkspace"],
          learning_review_ready: ["reviewBlockLearning", "reviewWorkbenchText", "reviewWorkspace"]
        }[stage] || ["reviewWorkspace"];
        node = reviewTargets.map(id => document.getElementById(id)).find(Boolean) || document.getElementById("reviewPanel");
      } else if (key === "suno") {
        setConsoleView("suno");
        node = document.getElementById("sunoRecoverySection");
      } else if (key === "final") {
        return scrollToFinalReviewBox();
      } else if (key === "assistant") {
        setConsoleView("assistant");
        expandHomePanel("assistant");
        node = document.getElementById("assistantPanel");
      } else {
        setConsoleView("home");
        node = document.getElementById("title") || document.getElementById("producerTaskDeck");
      }
      if (!node) return;
      node.scrollIntoView({behavior:"smooth", block:"start"});
      node.classList.add("timeline-review-highlight");
      setTimeout(() => node.classList.remove("timeline-review-highlight"), 1800);
      showInstantFeedback({
        type: "instant_navigation",
        title: "已定位到目标模块",
        actionLabel: "任务台定位",
        detail: "已根据当前项目阶段切到对应处理区域。",
        nextAction: "查看高亮区域并继续下一步。",
        action: `focus_${key}`
      });
    }
    function renderSetupStatus(data) {
      const sections = data.sections || [];
      if (data.models && data.models.config_guides) modelGuides = data.models.config_guides;
      if (data.models && data.models.rows) modelStatusRows = data.models.rows;
      producerLibraryStatus = data.library || producerLibraryStatus;
      backupStatus = data.backup || backupStatus;
      desktopAppStatus = data.desktop_app || desktopAppStatus;
      document.getElementById("setupStrip").innerHTML = sections.map(item => `
        <button class="setup-pill ${esc(item.status || "idle")}" onclick='focusSetupSection(${JSON.stringify(item.key || "")})'>
          <strong>${esc(item.title || "")}</strong>
          <div class="muted">${esc(item.label || "")}</div>
          ${item.extra ? `<div class="muted">${esc(item.extra)}</div>` : ""}
        </button>
      `).join("");
      const setupCards = [
        {key: "appearance", title: "外观", label: "本机主题", status: "ready", summary: "主题颜色选择在本机浏览器保存。"},
        ...sections.map(item => ({
          key: item.key || "",
          title: item.title || "",
          label: item.label || "",
          status: item.status || "idle",
          summary: item.summary || "",
          extra: item.extra || ""
        }))
      ];
      document.getElementById("setupCenter").innerHTML = `
        <div class="setup-grid settings-home-grid">
          ${setupCards.map(item => renderSettingsHomeCard(item)).join("")}
        </div>
      `;
      const realCount = data.models && data.models.real_active_count ? data.models.real_active_count : 0;
      document.getElementById("modelMetric").textContent = realCount ? `${realCount} real` : "待配置";
      document.getElementById("feishuMetric").textContent = data.feishu && data.feishu.ready ? "已配置" : "未就绪";
      document.getElementById("audioMetric").textContent = data.audio && data.audio.ready_for_wav ? "基础可用" : "未就绪";
      renderSetupDebugInfo(data);
      renderProducerTaskDeck();
    }
    function renderSettingsHomeCard(item) {
      const key = item.key || "";
      const section = key === "desktop_app" ? "desktop" : key;
      const title = key === "appearance" ? "外观" : (item.title || "");
      const label = item.label || "待检查";
      const status = item.status || "idle";
      const summary = item.summary || "进入独立设置页查看详情。";
      const action = key === "appearance" ? "openSettingsSection('appearance')" : `openSettingsSection(${JSON.stringify(section || "models")})`;
      const help = key === "appearance"
        ? "进入设置页后可继续调整主题；主题只保存在当前浏览器本机。"
        : "进入对应独立设置页了解详情、执行检查或进行配置。页面加载本身不会触发真实外部调用。";
      return `
        <div class="setup-item settings-home-card" id="setup-card-${esc(key)}">
          <div class="setup-item-head">
            <strong>${esc(title)}</strong>
            <span class="status ${esc(status)}">${esc(label)}</span>
          </div>
          <div class="muted">${esc(summary)}</div>
          ${item.extra ? `<div class="muted">${esc(item.extra)}</div>` : ""}
          <div class="actions">${buttonWithHelp("进入设置页", action, "btn small primary", help)}</div>
        </div>
      `;
    }
    function currentConsoleTheme() {
      const saved = localStorage.getItem(THEME_STORAGE_KEY) || "studio-green";
      return consoleThemes.some(item => item.key === saved) ? saved : "studio-green";
    }
    function applyConsoleTheme(themeKey) {
      const key = consoleThemes.some(item => item.key === themeKey) ? themeKey : "studio-green";
      document.documentElement.dataset.theme = key;
      localStorage.setItem(THEME_STORAGE_KEY, key);
      document.querySelectorAll("[data-theme-choice]").forEach(node => {
        node.classList.toggle("active", node.dataset.themeChoice === key);
      });
    }
    function renderAppearanceEntry() {
      const current = currentConsoleTheme();
      return `
        <div class="setup-item appearance-entry" id="setup-card-appearance">
          <div class="setup-item-head">
            <strong>外观</strong>
            <span class="status ready">本机已启用</span>
          </div>
          <div class="muted">选择控制台主题颜色。设置只保存在当前浏览器本地，不写入项目、不进入备份或安装包。</div>
          <div class="theme-options">
            ${consoleThemes.map(item => `
              <button class="theme-choice ${item.key === current ? "active" : ""}" data-theme-choice="${esc(item.key)}" onclick="applyConsoleTheme('${esc(item.key)}')">
                <span class="theme-swatch" style="--swatch-a:${esc(item.a)};--swatch-b:${esc(item.b)};--swatch-c:${esc(item.c)}"></span>
                <span><strong>${esc(item.label)}</strong><span>${esc(item.hint)}</span></span>
              </button>
            `).join("")}
          </div>
        </div>
      `;
    }
    function renderProducerLibraryEntry(library, center) {
      const fileCount = Number(library.file_count || 0);
      const learningCount = Number(library.learning_record_count || 0);
      const learningReady = Boolean(library.learning_profile_exists);
      const profileReady = Boolean(library.profile_exists);
      const audioReady = Boolean(library.audio_profile_exists);
      const centerRecordCount = Number(center.record_count || learningCount || 0);
      const centerReady = centerRecordCount > 0 || learningReady;
      const path = library.path || "producer_style_library";
      const statusClass = centerReady || profileReady ? "ready" : (fileCount ? "waiting" : "idle");
      const statusText = centerReady ? "已有学习数据" : (profileReady ? "已有制作人画像" : (fileCount ? "可刷新画像" : "等待素材"));
      return `
        <div class="setup-item library-entry" id="setup-card-library">
          <div class="setup-item-head">
            <strong>制作人风格与学习库</strong>
            <span class="status ${statusClass}">${esc(statusText)}</span>
          </div>
          <div class="library-hint">素材库负责收集已完成作品、复盘、音频和分轨；学习画像负责总结系统学到的偏好，并自动参与后续创作参考。</div>
          <div class="library-stats">
            <div class="library-stat"><div class="muted">素材文件</div><strong>${fileCount}</strong></div>
            <div class="library-stat"><div class="muted">学习项目</div><strong>${centerRecordCount}</strong></div>
            <div class="library-stat"><div class="muted">文字画像</div><strong>${profileReady ? "已生成" : "未生成"}</strong></div>
            <div class="library-stat"><div class="muted">音频画像</div><strong>${audioReady ? "已生成" : "未生成"}</strong></div>
            <div class="library-stat"><div class="muted">学习画像</div><strong>${center.profile_exists || learningReady ? "已生成" : "未生成"}</strong></div>
          </div>
          <div class="path">${esc(path)}</div>
          <div class="library-sections">
            <details class="library-section" open>
              <summary>素材库</summary>
              <div class="library-section-body">
                <div class="muted">这里管理制作人主动放入或项目定稿归档的原始素材。未归档候选和未通过学习审核的项目不会自动进入学习。</div>
                <div class="actions">
                  ${buttonWithHelp("打开风格库文件夹", "loadLibrary(true)", "btn small primary", "打开本机风格库文件夹，把已完成项目、复盘、音频或分轨放到这里。")}
                  ${buttonWithHelp("分析音频素材", "analyzeProducerAudio(false)", "btn small", "扫描风格库里的音频和分轨，提取 BPM、段落、乐器占比等特征，不上传音频。")}
                  ${buttonWithHelp("使用说明", "showSetupGuide('library')", "btn small", "查看风格库会学习什么、不会学习什么，以及素材放置建议。")}
                </div>
              </div>
            </details>
            <details class="library-section" ${centerReady ? "open" : ""}>
              <summary>学习画像</summary>
              <div class="library-section-body">
                ${renderProducerLearningPanel(center)}
              </div>
            </details>
          </div>
        </div>
      `;
    }
    function renderBackupEntry(backup) {
      const latest = backup.latest || null;
      const statusClass = latest ? "ready" : "waiting";
      const statusText = latest ? "已有迁移包" : "建议生成";
      const path = backup.path || "backups";
      return `
        <div class="setup-item" id="setup-card-backup">
          <div class="setup-item-head">
            <strong>本地备份与迁移</strong>
            <span class="status ${statusClass}">${esc(statusText)}</span>
          </div>
          <div class="muted">用于换电脑、版本升级和回溯。迁移包只包含项目资产和风格库，不包含 API Key、App Secret、本机凭证、原始 config、Chrome 缓存或日志。</div>
          <div class="path">${esc(path)}</div>
          ${latest ? `<div class="project-next">最近备份：${esc(latest.name)} · ${formatBytes(latest.size_bytes || 0)}</div>` : `<div class="project-next">还没有迁移包，建议在重要流程跑通后生成一次。</div>`}
          <div class="actions">
            ${buttonWithHelp("生成迁移备份", "exportMigrationBackup()", "btn small primary", setupHelpText.exportBackup)}
            ${buttonWithHelp("打开备份文件夹", "openBackupFolder()", "btn small", setupHelpText.openBackupFolder)}
          </div>
          <div class="field" style="margin-top:8px">
            <label>导入迁移包路径</label>
            <input id="backupImportPath" placeholder="例如 ai_music_workflow_migration_20260614_120000.zip，或选择本机完整路径" />
          </div>
          <div class="actions">
            ${buttonWithHelp("导入迁移包", "importMigrationBackup(false)", "btn small", setupHelpText.importBackup)}
          </div>
        </div>
      `;
    }
    function renderDesktopAppEntry(status) {
      const checks = status.checks || [];
      const ready = Boolean(status.ready);
      const launcher = status.launcher || {};
      const launcherReady = Boolean(launcher.installed);
      const manifestPath = status.manifest_path || "docs/desktop_app_packaging_manifest.json";
      const workspaceSelection = status.workspace_selection || {};
      const selectedWorkspace = workspaceSelection.selected_workspace || workspaceSelection.current_workspace || "";
      const workspaceLabel = workspaceSelection.restart_required ? "下次启动待切换" : "当前工作区";
      return `
        <div class="setup-item" id="setup-card-desktop_app">
          <div class="setup-item-head">
            <strong>桌面 App 封装准备</strong>
            <span class="status ${ready ? "ready" : "waiting"}">${ready ? "边界通过" : "需检查"}</span>
          </div>
          <div class="muted">先确认封装边界，再考虑真正打包。安装包只能包含程序源码和模板，不能包含项目私有产物、风格库素材、备份包或本机凭证。</div>
          <div class="path">${esc(manifestPath)}</div>
          <div class="project-next">本机启动器：${launcherReady ? "已生成" : "未生成"}${launcher.path ? ` · ${esc(launcher.path)}` : ""}</div>
          <div class="project-next">${esc(workspaceLabel)}：${esc(selectedWorkspace || "未识别")}</div>
          <div class="checklist">
            ${checks.map(item => `
              <div class="check-row">
                <span class="checkmark ${item.ok ? "done" : ""}">${item.ok ? "✓" : ""}</span>
                <span>${esc(item.label || item.key || "")}<br><span class="muted">${esc(item.summary || "")}</span></span>
                <span class="status ${item.ok ? "ready" : "waiting"}">${item.ok ? "通过" : "检查"}</span>
              </div>
            `).join("") || `<div class="muted">等待检查。</div>`}
          </div>
          <div class="actions">
            ${buttonWithHelp("检查封装状态", "checkDesktopAppReadiness()", "btn small primary", setupHelpText.checkDesktopApp)}
            ${buttonWithHelp("生成封装清单", "writeDesktopAppManifest()", "btn small", setupHelpText.writeDesktopAppManifest)}
            ${buttonWithHelp("发布前安全检查", "releaseSafetyCheck()", "btn small primary", setupHelpText.releaseSafetyCheck)}
            ${buttonWithHelp("生成本机启动器", "installDesktopLauncher()", "btn small", setupHelpText.installDesktopLauncher)}
            ${buttonWithHelp("打开启动器文件夹", "openDesktopLauncherFolder()", "btn small", setupHelpText.openDesktopLauncherFolder)}
            ${buttonWithHelp("工作区选择", "openSettingsSection('desktop')", "btn small", "打开桌面 App 设置页，选择安装版下次启动使用的工作区。")}
          </div>
        </div>
      `;
    }
    function renderProducerLearningPanel(center) {
      const recordCount = Number(center.record_count || 0);
      const ready = recordCount > 0;
      const positive = center.positive_preferences || [];
      const revision = center.revision_preferences || [];
      const tags = center.suno_tags || [];
      const styles = center.style_terms || [];
      const sources = center.sources || [];
      const ratings = center.average_ratings || {};
      return `
        <div class="learning-center">
          <div class="setup-item-head">
            <strong>系统已学到的制作习惯</strong>
            <span class="status ${ready ? "ready" : "idle"}">${ready ? `${recordCount} 个学习项目` : "等待学习审核"}</span>
          </div>
          <div class="muted">${esc(center.explanation || "只学习已定稿并通过学习样本审核的项目。")}</div>
          <div class="learning-summary">
            <div class="library-stat"><div class="muted">学习项目</div><strong>${recordCount}</strong></div>
            <div class="library-stat"><div class="muted">学习画像</div><strong>${center.profile_exists ? "已生成" : "未生成"}</strong></div>
            <div class="library-stat"><div class="muted">更新时间</div><strong style="font-size:12px">${esc(center.updated_at || "暂无")}</strong></div>
          </div>
          <div class="learning-columns">
            <div>
              <strong>后续应优先参考</strong>
              ${renderLearningPills(positive, "暂无稳定正向偏好")}
            </div>
            <div>
              <strong>后续应避免或检查</strong>
              ${renderLearningPills(revision, "暂无稳定修正偏好")}
            </div>
          </div>
          <div>
            <strong>项目评分均值</strong>
            ${renderLearningRatings(ratings)}
          </div>
          <div class="learning-columns">
            <div>
              <strong>常用 Suno 标签</strong>
              ${renderLearningPills(tags, "暂无标签样本")}
            </div>
            <div>
              <strong>常见声音/编曲词</strong>
              ${renderLearningPills(styles, "暂无风格词样本")}
            </div>
          </div>
          <div>
            <strong>学习来源项目</strong>
            ${renderLearningSources(sources)}
          </div>
          <div class="path">${esc(center.memory_path || "")}</div>
          <div class="actions">
            ${buttonWithHelp("刷新学习画像", "refreshProducerProfile()", "btn small primary", "重新汇总学习记忆、文字资料和音频分析结果，生成制作人画像。")}
            ${center.profile_exists ? buttonWithHelp("打开学习画像", `openPath(${JSON.stringify(center.profile_path || "")})`, "btn", "打开本机 learning_profile.md，不会上传文件。") : ""}
            ${center.memory_exists ? buttonWithHelp("打开学习记忆", `openPath(${JSON.stringify(center.memory_path || "")})`, "btn", "打开本机学习记忆 JSON，用于排查学习来源。") : ""}
          </div>
        </div>
      `;
    }
    function renderLearningPills(items, emptyText) {
      if (!items || !items.length) return `<div class="muted" style="margin-top:6px">${esc(emptyText)}</div>`;
      return `<div class="learning-pill-list" style="margin-top:7px">${items.slice(0, 10).map(item => `
        <span class="learning-pill">${esc(item.label || "")}${item.count ? `<span class="muted">${esc(item.count)}</span>` : ""}</span>
      `).join("")}</div>`;
    }
    function renderLearningSources(items) {
      if (!items || !items.length) return `<div class="muted" style="margin-top:6px">暂无学习来源。项目定稿后提交学习样本审核，制作人通过后这里会自动出现来源。</div>`;
      return `<div style="display:grid; gap:8px; margin-top:7px">${items.slice(0, 5).map(item => `
        <div class="learning-source">
          <div><strong>${esc(item.project || "未命名项目")}</strong>${item.title ? ` <span class="muted">${esc(item.title)}</span>` : ""}</div>
          ${item.selected_titles && item.selected_titles.length ? `<div class="muted">最终选择：${esc(item.selected_titles.join(" / "))}</div>` : ""}
          ${item.ratings && Object.keys(item.ratings).length ? `<div class="muted">评分：${esc(formatRatingsInline(item.ratings))}</div>` : ""}
          ${item.suno_tags && item.suno_tags.length ? `<div class="muted">标签：${esc(item.suno_tags.join(", "))}</div>` : ""}
          ${item.positive_feedback && item.positive_feedback.length ? `<div class="muted">满意点：${esc(item.positive_feedback[0])}</div>` : ""}
          ${item.revision_feedback && item.revision_feedback.length ? `<div class="muted">修正点：${esc(item.revision_feedback[0])}</div>` : ""}
        </div>
      `).join("")}</div>`;
    }
    function renderLearningRatings(ratings) {
      if (!ratings || !Object.keys(ratings).length) return `<div class="muted" style="margin-top:6px">暂无评分样本。</div>`;
      return `<div class="learning-pill-list" style="margin-top:7px">${Object.entries(ratings).map(([key, value]) => `
        <span class="learning-pill">${esc(ratingLabel(key))}<span class="muted">${esc(value)}/10</span></span>
      `).join("")}</div>`;
    }
    function formatRatingsInline(ratings) {
      return Object.entries(ratings || {}).map(([key, value]) => `${ratingLabel(key)} ${value}/10`).join("，");
    }
    function ratingLabel(key) {
      return {
        overall: "整体",
        lyrics: "歌词",
        melody: "旋律",
        arrangement: "编曲",
        vocal: "人声",
        suno_prompt: "提示词"
      }[key] || key;
    }
    function setupActionsForItem(item) {
      const key = item.key || "";
      if (key === "models") {
        return [
          {label: "打开模型设置页", action: "openSettingsModels", primary: true, help: setupHelpText.loadModels}
        ];
      }
      if (key === "feishu") {
        return [
          {label: "打开飞书设置页", action: "openSettingsFeishu", primary: true, help: setupHelpText.showFeishuGuide},
          {label: "检查飞书连接", action: "checkFeishuConnection", primary: false, help: "检查飞书配置、SDK 和最近监听状态，不发送消息。"},
          {label: "启动飞书监听", action: "startFeishuListener", primary: false, help: "为当前选中的项目启动本机飞书实时监听。"}
        ];
      }
      if (key === "suno") {
        return [
          {label: "打开 Suno 设置页", action: "openSettingsSuno", primary: true, help: setupHelpText.openSunoBrowser},
          {label: "打开专用浏览器", action: "openSunoBrowser", primary: false, help: setupHelpText.openSunoBrowser}
        ];
      }
      if (key === "audio") {
        return [
          {label: "打开音频设置页", action: "openSettingsAudio", primary: true, help: setupHelpText.loadAudioTools}
        ];
      }
      if (key === "library") {
        return [
          {label: "打开风格库设置页", action: "openSettingsLibrary", primary: true, help: setupHelpText.loadLibrary},
          {label: "打开风格库文件夹", action: "loadLibrary", primary: false, help: setupHelpText.loadLibrary},
          {label: "刷新画像", action: "refreshProducerProfile", primary: false, help: "重新汇总风格库文字资料和音频分析结果，生成制作人画像。"},
          {label: "分析音频", action: "analyzeProducerAudio", primary: false, help: "扫描风格库里的音频和分轨，提取制作习惯特征，不上传音频。"}
        ];
      }
      if (key === "backup") {
        return [
          {label: "打开备份设置页", action: "openSettingsBackup", primary: true, help: setupHelpText.exportBackup},
          {label: "生成迁移备份", action: "exportBackup", primary: false, help: setupHelpText.exportBackup},
          {label: "打开备份文件夹", action: "openBackupFolder", primary: false, help: setupHelpText.openBackupFolder}
        ];
      }
      if (key === "desktop_app") {
        return [
          {label: "打开桌面 App 设置页", action: "openSettingsDesktop", primary: true, help: setupHelpText.checkDesktopApp},
          {label: "检查封装状态", action: "checkDesktopApp", primary: false, help: setupHelpText.checkDesktopApp},
          {label: "生成封装清单", action: "writeDesktopAppManifest", primary: false, help: setupHelpText.writeDesktopAppManifest},
          {label: "发布前安全检查", action: "releaseSafetyCheck", primary: false, help: setupHelpText.releaseSafetyCheck},
          {label: "生成本机启动器", action: "installDesktopLauncher", primary: false, help: setupHelpText.installDesktopLauncher},
          {label: "打开启动器文件夹", action: "openDesktopLauncherFolder", primary: false, help: setupHelpText.openDesktopLauncherFolder}
        ];
      }
      if (key === "maintenance") {
        return [
          {label: "打开维护设置页", action: "openSettingsMaintenance", primary: true, help: setupHelpText.showMaintenanceGuide},
          {label: "运行截图巡检", action: "consoleScreenshotCheck", primary: false, help: setupHelpText.consoleScreenshotCheck},
          {label: "发布前安全检查", action: "releaseSafetyCheck", primary: false, help: setupHelpText.releaseSafetyCheck}
        ];
      }
      return [{label: setupActionLabel(item.action, "处理"), action: item.action || "", primary: true, help: setupHelpText[item.action] || item.summary || ""}];
    }
    function renderSetupItemButtons(item) {
      return setupActionsForItem(item).map(action => {
        const classes = `btn small ${action.primary ? "primary" : ""}`;
        return buttonWithHelp(action.label, `runSetupAction(${JSON.stringify(action.action || "")})`, classes, action.help || "");
      }).join("");
    }
    function renderSetupChecklistButton(row) {
      const action = row.action || "";
      let label = setupActionLabel(action, "处理");
      if (action === "loadModels") label = "配置模型";
      if (action === "showFeishuGuide") label = "接入说明";
      if (action === "openSunoBrowser") label = "打开浏览器";
      if (action === "loadLibrary") label = "打开风格库";
      if (action === "exportBackup") label = "生成备份";
      if (action === "checkDesktopApp") label = "检查封装";
      if (action === "releaseSafetyCheck") label = "安全检查";
      if (action === "installDesktopLauncher") label = "生成启动器";
      return buttonWithHelp(label, `runSetupAction(${JSON.stringify(action)})`, "btn small", setupHelpText[action] || "");
    }
    function focusSetupSection(key) {
      const target = document.getElementById(`setup-card-${key}`);
      if (target) {
        target.scrollIntoView({behavior:"smooth", block:"center"});
        target.style.outline = "2px solid rgba(31,122,85,.45)";
        setTimeout(() => { target.style.outline = ""; }, 1200);
      }
    }
    const settingsSectionRoutes = {
      appearance: "/settings/appearance",
      models: "/settings/models",
      feishu: "/settings/feishu",
      suno: "/settings/suno",
      audio: "/settings/audio",
      library: "/settings/library",
      backup: "/settings/backup",
      desktop: "/settings/desktop",
      maintenance: "/settings/maintenance"
    };
    function openSettingsSection(section) {
      const normalized = section === "desktop_app" ? "desktop" : section;
      const route = settingsSectionRoutes[normalized] || "/settings";
      window.location.href = settingsUrlWithProject(route);
    }
    function renderSetupDebugInfo(data) {
      const box = document.getElementById("setupDebugInfo");
      if (!box) return;
      const snapshot = buildSetupDebugSnapshot(data || {});
      setupDebugSnapshot = snapshot;
      box.innerHTML = `
        <div class="debug-grid">
          <div class="debug-card">
            <strong>页面</strong>
            <div class="muted">版本：${esc(snapshot.page.version)}</div>
            <div class="muted">刷新：${esc(snapshot.page.refreshed_at)}</div>
          </div>
          <div class="debug-card">
            <strong>模型</strong>
            <div class="muted">真实可用：${esc(snapshot.models.real_active_count)}</div>
            <div class="muted">配置项：${esc(snapshot.models.guide_provider_count)} / 健康记录：${esc(snapshot.models.health_count)}</div>
          </div>
          <div class="debug-card">
            <strong>飞书 / Suno</strong>
            <div class="muted">飞书：${esc(snapshot.feishu.label)}</div>
            <div class="muted">Suno：${esc(snapshot.suno.label)}</div>
          </div>
          <div class="debug-card">
            <strong>音频 / 风格库</strong>
            <div class="muted">音频：${esc(snapshot.audio.label)}</div>
            <div class="muted">风格库：${esc(snapshot.library.label)}</div>
          </div>
          <div class="debug-card">
            <strong>备份</strong>
            <div class="muted">数量：${esc(snapshot.backup.count)}</div>
            <div class="muted">最近：${esc(snapshot.backup.latest || "暂无")}</div>
          </div>
          <div class="debug-card">
            <strong>桌面 App</strong>
            <div class="muted">状态：${esc(snapshot.desktop_app.status)}</div>
            <div class="muted">清单：${esc(snapshot.desktop_app.manifest_path || "未生成")}</div>
            <div class="muted">启动器：${esc(snapshot.desktop_app.launcher_installed ? "已生成" : "未生成")}</div>
          </div>
          <div class="debug-card">
            <strong>项目</strong>
            <div class="muted">项目数：${esc(snapshot.projects.count)}</div>
            <div class="muted">当前：${esc(snapshot.projects.current || "未选择")}</div>
          </div>
          <div class="debug-card">
            <strong>最近错误</strong>
            <div class="muted">${esc(snapshot.last_error || "暂无")}</div>
          </div>
        </div>
        <details>
          <summary class="muted">查看原始调试摘要</summary>
          <div class="debug-raw">${esc(JSON.stringify(snapshot, null, 2))}</div>
        </details>
      `;
    }
    function buildSetupDebugSnapshot(data) {
      const sections = data.sections || [];
      const models = data.models || {};
      const guides = models.model_state || models.config_guides || modelGuides || {};
      const healthProviders = models.health && models.health.providers ? models.health.providers : {};
      const rows = models.rows || modelStatusRows || [];
      const feishu = data.feishu || {};
      const suno = data.suno || {};
      const audio = data.audio || {};
      const library = data.library || {};
      const backup = data.backup || backupStatus || {};
      const desktopApp = data.desktop_app || desktopAppStatus || {};
      const localQa = data.local_qa || {};
      const maintenance = data.maintenance || {};
      const learning = data.learning_center || {};
      const pageVersion = document.querySelector('meta[name="ai-music-console-version"]')?.content || "unknown";
      return {
        page: {
          version: pageVersion,
          url: window.location.href,
          model_config_url: `${window.location.origin}/models?v=app-ui-v1-20260614`,
          refreshed_at: new Date().toLocaleString()
        },
        setup: {
          overall: data.overall || "unknown",
          sections: sections.map(item => ({
            key: item.key || "",
            status: item.status || "",
            label: item.label || "",
            action: item.action || ""
          })),
          checklist_done: (data.checklist || []).filter(item => item.done).length,
          checklist_total: (data.checklist || []).length
        },
        models: {
          active_count: models.active_count ?? rows.filter(item => item.active).length,
          real_active_count: models.real_active_count ?? rows.filter(item => item.active && item.name !== "mock").length,
          row_count: rows.length,
          guide_provider_count: (guides.providers || []).length,
          health_count: Object.keys(healthProviders || {}).length,
          active_names: rows.filter(item => item.active).map(item => item.name || "").filter(Boolean),
          route_assistant: modelRouting && modelRouting.assistant ? modelRouting.assistant.name : "",
          route_summary: modelRouting && modelRouting.routes ? Object.fromEntries(Object.entries(modelRouting.routes).map(([key, route]) => [
            key,
            {
              configured: route.configured || "",
              current: route.provider ? route.provider.name : "",
              fallback: Boolean(route.fallback)
            }
          ])) : {}
        },
        feishu: {
          ready: Boolean(feishu.ready),
          enabled: Boolean(feishu.enabled),
          label: feishu.ready ? "已配置" : (feishu.enabled ? "缺少配置" : "未启用"),
          missing: feishu.missing || []
        },
        suno: {
          chrome_ready: Boolean(suno.chrome_ready),
          suno_tab_open: Boolean(suno.suno_tab_open),
          create_tab_open: Boolean(suno.create_tab_open),
          label: suno.suno_tab_open ? "Suno 页面已打开" : (suno.chrome_ready ? "Chrome 已准备，按需打开 Suno" : "需要出歌时再打开")
        },
        audio: {
          ready_for_wav: Boolean(audio.ready_for_wav),
          ready_for_deep_separation: Boolean(audio.ready_for_deep_separation),
          label: audio.ready_for_wav ? "基础分析可用" : "未就绪"
        },
        library: {
          file_count: Number(library.file_count || 0),
          learning_record_count: Number(library.learning_record_count || 0),
          learning_profile_exists: Boolean(library.learning_profile_exists),
          profile_exists: Boolean(library.profile_exists),
          audio_profile_exists: Boolean(library.audio_profile_exists),
          path: library.path || "",
          label: library.learning_profile_exists ? `${Number(library.learning_record_count || 0)} 条学习记忆` : (library.profile_exists ? "已有制作人画像" : `${Number(library.file_count || 0)} 个素材`)
        },
        backup: {
          count: Number(backup.count || 0),
          path: backup.path || "",
          latest: backup.latest ? (backup.latest.name || "") : "",
          safe_note: backup.safe_note || ""
        },
        desktop_app: {
          status: desktopApp.status || "unknown",
          ready: Boolean(desktopApp.ready),
          manifest_path: desktopApp.manifest_path || "",
          check_count: (desktopApp.checks || []).length,
          launcher_installed: Boolean((desktopApp.launcher || {}).installed),
          launcher_path: (desktopApp.launcher || {}).path || ""
        },
        maintenance: {
          status: maintenance.status || "unknown",
          label: maintenance.label || "",
          screenshot_check_ready: Boolean(localQa.screenshot_check_ready),
          playwright_installed: Boolean(localQa.playwright_installed),
          chromium_ready: Boolean(localQa.chromium_ready)
        },
        learning_center: {
          status: learning.status || "unknown",
          record_count: Number(learning.record_count || 0),
          updated_at: learning.updated_at || "",
          positive_count: (learning.positive_preferences || []).length,
          revision_count: (learning.revision_preferences || []).length,
          source_count: (learning.sources || []).length
        },
        projects: {
          count: allProjects.length,
          current: currentProject || "",
          current_stage: currentProjectDetail ? currentProjectDetail.stage || "" : ""
        },
        last_error: lastApiError || ""
      };
    }
    async function copySetupDebugInfo() {
      const snapshot = setupDebugSnapshot || buildSetupDebugSnapshot(setupStatus || {});
      const text = JSON.stringify(snapshot, null, 2);
      try {
        await navigator.clipboard.writeText(text);
        document.getElementById("configOutput").textContent = "调试摘要已复制到剪贴板。";
      } catch (err) {
        document.getElementById("configOutput").textContent = text;
      }
    }
    function renderModelHealth(health) {
      const names = Object.keys(health || {}).sort();
      if (!names.length) return `<div class="muted">还没有真实测试记录。点击“真实测试模型”后会记录成功、耗时和错误原因。</div>`;
      return `<div class="health-list">${names.map(name => {
        const item = health[name] || {};
        const ok = Boolean(item.ok);
        const label = ok ? "可用" : "失败";
        const detail = ok
          ? `${item.elapsed_sec ? item.elapsed_sec + "s · " : ""}${item.preview || ""}`
          : `${item.error_type || "Error"} · ${item.error || ""}`;
        const tested = item.tested_at ? `上次测试：${item.tested_at}` : "还没有真实测试记录";
        return `<div class="health-row">
          <strong>${esc(name)}</strong>
          <span class="status ${ok ? "ready" : "blocked"}">${label}</span>
          <div class="health-detail"><strong>缓存记录</strong><br>${esc(tested)}<br>${esc(detail)}</div>
        </div>`;
      }).join("")}</div>`;
    }
    function renderBackendModelConfigHtml() {
      if (!modelGuides) return `<div class="muted" style="margin-top:8px">模型接入配置读取中...</div>`;
      return modelGuides.html || `<div class="muted" style="margin-top:8px">暂无模型配置项。请刷新模型状态后重试。</div>`;
    }
    function renderModelConfigPanel() {
      return renderBackendModelConfigHtml();
    }
    function modelSetupSteps(item) {
      const lines = [];
      if (item.key_url) lines.push(`打开 <a href="${esc(item.key_url)}" target="_blank" rel="noreferrer">模型控制台</a> 创建或复制 API Key。`);
      else lines.push("在模型服务商控制台创建或复制 API Key。");
      if (item.name === "doubao") {
        lines.push("在火山方舟复制推理接入点 ID 或模型/Endpoint ID，填入“模型 ID”。");
        lines.push("Base URL 通常使用 https://ark.cn-beijing.volces.com/api/v3/chat/completions。");
      } else if (item.name === "gpt") {
        lines.push("在 OpenAI 平台确认账号已开通 API 计费额度，再填写可用模型 ID。");
      } else if (item.name === "grok") {
        lines.push("在 xAI Console 创建 API Key，并确认模型 ID 与当前控制台一致。");
      } else {
        lines.push("填写服务商文档或控制台给出的模型 ID。");
      }
      lines.push("API Key 粘贴到输入框；保存后页面不会再显示明文。");
      lines.push("点击“测试该模型”确认 Key、额度、Base URL 和模型 ID 都可用。");
      return lines;
    }
    function modelDomId(name) {
      return String(name || "").replace(/[^a-zA-Z0-9_]/g, "_");
    }
    async function saveModelConfig(name) {
      const safe = modelDomId(name);
      const payload = {
        model: document.getElementById(`model_${safe}_model`)?.value || "",
        base_url: document.getElementById(`model_${safe}_base_url`)?.value || "",
        api_key: document.getElementById(`model_${safe}_api_key`)?.value || "",
        api_key_env: document.getElementById(`model_${safe}_api_key_env`)?.value || "",
        enabled: true
      };
      document.getElementById("configOutput").textContent = `正在保存 ${name} 配置...`;
      const data = await api(`/api/config/models/${encodeURIComponent(name)}`, {method:"POST", body: JSON.stringify(payload)});
      document.getElementById("configOutput").textContent = JSON.stringify(data, null, 2);
      await loadModels(true);
    }
    async function saveCustomModelConfig() {
      const name = (document.getElementById("custom_model_name")?.value || "").trim();
      if (!name) return alert("请先填写模型名称");
      const payload = {
        name,
        model: document.getElementById("custom_model_model")?.value || "",
        base_url: document.getElementById("custom_model_base_url")?.value || "",
        api_key: document.getElementById("custom_model_api_key")?.value || "",
        api_key_env: document.getElementById("custom_model_api_key_env")?.value || "",
        enabled: true
      };
      document.getElementById("configOutput").textContent = `正在添加自定义模型 ${name}...`;
      const data = await api(`/api/config/models/${encodeURIComponent(name)}`, {method:"POST", body: JSON.stringify(payload)});
      document.getElementById("configOutput").textContent = JSON.stringify(data, null, 2);
      await loadModels(true);
    }
    async function testSingleModel(name) {
      if (!confirm(`将对 ${name} 发起一次真实 API 测试请求，可能产生少量费用。继续吗？`)) return;
      const job = await api("/api/config/models/test", {method:"POST", body: JSON.stringify({providers:[name]})});
      watchJob(job.job_id, async () => {
        await loadModels(true);
      });
    }
    function revealModelHealth() {
      const panel = document.getElementById("modelHealthPanel");
      if (panel) panel.scrollIntoView({behavior:"smooth", block:"start"});
    }
    function openModelConfigCenter() {
      window.location.href = settingsUrlWithProject("/settings/models");
    }
    function runSetupAction(action) {
      if (!action) return;
      if (action === "loadModels") return openModelConfigCenter();
      if (action === "openSettingsModels") return openSettingsSection("models");
      if (action === "openSettingsFeishu") return openSettingsSection("feishu");
      if (action === "openSettingsSuno") return openSettingsSection("suno");
      if (action === "openSettingsAudio") return openSettingsSection("audio");
      if (action === "openSettingsLibrary") return openSettingsSection("library");
      if (action === "openSettingsBackup") return openSettingsSection("backup");
      if (action === "openSettingsDesktop") return openSettingsSection("desktop");
      if (action === "openSettingsMaintenance") return openSettingsSection("maintenance");
      if (action === "testModels") return testModels();
      if (action === "checkFeishuConnection") return checkFeishuConnection();
      if (action === "startFeishuListener") return startFeishuListener();
      if (action === "loadAudioTools") return loadAudioTools(true);
      if (action === "loadLibrary") return loadLibrary(true);
      if (action === "refreshProducerProfile") return refreshProducerProfile();
      if (action === "analyzeProducerAudio") return analyzeProducerAudio(false);
      if (action === "exportBackup") return exportMigrationBackup();
      if (action === "openBackupFolder") return openBackupFolder();
      if (action === "importBackup") return importMigrationBackup(false);
      if (action === "checkDesktopApp") return checkDesktopAppReadiness();
      if (action === "writeDesktopAppManifest") return writeDesktopAppManifest();
      if (action === "releaseSafetyCheck") return releaseSafetyCheck();
      if (action === "consoleScreenshotCheck") return runConsoleScreenshotCheck();
      if (action === "showLocalQaGuide") return showSetupGuide("local_qa");
      if (action === "showMaintenanceGuide") return showSetupGuide("maintenance");
      if (action === "installDesktopLauncher") return installDesktopLauncher();
      if (action === "openDesktopLauncherFolder") return openDesktopLauncherFolder();
      if (action === "openSunoBrowser") return openSunoBrowser();
      if (action === "showFeishuGuide") return showSetupGuide("feishu");
      if (action === "showSunoGuide") return showSetupGuide("suno");
      if (action === "focusCreateProject") return document.getElementById("newName")?.focus();
    }
    async function openSunoBrowser() {
      document.getElementById("configOutput").textContent = "正在打开 Suno 专用浏览器...";
      const data = await api("/api/suno/open-browser", {method:"POST", body:"{}"});
      document.getElementById("configOutput").textContent = JSON.stringify(data, null, 2);
      showSetupGuide("suno");
      await loadSetupStatus();
    }
    async function checkFeishuConnection() {
      const project = currentProject || "";
      const data = await api(`/api/feishu/status?project=${encodeURIComponent(project)}`);
      const listener = data.listener || {};
      const recent = data.recent_event || {};
      const message = {
        status: listener.status_text || "未知",
        next: data.next_action || listener.next_action || "",
        missing: listener.missing_labels || listener.missing || [],
        runtime: data.runtime || {},
        recent_message: recent.label ? `${recent.label} · ${recent.time || ""}` : "最近收到消息：暂无",
        project: data.project || {}
      };
      document.getElementById("configOutput").textContent = JSON.stringify(message, null, 2);
      setSettingsFeedback({
        status: `飞书：${message.status}`,
        recent: message.recent_message,
        next: message.next || "如果需要手机端审核，请先配置飞书并选择项目后启动监听。",
        tone: data.can_start ? "ready" : (listener.enabled ? "waiting" : "idle"),
        technical: message
      });
      showSetupGuide("feishu");
      await loadSetupStatus();
    }
    async function startFeishuListener() {
      if (!confirm("将启动 App 后端飞书监听。它会按推送消息里的项目名自动归属回复，只读取飞书审核/沟通消息，不会显示或上传 App Secret。继续吗？")) return;
      const data = await api("/api/feishu/listener/start", {method:"POST", body: JSON.stringify({project: currentProject})});
      document.getElementById("configOutput").textContent = JSON.stringify(data, null, 2);
      setSettingsFeedback({
        status: data.status === "started" ? "飞书监听已启动" : "飞书监听未启动",
        recent: data.runtime?.scope === "workspace" ? "监听范围：全部项目" : (data.project ? `项目：${data.project}` : "未选择项目"),
        next: data.message || "查看技术详情并修正配置后重试。",
        tone: data.status === "started" ? "ready" : "waiting",
        technical: data
      });
      await loadSetupStatus();
    }
    function showSetupGuide(kind) {
      const box = document.getElementById("setupGuideBox");
      if (!box) return;
      const guides = {
        models: {
          title: "模型状态",
          lines: [
            "这里会读取当前已接入的模型、默认路由和最近健康记录。",
            "查看模型状态不会调用真实模型，也不会产生费用。",
            "如果要确认 API Key 和额度是否真的可用，请点击“真实测试模型”。"
          ]
        },
        feishu: {
          title: "飞书接入说明",
          lines: [
            "创建飞书自建应用，保存 App ID 和 App Secret。",
            "把机器人加入审核群，复制群 Chat ID。",
            "开启发送消息、读取消息或长连接事件权限；如果只在 App 内审核，可以暂不启用飞书。"
          ]
        },
        suno: {
          title: "Suno 自动化准备",
          lines: [
            "用带 remote-debugging-port=9222 的 Chrome 打开 Suno Create。",
            "登录 Suno，首次生成前先完成验证。",
            "保持这个 Chrome 窗口打开，再回工作台执行 Suno 网页自动化。"
          ]
        },
        audio: {
          title: "音频工具状态",
          lines: [
            "这里检查本地能否读取音频、提取基础音频特征。",
            "基础分析可用时，可以分析 WAV/MP3 等音频素材。",
            "深度分轨、旋律提取等能力是可选增强，没有安装也不影响主流程。"
          ]
        },
        library: {
          title: "制作人风格库",
          lines: [
            "风格库用于保存已完成项目、复盘记录和历史作品分析。",
            "系统只学习通过学习样本审核或你主动放入风格库的内容，不会自动学习未定稿候选。",
            "如果素材数量为 0，可以先把已完成作品放入 producer_style_library 文件夹。"
          ]
        },
        backup: {
          title: "本地备份与迁移",
          lines: [
            "生成迁移包会打包 projects 和 producer_style_library，用于换电脑或版本升级。",
            "迁移包不会包含 API Key、App Secret、资源 ID、Endpoint ID、加密本机凭证文件、原始 config.yaml、Chrome 缓存或运行日志。",
            "导入到新机器后，请重新配置模型、飞书和 Suno 凭证，再运行准备状态检查。"
          ]
        },
        desktop_app: {
          title: "桌面 App 封装准备",
          lines: [
            "正式路线已决策为 Tauri 桌面外壳 + PyInstaller Python 后端 sidecar + 本地 FastAPI 控制台。",
            "安装包只包含程序源码、配置模板和说明文件；不要包含 projects、producer_style_library、backups、config.yaml 或本机凭证。",
            "本机启动器保存在 desktop_launcher/，只用于当前电脑双击启动，不进入安装包或迁移包。",
            "正式打包前先运行封装状态检查、全量测试和安全流程自检。"
          ]
        },
        maintenance: {
          title: "维护与诊断",
          lines: [
            "这里放高级维护工具：界面截图巡检、发布前安全检查、封装检查和本机启动器维护。",
            "日常创作、审核、出歌、归档不需要进入这里；只有页面显示异常、版本升级或打包前才建议使用。",
            "界面截图巡检只访问本机控制台页面，不调用模型、飞书或 Suno，也不会保存 API Key 或 App Secret。"
          ]
        },
        local_qa: {
          title: "本地 QA 截图巡检",
          lines: [
            "截图巡检依赖 Playwright 和 Chromium，用来检查页面空白、横向溢出、关键面板缺失和控制台错误。",
            "它只访问 127.0.0.1 或 localhost 的本机控制台，不访问外部网站。",
            "如果显示未安装，请先安装 Playwright 和 Chromium 后再运行。"
          ]
        }
      };
      const guide = guides[kind] || {title: "配置说明", lines: ["请选择一个设置项查看具体帮助。"]};
      box.innerHTML = `<h3>${esc(guide.title)}</h3><ol class="recovery-list">${guide.lines.map(line => `<li>${esc(line)}</li>`).join("")}</ol>`;
      box.scrollIntoView({behavior:"smooth", block:"center"});
    }
    function renderProducerTaskDeck() {
      const box = document.getElementById("producerTaskDeck");
      if (!box) return;
      const pool = projectPool();
      const suggestedFocus = chooseFocusProject(pool);
      const selectedProjectItem = currentProject ? allProjects.find(p => p.name === currentProject) : null;
      const focus = currentProjectDetail || suggestedFocus;
      const reviewCount = pool.filter(p => isPendingReviewProject(p)).length;
      const testReviewCount = allProjects.filter(p => isTestProject(p) && isPendingReviewProject(p)).length;
      const blockedCount = pool.filter(p => (p.project_bucket || "") === "needs_attention").length;
      const runningCount = pool.filter(p => (p.project_bucket || "") === "running").length;
      const finalCount = pool.filter(p => (p.project_bucket || "") === "final").length;
      const activeCount = pool.filter(p => ["active", "review", "running", "needs_attention", "final"].includes(p.project_bucket || "")).length;
      const tone = blockedCount ? "blocked" : (reviewCount || finalCount ? "waiting" : (focus ? "ready" : "idle"));
      box.innerHTML = `
        <div class="task-deck-head task-command-head">
          <div>
            <h2>制作人任务台</h2>
            <div class="muted">打开 App 后先看这里：当前焦点、待你决定、项目概览。配置和检测请进入顶部设置中心。</div>
          </div>
          <span class="status ${tone}">${blockedCount ? "有卡点" : (reviewCount ? "待审核" : (focus ? "可继续" : "未开始"))}</span>
        </div>
        ${renderTaskProjectSwitchNotice(selectedProjectItem, suggestedFocus)}
        <div class="task-decision-layout">
          ${renderTaskFocusCard(focus)}
          <div class="task-side-stack">
            <div class="task-card compact">
              <div class="task-label">等待你决定</div>
              <div class="task-mini-grid two-col">
                ${taskMini("需处理", blockedCount, "setProjectFilter('blocked')")}
                ${taskMini(testReviewCount ? "正式待审核" : "待审核", reviewCount, "setProjectFilter('review')")}
                ${taskMini("出歌中", runningCount, "setProjectFilter('running')")}
                ${taskMini("已完成", finalCount, "setProjectFilter('final')")}
              </div>
            </div>
            <div class="task-card compact">
              <div class="task-label">项目概览</div>
              <div class="task-mini-grid">
                ${taskMini("进行中项目", pool.length, "setProjectFilter('main')")}
                ${taskMini("活跃项目", activeCount, "setProjectFilter('main')")}
                ${taskMini("测试项目", allProjects.filter(p => isTestProject(p)).length, "setProjectFilter('test')", testReviewCount ? `含 ${testReviewCount} 项待审` : "")}
              </div>
              <div class="actions">
                <button class="btn small" onclick="refreshAll()">刷新项目</button>
                <button class="btn small" onclick="setConsoleView('settings')">设置中心</button>
                <span class="help-wrap" data-help-scope="project-toolbox-entry"><button class="btn small" onclick="scrollToProjectOperations()">辅助工具箱</button><button class="help-icon" type="button" aria-label="说明">?</button><span class="help-pop">辅助工具箱按钮会展开低频操作、恢复工具和关键产物入口；正常推进仍优先看任务台。</span></span>
              </div>
            </div>
          </div>
        </div>
      `;
    }
    function chooseFocusProject(pool) {
      if (!pool || !pool.length) return null;
      const priority = ["needs_attention", "review", "running", "final", "active"];
      return pool.find(p => priority.includes(p.project_bucket || "")) || pool[0];
    }
    function renderTaskProjectSwitchNotice(selected, suggested) {
      if (!selected || !suggested || selected.name === suggested.name) return "";
      const selectedPriority = Number(selected.work_priority || 99);
      const suggestedPriority = Number(suggested.work_priority || 99);
      if (suggestedPriority > selectedPriority) return "";
      const title = suggested.display_name || suggested.project_name || suggested.name || "待处理项目";
      const stage = suggested.stage_label || suggested.progress_label || suggested.stage || "等待处理";
      const currentTitle = selected.display_name || selected.project_name || selected.name || "当前项目";
      return `
        <div class="task-switch-notice">
          <div>
            <strong>最近待处理项目：${esc(title)}</strong>
            <div class="muted">你当前查看的是 ${esc(currentTitle)}；另一个项目处于 ${esc(stage)}，建议先切过去确认。</div>
          </div>
          <button class="btn small primary" onclick='selectProjectWithFeedback(${JSON.stringify(suggested.name)})'>切到该项目</button>
        </div>
      `;
    }
    function taskMini(label, count, action, note="") {
      return `
        <button class="task-mini dash-link" onclick="${esc(action)}">
          <strong>${esc(label)}</strong>
          <span class="status ${count ? "waiting" : "idle"}">${Number(count || 0)}</span>
          ${note ? `<span class="task-mini-note">${esc(note)}</span>` : ""}
        </button>
      `;
    }
    function projectPool() {
      return allProjects.filter(p => !isTestProject(p) && !p.archived);
    }
    function isTestProject(p) {
      const kind = String(p?.project_kind || "");
      return (p?.project_bucket || "") === "test" || kind.includes("测试");
    }
    function isPendingReviewProject(p) {
      return Number(p?.pending_review_count || 0) > 0 || (p?.project_bucket || "") === "review";
    }
    function isRunningProject(p) {
      const runningStages = new Set(["suno_browser_task_ready", "suno_browser_needs_attention", "suno_generation_submitted", "suno_results_ready", "suno_waiting_for_audio"]);
      return (p.project_bucket || "") === "running" || runningStages.has(p.stage || "");
    }
    function renderDashboard() {
      const pool = projectPool();
      const pending = pool.filter(p => isPendingReviewProject(p));
      const running = pool.filter(p => isRunningProject(p));
      const finalUnarchived = pool.filter(p => p.stage === "suno_final_approved" && !p.archived);
      const blocked = pool.filter(p => (p.status_tone || "") === "blocked");
      const cards = [
        {title: "需处理", count: blocked.length, hint: "先处理这些卡点", items: blocked, filter: "blocked"},
        {title: "待审核", count: pending.length, hint: "需要制作人判断", items: pending, filter: "review"},
        {title: "生成中/待处理", count: running.length, hint: "Suno 或流程处理中", items: running, filter: "running"},
        {title: "已完成", count: finalUnarchived.length, hint: "可加入风格库", items: finalUnarchived, filter: "final"}
      ];
      document.getElementById("dashboardGrid").innerHTML = cards.map(card => `
        <div class="dash-card" onclick='setProjectFilter(${JSON.stringify(card.filter)})'>
          <div class="muted">${card.title}</div>
          <strong>${card.count}</strong>
          <div class="muted">${card.hint}</div>
          <div class="dash-list">${card.items.slice(0, 3).map(item => `
            <button class="dash-link" onclick='event.stopPropagation(); selectProjectWithFeedback(${JSON.stringify(item.name)})'>${esc(item.display_name || item.name)} · ${esc(item.stage_label || "")}</button>
          `).join("") || "<span class='muted'>暂无</span>"}</div>
        </div>
      `).join("");
    }
    function setProjectFilter(kind) {
      const filter = kind;
      projectFilter = filter;
      renderProjectList();
      showUiActionFeedback("filter", {
        action: "project_filter",
        actionLabel: "项目筛选",
        title: `已切换项目筛选：${projectFilterLabel(filter)}`,
        detail: "项目列表已按当前筛选更新。",
        nextAction: "选择一个项目查看任务台、审核中心和下一步。"
      });
    }
    function setProjectLearningFilter(kind) {
      const filter = kind || "all";
      projectLearningFilter = filter;
      renderProjectList();
      showUiActionFeedback("filter", {
        action: "project_learning_filter",
        actionLabel: "学习筛选",
        title: `已切换学习筛选：${projectLearningFilterLabel(projectLearningFilter)}`,
        detail: "学习状态筛选已更新，只影响项目列表显示。",
        nextAction: "选择项目后再查看是否需要学习样本审核。"
      });
    }
    function clearProjectAdvancedFilters() {
      if (projectFilter === "archived" || projectFilter === "test") projectFilter = "main";
      projectLearningFilter = "all";
      const moreDetails = document.getElementById("projectMoreFilterDetails");
      const learningDetails = document.getElementById("learningFilterDetails");
      if (moreDetails) moreDetails.open = false;
      if (learningDetails) learningDetails.open = false;
      renderProjectList();
      showUiActionFeedback("filter", {
        action: "project_advanced_filter_clear",
        actionLabel: "清除筛选",
        title: "已清除高级筛选",
        detail: "项目列表已恢复为日常项目进度筛选。",
        nextAction: "继续从进行中、待审核、出歌中或已完成项目里选择。"
      });
    }
    function clearProjectListFilters() {
      projectFilter = "main";
      projectLearningFilter = "all";
      const search = document.getElementById("projectSearch");
      if (search) search.value = "";
      const moreDetails = document.getElementById("projectMoreFilterDetails");
      const learningDetails = document.getElementById("learningFilterDetails");
      if (moreDetails) moreDetails.open = false;
      if (learningDetails) learningDetails.open = false;
      renderProjectList();
      showUiActionFeedback("filter", {
        action: "project_filters_clear_all",
        actionLabel: "清除筛选",
        title: "已清除项目列表筛选",
        detail: "已回到正式进行中的项目列表。",
        nextAction: "如果仍没有项目，可以查看测试项目或已归档项目。"
      });
    }
    function projectMatchesFilter(p, filter) {
      if (filter === "review") return !isTestProject(p) && isPendingReviewProject(p);
      if (filter === "archived") return Boolean(p.archived);
      if (filter === "blocked") return !isTestProject(p) && (p.project_bucket || "") === "needs_attention";
      if (filter === "running") return !isTestProject(p) && (p.project_bucket || "") === "running";
      if (filter === "final") return !isTestProject(p) && (p.project_bucket || "") === "final";
      if (filter === "test") return isTestProject(p);
      return !p.archived && !isTestProject(p);
    }
    function projectMatchesLearningFilter(p, learningFilter="all") {
      if (learningFilter === "all") return true;
      const learningStatus = p.learning_status || {};
      const learningKey = learningStatus.key || "not_submitted";
      return learningKey === learningFilter;
    }
    function projectMatchesSearch(p, query="") {
      if (!query) return true;
      const haystack = `${p.search_text || ""} ${p.name || ""} ${p.display_name || ""} ${p.stage_label || ""} ${p.priority_label || ""}`.toLowerCase();
      return haystack.includes(query);
    }
    function projectMatchesCurrentListFilters(p, filter, query="", learningFilter="all") {
      return projectMatchesFilter(p, filter) && projectMatchesLearningFilter(p, learningFilter) && projectMatchesSearch(p, query);
    }
    function projectShortcutCount(filter, query="", learningFilter="all") {
      return allProjects.filter(p => projectMatchesCurrentListFilters(p, filter, query, learningFilter)).length;
    }
    function projectHiddenShortcutActions(filter, query="", learningFilter="all") {
      const candidates = [
        {filter: "test", label: "查看测试项目", help: "测试项目只用于流程验证，不会改变项目状态。"},
        {filter: "archived", label: "查看已归档", help: "查看已经归档的历史项目。"},
        {filter: "main", label: "查看进行中", help: "切回正式进行中项目。"}
      ];
      const actions = [];
      for (const item of candidates) {
        if (item.filter === filter) continue;
        const count = projectShortcutCount(item.filter, query, learningFilter);
        if (!count) continue;
        actions.push({
          label: `${item.label} ${count}`,
          action: `setProjectFilter('${item.filter}')`,
          help: item.help
        });
      }
      if (query || filter !== "main" || learningFilter !== "all") {
        actions.push({
          label: "清除筛选",
          action: "clearProjectListFilters()",
          help: "清空搜索、项目阶段和学习状态筛选，回到正式进行中列表。"
        });
      }
      const seen = new Set();
      return actions.filter(item => {
        if (seen.has(item.action)) return false;
        seen.add(item.action);
        return true;
      }).slice(0, 4);
    }
    function renderProjectList() {
      for (const key of ["main", "review", "running", "final", "archived", "test"]) {
        const el = document.getElementById(`filter-${key}`);
        if (el) el.classList.toggle("active", key === projectFilter);
      }
      for (const key of ["all", "learned", "archived_without_learning", "learning_rejected", "learning_waiting_review", "learning_feedback_received"]) {
        const el = document.getElementById(`learning-filter-${key}`);
        if (el) el.classList.toggle("active", key === projectLearningFilter);
      }
      const query = (document.getElementById("projectSearch")?.value || "").trim().toLowerCase();
      const visible = allProjects.filter(p => projectMatchesCurrentListFilters(p, projectFilter, query, projectLearningFilter));
      const hidden = allProjects.length - visible.length;
      const hiddenShortcuts = projectHiddenShortcutActions(projectFilter, query, projectLearningFilter);
      document.getElementById("projectCount").textContent = projectFilterCountText(visible.length, hidden, projectFilter, query, projectLearningFilter);
      const learningDetails = document.getElementById("learningFilterDetails");
      if (learningDetails && projectLearningFilter !== "all") learningDetails.open = true;
      const moreDetails = document.getElementById("projectMoreFilterDetails");
      const advancedFilterCount = activeAdvancedProjectFilterCount(projectFilter, projectLearningFilter);
      if (moreDetails && advancedFilterCount > 0) moreDetails.open = true;
      const moreBadge = document.getElementById("projectMoreFilterBadge");
      if (moreBadge) {
        moreBadge.textContent = projectAdvancedFilterStateText(projectFilter, projectLearningFilter);
        moreBadge.className = `status ${advancedFilterCount ? "waiting" : "idle"}`;
      }
      const learningBadge = document.getElementById("learningFilterBadge");
      if (learningBadge) {
        learningBadge.textContent = projectLearningFilterLabel(projectLearningFilter);
        learningBadge.className = `status ${projectLearningFilter === "all" ? "idle" : "waiting"}`;
      }
      const summary = document.getElementById("projectFilterSummary");
      if (summary) {
        summary.textContent = projectFilterSummaryText(projectFilter, query, projectLearningFilter);
      }
      document.getElementById("projects").innerHTML = visible.length
        ? renderProjectListGroups(visible) + renderProjectHiddenShortcuts(hiddenShortcuts, hidden)
        : renderProjectEmptyState(projectEmptyState(projectFilter, query, projectLearningFilter), hiddenShortcuts, hidden);
    }
    function renderProjectListGroups(projects) {
      const groups = [];
      for (const project of projects) {
        const meta = projectListGroupMeta(project);
        let group = groups.find(item => item.key === meta.key);
        if (!group) {
          group = {...meta, items: []};
          groups.push(group);
        }
        group.items.push(project);
      }
      return groups.map(group => `
        <section class="project-list-group" data-project-group="${esc(group.key)}">
          <div class="project-list-group-head">
            <div>
              <strong>${esc(group.label)}</strong>
              <div class="muted project-list-group-hint compact">${esc(group.hint)}</div>
            </div>
            <span class="status ${esc(group.tone || "idle")}">${group.items.length} 个</span>
          </div>
          ${group.items.map(p => renderProjectCard(p)).join("")}
        </section>
      `).join("");
    }
    function projectListGroupMeta(project) {
      const bucket = project.project_bucket || "";
      if (bucket === "needs_attention") return {key: "needs_attention", label: "需处理", hint: "卡点恢复", tone: "blocked"};
      if (bucket === "review") return {key: "review", label: "待审核", hint: "等你决定", tone: "waiting"};
      if (bucket === "running") return {key: "running", label: "出歌中", hint: "生成/下载", tone: "waiting"};
      if (bucket === "final") return {key: "final", label: "已完成", hint: "可复盘", tone: "ready"};
      if (bucket === "test") return {key: "test", label: "测试项目", hint: "流程验证", tone: "idle"};
      if (project.archived || bucket === "archived") return {key: "archived", label: "已归档", hint: "历史资料", tone: "idle"};
      return {key: "active", label: "进行中", hint: "继续推进", tone: "ready"};
    }
    function projectFilterLabel(filter) {
      return {
        main: "进行中",
        review: "待我审核",
        running: "出歌中",
        final: "已完成",
        archived: "已归档",
        test: "测试项目",
        blocked: "需处理"
      }[filter] || "全部项目";
    }
    function projectFilterScopeLabel(filter) {
      const label = projectFilterLabel(filter);
      return label.endsWith("项目") ? label : `${label}项目`;
    }
    function projectFilterCountText(count, hidden, filter, query="", learningFilter="all") {
      const label = projectFilterLabel(filter);
      const parts = [`${label}`, `${count} 个`];
      if (hidden > 0 && filter !== "all") parts.push(`已收起 ${hidden} 个`);
      if (query) parts.push(`搜索：${query}`);
      const advancedCount = activeAdvancedProjectFilterCount(filter, learningFilter);
      if (advancedCount) parts.push(`高级筛选 ${advancedCount}项`);
      return parts.join(" · ");
    }
    function projectFilterSummaryText(filter, query="", learningFilter="all") {
      const parts = [`查看：${projectFilterLabel(filter)}`];
      if (query) parts.push(`搜索：${query}`);
      if (activeAdvancedProjectFilterCount(filter, learningFilter)) parts.push(projectAdvancedFilterStateText(filter, learningFilter));
      return parts.join(" · ");
    }
    function activeAdvancedProjectFilterCount(filter, learningFilter="all") {
      let count = 0;
      if (filter === "archived" || filter === "test") count += 1;
      if (learningFilter !== "all") count += 1;
      return count;
    }
    function projectAdvancedFilterStateText(filter, learningFilter="all") {
      const count = activeAdvancedProjectFilterCount(filter, learningFilter);
      return count ? `高级筛选已启用 ${count}项` : "高级筛选未启用";
    }
    function projectLearningFilterLabel(filter) {
      return {
        learned: "已归档并学习",
        archived_without_learning: "已归档未学习",
        learning_rejected: "学习被拒绝",
        learning_waiting_review: "待学习审核",
        learning_feedback_received: "学习需调整"
      }[filter] || "全部学习状态";
    }
    function renderProjectCard(p) {
      return renderReadableProjectCard(p);
    }
    function projectCardKeydown(event, name) {
      if (event.key !== "Enter" && event.key !== " ") return;
      event.preventDefault();
      selectProjectWithFeedback(name);
    }
    function renderReadableProjectCard(p) {
      const card = p.project_card || {};
      const nextSummary = p.next_action_summary || {};
      const date = formatProjectDate(p.created_at || p.updated_at || p.name.slice(0, 8));
      const bucket = p.bucket_label || p.priority_label || "进行中";
      const title = card.title || p.display_name || p.project_name || p.name;
      const stageSummary = card.stage_summary || p.stage_label || p.stage || "刚创建";
      const recentLabel = card.recent_label || "最近动作";
      const recentSummary = card.recent_summary || (p.last_activity && p.last_activity.label) || "暂无流程动作";
      const nextLabel = card.next_label || "下一步";
      const next = card.next_step || nextSummary.instruction || projectNextStepText(p);
      const actionLabel = projectCardActionLabel(p);
      const isCurrentProject = p.name === currentProject;
      const projectBucket = p.project_bucket || "";
      const currentClass = isCurrentProject ? " active current" : "";
      const secondaryClass = (projectBucket === "test" || p.archived) ? " secondary" : "";
      const archivedClass = p.archived ? " archived" : "";
      const testClass = projectBucket === "test" ? " test" : "";
      const folderLabel = p.name || "";
      const stageLabel = p.stage || p.stage_label || "";
      return `
        <div class="project-card project-list-item${currentClass}${secondaryClass}${archivedClass}${testClass}" role="button" tabindex="0" aria-current="${isCurrentProject ? "true" : "false"}" onclick='selectProjectWithFeedback(${JSON.stringify(p.name)})' onkeydown='projectCardKeydown(event, ${JSON.stringify(p.name)})'>
          <div class="project-card-main">
            <div class="project-head">
              <div class="project-title-block">
                <div class="project-title-line">
                  <span class="project-stage-dot" aria-hidden="true"></span>
                  <div class="project-name">${esc(title)}</div>
                </div>
                <div class="project-list-stage project-stage-meta project-card-mini-meta">
                  <span class="project-card-meta-pill">${esc(stageSummary)}</span>
                  <span class="project-card-meta-pill">${esc(date)}</span>
                </div>
              </div>
              <div class="project-status-stack">
                ${isCurrentProject ? `<span class="project-current-marker">当前选中</span>` : ""}
                <span class="status ${p.status_tone}">${esc(bucket)}</span>
              </div>
            </div>
            <div class="project-list-action project-card-next-action">
              <span class="project-action-label">${esc(nextLabel)}</span>
              <strong>${esc(next)}</strong>
            </div>
          </div>
          <div class="project-card-footer">
            <div class="project-card-subline"><strong>最近</strong>：${esc(recentSummary)}</div>
            <button type="button" class="btn small project-open-action compact" data-action-label="${esc(actionLabel)}" aria-label="${esc(actionLabel)}：${esc(title)}" onclick='event.stopPropagation(); enterProjectFromCard(${JSON.stringify(p.name)}, ${JSON.stringify(projectBucket)}, ${JSON.stringify(stageLabel)})'>进入</button>
          </div>
          <details class="project-card-details" onclick="event.stopPropagation()" onkeydown="event.stopPropagation()">
            <summary>资料与记录</summary>
            <div class="project-card-detail-body">
              <div class="project-card-secondary-meta">
                <span>${esc(recentLabel)}</span>
                <strong>${esc(recentSummary)}</strong>
              </div>
              <div class="project-card-secondary-meta">
                <span>文件夹</span>
                <strong>${esc(folderLabel)}</strong>
              </div>
              <div class="project-card-secondary-meta">
                <span>阶段</span>
                <strong>${esc(stageLabel)}</strong>
              </div>
            </div>
          </details>
        </div>`;
    }
    function projectCardActionLabel(p) {
      const bucket = p.project_bucket || "";
      const stage = p.stage || "";
      if (bucket === "needs_attention") return "去处理";
      if (bucket === "review") return "去审核";
      if (bucket === "running") return "看出歌";
      if (bucket === "final" || stage === "suno_final_approved") return "去归档";
      if (bucket === "archived" || p.archived) return "查看";
      if (bucket === "test") return "查看测试";
      return "继续";
    }
    function projectNextStepText(p) {
      const nextSummary = p.next_action_summary || {};
      if (nextSummary.instruction) return nextSummary.instruction;
      const bucket = p.project_bucket || "";
      const stage = p.stage || "";
      if (bucket === "needs_attention") return "打开项目查看停止原因，并按恢复建议处理。";
      if (bucket === "review") return "进入右侧审核工作台，提交通过或修改意见。";
      if (bucket === "running") return "检查 Suno 稳定性与恢复面板，确认网页、生成和下载状态。";
      if (bucket === "final") return "在定稿区选择：先整理项目复盘、提交学习样本审核，或仅归档项目。";
      if (bucket === "archived") return "作为历史项目和风格库学习素材查看。";
      if (bucket === "test") return "用于流程验证，默认不出现在正式工作台。";
      const nextByStage = {
        created: "生成创作方案。",
        strategy_ready: "生成歌词候选。",
        lyrics_candidates_ready: "整理歌词候选并进入审核。",
        lyrics_review_ready: "审核候选歌词。",
        lyrics_final_ready: "生成 Suno 制作包。",
        suno_prompt_ready: "审核 Suno 制作包并确认出歌。",
        suno_browser_task_ready: "打开专用 Chrome 后执行 Suno 网页自动化。",
        suno_ranked: "试听全部候选音频并定稿。"
      };
      return nextByStage[stage] || (p.bucket_hint || "继续下一步流程。");
    }
    function projectEmptyState(filter, query, learningFilter="all") {
      if (query) return {
        title: "没有找到匹配项目",
        detail: "清空搜索或换个关键词。",
        actionLabel: "清空搜索",
        action: "clearProjectSearch()",
        help: "只清空项目列表搜索框，不会修改任何项目。"
      };
      if (learningFilter !== "all") return {
        title: "当前学习筛选为空",
        detail: `未找到“${projectLearningFilterLabel(learningFilter)}”。`,
        actionLabel: "显示全部学习状态",
        action: "setProjectLearningFilter('all')",
        help: "只清除学习状态筛选，保留当前项目阶段筛选。"
      };
      const testReviewCount = allProjects.filter(p => isTestProject(p) && isPendingReviewProject(p)).length;
      return {
        main: {
          title: "没有进行中项目",
          detail: "新建项目，或查看测试/归档。",
          actionLabel: "查看测试项目",
          action: "setProjectFilter('test')",
          help: "切到测试项目列表，不会改变项目状态。"
        },
        review: {
          title: testReviewCount ? "正式项目暂无待审" : "没有待审核项目",
          detail: testReviewCount ? `测试项目有 ${testReviewCount} 项待审。` : "没有需要你决定的内容。",
          actionLabel: testReviewCount ? "查看测试项目" : "查看进行中项目",
          action: testReviewCount ? "setProjectFilter('test')" : "setProjectFilter('main')",
          help: testReviewCount ? "切到测试项目列表，不会改变项目状态。" : "切回进行中项目列表。"
        },
        running: {
          title: "没有出歌项目",
          detail: "出歌任务开始后会出现在这里。",
          actionLabel: "查看进行中项目",
          action: "setProjectFilter('main')",
          help: "切回进行中项目列表。"
        },
        final: {
          title: "没有已完成项目",
          detail: "定稿后会出现在这里。",
          actionLabel: "查看已归档",
          action: "setProjectFilter('archived')",
          help: "查看已经归档的历史项目。"
        },
        archived: {
          title: "没有已归档项目",
          detail: "归档后会作为历史资料保留。",
          actionLabel: "查看进行中项目",
          action: "setProjectFilter('main')",
          help: "切回进行中项目列表。"
        },
        test: {
          title: "没有测试项目",
          detail: "测试项目只用于验证流程。",
          actionLabel: "查看正式项目",
          action: "setProjectFilter('main')",
          help: "切回正式进行中项目列表。"
        }
      }[filter] || {
        title: "没有项目",
        detail: "调整筛选或新建项目。",
        actionLabel: "查看进行中项目",
        action: "setProjectFilter('main')",
        help: "切回进行中项目列表。"
      };
    }
    function projectEmptyText(filter, query, learningFilter="all") {
      const state = projectEmptyState(filter, query, learningFilter);
      return state.title || "当前筛选下没有项目。";
    }
    function projectEmptyTitle(state) {
      return state.shortTitle || state.title || "当前没有项目";
    }
    function projectEmptyDetail(state) {
      return state.shortDetail || state.detail || "调整筛选后再查看。";
    }
    function renderProjectHiddenShortcuts(actions=[], hiddenCount=0) {
      if (!hiddenCount || !actions.length) return "";
      return `
        <div class="project-hidden-shortcuts">
          <div>
            <strong>已收起 ${hiddenCount} 个项目</strong>
            <div class="project-empty-detail">这些项目在测试、归档或其他筛选里。可直接切换查看，不会修改任何项目。</div>
          </div>
          <div class="project-hidden-shortcut-actions">
            ${actions.map(item => buttonWithHelp(item.label, item.action, "btn small", item.help || "只切换当前项目列表筛选。")).join("")}
          </div>
        </div>
      `;
    }
    function mergeProjectEmptyActions(primaryAction, hiddenShortcuts=[]) {
      const actions = [];
      if (primaryAction && primaryAction.action) actions.push(primaryAction);
      for (const item of hiddenShortcuts || []) {
        const current = actions.find(existing => existing.action === item.action);
        if (current) {
          current.label = item.label;
          current.help = item.help || current.help;
        } else {
          actions.push(item);
        }
      }
      return actions;
    }
    function renderProjectEmptyState(state, hiddenShortcuts=[], hiddenCount=0) {
      const actions = mergeProjectEmptyActions(
        state.actionLabel && state.action ? {label: state.actionLabel, action: state.action, help: state.help || "只调整当前项目列表筛选。"} : null,
        hiddenShortcuts
      );
      return `
        <div class="module-empty-line project-empty-state project-empty-compact">
          <strong class="project-empty-title">${esc(projectEmptyTitle(state))}</strong>
          <div class="project-empty-detail">${esc(projectEmptyDetail(state))}</div>
          ${hiddenCount ? `<div class="project-empty-detail">当前筛选已收起 ${hiddenCount} 个项目，可用下方按钮直接查看。</div>` : ""}
          ${actions.length ? `<div class="project-empty-actions project-empty-action-grid">${actions.map((item, index) => buttonWithHelp(item.label, item.action, `btn small ${index === 0 ? "primary" : ""}`, item.help || "只调整当前项目列表筛选。")).join("")}</div>` : ""}
        </div>
      `;
    }
    function clearProjectSearch() {
      const input = document.getElementById("projectSearch");
      if (input) input.value = "";
      renderProjectList();
      showUiActionFeedback("filter", {
        action: "project_search_clear",
        actionLabel: "清空搜索",
        title: "已清空项目搜索",
        detail: "项目列表已恢复为当前筛选范围。",
        nextAction: "继续选择项目，或调整项目阶段筛选。"
      });
    }
    function formatProjectDate(value) {
      const text = String(value || "");
      if (/^\d{8}/.test(text)) return `${text.slice(0,4)}-${text.slice(4,6)}-${text.slice(6,8)}`;
      if (text.includes("T")) return text.slice(0, 10);
      return text || "未记录日期";
    }
    async function selectProject(name, refreshList=true) {
      currentProject = name;
      rememberSelectedProjectName(name);
      timelineFilter = "all";
      timelineExpanded = false;
      if (refreshList) renderProjectList();
      const detail = await api(`/api/projects/${encodeURIComponent(name)}`);
      currentProjectDetail = detail;
      document.getElementById("title").textContent = detail.display_name || detail.name;
      document.getElementById("topCurrentProject").textContent = detail.display_name || detail.name;
      const kindNode = document.getElementById("projectHeaderKind");
      const progressNode = document.getElementById("projectHeaderProgress");
      if (kindNode) kindNode.textContent = detail.project_kind || "正式项目";
      if (progressNode) progressNode.textContent = detail.progress_label || detail.stage_label || "等待推进";
      document.getElementById("subtitle").textContent = detail.path || "本地项目文件夹";
      document.getElementById("stageBadge").className = `status ${detail.status_tone}`;
      document.getElementById("stageBadge").textContent = detail.stage_label || detail.stage || "刚创建";
      document.getElementById("feishuMetric").textContent = detail.feishu_listener.ready ? "就绪" : "未就绪";
      renderStudioSummary();
      if (setupStatus) renderOnboardingGuide(setupStatus);
      renderWorkflowProgress(detail);
      document.getElementById("actionHint").textContent = actionHint(detail.stage || "");
      const operationsEmptyHint = document.getElementById("projectOperationsEmptyHint");
      if (operationsEmptyHint) operationsEmptyHint.hidden = true;
      renderRecovery(detail.recovery || null);
      renderQuickReview(detail);
      renderFinalReviewBox(detail);
      document.getElementById("actions").innerHTML = renderActionGroups(detail.action_groups || [], detail.stage || "", detail.recommended_actions || []);
      const artifactHtml = renderArtifactLayers(detail.artifact_layers || [], detail.artifact_groups || [], detail.artifacts || []);
      document.getElementById("artifacts").innerHTML = artifactHtml;
      document.getElementById("recordsArtifacts").innerHTML = artifactHtml;
      document.getElementById("timeline").innerHTML = renderProjectTimeline(detail.timeline || {});
      document.getElementById("logs").textContent = JSON.stringify(detail.recent_logs, null, 2);
      renderReviewWorkspace(detail.review_workspace || {});
      renderSunoRecovery(detail.suno_recovery || {});
      renderAssistantStagePrompts(detail.stage || "", detail.review_workspace || {});
      renderAssistantChat(detail.review_workspace || {});
      renderSetupDebugInfo(setupStatus);
      renderProducerTaskDeck();
    }
    async function selectProjectWithFeedback(projectName) {
      await selectProject(projectName);
      showUiActionFeedback("selection", {
        title: "已进入项目",
        actionLabel: "选择项目",
        label: projectName,
        detail: "已读取项目详情，并刷新任务台、审核、出歌、定稿和记录模块。",
        nextAction: "查看制作人任务台给出的当前优先事项，或进入对应模块继续。",
        action: "select_project"
      });
    }
    async function enterProjectFromCard(projectName, bucket="", stage="") {
      await selectProjectWithFeedback(projectName);
      const reviewStages = ["lyrics_review_ready", "suno_prompt_ready", "suno_ranked", "learning_review_ready"];
      const sunoStages = ["suno_browser_task_ready", "suno_generation_submitted", "suno_waiting_for_audio", "suno_results_ready", "suno_browser_needs_attention"];
      if (bucket === "review" || reviewStages.includes(stage)) {
        scrollToReviewWorkspace();
        return;
      }
      if (bucket === "running" || sunoStages.includes(stage)) {
        scrollToSunoRecovery();
        return;
      }
      if (bucket === "final" || stage === "suno_final_approved") {
        scrollToFinalReviewBox();
        return;
      }
      if (bucket === "needs_attention") {
        scrollToActionsPanel();
      }
    }
    function switchCreateStep(step) {
      createWizardStep = step;
      for (const index of [1, 2, 3]) {
        const tab = document.getElementById(`createStep${index}`);
        const page = document.getElementById(`createPage${index}`);
        if (tab) tab.classList.toggle("active", index === step);
        if (page) page.classList.toggle("active", index === step);
      }
      if (step === 3) updateBriefPreview();
    }
    function fieldValue(id) {
      const el = document.getElementById(id);
      return el ? String(el.value || "").trim() : "";
    }
    function setCreateField(id, value) {
      if (!value) return;
      const el = document.getElementById(id);
      if (el) el.value = value;
    }
    function setCreateSelect(id, value) {
      if (!value) return;
      const el = document.getElementById(id);
      if (!el) return;
      const options = Array.from(el.options || []);
      const match = options.find(option => option.value === value || option.textContent === value || String(value).includes(option.textContent));
      if (match) el.value = match.value;
    }
    function setBriefImportStatus(text, tone="idle") {
      const box = document.getElementById("briefImportStatus");
      if (!box) return;
      box.textContent = text;
      box.className = `brief-import-status ${tone}`;
    }
    function readFileAsBase64(file) {
      return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => {
          const value = String(reader.result || "");
          resolve(value.includes(",") ? value.split(",").pop() : value);
        };
        reader.onerror = () => reject(reader.error || new Error("文件读取失败"));
        reader.readAsDataURL(file);
      });
    }
    async function importBriefDocument() {
      const input = document.getElementById("briefDocumentInput");
      const file = input && input.files && input.files[0] ? input.files[0] : null;
      if (!file) {
        setBriefImportStatus("请先选择 .docx 或 .pdf 需求文档。", "waiting");
        return;
      }
      if (!/\.(docx|pdf)$/i.test(file.name)) {
        setBriefImportStatus("暂时只支持 .docx 和 .pdf 文档。", "blocked");
        return;
      }
      setBriefImportStatus(`正在识别：${file.name} ...`, "waiting");
      try {
        const contentBase64 = await readFileAsBase64(file);
        const data = await api("/api/projects/brief/import", {
          method: "POST",
          body: JSON.stringify({filename: file.name, content_base64: contentBase64})
        });
        applyImportedBriefFields(data.fields || {});
        const source = data.source || {};
        setBriefImportStatus(`已识别并填入，可继续调整。来源：${source.filename || file.name}，文本 ${source.text_length || 0} 字。`, "ready");
        switchCreateStep(3);
      } catch (err) {
        setBriefImportStatus(`识别失败：${err.message || err}`, "blocked");
      }
    }
    function applyImportedBriefFields(fields) {
      setCreateField("newName", fields.newName || "");
      setCreateField("briefIpTitle", fields.briefIpTitle || "");
      setCreateSelect("briefSongUse", fields.briefSongUse || "");
      setCreateField("briefDeadline", fields.briefDeadline || "");
      setCreateField("briefAudience", fields.briefAudience || "");
      setCreateField("briefCoreEmotion", fields.briefCoreEmotion || "");
      setCreateField("briefStyleRefs", fields.briefStyleRefs || "");
      setCreateField("briefKeywords", fields.briefKeywords || "");
      setCreateField("briefMust", fields.briefMust || "");
      setCreateField("briefAvoid", fields.briefAvoid || "");
      setCreateField("briefBackground", fields.briefBackground || "");
      const preview = document.getElementById("newBrief");
      if (preview && fields.newBrief) {
        preview.value = fields.newBrief;
        preview.dataset.autoBrief = "0";
      }
    }
    function buildStructuredBrief() {
      const rows = [
        ["项目名", fieldValue("newName")],
        ["IP / 作品名", fieldValue("briefIpTitle")],
        ["歌曲用途", fieldValue("briefSongUse")],
        ["目标听众", fieldValue("briefAudience")],
        ["截止时间", fieldValue("briefDeadline")],
        ["核心情绪", fieldValue("briefCoreEmotion")],
        ["曲风与参考歌", fieldValue("briefStyleRefs")],
        ["关键词", fieldValue("briefKeywords")],
        ["必须出现", fieldValue("briefMust")],
        ["禁止方向", fieldValue("briefAvoid")],
        ["补充背景", fieldValue("briefBackground")]
      ].filter(row => row[1]);
      if (!rows.length) return "";
      return "【歌曲创作需求】\n" + rows.map(row => `${row[0]}：${row[1]}`).join("\n");
    }
    function updateBriefPreview() {
      const preview = document.getElementById("newBrief");
      if (!preview) return "";
      const structured = buildStructuredBrief();
      if (structured && (!preview.value.trim() || preview.dataset.autoBrief === "1")) {
        preview.value = structured;
        preview.dataset.autoBrief = "1";
      }
      return preview.value.trim();
    }
    async function createProject() {
      const name = document.getElementById("newName").value.trim();
      const brief = updateBriefPreview();
      if (!name || !brief) return alert("请填写项目名和需求文本");
      const job = await api("/api/projects", {method:"POST", body: JSON.stringify({name, brief})});
      renderActionFeedback({status:"running", action:"create_project"});
      watchJob(job.job_id, null, {action:"create_project"});
    }
    async function renameCurrentProject() {
      if (!currentProject) return alert("请先选择项目");
      const currentTitle = document.getElementById("title").textContent || currentProject;
      const name = prompt("新的项目名", currentTitle);
      if (!name || !name.trim()) return;
      const oldName = currentProject;
      const job = await api(`/api/projects/${encodeURIComponent(oldName)}/rename`, {method:"POST", body: JSON.stringify({name: name.trim()})});
      watchJob(job.job_id, async (done) => {
        const nextName = done.result && done.result.name ? done.result.name : oldName;
        currentProject = nextName;
        await refreshAll();
      });
    }
    async function runActionForProject(projectName, action) {
      if (!projectName) return alert("请先选择项目");
      if (action === "run_suno_browser_execute" && !confirm("执行前请确认 Chrome 已打开 Suno Create、已登录并完成首次验证。继续吗？")) return;
      if ((action === "send_lyrics_review" || action === "send_suno_review") && !confirm("这会向飞书群推送审核消息，继续吗？")) return;
      currentProject = projectName;
      const context = {action, projectName};
      renderActionFeedback({status:"running", action, pending_submission:true, result:{status:"request_submitting"}}, context);
      document.getElementById("actionFeedbackPanel")?.scrollIntoView({behavior:"smooth", block:"start"});
      try {
        const job = await api(`/api/projects/${encodeURIComponent(projectName)}/actions/${action}`, {method:"POST", body:"{}"});
        renderActionFeedback({status:"running", action, job_id:job.job_id, result:{status:"job_started"}}, context);
        watchJob(job.job_id, null, context);
      } catch (err) {
        renderActionFeedback({status:"failed", action, error: err.message || String(err)}, context);
      }
    }
    async function runAction(action) {
      return runActionForProject(currentProject, action);
    }
    function renderProjectActionControl(action, stage) {
      if (action === "generate_suno") return renderSunoGenerateControl();
      return buttonWithHelp(actionLabel(action, stage), `runAction('${action}')`, `btn ${action.includes('execute')?'danger':'primary'}`, actionHelp(action, stage));
    }
    function toolboxActionName(item) {
      return typeof item === "string" ? item : (item.action || "");
    }
    function toolboxActionRank(item) {
      const index = toolboxActionOrder.indexOf(toolboxActionName(item));
      return index >= 0 ? index : toolboxActionOrder.length + 1;
    }
    function sortToolboxActions(actions) {
      return [...(actions || [])].sort((a, b) => toolboxActionRank(a) - toolboxActionRank(b));
    }
    function toolboxActionLabel(action, stage) {
      if (action === "review_feedback" || action === "apply_review") return "去审核中心";
      if (action === "write_project_review" || action === "submit_learning_review" || action === "archive_project") return "去定稿中心";
      return toolboxActionLabels[action] || actionLabel(action, stage);
    }
    function renderToolboxActionControl(action, stage, group=null) {
      if (action === "generate_suno") return renderSunoGenerateControl();
      const tone = group && group.key === "danger" ? "danger" : "";
      return buttonWithHelp(toolboxActionLabel(action, stage), `runAction('${action}')`, `btn ${tone}`.trim(), actionHelp(action, stage));
    }
    function renderActionGroups(groups, stage, fallbackActions=[]) {
      if (!groups.length) {
        const actions = (fallbackActions || []).filter(a => a !== "review_feedback" && a !== "write_project_review" && a !== "submit_learning_review" && a !== "archive_project");
        return sortToolboxActions(actions).map(a => renderToolboxActionControl(a, stage)).join("");
      }
      const visibleGroups = groups.filter(group => (group.actions || []).length);
      if (!visibleGroups.length) return `<div class="action-group-empty">当前没有低频备用操作。正常推进请优先看制作人任务台和审核中心。</div>`;
      return `<div class="action-groups">${visibleGroups.map(group => renderActionGroup(group, stage)).join("")}</div>`;
    }
    function renderActionGroup(group, stage) {
      const actions = visibleGroupedActions(group, stage);
      return `
        <div class="action-group ${esc(group.tone || "idle")}">
          <div class="action-group-head">
            <div>
              <div class="action-group-title">${esc(group.label || actionGroupLabels[group.key] || group.key || "操作")}</div>
              <div class="muted">${esc(group.hint || "")}</div>
            </div>
            <span class="status ${esc(group.tone || "idle")}">${actions.length} 项</span>
          </div>
          ${actions.length ? `<div class="action-group-buttons">${actions.map(item => renderGroupedActionControl(item, stage, group)).join("")}</div>` : `<div class="action-group-empty">${esc(group.empty_text || "当前无可用操作。")}</div>`}
        </div>
      `;
    }
    function groupedActionTargetKey(action) {
      if (action === "review_feedback" || action === "apply_review") return "review_center";
      if (action === "write_project_review" || action === "submit_learning_review") return "final_center";
      if (action === "archive_project") return "archive_project";
      return action;
    }
    function visibleGroupedActions(group, stage) {
      const seen = new Set();
      return sortToolboxActions(group.actions || []).filter(item => {
        const action = typeof item === "string" ? item : (item.action || "");
        const key = groupedActionTargetKey(action);
        if (!key || seen.has(key)) return false;
        seen.add(key);
        return true;
      });
    }
    function renderGroupedActionControl(item, stage, group) {
      const action = typeof item === "string" ? item : (item.action || "");
      if (!action) return "";
      if (action === "review_feedback" || action === "apply_review") {
        return buttonWithHelp(toolboxActionLabel(action, stage), "scrollToReviewWorkspace()", "btn", "进入审核工作台填写意见或确认结果，避免空意见误提交。");
      }
      if (action === "write_project_review" || action === "submit_learning_review" || action === "archive_project") {
        return buttonWithHelp(toolboxActionLabel(action, stage), "scrollToFinalReviewBox()", `btn ${action === "archive_project" ? "danger" : ""}`, "进入定稿复盘区填写评分、复盘和学习样本审核信息。");
      }
      return renderToolboxActionControl(action, stage, group);
    }
    function scrollToReviewWorkspace() {
      setConsoleView("review");
      expandHomePanel("review");
      document.getElementById("reviewWorkspace")?.scrollIntoView({behavior:"smooth", block:"start"});
      showUiActionFeedback("navigation", {
        title: "已切到审核中心",
        actionLabel: "页面定位",
        detail: "已打开主审核中心，方便查看待审核材料和提交审核意见。",
        nextAction: "在审核决策区填写意见，或查看对应材料。",
        action: "scroll_review"
      });
    }
    function scrollToSunoRecovery() {
      setConsoleView("suno");
      document.getElementById("sunoRecoverySection")?.scrollIntoView({behavior:"smooth", block:"start"});
      showUiActionFeedback("navigation", {
        title: "已切到出歌中心",
        actionLabel: "页面定位",
        detail: "已打开出歌中心，方便检查当前批次、下载音频和高级诊断。",
        nextAction: "确认 Suno 状态后继续出歌、下载或听审。",
        action: "scroll_suno"
      });
    }
    function scrollToProjectOperations() {
      setConsoleView("home");
      const drawer = document.getElementById("projectOperationsDrawer");
      if (drawer) drawer.open = true;
      const node = document.getElementById("projectOperationsGrid") || drawer;
      node?.scrollIntoView({behavior:"smooth", block:"start"});
      showUiActionFeedback("navigation", {
        title: "已打开辅助工具箱",
        actionLabel: "辅助工具箱按钮",
        detail: "这里集中放低频备用操作、恢复工具和关键产物入口。",
        nextAction: "日常推进仍优先看制作人任务台；只有需要手动恢复或打开产物时再使用这里。",
        action: "scroll_project_operations"
      });
    }
    function scrollToActionsPanel() {
      setConsoleView("home");
      const drawer = document.getElementById("projectOperationsDrawer");
      if (drawer) drawer.open = true;
      (document.getElementById("actions") || document.getElementById("projectOperationsGrid"))?.scrollIntoView({behavior:"smooth", block:"center"});
      showUiActionFeedback("navigation", {
        title: "已定位到下一步操作",
        actionLabel: "页面定位",
        detail: "已展开并定位到项目操作区，没有自动执行任何流程按钮。",
        nextAction: "选择一个明确操作后再继续。",
        action: "scroll_actions"
      });
    }
    function scrollToFinalReviewBox() {
      setConsoleView("final");
      const target = document.getElementById("finalizationPanel") || document.getElementById("quickReview") || document.getElementById("reviewWorkspace");
      target?.scrollIntoView({behavior:"smooth", block:"start"});
      showUiActionFeedback("navigation", {
        title: "已切到定稿中心",
        actionLabel: "页面定位",
        detail: "已打开定稿中心，方便查看最终选择、复盘和学习样本入口。",
        nextAction: "确认最终音频后保存复盘、提交学习样本审核或仅归档。",
        action: "scroll_final"
      });
    }
    function renderSunoGenerateControl(context="action") {
      const saved = currentProjectDetail && currentProjectDetail.state && currentProjectDetail.state.suno
        ? Number(currentProjectDetail.state.suno.target_audio_count || 2)
        : 2;
      const value = Math.min(10, Math.max(1, Number.isFinite(saved) ? saved : 2));
      const suffix = context === "center" ? "Center" : "";
      const inputId = `sunoAudioCount${suffix}`;
      return `
        <div class="suno-generate-control">
          <div class="field">
            <label for="${inputId}">生成数量</label>
            <input id="${inputId}" type="number" min="1" max="10" step="1" value="${value}" />
          </div>
          ${buttonWithHelp("开始 Suno 出歌", `runGenerateSunoWithCount(${JSON.stringify(inputId)})`, "btn primary", "按填写的目标候选音频数创建本轮 Suno 出歌任务。默认 2 首，可填 1-10；网页通常一次生成 2 首，系统会按目标数量计算需要生成几轮。")}
        </div>
      `;
    }
    function selectedSunoAudioCount(inputId="sunoAudioCount") {
      const raw = Number(document.getElementById(inputId)?.value || 2);
      if (!Number.isFinite(raw)) return 2;
      return Math.min(10, Math.max(1, Math.round(raw)));
    }
    function runGenerateSunoWithCount(inputId="sunoAudioCount") {
      if (!currentProject) return alert("请先选择项目");
      const audioCount = selectedSunoAudioCount(inputId);
      runActionPayload("generate_suno", {audio_count: audioCount});
    }
    async function runActionPayload(action, payload, meta={}) {
      if (!currentProject) return alert("请先选择项目");
      const context = {action, payload, ...meta};
      renderActionFeedback({status:"running", action, payload, pending_submission:true, result:{status:"request_submitting"}}, context);
      updateReviewSubmitStatusFromJob({status:"running", action, payload, pending_submission:true, result:{status:"request_submitting"}}, context);
      try {
        const job = await api(`/api/projects/${encodeURIComponent(currentProject)}/actions/${action}`, {method:"POST", body: JSON.stringify(payload || {})});
        renderActionFeedback({status:"running", action, payload, job_id:job.job_id, result:{status:"job_started"}}, context);
        updateReviewSubmitStatusFromJob({status:"running", action, payload, job_id:job.job_id, result:{status:"job_started"}}, context);
        watchJob(job.job_id, null, context);
      } catch (err) {
        updateReviewSubmitStatusFromJob({status:"failed", action, payload, error: err.message || String(err)}, context);
        renderActionFeedback({status:"failed", action, payload, error: err.message || String(err)}, context);
      }
    }
    function renderActionFeedback(job, meta={}) {
      const panel = document.getElementById("actionFeedbackPanel");
      if (!panel) return;
      const action = meta.action || job.action || "";
      const summary = summarizeActionResult(job, action);
      const files = collectActionResultFiles(job.result || job);
      const failed = job.status === "failed";
      const target = actionFeedbackPrimaryTarget(summary.type || "", action);
      const compact = Boolean(job.compact_feedback || job.result?.compact_feedback);
      if (compact && !failed && job.status !== "running") {
        renderCompactActionFeedback(panel, summary, action);
        return;
      }
      panel.style.display = "";
      panel.className = `action-feedback ${failed ? "failed" : ""}`;
      panel.innerHTML = `
        <div class="action-feedback-head">
          <div>
            <div class="section-kicker">${failed ? "需要处理" : (job.status === "running" ? "处理中" : "刚刚完成")}</div>
            <h2>${esc(summary.title)}</h2>
            <div class="muted">${esc(summary.detail)}</div>
          </div>
          <span class="status ${failed ? "blocked" : (job.status === "running" ? "waiting" : "ready")}">${esc(summary.statusLabel)}</span>
        </div>
        ${renderActionJobState(job, summary)}
        ${renderActionReceiptChecklist(summary, files, job, target)}
        ${renderActionOutcomeCards(summary, files)}
        <div class="action-feedback-next">
          <div><strong>建议下一步</strong><div class="muted">${esc(summary.nextAction)}</div></div>
          ${target ? buttonWithHelp(target.label, target.onclick, "btn primary", target.help) : ""}
        </div>
        ${files.length ? `<div><strong>文件清单</strong><div class="muted">${esc(actionFeedbackFileListSummary(files))}</div><div class="action-feedback-files">${files.map(file => buttonWithHelp(file.label || "打开文件", `openPath(${JSON.stringify(file.path)})`, "btn small", "打开文件，不会修改项目状态。")).join("")}</div></div>` : ""}
      `;
    }
    function renderCompactActionFeedback(panel, summary, action) {
      panel.style.display = "";
      panel.className = "action-feedback compact";
      const label = summary.statusLabel || "已响应";
      const detail = summary.detail || "页面操作已完成，不会改变项目阶段。";
      const next = summary.nextAction || "查看页面变化后继续。";
      panel.innerHTML = `
        <div class="action-feedback-compact-line">
          <strong>${esc(summary.title || actionLabel(action, currentProjectDetail?.stage || "") || "操作已响应")}</strong>
          <span class="muted">${esc(detail)} ${esc(next)}</span>
          <span class="status ready">${esc(label)}</span>
        </div>
      `;
    }
    function showInstantFeedback(options={}) {
      const action = options.action || "ui_feedback";
      renderActionFeedback({
        status: options.status || "completed",
        action,
        compact_feedback: options.compactFeedback !== false,
        result: {
          status: "instant_feedback",
          compact_feedback: options.compactFeedback !== false,
          type: options.type || "instant_feedback",
          title: options.title || "操作已响应",
          status_label: options.statusLabel || "已响应",
          action_label: options.actionLabel || options.title || "页面操作",
          message: options.detail || "系统已经收到并执行这个页面操作。",
          next_action: options.nextAction || "查看页面变化后继续。",
          stage_label: options.stageLabel || currentProjectDetail?.stage_label || currentProjectDetail?.stage || "当前页面",
          files: options.files || []
        }
      }, {action});
      if (options.reveal) {
        document.getElementById("actionFeedbackPanel")?.scrollIntoView({behavior:"smooth", block:"start"});
      }
    }
    function uiActionFeedbackCopy(kind, options={}) {
      const label = options.label || options.actionLabel || "页面操作";
      const map = {
        navigation: {
          type: "ui_action_navigation",
          title: "已切换位置",
          statusLabel: "已响应",
          detail: `已定位到${label}。这是页面导航，不会推进项目流程。`,
          nextAction: "查看目标区域后继续操作。"
        },
        selection: {
          type: "ui_action_selection",
          title: "已选择项目",
          statusLabel: "已响应",
          detail: `已进入${label}。项目资料正在刷新。`,
          nextAction: "查看任务台和下一步建议。"
        },
        filter: {
          type: "ui_action_filter",
          title: "已更新筛选",
          statusLabel: "已响应",
          detail: `项目列表已按${label}更新。`,
          nextAction: "从列表选择项目，或清除筛选。"
        },
        prefill: {
          type: "ui_action_prefill",
          title: "已填入内容",
          statusLabel: "待提交",
          detail: `内容已填入${label}，还没有提交。`,
          nextAction: "确认内容后再发送或提交。"
        },
        open: {
          type: "ui_action_open",
          title: "已收到打开请求",
          statusLabel: "已接收",
          detail: `正在打开${label}。`,
          nextAction: "如果系统没有弹出窗口，请确认文件路径存在。"
        }
      };
      return map[kind] || {
        type: "ui_action_feedback",
        title: "操作已响应",
        statusLabel: "已响应",
        detail: `${label}已处理。`,
        nextAction: "查看页面变化后继续。"
      };
    }
    function showUiActionFeedback(kind, options={}) {
      const copy = uiActionFeedbackCopy(kind, options);
      showInstantFeedback({
        type: options.type || copy.type,
        status: options.status,
        title: options.title || copy.title,
        statusLabel: options.statusLabel || copy.statusLabel,
        actionLabel: options.actionLabel || options.label || copy.title,
        detail: options.detail || copy.detail,
        nextAction: options.nextAction || copy.nextAction,
        action: options.action || copy.type,
        files: options.files || [],
        compactFeedback: options.compactFeedback !== false,
        reveal: Boolean(options.reveal)
      });
    }
    function renderActionJobState(job={}, summary={}) {
      const state = job.status || "";
      const pending = Boolean(job.pending_submission || job.result?.status === "request_submitting");
      const started = Boolean(job.job_id || job.result?.status === "job_started");
      let label = "任务状态";
      let detail = "等待下一步操作。";
      if (state === "failed") {
        label = "任务失败";
        detail = "没有继续推进；请先处理失败原因。";
      } else if (job.result?.status === "instant_feedback") {
        label = "操作已响应";
        detail = "这是页面轻量操作，没有启动后台流程，也不会改变项目阶段。";
      } else if (state === "completed") {
        label = "任务完成";
        detail = "项目数据已更新，可以查看结果和建议下一步。";
      } else if (pending) {
        label = "请求已接收";
        detail = "正在创建后台任务，请不要重复点击。";
      } else if (started || state === "running") {
        label = "后台任务已创建";
        detail = "正在执行，完成后这里会自动更新。";
      }
      return `<div class="action-feedback-job-state"><strong>${esc(label)}</strong><span class="muted">${esc(detail)}</span></div>`;
    }
    function renderActionReceiptChecklist(summary, files, job={}, target=null) {
      const notice = actionFeedbackNotice(summary, files, job);
      return `
        <div class="action-feedback-receipt">
          <div class="action-feedback-receipt-cell">
            <div class="muted">刚刚做了什么</div>
            <strong>${esc(summary.actionLabel || summary.title || "流程动作")}</strong>
            <div class="muted">${esc(summary.detail || "")}</div>
          </div>
          <div class="action-feedback-receipt-cell">
            <div class="muted">生成了什么文件</div>
            <strong>${esc(actionFeedbackFileSummary(files))}</strong>
            <div class="muted">${esc(files && files.length ? "下方可以直接打开查看。" : "这一步没有检测到新的可打开文件。")}</div>
          </div>
          <div class="action-feedback-receipt-cell">
            <div class="muted">下一步去哪</div>
            <strong>${esc(summary.nextAction || "刷新项目数据后继续")}</strong>
            <div class="muted">${esc(target ? target.label : "查看下一步操作")}</div>
          </div>
          <div class="action-feedback-receipt-cell">
            <div class="muted">需要注意</div>
            <strong>${esc(notice.title)}</strong>
            <div class="muted">${esc(notice.detail)}</div>
          </div>
        </div>
        <div id="actionFeedbackNotice" class="action-feedback-notice">${esc(notice.detail)}</div>
      `;
    }
    function actionFeedbackNotice(summary, files, job={}) {
      if (job.status === "failed") {
        return {title: "先处理失败原因", detail: "不会自动继续，请按恢复建议处理后重试。"};
      }
      if (job.status === "running") {
        if (job.pending_submission || job.result?.status === "request_submitting") {
          return {title: "请求已接收", detail: "系统正在创建后台任务，请不要重复点击。"};
        }
        return {title: "等待完成", detail: "当前动作还在执行，完成前不要重复点击。"};
      }
      if (job.result?.status === "instant_feedback") {
        return {title: "轻量操作", detail: "这个按钮只做打开、刷新或定位，不会自动推进项目流程。"};
      }
      const type = String(summary.type || "");
      if (type.includes("suno")) {
        return {title: "留意外部网页状态", detail: "Suno 相关步骤可能需要确认浏览器、登录、下载或听审状态。"};
      }
      if (files && files.length) {
        return {title: "先核对新文件", detail: "打开生成文件确认内容，再继续下一步。"};
      }
      return {title: "确认页面已刷新", detail: "如阶段没有变化，先刷新项目数据再继续。"};
    }
    function renderActionOutcomeCards(summary, files) {
      return `
        <div class="action-feedback-outcomes">
          <div class="action-feedback-outcome"><div class="muted">刚刚处理</div><strong>${esc(summary.actionLabel || "流程动作")}</strong><div class="muted">${esc(summary.detail || "")}</div></div>
          <div class="action-feedback-outcome"><div class="muted">生成或更新</div><strong>${esc(actionFeedbackFileSummary(files))}</strong><div class="muted">${esc(files.length ? "可在下方直接打开查看。" : "没有检测到新的可打开文件。")}</div></div>
          <div class="action-feedback-outcome"><div class="muted">建议下一步</div><strong>${esc(summary.nextAction || "刷新项目数据后继续")}</strong><div class="muted">${esc(summary.stageLabel || "项目阶段已更新")}</div></div>
        </div>`;
    }
    function actionFeedbackFileSummary(files) {
      if (!files || !files.length) return "暂无可打开文件";
      if (files.length === 1) return "1 个文件可查看";
      return `${files.length} 个文件可查看`;
    }
    function actionFeedbackFileListSummary(files) {
      if (!files || !files.length) return "暂无可打开文件";
      const labels = [];
      for (const file of files) {
        const label = actionFeedbackFileLabel(file.label || "打开文件", file.path || "");
        if (label && !labels.includes(label)) labels.push(label);
      }
      const shown = labels.slice(0, 4).join("、");
      const extra = labels.length > 4 ? `等 ${labels.length} 类` : "";
      return `${files.length} 个文件：${shown || "可查看文件"}${extra}`;
    }
    function actionFeedbackPrimaryTarget(type, action) {
      if (String(type || "").startsWith("instant_")) return null;
      if (type === "lyrics_review_applied") return {label: "查看审核工作台", onclick: "scrollToReviewWorkspace()", help: "回到审核工作台查看最终歌词状态和下一步提示，不会自动执行流程。"};
      if (type === "lyrics_candidates_regenerated") return {label: "查看审核工作台", onclick: "scrollToReviewWorkspace()", help: "查看新一轮歌词候选和审核输入框，不会自动提交意见。"};
      if (type === "suno_generation_started" || type === "suno_prompt_revised_and_regeneration_started" || type === "suno_regeneration_started") {
        return {label: "查看出歌驾驶舱", onclick: "scrollToSunoRecovery()", help: "跳到 Suno 出歌驾驶舱查看浏览器、批次和音频状态，不会自动出歌。"};
      }
      if (type === "suno_final_selection_saved" || type === "learning_review_ready" || type === "learning_review_approved_and_archived" || type === "learning_review_rejected" || type === "learning_review_feedback_recorded") {
        return {label: "查看审核工作台", onclick: "scrollToReviewWorkspace()", help: "回到审核工作台查看复盘、学习样本或归档状态。"};
      }
      if (action === "review_feedback") return {label: "查看审核工作台", onclick: "scrollToReviewWorkspace()", help: "回到当前审核区查看处理后的项目状态。"};
      return {label: "查看下一步操作", onclick: "scrollToActionsPanel()", help: "跳到下一步操作区，不会自动点击任何流程按钮。"};
    }
    function summarizeActionResult(job, action) {
      const result = job.result || {};
      if (job.status === "running") {
        const submitting = job.pending_submission || result.status === "request_submitting";
        return {
          type: "running",
          title: submitting ? "已接收，正在提交后台任务" : "正在处理流程动作",
          statusLabel: submitting ? "已接收" : "运行中",
          actionLabel: actionLabel(action, currentProjectDetail?.stage || ""),
          stageLabel: currentProjectDetail?.stage_label || currentProjectDetail?.stage || "当前阶段",
          detail: submitting ? "系统已经收到你的操作，正在创建后台任务；请稍等，不需要重复点击。" : "系统正在执行，请稍等。完成后这里会显示生成文件和下一步建议。",
          nextAction: submitting ? "等待后台任务启动" : "等待当前动作完成"
        };
      }
      if (job.status === "failed") {
        return {
          type: "failed",
          title: "流程动作没有完成",
          statusLabel: "失败",
          actionLabel: actionLabel(action, currentProjectDetail?.stage || ""),
          stageLabel: currentProjectDetail?.stage_label || currentProjectDetail?.stage || "当前阶段",
          detail: job.error || "请查看页面上的恢复建议或调试日志。",
          nextAction: "按恢复建议处理后重试"
        };
      }
      if (result.status === "instant_feedback") {
        return {
          type: result.type || "instant_feedback",
          title: result.title || "操作已响应",
          statusLabel: result.status_label || "已响应",
          actionLabel: result.action_label || actionLabel(action, currentProjectDetail?.stage || ""),
          stageLabel: result.stage_label || currentProjectDetail?.stage_label || currentProjectDetail?.stage || "当前页面",
          detail: result.message || "系统已经收到并执行这个页面操作。",
          nextAction: result.next_action || "查看页面变化后继续。"
        };
      }
      const type = String(result.type || result.status || action || "");
      const next = actionFeedbackNextAction(type, result);
      return {
        type,
        title: actionFeedbackTitle(type, action),
        statusLabel: "完成",
        actionLabel: actionLabel(action, currentProjectDetail?.stage || ""),
        stageLabel: result.stage || currentProjectDetail?.stage_label || currentProjectDetail?.stage || "已更新",
        detail: result.reply_text || result.message || result.status || "动作已完成，页面数据已刷新。",
        nextAction: next
      };
    }
    function actionFeedbackTitle(type, action) {
      const map = {
        lyrics_review_applied: "最终歌词已生成",
        lyrics_candidates_regenerated: "歌词候选已重新生成",
        suno_generation_started: "Suno 出歌任务已创建",
        suno_prompt_revised_and_regeneration_started: "Suno 提示词已调整并开始重生成",
        suno_regeneration_started: "音频重生成任务已创建",
        suno_final_selection_saved: "最终成品选择已保存",
        learning_review_approved_and_archived: "学习样本已通过并归档",
        learning_review_rejected: "已确认不加入学习样本",
        learning_review_feedback_recorded: "学习样本反馈已记录",
        learning_review_ready: "学习样本审核已创建",
        archived: "项目已归档"
      };
      return map[type] || `${actionLabel(action, currentProjectDetail?.stage || "")}已完成`;
    }
    function actionFeedbackNextAction(type, result) {
      if (type === "lyrics_review_applied") return "继续生成 Suno 制作包";
      if (type === "lyrics_candidates_regenerated") return "查看新的歌词审核文档并重新审核";
      if (type === "suno_generation_started") return "按 Suno 出歌驾驶舱继续执行或导入生成结果";
      if (type === "suno_prompt_revised_and_regeneration_started" || type === "suno_regeneration_started") return "等待新一轮音频生成后进入听审";
      if (type === "suno_final_selection_saved") return "保存复盘，或提交学习样本审核";
      if (type === "learning_review_approved_and_archived") return "查看制作人学习画像，或开始新项目";
      if (type === "learning_review_rejected") return "项目保留定稿资料，不写入学习记忆";
      if (type === "learning_review_feedback_recorded") return "按反馈调整复盘后重新提交审核";
      if (type === "learning_review_ready") return "在 App 或飞书里审核是否加入学习样本";
      if (type === "archived") return "项目已保存到制作人资料库，可开始新项目";
      return "刷新项目数据后继续下一步";
    }
    function collectActionResultFiles(value) {
      const files = [];
      const seen = new Set();
      function add(label, path) {
        const clean = String(path || "").trim();
        if (!clean || seen.has(clean)) return;
        seen.add(clean);
        files.push({label: actionFeedbackFileLabel(label, clean), path: clean});
      }
      function walk(item, label="打开文件") {
        if (!item) return;
        if (typeof item === "string") {
          if (/[\\\/]/.test(item) && /\.(docx|md|json|mp3|wav|m4a|flac|txt|csv)$/i.test(item)) add(label, item);
          return;
        }
        if (Array.isArray(item)) return item.forEach(entry => walk(entry, label));
        if (typeof item === "object") {
          for (const [key, entry] of Object.entries(item)) {
            const fileLabel = key.includes("doc") ? "打开文档" : (key.includes("audio") || key.includes("mp3") || key.includes("path") ? "打开文件" : "打开文件");
            if (["docx", "doc", "path", "file", "report", "review_path", "final_path", "profile_path", "archive_path", "task_file"].some(marker => key.toLowerCase().includes(marker))) {
              walk(entry, fileLabel);
            } else if (typeof entry === "object") {
              walk(entry, label);
            }
          }
        }
      }
      walk(value);
      return files.slice(0, 6);
    }
    function actionFeedbackFileLabel(label, path) {
      const fallback = label && label !== "打开文件" ? label : "打开文件";
      const name = String(path || "").split(/[\\\/]/).pop().toLowerCase();
      if (name === "browser_task.json") return "打开出歌任务";
      if (name === "suno_browser_automation_plan.json") return "打开自动化计划";
      if (name === "suno_results_browser_auto.json" || name === "suno_results.json") return "打开生成结果";
      if (name === "suno_selection_report.docx") return "打开听审报告";
      if (name === "suno_prompt_package.docx") return "打开制作包";
      if (name === "lyrics_candidates.docx") return "打开歌词审核稿";
      if (name === "final_lyrics.docx") return "打开最终歌词";
      if (name === "strategy.docx") return "打开创作方案";
      if (name === "learning_sample_review.docx") return "打开学习样本审核";
      if (name === "producer_style_profile.md" || name === "learning_profile.md") return "打开制作人画像";
      if (/\.(mp3|wav|m4a|flac)$/i.test(name)) return "打开音频";
      if (/\.docx$/i.test(name)) return fallback === "打开文件" ? "打开文档" : fallback;
      return fallback;
    }
    function renderArtifacts(items) {
      if (!items.length) return "<div class='muted'>暂无产物</div>";
      const groups = [];
      for (const item of items) {
        const key = item.group || item.type || "其它文件";
        let group = groups.find(entry => entry.key === key);
        if (!group) {
          group = {key, purpose: item.purpose || "项目过程产物", items: []};
          groups.push(group);
        }
        group.items.push(item);
      }
      return `<div class="artifact-groups">${groups.map(group => `
        <div class="artifact-group">
          <div class="artifact-group-head">
            <div>
              <div class="artifact-group-title">${esc(group.key)}</div>
              <div class="muted">${esc(group.purpose || "")}</div>
            </div>
            <span class="status idle">${group.items.length} 个</span>
          </div>
          ${group.items.slice(0, 6).map(item => `
            <div class="artifact-row">
              <div>
                <div class="artifact-name">${esc(item.name || "")}</div>
                <div class="path">${esc(item.path || "")}</div>
              </div>
              ${buttonWithHelp(artifactButtonLabel(item, group.key), `openPath(${JSON.stringify(item.path || "")})`, "btn small", openPathHelpText(item, group.key))}
            </div>
          `).join("")}
          ${group.items.length > 6 ? `<div class="muted" style="padding:8px 10px">还有 ${group.items.length - 6} 个文件，可打开项目文件夹查看。</div>` : ""}
        </div>
      `).join("")}</div>`;
    }
    function renderArtifactLayers(layers=[], fallbackGroups=[], fallbackItems=[]) {
      if (!layers.length) return renderArtifactCabinet(fallbackGroups || [], fallbackItems || []);
      const allGroups = fallbackGroups && fallbackGroups.length
        ? fallbackGroups
        : layers.flatMap(layer => layer.groups || []);
      const total = allGroups.reduce((sum, group) => sum + Number(group.count || (group.items || []).length || 0), 0);
      return `
        <div class="artifact-cabinet">
          ${renderArtifactOverview(allGroups, total)}
          <div class="artifact-cabinet-summary">项目文件按使用场景分层：先看当前阶段相关内容；需要追溯时展开全部历史；排障时再看调试与自动化数据。</div>
          <div class="artifact-layer-stack">
            ${layers.map(layer => renderArtifactLayer(layer)).join("")}
          </div>
          <div class="muted">当前共 ${total} 个已识别产物；更多原始文件可在项目文件夹中查看。</div>
        </div>
      `;
    }
    function renderArtifactLayer(layer={}) {
      const key = layer.key || "history";
      const groups = layer.groups || [];
      const count = groups.reduce((sum, group) => sum + Number(group.count || (group.items || []).length || 0), 0);
      const open = key === "current" ? " open" : "";
      const empty = layer.empty_text || "这一层暂时没有可显示的文件。";
      const label = layer.label || artifactLayerFallbackLabel(key);
      return `
        <details class="artifact-layer artifact-layer-${esc(key)}"${open}>
          <summary>
            <div>
              <div class="artifact-layer-title">${esc(label)}</div>
              <div class="artifact-layer-hint">${esc(layer.hint || "")}</div>
            </div>
            <span class="status ${count ? "ready" : "idle"}">${count ? `${count} 个` : "暂无"}</span>
          </summary>
          <div class="artifact-layer-body">
            ${groups.length ? groups.map(group => renderArtifactCabinetGroup(group, key)).join("") : `<div class="artifact-empty">${esc(empty)}</div>`}
          </div>
        </details>
      `;
    }
    function artifactLayerFallbackLabel(key) {
      return {
        current: "当前阶段相关",
        history: "全部历史产物",
        debug: "调试与自动化数据"
      }[key] || "项目产物";
    }
    function renderArtifactCabinet(groups, fallbackItems=[]) {
      if (!groups.length) return renderArtifacts(fallbackItems || []);
      const total = groups.reduce((sum, group) => sum + Number(group.count || (group.items || []).length || 0), 0);
      return `
        <div class="artifact-cabinet">
          ${renderArtifactOverview(groups, total)}
          <div class="artifact-cabinet-summary">按制作用途整理项目产物：创作文本、Suno 制作、音频听审、定稿归档和复盘学习。文件仍保存在项目文件夹里，这里只是更好找。</div>
          <div class="artifact-groups">
            ${groups.map(group => renderArtifactCabinetGroup(group, "history")).join("")}
          </div>
          <div class="muted">当前共 ${total} 个已识别产物；更多原始文件可在项目文件夹中查看。</div>
        </div>
      `;
    }
    function renderArtifactOverview(groups, total) {
      const flat = [];
      (groups || []).forEach(group => (group.items || []).forEach(item => flat.push({...item, group_label: group.label || group.key || "产物"})));
      const latest = flat[0] || {};
      const latestPath = latest.path || "";
      const latestLabel = latest.name || latest.label || latest.group_label || "暂无最新产物";
      const readyGroups = (groups || []).filter(group => Number(group.count || (group.items || []).length || 0) > 0).length;
      return `
        <div class="artifact-overview-strip">
          <div class="artifact-latest-card">
            <div class="muted">最近产物</div>
            <strong>${esc(latestLabel)}</strong>
            ${latestPath ? `<div class="path">${esc(latestPath)}</div>${buttonWithHelp(artifactButtonLabel(latest, latest.group_label), `openPath(${JSON.stringify(latestPath)})`, "btn small", openPathHelpText(latest, latest.group_label))}` : `<div class="muted">选择项目后显示最近文件。</div>`}
          </div>
          <div class="artifact-latest-card">
            <div class="muted">产物分组</div>
            <strong>${readyGroups} 组可查看</strong>
            <div class="muted">共 ${Number(total || 0)} 个文件或文件夹。</div>
          </div>
          <div class="artifact-latest-card">
            <div class="muted">查看方式</div>
            <strong>按用途找文件</strong>
            <div class="muted">文案、Suno、音频、定稿和复盘分开查看。</div>
          </div>
        </div>
      `;
    }
    function artifactGroupVisibleLimit(layerKey) {
      if (layerKey === "current") return 8;
      if (layerKey === "debug") return 3;
      return 4;
    }
    function artifactGroupMoreNote(hiddenCount, layerKey) {
      if (hiddenCount <= 0) return "";
      const hint = layerKey === "debug"
        ? "较少使用的排障数据已收起，需要时可打开项目文件夹查看完整目录。"
        : "较早历史文件已收起，需要追溯时可打开项目文件夹查看完整目录。";
      return `<div class="artifact-more-note">已收起 ${hiddenCount} 个文件。${esc(hint)}</div>`;
    }
    function renderArtifactCabinetGroup(group, layerKey="history") {
      const items = group.items || [];
      const firstPath = items.length ? (items[0].path || "") : "";
      const visibleLimit = artifactGroupVisibleLimit(layerKey);
      const visibleItems = items.slice(0, visibleLimit);
      const hiddenCount = Math.max(0, items.length - visibleItems.length);
      return `
        <div class="artifact-group">
          <div class="artifact-group-head">
            <div>
              <div class="artifact-group-title">${esc(group.label || group.key || "其它文件")}</div>
              <div class="muted artifact-purpose">${esc(group.purpose || "")}</div>
            </div>
            <div class="artifact-action">
              <span class="status ${items.length ? "ready" : "idle"}">${Number(group.count || items.length || 0)} 个</span>
              ${firstPath ? buttonWithHelp(group.primary_action || artifactButtonLabel(items[0] || {path: firstPath}, group.label || group.key), `openPath(${JSON.stringify(firstPath)})`, "btn small", openPathHelpText(items[0] || {path: firstPath}, group.label || group.key)) : ""}
            </div>
          </div>
          ${visibleItems.length ? visibleItems.map(item => `
            <div class="artifact-row">
              <div>
                <div class="artifact-name">${esc(item.name || "")}</div>
                <div class="path">${esc(item.path || "")}</div>
              </div>
              ${buttonWithHelp(artifactButtonLabel(item, group.key), `openPath(${JSON.stringify(item.path || "")})`, "btn small", openPathHelpText(item, group.key))}
            </div>
          `).join("") : `<div class="artifact-empty">${esc(group.empty_text || "暂无文件。")}</div>`}
          ${artifactGroupMoreNote(hiddenCount, layerKey)}
        </div>
      `;
    }
    function renderProjectTimeline(timeline) {
      const items = timeline.items || [];
      if (!items.length) return renderTimelineEmptyState();
      const modelSources = timeline.model_sources || [];
      const filtered = filterTimelineItems(items);
      const visibleLimit = 8;
      const visibleItems = timelineExpanded ? filtered : filtered.slice(-visibleLimit);
      const hiddenCount = Math.max(0, filtered.length - visibleItems.length);
      return `
        <div class="timeline-summary">
          <div class="library-stat"><div class="muted">流程动作</div><strong>${items.length}</strong></div>
          <div class="library-stat"><div class="muted">决策点</div><strong>${Number(timeline.decision_count || 0)}</strong></div>
          <div class="library-stat"><div class="muted">使用模型</div><strong style="font-size:13px">${esc(modelSources.length ? modelSources.join(" / ") : "暂无")}</strong></div>
        </div>
        ${renderTimelineDecisionSnapshot(timeline, items)}
        ${renderTimelineAuditSummary(timeline.audit_summary || {})}
        ${renderTimelineFilters(timeline.filters || [])}
        ${renderDecisionHighlights(timeline.decision_highlights || [])}
        ${filtered.length ? `
          <div class="timeline">
            ${visibleItems.slice().reverse().map(item => renderTimelineItem(item)).join("")}
          </div>
          ${renderTimelineExpandRow(filtered.length, hiddenCount)}
        ` : `<div class="muted">当前筛选下暂无记录。</div>`}
      `;
    }
    function renderTimelineEmptyState() {
      return `
        <div class="timeline-empty-state">
          <strong>还没有可展示的关键记录。</strong>
          <div class="muted">后续执行流程动作后会自动写入这里；历史项目也会尽量从项目状态里补齐关键节点。</div>
          <div class="timeline-empty-list">
            <span>make_strategy 生成方案</span>
            <span>polish_lyrics 歌词审核</span>
            <span>make_suno_prompt 制作包</span>
            <span>generate_suno 出歌任务</span>
            <span>rank_suno 听审材料</span>
            <span>suno_final_selection_saved 定稿</span>
          </div>
        </div>
      `;
    }
    function renderTimelineDecisionSnapshot(timeline, items) {
      const latest = (items || []).slice(-1)[0] || {};
      const finalDecision = timeline.final_decision || {};
      const highlights = timeline.decision_highlights || [];
      const latestDecision = highlights.length ? highlights[highlights.length - 1] : finalDecision;
      const latestReviewTarget = latest.review_target || "";
      const latestDecisionTarget = latestDecision.review_target || finalDecision.review_target || "";
      return `
        <div class="timeline-decision-snapshot">
          <div class="timeline-latest-card">
            <div class="muted">最新记录</div>
            <strong>${esc(latest.title || latest.event || "暂无记录")}</strong>
            <div class="muted">${esc(formatTimelineTime(latest.time || ""))}${latest.channel_label ? ` · ${esc(latest.channel_label)}` : ""}</div>
            ${latestReviewTarget ? buttonWithHelp(reviewTargetButtonLabel(latestReviewTarget, "定位相关审核"), `timelineJumpToReviewTarget(${JSON.stringify(latestReviewTarget)})`, "btn small", "跳到这条记录对应的审核区，只定位页面，不会提交意见。") : ""}
          </div>
          <div class="timeline-latest-card">
            <div class="muted">最新决策</div>
            <strong>${esc(latestDecision.decision || finalDecision.summary || finalDecision.title || "暂无关键决策")}</strong>
            <div class="muted">${esc(latestDecision.impact || finalDecision.impact || "有关键决策时会显示影响。")}</div>
            ${latestDecisionTarget ? buttonWithHelp("查看决策位置", `timelineJumpToReviewTarget(${JSON.stringify(latestDecisionTarget)})`, "btn small", "跳到相关审核区，只定位页面，不会推进流程。") : ""}
          </div>
        </div>
      `;
    }
    function filterTimelineItems(items) {
      if (timelineFilter === "all") return items;
      return (items || []).filter(item => (item.filter_tags || []).includes(timelineFilter));
    }
    function renderTimelineFilters(filters) {
      const rows = (filters || []).filter(item => item.key && (item.key === "all" || Number(item.count || 0) > 0));
      if (!rows.length) return "";
      return `
        <div class="timeline-filter-bar">
          <div class="timeline-filter-list">
            <span class="muted">只看</span>
            ${rows.map(item => `
              <button class="timeline-filter-chip ${timelineFilter === item.key ? "active" : ""}" onclick="setTimelineFilter(${JSON.stringify(item.key)})" title="${esc(item.hint || "")}">
                ${esc(item.label || item.key)} ${Number(item.count || 0)}
              </button>
            `).join("")}
          </div>
          <span class="muted">筛选只影响当前页面查看，不改变项目状态。</span>
        </div>
      `;
    }
    function renderTimelineExpandRow(total, hiddenCount) {
      if (total <= 8 && !timelineExpanded) return "";
      return `
        <div class="timeline-expand-row">
          <span class="muted">${timelineExpanded ? `已显示全部 ${total} 条记录` : `已收起较早的 ${hiddenCount} 条记录`}</span>
          <button class="btn small" onclick="toggleTimelineExpanded()">${timelineExpanded ? "收起时间线" : "展开全部"}</button>
        </div>
      `;
    }
    function setTimelineFilter(key) {
      timelineFilter = key || "all";
      timelineExpanded = false;
      if (currentProjectDetail) {
        document.getElementById("timeline").innerHTML = renderProjectTimeline(currentProjectDetail.timeline || {});
      }
    }
    function toggleTimelineExpanded() {
      timelineExpanded = !timelineExpanded;
      if (currentProjectDetail) {
        document.getElementById("timeline").innerHTML = renderProjectTimeline(currentProjectDetail.timeline || {});
      }
    }
    function renderTimelineAuditSummary(audit) {
      const channels = audit.channels || [];
      if (!channels.length && !Number(audit.app_review_count || 0) && !Number(audit.feishu_review_count || 0) && !Number(audit.learning_decision_count || 0)) return "";
      return `
        <div class="timeline-audit">
          <div class="timeline-audit-item">
            <div class="muted">来源渠道</div>
            <strong>${esc(channels.length ? channels.join(" / ") : "暂无")}</strong>
          </div>
          <div class="timeline-audit-item">
            <div class="muted">App 内审核</div>
            <strong>${Number(audit.app_review_count || 0)} 次</strong>
          </div>
          <div class="timeline-audit-item">
            <div class="muted">飞书移动端</div>
            <strong>${Number(audit.feishu_review_count || 0)} 次</strong>
          </div>
          <div class="timeline-audit-item">
            <div class="muted">学习样本决策</div>
            <strong>${Number(audit.learning_decision_count || 0)} 个</strong>
          </div>
          ${audit.summary ? `<div class="timeline-audit-item"><div class="muted">追溯摘要</div><strong>${esc(audit.summary)}</strong></div>` : ""}
        </div>
      `;
    }
    function renderTaskFocusCard(focus) {
      if (!focus) {
        return `
          <div class="task-card primary task-focus-card">
            <div class="task-label">今天先处理</div>
            <div class="task-title">新建或选择项目</div>
            <div class="task-note">左侧新建或选择一个项目，开始创作流程。</div>
            <div class="task-focus-meta">
              <div class="task-focus-meta-item"><span class="muted">优先原因</span><strong>还没有工作台焦点</strong></div>
              <div class="task-focus-meta-item"><span class="muted">建议下一步</span><strong>创建第一个正式项目</strong></div>
            </div>
            <div class="actions"><button class="btn small primary" onclick="document.getElementById('newName')?.focus()">新建项目</button></div>
          </div>`;
      }
      const task = focus.task_focus || {};
      const nextSummary = focus.next_action_summary || {};
      const name = esc(focus.display_name || focus.project_name || focus.name || "当前项目");
      const stage = esc(focus.stage_label || focus.stage || "刚创建");
      const kind = esc(focus.project_kind || "正式项目");
      const progress = esc(focus.progress_label || focus.bucket_label || focus.priority_label || "进行中");
      const priority_reason = task.priority_reason || focus.bucket_hint || projectNextStepText(focus);
      const actionLabel = task.action_label || nextSummary.action_label || "进入项目";
      const actionTarget = task.action_target || nextSummary.target || "project";
      const action = task.action || nextSummary.action || "";
      const taskHint = task.reason || nextSummary.task_hint || projectNextStepText(focus);
      return `
        <div class="task-card primary task-focus-card">
          <div class="task-focus-head">
            <div>
              <div class="task-label">今天先处理</div>
              <div class="task-title">${name}</div>
              <div class="task-project-meta"><span>${kind}</span><span>${stage}</span><span>${progress}</span></div>
            </div>
            <span class="status ${esc(focus.status_tone || "ready")}">${progress}</span>
          </div>
          <div class="task-next-panel">
            <span class="project-action-label">${esc(task.headline || "继续推进")}</span>
            <strong>${esc(taskHint)}</strong>
          </div>
          <div class="task-focus-meta">
            <div class="task-focus-meta-item"><span class="muted">优先原因</span><strong>${esc(priority_reason)}</strong></div>
            <div class="task-focus-meta-item"><span class="muted">处理结果</span><strong>完成后会刷新项目阶段和相关工作区。</strong></div>
          </div>
          <div class="actions">
            <button class="btn small primary" onclick='openTaskFocus(${JSON.stringify(focus.name || currentProject)}, ${JSON.stringify(actionTarget)}, ${JSON.stringify(action)})'>${esc(actionLabel)}</button>
            <button class="btn small" onclick='selectProjectWithFeedback(${JSON.stringify(focus.name || currentProject)})'>查看项目</button>
          </div>
        </div>`;
    }
    function isTaskProjectAction(target, action) {
      const cleanTarget = String(target || "");
      const cleanAction = String(action || "");
      if (!cleanAction || cleanAction === "open_project") return false;
      return cleanTarget === "project_action" || cleanTarget === "actions";
    }
    async function openTaskFocus(name, target, action="") {
      if (isTaskProjectAction(target, action)) {
        return runActionForProject(name || currentProject, action);
      }
      await selectProject(name);
      focusHomeTarget(target);
    }
    function renderModuleEmptyLine(text, actionLabel="", onclick="", help="") {
      return `<div class="module-empty-line"><strong>${esc(text || "当前暂无需要处理的内容。")}</strong>${actionLabel && onclick ? `<div class="actions">${buttonWithHelp(actionLabel, onclick, "btn small primary", help || "只定位到对应区域，不会自动执行流程。")}</div>` : ""}</div>`;
    }
    function renderDecisionHighlights(items) {
      const rows = (items || []).filter(Boolean);
      if (!rows.length) return "";
      return `
        <h3>关键决策</h3>
        <div class="decision-summary-grid">
          ${rows.map(item => `
            <div class="decision-summary-card">
              <div class="decision-summary-head">
                <strong>${esc(item.label || "决策")}</strong>
                <span class="status ${esc(item.tone || "ready")}">${esc(formatTimelineTime(item.time || ""))}</span>
              </div>
              <div>${esc(item.decision || "")}</div>
              ${item.impact ? `<div class="decision-impact"><span>决策影响</span>${esc(item.impact)}</div>` : ""}
              ${item.next_action ? `<div class="decision-next"><span>下一步</span>${esc(item.next_action)}</div>` : ""}
            </div>
          `).join("")}
        </div>
      `;
    }
    function renderTimelineItem(item) {
      const decisions = item.decisions || [];
      const files = item.files || [];
      const summary = item.decision_summary || {};
      const reviewTarget = item.review_target || "";
      const primaryMeta = timelinePrimaryMeta(item);
      return `
        <article class="timeline-item timeline-item-shell">
          <div class="timeline-dot"></div>
          <div class="timeline-main">
            <div class="timeline-head">
              <div>
                <div class="timeline-title">${esc(item.title || item.event || "")}</div>
                <div class="timeline-primary-meta">
                  ${primaryMeta.map(text => `<span>${esc(text)}</span>`).join("")}
                </div>
              </div>
              <span class="status ${esc(item.tone || "idle")}">${esc(timelineToneLabel(item.category || item.event || ""))}</span>
            </div>
            ${item.summary ? `<div class="timeline-summary-text">${esc(item.summary || "")}</div>` : ""}
            ${summary.impact ? `<div class="timeline-decision"><strong>决策影响：</strong>${esc(summary.impact)}</div>` : ""}
            ${item.learning_effect ? `<div class="timeline-decision"><strong>学习影响：</strong>${esc(item.learning_effect)}</div>` : ""}
            ${decisions.length ? `<div class="timeline-decisions">${decisions.map(text => `<div class="timeline-decision">${esc(text)}</div>`).join("")}</div>` : ""}
            ${files.length ? `<div class="timeline-files">${files.map(file => buttonWithHelp(artifactButtonLabel(file, file.label || ""), `openPath(${JSON.stringify(file.path || "")})`, "btn small", openPathHelpText(file, file.label || ""))).join("")}</div>` : ""}
            ${reviewTarget ? `<div class="timeline-review-link">${buttonWithHelp(reviewTargetButtonLabel(reviewTarget, "查看对应审核区"), `timelineJumpToReviewTarget(${JSON.stringify(reviewTarget)})`, "btn small", `跳到${item.review_target_label || "对应审核区"}，只定位页面，不会提交任何审核意见。`)}</div>` : ""}
            ${renderTimelineItemDetails(item)}
          </div>
        </article>
      `;
    }
    function timelinePrimaryMeta(item) {
      const rows = [formatTimelineTime(item.time || "")];
      if (item.channel_label) rows.push(item.channel_label);
      if (item.stage) rows.push(item.stage);
      return rows;
    }
    function renderTimelineItemDetails(item) {
      const details = [
        ["记录类型", timelineToneLabel(item.category || item.event || "")],
        ["使用模型", item.model || ""],
        ["阶段", item.stage || ""],
        ["来源渠道", item.channel_label || ""],
        ["决策类型", item.decision_kind || ""],
        ["事件键", item.event || item.category || ""]
      ].filter(([, value]) => String(value || "").trim());
      if (!details.length) return "";
      return `
        <details class="timeline-detail-drawer">
          <summary>查看记录细节</summary>
          <div class="timeline-detail-grid">
            ${details.map(([label, value]) => `
              <div class="timeline-detail-cell"><span>${esc(label)}</span><strong>${esc(value)}</strong></div>
            `).join("")}
          </div>
        </details>
      `;
    }
    function reviewTargetButtonLabel(target, fallback="查看对应审核区") {
      return {
        lyrics: "定位歌词审核",
        suno_prompt: "定位制作包审核",
        audio: "定位听审工作台",
        learning: "定位学习样本审核",
        final: "定位定稿审核",
        review: "定位审核决策区"
      }[target] || fallback;
    }
    function timelineJumpToReviewTarget(target) {
      focusReviewTarget(target);
    }
    function formatTimelineTime(value) {
      const text = String(value || "");
      if (!text) return "未记录时间";
      return text.replace("T", " ").slice(0, 19);
    }
    function timelineToneLabel(category) {
      return {
        model: "模型生成",
        decision: "决策",
        suno: "Suno",
        review: "审核",
        archive: "归档",
        blocked: "需处理",
        created: "创建"
      }[category] || "记录";
    }
    function renderQuickReview(detail) {
      const actions = detail.recommended_actions || [];
      const stage = detail.stage || "";
      const box = document.getElementById("quickReview");
      if (!actions.includes("review_feedback")) {
        box.innerHTML = "";
        return;
      }
      box.innerHTML = `<div class="review-note">当前阶段需要制作人审核，请优先使用上方“审核工作台”。</div>`;
    }
    function reviewPlaceholder(stage) {
      if (stage === "suno_ranked") return "例如：选取01作为最终结果保存 / 重新生成音频 / 调整提示词：副歌更炸，并重新生成音频";
      if (stage === "suno_prompt_ready") return "例如：通过 / 修改意见：加入高品质音频、加强副歌爆点";
      if (stage === "lyrics_review_ready") return "例如：通过 / 选择V1 / 修改意见：副歌更口语，主歌减少设定解释";
      if (stage === "learning_review_ready") return "例如：通过，加入学习样本 / 不加入学习 / 修改意见：这次是流程测试，不代表长期偏好";
      return "请输入审核意见";
    }
    function fillQuickReview(text) {
      const input = document.getElementById("quickReviewText");
      if (input) input.value = text;
    }
    function reviewTemplateText(item) {
      if (!item) return "";
      return typeof item === "string" ? item : (item.text || item.label || "");
    }
    function renderReviewTemplateButtons(stage, targetId) {
      const templates = reviewTemplates[stage] || [];
      if (!templates.length) return "";
      return `<div class="template-row">${templates.map((item, index) => {
        const text = reviewTemplateText(item);
        const id = typeof item === "string" ? `${stage}_${index}` : (item.id || `${stage}_${index}`);
        const label = typeof item === "string" ? item : (item.label || text);
        const hint = typeof item === "string" ? "" : (item.hint || "");
        return `<button class="chip review-template-chip" data-template-id="${esc(id)}" onclick='fillTemplate(${JSON.stringify(targetId)}, ${JSON.stringify(text)})'><strong>${esc(label)}</strong>${hint ? `<span>${esc(hint)}</span>` : ""}</button>`;
      }).join("")}</div>`;
    }
    function renderTemplateButtons(stage, targetId) {
      return renderReviewTemplateButtons(stage, targetId);
    }
    function fillTemplate(targetId, text) {
      const input = document.getElementById(targetId);
      if (input) {
        input.value = text;
        input.focus();
      }
      if (targetId === "reviewWorkbenchText") {
        const action = reviewSubmitActionLabel({reviewText: text}, text);
        setReviewSubmitStatus(
          "reviewDecisionStatus",
          `已填入：${action}。还没有正式提交，请确认审核意见后点击“提交听审意见”。`,
          false,
          "waiting"
        );
      }
      showUiActionFeedback("prefill", {
        action: "review_template_prefill",
        actionLabel: "填入审核意见",
        label: targetId === "reviewWorkbenchText" ? "审核决策区" : "输入框",
        detail: "已把模板内容填入输入框，还没有正式提交或推进流程。",
        nextAction: "检查文字无误后，再点击对应提交按钮。"
      });
    }
    function submitQuickReview() {
      const input = document.getElementById("quickReviewText");
      const text = (input && input.value || "").trim();
      if (!text) return alert("请先输入审核意见");
      runActionPayload("review_feedback", {text});
    }
    function submitWorkbenchReview() {
      submitReviewFrom("reviewWorkbenchText");
    }
    function reviewStageLabel(stage) {
      return {
        lyrics_review_ready: "歌词审核",
        suno_prompt_ready: "Suno 制作包审核",
        suno_ranked: "音频听审与定稿",
        learning_review_ready: "学习样本审核"
      }[stage] || "审核意见";
    }
    function renderReviewDecisionComposer(stage, pendingReviews) {
      if (!["lyrics_review_ready", "suno_prompt_ready", "suno_ranked", "learning_review_ready"].includes(stage)) return "";
      const countText = pendingReviews.length ? `${pendingReviews.length} 项待处理` : "等待制作人确认";
      const primaryLabel = stage === "suno_prompt_ready" ? "确认通过并进入出歌" : (stage === "lyrics_review_ready" ? "确认通过" : (stage === "learning_review_ready" ? "通过并加入学习" : "提交听审意见"));
      const passText = stage === "suno_ranked" ? "" : (stage === "learning_review_ready" ? "通过，加入学习样本" : "通过");
      const redoText = stage === "lyrics_review_ready" ? "重新生成歌词" : (stage === "suno_prompt_ready" ? "调整提示词并重新生成音频" : (stage === "learning_review_ready" ? "不加入学习" : "重新生成音频"));
      return `
        <div id="reviewDecisionComposer" class="review-command">
          <div class="review-command-head">
            <div>
              <h3>审核决策区</h3>
              <div class="muted">当前处理：${esc(reviewStageLabel(stage))}。这里是主要输入口，下面的歌词、制作包和音频区域用于查看材料。</div>
            </div>
            <span class="status waiting">${esc(countText)}</span>
          </div>
          <div class="field compact">
            <label>审核意见</label>
            <textarea id="reviewWorkbenchText" placeholder="${esc(reviewPlaceholder(stage))}"></textarea>
          </div>
          ${renderTemplateButtons(stage, "reviewWorkbenchText")}
          <div class="actions">
            ${passText ? buttonWithHelp(primaryLabel, `submitReviewText(${JSON.stringify(passText)})`, "btn primary", actionHelp("review_feedback", stage)) : buttonWithHelp(primaryLabel, "submitWorkbenchReview()", "btn primary", actionHelp("review_feedback", stage))}
            ${buttonWithHelp("提交填写的意见", "submitWorkbenchReview()", "btn", "提交上方文本框里的审核意见，系统会根据当前阶段识别通过、修改、重生成或最终选择。")}
            ${buttonWithHelp("先让助手整理", "sendReviewTextToAssistant('reviewWorkbenchText')", "btn", "把上方意见发到制作人对话区，助手先归纳成可执行审核草稿，再由你确认提交。")}
            ${buttonWithHelp(redoText, `submitReviewText(${JSON.stringify(redoText)})`, "btn danger", stage === "learning_review_ready" ? "确认本项目不进入制作人学习记忆，只保留项目资料。" : "当前材料不满意时使用。系统会保留旧结果，并按流程进入对应的重生成环节。")}
          </div>
          <div id="reviewDecisionStatus" class="review-submit-status" role="status" aria-live="polite"></div>
        </div>
      `;
    }
    function renderFinalReviewBox(detail) {
      const box = document.getElementById("quickReview");
      const panel = document.getElementById("finalizationPanel");
      if (!box) return;
      if ((detail.stage || "") !== "suno_final_approved") {
        if (panel) panel.style.display = "";
        const status = document.getElementById("finalizationStatus");
        if (status) {
          status.className = "status idle";
          status.textContent = "未进入定稿";
        }
        box.innerHTML = renderModuleEmptyLine("当前还未进入定稿；完成听审并选择最终音频后，这里会出现复盘、学习样本审核和归档入口。", "去审核中心听审", "focusReviewTarget('audio')", "切到审核中心的听审区域；如果还没有音频候选，会只显示当前审核状态。");
        return;
      }
      if (panel) panel.style.display = "";
      const status = document.getElementById("finalizationStatus");
      if (status) {
        status.className = "status ready";
        status.textContent = detail.archived ? "已归档" : "可复盘/归档";
      }
      const finalReview = (detail.state && detail.state.final_review && detail.state.final_review.structured) || {};
      const ratings = finalReview.ratings || {};
      const fieldValue = (key) => esc(finalReview[key] || "");
      box.innerHTML = `
        <div id="reviewBlockFinal" class="review-block">
        ${renderFinalSelectionSummary(detail)}
        ${renderFinalDecisionChoices(detail)}
        ${renderFinalAudioLibrary(detail)}
        <div class="field">
          <label>项目结果评分</label>
          <div class="rating-grid">
            ${renderRatingInput("overall", "整体满意度", ratings.overall)}
            ${renderRatingInput("lyrics", "歌词满意度", ratings.lyrics)}
            ${renderRatingInput("melody", "旋律满意度", ratings.melody)}
            ${renderRatingInput("arrangement", "编曲满意度", ratings.arrangement)}
            ${renderRatingInput("vocal", "人声满意度", ratings.vocal)}
            ${renderRatingInput("suno_prompt", "提示词有效性", ratings.suno_prompt)}
          </div>
        </div>
        <div class="review-structure-grid">
          <div class="field compact">
            <label>最终选择原因</label>
            <textarea id="finalChoiceReason" placeholder="为什么选这首？旋律、情绪、人声、混音或商业适配点">${fieldValue("final_choice_reason")}</textarea>
          </div>
          <div class="field compact">
            <label>淘汰或不选原因</label>
            <textarea id="rejectedReason" placeholder="其他候选输在哪里？哪些方向下次少走">${fieldValue("rejected_reason")}</textarea>
          </div>
          <div class="field compact">
            <label>Suno 提示词有效性</label>
            <textarea id="sunoPromptEffectiveness" placeholder="哪些标签/描述有效？哪些描述导致偏差">${fieldValue("suno_prompt_effectiveness")}</textarea>
          </div>
          <div class="field compact">
            <label>下次应保留</label>
            <textarea id="keepNextTime" placeholder="后续类似项目要继续保持的制作判断">${fieldValue("keep_next_time")}</textarea>
          </div>
          <div class="field compact">
            <label>下次应避免</label>
            <textarea id="avoidNextTime" placeholder="后续要避开的编曲、人声、歌词或提示词方向">${fieldValue("avoid_next_time")}</textarea>
          </div>
        </div>
        <div class="field">
          <label>项目复盘补充</label>
          <textarea id="finalReviewText" placeholder="自由补充：客户反馈、制作判断、筛选标准、下次调整方向...">${esc(finalReview.notes || "")}</textarea>
        </div>
        <div class="actions" style="margin-bottom:10px">
          ${buttonWithHelp("保存结构化复盘", "submitFinalReview()", "btn primary", actionHelp("write_project_review"))}
          ${buttonWithHelp(detail.archived ? "重新提交学习样本审核" : "提交学习样本审核", "submitLearningReview()", "btn", actionHelp("submit_learning_review"))}
          ${detail.archived ? "" : buttonWithHelp("仅归档项目", "archiveFinalProject()", "btn", actionHelp("archive_project"))}
        </div>
        </div>
      `;
    }
    function collectFinalAudioRows(detail, finalOnly=false) {
      const state = detail.state || {};
      const suno = state.suno || {};
      const downloads = Array.isArray(suno.downloads) ? suno.downloads : [];
      const batches = Array.isArray(suno.batches) ? suno.batches : [];
      const finalSelection = suno.final_selection || {};
      const selectedNumbers = new Set((finalSelection.selections || []).map(item => Number(item.candidate_number || 0)).filter(Boolean));
      const byKey = new Map();
      const addAudio = (item, source, batchIndex=0) => {
        if (!item || typeof item !== "object") return;
        const path = item.path || item.final_path || "";
        const url = item.mp3_url || item.audio_url || "";
        const number = Number(item.candidate_number || item.number || byKey.size + 1);
        const id = String(path || url || item.id || `${source}_${batchIndex}_${number}`);
        if (!id || byKey.has(id)) return;
        byKey.set(id, {
          title: item.title || item.id || "未命名音频",
          number,
          path,
          url,
          source,
          batchIndex,
          downloaded: Boolean(item.downloaded || path),
          selected: selectedNumbers.has(number) || Boolean(item.final_path),
          finalPath: item.final_path || ""
        });
      };
      if (!finalOnly) downloads.forEach(item => addAudio(item, "下载音频"));
      (finalSelection.selections || []).forEach(item => addAudio(item, "最终选择"));
      if (!finalOnly) batches.forEach((batch, index) => {
        (batch.items || []).forEach(item => addAudio(item, `第 ${index + 1} 批`, index + 1));
      });
      return Array.from(byKey.values()).sort((a, b) => {
        if (a.selected !== b.selected) return a.selected ? -1 : 1;
        return (a.number || 999) - (b.number || 999);
      });
    }
    function renderFinalSelectionSummary(detail) {
      const selected = collectFinalAudioRows(detail, true);
      return `
        <section class="final-selection-summary" id="finalSelectionSummary">
          <div class="review-hero">
            <div>
              <h3>最终选择</h3>
              <div class="muted">${selected.length ? "先确认最终音频和本次定稿处理方式，再决定是否写复盘或加入学习。" : "还没有最终音频；请先到审核中心听审并选择最终版本。"}</div>
            </div>
            <span class="status ${selected.length ? "ready" : "waiting"}">${selected.length ? `${selected.length} 首已选` : "待选择"}</span>
          </div>
          ${selected.length ? `<div class="audio-asset-table final-selected-table">${selected.map(item => renderAudioAssetRow(item, true)).join("")}</div>` : `
            <div class="review-note">定稿中心会优先显示已选最终音频；完整候选历史折叠在下方，避免首屏过长。</div>
            <div class="actions">${buttonWithHelp("去审核中心听审", "focusReviewTarget('audio')", "btn primary", "切到审核中心的听审区域，试听候选并选择最终版本。")}</div>
          `}
        </section>
      `;
    }
    function renderFinalAudioLibrary(detail) {
      const rows = collectFinalAudioRows(detail);
      return `
        <details class="final-audio-library-details" id="finalAudioLibraryDetails">
          <summary>
            <div>
              <strong>本项目全部生成音频</strong>
              <div class="muted">需要回看全部 Suno 批次、已下载候选和最终选择时再展开。</div>
            </div>
            <span class="status ${rows.length ? "ready" : "idle"}">${rows.length ? `${rows.length} 条` : "暂无音频"}</span>
          </summary>
          <section class="final-audio-library" id="finalAudioLibrary">
            ${rows.length ? `<div class="audio-asset-table final-audio-table">${rows.map(item => renderAudioAssetRow(item, true)).join("")}</div>` : `<div class="review-note">完成出歌或导入结果后，这里会显示本项目生成过的所有音频。</div>`}
          </section>
        </details>
      `;
    }
    function renderAudioAssetCard(item, includeSource=false) {
      const number = item.number ? String(item.number).padStart(2, "0") : "--";
      const path = item.finalPath || item.path || "";
      const playable = path ? `<audio controls src="${fileUrl(path)}"></audio><div class="path">${esc(path)}</div>` : `<div class="muted">暂无本地可播放文件${item.url ? "，只有远程音频链接记录。" : "。"}</div>`;
      return `<div class="final-audio-card">
        <div><strong>${esc(number)} | ${esc(item.title || "未命名音频")}</strong></div>
        <div><span class="status ${item.selected ? "ready" : (item.downloaded ? "waiting" : "idle")}">${esc(item.selected ? "最终选择" : (item.downloaded ? "已下载" : "未下载"))}</span></div>
        ${includeSource ? `<div class="muted">来源：${esc(item.source || "Suno")} ${item.batchIndex ? `· 批次 ${esc(item.batchIndex)}` : ""}</div>` : ""}
        ${playable}
        <div class="actions">
          ${path ? buttonWithHelp("打开音频", `openPath(${JSON.stringify(path)})`, "btn small", "打开本地音频文件，不会修改项目状态。") : ""}
        </div>
      </div>`;
    }
    function renderAudioAssetRow(item, includeSource=false) {
      const number = item.number ? String(item.number).padStart(2, "0") : "--";
      const path = item.finalPath || item.path || "";
      const title = item.title || "未命名音频";
      const statusText = item.selected ? "最终选择" : (item.downloaded ? "已下载" : "未下载");
      const statusTone = item.selected ? "ready" : (item.downloaded ? "waiting" : "idle");
      return `<div class="audio-asset-row">
        <div class="audio-asset-head">
          <strong>${esc(number)} | ${esc(title)}</strong>
          <span class="status ${statusTone}">${esc(statusText)}</span>
          ${includeSource ? `<span class="muted">来源：${esc(item.source || "Suno")}${item.batchIndex ? ` · 批次 ${esc(item.batchIndex)}` : ""}</span>` : ""}
        </div>
        <div class="audio-asset-body">
          ${path ? `<audio controls src="${fileUrl(path)}"></audio><div class="path">${esc(path)}</div>` : `<div class="muted">暂无本地可播放文件${item.url ? "，只有远程音频链接记录。" : "。"}</div>`}
        </div>
        <div class="audio-asset-actions">
          ${path ? buttonWithHelp("打开音频", `openPath(${JSON.stringify(path)})`, "btn small", "打开本地音频文件，不会修改项目状态。") : ""}
        </div>
      </div>`;
    }
    function renderFinalDecisionChoices(detail={}) {
      if (detail.archived) {
        return `
          <section class="final-decision-panel" aria-label="已归档项目处理选择">
            <div class="final-decision-head">
              <div>
                <h3>已归档项目</h3>
                <div class="muted">项目资料已经归档；现在可以查看历史、补充复盘，或在确认有代表性时重新提交学习样本审核。</div>
              </div>
              <span class="status ready">已归档</span>
            </div>
            <div class="final-decision-grid">
              <div id="final_decision_review" class="final-decision-card primary">
                <span class="muted">补充复盘</span>
                <strong>更新项目经验</strong>
                <div>只更新本项目复盘记录，不会自动写入制作人学习记忆。</div>
              </div>
              <div id="final_decision_learning" class="final-decision-card warning">
                <span class="muted">学习样本</span>
                <strong>重新提交审核</strong>
                <div>通过学习样本审核后，才会进入制作人学习画像。</div>
                ${buttonWithHelp("重新提交学习样本审核", "submitLearningReview()", "btn", "创建 App 内学习样本审核，并同步飞书；通过后才会写入学习记忆。")}
              </div>
              <div id="final_decision_archive" class="final-decision-card">
                <span class="muted">历史资料</span>
                <strong>保持归档</strong>
                <div>只查看项目文件、最终音频和复盘，不改变项目状态。</div>
              </div>
            </div>
            <div class="final-decision-note">归档状态不会自动进入学习记忆；需要制作人重新提交并通过学习样本审核。</div>
          </section>
        `;
      }
      return `
        <section class="final-decision-panel" aria-label="最终项目处理选择">
          <div class="final-decision-head">
            <div>
              <h3>项目完成后怎么处理</h3>
              <div class="muted">这三件事影响不同：复盘只写回当前项目；学习样本要先审核；仅归档不会影响后续创作偏好。</div>
            </div>
            <span class="status waiting">三选一入口</span>
          </div>
          <div class="final-decision-grid">
            <div id="final_decision_review" class="final-decision-card primary">
              <span class="muted">先整理项目复盘</span>
              <strong>保存评分、选择原因和下次建议</strong>
              <div class="muted">适合还没写清楚为什么选这版、哪些方向要保留或避免的时候。</div>
              ${buttonWithHelp("保存本项目复盘", "submitFinalReview()", "btn primary", "只保存当前项目复盘，不会加入制作人学习记忆。")}
            </div>
            <div id="final_decision_learning" class="final-decision-card warning">
              <span class="muted">提交学习样本审核</span>
              <strong>先给制作人确认，再写入长期偏好</strong>
              <div class="muted">适合这次结果能代表你的制作习惯，希望后续项目参考。</div>
              ${buttonWithHelp("提交学习样本审核", "submitLearningReview()", "btn", "创建 App 内学习样本审核，并同步飞书；通过后才会写入学习记忆。")}
            </div>
            <div id="final_decision_archive" class="final-decision-card">
              <span class="muted">只保存项目资料</span>
              <strong>归档最终文件，但不加入学习</strong>
              <div class="muted">适合测试项目、客户特殊口味，或你不想让它影响后续生成。</div>
              ${buttonWithHelp("仅归档项目", "archiveFinalProject()", "btn", "只归档最终文件和复盘资料，不会更新制作人学习画像。")}
            </div>
          </div>
          <div class="final-decision-note">学习样本不会因为一句对话自动写入；必须先提交审核，并在 App 或飞书里确认通过。</div>
        </section>
      `;
    }
    function renderRatingInput(key, label, value) {
      const cleanValue = value === undefined || value === null ? "" : String(value);
      return `<div class="field"><label>${esc(label)}</label><input id="rating_${esc(key)}" type="number" min="1" max="10" step="1" value="${esc(cleanValue)}" placeholder="1-10" /></div>`;
    }
    function collectFinalReviewPayload() {
      const ratingKeys = ["overall", "lyrics", "melody", "arrangement", "vocal", "suno_prompt"];
      const ratings = {};
      for (const key of ratingKeys) {
        const raw = (document.getElementById(`rating_${key}`)?.value || "").trim();
        if (raw) ratings[key] = Number(raw);
      }
      const payload = {
        notes: (document.getElementById("finalReviewText")?.value || "").trim(),
        structured_review: {
          ratings,
          final_choice_reason: (document.getElementById("finalChoiceReason")?.value || "").trim(),
          rejected_reason: (document.getElementById("rejectedReason")?.value || "").trim(),
          suno_prompt_effectiveness: (document.getElementById("sunoPromptEffectiveness")?.value || "").trim(),
          keep_next_time: (document.getElementById("keepNextTime")?.value || "").trim(),
          avoid_next_time: (document.getElementById("avoidNextTime")?.value || "").trim()
        }
      };
      payload.structured_review.notes = payload.notes;
      return payload;
    }
    function submitFinalReview() {
      runActionPayload("write_project_review", collectFinalReviewPayload());
    }
    function archiveFinalProject() {
      const payload = collectFinalReviewPayload();
      if (!confirm("仅归档会保存项目资料，但不会加入制作人学习记忆。继续吗？")) return;
      runActionPayload("archive_project", payload);
    }
    function submitLearningReview() {
      const payload = collectFinalReviewPayload();
      if (!confirm("系统会把拟加入制作人学习库的信息放入 App 内审核工作台，并同步推送到飞书，方便移动端查看和回复；只有审核通过后才会写入学习记忆。继续吗？")) return;
      runActionPayload("submit_learning_review", payload);
    }
    function renderWorkflowProgress(detail) {
      const briefPanel = document.getElementById("projectStageBrief");
      if (briefPanel) briefPanel.innerHTML = renderProjectStageBrief(detail.project_stage_brief || {}, detail);
      const steps = detail.workflow_steps || [];
      document.getElementById("workflowSteps").innerHTML = steps.map((step, index) => `
        <div class="step ${esc(step.status || "upcoming")}">
          <span class="step-dot"></span>
          <span class="step-label">${index + 1}. ${esc(step.label || "")}</span>
          ${step.can_branch ? buttonWithHelp("开分支", `event.stopPropagation(); createBranchFrom(${JSON.stringify(step.branch_point)}, ${JSON.stringify(step.label || "")})`, "btn small", actionHelp("create_branch")) : ""}
        </div>
      `).join("");
    }
    function renderProjectStageBrief(brief, detail={}) {
      const nextSummary = detail.next_action_summary || {};
      const target = brief.target || nextSummary.target || "project";
      const nextLabel = brief.next_action_label || nextSummary.action_label || "查看下一步";
      const nextHint = brief.next_action_hint || nextSummary.instruction || detail.current_task || "选择项目后显示流程建议。";
      const stageLabel = brief.stage_label || detail.stage_label || detail.stage || "未选择项目";
      const why = brief.why_here || "选择项目后显示阶段原因。";
      const decisionLabel = brief.decision_label || "未选择项目";
      const decisionHint = brief.decision_hint || "选择项目后显示是否需要制作人决策。";
      const targetCall = target === "review" ? "scrollToReviewWorkspace()" : target === "suno" ? "scrollToSunoRecovery()" : target === "final" ? "scrollToFinalReviewBox()" : target === "scrollActions" || target === "actions" ? "scrollToActionsPanel()" : "document.getElementById('title')?.scrollIntoView({behavior:'smooth', block:'start'})";
      return `
        <div class="project-stage-table" aria-label="项目详情表">
          <div class="project-stage-brief-cell wide">
            <div class="home-brief-label">阶段</div>
            <div>
              <strong id="workflowStage">${esc(stageLabel)}</strong>
              <div class="muted">${esc(detail.progress_label || "")}</div>
            </div>
          </div>
          <div class="project-stage-brief-cell wide">
            <div class="home-brief-label">原因</div>
            <strong id="workflowWhy">${esc(why)}</strong>
          </div>
          <div class="project-stage-brief-cell wide">
            <div class="home-brief-label">下一步</div>
            <div>
              <strong id="workflowNext">${esc(nextHint)}</strong>
              <div class="project-stage-brief-actions">
                ${buttonWithHelp(nextLabel, targetCall, "btn small primary", "只定位到对应区域，不会自动提交、生成、出歌或归档。")}
              </div>
            </div>
          </div>
          <div class="project-stage-brief-cell wide">
            <div class="home-brief-label">决策</div>
            <div>
              <strong id="workflowDecision">${esc(decisionLabel)}</strong>
              <div class="muted">${esc(decisionHint)}</div>
            </div>
          </div>
        </div>
      `;
    }
    function createBranchFrom(branchPoint, label) {
      if (!currentProject) return alert("请先选择项目");
      const reason = prompt(`从「${label}」节点开新分支。可以填写分支原因：`, "");
      if (reason === null) return;
      const branchName = prompt("分支名称（可留空，系统会自动命名）：", "");
      if (branchName === null) return;
      runActionPayload("create_branch", {branch_point: branchPoint, reason, branch_name: branchName});
    }
    function renderRecovery(recovery) {
      const panel = document.getElementById("recoveryPanel");
      if (!panel) return;
      if (!recovery || !recovery.title) {
        panel.innerHTML = "";
        return;
      }
      const severity = recovery.severity || "blocked";
      const actions = recovery.actions || [];
      panel.innerHTML = `
        <div class="recovery-card ${esc(severity)}">
          <div class="recovery-title">
            <strong>${esc(recovery.title || "流程需要处理")}</strong>
            <span class="status ${severity === "waiting" ? "waiting" : "blocked"}">${esc(recovery.category || "notice")}</span>
          </div>
          <div class="muted">${esc(recovery.summary || "")}</div>
          ${(recovery.next_steps || []).length ? `<ol class="recovery-list">${(recovery.next_steps || []).map(step => `<li>${esc(step)}</li>`).join("")}</ol>` : ""}
          ${recovery.detail ? `<div class="recovery-detail">${esc(recovery.detail)}</div>` : ""}
          ${actions.length ? `<div class="actions">${actions.map(item => buttonWithHelp(item.label || "处理", `runRecoveryAction(${JSON.stringify(item)})`, `btn small ${item.type === "project_action" ? "primary" : ""}`, actionHelp(item.action || "", currentProjectDetail?.stage || ""))).join("")}</div>` : ""}
        </div>
      `;
    }
    function runRecoveryAction(item) {
      if (!item) return;
      if (item.type === "project_action") return runAction(item.action);
      if (item.action === "loadModels") return openModelConfigCenter();
      if (item.action === "testModels") return testModels();
      if (item.action === "loadAudioTools") return loadAudioTools();
      if (item.action === "openSunoBrowser") return openSunoBrowser();
      if (item.action === "scrollReview") return focusReviewTarget("audio");
      if (item.action === "scrollActions") return scrollToActionsPanel();
      if (item.action === "openCurrentProject" && currentProjectDetail?.path) return openPath(currentProjectDetail.path);
    }
    async function watchJob(id, onComplete=null, meta={}) {
      document.getElementById("jobMetric").textContent = "运行中";
      const timer = setInterval(async () => {
        try {
          const job = await api(`/api/jobs/${id}`);
          if (typeof setModelOperationOutput === "function") {
            setModelOperationOutput({
              title: "后台任务进行中",
              detail: `后台任务状态：${job.status || "running"}。`,
              next: "任务完成后会自动刷新结果和下一步；完整响应可展开技术详情。",
              tone: "waiting",
              technical: job
            });
          }
          if (job.status === "completed" || job.status === "failed") {
            clearInterval(timer);
            document.getElementById("jobMetric").textContent = job.status === "completed" ? "完成" : "失败";
            updateReviewSubmitStatusFromJob(job, meta);
            try {
              renderActionFeedback(job, meta);
            } catch (err) {
              console.error("renderActionFeedback failed", err);
              showInstantFeedback("操作已完成，但结果面板刷新失败；正在重新读取项目状态。", {tone: job.status === "failed" ? "blocked" : "ready"});
            }
            if (job.status === "failed") {
              renderRecovery(job.recovery || null);
              return;
            }
            if (onComplete) await onComplete(job);
            else await refreshAll();
          }
        } catch (err) {
          clearInterval(timer);
          document.getElementById("jobMetric").textContent = "失败";
          updateReviewSubmitStatusFromJob({status:"failed", action:meta.action, payload:meta.payload, error: err.message || String(err)}, meta);
          renderActionFeedback({status:"failed", action:meta.action, payload:meta.payload, error: err.message || String(err)}, meta);
        }
      }, 900);
    }
    function esc(value) {
      return String(value ?? "").replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
    }
    function fileUrl(path) {
      const token = encodeURIComponent(window.AI_MUSIC_API_TOKEN || "");
      return `/api/file?path=${encodeURIComponent(path)}&token=${token}`;
    }
    function shortText(value, max=1800) {
      const text = String(value || "");
      return text.length > max ? text.slice(0, max) + "\n..." : text;
    }
    function setReviewSubmitStatus(statusId, message, pending=false, tone="waiting") {
      const target = document.getElementById(statusId);
      if (target) {
        target.textContent = message || "";
        target.className = `review-submit-status ${message ? tone : ""}`;
      }
      const block = statusId === "audioReviewStatus" ? document.getElementById("reviewBlockAudio") : (statusId === "reviewDecisionStatus" ? document.getElementById("reviewDecisionComposer") : null);
      if (block) {
        block.querySelectorAll("button.btn").forEach(button => {
          button.disabled = Boolean(pending);
          button.setAttribute("aria-busy", pending ? "true" : "false");
        });
      }
    }
    function reviewStatusIds(meta={}) {
      const ids = [meta.statusId, meta.secondaryStatusId].filter(Boolean);
      return [...new Set(ids)];
    }
    function reviewSubmitActionLabel(meta={}, text="") {
      const value = String(text || meta.reviewText || meta.payload?.text || "").trim();
      if (/选取|选择|选\s*\d|作为最终|最终结果|保存定稿|定稿/.test(value)) return "选择最终版本";
      if (/重新生成|重生成|全部不满意|再出一轮|重出|不满意/.test(value)) return "重新生成音频";
      if (/调整提示词|修改提示词|提示词/.test(value)) return "调整提示词后再生成";
      if (/通过|确认|同意/.test(value)) return "审核通过";
      return "提交审核意见";
    }
    function updateReviewSubmitStatusFromJob(job={}, meta={}) {
      const statusIds = reviewStatusIds(meta);
      if (!statusIds.length) return;
      const action = meta.action || job.action || "review_feedback";
      const summary = summarizeActionResult(job, action);
      const text = String(meta.reviewText || meta.payload?.text || "").trim();
      const label = reviewSubmitActionLabel(meta, text);
      const resultStatus = job.result?.status || "";
      let message = "";
      let pending = false;
      let tone = "waiting";
      if (job.status === "failed") {
        message = `处理失败：${job.error || "没有继续推进；请查看恢复建议后重试。"}`;
        tone = "blocked";
      } else if (job.status === "completed") {
        message = `处理完成：${summary.title || label}。${summary.nextAction || "请查看页面结果和下一步建议。"}`;
        tone = "ready";
      } else if (job.pending_submission || resultStatus === "request_submitting") {
        message = `已接收：${label}。正在创建后台任务，请不要重复点击。`;
        pending = true;
      } else if (job.job_id || resultStatus === "job_started" || job.status === "running") {
        message = `后台任务已创建：${label} 正在处理中，完成后会自动刷新结果和下一步。`;
        pending = true;
      } else {
        message = `已接收：${label}。正在处理。`;
        pending = true;
      }
      statusIds.forEach(statusId => setReviewSubmitStatus(statusId, message, pending, tone));
    }
    function submitReviewText(text, meta={}) {
      const value = String(text || "").trim();
      if (!value) return alert("请先填写审核意见");
      const statusId = meta.statusId || "reviewDecisionStatus";
      const context = {...meta, statusId, reviewText: value};
      updateReviewSubmitStatusFromJob({status:"running", action:"review_feedback", payload:{text:value}, pending_submission:true, result:{status:"request_submitting"}}, context);
      runActionPayload("review_feedback", {text: value}, context);
    }
    function submitReviewFrom(id) {
      submitReviewText(document.getElementById(id)?.value || "");
    }
    function reviewDraftTargetFromStage(stage) {
      return "reviewWorkbenchText";
    }
    function reviewDraftTargetFromSource(id) {
      return "reviewWorkbenchText";
    }
    function reviewTargetFromInputId(id) {
      return {
        reviewWorkbenchText: currentProjectDetail?.stage === "learning_review_ready" ? "learning" : "review"
      }[id || ""] || "review";
    }
    function setAssistantReviewDraft(text, targetId="") {
      expandHomePanel("assistant");
      const draft = document.getElementById("assistantReviewDraft");
      const target = document.getElementById("assistantReviewDraftTarget");
      if (draft) {
        draft.value = String(text || "").trim();
        draft.focus();
      }
      if (target) target.value = reviewDraftTargetFromSource(targetId);
      const panel = document.getElementById("assistantReviewHandoff");
      if (panel) panel.scrollIntoView({behavior:"smooth", block:"center"});
    }
    function applyAssistantDraftToReview(options={}) {
      const draft = String(document.getElementById("assistantReviewDraft")?.value || "").trim();
      if (!draft) return alert("请先填写或生成审核草稿");
      const targetId = document.getElementById("assistantReviewDraftTarget")?.value || reviewDraftTargetFromStage(currentProjectDetail?.stage || "");
      setConsoleView("review");
      expandHomePanel("review");
      focusReviewTarget(reviewTargetFromInputId(targetId));
      const applyNow = () => {
        const target = document.getElementById(targetId) || document.getElementById("reviewWorkbenchText");
        if (!target) return alert("当前页面没有可回填的审核框，请先进入对应审核阶段");
        target.value = draft;
        target.focus();
        target.scrollIntoView({behavior:"smooth", block:"center"});
        target.classList.add("timeline-review-highlight");
        setTimeout(() => target.classList.remove("timeline-review-highlight"), 1600);
        if (options.submit) submitReviewText(draft);
      };
      requestAnimationFrame(applyNow);
      return true;
    }
    function submitAssistantDraftAsReview() {
      const draft = String(document.getElementById("assistantReviewDraft")?.value || "").trim();
      if (!draft) return alert("请先填写或生成审核草稿");
      applyAssistantDraftToReview({submit: true});
    }
    function draftReviewFromAssistant(id) {
      const text = String(document.getElementById(id)?.value || "").trim();
      if (!text) return alert("请先填写要和助手讨论的内容");
      const targetId = reviewDraftTargetFromSource(id);
      const statusId = id === "reviewWorkbenchText" ? "reviewDecisionStatus" : "";
      if (statusId) {
        setReviewSubmitStatus(statusId, "已转交助手整理：正在把审核意见发送到制作人对话区，整理后不会自动提交，需要你确认。", false, "waiting");
      }
      setAssistantReviewDraft(text, targetId);
      fillAssistantPrompt(`请把下面的制作人反馈整理成可直接提交的审核意见。只保留明确修改方向、选择结论或重生成要求，不要自动执行：\n${text}`);
      showInstantFeedback({
        type: "instant_review_handoff",
        title: "已转交助手整理",
        statusLabel: "整理中",
        actionLabel: "先让助手整理",
        detail: "审核意见已发送到制作人对话区，助手会先归纳成可执行草稿。",
        nextAction: "整理完成后，请回到审核决策区确认内容，再作为正式审核提交。",
        action: "review_to_assistant"
      });
      sendAssistantChatWithStatus();
    }
    function submitAudioReviewCommand(text) {
      const input = document.getElementById("reviewWorkbenchText");
      const value = String(text || input?.value || "").trim();
      if (input && value) input.value = value;
      if (!value) return alert("请先填写听审意见");
      focusReviewDecisionComposer();
      submitReviewText(value, {source:"audioReview", statusId:"reviewDecisionStatus", secondaryStatusId:"audioReviewStatus"});
    }
    function selectCandidateForFinal(code) {
      const normalized = String(code || "01").padStart(2, "0");
      const text = `选取${normalized}作为最终结果保存`;
      focusReviewDecisionComposer();
      fillTemplate("reviewWorkbenchText", text);
      setReviewSubmitStatus(
        "audioReviewStatus",
        `已填入候选 ${normalized} 的定稿意见。还没有正式提交，请确认后点击上方“提交听审意见”。`,
        false,
        "waiting"
      );
      showUiActionFeedback("prefill", {
        action: "select_candidate_for_final",
        actionLabel: "选择候选",
        label: `候选 ${normalized}`,
        detail: `已把候选 ${normalized} 的定稿意见填入审核决策区，还没有保存为最终版本。`,
        nextAction: "确认无误后点击提交听审意见，才会进入定稿保存。"
      });
    }
    function sendReviewTextToAssistant(id) {
      draftReviewFromAssistant(id);
    }
    function fillReviewCommand(targetId, text) {
      const input = document.getElementById(targetId);
      if (!input) return fillAssistantPrompt(text || "");
      input.value = text || "";
      input.focus();
    }
    function candidateCodesFromWorkspace(workspace, kind="auto") {
      const lyrics = workspace && workspace.lyrics ? workspace.lyrics : {};
      const top3 = Array.isArray(lyrics.top3) ? lyrics.top3 : [];
      if ((kind === "lyrics" || kind === "auto") && top3.length) {
        return top3.map((item, index) => item.version || item.label || `V${index + 1}`);
      }
      const candidates = Array.isArray(workspace?.suno_candidates) ? workspace.suno_candidates : [];
      const downloads = Array.isArray(workspace?.suno_downloads) ? workspace.suno_downloads : [];
      const source = candidates.length ? candidates : downloads;
      return source.map((item, index) => {
        const number = item.candidate_number || index + 1;
        return String(number).padStart(2, "0");
      });
    }
    function assistantReviewContextSummary(stage, workspace) {
      const pending = Array.isArray(workspace?.pending_reviews) ? workspace.pending_reviews : [];
      const focus = pending[0] || {};
      const codes = candidateCodesFromWorkspace(workspace || {});
      const prompt = workspace?.suno_prompt || {};
      if (stage === "lyrics_review_ready" || stage === "lyrics_candidates_ready") {
        const codes = candidateCodesFromWorkspace(workspace || {}, "lyrics");
        return {
          label: "歌词候选",
          count: codes.length,
          codes,
          reviewContextText: codes.length ? `当前有 ${codes.length} 版歌词候选：${codes.join("、")}` : "当前歌词候选数量未读取到",
          decisionHint: "可以让助手总结差异、选择版本、整理修改意见或重新生成歌词。"
        };
      }
      if (stage === "suno_prompt_ready") {
        const tags = prompt.tags_text || (Array.isArray(prompt.tags) ? prompt.tags.join(",") : "");
        return {
          label: "Suno 制作包",
          count: focus.count || (prompt.description || prompt.lyrics ? 1 : 0),
          codes: tags ? [String(tags).slice(0, 80)] : [],
          reviewContextText: tags ? `当前制作包标签：${String(tags).slice(0, 80)}` : "当前正在审核 Suno Description、Tags 和 Lyrics。",
          decisionHint: "可以检查提示词可识别度、确认出歌、调整提示词或重做制作包。"
        };
      }
      if (stage === "suno_ranked") {
        const codes = candidateCodesFromWorkspace(workspace || {}, "audio");
        return {
          label: "音频候选",
          count: codes.length,
          codes,
          reviewContextText: codes.length ? `当前有 ${codes.length} 首音频候选：${codes.join("、")}` : "当前音频候选数量未读取到",
          decisionHint: "可以总结候选差异、选择定稿、重生成音频或调整提示词后再出歌。"
        };
      }
      if (focus.title) {
        return {
          label: focus.title,
          count: focus.count || 0,
          codes,
          reviewContextText: `${focus.title}：${focus.primary_action || "等待处理"}`,
          decisionHint: "可以先询问当前阶段需要决定什么。"
        };
      }
      return {
        label: "当前项目",
        count: 0,
        codes,
        reviewContextText: "暂无待审材料上下文，推荐指令会以当前项目阶段为准。",
        decisionHint: "可以询问项目进度或补充需求。"
      };
    }
    function assistantStagePromptTemplates(stage, workspace) {
      const label = (workspace && workspace.stage_label) || reviewStageLabel(stage);
      const reviewContext = assistantReviewContextSummary(stage, workspace || {});
      const reviewContextText = reviewContext.reviewContextText || "";
      const firstCode = (reviewContext.codes || [])[0] || "01";
      const firstLyricVersion = (reviewContext.codes || [])[0] || "V1";
      const common = [
        {label: "当前进度", text: `${reviewContextText}\n现在项目到哪一步了？现在最需要我决定什么？`},
        {label: "整理反馈", text: `${reviewContextText}\n把我刚才的反馈整理成下一步修改方案`}
      ];
      const mapping = {
        created: [
          {label: "补充需求", text: "我想补充项目需求："},
          {label: "生成方案前检查", text: "请检查当前需求是否足够生成创作方案，还缺什么信息？"},
          {label: "目标听众", text: "帮我把目标听众和歌曲核心情绪整理清楚"}
        ],
        strategy_ready: [
          {label: "总结方案", text: "总结当前创作方案的核心方向、风险和可加强点"},
          {label: "调整方案", text: "修改意见：创作方案需要更贴合项目定位，重点加强"},
          {label: "进入歌词", text: "方案方向可以，继续生成歌词候选"}
        ],
        lyrics_candidates_ready: [
          {label: "三版差异", text: `${reviewContextText}\n让助手总结这些歌词候选差异，并说明各自适合的演唱和编曲方向`},
          {label: "推荐审核重点", text: `${reviewContextText}\n请列出这批歌词审核时最该注意的三个问题`},
          {label: "进入审核", text: "请把歌词候选整理成审核材料"}
        ],
        lyrics_review_ready: [
          {label: "三版歌词差异", text: `${reviewContextText}\n让助手总结这些歌词候选差异，并指出哪版更适合当前项目`},
          {label: "提交修改意见", text: `${reviewContextText}\n修改意见：歌词需要`},
          {label: "重新生成歌词", text: `${reviewContextText}\n重新生成歌词，方向：`},
          {label: "选择版本", text: `${reviewContextText}\n选择${firstLyricVersion}作为最终歌词，并说明需要保留的优点`}
        ],
        lyrics_final_ready: [
          {label: "检查最终歌词", text: "检查最终歌词是否适合进入 Suno 制作包，列出需要规避的问题"},
          {label: "生成制作包", text: "最终歌词可以，继续生成 Suno 制作包"},
          {label: "微调歌词", text: "修改意见：最终歌词需要微调"}
        ],
        suno_prompt_ready: [
          {label: "检查制作包", text: `${reviewContextText}\n检查当前 Suno 制作包是否清晰、可识别，并指出可能影响出歌的问题`},
          {label: "调整提示词", text: `${reviewContextText}\n修改意见：调整提示词，加入`},
          {label: "确认出歌", text: "通过，进入 Suno 出歌"},
          {label: "重做制作包", text: `${reviewContextText}\n重新生成 Suno 制作包，方向：`}
        ],
        suno_browser_task_ready: [
          {label: "出歌步骤", text: "说明现在 Suno 出歌需要我准备什么，以及下一步自动化会做什么"},
          {label: "网页登录检查", text: "检查 Suno 浏览器准备状态，告诉我还缺什么"},
          {label: "调整数量", text: "这轮出歌数量改为"}
        ],
        suno_waiting_for_audio: [
          {label: "查询出歌状态", text: "现在 Suno 出歌到哪一步了？是否已经可以下载音频？"},
          {label: "继续流程", text: "继续 Suno 流程，下载并整理全部候选音频"},
          {label: "异常复盘", text: "如果还没有音频，请总结卡在哪一步，并给我处理建议"}
        ],
        suno_ranked: [
          {label: "候选差异", text: `${reviewContextText}\n总结所有音频候选差异，不要排序，只说明各自特点和适用场景`},
          {label: "选择定稿", text: `${reviewContextText}\n选取${firstCode}作为最终结果保存`},
          {label: "重新出歌", text: `${reviewContextText}\n重新生成音频，方向：`},
          {label: "调提示词再出歌", text: `${reviewContextText}\n调整提示词：，并重新生成音频`}
        ],
        suno_final_approved: [
          {label: "生成复盘", text: "根据本项目过程生成复盘记录，提炼可加入制作人风格库的习惯"},
          {label: "学习审核", text: "提交学习样本审核"},
          {label: "总结成品", text: "总结最终定稿的风格、亮点和后续可复用经验"}
        ]
      };
      return {stageLabel: label || "当前阶段", prompts: mapping[stage] || common, reviewContext};
    }
    function renderAssistantStagePrompts(stage, workspace) {
      const box = document.getElementById("assistantStagePrompts");
      if (!box) return;
      const data = assistantStagePromptTemplates(stage || "", workspace || {});
      const prompts = data.prompts || [];
      assistantStagePromptCache = prompts;
      if (!currentProject) {
        box.innerHTML = `
          <div class="assistant-stage-prompts-head">
            <strong>当前阶段助手建议</strong>
            <span class="status idle">先选择项目</span>
          </div>
          ${renderModuleEmptyLine("先选择一个项目；沟通中心会按当前阶段推荐可直接发送的提问和指令。")}
        `;
        return;
      }
      box.innerHTML = `
        <div class="assistant-stage-prompts-head">
          <strong>当前阶段助手建议</strong>
          <span class="status waiting">${esc(data.stageLabel || "当前阶段")}</span>
        </div>
        <div class="assistant-stage-context-card">
          <div class="assistant-stage-context-label">${esc(data.reviewContext?.label || "当前上下文")}</div>
          <div class="assistant-stage-context-text">${esc(data.reviewContext?.reviewContextText || "")}${data.reviewContext?.decisionHint ? ` · ${esc(data.reviewContext.decisionHint)}` : ""}</div>
        </div>
        <div class="assistant-stage-prompt-list">
          ${prompts.map((item, index) => `<button class="assistant-stage-prompt-card assistantPromptChip ${index === 0 ? "assistantPromptPrimary" : ""}" onclick="fillAssistantPromptFromChipIndex(${index})">${esc(item.label || item.text || "填入")}</button>`).join("")}
        </div>
      `;
    }
    function renderAssistantChat(data) {
      const messages = data.assistant_messages || [];
      const log = document.getElementById("assistantChatLog");
      const pending = assistantPendingMessages.filter(item => !currentProject || item.project === currentProject);
      if (!messages.length && !pending.length) {
        log.innerHTML = renderModuleEmptyLine("还没有对话；可以先问项目进度、整理反馈，或发送当前阶段推荐指令。");
        return;
      }
      const historyHtml = messages.map(item => renderAssistantMessageTurn(item, false)).join("");
      const pendingHtml = pending.map(item => renderAssistantMessageTurn(item, true)).join("");
      log.innerHTML = historyHtml + pendingHtml;
      log.scrollTop = log.scrollHeight;
    }
    function renderAssistantMessageTurn(item, pending=false) {
      const kind = pending ? item.kind : assistantResultKind(item);
      const label = kind.label || "普通对话已回复";
      const tone = kind.tone || "done";
      const detail = kind.detail || "";
      const provider = item.provider ? ` · ${item.provider}` : "";
      const processing = assistantProcessingMeta(item.processing || kind.processing || inferAssistantProcessing(item));
      const draftText = String(item.reply || item.text || "").trim();
      const draftAction = (!pending && draftText)
        ? `<div class="actions assistant-message-actions">${buttonWithHelp("转成审核草稿", `setAssistantReviewDraft(${JSON.stringify(draftText)})`, "btn small", "把这条助手回复放进审核意见中转区，确认后可回填或正式提交。")}</div>`
        : "";
      return `
        <div class="assistant-turn ${pending ? "pending" : "saved"}">
          <div class="assistant-turn-head">
            <strong>${pending ? "正在处理" : "对话记录"}</strong>
            <span class="status assistant-message-status ${esc(tone)}">${esc(label)}</span>
          </div>
          <div class="bubble user"><strong>制作人</strong>\n${esc(item.text || "")}</div>
          <div class="bubble assistant"><strong>助手</strong>\n${esc(item.reply || detail || "正在整理回复和下一步动作...")}</div>
          ${draftAction}
          ${processing}
          <div class="assistant-message-meta">${esc(detail || "已保存到项目沟通记录")}${esc(provider)}</div>
        </div>
      `;
    }
    function assistantProcessingMeta(processing) {
      if (!processing || !processing.mode) return "";
      const yesNo = value => value ? "是" : "否";
      return `<div class="assistant-processing-meta" aria-label="对话处理方式">
        <div class="assistant-processing-pill"><strong>处理方式</strong>${esc(processing.label || processing.mode || "未分类")}</div>
        <div class="assistant-processing-pill"><strong>是否调用模型</strong>${yesNo(processing.external_model_used || processing.model_required)}</div>
        <div class="assistant-processing-pill"><strong>是否产生费用</strong>${yesNo(processing.may_cost)}</div>
        <div class="assistant-processing-pill"><strong>是否修改项目状态</strong>${yesNo(processing.project_state_changed)}</div>
      </div>`;
    }
    function assistantProcessingTone(processing) {
      if (!processing || !processing.mode) return "idle";
      if (processing.requires_confirmation || processing.project_state_changed) return "waiting";
      if (processing.model_required || processing.may_cost) return "waiting";
      return "ready";
    }
    function classifyAssistantDraft(text) {
      const raw = String(text || "").trim();
      if (!raw) {
        return {
          mode: "empty",
          label: "等待输入",
          reason: "输入内容后，这里会先提示本地处理、模型生成、费用和项目状态影响。",
          model_required: false,
          external_model_used: false,
          may_cost: false,
          project_state_changed: false,
          requires_confirmation: false
        };
      }
      const lower = raw.toLowerCase();
      const hasAny = words => words.some(word => lower.includes(word.toLowerCase()) || raw.includes(word));
      const localStatus = hasAny(["现在项目到哪一步", "当前进度", "项目进度", "需要我做什么", "还缺什么", "Suno 浏览器准备", "浏览器准备", "出歌需要我准备", "自动化会做什么", "下载到哪", "当前阶段"]);
      const workflowAction = hasAny(["选取", "选择", "作为最终", "通过", "继续生成", "继续流程", "重新生成", "重新出歌", "全部不满意", "提交学习样本", "加入学习", "归档", "仅归档"]);
      const opinion = hasAny(["修改意见", "反馈", "建议", "希望", "调整提示词", "减少", "增加", "加入", "更燃", "更温暖", "更高级", "不满意", "方向"]);
      const modelQuestion = hasAny(["为什么", "分析", "总结", "优化", "比较", "差异", "推荐", "风险", "适合", "判断", "写一版", "整理成"]);
      if (localStatus) {
        return {
          mode: "local",
          label: "本地状态查询",
          reason: "这类问题会优先读取本地项目阶段、待办、Suno 状态和浏览器准备信息，不需要外部模型。",
          model_required: false,
          external_model_used: false,
          may_cost: false,
          project_state_changed: false,
          requires_confirmation: false
        };
      }
      if (workflowAction) {
        return {
          mode: "requires_confirmation",
          label: "流程指令，需要确认",
          reason: "这类内容可能推进项目、重新生成或定稿。系统会先按当前阶段校验，必要时只记录或引导到审核区，不会在非审核阶段静默执行。",
          model_required: opinion || modelQuestion,
          external_model_used: false,
          may_cost: opinion || modelQuestion,
          project_state_changed: true,
          requires_confirmation: true
        };
      }
      if (opinion && !modelQuestion) {
        return {
          mode: "local",
          label: "本地记录意见",
          reason: "这类反馈会先保存到本地项目意见记录，作为后续生成或修订上下文；不会立刻改项目状态。",
          model_required: false,
          external_model_used: false,
          may_cost: false,
          project_state_changed: false,
          requires_confirmation: false
        };
      }
      return {
        mode: "external_model",
        label: "可能调用模型回答",
        reason: "这类问题需要理解、分析、总结或给出创作建议，通常会交给当前制作人对话模型生成，可能产生 API 调用费用。",
        model_required: true,
        external_model_used: false,
        may_cost: true,
        project_state_changed: false,
        requires_confirmation: false
      };
    }
    function renderAssistantProcessingPreview() {
      const box = document.getElementById("assistantProcessingPreview");
      if (!box) return;
      const text = document.getElementById("assistantChatInput")?.value || "";
      const processing = classifyAssistantDraft(text);
      const tone = assistantProcessingTone(processing);
      box.className = `assistant-processing-preview ${tone}`;
      box.innerHTML = `
        <div class="assistant-processing-preview-head">
          <span class="assistant-processing-preview-title">发送前判断：${esc(processing.label || "未分类")}</span>
          <span class="status ${esc(tone)}">${processing.may_cost ? "可能产生费用" : "本地优先"}</span>
        </div>
        <div class="assistant-processing-preview-reason">${esc(processing.reason || "")}</div>
        ${assistantProcessingMeta(processing)}
      `;
    }
    function inferAssistantProcessing(item) {
      const type = String(item?.message_type || item?.type || "");
      const provider = String(item?.provider || "");
      if (type === "question" || (provider && !provider.startsWith("workflow_"))) {
        return {mode:"external_model", label:"外部模型生成", model_required:true, external_model_used:provider !== "fallback", may_cost:true, project_state_changed:false};
      }
      if (type === "opinion" || provider === "workflow_recorder") {
        return {mode:"local", label:"本地记录", model_required:false, external_model_used:false, may_cost:false, project_state_changed:false};
      }
      if (type === "action_request" || provider === "workflow_guard") {
        return {mode:"requires_confirmation", label:"需要确认后执行", model_required:false, external_model_used:false, may_cost:false, project_state_changed:false};
      }
      return {};
    }
    function assistantResultKind(item) {
      const type = String(item.message_type || item.type || "");
      if (type === "action_request") {
        return {label: "流程指令已处理", tone: "done", detail: "已识别为流程指令；若会推进项目，会按当前阶段安全规则处理。"};
      }
      if (type === "opinion") {
        return {label: "修改意见已记录", tone: "done", detail: "已进入项目意见记录，后续生成或修订会参考。"};
      }
      if (type === "question") {
        return {label: "普通对话已回复", tone: "done", detail: "已作为项目问答处理。"};
      }
      if (String(item.status || "") === "failed") {
        return {label: "处理失败", tone: "failed", detail: item.error || "请稍后重试，或改用审核工作台提交明确意见。"};
      }
      return {label: "普通对话已回复", tone: "done", detail: "已作为项目沟通处理。"};
    }
    function assistantPendingKind(label, tone="sending", detail="") {
      return {label, tone, detail};
    }
    function updateAssistantPendingMessage(id, patch) {
      assistantPendingMessages = assistantPendingMessages.map(item => item.id === id ? {...item, ...patch} : item);
      renderAssistantChat((currentProjectDetail && currentProjectDetail.review_workspace) || {});
    }
    async function sendAssistantChatWithStatus() {
      const input = document.getElementById("assistantChatInput");
      const text = (input.value || "").trim();
      if (!text) return alert("请输入消息");
      input.value = "";
      renderAssistantProcessingPreview();
      if (!currentProject) return alert("请先选择项目");
      const pendingId = `local_${Date.now()}_${Math.random().toString(16).slice(2)}`;
      const predictedProcessing = classifyAssistantDraft(text);
      assistantPendingMessages.push({
        id: pendingId,
        project: currentProject,
        text,
        reply: "正在发送给制作人助手...",
        processing: predictedProcessing,
        kind: assistantPendingKind("发送中", "sending", `消息已进入本地队列；预判为：${predictedProcessing.label || "未分类"}。`)
      });
      renderAssistantChat((currentProjectDetail && currentProjectDetail.review_workspace) || {});
      try {
        const job = await api(`/api/projects/${encodeURIComponent(currentProject)}/actions/assistant_chat`, {method:"POST", body: JSON.stringify({text})});
        updateAssistantPendingMessage(pendingId, {
          reply: "助手正在判断这是普通对话、修改意见，还是流程指令...",
          kind: assistantPendingKind("处理中", "sending", "正在等待任务完成。")
        });
        watchAssistantJob(job.job_id, pendingId);
      } catch (err) {
        updateAssistantPendingMessage(pendingId, {
          status: "failed",
          reply: "发送失败，请检查本地服务状态后重试。",
          kind: assistantPendingKind("处理失败", "failed", err.message || String(err))
        });
      }
    }
    function sendAssistantChat() {
      sendAssistantChatWithStatus();
    }
    async function watchAssistantJob(id, pendingId) {
      document.getElementById("jobMetric").textContent = "运行中";
      const timer = setInterval(async () => {
        try {
          const job = await api(`/api/jobs/${id}`);
          document.getElementById("configOutput").textContent = JSON.stringify(job, null, 2);
          if (job.status !== "completed" && job.status !== "failed") return;
          clearInterval(timer);
          document.getElementById("jobMetric").textContent = job.status === "completed" ? "完成" : "失败";
          if (job.status === "failed") {
            const error = job.error || job.message || "任务失败，请查看调试信息。";
            updateAssistantPendingMessage(pendingId, {
              status: "failed",
              reply: "处理失败，请修改表述后重试，或到审核工作台提交明确意见。",
              kind: assistantPendingKind("处理失败", "failed", error)
            });
            renderRecovery(job.recovery || null);
            return;
          }
          const result = job.result || {};
          const kind = assistantResultKind(result);
          updateAssistantPendingMessage(pendingId, {
            reply: result.reply_text || "已处理，正在刷新项目记录...",
            kind
          });
          assistantPendingMessages = assistantPendingMessages.filter(item => item.id !== pendingId);
          if (currentProject) await selectProject(currentProject, false);
        } catch (err) {
          clearInterval(timer);
          document.getElementById("jobMetric").textContent = "失败";
          updateAssistantPendingMessage(pendingId, {
            status: "failed",
            reply: "无法读取处理结果，请检查本地控制台是否仍在运行。",
            kind: assistantPendingKind("处理失败", "failed", err.message || String(err))
          });
        }
      }, 900);
    }
    function fillAssistantPrompt(text) {
      setConsoleView("assistant");
      expandHomePanel("assistant");
      const input = document.getElementById("assistantChatInput");
      if (!input) return;
      input.value = text;
      input.focus();
      renderAssistantProcessingPreview();
      showUiActionFeedback("prefill", {
        type: "instant_assistant_prefill",
        title: "已填入制作人对话",
        statusLabel: "待发送",
        actionLabel: "填入对话",
        detail: "内容已放进制作人对话输入框，还没有发送，也不会推进项目流程。",
        nextAction: "检查文字无误后点击发送；如果只是参考，可以直接改写或清空。",
        action: "assistant_prefill"
      });
    }
    function fillAssistantPromptFromChip(text) {
      fillAssistantPrompt(text);
    }
    function fillAssistantPromptFromChipIndex(index) {
      const item = assistantStagePromptCache[Number(index)] || {};
      fillAssistantPrompt(item.text || "");
    }
    function reviewLinkTone(status) {
      return {
        waiting: "waiting",
        sent: "ready",
        failed: "blocked",
        dry_run: "waiting",
        not_synced: "waiting",
        idle: "idle"
      }[status || ""] || "idle";
    }
    function reviewLinkLabel(status) {
      return {
        waiting: "等待审核",
        sent: "已同步",
        failed: "同步失败",
        dry_run: "测试记录",
        not_synced: "未同步",
        idle: "空闲"
      }[status || ""] || "未知";
    }
    function renderReviewCollapsible({id = "", title = "", summary = "", badge = "", tone = "idle", open = false, body = "", extraClass = ""} = {}) {
      if (!body) return "";
      const detailId = id ? ` id="${esc(id)}"` : "";
      const className = `review-collapsible ${extraClass || ""}`.trim();
      return `
        <details${detailId} class="${esc(className)}" ${open ? "open" : ""}>
          <summary>
            <span class="review-collapsible-title">
              <strong>${esc(title || "更多信息")}</strong>
              ${summary ? `<span class="muted">${esc(summary)}</span>` : ""}
            </span>
            ${badge ? `<span class="status ${esc(tone || "idle")}">${esc(badge)}</span>` : ""}
          </summary>
          <div class="review-collapsible-body">${body}</div>
        </details>`;
    }
    function renderReviewMaterialSummary(metrics=[]) {
      const items = Array.isArray(metrics) ? metrics.filter(Boolean) : [];
      if (!items.length) return "";
      return `
        <div class="review-material-summary" aria-label="审核材料摘要">
          ${items.map(item => `
            <div class="review-material-metric">
              <span>${esc(item.label || "材料")}</span>
              <strong>${esc(item.value || "暂无")}</strong>
              <div class="muted">${esc(item.hint || "")}</div>
            </div>
          `).join("")}
        </div>
      `;
    }
    function renderReviewLinkStatus(links) {
      const data = links || {};
      const summary = data.sync_summary || {};
      const app = data.app || {};
      const feishu = data.feishu || {};
      if (!app.label && !feishu.label) return "";
      const feishuStatus = feishu.status || "idle";
      const needsAttention = feishuStatus === "failed" || summary.tone === "blocked";
      const channelLabel = summary.primary_channel === "both"
        ? "App + 飞书"
        : (summary.primary_channel === "app" ? "桌面 App" : (summary.primary_channel === "feishu" ? "手机飞书" : "暂无待处理"));
      const resync = feishu.can_resync
        ? buttonWithHelp("重新同步飞书", "resyncFeishuReview()", "btn small", actionHelp("resync_feishu_review"))
        : "";
      const body = `
          <div class="review-sync-summary">
            <div class="review-sync-head">
              <strong>同步总览</strong>
              <span class="status ${esc(summary.tone || "idle")}">${esc(channelLabel)}</span>
            </div>
            <div class="muted">${esc(summary.detail || "当前没有双链路同步摘要。")}</div>
            <div class="review-note"><strong>下一步建议</strong>：${esc(summary.next_action || "继续项目流程。")}</div>
          </div>
          <div class="review-link-grid">
            <div class="review-link-card">
              <div class="review-link-card-head">
                <strong>${esc(app.label || "App 内审核")}</strong>
                <span class="status ${reviewLinkTone(app.status || "idle")}">${esc(reviewLinkLabel(app.status || "idle"))}</span>
              </div>
              <div class="muted">${esc(app.detail || "App 内审核状态暂无记录。")}</div>
            </div>
            <div class="review-link-card">
              <div class="review-link-card-head">
                <strong>${esc(feishu.label || "飞书移动同步")}</strong>
                <span class="status ${reviewLinkTone(feishuStatus)}">${esc(reviewLinkLabel(feishuStatus))}</span>
              </div>
              <div class="muted">${esc(feishu.detail || "飞书同步状态暂无记录。")}</div>
              ${feishu.updated_at ? `<div class="muted">最近同步：${esc(feishu.updated_at)}</div>` : ""}
              ${resync ? `<div class="actions">${resync}</div>` : ""}
            </div>
          </div>
        `;
      return renderReviewCollapsible({
        id: "reviewLinkStatusPanel",
        title: "审核同步状态",
        summary: `${channelLabel} · ${summary.detail || "App 内审核与飞书移动同步情况，正常时保持收起。"}`,
        badge: summary.label || reviewLinkLabel(feishuStatus),
        tone: summary.tone || reviewLinkTone(feishuStatus),
        open: needsAttention,
        body,
        extraClass: `review-link-status review-sync-strip ${needsAttention ? "needs-attention" : "is-compact"}`
      });
    }
    function renderLearningDecisionPanel(item) {
      if (!item || !item.state || item.state === "not_applicable") return "";
      const body = `
          <div class="learning-decision-head">
            <div>
              <div class="muted">${esc(item.summary || "当前项目尚未进入学习决策。")}</div>
            </div>
            <span class="status ${esc(item.tone || "idle")}">${esc(item.label || "暂未进入学习环节")}</span>
          </div>
          <div class="learning-decision-grid">
            <div class="learning-decision-item"><span class="muted">当前决定</span><strong>${esc(item.label || "")}</strong></div>
            <div class="learning-decision-item"><span class="muted">影响范围</span><strong>${esc(item.impact || "")}</strong></div>
            <div class="learning-decision-item"><span class="muted">下一步</span><strong>${esc(item.next_action || "")}</strong></div>
          </div>
          <div class="review-note"><strong>只归档不学习</strong>：只保存项目资料，不会影响后续生成偏好。<strong>通过后才会写入学习记忆</strong>，拒绝或反馈都不会自动学习。</div>
        `;
      return renderReviewCollapsible({
        id: "reviewBlockLearning",
        title: "学习记忆状态",
        summary: "项目定稿后的学习样本状态；只在需要确认是否学习时展开。",
        badge: item.label || "暂未进入学习环节",
        tone: item.tone || "idle",
        open: item.state === "waiting_review",
        body,
        extraClass: "review-block learning-decision-panel"
      });
    }
    function renderPendingReviewTaskCard(item) {
      const actions = Array.isArray(item.available_actions) ? item.available_actions : [];
      return `
        <div class="review-task-card">
          <div class="review-task-head">
            <div>
              <strong>${esc(item.title || "待审核任务")}</strong>
              <div class="muted">待审核内容：${esc(item.count ?? 0)} 项 · ${esc(item.primary_action || "")}</div>
            </div>
            <span class="status waiting">${esc(item.type || "review")}</span>
          </div>
          <div class="review-task-grid">
            <div class="review-task-cell"><span class="muted">要你决定</span><strong>${esc(item.decision_prompt || "确认是否继续下一步。")}</strong></div>
            <div class="review-task-cell">
              <span class="muted">可选操作</span>
              <div class="review-action-tags">${actions.map(text => `<span class="review-action-tag">${esc(text)}</span>`).join("")}</div>
            </div>
            <div class="review-task-cell"><span class="muted">相关文件</span><strong>${esc(item.file_label || "审核文件")}</strong>${item.docx ? `<div class="actions" style="margin-top:6px">${buttonWithHelp("打开", `openPath(${JSON.stringify(item.docx)})`, "btn small", `打开${item.file_label || "审核文件"}，不会修改项目状态。`)}</div>` : `<div class="muted">暂无文件</div>`}</div>
          </div>
          <div class="review-task-risk"><strong>风险提示</strong>：${esc(item.risk_note || "提交前请确认内容和项目阶段。")}</div>
        </div>`;
    }
    function renderPendingReviewQueue(pendingReviews) {
      const items = Array.isArray(pendingReviews) ? pendingReviews : [];
      if (!items.length) return "";
      const single = items.length === 1;
      const body = `
        <div class="review-queue">
          ${items.map(item => renderPendingReviewTaskCard(item)).join("")}
        </div>`;
      return renderReviewCollapsible({
        id: "reviewBlockQueue",
        title: "待审核队列",
        summary: single
          ? "当前只有 1 项待审，主决策已在上方展示；这里保留相关文件和备查信息。"
          : "多项待审时用于查看顺序、相关文件和可选操作。",
        badge: `${items.length} 项`,
        tone: "waiting",
        open: items.length > 1,
        body,
        extraClass: "review-block review-pending-queue"
      });
    }
    function resyncFeishuReview() {
      if (!currentProject) return alert("请先选择项目");
      if (!confirm("会把当前待审核内容重新同步到飞书，可能发送一条新的飞书消息。App 内审核状态不会被覆盖。继续吗？")) return;
      runActionPayload("resync_feishu_review", {dry_run:false});
    }
    function renderFeishuMobileStatus(data, context={}) {
      const mobile = data || {};
      const enabled = Boolean(mobile.enabled);
      const hasPendingReview = Boolean(context.hasPendingReview);
      const examples = Array.isArray(mobile.reply_examples) ? mobile.reply_examples : [];
      const recent = Array.isArray(mobile.recent_messages) ? mobile.recent_messages : [];
      const decision = mobile.decision || "";
      const summary = mobile.summary || "手机端可通过飞书处理审核、听审、反馈和项目沟通。";
      const shouldOpen = Boolean(decision && hasPendingReview);
      const statusText = shouldOpen ? "待处理" : (enabled ? "已开启" : "待审核时开启");
      if (!shouldOpen) {
        const latest = recent.length ? (recent[0].text || recent[0].reply || recent[0].type || "") : "";
        const meta = decision
          ? "最近移动端记录：当前没有待审核任务，只作为记录查看。"
          : (latest ? `最近消息：${latest}` : "当前没有移动端待处理事项。");
        return `
          <section id="feishuMobileStatus" class="review-mobile-strip review-block">
            <div class="review-mobile-strip-main">
              <span class="status ${enabled ? "ready" : "idle"}">${esc(statusText)}</span>
              <strong>移动同步状态</strong>
              <span class="muted">${esc(enabled ? "飞书作为手机端审核和沟通入口，空闲时保持收起。" : "进入审核或听审后可同步到飞书。")}</span>
            </div>
            <div class="review-mobile-strip-meta">${esc(meta)}</div>
            ${mobile.communication_path ? `<div class="actions">${buttonWithHelp("打开沟通记录", `openPath(${JSON.stringify(mobile.communication_path)})`, "btn small", "打开本项目飞书移动沟通记录，不会提交新的审核意见。")}</div>` : ""}
          </section>`;
      }
      const body = `
          <div class="muted">${esc(summary)}</div>
          ${decision ? `<div class="snippet"><strong>当前手机端需要处理</strong>\n${esc(decision)}</div>` : ""}
          <div class="review-note"><strong>手机端可回复</strong>：${examples.length ? examples.map(esc).join(" / ") : "通过 / 修改意见：... / 选择 01 定稿 / 重新生成音频"}</div>
          ${recent.length ? `
            <div class="review-queue">
              ${recent.map(item => `
                <div class="review-queue-item">
                  <div><span class="status idle">${esc(item.type || "沟通")}</span></div>
                  <div>
                    <strong>${esc(item.text || "")}</strong>
                    <div class="path">${esc(item.reply || "")}</div>
                    <div class="muted">${esc(item.time || item.create_time || "")}${item.provider ? ` · ${esc(item.provider)}` : ""}</div>
                  </div>
                  <span></span>
                </div>
              `).join("")}
            </div>
          ` : `<div class="muted">暂无飞书移动沟通记录。</div>`}
          ${mobile.communication_path ? `<div class="actions">${buttonWithHelp("打开沟通记录", `openPath(${JSON.stringify(mobile.communication_path)})`, "btn small", "打开本项目飞书移动沟通记录，不会提交新的审核意见。")}</div>` : ""}
        `;
      return renderReviewCollapsible({
        id: "feishuMobileStatus",
        title: "飞书移动入口",
        summary: "手机端审核、听审和项目沟通记录；需要看移动端状态时展开，有待处理移动端事项时才默认展开。",
        badge: statusText,
        tone: "waiting",
        open: shouldOpen,
        body,
        extraClass: "review-block feishu-mobile-status"
      });
    }
    function renderReviewTaskOverview(context) {
      const stage = context.stage || "";
      const lyrics = context.lyrics || {};
      const prompt = context.prompt || {};
      const candidates = context.candidates || [];
      const downloads = context.downloads || [];
      const finalSelection = context.finalSelection || {};
      const learning = context.learningDecision || {};
      const pendingReviews = context.pendingReviews || [];
      const lyricsCount = Number((lyrics.top3 || lyrics.candidates || []).length || 0) + (lyrics.final ? 1 : 0);
      const lanes = [
        {
          key: "lyrics",
          title: "歌词审核",
          active: stage === "lyrics_review_ready" || lyricsCount > 0 || pendingReviews.some(item => String(item.type || "").includes("lyrics")),
          count: lyricsCount || pendingReviews.length,
          state: stage === "lyrics_review_ready" ? "当前审核" : (lyrics.final ? "已完成" : (lyricsCount ? "有材料" : "未开始")),
          hint: stage === "lyrics_review_ready" ? "去材料区" : (lyrics.final ? "看历史" : "定位"),
          target: "lyrics"
        },
        {
          key: "suno_prompt",
          title: "Suno 制作包",
          active: stage === "suno_prompt_ready" || stage === "suno_browser_task_ready" || Boolean(prompt.description || prompt.lyrics),
          count: prompt.description || prompt.lyrics ? 1 : 0,
          state: stage === "suno_prompt_ready" ? "当前审核" : ((prompt.description || prompt.lyrics) ? "已有制作包" : "未开始"),
          hint: stage === "suno_prompt_ready" ? "去材料区" : ((prompt.description || prompt.lyrics) ? "看材料" : "定位"),
          target: "suno_prompt"
        },
        {
          key: "audio",
          title: "音频听审",
          active: stage === "suno_ranked" || candidates.length > 0 || downloads.length > 0 || Boolean(finalSelection.status),
          count: Math.max(candidates.length, downloads.length),
          state: stage === "suno_ranked" ? "当前听审" : (finalSelection.status ? "已定稿" : ((candidates.length || downloads.length) ? "有候选" : "未开始")),
          hint: stage === "suno_ranked" ? "去听审" : (finalSelection.status ? "看结果" : "定位"),
          target: "audio"
        },
        {
          key: "learning",
          title: "学习样本",
          active: Boolean(learning.state && learning.state !== "not_applicable"),
          count: learning.state && learning.state !== "not_applicable" ? 1 : 0,
          state: learning.state && learning.state !== "not_applicable" ? "待确认" : "未开始",
          hint: learning.state && learning.state !== "not_applicable" ? "去审核" : "定位",
          target: "learning"
        }
      ];
      const activeCount = lanes.filter(item => item.active).length;
      return `
        <div class="review-task-overview" aria-label="审核阶段导航">
          <div class="review-task-overview-head">
            <strong>审核阶段导航</strong>
            <span class="muted">只用于快速定位材料；正式意见统一在“审核决策区”提交。</span>
            <span class="status ${activeCount ? "waiting" : "idle"}">${activeCount ? `${activeCount} 个阶段有内容` : "暂无材料"}</span>
          </div>
          ${lanes.map(item => `
            <div class="review-task-lane ${item.active ? "active" : ""}">
              <div class="review-task-lane-head">
                <strong>${esc(item.title)}</strong>
                <span class="status ${item.active ? "waiting" : "idle"}">${item.active ? `${Number(item.count || 0)} 项` : "未到阶段"}</span>
              </div>
              <div>
                <strong>${esc(item.state)}</strong>
                <div class="muted">不在这里提交意见</div>
              </div>
              <div class="review-material-actions">
                ${buttonWithHelp(item.hint || (item.active ? "查看" : "定位"), `reviewTaskAnchor(${JSON.stringify(item.target)})`, "btn small review-task-anchor", `切换到审核中心并定位到${item.title}区域；不会提交意见或推进流程。`)}
              </div>
            </div>
          `).join("")}
        </div>
      `;
    }
    function reviewTargetIds(target) {
      return {
        lyrics: ["reviewBlockLyrics", "reviewBlockQueue"],
        suno_prompt: ["reviewBlockSunoPackage", "reviewBlockQueue"],
        audio: ["reviewBlockAudio", "reviewBlockQueue"],
        learning: ["reviewBlockLearning", "reviewBlockQueue"],
        review: ["reviewDecisionComposer", "reviewWorkbenchText", "reviewWorkspace"],
        final: ["reviewBlockFinal", "finalizationPanel", "reviewWorkspace"]
      }[target] || ["reviewWorkspace"];
    }
    function focusReviewTarget(target) {
      setConsoleView("review");
      expandHomePanel("review");
      showUiActionFeedback("navigation", {
        title: "已定位到审核处理区",
        actionLabel: "页面定位",
        label: "审核处理区",
        detail: "正在跳到当前需要处理的材料区或审核输入区。",
        nextAction: "查看材料后，在审核决策区提交通过、修改意见或重生成。",
        action: "focus_review_target"
      });
      const ids = reviewTargetIds(target);
      requestAnimationFrame(() => {
        const node = ids.map(id => document.getElementById(id)).find(Boolean) || document.getElementById("reviewWorkspace");
        if (!node) return;
        if (node.tagName === "DETAILS") node.open = true;
        const block = node.id === "reviewBlockQueue" ? "center" : "start";
        node.scrollIntoView({behavior:"smooth", block});
        node.classList.add("timeline-review-highlight");
        setTimeout(() => node.classList.remove("timeline-review-highlight"), 1800);
      });
    }
    function focusReviewDecisionComposer() {
      setConsoleView("review");
      expandHomePanel("review");
      showUiActionFeedback("navigation", {
        title: "已定位到审核决策区",
        actionLabel: "页面定位",
        label: "审核决策区",
        detail: "已跳到唯一的审核意见提交入口，并准备把光标放到输入框。",
        nextAction: "填写或确认审核意见后再提交。",
        action: "focus_review_decision"
      });
      const jump = () => {
        const panel = document.getElementById("reviewDecisionComposer");
        const input = document.getElementById("reviewWorkbenchText");
        const node = panel || input || document.getElementById("reviewWorkspace");
        if (!node) return;
        const details = node.closest ? node.closest("details") : null;
        if (details) details.open = true;
        node.scrollIntoView({behavior:"smooth", block:"center"});
        node.classList.add("timeline-review-highlight");
        setTimeout(() => node.classList.remove("timeline-review-highlight"), 1800);
        setTimeout(() => {
          if (input) input.focus({preventScroll:true});
        }, 280);
      };
      requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(jump, 40)));
    }
    function reviewTaskAnchor(target) {
      focusReviewTarget(target);
    }
    function reviewTargetFromReviewType(type) {
      return type === "suno_audio" ? "audio" : type === "learning_sample" ? "learning" : type === "suno_prompt" ? "suno_prompt" : type || "review";
    }
    function renderReviewDecisionGuide(guide) {
      if (!guide || !guide.stage) return "";
      const outcomes = Array.isArray(guide.outcomes) ? guide.outcomes : [];
      const focusTarget = reviewTargetFromReviewType(guide.focus_type || "");
      return `
        <div class="review-block review-decision-guide">
          <div class="review-decision-head">
            <div>
              <h3>当前需要你决定</h3>
              <div class="muted">${esc(guide.label || "项目状态")} · ${esc(guide.primary_action || "继续项目流程")}</div>
            </div>
            <span class="status ${outcomes.length > 1 ? "waiting" : "idle"}">${esc(guide.pending_count ? `${guide.pending_count} 项待决策` : "说明")}</span>
          </div>
          <div class="review-decision-grid">
            <div class="review-decision-cell">
              <span class="muted">当前任务</span>
              <strong>${esc(guide.focus || "查看当前项目阶段和待处理任务。")}</strong>
            </div>
            <div class="review-decision-cell">
              <span class="muted">需要决定</span>
              <strong>${esc(guide.decision || "按推荐下一步继续。")}</strong>
            </div>
          </div>
          ${outcomes.length ? `
            <div>
              <div class="muted" style="margin-bottom:6px">选择后的结果</div>
              <div class="review-outcomes">
                ${outcomes.map(item => `
                  <div class="review-outcome">
                    <strong>${esc(item.label || item.action || "操作")}</strong>
                    <div class="muted">${esc(item.result || "")}</div>
                  </div>
                `).join("")}
              </div>
            </div>
          ` : ""}
          <div class="actions">${buttonWithHelp("跳到处理位置", `focusReviewTarget(${JSON.stringify(focusTarget)})`, "btn small primary", "定位到当前需要审核或听审的区域，不会提交意见或推进流程。")}</div>
        </div>`;
    }
    function renderReviewPriorityPanel(priority) {
      if (!priority || !priority.primary_title) return "";
      const tasks = Array.isArray(priority.ordered_tasks) ? priority.ordered_tasks : [];
      const primaryType = priority.primary_type || "";
      const primaryTarget = reviewTargetFromReviewType(primaryType);
      return `
        <div class="review-block review-priority-panel">
          <div class="review-decision-head">
            <div>
              <h3>待处理入口</h3>
              <div class="muted">${esc(priority.count > 1 ? `共有 ${priority.count} 项待处理，先跳到当前项处理。` : "当前只有一项需要处理。")}</div>
            </div>
            <span class="status ${priority.state === "active" ? "waiting" : "idle"}">${esc(priority.primary_title || "暂无待办")}</span>
          </div>
          <div class="review-priority-grid">
            <div class="review-priority-cell">
              <span class="muted">需要处理</span>
              <strong>${esc(priority.primary_title || "暂无待办")}</strong>
              ${priority.primary_action ? `<div class="muted">${esc(priority.primary_action)}</div>` : ""}
            </div>
            <div class="review-priority-cell">
              <span class="muted">操作</span>
              <strong>点击按钮跳到处理位置</strong>
              <div class="muted">不会自动提交意见或推进流程。</div>
            </div>
          </div>
          ${tasks.length > 1 ? `<div class="review-priority-order">${tasks.map((item, index) => `<span class="status ${item.type === primaryType ? "ready" : "idle"}">${index + 1}. ${esc(item.title || item.type || "待办")}</span>`).join("")}</div>` : ""}
          ${primaryType ? `<div class="actions">${buttonWithHelp("跳到处理位置", `timelineJumpToReviewTarget(${JSON.stringify(primaryTarget)})`, "btn small primary", "只定位到对应审核区，不会提交意见或推进流程。")}</div>` : ""}
        </div>`;
    }
    function renderReviewEmptyState(emptyState) {
      if (!emptyState || emptyState.visible === false) return "";
      const target = emptyState.target || "actions";
      const nextAction = emptyState.next_action || "";
      const nextLabel = emptyState.next_label || "查看下一步";
      const jumpCall = target === "suno" ? "scrollToSunoRecovery()" : target === "final" ? "scrollToFinalReviewBox()" : "scrollToActionsPanel()";
      const sentence = emptyState.next_hint || emptyState.why || (nextAction ? `当前不用审核；下一步去找“${nextLabel}”。` : "当前不用审核；可以查看项目状态或和助手沟通。");
      return `
        <div class="review-block review-empty-panel review-next-step-strip">
          <div class="review-next-step-head">
            <div>
              <h3>下一步提示</h3>
              <div class="muted">当前没有需要提交的审核意见。</div>
            </div>
            <span class="status idle">${esc(emptyState.stage_label || "暂无待审")}</span>
          </div>
          ${renderModuleEmptyLine(sentence, nextAction ? `去找“${nextLabel}”` : "", nextAction ? jumpCall : "", "只定位到对应操作区，不会自动提交、生成或归档。")}
        </div>`;
    }
    function renderReviewHistoryComparison(history) {
      const items = Array.isArray(history?.items) ? history.items : [];
      const body = items.length ? `
            <div class="review-history-list">
              ${items.map(item => {
                const target = item.target || "";
                const filePath = item.file && item.file.path ? item.file.path : "";
                return `<div class="review-history-row">
                  <div class="review-history-meta">
                    <span class="status idle">${esc(item.target_label || "审核记录")}</span>
                    <span class="status idle">来源：${esc(item.source || "本地流程")}</span>
                    ${item.model ? `<span class="status idle">模型：${esc(item.model)}</span>` : ""}
                    ${item.time ? `<span class="muted">${esc(item.time)}</span>` : ""}
                  </div>
                  <div class="review-history-grid">
                    <div class="review-history-cell">
                      <strong>上一轮反馈</strong>
                      <div class="muted">${esc(item.feedback || "暂无明确反馈文本。")}</div>
                    </div>
                    <div class="review-history-cell">
                      <strong>处理结果</strong>
                      <div class="muted">${esc(item.result || "已记录，等待后续流程处理。")}</div>
                    </div>
                  </div>
                  <div class="actions">
                    ${target ? buttonWithHelp("查看对应审核区", `timelineJumpToReviewTarget(${JSON.stringify(target)})`, "btn small", "跳到对应审核区域，只定位页面，不提交意见。") : ""}
                    ${filePath ? buttonWithHelp("打开相关文件", `openPath(${JSON.stringify(filePath)})`, "btn small", "打开这条记录关联的文件，不改变项目状态。") : ""}
                  </div>
                </div>`;
              }).join("")}
            </div>
          ` : `<div class="muted">还没有可对照的审核反馈。提交 App 审核意见、飞书反馈或听审意见后，这里会自动出现。</div>`;
      return renderReviewCollapsible({
        id: "reviewHistoryPanel",
        title: "历史反馈对照",
        summary: "展开查看上一轮反馈、处理结果和来源，确认问题是否已经处理。",
        badge: items.length ? `${items.length} 条` : "暂无",
        tone: items.length ? "ready" : "idle",
        open: false,
        body,
        extraClass: "review-block review-history-panel"
      });
    }
    function renderReviewWorkspace(data) {
      const stage = data.stage || "";
      const lyrics = data.lyrics || {};
      const prompt = data.suno_prompt || {};
      const candidates = data.suno_candidates || [];
      const downloads = data.suno_downloads || [];
      const finalSelection = data.final_selection || {};
      const pendingReviews = data.pending_reviews || [];
      const feishuMobile = data.feishu_mobile || {};
      const center = data.review_center || {};
      const blocks = [];
      const centerSections = Array.isArray(center.sections) ? center.sections : [];
      const centerCommands = Array.isArray(center.quick_commands) ? center.quick_commands : [];
      blocks.push(`
        <div id="mainReviewCenter" class="review-center-shell">
          <div class="review-center-head">
            <div>
              <div class="review-center-title">
                <h2>${esc(center.title || "主审核中心")}</h2>
                <span class="status ${esc(center.status || (pendingReviews.length ? "waiting" : "idle"))}">${esc(data.status_label || "暂无待审核")}</span>
              </div>
              <div class="muted">${esc(data.headline || "App 内审核主入口")}：${esc(data.summary || "当前阶段暂无需要制作人审核的内容。")}</div>
            </div>
            <div class="review-center-sections">
              ${(centerSections.length ? centerSections : ["项目状态", "制作人对话"]).map(item => `<span class="status idle">${esc(item)}</span>`).join("")}
            </div>
          </div>
          <div class="review-chat-link"><strong>制作人对话联动</strong>：${esc(center.communication_hint || "可以把审核意见发给上方制作人对话区，让助手先总结、拆解或转成流程指令。")}</div>
          ${centerCommands.length ? `<div class="review-center-quick">${centerCommands.map(item => buttonWithHelp(item.label || "填入指令", `fillAssistantPrompt(${JSON.stringify(item.text || "")})`, "btn small", "填入制作人对话区，方便先和助手确认后再执行。")).join("")}</div>` : ""}
        </div>
        <div class="review-note"><strong>${esc(data.external_review?.label || "飞书移动审核与沟通入口")}</strong>：${esc(data.external_review?.summary || "手机端可处理审核、听审、反馈和项目沟通。")}</div>
      `);
      blocks.push(renderReviewTaskOverview({stage, lyrics, prompt, candidates, downloads, finalSelection, pendingReviews, learningDecision: data.learning_decision}));
      blocks.push(renderReviewLinkStatus(data.review_links));
      blocks.push(renderReviewDecisionGuide(data.decision_guide));
      if (!pendingReviews.length) blocks.push(renderReviewEmptyState(data.review_empty_state));
      const decisionComposer = renderReviewDecisionComposer(stage, pendingReviews);
      if (decisionComposer) blocks.push(decisionComposer);
      blocks.push(renderPendingReviewQueue(pendingReviews));
      const lyricsItems = (lyrics.top3 && lyrics.top3.length ? lyrics.top3 : (lyrics.candidates || []).slice(0, 3));
      if (lyricsItems.length || lyrics.final || stage === "lyrics_review_ready") {
        const activeLyricsReview = stage === "lyrics_review_ready";
        const lyricsBody = `
            ${renderReviewMaterialSummary([
              {label: "候选版本", value: `${lyricsItems.length || 0} 版`, hint: activeLyricsReview ? "先看三版差异，再决定定稿或重写。" : "历史候选默认收起查看。"},
              {label: "最终歌词", value: lyrics.final ? "已有" : "未定", hint: lyrics.final_model || "通过审核后会生成最终歌词。"},
              {label: "审核文档", value: lyrics.review_docx ? "可打开" : "暂无", hint: "完整歌词仍在 Word 文档里。"}
            ])}
            <div class="review-material-table" aria-label="歌词审核材料">
              ${lyricsItems.slice(0, 3).map((item, index) => `
                <div class="review-material-row">
                  <div class="review-material-head">
                    <strong>${esc(item.version || item.review_version || `V${index + 1}`)}</strong>
                    <span class="muted">${esc(item.provider || "未知模型")}</span>
                  </div>
                  <div class="review-material-body">
                    <div class="snippet">${esc(shortText(item.polished_text || item.text || ""))}</div>
                  </div>
                  <div class="review-material-actions">
                    ${buttonWithHelp("让助手分析", `fillAssistantPrompt(${JSON.stringify(`请总结${item.version || item.review_version || `V${index + 1}`}歌词的优点、问题和是否适合定稿`)})`, "btn small", "把歌词分析问题填入制作人对话区，不会提交审核。")}
                  </div>
                </div>
              `).join("")}
              ${lyrics.final ? `
                <div class="review-material-row">
                  <div class="review-material-head">
                    <strong>最终歌词</strong>
                    <span class="muted">${esc(lyrics.final_model || "")}</span>
                  </div>
                  <div class="review-material-body"><div class="snippet">${esc(shortText(lyrics.final))}</div></div>
                  <div class="review-material-actions"></div>
                </div>
              ` : ""}
            </div>
            <div class="review-note">正式审核意见请在上方“审核决策区”填写并提交；这里仅用于查看歌词候选和打开审核文档。</div>
            <div class="actions">
              ${buttonWithHelp("回到审核决策区", "focusReviewDecisionComposer()", "btn primary", "跳到唯一的审核意见提交入口，并把光标放进审核意见框。")}
              ${lyrics.review_docx ? buttonWithHelp("打开文档", `openPath(${JSON.stringify(lyrics.review_docx)})`, "btn", "打开歌词审核文档，不会提交意见。") : ""}
            </div>
          `;
        blocks.push(renderReviewCollapsible({
          id: "reviewBlockLyrics",
          title: "歌词审核",
          summary: activeLyricsReview ? "当前处于歌词审核阶段，请选择版本、提交意见或通过。" : "未到歌词审核阶段或歌词已完成，默认收起，仅作历史材料查看。",
          badge: activeLyricsReview ? "待审核" : (lyrics.final ? "已完成" : "未开始"),
          tone: activeLyricsReview ? "waiting" : "idle",
          open: activeLyricsReview,
          body: lyricsBody,
          extraClass: "review-block review-stage-section"
        }));
      }
      if (prompt.description || prompt.lyrics || stage === "suno_prompt_ready" || stage === "suno_browser_task_ready") {
        const activeSunoPromptReview = stage === "suno_prompt_ready";
        const tagCount = (prompt.tags || []).length || String(prompt.tags_text || "").split(",").filter(Boolean).length;
        const sunoPromptBody = `
            ${renderReviewMaterialSummary([
              {label: "Description", value: prompt.description || prompt.style_prompt ? "已有" : "缺少", hint: "Suno 描述框使用英文编曲提示。"},
              {label: "Tags", value: tagCount ? `${tagCount} 个` : "缺少", hint: "标签会直接复制到 Suno Tags。"},
              {label: "Lyrics", value: prompt.lyrics ? "已有" : "缺少", hint: "歌词框需保留段落标记。"}
            ])}
            <div class="review-material-table" aria-label="Suno 制作包材料">
              <div class="review-material-row">
                <div class="review-material-head"><strong>Description</strong><span class="muted">英文编曲提示</span></div>
                <div class="review-material-body"><textarea id="sunoDescription">${esc(prompt.description || prompt.style_prompt || "")}</textarea></div>
                <div class="review-material-actions">${buttonWithHelp("让助手检查", `fillAssistantPrompt(${JSON.stringify("请检查当前 Suno Description 是否清晰、可识别，并指出需要加强的编曲信息")})`, "btn small", "把检查请求填入制作人对话区，不会提交审核。")}</div>
              </div>
              <div class="review-material-row">
                <div class="review-material-head"><strong>Tags</strong><span class="muted">标签框</span></div>
                <div class="review-material-body"><input id="sunoTags" value="${esc(prompt.tags_text || (prompt.tags || []).join(','))}" /></div>
                <div class="review-material-actions"></div>
              </div>
              <div class="review-material-row">
                <div class="review-material-head"><strong>Lyrics</strong><span class="muted">歌词框</span></div>
                <div class="review-material-body"><textarea id="sunoLyrics">${esc(prompt.lyrics || "")}</textarea></div>
                <div class="review-material-actions"></div>
              </div>
            </div>
            <div class="review-note">正式审核意见请在上方“审核决策区”填写并提交；这里仅用于核对 Description、Tags 和 Lyrics。</div>
            <div class="actions">
              ${buttonWithHelp("回到审核决策区", "focusReviewDecisionComposer()", "btn primary", "跳到唯一的审核意见提交入口，并把光标放进审核意见框。")}
            </div>
          `;
        blocks.push(renderReviewCollapsible({
          id: "reviewBlockSunoPackage",
          title: "Suno 制作包",
          summary: activeSunoPromptReview ? "当前处于制作包审核阶段，请确认 Description、Tags 和 Lyrics。" : "未到制作包审核阶段或制作包已通过，默认收起，仅作材料查看。",
          badge: activeSunoPromptReview ? "待审核" : (prompt.description || prompt.lyrics ? "已有制作包" : "未开始"),
          tone: activeSunoPromptReview ? "waiting" : "idle",
          open: activeSunoPromptReview,
          body: sunoPromptBody,
          extraClass: "review-block review-stage-section"
        }));
      }
      if (candidates.length || downloads.length || finalSelection.status) {
        const downloadByNumber = {};
        downloads.forEach((item, index) => { downloadByNumber[item.candidate_number || index + 1] = item; });
        const activeAudioReview = stage === "suno_ranked";
        const localAudioCount = candidates.filter((item, index) => {
          const number = item.candidate_number || index + 1;
          return Boolean((downloadByNumber[number] || {}).path);
        }).length;
        const audioBody = `
            ${renderReviewMaterialSummary([
              {label: "候选音频", value: `${candidates.length || 0} 首`, hint: activeAudioReview ? "逐首试听后选择最终版本。" : "作为历史候选查看。"},
              {label: "本地文件", value: `${localAudioCount} 首`, hint: "有本地文件才可直接播放或打开。"},
              {label: "最终选择", value: finalSelection.status ? "已保存" : "未定", hint: "选定后进入复盘和归档。"}
            ])}
            <div class="review-material-table audio-review-table" aria-label="音频听审材料">
            ${candidates.map((item, index) => {
              const number = item.candidate_number || index + 1;
              const code = String(number).padStart(2, "0");
              const download = downloadByNumber[number] || {};
              const path = download.path || "";
              return `<div class="review-material-row audio-item">
                <div class="review-material-head">
                  <strong>候选 ${code}</strong>
                  <span class="muted">${esc(item.title || download.title || "未命名")}</span>
                </div>
                <div class="review-material-body">
                  ${path ? `<audio controls src="${fileUrl(path)}"></audio><div class="path">${esc(path)}</div>` : `<div class="muted">暂无本地音频文件</div>`}
                </div>
                <div class="review-material-actions">
                  ${path ? buttonWithHelp("打开", `openPath(${JSON.stringify(path)})`, "btn small", "打开这首候选音频所在文件，方便单独试听或查看下载结果。") : ""}
                  ${buttonWithHelp(`填入选 ${code}`, `selectCandidateForFinal(${JSON.stringify(code)})`, "btn small primary", "把这首候选选择回填到上方审核意见框，不会直接提交；确认后再点击“提交听审意见”。")}
                  ${buttonWithHelp("让助手分析", `fillAssistantPrompt(${JSON.stringify(`请结合当前项目，分析候选${code}的优点、风险和是否适合定稿`)})`, "btn small", "把候选分析问题填入制作人对话区，不会直接提交审核。")}
                </div>
              </div>`;
            }).join("")}
            </div>
            <div class="review-note">正式听审意见请在上方“审核决策区”填写并提交；这里用于试听候选、打开音频和做候选分析。</div>
            <div id="audioReviewStatus" class="review-submit-status" role="status" aria-live="polite"></div>
            <div class="actions">
              ${buttonWithHelp("回到审核决策区", "focusReviewDecisionComposer()", "btn primary", "跳到唯一的听审意见提交入口，并把光标放进审核意见框。")}
              ${buttonWithHelp("全部不满意，重生成", "submitAudioReviewCommand('重新生成音频')", "btn danger", "当前候选都不满意时使用，会保留旧文件并创建新一轮音频生成结果。")}
            </div>
            ${finalSelection.status ? `<div class="snippet"><strong>最终选择</strong>\n${esc(JSON.stringify(finalSelection, null, 2))}</div>` : ""}
          `;
        blocks.push(renderReviewCollapsible({
          id: "reviewBlockAudio",
          title: "听审工作台",
          summary: activeAudioReview ? "当前处于音频听审阶段，请试听候选、选择最终版本或提交重生成意见。" : "未到听审阶段或音频已定稿，默认收起，仅作候选和结果查看。",
          badge: activeAudioReview ? "待听审" : (finalSelection.status ? "已定稿" : "未开始"),
          tone: activeAudioReview ? "waiting" : "idle",
          open: activeAudioReview,
          body: audioBody,
          extraClass: "review-block review-stage-section"
        }));
      }
      blocks.push(renderReviewHistoryComparison(data.review_history));
      blocks.push(renderLearningDecisionPanel(data.learning_decision));
      blocks.push(renderFeishuMobileStatus(feishuMobile, {hasPendingReview: pendingReviews.length > 0}));
      if (!blocks.length) {
        blocks.push(`<div class="review-block"><h3>审核工作台</h3><div class="muted">App 内审核主入口。当前阶段暂无需要制作人审核的内容。</div></div>`);
      }
      document.getElementById("reviewWorkspace").innerHTML = blocks.join("");
    }
    function renderSunoRecovery(data) {
      const section = document.getElementById("sunoRecoverySection");
      const panel = document.getElementById("sunoRecoveryPanel");
      if (!section || !panel) return;
      if (!data) {
        section.style.display = "none";
        panel.innerHTML = "";
        return;
      }
      section.style.display = "";
      const checks = data.checks || [];
      const actions = data.actions || [];
      const audioRows = (data.audio && data.audio.rows) || [];
      const active = Boolean(data.visible);
      panel.innerHTML = `
        <div class="suno-center-shell">
          <div class="review-hero">
            <div>
              <h2>出歌中心</h2>
              <div class="suno-compact-hint">当前批次 · ${esc(active ? (data.summary || "查看本轮出歌任务和下载音乐。") : "到出歌阶段后，在这里创建任务、执行网页自动化并查看下载音频。")}</div>
            </div>
            <span class="status ${esc(active ? (data.overall || "idle") : "idle")}">${esc(active ? sunoRecoveryLabel(data.overall || "") : "未进入出歌")}</span>
          </div>
          ${!active ? renderModuleEmptyLine("当前还未进入出歌；歌词和 Suno 制作包通过后，这里会出现生成数量和出歌任务。") : ""}
          ${renderSunoBlockingBanner(data, active)}
          <div class="suno-center-workbench">
            <div class="suno-center-sidebar">
              ${renderSunoCenterGeneratePanel()}
              ${renderSunoPrimaryTask(data, active, audioRows)}
            </div>
            ${active ? renderSunoCurrentDownloads(audioRows) : ""}
          </div>
          ${active ? renderSunoDiagnostics(data, checks, actions, active) : ""}
        </div>
      `;
    }
    function renderSunoBlockingBanner(data, active) {
      if (!active || !data) return "";
      const issue = sunoBlockingIssue(data);
      if (!issue) return "";
      const action = issue.action || null;
      return `
        <section class="suno-blocking-banner ${esc(issue.tone || "blocked")}" id="sunoBlockingBanner">
          <div class="suno-blocking-head">
            <div>
              <div class="suno-blocking-title">${esc(issue.title || "Suno 出歌需要处理")}</div>
              <div class="suno-blocking-detail">${esc(issue.detail || "先处理这个卡点，再继续出歌流程。")}</div>
            </div>
            <span class="status ${esc(issue.tone || "blocked")}">${esc(issue.badge || "需处理")}</span>
          </div>
          <div class="suno-blocking-actions">
            ${action ? buttonWithHelp(action.label || "处理", `runRecoveryAction(${JSON.stringify(action)})`, `btn small ${issue.tone === "blocked" ? "danger" : "primary"}`, actionHelp(action.action || "", currentProjectDetail?.stage || "")) : ""}
            ${buttonWithHelp("查看高级诊断", "openSunoDiagnostics()", "btn small", "展开下方高级诊断，查看 Chrome、批次、音频文件和执行计划的详细状态。")}
          </div>
        </section>
      `;
    }
    function sunoBlockingIssue(data) {
      const stage = data.stage || "";
      const steps = data.driver_steps || [];
      const actions = [...(data.driver_actions || []), ...(data.actions || [])];
      const audio = data.audio || {};
      const error = data.error || {};
      const current = steps.find(item => item.status === "blocked") || steps.find(item => item.status === "current") || {};
      const firstAction = actions.find(item => item.action === "openSunoBrowser")
        || actions.find(item => item.action === "reconcile_suno_state")
        || actions.find(item => item.action === "run_suno_browser_execute")
        || actions.find(item => item.action === "continue_suno")
        || actions[0];
      const errorText = typeof error.error === "string" ? error.error : (typeof error.message === "string" ? error.message : "");
      if ((data.overall || "") === "blocked" || Number(audio.invalid || 0) > 0 || stage === "suno_browser_needs_attention") {
        let detail = errorText || current.hint || data.summary || "网页自动化或音频文件需要处理。";
        if (Number(audio.invalid || 0) > 0) detail = `发现 ${Number(audio.invalid || 0)} 个异常音频文件，需要先检查或修复后再听审。`;
        if (stage === "suno_browser_needs_attention" && !errorText) detail = "Suno 网页自动化停住了，请确认专用 Chrome、Suno 登录和首次验证后继续执行。";
        return {
          tone: "blocked",
          badge: "卡住了",
          title: current.label ? `卡在：${current.label}` : "Suno 出歌卡住了",
          detail,
          action: firstAction
        };
      }
      if (stage === "suno_waiting_for_audio" && !Number(audio.valid || 0)) {
        return {
          tone: "waiting",
          badge: "等待音频",
          title: "还没有拿到可用音频",
          detail: data.summary || "Suno 可能仍在生成，稍后继续检查或修复音频状态。",
          action: firstAction
        };
      }
      return null;
    }
    function openSunoDiagnostics() {
      const box = document.getElementById("sunoDiagnostics");
      if (box) {
        box.open = true;
        box.scrollIntoView({behavior:"smooth", block:"start"});
        showUiActionFeedback("open", {
          title: "已展开高级诊断",
          actionLabel: "页面定位",
          label: "Suno 高级诊断",
          detail: "已展开 Suno 高级诊断，用于查看 Chrome、批次、音频文件和执行计划。",
          nextAction: "按诊断提示处理浏览器、下载或状态同步问题。",
          action: "open_suno_diagnostics"
        });
      }
    }
    function renderSunoPrimaryTask(data, active, audioRows=[]) {
      if (!active) return "";
      const steps = data.driver_steps || [];
      const currentStep = steps.find(item => ["blocked", "current", "waiting"].includes(item.status || "")) || steps[steps.length - 1] || {};
      const checks = data.checks || [];
      const okCount = checks.filter(item => item.ok).length;
      const audio = data.audio || {};
      const driverActions = data.driver_actions || [];
      const recoveryActions = data.actions || [];
      const allActions = [...driverActions, ...recoveryActions].slice(0, 4);
      return `
        <section class="suno-primary-card main" id="sunoPrimaryTask">
          <div class="review-hero">
            <div>
              <h3>当前出歌任务</h3>
              <div class="muted">只显示当前应该做的动作；技术检查在下方高级诊断里。</div>
            </div>
            <span class="status ${esc(data.overall || "idle")}">${esc(sunoRecoveryLabel(data.overall || ""))}</span>
          </div>
          <div class="suno-primary-grid">
            <div class="suno-primary-cell">
              <span>当前步骤</span>
              <strong>${esc(currentStep.label || "等待进入出歌流程")}</strong>
              <div class="muted">${esc(currentStep.hint || "需要出歌时会显示下一步动作。")}</div>
            </div>
            <div class="suno-primary-cell">
              <span>当前批次</span>
              <strong>${esc(data.current_batch_dir ? "已建立" : "暂无批次")}</strong>
              <div class="path">${esc(data.current_batch_dir || "生成任务后会出现批次目录。")}</div>
            </div>
            <div class="suno-primary-cell">
              <span>音频状态</span>
              <strong>${esc(audio.summary || (audioRows.length ? `${audioRows.length} 个候选` : "暂无下载"))}</strong>
              <div class="muted">完整历史在定稿中心查看。</div>
            </div>
          </div>
          ${allActions.length ? `<div class="suno-quick-actions">${allActions.map(item => buttonWithHelp(item.label || "处理", `runRecoveryAction(${JSON.stringify(item)})`, `btn small ${item.action === "run_suno_browser_execute" ? "primary" : ""}`, actionHelp(item.action || "", currentProjectDetail?.stage || ""))).join("")}</div>` : ""}
        </section>
      `;
    }
    function renderSunoDiagnostics(data, checks=[], actions=[], active=true) {
      const okCount = checks.filter(item => item.ok).length;
      return `
        <details class="suno-diagnostics" id="sunoDiagnostics">
          <summary>
            <span>高级诊断与恢复</span>
            <span class="status ${okCount === checks.length ? "ready" : "waiting"}">${esc(checks.length ? `${okCount}/${checks.length} 项正常` : "暂无检查")}</span>
          </summary>
          <div class="suno-diagnostics-body">
            <div class="muted">日常出歌不用展开这里；只有浏览器、生成、下载或音频文件异常时再查看。</div>
            ${renderSunoDriverSteps(data, active)}
            <div>
              <h3>Suno 稳定性与恢复</h3>
              <div class="suno-check-grid">
                ${checks.map(item => `
                  <div class="suno-check">
                    <strong>${esc(item.label || "")}</strong>
                    <span class="status ${item.ok ? "ready" : "waiting"}">${esc(item.status || "")}</span>
                    <div class="muted" style="margin-top:5px">${esc(item.hint || "")}</div>
                  </div>
                `).join("")}
              </div>
            </div>
            <div class="path">当前批次：${esc(data.current_batch_dir || "暂无")}</div>
            ${data.error && (data.error.message || data.error.details) ? `<div class="recovery-detail">${esc(data.error.message || JSON.stringify(data.error.details || {}))}</div>` : ""}
            ${actions.length ? `<div class="actions">${actions.map(item => buttonWithHelp(item.label || "处理", `runRecoveryAction(${JSON.stringify(item)})`, `btn small ${item.action === "run_suno_browser_execute" ? "primary" : ""}`, actionHelp(item.action || "", currentProjectDetail?.stage || ""))).join("")}</div>` : ""}
          </div>
        </details>
      `;
    }
    function renderSunoCenterGeneratePanel() {
      const stage = currentProjectDetail?.stage || "";
      const suno = currentProjectDetail?.state?.suno || {};
      const hasPackage = Boolean(suno.prompt_package && (suno.prompt_package.description || suno.prompt_package.lyrics));
      const canGenerate = stage === "suno_prompt_ready" || (currentProjectDetail?.recommended_actions || []).includes("generate_suno");
      if (!hasPackage || !canGenerate) return "";
      return `
        <section class="suno-current-downloads" id="sunoGeneratePanel">
          <div class="review-hero">
            <div>
              <h3>本轮出歌设置</h3>
              <div class="muted">出歌中心的主入口。先选择希望生成的候选数量，再创建 Suno 出歌任务。</div>
            </div>
            <span class="status waiting">可设置数量</span>
          </div>
          ${renderSunoGenerateControl("center")}
        </section>
      `;
    }
    function renderSunoCurrentDownloads(audioRows=[]) {
      const rows = (audioRows || []).map((item, index) => ({
        title: item.title || "未命名音频",
        number: Number(item.candidate_number || index + 1),
        path: item.path || "",
        downloaded: Boolean(item.downloaded),
        selected: false,
        source: "当前下载"
      }));
      return `
        <section class="suno-current-downloads" id="sunoCurrentDownloads">
          <div class="review-hero">
            <div>
              <h3>当前下载音乐</h3>
              <div class="muted">出歌中心只显示当前批次已下载或待修复的音乐；完整历史请到定稿中心查看。</div>
            </div>
            <span class="status ${rows.length ? "ready" : "idle"}">${rows.length ? `${rows.length} 条` : "暂无下载"}</span>
          </div>
          ${rows.length ? `<div class="audio-asset-table suno-current-table">${rows.map(item => renderAudioAssetRow(item, false)).join("")}</div>` : `<div class="review-note">当前还没有下载到本地的音乐。执行网页自动化、导入结果或检查/修复音频状态后会显示在这里。</div>`}
        </section>
      `;
    }
    function renderSunoDriverSteps(data, active) {
      const steps = data.driver_steps || [];
      const driverActions = data.driver_actions || [];
      if (!steps.length) return "";
      return `
        <div id="sunoDriverSteps" class="suno-driver">
          <div class="suno-driver-head">
            <div>
              <h3>出歌路径</h3>
              <div class="muted">${active ? "按顺序处理浏览器、执行计划、生成、下载和听审。" : "进入 Suno 出歌阶段后，这里会显示当前应该做哪一步。"}</div>
            </div>
            <span class="status ${esc(active ? (data.overall || "idle") : "idle")}">${esc(active ? sunoRecoveryLabel(data.overall || "") : "未开始")}</span>
          </div>
          <div class="suno-driver-steps">
            ${steps.map((item, index) => `
              <div class="suno-driver-step ${esc(item.status || "waiting")}">
                <span class="status ${esc(item.status === "done" ? "ready" : (item.status === "blocked" ? "blocked" : "waiting"))}">${index + 1}</span>
                <strong>${esc(item.label || "")}</strong>
                <div class="muted">${esc(item.hint || "")}</div>
              </div>
            `).join("")}
          </div>
          ${driverActions.length ? `<div class="actions">${driverActions.map(item => buttonWithHelp(item.label || "处理", `runRecoveryAction(${JSON.stringify(item)})`, `btn ${item.action === "run_suno_browser_execute" ? "primary" : ""}`, actionHelp(item.action || "", currentProjectDetail?.stage || ""))).join("")}</div>` : ""}
        </div>
      `;
    }
    function sunoRecoveryLabel(value) {
      return {ready: "可听审", waiting: "等待/可恢复", blocked: "需处理", idle: "未开始"}[value] || "状态";
    }
    function formatBytes(value) {
      const n = Number(value || 0);
      if (n >= 1024 * 1024) return `${(n / 1024 / 1024).toFixed(1)} MB`;
      if (n >= 1024) return `${(n / 1024).toFixed(1)} KB`;
      return `${n} B`;
    }
    async function loadModels(reveal=false) {
      document.getElementById("configOutput").textContent = "正在读取模型配置...";
      const data = await api("/api/config/models");
      modelStatusRows = data;
      modelGuides = await api("/api/config/model-state");
      document.getElementById("modelMetric").textContent = data.filter(x => x.active).length + " active";
      document.getElementById("configOutput").textContent = JSON.stringify({models: data, guides: modelGuides}, null, 2);
      await loadModelRouting();
      await loadSetupStatus();
      const panel = document.getElementById("modelConfigPanel");
      if (panel) panel.innerHTML = renderModelConfigPanel();
      if (reveal) {
        showSetupGuide("models");
        revealModelHealth();
      }
    }
    async function refreshModelConfigCards() {
      modelStatusRows = await api("/api/config/models");
      modelGuides = await api("/api/config/model-state");
      const panel = document.getElementById("modelConfigPanel");
      if (panel) panel.innerHTML = renderModelConfigPanel();
      applyModelStatusBadges();
      const activeCount = modelStatusRows.filter(x => x.active).length;
      document.getElementById("modelMetric").textContent = activeCount ? `${activeCount} active` : "待配置";
    }
    async function applyModelStatusBadges() {
      if (!modelGuides || !modelGuides.providers) {
        modelGuides = await api("/api/config/model-state");
      }
      (modelGuides.providers || []).forEach(item => {
        Array.from(document.querySelectorAll("[data-model-status]"))
          .filter(node => node.dataset.modelStatus === (item.name || ""))
          .forEach(badge => {
            badge.className = `status ${item.connection_class || item.status_class || "idle"}`;
            badge.textContent = item.connection_label || item.status_text || "未接入";
          });
        Array.from(document.querySelectorAll("[data-model-health-status]"))
          .filter(node => node.dataset.modelHealthStatus === (item.name || ""))
          .forEach(badge => {
            badge.className = `status ${item.health_class || "idle"}`;
            badge.textContent = item.health_label || "待配置";
          });
      });
    }
    async function testModels() {
      if (!confirm("真实测试会对 active 模型发起极短 API 请求，可能产生少量费用。继续吗？")) return;
      const job = await api("/api/config/models/test", {method:"POST", body:"{}"});
      watchJob(job.job_id, async () => {
        await loadSetupStatus();
      });
    }
    async function loadAudioTools(reveal=false) {
      document.getElementById("configOutput").textContent = "正在检查音频工具...";
      if (reveal) {
        showInstantFeedback({
          type: "instant_check",
          title: "已开始检查音频工具",
          actionLabel: "检查音频工具",
          detail: "正在读取本机音频分析工具状态。",
          nextAction: "检查完成后会刷新设置状态和音频工具说明。",
          action: "check_audio_tools"
        });
      }
      const data = await api("/api/config/audio-tools");
      document.getElementById("audioMetric").textContent = data.ready_for_wav ? "WAV 可用" : "未就绪";
      document.getElementById("configOutput").textContent = JSON.stringify(data, null, 2);
      if (reveal) showSetupGuide("audio");
      await loadSetupStatus();
      if (reveal) {
        showInstantFeedback({
          type: "instant_check",
          title: "音频工具检查完成",
          statusLabel: data.ready_for_wav ? "基础可用" : "需配置",
          actionLabel: "检查音频工具",
          detail: data.ready_for_wav ? "基础音频分析能力可用；深度分析能力可按需安装。" : "音频基础能力还未就绪，请查看设置中心的音频工具说明。",
          nextAction: "可继续制作人风格库分析，或进入设置中心补装音频增强工具。",
          action: "check_audio_tools"
        });
      }
    }
    async function loadLibrary(reveal=false) {
      document.getElementById("configOutput").textContent = "正在读取制作人风格库...";
      if (reveal) {
        showInstantFeedback({
          type: "instant_check",
          title: "已开始读取风格库",
          actionLabel: "打开风格库",
          detail: "正在读取本机制作人风格库位置和状态。",
          nextAction: "读取完成后会打开素材库文件夹。",
          action: "open_library"
        });
      }
      const data = await api("/api/producer-library");
      producerLibraryStatus = data;
      document.getElementById("configOutput").textContent = JSON.stringify(data, null, 2);
      if (reveal) showSetupGuide("library");
      if (reveal && data.path) await openPath(data.path);
      await loadSetupStatus();
      if (reveal) {
        showInstantFeedback({
          type: "instant_file_open",
          title: "风格库位置已读取",
          statusLabel: data.path ? "已打开" : "未找到",
          actionLabel: "打开风格库",
          detail: data.path ? "已向系统发送打开制作人风格库文件夹的请求。" : "没有读取到可打开的风格库路径。",
          nextAction: "把已完成作品、复盘、音频或分轨放入风格库后，再刷新制作人画像。",
          action: "open_library",
          files: data.path ? [{path: data.path}] : []
        });
      }
    }
    async function refreshProducerProfile() {
      document.getElementById("configOutput").textContent = "正在刷新制作人画像...";
      const job = await api("/api/producer-library/refresh-profile", {method:"POST", body:"{}"});
      watchJob(job.job_id, async () => {
        await loadLibrary(false);
        await loadSetupStatus();
      });
    }
    async function analyzeProducerAudio(deep=false) {
      const hint = deep ? "深度分轨分析可能耗时较长。继续吗？" : "将扫描风格库里的音频和分轨并生成本地分析文件，不会上传音频。继续吗？";
      if (!confirm(hint)) return;
      document.getElementById("configOutput").textContent = "正在分析风格库音频素材...";
      const job = await api("/api/producer-library/analyze-audio", {method:"POST", body: JSON.stringify({deep})});
      watchJob(job.job_id, async () => {
        await loadLibrary(false);
        await loadSetupStatus();
      });
    }
    async function runFlowSelfCheck() {
      if (!confirm("将用安全测试模式跑一遍本地 mock 主流程，不会调用真实模型、飞书或 Suno。继续吗？")) return;
      document.getElementById("configOutput").textContent = "正在运行安全流程自检...";
      const job = await api("/api/flow-self-check", {method:"POST", body: JSON.stringify({keep_workspace:false})});
      watchJob(job.job_id, async () => {
        await loadSetupStatus();
      });
    }
    async function runConsoleScreenshotCheck() {
      if (!confirm("将用本机 Playwright 打开控制台页面并生成截图报告。只访问 127.0.0.1/localhost，不调用模型、飞书或 Suno。继续吗？")) return;
      document.getElementById("configOutput").textContent = "正在执行界面截图巡检...";
      const job = await api("/api/console/screenshot-check", {method:"POST", body: JSON.stringify({base_url: window.location.origin})});
      watchJob(job.job_id, async (done) => {
        const result = done.result || {};
        document.getElementById("configOutput").textContent = JSON.stringify(result, null, 2);
        if (result.report_dir) await openPath(result.report_dir);
        await loadSetupStatus();
      });
    }
    async function exportMigrationBackup() {
      if (!confirm("将生成本地迁移备份包。迁移包不会包含 API Key、App Secret、本机凭证、原始 config、Chrome 缓存或运行日志。继续吗？")) return;
      document.getElementById("configOutput").textContent = "正在生成迁移备份包...";
      const job = await api("/api/backups/export", {method:"POST", body: JSON.stringify({})});
      watchJob(job.job_id, async (done) => {
        const result = done.result || {};
        document.getElementById("configOutput").textContent = JSON.stringify(result, null, 2);
        await loadSetupStatus();
      });
    }
    async function openBackupFolder() {
      const data = await api("/api/backups");
      backupStatus = data;
      if (data.path) await openPath(data.path);
      document.getElementById("configOutput").textContent = JSON.stringify(data, null, 2);
      await loadSetupStatus();
      showInstantFeedback({
        type: "instant_file_open",
        title: "备份文件夹已请求打开",
        statusLabel: data.path ? "已响应" : "未找到",
        actionLabel: "打开备份文件夹",
        detail: data.path ? "已向系统发送打开本地备份文件夹的请求。" : "没有读取到可打开的备份路径。",
        nextAction: "需要回溯或迁移时，优先选择最近一次确认可用的备份包。",
        action: "open_backup_folder",
        files: data.path ? [{path: data.path}] : []
      });
    }
    async function importMigrationBackup(overwrite=false) {
      const path = (document.getElementById("backupImportPath")?.value || "").trim();
      if (!path) return alert("请先填写迁移包 zip 路径");
      const msg = overwrite ? "将导入迁移包并允许覆盖同名文件。继续吗？" : "将导入迁移包中的 projects 和 producer_style_library；同名文件默认跳过，不会导入任何凭证。继续吗？";
      if (!confirm(msg)) return;
      document.getElementById("configOutput").textContent = "正在导入迁移包...";
      const job = await api("/api/backups/import", {method:"POST", body: JSON.stringify({archive:path, overwrite})});
      watchJob(job.job_id, async (done) => {
        const result = done.result || {};
        document.getElementById("configOutput").textContent = JSON.stringify(result, null, 2);
        await refreshAll();
        await loadSetupStatus();
      });
    }
    async function checkDesktopAppReadiness() {
      document.getElementById("configOutput").textContent = "正在检查桌面 App 封装状态...";
      const data = await api("/api/desktop-app/readiness");
      desktopAppStatus = data;
      document.getElementById("configOutput").textContent = JSON.stringify(data, null, 2);
      showSetupGuide("desktop_app");
      await loadSetupStatus();
    }
    async function writeDesktopAppManifest() {
      document.getElementById("configOutput").textContent = "正在生成桌面 App 封装清单...";
      const data = await api("/api/desktop-app/manifest", {method:"POST", body:"{}"});
      document.getElementById("configOutput").textContent = JSON.stringify(data, null, 2);
      await loadSetupStatus();
    }
    async function releaseSafetyCheck() {
      document.getElementById("configOutput").textContent = "正在执行发布前安全检查...";
      const data = await api("/api/release-safety", {method:"POST", body: JSON.stringify({write_report:true})});
      document.getElementById("configOutput").textContent = JSON.stringify(data, null, 2);
      showSetupGuide("desktop_app");
      await loadSetupStatus();
    }
    async function installDesktopLauncher() {
      document.getElementById("configOutput").textContent = "正在生成本机启动器...";
      const data = await api("/api/desktop-app/launcher", {method:"POST", body:"{}"});
      document.getElementById("configOutput").textContent = JSON.stringify(data, null, 2);
      showSetupGuide("desktop_app");
      await loadSetupStatus();
    }
    async function openDesktopLauncherFolder() {
      const data = await api("/api/desktop-app/launcher");
      desktopAppStatus = {...(desktopAppStatus || {}), launcher: data};
      if (data.folder) await openPath(data.folder);
      document.getElementById("configOutput").textContent = JSON.stringify(data, null, 2);
      await loadSetupStatus();
      showInstantFeedback({
        type: "instant_file_open",
        title: "启动器文件夹已请求打开",
        statusLabel: data.folder ? "已响应" : "未找到",
        actionLabel: "打开启动器文件夹",
        detail: data.folder ? "已向系统发送打开桌面 App 启动器文件夹的请求。" : "没有读取到可打开的启动器文件夹。",
        nextAction: "查看启动器文件后，可继续桌面 App 打包或启动诊断。",
        action: "open_desktop_launcher_folder",
        files: data.folder ? [{path: data.folder}] : []
      });
    }
    async function openPath(path) {
      showUiActionFeedback("open", {
        type: "instant_file_open_pending",
        status: "running",
        title: "正在打开本地路径",
        statusLabel: "处理中",
        actionLabel: "打开文件或文件夹",
        label: "本地路径",
        detail: "已收到打开请求，正在交给系统处理。",
        nextAction: "如果系统没有弹出窗口，请稍后检查文件是否存在或是否被系统拦截。",
        action: "open_path",
        files: path ? [{path}] : []
      });
      try {
        await api("/api/open-path", {method:"POST", body: JSON.stringify({path})});
        showUiActionFeedback("open", {
          type: "instant_file_open",
          title: "已请求打开本地路径",
          statusLabel: "已响应",
          actionLabel: "打开文件或文件夹",
          label: "本地路径",
          detail: "已向系统发送打开请求；如果没有弹出窗口，请检查文件是否存在或是否被系统拦截。",
          nextAction: "查看本地文件后回到控制台继续。",
          action: "open_path",
          files: path ? [{path}] : []
        });
      } catch (err) {
        renderActionFeedback({status:"failed", action:"open_path", error: err.message || String(err)}, {action:"open_path"});
      }
    }
    async function bootConsole() {
      applyHomePanelStates();
      pendingProjectRestoreName = lastSelectedProjectName();
      if (pendingProjectRestoreName) renderPendingProjectRestoreState(pendingProjectRestoreName);
      setConsoleView(initialConsoleViewFromUrl());
      await refreshAll();
      await restoreLastSelectedProject();
      pendingProjectRestoreName = "";
      loadSetupStatus();
      loadModels();
      loadModelRouting();
      loadAudioTools();
    }
    bootConsole();
    [500, 1500, 3000].forEach(delay => setTimeout(refreshModelConfigCards, delay));
  </script>
</body>
</html>"""
