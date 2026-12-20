# network_optimizer

🔧 网络延迟优化 Agent (Network Optimizer) 5 层诊断模型 快速开始 诊断一个网站 python -m network_optimizer https://example.com 生成版本化 JSON 报告 python -m network_optimizer https://example.com --json 2>/dev/null 多轮采样统计 (10 轮) python -m network_optimizer https://example.com --multi 10 预览优化 python -m network_optimizer https://example.com --optimize --dry-run

## 用途与 Target 判定

开发者工具（已归档）；一般不做穿戴双 Target

- 移动端：不适用
- 智能硬件：不适用

## 目标平台

不按消费级「手机+智能硬件」双 Target 强求。

## 命令

```bash
# 见 README；归档工程以只读/小修为主
```

## 状态

Wave 1 NetOps 底座改造中。测试只用 pytest；mutating 命令必须支持 `--dry-run`。

## 助手约束

- Loop：先定可验证 Done 与停止条件；每切片过验证环；失败回灌；详见 docs/LOOP_ENGINEERING.md
- Harness：遵循根 AGENTS「Harness Engineering」；Guide=本文件，Sensor=测试/CI；同类失误二次须沉淀规则或测试（棘轮）。详见 docs/HARNESS_ENGINEERING.md
- 遵循仓库根 `/Users/skat/AGENTS.md` 与本文件的用途判定
- 可选 Target 可搁置；不适用形态不要硬加
- 改动聚焦；公共逻辑抽离复用
