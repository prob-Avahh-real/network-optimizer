"""Auto-optimization engine — applies client-side fixes + generates server configs.

Client-side fixes (applied automatically):
  1. DNS: configure fast resolvers (Cloudflare/Google), enable caching
  2. TCP: enable TCP Fast Open, BBR congestion control
  3. HTTP/HTTPS: connection pooling recommendations

Server-side configs (generated as files):
  - nginx-gzip.conf     — gzip/brotli compression
  - nginx-cache.conf    — Cache-Control / ETag / conditional requests
  - nginx-http2.conf    — HTTP/2 + keepalive tuning
  - html-hints.html     — <link> dns-prefetch / preconnect / preload snippets
  - cloudflare.json     — Cloudflare optimization settings
"""

import platform
import subprocess
from dataclasses import dataclass

from ..configgen import ConfigParams, params_from_target, write_configs


@dataclass
class OptimizerResult:
    """Result of running an optimization."""
    name: str
    category: str          # "client" | "server-config" | "recommendation"
    applied: bool
    details: str
    config_file: str | None = None


def _check_sudo() -> bool:
    """Check if we can run privileged commands."""
    try:
        result = subprocess.run(
            ["sudo", "-n", "true"],
            capture_output=True, timeout=3
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def _is_linux() -> bool:
    return platform.system() == "Linux"


def _is_macos() -> bool:
    return platform.system() == "Darwin"


def optimize_dns_client(*, dry_run: bool = False) -> list[OptimizerResult]:
    """Client-side DNS optimization."""
    results = []
    if dry_run:
        results.append(OptimizerResult(
            name="DNS 缓存", category="client", applied=False,
            details="dry-run: 将检查并建议启用快速 DNS / systemd-resolved 缓存，不修改系统"
        ))
        return results

    # macOS: check and suggest DNS
    if _is_macos():
        # Check current DNS
        try:
            r = subprocess.run(
                ["scutil", "--dns"],
                capture_output=True, text=True, timeout=5
            )
            has_cloudflare = "1.1.1.1" in r.stdout or "1.0.0.1" in r.stdout
            has_google = "8.8.8.8" in r.stdout or "8.8.4.4" in r.stdout

            if has_cloudflare or has_google:
                results.append(OptimizerResult(
                    name="Fast DNS", category="client", applied=True,
                    details="已使用快速 DNS 服务器 (Cloudflare 或 Google)"
                ))
            else:
                results.append(OptimizerResult(
                    name="Fast DNS", category="client", applied=False,
                    details=("建议在系统偏好设置 → 网络 → 高级 → DNS 中添加: 1.1.1.1, 8.8.8.8")
                ))
        except Exception:
            results.append(OptimizerResult(
                name="Fast DNS", category="client", applied=False,
                details="无法检测 DNS 配置。手动添加: 1.1.1.1, 8.8.8.8"
            ))

    # Linux: configure systemd-resolved or resolv.conf
    if _is_linux():
        has_sudo = _check_sudo()
        if has_sudo:
            # Try to enable systemd-resolved cache
            try:
                subprocess.run(
                    ["sudo", "systemctl", "enable", "--now", "systemd-resolved"],
                    capture_output=True, timeout=5
                )
                results.append(OptimizerResult(
                    name="DNS 缓存", category="client", applied=True,
                    details="已启用 systemd-resolved DNS 缓存"
                ))
            except Exception:
                results.append(OptimizerResult(
                    name="DNS 缓存", category="client", applied=False,
                    details="无法启用 systemd-resolved。手动执行: sudo apt install systemd-resolved"
                ))
        else:
            results.append(OptimizerResult(
                name="DNS 缓存", category="client", applied=False,
                details="需要 sudo 权限启用 DNS 缓存"
            ))

    return results


def optimize_tcp_client(*, dry_run: bool = False) -> list[OptimizerResult]:
    """Client-side TCP optimization — TFO, BBR, buffer tuning."""
    results = []
    if dry_run:
        results.append(OptimizerResult(
            name="TCP 优化", category="client", applied=False,
            details="dry-run: 将预览 TCP Fast Open / BBR / KeepAlive sysctl 变更，不写入内核参数"
        ))
        return results

    if not _is_linux() or not _check_sudo():
        if _is_macos():
            results.append(OptimizerResult(
                name="TCP Fast Open", category="client", applied=True,
                details="macOS 默认启用 TCP Fast Open (net.inet.tcp.fastopen=3)"
            ))
            results.append(OptimizerResult(
                name="TCP KeepAlive", category="client", applied=False,
                details="macOS 默认配置已优化。调优: sudo sysctl -w net.inet.tcp.keepidle=60000"
            ))
        else:
            results.append(OptimizerResult(
                name="TCP 优化", category="client", applied=False,
                details="需要 Linux + sudo 权限进行 TCP 参数调优"
            ))
        return results

    commands = {
        "TCP Fast Open": "net.ipv4.tcp_fastopen=3",
        "TCP KeepAlive 空闲": "net.ipv4.tcp_keepalive_time=60",
        "TCP KeepAlive 探测间隔": "net.ipv4.tcp_keepalive_intvl=10",
        "TCP KeepAlive 探测次数": "net.ipv4.tcp_keepalive_probes=6",
        "TCP 连接复用 (TIME_WAIT 回收)": "net.ipv4.tcp_tw_reuse=1",
        "TCP BBR 拥塞控制": "net.core.default_qdisc=fq\nnet.ipv4.tcp_congestion_control=bbr",
    }

    for name, params in commands.items():
        for line in params.split("\n"):
            key, val = line.split("=")
            try:
                subprocess.run(
                    ["sudo", "sysctl", "-w", f"{key}={val}"],
                    capture_output=True, timeout=5
                )
                results.append(OptimizerResult(
                    name=name, category="client", applied=True,
                    details=f"sysctl {key}={val} 已应用"
                ))
            except Exception as e:
                results.append(OptimizerResult(
                    name=name, category="client", applied=False,
                    details=f"sysctl {key}={val} 失败: {e}"
                ))

    return results


def optimize_http_client(*, dry_run: bool = False) -> list[OptimizerResult]:
    """Client-side HTTP optimization — mostly recommendations."""
    results = []
    if dry_run:
        results.append(OptimizerResult(
            name="HTTP/2 客户端", category="client", applied=False,
            details="dry-run: 将检查 curl HTTP/2 支持，不安装或更改客户端"
        ))
        return results

    # Check if HTTP/2 capable curl is available
    has_http2_curl = False
    try:
        r = subprocess.run(["curl", "--version"], capture_output=True, text=True, timeout=3)
        has_http2_curl = "HTTP2" in r.stdout
    except Exception:
        pass

    if has_http2_curl:
        results.append(OptimizerResult(
            name="HTTP/2 客户端", category="client", applied=True,
            details="curl 已编译 HTTP/2 支持，CLI 请求将自动使用 HTTP/2"
        ))
    else:
        results.append(OptimizerResult(
            name="HTTP/2 客户端", category="client", applied=False,
            details="curl 未启用 HTTP/2。更新 curl 或使用支持 HTTP/2 的 HTTP 客户端库"
        ))

    return results


def generate_server_configs(
    output_dir: str,
    findings_summary: dict,
    *,
    target: str = "https://example.com",
    params: ConfigParams | None = None,
    dry_run: bool = False,
) -> list[OptimizerResult]:
    """Generate server-side optimization config files from Jinja templates."""
    config_params = params or params_from_target(target, findings_summary=findings_summary)
    planned = write_configs(output_dir, config_params, dry_run=dry_run)
    results: list[OptimizerResult] = []
    labels = {
        "nginx-gzip.conf": ("Nginx 压缩", "Gzip/Brotli 压缩配置"),
        "nginx-cache.conf": ("Nginx 缓存", "ETag + Cache-Control 缓存策略"),
        "nginx-http2.conf": ("Nginx HTTP/2 + TLS", "HTTP/2 + KeepAlive + TLS 会话复用"),
        "html-hints.html": ("HTML Resource Hints", "dns-prefetch / preconnect / preload 片段"),
        "cloudflare.json": ("Cloudflare 优化", "CDN 缓存、Brotli、HTTP/3 设置"),
        "CHECKLIST.md": ("部署清单", "完整的优化部署步骤"),
    }
    action = "dry-run: 将生成" if dry_run else "已生成"
    for path, _content in planned:
        filename = path.rsplit("/", 1)[-1]
        name, detail = labels.get(filename, (filename, "配置文件"))
        results.append(OptimizerResult(
            name=name,
            category="server-config",
            applied=not dry_run,
            details=f"{action} {filename}，{detail}",
            config_file=path,
        ))
    return results
