import sqlite3
from datetime import date

import pytest
from conftest import STAFF_PIN, log_in, set_pin

from parasta_ennen import create_app, views


def add(client, name="Testikeksi", best_before="2026-12-20", barcode="6400000000019"):
    client.post(
        "/lisaa", data={"barcode": barcode, "name": name, "best_before": best_before}
    )
    client.get("/")  # Shows the "saved" message, so later pages do not.


def update(client, old, new, **extra):
    return client.post(
        "/paivat/1",
        data={"old_status": old, "new_status": new, **extra},
        follow_redirects=True,
    )


def test_empty_lists(client):
    assert "Ei tarkistettavia tuotteita" in client.get("/").text
    assert "Ei myöhemmin vanhenevia" in client.get("/myohemmin").text


def test_product_is_on_the_right_page(client):
    add(client, "Pian", "2026-12-28")
    add(client, "Joskus", "2026-12-29", barcode="96385074")

    attention, later = client.get("/").text, client.get("/myohemmin").text
    assert "Pian" in attention and "Joskus" not in attention
    assert "Joskus" in later and "Pian" not in later


def test_expired_product_is_highlighted(client, monkeypatch):
    add(client, best_before="2026-12-14")
    assert "Viimeinen päivä tänään" in client.get("/").text

    monkeypatch.setattr(views, "today", lambda: date(2026, 12, 15))
    page = client.get("/").text
    assert "Vanhentunut" in page
    assert "Vanheni eilen" in page


def test_button_texts(client):
    add(client)

    page = client.get("/").text
    assert ">Laita alennukseen</button>" in page
    assert ">Poista tuote</button>" in page


def test_discount_and_undo(client):
    add(client)

    page = update(client, "active", "discounted").text
    assert "Merkitty alennetuksi: Testikeksi" in page
    assert "Jo alennettu (1)" in page
    assert "Kumoa" in page

    page = update(client, "discounted", "active", undo="1").text
    assert "Kumottu: Testikeksi" in page
    assert "Alennettava (1)" in page


def test_removed_product_disappears(client):
    add(client)
    update(client, "active", "removed")

    assert "Testikeksi" not in client.get("/").text
    assert "Jo tallennetut" not in client.get("/lisaa?barcode=6400000000019").text


def test_outdated_page_cannot_undo_someone_elses_change(client):
    add(client)
    update(client, "active", "removed")

    page = update(client, "active", "discounted").text
    assert "Joku muu oli jo päivittänyt" in page
    assert "Ei tarkistettavia tuotteita" in page


def test_removed_date_can_be_added_again(client):
    add(client)
    update(client, "active", "removed")
    add(client)

    assert "Alennettava (1)" in client.get("/").text


def test_saving_again_keeps_the_discount(client):
    add(client)
    update(client, "active", "discounted")
    add(client)

    assert "Jo alennettu (1)" in client.get("/").text


@pytest.mark.parametrize("status", ["", "sold"])
def test_unknown_status_is_rejected(client, status):
    add(client)

    assert update(client, "active", status).status_code == 400


def test_database_from_before_migrations_keeps_its_data(tmp_path):
    path = tmp_path / "old.db"
    connection = sqlite3.connect(path)
    connection.executescript(
        """CREATE TABLE products (id INTEGER PRIMARY KEY,
               barcode TEXT NOT NULL UNIQUE, name TEXT NOT NULL);
           CREATE TABLE entries (id INTEGER PRIMARY KEY,
               product_id INTEGER NOT NULL REFERENCES products (id),
               best_before TEXT NOT NULL, UNIQUE (product_id, best_before));
           INSERT INTO products VALUES (1, '6400000000019', 'Vanha tuote');
           INSERT INTO entries VALUES (1, 1, '2026-12-20');"""
    )
    connection.close()

    for _ in range(2):  # The second start has nothing left to migrate.
        app = create_app({"DATABASE": str(path)})
        set_pin(app, "staff", STAFF_PIN)
        client = app.test_client()
        log_in(client)
        assert "Vanha tuote" in client.get("/").text


@pytest.mark.parametrize(
    ("url", "label"),
    [
        ("/", "Tarkista"),
        ("/myohemmin", "Myöhemmin"),
        ("/lisaa?barcode=6400000000019", "Lisää"),
        ("/varmuuskopio", "Asetukset"),
    ],
)
def test_menu_shows_the_current_section(client, url, label):
    menu = client.get(url).text.split("</nav>")[0]

    assert menu.count("aria-current") == 1
    assert label in menu.split("aria-current")[1].split("</a>")[0]
