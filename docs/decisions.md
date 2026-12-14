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
