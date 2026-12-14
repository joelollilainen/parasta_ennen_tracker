import sqlite3
import time

import pytest
from conftest import ADMIN_PIN, STAFF_PIN, log_in, run_set_pin, set_pin

from parasta_ennen import auth, create_app


def test_every_page_requires_login(app, anonymous):
    for rule in app.url_map.iter_rules():
        if rule.endpoint in ("static", "auth.login", "views.health"):
            continue
        url = rule.rule.replace("<int:entry_id>", "1")
        method = "GET" if "GET" in rule.methods else "POST"
        response = anonymous.open(url, method=method)
        assert response.location == "/kirjaudu", url


def test_login_and_logout(anonymous):
    assert log_in(anonymous).location == "/"
    assert anonymous.get("/").status_code == 200

    anonymous.post("/kirjaudu-ulos")
    assert anonymous.get("/").location == "/kirjaudu"


def test_wrong_pin(anonymous):
    response = log_in(anonymous, "000001")

    assert response.status_code == 401
    assert "Väärä PIN-koodi" in response.text
    assert anonymous.get("/").location == "/kirjaudu"


def test_nobody_gets_in_before_a_pin_is_set(tmp_path):
    client = create_app({"DATABASE": str(tmp_path / "new.db")}).test_client()

    assert log_in(client, "").status_code == 503
    assert client.get("/").location == "/kirjaudu"


def test_login_lasts_90_days(client, monkeypatch):
    now = time.time()
    day = 24 * 60 * 60

    monkeypatch.setattr(auth.time, "time", lambda: now + 89 * day)
    assert client.get("/").status_code == 200
    monkeypatch.setattr(auth.time, "time", lambda: now + 91 * day)
    assert client.get("/").location == "/kirjaudu"


def test_changing_the_pin_logs_everyone_out(app, client):
    set_pin(app, "staff", "918273")

    assert client.get("/").location == "/kirjaudu"
    assert log_in(client, "918273").location == "/"


def test_too_many_wrong_attempts_block_login_for_a_while(app, client, monkeypatch):
    newcomer = app.test_client()
    for _ in range(auth.MAX_FAILED_ATTEMPTS):
        assert log_in(newcomer, "000001").status_code == 401

    assert log_in(newcomer).status_code == 429  # Even with the right PIN.
    assert client.get("/").status_code == 200  # Others stay logged in.

    later = time.time() + auth.ATTEMPT_WINDOW_SECONDS + 1
    monkeypatch.setattr(auth.time, "time", lambda: later)
    assert log_in(newcomer).location == "/"


def test_correct_logins_do_not_use_up_attempts(anonymous):
    for _ in range(auth.MAX_FAILED_ATTEMPTS + 1):
        assert log_in(anonymous).location == "/"


def test_login_cookie_is_protected(anonymous):
    cookie = log_in(anonymous).headers["Set-Cookie"]

    for attribute in ("Secure", "HttpOnly", "SameSite=Lax"):
        assert attribute in cookie


@pytest.mark.parametrize(
    ("pin", "message"),
    [
        ("12345", "exactly 6 digits"),
        ("1234567", "exactly 6 digits"),
        ("abcdef", "exactly 6 digits"),
        ("111111", "too easy"),
        ("123456", "too easy"),
    ],
)
def test_bad_pins_cannot_be_set(app, pin, message):
    assert message in run_set_pin(app, "admin", pin).output


def test_staff_and_admin_pins_must_differ(app):
    assert "must be different" in run_set_pin(app, "admin", STAFF_PIN).output


def test_pin_is_not_stored_as_text(app):
    rows = sqlite3.connect(app.config["DATABASE"]).execute("SELECT * FROM pins")

    assert STAFF_PIN not in str(rows.fetchall())


def save_settings(client, days, pin=ADMIN_PIN):
    return client.post(
        "/asetukset", data={"discount_days": days, "pin": pin}, follow_redirects=True
    )


def test_admin_can_change_the_discount_period(app, client):
    set_pin(app, "admin", ADMIN_PIN)
    client.post(
        "/lisaa",
        data={
            "barcode": "6400000000019",
            "name": "Testikeksi",
            "best_before": "2026-12-24",
        },
    )
    assert "Alennettava (1)" in client.get("/").text

    assert "Asetukset tallennettu" in save_settings(client, "7").text
    assert "Tulossa (1)" in client.get("/").text


def test_staff_pin_cannot_change_settings(app, client):
    set_pin(app, "admin", ADMIN_PIN)

    assert save_settings(client, "7", STAFF_PIN).status_code == 401
    assert 'value="14"' in client.get("/asetukset").text


@pytest.mark.parametrize("days", ["", "0", "91", "-1", "abc"])
def test_invalid_discount_period(app, client, days):
    set_pin(app, "admin", ADMIN_PIN)

    assert save_settings(client, days).status_code == 400


@pytest.mark.parametrize("url", ["/kirjaudu", "/asetukset"])
def test_link_previews_do_not_use_up_attempts(app, client, url):
    set_pin(app, "admin", ADMIN_PIN)

    for _ in range(auth.MAX_FAILED_ATTEMPTS + 1):
        assert client.head(url).status_code == 200
    assert log_in(client).location == "/"
