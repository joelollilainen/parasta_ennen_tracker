import re

import pytest

from parasta_ennen import create_app


@pytest.fixture
def client():
    return create_app().test_client()


def test_scanner_page_is_in_finnish(client):
    response = client.get("/")

    assert response.status_code == 200
    assert 'lang="fi"' in response.text
    assert "Skannaa viivakoodi" in response.text


def test_all_scanner_files_are_served_by_the_app(client):
    page = client.get("/").text
    urls = re.findall(r'(?:src|href|data-wasm-url)="([^"]+)"', page)

    assert len(urls) == 4
    for url in urls:
        assert url.startswith("/static/")
        assert client.get(url).status_code == 200


def test_wasm_file_has_the_correct_content_type(client):
    response = client.get("/static/vendor/barcode-detector/zxing_reader.wasm")

    assert response.mimetype == "application/wasm"
