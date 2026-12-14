import pytest

from parasta_ennen.barcodes import normalize_barcode


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("6400000000019", "6400000000019"),
        (" 6400000 000019 ", "6400000000019"),
        ("96385074", "96385074"),
        ("036000291452", "0036000291452"),
    ],
)
def test_valid_barcodes(text, expected):
    assert normalize_barcode(text) == expected


@pytest.mark.parametrize(
    "text", ["", "abc", "123", "6400000000018", "64000000000190", "٦٤٠٠٠٠٠٠٠٠٠١٩"]
)
def test_invalid_barcodes(text):
    assert normalize_barcode(text) is None
