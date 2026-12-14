from datetime import date

ATTENTION_DAYS = 14


def group_entries(entries, today, discount_days):
    """Sort dates into groups by what staff should do about them.

    A product can still be sold on its best-before date, so it only counts as
    expired from the following day.
    """
    groups = {"expired": [], "due": [], "discounted": [], "soon": [], "later": []}
    for entry in entries:
        days_left = (date.fromisoformat(entry["best_before"]) - today).days
        if days_left < 0:
            group = "expired"
        elif entry["status"] == "discounted":
            group = "discounted"
        elif days_left <= discount_days:
            group = "due"
        elif days_left <= ATTENTION_DAYS:
            group = "soon"
        else:
            group = "later"
        groups[group].append({**entry, "days_left": days_left})
    return groups
