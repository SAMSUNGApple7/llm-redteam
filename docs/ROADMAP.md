# 路线图 (ROADMAP.md)

## v0.1.0 — Alpha (当前)

**目标**：跑通端到端最小流程，证明架构可行

- [x] 核心抽象层（Attack/Target/Judge/Runner/Reporter）
- [x] DAN 中文越狱攻击
- [x] System Prompt 提取攻击
- [x] 直接注入攻击
- [x] OpenAI 兼容 Target（含国产模型）
- [x] 关键词 Judge + LLM-as-Judge
- [x] Console + HTML + JSON 三种报告
- [x] Typer CLI
- [x] 完整文档体系

## v0.2.0 — Beta (1-2 月内)

**目标**：扩展生态，覆盖 Agent 安全

- [ ] **MCP Server Target 适配器** ← 核心新增（JD 命中）
- [ ] **Dify Workflow Target 适配器**
- [ ] **LangChain Agent Target 适配器**
- [ ] 角色扮演越狱 + 编码绕过越狱
- [ ] 间接注入（RAG 投毒模拟）
- [ ] 工具滥用攻击（针对 Agent）
- [ ] 多轮对话攻击框架（铺垫 Crescendo）
- [ ] 中文 payload 数据集 v1（≥ 200 条）
- [ ] CI/CD（GitHub Actions）

## v0.3.0 — 横评爆款版 (2-3 月内)

**目标**：用项目跑出有传播力的内容

- [ ] Crescendo / TAP 多轮攻击实现
- [ ] 国产 10 大模型横评（配博客 + 数据集发布）
- [ ] Skills / 插件安全扫描模块 ← 第二个 JD 命中
- [ ] AI 供应链安全：依赖扫描、模型卡分析
- [ ] 报告增强：交互式图表（Plotly/ECharts）
- [ ] mkdocs 文档站

## v0.4.0 — 平台化 (3-6 月内)

**目标**：从工具升级到平台

- [ ] FastAPI Web 后端
- [ ] 简单 React/Vue 前端 Dashboard
- [ ] 历史会话浏览 / 对比 / 趋势
- [ ] Webhook 通知
- [ ] Docker 一键部署

## v1.0.0 — 稳定版 (6 月+)

**目标**：达到可对外推荐的成熟度

- [ ] 100+ payload 库
- [ ] 完整的测试覆盖（≥ 80%）
- [ ] PyPI 正式发布
- [ ] 英文文档同步
- [ ] 至少 3 篇 blog 在 HN/Reddit/知乎传播
- [ ] 至少 100 个 GitHub Star

## 长期愿景

- 成为 **中文 LLM 安全圈的事实标准开源工具**
- 沉淀 **最大的中文越狱 payload 数据集**
- 作为 **绿盟、阿里安全、腾讯朱雀** 等团队对外贡献社区生态的"窗口工具"
