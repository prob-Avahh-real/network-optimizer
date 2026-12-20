#!/usr/bin/env python3
"""
网络延迟优化 Agent — CLI 入口

Usage:
    python -m network_optimizer https://example.com         # 单次诊断
    python -m network_optimizer https://example.com --multi 5  # 5轮采样统计
    python -m network_optimizer https://example.com --json      # JSON 输出
    python -m network_optimizer https://example.com --md report.md  # 导出 Markdown 报告
    python -m network_optimizer https://example.com --optimize  # 诊断 + 自动优化
    python -m network_optimizer https://example.com --optimize --dry-run  # 预览优化
    python -m network_optimizer https://example.com --target-50ms  # 每环50ms目标分析
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from urllib.parse import urlparse

from . import __version__
from .configgen import ConfigParamError, params_from_target
from .core import NetworkProfile
from .layers import (
    application_diagnose,
    dns_diagnose,
    http_diagnose,
    monitoring_diagnose,
    tcp_tls_diagnose,
)
from .metrics import MetricSnapshot, MetricsStore
from .optimizer import (
    generate_server_configs,
    optimize_dns_client,
    optimize_http_client,
    optimize_tcp_client,
)
from .report import (
    generate_markdown_report,
    print_findings_detail,
    print_metrics,
    print_summary,
)
from .report.json_report import build_json_report


def run_single_diagnosis(target: str) -> NetworkProfile:
    """Run a single round of diagnosis across all layers."""
    profile = NetworkProfile(target=target)

    print("\r  诊断 Layer 1: DNS 解析层...", end="", flush=True, file=sys.stderr)
    profile.layers.append(dns_diagnose(target))

    print("\r  诊断 Layer 2: TCP/TLS 连接层...", end="", flush=True, file=sys.stderr)
    profile.layers.append(tcp_tls_diagnose(target))

    print("\r  诊断 Layer 3: HTTP/传输层...", end="", flush=True, file=sys.stderr)
    profile.layers.append(http_diagnose(target))

    print("\r  诊断 Layer 4: 应用层...", end="", flush=True, file=sys.stderr)
    profile.layers.append(application_diagnose(target))

    print("\r  诊断 Layer 5: 监测层...", end="", flush=True, file=sys.stderr)
    profile.layers.append(monitoring_diagnose(target, profile.layers))

    print("\r", end="", file=sys.stderr)
    return profile


def run_multi_round(target: str, rounds: int = 5) -> tuple[NetworkProfile, MetricsStore]:
    """Run multiple diagnosis rounds and accumulate metrics."""
    store = MetricsStore()
    last_profile = None

    for i in range(rounds):
        print(f"\r  第 {i+1}/{rounds} 轮采样...", end="", flush=True, file=sys.stderr)
        profile = run_single_diagnosis(target)
        last_profile = profile

        snap = MetricSnapshot()
        for layer in profile.layers:
            name = layer.layer_name.lower()
            dur = layer.duration_ms
            if "dns" in name:
                snap.dns_ms = dur
            elif "tcp" in name or "tls" in name:
                snap.tcp_ms = max(snap.tcp_ms, dur)
            elif "http" in name:
                snap.http_ms = dur

        snap.total_ms = profile.total_duration_ms
        store.record(snap)

        if i < rounds - 1:
            time.sleep(0.5)

    print("\r", end="", file=sys.stderr)
    return last_profile, store


def _normalize_target(raw: str) -> str:
    target = raw.strip()
    if not target:
        raise ConfigParamError("target must not be empty")
    if not target.startswith("http://") and not target.startswith("https://"):
        target = f"https://{target}"
    parsed = urlparse(target)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ConfigParamError(f"invalid target URL: {raw!r}")
    return target


def _validate_cli_args(args: argparse.Namespace) -> None:
    if args.multi < 1:
        raise ConfigParamError("--multi must be >= 1")
    if args.gzip_level is not None and not 1 <= args.gzip_level <= 9:
        raise ConfigParamError("--gzip-level must be between 1 and 9")
    if args.dry_run and args.target_50ms:
        # 50ms mode currently forces --optimize; dry-run still allowed.
        pass
    if args.output is not None and not str(args.output).strip():
        raise ConfigParamError("--output must not be empty")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="netopt",
        description="网络延迟优化 Agent — 5层诊断 + 自动优化，全面提升网络性能",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  netopt https://example.com          # 诊断目标网站
  netopt https://api.example.com --multi 10  # 10轮采样统计
  netopt https://example.com --optimize      # 诊断 + 自动优化 + 生成配置
  netopt https://example.com --optimize --dry-run  # 预览优化，不改系统/不写配置
  netopt https://example.com --output /tmp/  # 指定配置输出目录
  netopt https://example.com --json    # 版本化 JSON 诊断报告
  netopt https://example.com --md report.md  # 导出 Markdown 报告
  netopt https://example.com --quiet   # 仅输出摘要
  netopt https://example.com --target-50ms   # 每环50ms目标诊断
        """,
    )
    parser.add_argument("target", help="目标 URL 或域名 (如 https://example.com)")
    parser.add_argument("--multi", "-m", type=int, default=1, metavar="N",
                        help="多轮采样次数 (默认: 1, 建议: 5-20)")
    parser.add_argument("--optimize", "-O", action="store_true",
                        help="诊断后自动应用客户端优化并生成服务端配置")
    parser.add_argument("--dry-run", action="store_true",
                        help="安全护栏: 预览 mutating 操作，不改系统、不写配置文件")
    parser.add_argument("--output", "-o", metavar="DIR", default="netopt_output",
                        help="服务端配置文件输出目录 (默认: ./netopt_output)")
    parser.add_argument("--domain", metavar="HOST",
                        help="生成配置使用的域名 (默认从 target 解析)")
    parser.add_argument("--gzip-level", type=int, metavar="N",
                        help="Nginx gzip 压缩级别 1-9 (默认: 6)")
    parser.add_argument("--brotli", action="store_true",
                        help="在生成的 Nginx 配置中启用 Brotli 指令")
    parser.add_argument("--json", "-j", action="store_true",
                        help="以版本化 JSON schema 输出诊断报告")
    parser.add_argument("--md", metavar="FILE",
                        help="导出 Markdown 报告到指定文件")
    parser.add_argument("--quiet", "-q", action="store_true",
                        help="仅输出诊断摘要")
    parser.add_argument("--target-50ms", action="store_true",
                        help="以每环50ms为目标进行诊断和差距分析")
    parser.add_argument("--version", "-V", action="version",
                        version=f"%(prog)s {__version__}")

    args = parser.parse_args()

    try:
        target = _normalize_target(args.target)
        _validate_cli_args(args)
        gzip_level = 6 if args.gzip_level is None else args.gzip_level
        config_params = params_from_target(
            target,
            domain=args.domain,
            gzip_comp_level=gzip_level,
            enable_brotli=args.brotli,
        )
    except ConfigParamError as exc:
        parser.error(str(exc))

    if args.target_50ms:
        args.optimize = True
        args.quiet = True

    mode_label = "单次诊断"
    if args.multi > 1:
        mode_label = f"多轮统计 ({args.multi} 次)"
    if args.target_50ms:
        mode_label = "🎯 每环50ms目标分析"
    elif args.optimize:
        mode_label += " + 自动优化"
    if args.dry_run:
        mode_label += " + dry-run"

    print(
        f"\n🔧 网络延迟优化 Agent v{__version__}\n"
        f"   目标: {target}\n"
        f"   模式: {mode_label}\n",
        file=sys.stderr,
    )

    print("  ⏳ Phase 1/2: 诊断中...", file=sys.stderr)
    if args.multi > 1:
        final_profile, store = run_multi_round(target, args.multi)
    else:
        final_profile = run_single_diagnosis(target)
        store = None

    score_before = final_profile.health_score
    total_before = final_profile.total_duration_ms

    optimization_results = []
    planned_actions: list[str] = []
    output_dir = None
    optimization_applied = False

    if args.optimize:
        print("  ⚡ Phase 2/2: 自动优化中...", file=sys.stderr)
        if args.dry_run:
            print("     ↳ dry-run: 跳过客户端 mutating 变更", file=sys.stderr)

        print("     ↳ 客户端 DNS 优化...", file=sys.stderr)
        optimization_results.extend(optimize_dns_client(dry_run=args.dry_run))

        print("     ↳ 客户端 TCP 优化...", file=sys.stderr)
        optimization_results.extend(optimize_tcp_client(dry_run=args.dry_run))

        print("     ↳ 客户端 HTTP 优化...", file=sys.stderr)
        optimization_results.extend(optimize_http_client(dry_run=args.dry_run))

        findings_summ = {"warn": [], "critical": []}
        for layer in final_profile.layers:
            for finding in layer.findings:
                if finding.severity.value in ("warn", "critical"):
                    findings_summ[finding.severity.value].append(
                        f"{layer.layer_name}: {finding.check}"
                    )
        config_params.findings_warn = findings_summ["warn"]
        config_params.findings_critical = findings_summ["critical"]

        print("     ↳ 生成服务端配置文件...", file=sys.stderr)
        output_dir = args.output
        optimization_results.extend(
            generate_server_configs(
                output_dir,
                findings_summ,
                target=target,
                params=config_params,
                dry_run=args.dry_run,
            )
        )
        planned_actions = [result.details for result in optimization_results]

        if args.dry_run:
            print("     ↳ dry-run: 跳过重新诊断", file=sys.stderr)
        else:
            print("     ↳ 重新诊断验证优化效果...", file=sys.stderr)
            if args.multi > 1:
                after_profile, after_store = run_multi_round(target, args.multi)
            else:
                after_profile = run_single_diagnosis(target)
                after_store = None
            final_profile = after_profile
            store = after_store
            optimization_applied = True

    optimization_block = None
    if args.optimize:
        optimization_block = {
            "requested": True,
            "applied": optimization_applied,
            "dry_run": bool(args.dry_run),
            "output_dir": output_dir,
            "planned_actions": planned_actions,
        }

    if args.json:
        report = build_json_report(
            final_profile,
            store,
            dry_run=bool(args.dry_run),
            optimization=optimization_block,
        )
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        if not args.quiet:
            print_findings_detail(final_profile)
            if store:
                print_metrics(store)
        print_summary(final_profile, store)

    if optimization_results:
        applied = [r for r in optimization_results if r.category == "client" and r.applied]
        failed = [r for r in optimization_results if r.category == "client" and not r.applied]
        configs = [r for r in optimization_results if r.category == "server-config"]

        print(f"\n{'=' * 70}")
        print("  ⚡ 优化结果" + (" (dry-run)" if args.dry_run else ""))
        print(f"{'=' * 70}")
        if not args.dry_run:
            print("\n  📊 对比:")
            print(f"     优化前: 评分 {score_before}/100, 总耗时 {total_before:.1f}ms")
            print(
                f"     优化后: 评分 {final_profile.health_score}/100, "
                f"总耗时 {final_profile.total_duration_ms:.1f}ms"
            )
            if total_before > 0:
                delta = total_before - final_profile.total_duration_ms
                pct = abs(delta) / total_before * 100
                direction = "↓" if delta >= 0 else "↑"
                print(f"     变化:   {direction}{abs(delta):.1f}ms ({pct:.0f}%)")

        print(f"\n  🖥 客户端优化 ({len(applied)}/{len(applied)+len(failed)} 项已应用):")
        for result in applied:
            print(f"    ✓ {result.name}: {result.details[:80]}")
        for result in failed:
            print(f"    ✗ {result.name}: {result.details[:80]}")

        if configs:
            verb = "将生成" if args.dry_run else "已生成"
            print(f"\n  🔧 {verb} {len(configs)} 个服务端配置文件:")
            for result in configs:
                if result.config_file:
                    print(f"    📄 {result.config_file}")
                    print(f"       {result.details[:80]}")

            if not args.dry_run:
                print("\n  📋 下一步:")
                print(f"    1. 查看配置文件: ls {output_dir}/")
                print(
                    f"    2. 将 Nginx 配置合并到服务器: "
                    f"scp {output_dir}/nginx-*.conf your-server:/etc/nginx/"
                )
                print("    3. 将 HTML hints 加入前端模板")
                print(f"    4. 阅读部署清单: cat {output_dir}/CHECKLIST.md")
                print(f"    5. 部署完成后重新验证: netopt {target} --optimize")

    if args.target_50ms:
        print_target_50ms_report(final_profile)
        sys.exit(0)

    if args.md:
        md_content = generate_markdown_report(final_profile, store)
        with open(args.md, "w", encoding="utf-8") as handle:
            handle.write(md_content)
        print(f"\n📄 报告已导出: {args.md}", file=sys.stderr)

    if final_profile.health_score < 50:
        sys.exit(2)
    if final_profile.health_score < 80:
        sys.exit(1)
    sys.exit(0)


