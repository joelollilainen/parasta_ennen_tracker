import re


def normalize_barcode(text):
    """Return a valid EAN-8 or EAN-13 code, or None.

    A 12-digit UPC-A code is the same product number as an EAN-13 code with a
    leading zero, so it is stored in that form.
    """
    digits = re.sub(r"[\s-]", "", text)
    if not re.fullmatch(r"[0-9]{8}|[0-9]{12,13}", digits):
        return None

    # From the right, digits are weighted 1, 3, 1, 3... and must sum to a
    # multiple of ten. This catches most typing mistakes.
    total = sum(
        int(digit) * (3 if position % 2 else 1)
        for position, digit in enumerate(reversed(digits))
    )
    if total % 10:
        return None
    return digits.zfill(13) if len(digits) == 12 else digits
