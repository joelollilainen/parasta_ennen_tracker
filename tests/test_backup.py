import io
import json

import pytest
from conftest import ADMIN_PIN, STAFF_PIN, set_pin

PRODUCT = {
    "barcode": "6400000000019",
    "name": "Testikeksi",
    "dates": [{"best_before": "2026-12-20", "status": "active"}],
}


@pytest.fixture(autouse=True)
def admin_pin(app):
    set_pin(app, "admin", ADMIN_PIN)


def add(client, barcode, name, best_before="2026-12-20"):
    client.post(
        "/lisaa", data={"barcode": barcode, "name": name, "best_before": best_before}
    )


def download(client, pin=ADMIN_PIN):
    return client.post("/varmuuskopio/lataa", data={"pin": pin})


def restore(client, content, pin=ADMIN_PIN, confirm="1"):
    data = {"pin": pin, "confirm": confirm, "file": (io.BytesIO(content), "b.json")}
    return client.post("/varmuuskopio/palauta", data=data, follow_redirects=True)


def test_restoring_returns_to_the_moment_of_the_backup(client):
    add(client, "6400000000019", "Äidin keksi")
    client.post("/paivat/1", data={"old_status": "active", "new_status": "discounted"})
    add(client, "4006381333931", "Salmiakki")
    client.post("/paivat/2", data={"old_status": "active", "new_status": "removed"})
    saved = download(client).data

    add(client, "96385074", "Uusi tuote")
    client.post("/paivat/1", data={"old_status": "discounted", "new_status": "removed"})
    page = restore(client, saved).text

    assert "Varmuuskopio palautettu. Tuotteita: 2." in page
    assert "Jo alennettu (1)" in page and "Äidin keksi" in page
    assert "Uusi tuote" not in client.get("/").text
    # A product without dates is still recognised by its barcode.
    assert "Salmiakki" in client.get("/lisaa?barcode=4006381333931").text
    assert download(client).data == saved


def test_page_opened_before_a_restore_cannot_change_another_product(client):
    add(client, "6400000000019", "Testikeksi")
    restore(client, download(client).data)

    client.post("/paivat/1", data={"old_status": "active", "new_status": "removed"})
    assert "Alennettava (1)" in client.get("/").text


def test_backup_is_a_dated_file_without_pins(client):
    response = download(client)

    disposition = response.headers["Content-Disposition"]
    assert disposition == "attachment; filename=parasta-ennen-2026-12-14.json"
    assert set(response.get_json()) == {"version", "products"}


def test_staff_pin_is_not_enough(client):
    saved = download(client).data
    add(client, "6400000000019", "Testikeksi")

    assert download(client, STAFF_PIN).status_code == 401
    assert restore(client, saved, STAFF_PIN).status_code == 401
    assert "Testikeksi" in client.get("/").text


def test_restoring_must_be_confirmed(client):
    assert restore(client, download(client).data, confirm="").status_code == 400


def backup_with(**changes):
    return {"version": 1, "products": [PRODUCT | changes]}


@pytest.mark.parametrize(
    "data",
    [
        [],
        {"version": 2, "products": []},
        {"version": 1, "products": None},
        {"version": 1, "products": [PRODUCT, PRODUCT]},
        backup_with(barcode="123"),
        backup_with(barcode=6400000000019),
        backup_with(name=""),
        backup_with(name=5),
        backup_with(dates=[{"best_before": "joskus", "status": "active"}]),
        backup_with(dates=[{"best_before": "2026-12-20", "status": "sold"}]),
        backup_with(dates=[{"best_before": "2026-12-20", "status": []}]),
        backup_with(dates=PRODUCT["dates"] * 2),
    ],
)
def test_invalid_backup_changes_nothing(client, data):
    add(client, "96385074", "Nykyinen tuote")

    assert restore(client, json.dumps(data).encode()).status_code == 400
    assert "Nykyinen tuote" in client.get("/").text


@pytest.mark.parametrize("content", [b"", b"not json", b"\xff\xfe\x00", b"[" * 100000])
def test_unreadable_file_is_rejected(client, content):
    assert restore(client, content).status_code == 400


def test_too_large_file_is_rejected(client):
    assert restore(client, b" " * 3 * 1024 * 1024).status_code == 413
