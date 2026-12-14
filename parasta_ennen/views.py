import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

from flask import (
    Blueprint,
    Response,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from . import backup, db
from .auth import check_pin
from .barcodes import normalize_barcode
from .shelf import group_entries

bp = Blueprint("views", __name__)

MAX_NAME_LENGTH = 100
MAX_DISCOUNT_DAYS = 90


def today():
    """Return the date in Finland, wherever the server is located."""
    return datetime.now(ZoneInfo("Europe/Helsinki")).date()


def finnish_date(value):
    day = date.fromisoformat(value)
    return f"{day.day}.{day.month}.{day.year}"


def days_left_text(days):
    if days < -1:
        return f"Vanheni {-days} päivää sitten"
    if days == -1:
        return "Vanheni eilen"
    if days == 0:
        return "Viimeinen päivä tänään"
    if days == 1:
        return "1 päivä jäljellä"
    return f"{days} päivää jäljellä"


def notify(text, undo=None):
    """Show a message on the next page, optionally with an undo button."""
    flash({"text": text, "undo": undo})


def grouped_entries():
    return group_entries(db.list_entries(), today(), db.get_discount_days())


def invalid_barcode(text):
    error = "Viivakoodi ei kelpaa. Tarkista numerot."
    return render_template("scanner.html", error=error, barcode=text), 400


@bp.get("/terveys")
def health():
    """Let the hosting service check that the app and its database work."""
    db.get_discount_days()
    return "ok"


@bp.get("/")
def attention():
    return render_template("attention.html", groups=grouped_entries())


@bp.get("/myohemmin")
def later():
    return render_template("later.html", entries=grouped_entries()["later"])


@bp.post("/paivat/<int:entry_id>")
def update_entry(entry_id):
    old_status = request.form.get("old_status")
    new_status = request.form.get("new_status")
    messages = {
        "active": "Palautettu",
        "discounted": "Merkitty alennetuksi",
        "removed": "Poistettu",
    }
    if old_status not in messages or new_status not in messages:
        abort(400)

    page = "later" if request.form.get("page") == "later" else "attention"
    name = db.change_status(entry_id, old_status, new_status)
    if name is None:
        notify("Joku muu oli jo päivittänyt tuotteen. Lista on nyt ajan tasalla.")
    elif request.form.get("undo"):
        notify(f"Kumottu: {name}")
    else:
        undo = {
            "entry_id": entry_id,
            "old_status": new_status,
            "new_status": old_status,
            "page": page,
        }
        notify(f"{messages[new_status]}: {name}", undo)
    return redirect(url_for(f"views.{page}"))


@bp.get("/skannaa")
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
        notify(f"Tallennettu: {label}")
    else:
        notify(f"Päivä oli jo tallennettu: {label}")
    return redirect(url_for("views.scanner"))


@bp.route("/asetukset", methods=["GET", "POST"])
def settings():
    if request.method != "POST":  # GET, or HEAD from link previews.
        return render_template(
            "settings.html", days=db.get_discount_days(), max_days=MAX_DISCOUNT_DAYS
        )

    text = request.form.get("discount_days", "")
    days = int(text) if re.fullmatch(r"[0-9]{1,3}", text) else 0
    if 1 <= days <= MAX_DISCOUNT_DAYS:
        problem = check_pin("admin", request.form.get("pin", ""))
    else:
        problem = f"Anna päivien määrä väliltä 1–{MAX_DISCOUNT_DAYS}.", 400

    if problem:
        error, status = problem
        return render_template(
            "settings.html", days=text, max_days=MAX_DISCOUNT_DAYS, error=error
        ), status

    db.save_discount_days(days)
    notify("Asetukset tallennettu.")
    return redirect(url_for("views.settings"))


def backup_page(error=None, status=200):
    return render_template("backup.html", error=error), status


@bp.get("/varmuuskopio")
def backups():
    return backup_page()


@bp.post("/varmuuskopio/lataa")
def download_backup():
    problem = check_pin("admin", request.form.get("pin", ""))
    if problem:
        return backup_page(*problem)

    filename = f"parasta-ennen-{today().isoformat()}.json"
    return Response(
        backup.to_json(db.export_products()),
        mimetype="application/json",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@bp.post("/varmuuskopio/palauta")
def restore_backup():
    if not request.form.get("confirm"):
        return backup_page("Vahvista, että nykyiset tuotteet korvataan.", 400)
    problem = check_pin("admin", request.form.get("pin", ""))
    if problem:
        return backup_page(*problem)

    file = request.files.get("file")
    try:
        products = backup.from_json(file.read() if file else b"")
    except backup.BackupError:
        return backup_page(
            "Tiedosto ei ole kelvollinen varmuuskopio. Mitään ei muutettu.", 400
        )

    db.replace_products(products)
    notify(f"Varmuuskopio palautettu. Tuotteita: {len(products)}.")
    return redirect(url_for("views.attention"))
