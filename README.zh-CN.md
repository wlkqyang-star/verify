# Open Verify

**让 AI 输出携带自己的证据与验收记录。**

`结果 + 证据 + 测试 + 约束 + 置信度 + 可追溯过程`

[English](README.md) · [规范](docs/specification.md) · [威胁模型](docs/threat-model.md) · [Agent Skill](skill/open-verify/SKILL.md)

## 它解决什么问题

很多 AI 输出只有看起来完整的结论，却没有说明检查了什么、依赖了哪些假设、哪里仍不确定。Open Verify 用一个可移植的 JSON proof bundle 把结论和以下内容绑定在一起：

- 原始证据及其 SHA-256、大小和采集时间；
- 实际执行的测试、强制性、状态与独立 oracle；
- 明确约束及其满足、违反或未知状态；
- 由覆盖率、独立性、时效性和局限共同支撑的置信度；
- 具备哈希链的有序运行轨迹；
- 对完整 bundle 的最终封存哈希。

它检验证据包的完整性和内部一致性，但不会把不可信来源自动变成事实。涉及来源真实性时，仍应加入领域 oracle、签名、可信时间戳或透明日志。

## 快速开始

需要 Python 3.10 或更高版本，CLI 没有运行时第三方依赖。

```bash
python -m pip install .

open-verify scaffold proof.json --subject my-artifact --version 1.0.0
open-verify hash evidence/test-output.txt

# 运行真实验收、保存原始回执并更新 proof.json。
open-verify seal proof.json --root .
open-verify validate proof.json --root . --require-pass
open-verify summary proof.json --root .
```

验证仓库自带示例：

```bash
open-verify validate examples/minimal/proof.json \
  --root examples/minimal --require-pass
```

## 决策语义

- `PASS`：全部声明均已验证并有证据；强制测试通过；全部约束满足；至少一个独立 oracle 通过；文件、轨迹和 bundle 哈希一致。
- `FAIL`：存在被否定的声明、失败的强制测试或被违反的约束。
- `INCONCLUSIVE`：证据缺失、测试无效或未运行、约束未知，或置信度不足。

测试目标启动前的基础设施错误属于 `invalid`，不能伪装成产品测试失败。文件存在、日志中的成功字样或一次零退出码都不足以单独证明成功。

## Skill 与协议

`skill/open-verify/` 遵循开放的 Agent Skills 目录格式，可复制到兼容的 skills 目录；它并非 CLI 的运行前提。规范结构位于 `schema/open-verify-proof-v1.schema.json`，跨字段规则见 [完整规范](docs/specification.md)。

## 开发与验收

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
python -m json.tool schema/open-verify-proof-v1.schema.json >/dev/null
```

仓库自身的发布也会生成 proof bundle，并经过两次干净复验、同目录重复运行、隔离安装、隐私扫描与压缩包完整性检查。

## 许可证

Apache-2.0，详见 [LICENSE](LICENSE) 与 [NOTICE](NOTICE)。
