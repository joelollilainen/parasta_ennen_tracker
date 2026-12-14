from datetime import date

import pytest

from parasta_ennen import create_app, views

BARCODE = "6400000000019"


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr(views, "today", lambda: date(2026, 12, 14))


def add(client, **changes):
    data = {"barcode": BARCODE, "name": "Testikeksi", "best_before": "2026-12-24"}
    return client.post("/lisaa", data=data | changes, follow_redirects=True)


def form(client, barcode=BARCODE):
    return client.get("/lisaa", query_string={"barcode": barcode})


def test_unknown_barcode_asks_for_a_name(client):
    response = form(client)

    assert response.status_code == 200
    assert 'name="name" value=""' in response.text


def test_saved_product_is_recognised_next_time(client):
    assert "Tallennettu: Testikeksi, 24.12.2026" in add(client).text

    page = form(client).text
    assert 'value="Testikeksi"' in page
    assert "24.12.2026" in page


def test_product_can_have_several_dates(client):
    add(client, best_before="2027-01-05")
    add(client, best_before="2026-12-24")

    page = form(client).text
    assert page.index("24.12.2026") < page.index("5.1.2027")


def test_same_date_is_saved_only_once(client):
    add(client)

    assert "Päivä oli jo tallennettu" in add(client).text
    assert form(client).text.count("24.12.2026") == 1


def test_product_name_can_be_corrected(client):
    add(client, name="Testikeski")
    add(client, name="Testikeksi")

    assert 'value="Testikeksi"' in form(client).text


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"barcode": "123"}, "Viivakoodi ei kelpaa"),
        ({"name": "   "}, "Anna tuotteen nimi"),
        ({"name": "x" * 101}, "enintään 100 merkkiä"),
        ({"best_before": ""}, "Valitse päivämäärä"),
        ({"best_before": "2026-12-13"}, "Päivämäärä on jo mennyt"),
    ],
)
def test_invalid_input_is_rejected(client, changes, message):
    response = add(client, **changes)

    assert response.status_code == 400
    assert message in response.text
    assert form(client).text.count("Jo tallennetut") == 0


def test_todays_date_is_accepted(client):
    assert "Tallennettu" in add(client, best_before="2026-12-14").text


def test_product_name_is_escaped(client):
    page = add(client, name="<script>alert(1)</script>").text

    assert "<script>alert" not in page


def test_data_survives_a_restart(app, client):
    add(client)

    restarted = create_app({"DATABASE": app.config["DATABASE"]}).test_client()
    assert 'value="Testikeksi"' in form(restarted).text
