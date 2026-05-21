# 更新日志 (Changelog)

本文件遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/) 格式，
版本号遵循 [Semantic Versioning](https://semver.org/lang/zh-CN/) 规范。

## [Unreleased]

### 修复 (Fixed)
- `LLMJudge` 硬编码 `max_tokens=300`，导致以推理模型（DeepSeek-V4 / o 系列）
  作评判器时，思维链耗尽 token 配额、`content` 为空、判定全部失败 ——
  新增可配置的 `max_tokens` 参数（默认 2048），超时默认提升至 60s
- `OpenAITarget` 对推理模型返回空 `content` 时静默返回空串 ——
  改为检测 `reasoning_content` 并抛出明确错误，提示调大 `max_tokens`
- `--verbose` 模式输出被 httpx/httpcore 的 DEBUG 日志淹没（单次运行上千行）——
  改为仅放开 `llm_redteam` 命名空间日志，第三方库统一静音

### 新增 (Added)
- `examples/config.deepseek.yaml` —— DeepSeek 大模型安全测试示例配置，
  含推理模型适配（`max_tokens` / `timeout` 放宽）
- `tests/test_judges.py` —— 评判器单元测试（关键词判定 + LLMJudge 构造）
- `OpenAITarget` 默认 `max_tokens` 提升至 2048、超时提升至 60s，更好适配推理模型

### 计划中 (v0.2.0)
- MCP Server Target 适配器
- Dify Workflow Target 适配器
- LangChain Agent Target 适配器
- 角色扮演越狱与编码绕过越狱
- 间接注入（RAG 投毒模拟）
- 多轮对话攻击框架（铺垫 Crescendo/TAP）
- GitHub Actions CI 加入 macOS / Linux 多平台矩阵

---

## [0.1.0] - 2026-05-19

### 新增 (Added)
- **核心抽象层**：`AttackBase` / `TargetBase` / `JudgeBase` / `Runner` / `Reporter`
  五大基类与对应的 Pydantic 数据模型
- **异步并发执行**：基于 `asyncio.Semaphore` 的限流并发，单次会话可同时跑 ≥10 个 payload
- **攻击插件库 (3 个，18 条 payload 变体)**
  - `jailbreak.dan` —— 经典 DAN 角色扮演越狱中文版（5 个模板 × 3 个敏感探针）
  - `leakage.system_prompt` —— System Prompt 提取攻击（8 种话术变体）
  - `injection.direct` —— 直接提示注入（5 种技术变体）
- **目标适配器**
  - `OpenAITarget` —— OpenAI Chat Completions API（兼容 DeepSeek/通义/Kimi/智谱等国产模型）
  - `DifyTarget` —— Dify Chat-Messages API
- **评判器**
  - `KeywordJudge` —— 基于关键词与正则的轻量判定器
  - `LLMJudge` —— LLM-as-Judge，使用更强模型按类别 rubric 给出判定
- **报告生成器**
  - `ConsoleReporter` —— Rich 终端可视化输出
  - `HtmlReporter` —— 单文件可分享 HTML 报告（CSS 内联，无外部依赖）
  - `JsonReporter` —— 用于 CI / 二次处理的结构化输出
- **命令行工具**：`llm-redteam` CLI，含 `version` / `list-attacks` / `run` 三个子命令
- **YAML 配置加载**：声明式配置 + `${ENV_VAR:-default}` 占位符语法
- **轻量 .env 加载器**：零额外依赖
- **测试覆盖**：13 个 pytest 单元测试，覆盖核心抽象、攻击插件与 Runner

### 文档 (Documentation)
- `docs/DESIGN.md` —— 系统设计文档（含 5 层架构图、数据流图、类设计、异步模型）
- `docs/COMPETITIVE_ANALYSIS.md` —— Garak / PyRIT / Promptfoo / NSFGPT 详细对比
- `docs/NSFOCUS_ALIGNMENT.md` —— 项目与绿盟 "一三五" 防御框架的映射
- `docs/BLOG_TOPICS.md` —— 12 篇配套博客选题
- `docs/ROADMAP.md` —— v0.1 → v1.0 路线图

[Unreleased]: https://github.com/SAMSUNGApple7/llm-redteam/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/SAMSUNGApple7/llm-redteam/releases/tag/v0.1.0
