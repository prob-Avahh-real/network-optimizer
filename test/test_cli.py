import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "network_optimizer", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_help():
    result = _run(["--help"])
    assert result.returncode == 0
    assert "--dry-run" in result.stdout
    assert "--json" in result.stdout


def test_cli_rejects_invalid_gzip_level():
    result = _run(["https://example.com", "--gzip-level", "99"])
    assert result.returncode != 0
    assert "gzip-level" in result.stderr


def test_cli_rejects_invalid_multi():
    result = _run(["https://example.com", "--multi", "0"])
    assert result.returncode != 0
