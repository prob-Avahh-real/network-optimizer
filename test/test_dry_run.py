from pathlib import Path

from network_optimizer.optimizer import (
    generate_server_configs,
    optimize_dns_client,
    optimize_http_client,
    optimize_tcp_client,
)


def test_optimize_dry_run_does_not_claim_applied():
    results = [
        *optimize_dns_client(dry_run=True),
        *optimize_tcp_client(dry_run=True),
        *optimize_http_client(dry_run=True),
    ]
    assert results
    assert all(not item.applied for item in results)
    assert all("dry-run" in item.details for item in results)


def test_generate_server_configs_dry_run(tmp_path: Path):
    output = tmp_path / "netopt_output"
    results = generate_server_configs(
        str(output),
        {"warn": ["HTTP/传输层: 压缩"], "critical": []},
        target="https://www.example.com",
        dry_run=True,
    )
    assert len(results) == 6
    assert all(not item.applied for item in results)
    assert not output.exists()
