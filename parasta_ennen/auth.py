import re
import secrets
import time

import click
from flask import Blueprint, redirect, render_template, request, session, url_for
from flask.cli import with_appcontext
from werkzeug.security import check_password_hash, generate_password_hash

from . import db

bp = Blueprint("auth", __name__)

PUBLIC_ENDPOINTS = ("static", "auth.login", "views.health")

LOGIN_SECONDS = 90 * 24 * 60 * 60
MAX_FAILED_ATTEMPTS = 10
ATTEMPT_WINDOW_SECONDS = 15 * 60

WRONG_PIN = "Väärä PIN-koodi."
TOO_MANY_ATTEMPTS = "Liian monta väärää yritystä. Yritä uudelleen 15 minuutin kuluttua."
PIN_NOT_SET = "PIN-koodia ei ole vielä asetettu."


def check_pin(role, pin):
    """Return None if the PIN is right, otherwise an error and HTTP status."""
    stored = db.get_pin(role)
    if stored is None:
        return PIN_NOT_SET, 503

    # The attempt is recorded before the PIN is checked. Otherwise many guesses
    # sent at the same moment could all pass the limit.
    attempt_id = db.record_attempt(
        role, time.time(), ATTEMPT_WINDOW_SECONDS, MAX_FAILED_ATTEMPTS
    )
    if attempt_id is None:
        return TOO_MANY_ATTEMPTS, 429
    if not check_password_hash(stored["hash"], pin):
        return WRONG_PIN, 401

    db.delete_attempt(attempt_id)
    return None


def is_logged_in():
    stored = db.get_pin("staff")
    return (
        stored is not None
        # The version changes with the PIN, which logs every device out.
        and session.get("pin_version") == stored["version"]
        and time.time() - session.get("logged_in_at", 0) < LOGIN_SECONDS
    )


def require_login():
    if request.endpoint in PUBLIC_ENDPOINTS or is_logged_in():
        return None
    return redirect(url_for("auth.login"))


@bp.route("/kirjaudu", methods=["GET", "POST"])
def login():
    if request.method != "POST":  # GET, or HEAD from link previews.
        return render_template("login.html")

    problem = check_pin("staff", request.form.get("pin", ""))
    if problem:
        error, status = problem
        return render_template("login.html", error=error), status

    session.clear()
    session.permanent = True
    session["pin_version"] = db.get_pin("staff")["version"]
    session["logged_in_at"] = int(time.time())
    return redirect(url_for("views.attention"))


@bp.post("/kirjaudu-ulos")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))


@click.command("set-pin")
@click.argument("role", type=click.Choice(["staff", "admin"]))
@click.password_option("--pin", prompt="New 6-digit PIN")
@with_appcontext
def set_pin_command(role, pin):
    """Set the staff or admin PIN."""
    if not re.fullmatch(r"[0-9]{6}", pin):
        raise click.ClickException("The PIN must have exactly 6 digits.")
    if len(set(pin)) == 1 or pin in ("123456", "654321"):
        raise click.ClickException("That PIN is too easy to guess.")

    other = db.get_pin("admin" if role == "staff" else "staff")
    if other and check_password_hash(other["hash"], pin):
        raise click.ClickException("The staff and admin PINs must be different.")

    db.save_pin(role, generate_password_hash(pin), secrets.token_hex(8))
    click.echo(f"The {role} PIN was changed.")


def init_app(app):
    app.before_request(require_login)
    app.register_blueprint(bp)
    app.cli.add_command(set_pin_command)
