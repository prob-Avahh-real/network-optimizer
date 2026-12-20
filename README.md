# 🔧 网络延迟优化 Agent (Network Optimizer)

> 基于 5 层诊断方法论，全自动分析和优化网络延迟的 CLI 工具。Wave 1 起同时作为 NetOps Suite 底座：参数化配置生成、版本化 JSON 报告、`--dry-run` 安全护栏，以及吸收后的部署 / 字体 / VPS 脚本。

## 5 层诊断模型

| 层级 | 名称 | 诊断重点 | 关键指标 |
|------|------|----------|----------|
| L1 | DNS 解析层 | DNS 耗时、缓存命中、CDN 节点分布、预解析 | <50ms |
| L2 | TCP/TLS 连接层 | 握手耗时、Keep-Alive 复用、TFO、TLS 版本 | <80ms |
| L3 | HTTP/传输层 | HTTP 版本、压缩、缓存头、响应体积 | <200ms |
| L4 | 应用层 | Resource Hints、懒加载、预取、数据格式 | 请求数/体积 |
| L5 | 监测层 | 性能预算、RUM、合成监测、告警阈值 | P95 趋势 |

## 快速开始

```bash
# 诊断一个网站
python -m network_optimizer https://example.com

# 生成版本化 JSON 报告 (schema netops.diagnostic-report.v1)
python -m network_optimizer https://example.com --json 2>/dev/null

# 多轮采样统计 (10 轮)
python -m network_optimizer https://example.com --multi 10

# 导出 Markdown 报告
python -m network_optimizer https://example.com --md report.md

# 预览优化，不改系统、不写配置
python -m network_optimizer https://example.com --optimize --dry-run

# 诊断 + 生成参数化服务端配置
python -m network_optimizer https://shop.example --optimize --domain shop.example --gzip-level 5
```

## 输出示例

```
🔧 网络延迟优化 Agent v0.2.0

── Layer 1: DNS 解析层 (12.0ms)
  ✓ 解析耗时: 12.0ms (预算 <50ms)
  ✓ CDN 多节点: 4 个 IP
  ⚠ 预解析建议: 可选

── Layer 2: TCP/TLS 连接层 (45.0ms)
  ✓ TCP 握手耗时: 15.0ms
  ✓ TLS 握手耗时: 30.0ms (TLS 1.3)
  ⚠ TCP Fast Open: 未启用

📊 诊断摘要
  健康评分: 85/100 — 网络健康
  总耗时: 187.0ms
```

## 项目结构

```
network_optimizer/
├── network_optimizer/
│   ├── __init__.py          # 包入口 + 版本
│   ├── __main__.py          # CLI 主入口
│   ├── configgen.py         # 参数化 Jinja 配置生成器
│   ├── templates/           # Nginx / Cloudflare / HTML hints 模板
│   ├── schemas/             # 版本化 JSON 诊断报告 schema
│   ├── core/                # 数据模型
│   ├── layers/              # 5 层诊断
│   ├── metrics/             # 统计指标
│   ├── optimizer/           # 客户端优化 + 配置生成
│   └── report/              # 控制台 / Markdown / JSON 报告
├── scripts/
│   ├── deploy/              # 吸收自 home-scripts
│   ├── fonts/               # 吸收自 home-scripts
│   └── vps/                 # 吸收自 network-tools
├── test/                    # pytest
├── pyproject.toml
└── README.md
```

## 运维脚本

见 [scripts/README.md](scripts/README.md)。mutating 脚本支持 `--dry-run`，CI 对 shell 脚本运行 ShellCheck。

## 健康评分规则

- 基础分: 100
- 每个严重问题: -20
- 每个警告: -5
- ≥80: 网络健康 | 50-79: 建议优化 | <50: 需要立即优化
