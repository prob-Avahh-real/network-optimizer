import json
from pathlib import Path

import pytest

from network_optimizer.configgen import (
    ConfigParamError,
    ConfigParams,
    domain_from_target,
    params_from_target,
    render_configs,
    write_configs,
)


def test_domain_from_target_strips_www_and_scheme():
    assert domain_from_target("https://www.example.com/path") == "example.com"
    assert domain_from_target("api.example.com") == "api.example.com"


def test_render_configs_are_parameterized():
    params = ConfigParams(domain="cdn.example.org", gzip_comp_level=4, enable_brotli=True)
    rendered = render_configs(params)
    assert "cdn.example.org" in rendered["nginx-http2.conf"]
    assert "gzip_comp_level 4;" in rendered["nginx-gzip.conf"]
    assert "brotli on;" in rendered["nginx-gzip.conf"]
    payload = json.loads(rendered["cloudflare.json"])
    assert payload["domain"] == "cdn.example.org"
    assert payload["schema"] == "netops.config.v1"
    assert "cdn.example.org" in rendered["CHECKLIST.md"]
    assert "https://api.cdn.example.org" in rendered["html-hints.html"]


def test_invalid_gzip_level_rejected():
    with pytest.raises(ConfigParamError):
        ConfigParams(gzip_comp_level=99).validate()


def test_write_configs_dry_run_does_not_create_files(tmp_path: Path):
    params = params_from_target("https://example.com")
    planned = write_configs(tmp_path / "out", params, dry_run=True)
    assert len(planned) == 6
    assert not (tmp_path / "out").exists()


def test_write_configs_writes_files(tmp_path: Path):
    params = params_from_target("https://shop.example")
    write_configs(tmp_path, params, dry_run=False)
    assert (tmp_path / "nginx-gzip.conf").exists()
    assert "shop.example" in (tmp_path / "CHECKLIST.md").read_text(encoding="utf-8")
