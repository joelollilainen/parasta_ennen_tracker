import importlib
import sys

import pytest


def load_wsgi():
    sys.modules.pop("wsgi", None)
    return importlib.import_module("wsgi").app


def test_health_check_needs_no_login(anonymous):
    response = anonymous.get("/terveys")

    assert response.status_code == 200
    assert response.text == "ok"


def test_production_uses_the_environment(monkeypatch, tmp_path):
    path = tmp_path / "production.db"
    monkeypatch.setenv("SECRET_KEY", "a-fixed-key")
    monkeypatch.setenv("DATABASE_PATH", str(path))

    app = load_wsgi()

    assert app.secret_key == "a-fixed-key"
    assert path.exists()


@pytest.mark.parametrize("missing", ["SECRET_KEY", "DATABASE_PATH"])
def test_production_refuses_to_start_without_settings(monkeypatch, tmp_path, missing):
    monkeypatch.setenv("SECRET_KEY", "a-fixed-key")
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "production.db"))
    monkeypatch.delenv(missing)

    with pytest.raises(KeyError):
        load_wsgi()


def test_production_refuses_to_start_without_storage(monkeypatch, tmp_path):
    monkeypatch.setenv("SECRET_KEY", "a-fixed-key")
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "missing" / "production.db"))

    with pytest.raises(RuntimeError, match="permanent storage"):
        load_wsgi()
