# Requirements

## Problem

Best-before dates are written in a paper notebook. Writing is slow, and entries
are easily forgotten, so products are not always discounted or removed in time.

## Users

Fewer than ten staff members in one shop, using their own phones. About 100
products are tracked at a time, and new dates are added once or twice a month.

## First version

1. **Add a product.** Scan a barcode, or type it, and choose a date. An unknown
   barcode asks for a product name, which is remembered for next time.
2. **See what needs attention.** The main screen opens with products expiring
   within 14 days, with expired products and products due for a discount
   highlighted. Products expiring later are available in a separate view.
3. **Handle a product.** Mark it as discounted (*Laita alennukseen*) or
   removed (*Poista tuote*).
4. **Change the discount period.** An admin sets how many days before the
   best-before date products are discounted. One value applies to all products.
   The starting value is 14 days.
5. **Restrict access.** Staff share one PIN, remembered on each device. Admin
   settings use a separate PIN.

6. **Back up the data.** An admin can download all products and dates as a file
   and restore them from it.

## Constraints

- The user interface is in Finnish.
- No email addresses, personal accounts or records of who did what.
- Works in current versions of Safari on iPhone and Chrome on Android.
- Hosting costs less than 10 euros a month.

## Not in the first version

Quantities, shelf locations, statistics, push notifications, multiple shops and
external product databases.
