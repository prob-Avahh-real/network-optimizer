import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_absorbed_scripts_exist():
    expected = [
        ROOT / "scripts/deploy/deploy.sh",
        ROOT / "scripts/deploy/serve.sh",
        ROOT / "scripts/fonts/subset-tc-fonts.sh",
        ROOT / "scripts/fonts/subset-tc-fonts.py",
        ROOT / "scripts/vps/earth-village-network-optimizer.sh",
        ROOT / "scripts/vps/hysteria2-vps-deploy.sh",
        ROOT / "scripts/vps/install-clients-and-clean.sh",
    ]
    for path in expected:
        assert path.exists(), path


def test_mutating_scripts_support_dry_run():
    scripts = [
        ROOT / "scripts/deploy/deploy.sh",
        ROOT / "scripts/deploy/serve.sh",
        ROOT / "scripts/fonts/subset-tc-fonts.sh",
        ROOT / "scripts/vps/hysteria2-vps-deploy.sh",
        ROOT / "scripts/vps/install-clients-and-clean.sh",
        ROOT / "scripts/vps/earth-village-network-optimizer.sh",
    ]
    for script in scripts:
        text = script.read_text(encoding="utf-8")
        assert "--dry-run" in text, script


def test_deploy_dry_run_exits_without_root():
    result = subprocess.run(
        ["bash", str(ROOT / "scripts/deploy/deploy.sh"), "--mode", "static", "--dry-run"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "干跑模式" in result.stdout or "dry-run" in result.stdout.lower() or "干跑" in result.stdout


def test_vps_and_client_scripts_dry_run():
    for script in [
        ROOT / "scripts/vps/hysteria2-vps-deploy.sh",
        ROOT / "scripts/vps/install-clients-and-clean.sh",
        ROOT / "scripts/deploy/serve.sh",
    ]:
        result = subprocess.run(
            ["bash", str(script), "--dry-run"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr + result.stdout
        combined = (result.stdout + result.stderr).lower()
        assert "dry-run" in combined
