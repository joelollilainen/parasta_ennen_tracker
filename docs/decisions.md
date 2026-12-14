# Technical decisions

## 1. A web app instead of a native app

Staff use both iPhones and Android phones. A web app opens from a link and needs
no app store or installation. The trade-off is that camera access requires HTTPS.

## 2. Flask and SQLite

The app has a few users and little data. SQLite needs no separate database
server. The hosting service must provide storage that survives deployments.

## 3. Shared PINs instead of accounts

Individual accounts would add personal data and password handling without solving
a problem the shop has. The trade-off is that a PIN must be changed for everyone
when someone should no longer have access.

## 4. The app builds its own product list

Standard retail barcodes identify a product but do not contain its name or
best-before date. Staff name a product once and the app remembers it. This
avoids depending on an external service with uncertain coverage.

## 5. barcode-detector for scanning

Safari on iPhone does not enable the browser's own `BarcodeDetector` by default.
The `barcode-detector` library provides the same interface using WebAssembly, so
every phone runs the same code. Its files are stored in this repository so the
app does not depend on an external CDN. The trade-off is a one-megabyte file,
and library updates have to be copied in manually.

## 6. Products and dates in separate tables

One product can have several best-before dates. `products` stores each barcode
and name once, and `entries` links dates to products. Correcting a name
therefore updates it for every date. Dates are stored as `YYYY-MM-DD` text,
which SQLite can sort and compare directly.

## 7. EAN-8, EAN-13 and UPC-A barcodes only

These cover normal retail products, and their check digit catches most typing
mistakes. The short UPC-E format is left out because it has the same length as
EAN-8 and the two cannot be told apart reliably when typed by hand.

## 8. Numbered database migrations

Database changes are listed in `migrations.py` and applied when the app starts.
SQLite's `user_version` records how many have been applied, so existing data is
kept when the app is updated. A separate migration tool would be more than this
small database needs.

## 9. Removed dates are hidden, and status changes are conditional

Marking a date as removed changes its status instead of deleting the row, so a
mistaken tap can be undone. Each change includes the status the user saw. If
someone else has changed it since, the update is refused and the current list is
shown. A best-before date counts as expired from the following day.

## 10. PIN security

- PINs have six digits and are stored only as salted hashes. They are set on
  the server with the `set-pin` command.
- Every page requires the staff PIN unless it is explicitly exempted.
- A login lasts 90 days. Changing the staff PIN logs out every device.
- The admin PIN is entered together with each settings change, so no device
  stays logged in as an admin.
- After ten wrong attempts in 15 minutes, further attempts are refused. The
  limit is shared by all devices because it cannot then be avoided by switching
  network addresses. The trade-off is that someone could deliberately block new
  logins for a while, but devices already logged in keep working.

## 11. Hosting on Railway

Railway deploys from GitHub, provides HTTPS and supports permanent storage for
SQLite. Its Free plan is enough for a trial, but the app sleeps when unused and
the first visit after that is slower. The paid plan keeps it awake. Nothing in
the app depends on Railway, so it can be moved elsewhere.

Railway storage can be attached to only one running copy, so the app runs as one
process with a few threads. That is plenty for ten users.

## 12. Backups as a file downloaded by an admin

Railway creates storage backups only on a plan that exceeds the budget. Instead,
an admin downloads the data as JSON, which also keeps a copy outside Railway.
Restoring checks the whole file first and then replaces everything in one
transaction, so a damaged file changes nothing. PINs are left out because a
hashed six-digit PIN could be guessed from the file. The trade-off is that
someone has to remember to download a backup.