def print_target_50ms_report(profile: NetworkProfile) -> None:
    """打印面向每环50ms目标的差距分析报告"""

    dns_ms = tcp_ms = tls_ms = http_ms = 0.0
    for layer in profile.layers:
        name = layer.layer_name.lower()
        dur = layer.duration_ms
        if "dns" in name:
            dns_ms = dur
        elif "tcp" in name:
            tcp_ms = dur
        elif "http" in name:
            http_ms = dur
        if "tcp" in name:
            for finding in layer.findings:
                if finding.check == "TLS 握手耗时":
                    tls_ms = float(finding.value.replace("ms", "").split()[0])

    dns_budget = 50
    tcp_budget = 30
    tls_budget = 50
    http_budget = 50

    def bar(actual, budget, width=20):
        ratio = min(actual / budget if budget > 0 else 1.0, 2.0)
        filled = int(ratio * width / 2)
        filled = max(1, min(filled, width))
        return "█" * filled + "░" * (width - filled)

    def status(actual, budget, client_controllable):
        if client_controllable and actual <= budget:
            return "✅ 达标"
        if client_controllable:
            return "📱 已优化（物理限制）"
        return "🔒 服务端控制"

    print(f"""
╔══════════════════════════════════════════════════════════════╗
║  🎯 每环 50ms 目标 — 差距分析报告                            ║
╠══════════════════════════════════════════════════════════════╣
║  目标: 每环延迟 ≤ 50ms                                       ║
╚══════════════════════════════════════════════════════════════╝

{'环':<12} {'现状':>8} {'目标':>6} {'差距':>6} {'状态':<22} {'进度'}
{'─' * 12} {'─' * 8} {'─' * 6} {'─' * 6} {'─' * 22} {'─' * 20}
{"DNS 解析":<12} {dns_ms:>6.0f}ms {"50ms":>6} {"+" if dns_ms > 50 else ""}{abs(dns_ms - 50):.0f}ms {status(dns_ms, dns_budget, True):<22} {bar(dns_ms, dns_budget)}
{"TCP 握手":<12} {tcp_ms:>6.0f}ms {"30ms":>6} {"+" if tcp_ms > 30 else ""}{abs(tcp_ms - 30):.0f}ms {'📱 物理RTT限制':<21} {bar(tcp_ms, tcp_budget)}
{"TLS 握手":<12} {tls_ms:>6.0f}ms {"50ms":>6} {"+" if tls_ms > 50 else ""}{abs(tls_ms - 50):.0f}ms {'📱 含TCP RTT':<21} {bar(tls_ms, tls_budget)}
{"HTTP TTFB":<12} {http_ms:>6.0f}ms {"50ms":>6} {"+" if http_ms > 50 else ""}{abs(http_ms - 50):.0f}ms {'🔒 服务端控制':<19} {bar(http_ms, http_budget)}

{'─' * 70}
当前评分: {profile.health_score}/100 → 目标 100/100 (每环50ms)
差距:    TCP/TLS 受物理RTT限制，服务端优化后可达。
""")


if __name__ == "__main__":
    main()
