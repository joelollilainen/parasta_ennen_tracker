from datetime import date, datetime
from zoneinfo import ZoneInfo

from flask import Blueprint, flash, redirect, render_template, request, url_for

from . import db
from .barcodes import normalize_barcode

bp = Blueprint("views", __name__)

MAX_NAME_LENGTH = 100


def today():
    """Return the date in Finland, wherever the server is located."""
    return datetime.now(ZoneInfo("Europe/Helsinki")).date()


def finnish_date(value):
    day = date.fromisoformat(value)
    return f"{day.day}.{day.month}.{day.year}"


def invalid_barcode(text):
    error = "Viivakoodi ei kelpaa. Tarkista numerot."
    return render_template("scanner.html", error=error, barcode=text), 400


@bp.get("/")
def scanner():
    return render_template("scanner.html")


@bp.get("/lisaa")
def add_form():
    text = request.args.get("barcode", "")
    barcode = normalize_barcode(text)
    if barcode is None:
        return invalid_barcode(text)

    product = db.find_product(barcode)
    return render_template(
        "add.html",
        barcode=barcode,
        name=product["name"] if product else "",
        dates=db.find_dates(barcode),
        today=today().isoformat(),
    )


@bp.post("/lisaa")
def add_entry():
    text = request.form.get("barcode", "")
    barcode = normalize_barcode(text)
    if barcode is None:
        return invalid_barcode(text)

    name = " ".join(request.form.get("name", "").split())
    date_text = request.form.get("best_before", "")
    try:
        best_before = date.fromisoformat(date_text)
    except ValueError:
        best_before = None

    error = None
    if not name:
        error = "Anna tuotteen nimi."
    elif len(name) > MAX_NAME_LENGTH:
        error = f"Nimi voi olla enintään {MAX_NAME_LENGTH} merkkiä pitkä."
    elif best_before is None:
        error = "Valitse päivämäärä."
    elif best_before < today():
        error = "Päivämäärä on jo mennyt. Tarkista päivä."

    if error:
        return render_template(
            "add.html",
            barcode=barcode,
            name=name,
            best_before=date_text,
            dates=db.find_dates(barcode),
            today=today().isoformat(),
            error=error,
        ), 400

    label = f"{name}, {finnish_date(best_before.isoformat())}"
    if db.save_entry(barcode, name, best_before):
        flash(f"Tallennettu: {label}")
    else:
        flash(f"Päivä oli jo tallennettu: {label}")
    return redirect(url_for("views.scanner"))
