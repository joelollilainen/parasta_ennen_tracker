"""Reading and writing backup files.

A backup contains products and the dates still on the shelf. PINs are left out:
even a hashed six-digit PIN could be guessed by someone who has the file.
"""

import json
from datetime import date

from .barcodes import normalize_barcode

FORMAT_VERSION = 1


class BackupError(ValueError):
    pass


def to_json(products):
    return json.dumps(
        {"version": FORMAT_VERSION, "products": products}, ensure_ascii=False, indent=2
    )


def from_json(content):
    """Return the products in a backup, or raise BackupError.

    Everything is checked before the database is touched, so a damaged file
    cannot replace good data.
    """
    try:
        data = json.loads(content)
        if data["version"] != FORMAT_VERSION:
            raise BackupError("unknown version")
        products = [_read_product(product) for product in data["products"]]
    except (KeyError, TypeError, ValueError, RecursionError) as error:
        raise BackupError("invalid backup") from error

    if len({product["barcode"] for product in products}) != len(products):
        raise BackupError("duplicate barcode")
    return products


def _read_product(product):
    barcode, name = product["barcode"], product["name"]
    if normalize_barcode(barcode) != barcode:
        raise BackupError("invalid barcode")
    if not isinstance(name, str) or not name.strip():
        raise BackupError("invalid name")

    dates = {}
    for entry in product["dates"]:
        best_before = date.fromisoformat(entry["best_before"]).isoformat()
        if entry["status"] not in ("active", "discounted") or best_before in dates:
            raise BackupError("invalid date")
        dates[best_before] = entry["status"]
    return {
        "barcode": barcode,
        "name": name,
        "dates": [
            {"best_before": best_before, "status": status}
            for best_before, status in dates.items()
        ],
    }
