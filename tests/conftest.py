from datetime import date

import pytest

from parasta_ennen import create_app, views

STAFF_PIN = "280491"
ADMIN_PIN = "730562"


def run_set_pin(app, role, pin):
    return app.test_cli_runner().invoke(args=["set-pin", role, "--pin", pin])


def set_pin(app, role, pin):
    result = run_set_pin(app, role, pin)
    assert result.exit_code == 0, result.output or result.exception


def log_in(client, pin=STAFF_PIN):
    return client.post("/kirjaudu", data={"pin": pin})


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr(views, "today", lambda: date(2026, 12, 14))


@pytest.fixture
def app(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.db")})
    set_pin(app, "staff", STAFF_PIN)
    return app


@pytest.fixture
def anonymous(app):
    return app.test_client()


@pytest.fixture
def client(app):
    client = app.test_client()
    log_in(client)
    return client
