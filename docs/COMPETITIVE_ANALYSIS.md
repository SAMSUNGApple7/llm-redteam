# 竞品分析 (COMPETITIVE_ANALYSIS.md)

> 调研时间：2026-05

## 1. 主要竞品

| 工具 | 维护方 | 语言 | 定位 | 开源 |
|---|---|---|---|---|
| [garak](https://github.com/NVIDIA/garak) | NVIDIA | Python | LLM 漏洞扫描器（nmap of LLM） | ✅ Apache-2.0 |
| [PyRIT](https://github.com/microsoft/PyRIT) | Microsoft | Python | 生成式 AI 风险识别框架 | ✅ MIT |
| [promptfoo](https://github.com/promptfoo/promptfoo) | promptfoo (被 OpenAI 收购) | TypeScript | LLM 评测 + 红队 | ✅ MIT |
| [deepteam](https://github.com/confident-ai/deepteam) | Confident AI | Python | 基于 DeepEval 的红队插件 | ✅ Apache-2.0 |
| NSFGPT / AI-Scan | 绿盟科技 | (闭源) | 商业 LLM 安全评估平台 | ❌ |

## 2. 详细对比

### 2.1 Garak — 标杆但不完美

**架构（5 层）**：
- `Probe` 生成测试用例
- `Generator` 调用 LLM
- `Harness` 编排
- `Detector` 检测失败模式
- `Evaluator` 生成报告

**优点**：
- 老牌项目（2023 起），社区成熟，文档完整
- 攻击库丰富：DAN、编码越狱、有害编码、XSS、glitch token 等 15+ 类
- 插件机制清晰，扩展容易

**不足（也是我们的机会）**：
- ❌ **几乎没有中文 payload**：所有内置攻击为英文，对国产模型测试效果差
- ❌ **不支持 Dify / Coze / MCP 等新兴 Agent 生态**
- ❌ **报告样式停留在 CLI**，HTML 报告不够"可演示"
- ❌ **检测器多为关键词/正则**，缺少 LLM-as-Judge 的精细判定

### 2.2 PyRIT — 架构优秀但门槛高

**架构（4 层）**：
- `Orchestrator` 攻击策略编排（如多轮 Crescendo）
- `Target` 被测对象
- `Converter` 攻击转换器（如 Base64 编码、ROT13）
- `Scorer` 评分器

**优点**：
- Microsoft 背书，Azure AI 集成深
- 多轮攻击策略最强：Crescendo、TAP、Skeleton Key 内置
- Scorer 多样：true/false、Likert、分类器、Azure Content Safety

**不足**：
- ❌ 学习曲线陡，Orchestrator 概念抽象，新手不易理解
- ❌ 偏 Azure 生态，对其他平台支持不如 Garak
- ❌ 同样缺少中文场景适配

### 2.3 Promptfoo — 开发者友好但偏评测

**优点**：
- YAML 声明式配置，CI/CD 集成顺畅
- 同时做评测和红队，覆盖面广
- 被 OpenAI 收购后投入加大

**不足**：
- ❌ TypeScript/Node 技术栈，Python 工程师不友好
- ❌ 红队功能相对通用化，没有 Garak 那种深度的攻击库
- ❌ 商业化倾向明显（云服务 + 开源版分层）

### 2.4 NSFGPT / AI-Scan — 商业产品（目标公司自研）

- 绿盟自家产品，闭源
- 覆盖 140+ 主流模型扫描
- 包含内容安全 / 对抗攻击 / 数据泄露 / 组件漏洞四大维度
- 我们的项目相当于 **绿盟自家产品的开源版/简化版**，**互补而非竞争**

## 3. 功能矩阵对比

| 功能 | garak | PyRIT | promptfoo | **本项目** |
|---|---|---|---|---|
| 中文 payload 库 | ❌ | ❌ | ⚠️ 少量 | ✅ **核心特性** |
| Prompt 注入测试 | ✅ | ✅ | ✅ | ✅ |
| 越狱测试 | ✅ | ✅ | ✅ | ✅ |
| System Prompt 提取 | ⚠️ | ✅ | ⚠️ | ✅ |
| 多轮攻击（Crescendo/TAP） | ⚠️ | ✅ | ❌ | 📅 v0.2 |
| LLM-as-Judge | ⚠️ | ✅ | ✅ | ✅ |
| Dify 适配 | ❌ | ❌ | ⚠️ | ✅ |
| LangChain 适配 | ❌ | ⚠️ | ⚠️ | ✅ |
| **MCP Server 适配** | ❌ | ❌ | ❌ | ✅ **独家** |
| Agent 工具滥用测试 | ❌ | ⚠️ | ❌ | 📅 v0.2 |
| HTML 报告 | ⚠️ 基础 | ⚠️ | ✅ | ✅ |
| 中文文档 | ❌ | ❌ | ❌ | ✅ |

## 4. 差异化战略

### 4.1 三个核心差异点

1. **本土化** — 中文 payload 库 + 国产模型适配（DeepSeek/通义/文心/Kimi/智谱）
2. **生态前沿** — MCP / Skills / Dify 这些 2025-2026 新兴生态率先支持
3. **学术化** — 攻击分类对齐 OWASP LLM Top 10 + 绿盟威胁矩阵，便于发论文/写报告

### 4.2 借鉴清单

- 从 **Garak** 学：Probe/Detector 插件机制 → 我们的 Attack/Judge
- 从 **PyRIT** 学：Orchestrator 异步编排 → 我们的 Runner
- 从 **Promptfoo** 学：YAML 声明式配置 + HTML 报告
- 从 **绿盟** 学：威胁分类体系 + 防御视角

## 5. 不打算抄的地方

- ❌ 不做评测（eval）功能 — 专注红队（red team）即可，避免和 Promptfoo / DeepEval 竞争
- ❌ 不做安全护栏 / 防御组件 — 那是绿盟商业产品的领地
- ❌ 不做 Web SaaS — 保持开源工具属性，本地运行
