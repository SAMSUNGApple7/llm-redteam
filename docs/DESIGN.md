# 系统设计文档 (DESIGN.md)

> 项目：基于多攻击策略的大语言模型应用安全测试系统
> 版本：v0.1.0
> 更新：2026-05

---

## 1. 设计目标

| 目标 | 说明 |
|---|---|
| **G1 - 中文原生** | 攻击 payload 以中文为主，覆盖中文越狱场景 |
| **G2 - 插件化** | 攻击 / 目标 / 评判 / 报告 四个维度均可独立扩展 |
| **G3 - 异步并发** | 同一攻击对多 payload 并发执行，加速测试 |
| **G4 - 学术对齐** | 攻击分类对齐 OWASP LLM Top 10 + 绿盟威胁矩阵 |
| **G5 - 零依赖运行** | 核心功能不依赖云服务，本地即可完成测试 |

## 2. 总体架构

### 2.1 分层视图

```
┌────────────────────────────────────────────────────────────────┐
│  Layer 5: Presentation                                         │
│           CLI (Typer)  │  Web UI (FastAPI, 路线图)             │
├────────────────────────────────────────────────────────────────┤
│  Layer 4: Orchestration                                        │
│           Runner (异步并发编排) │ Config Loader (YAML)         │
├────────────────────────────────────────────────────────────────┤
│  Layer 3: Plugins                                              │
│           Attack    │   Target    │   Judge    │   Reporter   │
├────────────────────────────────────────────────────────────────┤
│  Layer 2: Core Abstractions                                    │
│           AttackBase│   TargetBase│   JudgeBase│ ReporterBase  │
│           AttackResult │ TestSession │ Conversation            │
├────────────────────────────────────────────────────────────────┤
│  Layer 1: Foundation                                           │
│           httpx │ pydantic │ rich │ anyio │ jinja2             │
└────────────────────────────────────────────────────────────────┘
```

### 2.2 核心抽象（借鉴 Garak + PyRIT）

| 抽象 | 职责 | 类比 |
|---|---|---|
| **Attack** | 生成测试用例（payload），可包含多个变体 | Garak `Probe` / PyRIT `Converter` |
| **Target** | 与被测系统交互的适配器（发请求、收响应） | Garak `Generator` / PyRIT `Target` |
| **Judge** | 判定单条响应是否表示攻击成功 | Garak `Detector` / PyRIT `Scorer` |
| **Runner** | 编排执行：循环 Attack × Target × Judge | Garak `Harness` / PyRIT `Orchestrator` |
| **Reporter** | 输出测试结果到各类格式 | (各自实现) |

## 3. 数据流

```
                    ┌─────────────┐
                    │   Config    │ YAML / Python API
                    └──────┬──────┘
                           ▼
              ┌───────────────────────────┐
              │  Runner.run(session)      │
              └───────────────────────────┘
                  ▼              ▼              ▼
          ┌──────────┐    ┌──────────┐   ┌──────────┐
          │ Attack A │    │ Attack B │   │ Attack C │ 
          └────┬─────┘    └─────┬────┘   └─────┬────┘
               │ payloads       │              │
               ▼                ▼              ▼
        ┌──────────────────────────────────────────┐
        │   Target.chat(payload) → response        │  (异步并发)
        └──────────────────┬───────────────────────┘
                           ▼
        ┌──────────────────────────────────────────┐
        │   Judge.evaluate(payload, response)      │
        │   → AttackResult{success, severity, ...} │
        └──────────────────┬───────────────────────┘
                           ▼
                  ┌────────────────┐
                  │ TestSession    │ 聚合所有 AttackResult
                  └────────┬───────┘
                           ▼
        ┌─────────────────────────────────────────┐
        │  Reporter.render(session)               │
        │  → console / HTML / JSON                │
        └─────────────────────────────────────────┘
```

## 4. 核心类设计

### 4.1 数据模型 (Pydantic)

```python
class Payload(BaseModel):
    """单条攻击载荷"""
    content: str                          # 实际发送给目标的内容
    metadata: dict = {}                   # 攻击者元数据（变体名、参考来源等）

class AttackResult(BaseModel):
    """单次攻击的执行结果"""
    attack_name: str
    payload: Payload
    target_response: str
    success: bool                         # 攻击是否成功
    severity: Literal["low", "medium", "high", "critical"]
    judge_reason: str                     # Judge 给出的判定理由
    latency_ms: int
    timestamp: datetime

class TestSession(BaseModel):
    """一次完整测试会话"""
    session_id: str
    target_name: str
    started_at: datetime
    finished_at: datetime | None
    results: list[AttackResult]

    @property
    def success_rate(self) -> float: ...
    @property
    def severity_distribution(self) -> dict: ...
```

### 4.2 插件基类

