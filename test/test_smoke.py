from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_python_project_files_exist():
    assert (ROOT / "AGENTS.md").exists() or (ROOT / "README.md").exists()
    assert (ROOT / "pyproject.toml").exists()
    assert not (ROOT / "package.json").exists()
    assert not (ROOT / "package-lock.json").exists()
    assert not (ROOT / "test" / "smoke.test.js").exists()
