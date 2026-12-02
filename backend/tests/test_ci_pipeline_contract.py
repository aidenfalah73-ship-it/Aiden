from pathlib import Path


def test_backend_ci_runs_on_backend_and_migration_changes():
    root = Path(__file__).resolve().parents[2]
    workflow = (root / ".github/workflows/backend-tests.yml").read_text(encoding="utf-8")
    assert "'backend/**'" in workflow
    assert "'migrations_*.sql'" in workflow
    assert "workflow_dispatch:" in workflow


def test_backend_ci_installs_dependencies_compiles_and_runs_pytest():
    root = Path(__file__).resolve().parents[2]
    workflow = (root / ".github/workflows/backend-tests.yml").read_text(encoding="utf-8")
    assert "python-version: '3.12'" in workflow
    assert "python -m pip install -r backend/requirements.txt pytest" in workflow
    assert "python -m compileall -q backend/app backend/tests" in workflow
    assert "python -m pytest -q --disable-warnings --maxfail=1" in workflow
