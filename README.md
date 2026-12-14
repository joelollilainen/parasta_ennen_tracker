# Parasta ennen tracker

A mobile-friendly web app that helps shop staff keep track of best-before
dates. It replaces a paper notebook: scan a product's barcode, pick the date,
and see which products need attention. The user interface is in Finnish.

<p>
  <img src="docs/images/main-screen.png" width="260" alt="Main screen with an expired product and products to discount">
  <img src="docs/images/add-date.png" width="260" alt="Form for adding a best-before date to a product">
</p>

*The products in the screenshots are made up.*

## Features

- Scan barcodes with the phone's camera, with nothing to install
- See expired products and products due for a discount first
- Mark products as discounted or removed, and undo mistakes
- Shared PIN login without personal accounts
- A separate admin PIN for settings and backups

See the [requirements](docs/requirements.md) and
[technical decisions](docs/decisions.md) for the reasoning behind these.

## Development process

The app was built with Claude Code as a coding agent. Requirements came first,
work was split into issues, and each change was made in its own pull request
with automated tests.

## Technology

Python, Flask, SQLite and plain JavaScript.

## Running locally

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
flask --app parasta_ennen set-pin staff
flask --app parasta_ennen set-pin admin
flask --app parasta_ennen run --debug
```

Open <http://localhost:5000> and log in with the staff PIN. The admin PIN is
needed to change settings. Run the tests with `python -m pytest`.

Use `--debug` only on your own computer. Without it, the login cookie is sent
over HTTPS only. Logins last until the server restarts unless the `SECRET_KEY`
environment variable is set to a long random value.

### Testing on a phone

Phones only allow camera access over HTTPS. Create a temporary certificate,
replacing `192.168.1.10` with your computer's address on the local network:

```sh
openssl req -x509 -newkey rsa:2048 -nodes -days 30 \
  -keyout key.pem -out cert.pem \
  -subj "/CN=parasta-ennen-dev" -addext "subjectAltName=IP:192.168.1.10"
flask --app parasta_ennen run --host 0.0.0.0 --port 5001 --cert cert.pem --key key.pem
```

Open `https://192.168.1.10:5001` on a phone in the same network and accept the
certificate warning. Use this only for development.

## Deployment

The app runs on any host with HTTPS, Python and storage that survives
deployments. `railway.json` contains the start command for Railway. Set these
environment variables:

| Variable | Value |
|---|---|
| `SECRET_KEY` | A long random value, e.g. from `openssl rand -hex 32`. Changing it logs everyone out. |
| `DATABASE_PATH` | A file on the permanent storage, e.g. `/data/parasta_ennen.db` |

Then run `flask --app parasta_ennen set-pin` on the server for both PINs. In
Railway's console the full command is
`cd /app && .venv/bin/flask --app parasta_ennen set-pin staff`.

Attach the permanent storage before entering any data.

### Backups

An admin downloads a backup in the app under *Asetukset → Varmuuskopio* and can
restore it on the same page. Keep the files somewhere other than the server.
PINs are not included, so set them again if the app is moved to a new server.
