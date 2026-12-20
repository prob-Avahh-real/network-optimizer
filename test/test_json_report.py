from network_optimizer.core import Finding, LayerDiagnosis, NetworkProfile, Severity
from network_optimizer.metrics import MetricSnapshot, MetricsStore
from network_optimizer.report.json_report import (
    SCHEMA_ID,
    SCHEMA_VERSION,
    build_json_report,
    validate_json_report,
)


def _profile() -> NetworkProfile:
    profile = NetworkProfile(target="https://example.com", timestamp=1_700_000_000.0)
    profile.layers.append(
        LayerDiagnosis(
            layer_name="DNS 解析层",
            layer_index=1,
            duration_ms=12.5,
            findings=[
                Finding(
                    layer="DNS 解析层",
                    check="解析耗时",
                    severity=Severity.OK,
                    value="12.5ms",
                    threshold="<50ms",
                    recommendation="",
                )
            ],
        )
    )
    return profile


def test_json_report_matches_versioned_schema():
    store = MetricsStore()
    store.record(MetricSnapshot(dns_ms=12.5, tcp_ms=20.0, ttfb_ms=40.0, total_ms=72.5))
    report = build_json_report(_profile(), store, dry_run=True)
    assert report["schema_version"] == SCHEMA_VERSION
    assert report["schema_id"] == SCHEMA_ID
    assert report["dry_run"] is True
    validate_json_report(report)


def test_json_report_includes_optimization_block():
    report = build_json_report(
        _profile(),
        dry_run=True,
        optimization={
            "requested": True,
            "applied": False,
            "dry_run": True,
            "output_dir": "netopt_output",
            "planned_actions": ["dry-run: 将生成 nginx-gzip.conf"],
        },
    )
    assert report["optimization"]["dry_run"] is True
