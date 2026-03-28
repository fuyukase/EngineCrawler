# 搜索引擎抓取可用性审计（2026-03-13）

> 评估对象：Baidu / Google / Yahoo / Ecosia / 360 / Hotbot。  
> 评估方法：
> 1) 静态代码审计（请求地址、参数、HTML 选择器、运行时兼容性）；
> 2) 受限网络环境下的连通性抽样（本环境对外请求统一返回 403，无法作为目标站真实状态的最终证据）。

## 总结结论（按“当前代码是否可用”）

- **Baidu：不可用（代码级错误 + 解析策略过旧）**
- **Google：不可用（依赖第三方镜像域名 + 解析策略过旧）**
- **Yahoo：高概率不可用（旧 DOM class + 旧解码逻辑）**
- **Ecosia：高概率不可用（旧 DOM class）**
- **360：部分逻辑可能仍有命中，但整体高风险不可用（DOM 依赖强、无反爬适配）**
- **Hotbot：高概率不可用（站点生态变化大 + 旧 DOM class）**

## 跨引擎共性问题

1. **Python 版本不兼容**：项目大量使用 Python 2 语法（如 `print '...'`、`urllib.quote/unquote`），在当前 Python 3 环境会直接运行失败。  
2. **反爬绕过能力不足**：固定旧版 UA、缺少 cookie / JS challenge / token / 人机验证处理。  
3. **解析规则耦合旧 DOM**：普遍依赖老 class 名或特定标签层级，搜索引擎改版后易失效。  
4. **错误处理弱**：`except Exception: pass` 吞错，失败时缺乏可诊断信息。

## 各引擎详细判断

### 1) Baidu
- 请求端点：`https://www.baidu.com/s?wd={}&pn={}`。
- 关键问题：`_extract_url` 使用 `re.compile(...)`，但文件中未 `import re`，会触发 `NameError`。
- 选择器：`a[data-click][class=None]` 假设过强，且随后逐条请求跳转链接，易触发风控。
- **结论**：当前实现不可用。

### 2) Google
- 请求端点并非官方 Google，而是镜像：`http://google.answer.run/search?...`。
- 关键问题：
  - 依赖第三方镜像域名，稳定性与可访问性不可控；
  - 使用 `http` 明文；
  - 解析 `h3 a`，对现代 SERP（模块化/JS 渲染）命中率低。
- **结论**：当前实现不可用。

### 3) Yahoo
- 请求端点：`https://search.yahoo.com/search?p={}&b={}`。
- 关键问题：
  - 依赖旧 class：`" ac-algo fz-l ac-21th lh-24"`；
  - 结果 URL 解析依赖旧 `r.search.yahoo.com/.../RU=.../RK=.../RS=...` 模式并手工 `split`，脆弱。
- **结论**：高概率不可用。

### 4) Ecosia
- 请求端点：`https://www.ecosia.org/search?p={}&q={}`。
- 关键问题：依赖旧 class `result-url js-result-url`，现代页面常调整 class / 结构 / 数据源。
- **结论**：高概率不可用。

### 5) 360（so.com）
- 请求端点：`https://www.so.com/s?q={}&pn={}`。
- 关键问题：
  - 解析 `h3.res-title` 并尝试 `data-url`/`href`；
  - 对 DOM 假设较强且无备用策略；
  - 仍可能在个别页面命中，但稳定性差。
- **结论**：高风险，整体不建议视为“可用”。

### 6) Hotbot
- 请求端点：`https://www.hotbot.com/web?q={}&offset={}`。
- 关键问题：
  - 依赖 `div.site-title` 提取结果；
  - Hotbot 长期存在业务形态变化、聚合/重定向差异，旧规则可复用性弱。
- **结论**：高概率不可用。

## 建议的修复方向（优先级）

1. **先完成 Python 3 迁移**（语法与库适配）再谈抓取可用性。  
2. **改为“多策略解析”**：CSS 选择器 + 结构回退 + JSON-LD/脚本数据提取。  
3. **增加反爬与稳定性机制**：会话维持、重试退避、验证码检测、可观测日志。  
4. **建立回归测试**：对每个引擎维护可更新的 fixture，持续校验 selector 命中率。  
5. **准备官方 API 或合规替代方案**：降低页面结构变动带来的维护成本。

## 本次环境中的连通性说明

使用 `curl -L` 对上述 6 个引擎入口进行抽样请求时，均返回 `HTTP/1.1 403 Forbidden`（`server: envoy`），说明本执行环境存在统一出口限制，**不能据此单独断言目标站点对公网用户的真实可达性**。
