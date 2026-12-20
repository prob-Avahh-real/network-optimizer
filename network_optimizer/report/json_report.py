"""Versioned JSON diagnostic report builder and schema validator."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from .. import __version__
from ..core import NetworkProfile
from ..metrics import MetricsStore

SCHEMA_VERSION = "1.0.0"
SCHEMA_ID = "netops.diagnostic-report.v1"
SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schemas" / "diagnostic-report.v1.json"


def load_schema() -> dict[str, Any]:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def build_json_report(
    profile: NetworkProfile,
    store: MetricsStore | None = None,
    *,
    dry_run: bool = False,
    optimization: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a schema-conformant diagnostic report."""
    report: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "schema_id": SCHEMA_ID,
        "tool": "network-optimizer",
        "tool_version": __version__,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "target": profile.target,
        "timestamp": profile.timestamp,
        "health_score": profile.health_score,
        "total_duration_ms": profile.total_duration_ms,
        "dry_run": dry_run,
        "layers": [],
    }
    for layer in profile.layers:
        layer_data = {
            "name": layer.layer_name,
            "index": layer.layer_index,
            "duration_ms": layer.duration_ms,
            "findings": [
                {
                    "check": finding.check,
                    "severity": finding.severity.value,
                    "value": finding.value,
                    "threshold": finding.threshold,
                    "recommendation": finding.recommendation,
                }
                for finding in layer.findings
            ],
        }
        report["layers"].append(layer_data)

    if store:
        report["metrics"] = {}
        for metric in [store.dns, store.tcp, store.tls, store.ttfb, store.total]:
            report["metrics"][metric.name] = {
                "count": metric.count,
                "avg": metric.avg,
                "p50": metric.p50,
                "p95": metric.p95,
                "p99": metric.p99,
            }

    if optimization is not None:
        report["optimization"] = optimization

    validate_json_report(report)
    return report


def validate_json_report(report: dict[str, Any]) -> None:
    """Raise jsonschema.ValidationError if the report does not match v1."""
    validator = Draft202012Validator(load_schema())
    validator.validate(report)
