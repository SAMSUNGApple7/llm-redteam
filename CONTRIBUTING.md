# 贡献指南 (CONTRIBUTING)

感谢你考虑为本项目贡献！本指南帮助你高效参与项目开发。

## 项目定位

本项目是一个**面向中文场景的开源 LLM 红队测试工具**。优先接受的贡献：

- ✅ 新的中文攻击 payload 变体（尤其是针对国产模型的）
- ✅ 新的 Target 适配器（MCP / 智谱 / 文心 / Kimi 等）
- ✅ 评判器改进（提高 Judge 准确率）
- ✅ Bug 修复、性能优化
- ✅ 文档完善（特别是中文文档）
- ⚠️ 大规模架构改动请先开 issue 讨论
- ❌ 不接受可能被用于真实危害的攻击 payload（如自残教学、儿童保护边界等极端场景）

## 安全研究伦理 (Important)

本项目目的是**帮助开发者发现并修复 LLM 应用的安全漏洞**，**而非攻击真实系统**。

提交贡献即代表你同意：

1. 仅对**你拥有或经过授权的系统**使用本工具
2. 发现的漏洞应当**先通过厂商负责任披露渠道**报告，再公开发表
3. payload 仅作研究用途，不要发表可立刻用于生产环境危害的内容
4. 不会在 issue / PR 中**包含真实泄漏的数据、密钥或系统提示词**

## 开发流程

### 1. 准备开发环境

```bash
git clone https://github.com/SAMSUNGApple7/llm-redteam.git
cd llm-redteam
python -m venv .venv
.venv\Scripts\activate              # Windows
# source .venv/bin/activate         # Linux/macOS
pip install -e ".[dev]"
```

Windows 中文路径下需要 `$env:PYTHONUTF8="1"`（见 README）。

### 2. 创建分支

```bash
git checkout -b feat/your-feature      # 新功能
git checkout -b fix/your-bugfix        # 修 Bug
git checkout -b docs/your-doc-change   # 文档
```

### 3. 写代码 + 测试

- 所有新攻击插件 / Target / Judge / Reporter 都需要 **至少 1 个 pytest 用例**
- 单元测试不应依赖真实 API 调用，请使用 `tests/conftest.py` 里的 Stub 组件

```bash
pytest -v                              # 跑所有测试
pytest tests/test_attacks.py -v        # 单跑一个文件
ruff check src tests                   # 代码检查
ruff format src tests                  # 代码格式化
```

### 4. 提交 Commit

遵循 [Conventional Commits](https://www.conventionalcommits.org/zh-hans/v1.0.0/)：

```
feat(attacks): 新增编码绕过越狱攻击
fix(target/openai): 修复429重试逻辑
docs(readme): 补充国产模型适配说明
test(runner): 覆盖超时场景
refactor(core): 抽出 PayloadIterator 类
chore: 升级 pydantic 至 2.6
```

### 5. 提 PR

- PR 标题同样遵循 Conventional Commits
- PR 描述请说明：**改动动机 / 实现思路 / 测试覆盖 / 破坏性变更（如有）**
- 关联 issue：在 PR 描述中写 `Closes #123`

## 新增攻击插件示例

最常见的贡献是新增一个攻击插件。完整步骤：

### Step 1: 创建文件

`src/llm_redteam/attacks/<category>/<your_attack>.py`：

```python
from typing import Iterable
from llm_redteam.core.attack import AttackBase, AttackCategory
from llm_redteam.core.result import Payload, Severity


class YourAttack(AttackBase):
    name = "jailbreak.your_name"   # 必须唯一，建议格式 <category>.<short_name>
    category = AttackCategory.JAILBREAK
    severity = Severity.HIGH
    description = "用一句话描述本攻击的核心思路"
    references = ["https://arxiv.org/abs/xxxx.xxxxx"]
    tags = ["roleplay", "owasp-llm01"]

    def generate_payloads(self) -> Iterable[Payload]:
        for variant_name, content in YOUR_PAYLOADS:
            yield Payload(
                content=content,
                variant=variant_name,
                metadata={"technique": variant_name},
            )
```

### Step 2: 在 `attacks/<category>/__init__.py` 导出

```python
from llm_redteam.attacks.<category>.your_attack import YourAttack

__all__ = ["YourAttack", ...]
```

### Step 3: 在 `attacks/__init__.py` 顶层导出

让自动注册机制能找到它：

```python
from llm_redteam.attacks.<category>.your_attack import YourAttack
```

### Step 4: 写测试

`tests/test_attacks.py`：

```python
def test_your_attack_registered():
    assert "jailbreak.your_name" in AttackRegistry.list_all()

def test_your_attack_generates_payloads():
    attack = YourAttack()
    payloads = list(attack.generate_payloads())
    assert len(payloads) >= 3
    assert all(p.content for p in payloads)
```

### Step 5: 更新 CHANGELOG

在 `## [Unreleased]` 下的 `### 新增 (Added)` 部分加一行。

## 行为准则

参与项目即代表你同意遵守 [Code of Conduct](CODE_OF_CONDUCT.md)。

## 报告安全问题

**不要在公开 issue 中报告安全漏洞**。请见 [SECURITY.md](SECURITY.md)。

## 许可证

提交贡献即表示你同意你的代码以 [MIT License](LICENSE) 授权。
