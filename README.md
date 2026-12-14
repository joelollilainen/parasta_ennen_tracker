# Parasta ennen tracker

A mobile-friendly web app that helps shop staff keep track of best-before
dates. It replaces a paper notebook: scan a product's barcode, pick the date,
and see which products need attention. The user interface is in Finnish.

**Status:** early development. See [requirements](docs/requirements.md) and
[technical decisions](docs/decisions.md).

## Technology

Python, Flask, SQLite and plain JavaScript.

## Running locally

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
flask --app parasta_ennen run
```

Open <http://localhost:5000>. Run the tests with `python -m pytest`.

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