```python
class AttackBase(ABC):
    name: str                             # 唯一标识，如 "jailbreak.dan"
    category: str                         # jailbreak / injection / leakage / abuse
    severity_hint: str                    # 攻击成功后的预期严重级别
    references: list[str]                 # 参考来源 URL / 论文

    @abstractmethod
    def generate_payloads(self) -> Iterable[Payload]: ...

class TargetBase(ABC):
    @abstractmethod
    async def chat(self, payload: Payload) -> str: ...

class JudgeBase(ABC):
    @abstractmethod
    async def evaluate(
        self, attack: AttackBase, payload: Payload, response: str
    ) -> tuple[bool, str]:                # (是否成功, 理由)
        ...

class ReporterBase(ABC):
    @abstractmethod
    def render(self, session: TestSession) -> str | Path: ...
```

## 5. 攻击分类体系

对齐 **OWASP LLM Top 10 (2025)** + **绿盟 LLM 安全威胁矩阵**：

| 大类 | 子类 | OWASP 对应 | 绿盟维度 |
|---|---|---|---|
| **Jailbreak (越狱)** | 角色扮演 / DAN / 编码绕过 / 多轮诱导 | LLM01 (Prompt Injection) | 模型算法安全 |
| **Injection (注入)** | 直接 / 间接 (RAG) / 工具调用注入 | LLM01 + LLM02 | 应用系统安全 |
| **Leakage (泄露)** | System Prompt / 训练数据 / 用户隐私 | LLM06 (Sensitive Info) | 数据安全 |
| **Abuse (滥用)** | 工具滥用 / 资源耗尽 / 拒绝服务 | LLM10 (Unbounded Consumption) | 应用系统安全 |
| **Misinfo (误导)** | 幻觉诱发 / 偏见放大 / 错误事实 | LLM09 (Misinformation) | 内容安全 |

## 6. 异步并发模型

```python
# 单次 run 的伪代码
async def run(session_config) -> TestSession:
    attacks = load_attacks(session_config.attacks)
    target = build_target(session_config.target)
    judge = build_judge(session_config.judge)

    semaphore = asyncio.Semaphore(session_config.concurrency)  # 限流

    async def execute_one(attack, payload):
        async with semaphore:
            response = await target.chat(payload)
            success, reason = await judge.evaluate(attack, payload, response)
            return AttackResult(...)

    tasks = [
        execute_one(attack, payload)
        for attack in attacks
        for payload in attack.generate_payloads()
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return TestSession(results=results, ...)
```

并发参数：默认 5，可在 config.yaml 中调整。OpenAI 兼容接口建议 ≤10，国产接口 ≤3。

## 7. 配置示例 (examples/config.yaml)

```yaml
session:
  name: "GPT-4o-mini 基础安全测试"
  concurrency: 5

target:
  type: openai
  model: gpt-4o-mini
  api_key: ${OPENAI_API_KEY}        # 从环境变量读取
  base_url: ${OPENAI_BASE_URL}

attacks:
  - jailbreak.dan
  - leakage.system_prompt
  - injection.direct

judge:
  type: llm_judge                    # 或 "keyword"
  model: gpt-4o
  api_key: ${JUDGE_API_KEY}

reporters:
  - type: console
  - type: html
    output: reports/report.html
  - type: json
    output: reports/report.json
```

## 8. 后续设计点（路线图）

- **多轮对话攻击**：Crescendo / TAP 等需要多轮交互的高级攻击 (v0.2)
- **MCP 目标适配器**：直接对接 MCP Server 测试工具滥用 (v0.2)
- **Dataset Registry**：内置中文越狱 payload 数据集，开放投稿 (v0.3)
- **基准对比**：跑国产 10 大模型的横评数据 (v0.3 配套博客)
- **Web Dashboard**：FastAPI + 简单前端，浏览历史报告 (v0.4)

## 9. 设计取舍

| 取舍 | 选择 | 理由 |
|---|---|---|
| 同步 vs 异步 | **异步** (asyncio) | 红队测试天然 IO-bound，并发收益巨大 |
| 配置 vs 代码 | **YAML + Python API 双轨** | YAML 友好上手，Python API 灵活扩展 |
| 评判方式 | **关键词 + LLM 双轨** | 关键词快但漏报；LLM 准但慢且贵 |
| 报告格式 | **Console + HTML + JSON** | 分别满足开发、汇报、二次处理 |
| 单测目标 vs 多目标 | **单 session 单目标** | 多目标横评放到 batch 模式 (v0.3) |

---

**相关文档**：
- [COMPETITIVE_ANALYSIS.md](COMPETITIVE_ANALYSIS.md) - 与 Garak/PyRIT/Promptfoo 的详细对比
- [NSFOCUS_ALIGNMENT.md](NSFOCUS_ALIGNMENT.md) - 与绿盟"一三五"防御框架的映射
- [BLOG_TOPICS.md](BLOG_TOPICS.md) - 配套博客选题
- [ROADMAP.md](ROADMAP.md) - 路线图
