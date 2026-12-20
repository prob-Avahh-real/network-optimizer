"""Parameterized server-config generator.

Static ``netopt_output`` snapshots are replaced by Jinja templates rendered
from a validated parameter object. Generated files are build artifacts.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

CONFIG_SCHEMA_ID = "netops.config.v1"
TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"

OUTPUT_FILES = (
    ("nginx-gzip.conf", "nginx-gzip.conf.j2"),
    ("nginx-cache.conf", "nginx-cache.conf.j2"),
    ("nginx-http2.conf", "nginx-http2.conf.j2"),
    ("html-hints.html", "html-hints.html.j2"),
    ("cloudflare.json", "cloudflare.json.j2"),
    ("CHECKLIST.md", "CHECKLIST.md.j2"),
)

_DOMAIN_RE = re.compile(
    r"^(?=.{1,253}$)(?!-)[A-Za-z0-9-]{1,63}(?<!-)(\.(?!-)[A-Za-z0-9-]{1,63}(?<!-))*$"
)
_HOST_RE = re.compile(
    r"^(?=.{1,253}$)(?!-)[A-Za-z0-9.-]{1,253}(?<!-)$"
)


class ConfigParamError(ValueError):
    """Raised when generator parameters fail validation."""


@dataclass
class PreloadAsset:
    href: str
    as_: str = "script"
    type: str = ""
    crossorigin: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "href": self.href,
            "as": self.as_,
            "type": self.type,
            "crossorigin": self.crossorigin,
        }


@dataclass
class ConfigParams:
    """Validated inputs for the NetOps config templates."""

    domain: str = "example.com"
    gzip_comp_level: int = 6
    gzip_min_length: int = 256
    enable_brotli: bool = False
    brotli_comp_level: int = 6
    enable_http2: bool = True
    www_alias: bool = True
    static_expires: str = "1y"
    static_max_age: int = 31536000
    html_expires: str = "1h"
    html_max_age: int = 3600
    api_expires: str = "5m"
    api_max_age: int = 300
    keepalive_timeout: int = 65
    keepalive_requests: int = 1000
    prefetch_hosts: list[str] = field(default_factory=lambda: [
        "fonts.googleapis.com",
        "cdn.jsdelivr.net",
    ])
    preconnect_hosts: list[str] = field(default_factory=list)
    preload_assets: list[PreloadAsset] = field(default_factory=lambda: [
        PreloadAsset("/fonts/main.woff2", "font", "font/woff2", True),
        PreloadAsset("/css/critical.css", "style"),
    ])
    lazy_placeholder: str = "placeholder.jpg"
    deferred_script: str = "/js/non-critical.js"
    findings_warn: list[str] = field(default_factory=list)
    findings_critical: list[str] = field(default_factory=list)

    def validate(self) -> None:
        if not _DOMAIN_RE.match(self.domain):
            raise ConfigParamError(f"invalid domain: {self.domain!r}")
        if not 1 <= self.gzip_comp_level <= 9:
            raise ConfigParamError("gzip_comp_level must be between 1 and 9")
        if self.gzip_min_length < 0:
            raise ConfigParamError("gzip_min_length must be >= 0")
        if not 1 <= self.brotli_comp_level <= 11:
            raise ConfigParamError("brotli_comp_level must be between 1 and 11")
        if self.static_max_age < 0 or self.html_max_age < 0 or self.api_max_age < 0:
            raise ConfigParamError("cache max-age values must be >= 0")
        if self.keepalive_timeout <= 0 or self.keepalive_requests <= 0:
            raise ConfigParamError("keepalive values must be > 0")
        for host in [*self.prefetch_hosts, *self.preconnect_hosts]:
            if not _HOST_RE.match(host):
                raise ConfigParamError(f"invalid host: {host!r}")
        for asset in self.preload_assets:
            if not asset.href.startswith("/") and not asset.href.startswith("https://"):
                raise ConfigParamError(f"preload href must be absolute path or https URL: {asset.href!r}")

    def to_context(self) -> dict[str, Any]:
        self.validate()
        ctx = asdict(self)
        ctx["schema"] = CONFIG_SCHEMA_ID
        ctx["preload_assets"] = [asset.as_dict() for asset in self.preload_assets]
        if not ctx["preconnect_hosts"]:
            ctx["preconnect_hosts"] = [f"api.{self.domain}", f"cdn.{self.domain}"]
        if self.domain not in ctx["prefetch_hosts"]:
            ctx["prefetch_hosts"] = [*ctx["prefetch_hosts"], self.domain]
        return ctx


def domain_from_target(target: str) -> str:
    """Extract a hostname from a URL or bare domain."""
    raw = target.strip()
    if "://" not in raw:
        raw = f"https://{raw}"
    host = urlparse(raw).hostname or ""
    if host.startswith("www."):
        host = host[4:]
    if not host:
        raise ConfigParamError(f"could not parse domain from target: {target!r}")
    return host


def params_from_target(
    target: str,
    *,
    domain: str | None = None,
    gzip_comp_level: int = 6,
    enable_brotli: bool = False,
    findings_summary: dict | None = None,
) -> ConfigParams:
    params = ConfigParams(
        domain=domain or domain_from_target(target),
        gzip_comp_level=gzip_comp_level,
        enable_brotli=enable_brotli,
    )
    if findings_summary:
        params.findings_warn = list(findings_summary.get("warn") or [])
        params.findings_critical = list(findings_summary.get("critical") or [])
    params.validate()
    return params


def _environment() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        undefined=StrictUndefined,
        autoescape=select_autoescape(enabled_extensions=("html",)),
        keep_trailing_newline=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )


def render_configs(params: ConfigParams) -> dict[str, str]:
    """Render every config template. Returns filename → content."""
    env = _environment()
    context = params.to_context()
    rendered: dict[str, str] = {}
    for filename, template_name in OUTPUT_FILES:
        rendered[filename] = env.get_template(template_name).render(**context)
    # Cloudflare output must stay valid JSON after templating.
    json.loads(rendered["cloudflare.json"])
    return rendered


def write_configs(
    output_dir: str | Path,
    params: ConfigParams,
    *,
    dry_run: bool = False,
) -> list[tuple[str, str]]:
    """Write rendered configs. In dry-run mode, return planned paths only."""
    rendered = render_configs(params)
    destination = Path(output_dir)
    planned: list[tuple[str, str]] = []
    if not dry_run:
        destination.mkdir(parents=True, exist_ok=True)
    for filename, content in rendered.items():
        path = destination / filename
        planned.append((str(path), content))
        if not dry_run:
            path.write_text(content, encoding="utf-8")
    return planned
